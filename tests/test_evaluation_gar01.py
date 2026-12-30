"""Episode admission, candidate custody and controller-export tests."""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest

from spiral_ln import evaluation_gar01 as g
from spiral_ln import evaluation_gar01_kernels as k


class EpisodeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.task = k.make_task(k.FAMILIES[0], "dev", 7)

    def episode(self, name="run", **kwargs):
        return g.Episode(self.task, Path(self.tmp.name) / (name + ".sqlite"), **kwargs)

    def test_budget_and_finalization(self):
        e = self.episode(experiments=1)
        first = e.legal_actions()[0]
        e.step(first)
        self.assertFalse(e.legal_actions())
        with self.assertRaises(ValueError):
            e.step(first)
        receipt = e.finish("reference")
        self.assertEqual(receipt["budget"]["spent"]["experiment_units"], 1)
        self.assertEqual(receipt["budget"]["held"]["experiment_units"], 0)
        self.assertEqual(receipt["verified_gain"], "0")
        self.assertEqual(e.finish("reference"), receipt)
        self.assertFalse(e.observe()["can_finish"])
        with self.assertRaises(ValueError):
            e.finish(e.catalog[1])

    def test_observations_are_detached_and_omit_root(self):
        e = self.episode()
        obs = e.observe()
        self.assertNotIn(self.task.root_id, json.dumps(obs))
        self.assertNotIn("root_id", obs["brief"])
        result = e.step({"candidate": "reference", "probe": "stress"})
        original = result["work_units"]
        result["work_units"] = -4
        obs = e.observe()
        obs["evidence"][0]["work_units"] = -8
        self.assertEqual(e.evidence[("reference", "stress")]["work_units"], original)

    def test_smoke_evidence_cannot_certify_stress(self):
        e = self.episode()
        candidate = e.catalog[1]
        e.step({"candidate": candidate, "probe": "smoke"})
        receipt = e.finish(candidate)
        self.assertFalse(receipt["certified"])
        self.assertFalse(receipt["success"])
        self.assertEqual(receipt["verified_gain"], "0")

    def test_failed_backend_costs_reserved_budget(self):
        class Broken:
            candidates = staticmethod(k.candidates)
            probe_budget = staticmethod(k.probe_budget)

            @staticmethod
            def evaluate(task, candidate, probe):
                raise RuntimeError("simulated candidate crash")

        e = self.episode(experiments=1, backend=Broken())
        bound = k.probe_budget(self.task, "stress")
        result = e.step({"candidate": "reference", "probe": "stress"})
        self.assertFalse(result["passed"])
        self.assertEqual(e.ledger.status()["spent"]["work_units"], bound["work_units"])
        self.assertFalse(e.legal_actions())

    def test_tuple_failure_witness_is_recorded_as_json(self):
        class TupleWitness:
            candidates = staticmethod(k.candidates)
            probe_budget = staticmethod(k.probe_budget)

            @staticmethod
            def evaluate(task, candidate, probe):
                result = k.evaluate(task, candidate, probe)
                if result["witness"] is not None:
                    for key in ("input", "expected", "actual"):
                        result["witness"][key] = tuple(result["witness"][key])
                return result

        e = self.episode(backend=TupleWitness())
        candidate = next(c for c in e.catalog if not k.evaluate(self.task, c, "stress")["passed"])
        result = e.step({"candidate": candidate, "probe": "stress"})
        self.assertFalse(result["passed"])
        self.assertIsInstance(result["witness"]["input"], list)
        self.assertIsInstance(result["witness"]["expected"], list)
        self.assertEqual(len(e.trajectory), 1)
        status = e.ledger.status()
        self.assertEqual(status["spent"]["experiment_units"], 1)
        self.assertEqual(status["spent"]["work_units"], result["work_units"])
        self.assertFalse(status["active_jobs"])
        self.assertEqual(e.ledger.events()[-1]["payload"]["receipt"], result)

    def test_invalid_backend_json_and_hashes_are_charged_failures(self):
        for index, corruption in enumerate((
                {"artifact_sha256": "z" * 64},
                {"candidate": "wrong-candidate"},
                {"witness": {"value": float("nan")}},
                {"witness": {1: "non-string key"}},
                {"work_units": True},
                {"passed": 1})):
            with self.subTest(corruption=repr(corruption)):
                class Malformed:
                    candidates = staticmethod(k.candidates)
                    probe_budget = staticmethod(k.probe_budget)

                    @staticmethod
                    def evaluate(task, candidate, probe):
                        return dict(k.evaluate(task, candidate, probe), **corruption)

                e = self.episode(f"malformed-{index}", backend=Malformed(), experiments=1)
                result = e.step({"candidate": "reference", "probe": "stress"})
                self.assertFalse(result["passed"])
                self.assertEqual(result["cost_basis"], "reserved_upper_bound")
                self.assertEqual(e.ledger.status()["spent"]["work_units"],
                                 k.probe_budget(self.task, "stress")["work_units"])
                self.assertFalse(e.ledger.status()["active_jobs"])
                self.assertEqual(len(e.trajectory), 1)

    def test_concurrent_same_action_executes_and_charges_once(self):
        class Pausing:
            candidates = staticmethod(k.candidates)
            probe_budget = staticmethod(k.probe_budget)

            def __init__(self):
                self.calls = 0
                self.entered = threading.Event()
                self.duplicate = threading.Event()
                self.release = threading.Event()

            def evaluate(self, task, candidate, probe):
                self.calls += 1
                if self.calls > 1:
                    self.duplicate.set()
                self.entered.set()
                if not self.release.wait(timeout=5):
                    raise RuntimeError("test release timed out")
                return k.evaluate(task, candidate, probe)

        backend = Pausing()
        e = self.episode(backend=backend)
        action = {"candidate": "reference", "probe": "stress"}
        attempted = threading.Event()

        def second_call():
            attempted.set()
            try:
                return e.step(action)
            except ValueError as exc:
                return exc

        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(e.step, action)
            try:
                self.assertTrue(backend.entered.wait(timeout=5))
                second = pool.submit(second_call)
                self.assertTrue(attempted.wait(timeout=5))
                backend.duplicate.wait(timeout=0.1)
            finally:
                backend.release.set()
            first_result = first.result(timeout=5)
            self.assertIsInstance(second.result(timeout=5), ValueError)
        self.assertEqual(backend.calls, 1)
        self.assertEqual(len(e.trajectory), 1)
        self.assertEqual(e.ledger.status()["spent"]["experiment_units"], 1)
        self.assertEqual(e.ledger.status()["spent"]["work_units"], first_result["work_units"])

    def test_failed_finalization_is_terminal_and_charges_fixed_allowance(self):
        class Broken:
            candidates = staticmethod(k.candidates)
            probe_budget = staticmethod(k.probe_budget)

            def __init__(self):
                self.calls = 0

            def evaluate(self, task, candidate, probe):
                self.calls += 1
                raise RuntimeError("grading fixture failure")

        backend = Broken()
        e = self.episode(backend=backend, experiments=0)
        result = e.finish("reference")
        for _ in range(5):
            self.assertEqual(e.finish("reference"), result)
        self.assertEqual(backend.calls, 1)
        self.assertTrue(e.closed)
        self.assertFalse(result["accepted"])
        self.assertFalse(e.legal_actions())
        self.assertFalse(e.observe()["can_finish"])
        bound = k.probe_budget(self.task, "stress")
        self.assertEqual(result["grader_work_units"], 2 * bound["work_units"])
        self.assertEqual(result["grader_oracle_calls"], 2 * bound["oracle_calls"])
        self.assertEqual(result["grader_cost_basis"], "reserved_upper_bound")
        self.assertEqual(result["budget"]["spent"]["experiment_units"], 0)

    def test_malformed_grader_and_changed_workload_fail_closed(self):
        for index, field in enumerate(("passed", "artifact_sha256", "workload_sha256")):
            with self.subTest(field=field):
                class Malformed:
                    candidates = staticmethod(k.candidates)
                    probe_budget = staticmethod(k.probe_budget)

                    def __init__(self):
                        self.calls = 0

                    def evaluate(self, task, candidate, probe):
                        self.calls += 1
                        result = k.evaluate(task, candidate, probe)
                        if self.calls == 2:
                            result[field] = {"passed": 1, "artifact_sha256": "z" * 64,
                                             "workload_sha256": "f" * 64}[field]
                        return result

                backend = Malformed()
                e = self.episode(f"malformed-grader-{index}", backend=backend)
                result = e.finish("reference")
                self.assertFalse(result["accepted"])
                self.assertEqual(result["grading_error_type"], "ValueError")
                self.assertEqual(e.finish("reference"), result)
                self.assertEqual(backend.calls, 2)

    def test_overrun_records_expense_and_closes_actions(self):
        class UnderReserved:
            candidates = staticmethod(k.candidates)

            @staticmethod
            def probe_budget(task, probe):
                return {"work_units": 1, "oracle_calls": 100}

            evaluate = staticmethod(k.evaluate)

        e = self.episode(backend=UnderReserved())
        e.step({"candidate": "reference", "probe": "stress"})
        self.assertTrue(e.ledger.status()["breached"])
        self.assertFalse(e.legal_actions())
        self.assertFalse(e.finish("reference")["accepted"])

    def test_candidate_fingerprint_drift_invalidates_prior_evidence(self):
        class Drifting:
            candidates = staticmethod(k.candidates)
            probe_budget = staticmethod(k.probe_budget)
            count = 0

            def evaluate(self, task, candidate, probe):
                result = k.evaluate(task, candidate, probe)
                if candidate != "reference":
                    self.count += 1
                    if self.count > 1:
                        result["artifact_sha256"] = "f" * 64
                return result

        e = self.episode(backend=Drifting())
        candidate = e.catalog[1]
        e.step({"candidate": candidate, "probe": "stress"})
        self.assertFalse(e.finish(candidate)["certified"])

    def test_prior_reference_evidence_cannot_override_inconsistent_grading(self):
        class Inconsistent:
            candidates = staticmethod(k.candidates)
            probe_budget = staticmethod(k.probe_budget)

            def __init__(self):
                self.calls = 0

            def evaluate(self, task, candidate, probe):
                self.calls += 1
                result = k.evaluate(task, candidate, probe)
                if self.calls == 2:
                    result["work_units"] += 1
                return result

        e = self.episode(backend=Inconsistent())
        e.step({"candidate": "reference", "probe": "stress"})
        result = e.finish("reference")
        self.assertFalse(result["certified"])
        self.assertFalse(result["accepted"])

    def test_train_only_export_preserves_failed_attempts(self):
        task = k.make_task(k.FAMILIES[0], "train", 7)
        e = g.Episode(task, Path(self.tmp.name) / "train.sqlite")
        candidate = next(c for c in e.catalog if not k.evaluate(task, c, "stress")["passed"])
        e.step({"candidate": candidate, "probe": "stress"})
        e.finish("reference")
        exported = e.export_training()
        self.assertEqual(exported["split"], "train")
        self.assertFalse(exported["steps"][0]["result"]["passed"])
        dev = self.episode()
        dev.finish("reference")
        with self.assertRaises(ValueError):
            dev.export_training()

    def test_used_ledger_cannot_open_a_new_episode(self):
        e = self.episode()
        e.ledger.reserve("pending", {"experiment_units": 1})
        with self.assertRaises(ValueError):
            self.episode()

    def test_episode_claim_prevents_reuse_before_any_experiment(self):
        e = self.episode()
        self.assertEqual(e.ledger.status()["event_count"], 1)
        with self.assertRaisesRegex(ValueError, "already belongs"):
            self.episode()

    def test_concurrent_episode_construction_has_one_owner(self):
        barrier = threading.Barrier(2)

        def construct(_):
            barrier.wait(timeout=5)
            try:
                return self.episode()
            except ValueError as exc:
                return exc

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(construct, range(2)))
        self.assertEqual(sum(isinstance(result, g.Episode) for result in results), 1)
        self.assertEqual(sum(isinstance(result, ValueError) for result in results), 1)

    def test_reference_only_catalog_remains_usable(self):
        class ReferenceOnly:
            @staticmethod
            def candidates(task):
                return ("reference",)

            probe_budget = staticmethod(k.probe_budget)
            evaluate = staticmethod(k.evaluate)

        for policy in g.POLICIES:
            with self.subTest(policy=policy):
                e = self.episode(f"reference-{policy}", backend=ReferenceOnly())
                result = g.run_policy(e, policy)
                self.assertTrue(result["accepted"])
                self.assertEqual(result["verified_gain"], "0")

    def test_probe_bounds_cannot_override_experiment_budget(self):
        class InjectedBound:
            candidates = staticmethod(k.candidates)

            @staticmethod
            def probe_budget(task, probe):
                return dict(k.probe_budget(task, probe), experiment_units=0)

        with self.assertRaisesRegex(ValueError, "bounds must contain"):
            self.episode(backend=InjectedBound())

    def test_every_scripted_control_respects_budget(self):
        for family in k.FAMILIES:
            for policy in g.POLICIES:
                with self.subTest(family=family, policy=policy):
                    task = k.make_task(family, "dev", 0)
                    e = g.Episode(task, Path(self.tmp.name) / f"{family}-{policy}.sqlite", experiments=2)
                    result = g.run_policy(e, policy)
                    self.assertLessEqual(result["budget"]["spent"]["experiment_units"], 2)
                    self.assertFalse(result["budget"]["breached"])
                    self.assertFalse(result["native_ludojinn"])

    def test_native_binding_requires_real_source_identifiers(self):
        binding = {"schema": "GAR-01/native-binding/v1", "benchmark_id": "example",
                   "repository_url": "https://github.com/owner/repo", "entrypoint": "bench.py",
                   "independent_unit": "workload root", "revision": "a" * 40,
                   "evaluator_sha256": "b" * 64, "candidate_catalog_sha256": "c" * 64,
                   "root_manifest_sha256": "d" * 64, "headless": True,
                   "actor_receives_final_roots": False}
        g.validate_native_binding(binding)
        for field, value in (("revision", "main"), ("evaluator_sha256", ""),
                             ("actor_receives_final_roots", True)):
            bad = dict(binding, **{field: value})
            with self.assertRaises(ValueError):
                g.validate_native_binding(bad)


if __name__ == "__main__":
    unittest.main()
