"""Behavioral tests for concurrent resource custody and immutable receipts."""
from concurrent.futures import ThreadPoolExecutor
import json
import sqlite3
import threading

import tempfile
import unittest
from pathlib import Path

from spiral_ln.evaluation_gar01_ledger import (
    BudgetExceeded, Ledger, LedgerConflict, LedgerCorruption,
)


class TestLedger(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.tmp_path = Path(self.directory.name)

    def test_reservation_settlement_retry_and_restart(self):
        tmp_path = self.tmp_path
        path = tmp_path / "ledger.sqlite"
        limits = {"experiment_units": 10, "usd_micros": 0}
        ledger = Ledger(path, limits)
        reservation = ledger.reserve("job-1", {"experiment_units": 7})
        self.assertTrue(Ledger(path).reserve("job-1", {"experiment_units": 7, "usd_micros": 0}) == reservation)
        self.assertTrue(Ledger(path).status()["held"] == {"experiment_units": 7, "usd_micros": 0})
        with self.assertRaises(BudgetExceeded):
            ledger.reserve("job-2", {"experiment_units": 4})
        receipt = {"candidate": "abc", "passed": False, "failures": ["bad reset"]}
        settlement = ledger.settle("job-1", {"experiment_units": 5}, receipt)
        self.assertTrue(Ledger(path).settle("job-1", {"experiment_units": 5}, receipt) == settlement)
        status = ledger.status()
        self.assertTrue(status["spent"]["experiment_units"] == 5)
        self.assertTrue(status["held"]["experiment_units"] == 0)
        self.assertTrue(status["allocatable"]["experiment_units"] == 5)
        self.assertTrue(status["active_jobs"] == [] and status["event_count"] == 3)
        self.assertTrue(status["breached"] is False)
        # A retry does not create a second authorization after settlement.
        self.assertTrue(ledger.reserve("job-1", {"experiment_units": 7}) == reservation)
        self.assertTrue(ledger.status()["event_count"] == 3)


    def test_conflicting_retries_and_limits_fail_without_mutation(self):
        tmp_path = self.tmp_path
        path = tmp_path / "ledger.sqlite"
        ledger = Ledger(path, {"cpu_ms": 100})
        ledger.reserve("same", {"cpu_ms": 80})
        with self.assertRaises(LedgerConflict):
            Ledger(path, {"cpu_ms": 101})
        with self.assertRaises(LedgerConflict):
            ledger.reserve("same", {"cpu_ms": 81})
        with self.assertRaises(LedgerConflict):
            ledger.settle("unknown", {"cpu_ms": 1}, {})
        ledger.settle("same", {"cpu_ms": 40}, {"ok": True})
        before = ledger.status()
        with self.assertRaises(LedgerConflict):
            ledger.settle("same", {"cpu_ms": 41}, {"ok": True})
        with self.assertRaises(LedgerConflict):
            ledger.settle("same", {"cpu_ms": 40}, {"ok": False})
        self.assertTrue(ledger.status() == before)


    def test_counts_require_exact_nonnegative_integers(self):
        tmp_path = self.tmp_path
        for index, value in enumerate([True, False, -1, 1.0, "1", None, float("inf"), float("nan")]):
            with self.subTest(value=repr(value)):
                self._invalid_counts(tmp_path / str(index), value)

    def _invalid_counts(self, tmp_path, value):
        path = tmp_path / "ledger.sqlite"
        with self.assertRaises(ValueError):
            Ledger(path, {"cpu_ms": value})
        ledger = Ledger(path, {"cpu_ms": 10})
        with self.assertRaises(ValueError):
            ledger.reserve("bad", {"cpu_ms": value})
        ledger.reserve("good", {"cpu_ms": 5})
        with self.assertRaises(ValueError):
            ledger.settle("good", {"cpu_ms": value}, {})
        self.assertTrue(ledger.status()["held"]["cpu_ms"] == 5)


    def test_unknown_resources_and_zero_cloud_budget(self):
        tmp_path = self.tmp_path
        ledger = Ledger(tmp_path / "ledger.sqlite", {"experiment_units": 10, "usd_micros": 0})
        with self.assertRaisesRegex(ValueError, "unconfigured resource"):
            ledger.reserve("paid", {"gpu_seconds": 1})
        with self.assertRaises(BudgetExceeded):
            ledger.reserve("paid", {"usd_micros": 1})
        ledger.reserve("free", {})
        with self.assertRaisesRegex(ValueError, "unconfigured resource"):
            ledger.settle("free", {"unknown": 0}, {})
        ledger.settle("free", {}, {})
        self.assertTrue(not ledger.status()["breached"])


    def test_overrun_records_actual_cost_and_freezes_even_with_room(self):
        tmp_path = self.tmp_path
        path = tmp_path / "ledger.sqlite"
        ledger = Ledger(path, {"cpu_ms": 100, "oracle_calls": 5})
        ledger.reserve("a", {"cpu_ms": 10})
        ledger.reserve("b", {"cpu_ms": 10, "oracle_calls": 1})
        # Exceeding a reservation is a breach even when the campaign cap has room.
        ledger.settle("a", {"cpu_ms": 11}, {"stopped": "timeout"})
        state = Ledger(path).status()
        self.assertTrue(state["breached"] and state["spent"]["cpu_ms"] == 11)
        self.assertTrue(state["held"]["cpu_ms"] == 10)
        with self.assertRaisesRegex(BudgetExceeded, "frozen"):
            ledger.reserve("c", {})
        # Already running jobs can still report actual cost after the freeze.
        ledger.settle("b", {"cpu_ms": 120, "oracle_calls": 1}, {"failed": True})
        state = ledger.status()
        self.assertTrue(state["spent"]["cpu_ms"] == 131)
        self.assertTrue(state["allocatable"]["cpu_ms"] == 0)
        self.assertTrue(state["held"]["cpu_ms"] == 0)


    def test_concurrent_reservations_cannot_oversubscribe(self):
        tmp_path = self.tmp_path
        path = tmp_path / "ledger.sqlite"
        ledger = Ledger(path, {"experiment_units": 5})
        barrier = threading.Barrier(16)

        def attempt(index):
            instance = Ledger(path)
            barrier.wait(timeout=10)
            try:
                return instance.reserve(f"job-{index}", {"experiment_units": 1})
            except BudgetExceeded:
                return None

        with ThreadPoolExecutor(max_workers=16) as pool:
            results = list(pool.map(attempt, range(16)))
        self.assertTrue(sum(result is not None for result in results) == 5)
        state = ledger.status()
        self.assertTrue(state["held"]["experiment_units"] == 5)
        self.assertTrue(state["allocatable"]["experiment_units"] == 0)
        self.assertTrue(state["event_count"] == 6)


    def test_concurrent_idempotent_settlements_charge_once(self):
        tmp_path = self.tmp_path
        path = tmp_path / "ledger.sqlite"
        ledger = Ledger(path, {"oracle_calls": 10})
        ledger.reserve("shared", {"oracle_calls": 8})
        barrier = threading.Barrier(8)

        def attempt(_):
            instance = Ledger(path)
            barrier.wait(timeout=10)
            return instance.settle("shared", {"oracle_calls": 7}, {"passed": True})

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(attempt, range(8)))
        self.assertTrue(len(set(results)) == 1)
        self.assertTrue(ledger.status()["spent"]["oracle_calls"] == 7)
        self.assertTrue(ledger.status()["event_count"] == 3)


    def test_events_append_only_and_digest_corruption_detected(self):
        tmp_path = self.tmp_path
        path = tmp_path / "ledger.sqlite"
        ledger = Ledger(path, {"model_tokens": 100})
        ledger.reserve("model", {"model_tokens": 50})
        ledger.settle("model", {"model_tokens": 40}, {"candidate_sha256": "abc"})
        rows = ledger.events()
        self.assertTrue(rows[2]["previous"] == rows[1]["digest"])
        with sqlite3.connect(path) as con:
            with self.assertRaisesRegex(sqlite3.IntegrityError, "append-only"):
                con.execute("DELETE FROM events WHERE seq = 2")
            with self.assertRaisesRegex(sqlite3.IntegrityError, "append-only"):
                con.execute("UPDATE events SET digest = 'fake' WHERE seq = 3")
            # Simulate a database owner bypassing the append-only trigger.
            con.execute("DROP TRIGGER events_no_update")
            payload = dict(rows[2]["payload"])
            payload["actual"] = {"model_tokens": 1}
            con.execute("UPDATE events SET payload = ? WHERE seq = 3",
                        (json.dumps(payload, sort_keys=True, separators=(",", ":")),))
        with self.assertRaises(LedgerCorruption):
            ledger.status()
        with self.assertRaises(LedgerCorruption):
            ledger.reserve("another", {"model_tokens": 1})


    def test_invalid_receipts_leave_reservation_held(self):
        tmp_path = self.tmp_path
        for index, receipt in enumerate([{ "x": float("nan")}, {1: "bad key"}, {"x": (1, 2)}, []]):
            with self.subTest(receipt=repr(receipt)):
                self._invalid_receipt(tmp_path / str(index), receipt)

    def _invalid_receipt(self, tmp_path, receipt):
        ledger = Ledger(tmp_path / "ledger.sqlite", {"oracle_calls": 1})
        ledger.reserve("test", {"oracle_calls": 1})
        with self.assertRaises(ValueError):
            ledger.settle("test", {"oracle_calls": 1}, receipt)
        self.assertTrue(ledger.status()["held"]["oracle_calls"] == 1)


    def test_no_implicit_limits_and_no_memory_store(self):
        tmp_path = self.tmp_path
        with self.assertRaises(LedgerConflict):
            Ledger(tmp_path / "missing.sqlite")
        with self.assertRaises(ValueError):
            Ledger(":memory:", {"cpu_ms": 1})
        with self.assertRaises(ValueError):
            Ledger(tmp_path / "empty.sqlite", {})


if __name__ == "__main__":
    unittest.main()
