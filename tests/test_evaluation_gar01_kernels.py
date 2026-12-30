"""Independent finite checks for GAR-01's executable game-development kernels."""
from dataclasses import FrozenInstanceError, replace
from itertools import combinations, product
import json
import unittest
from unittest.mock import patch

from spiral_ln import evaluation_gar01_kernels as k


class KernelTests(unittest.TestCase):
    def test_generated_correct_catalog_and_budget_bounds(self):
        for family, split, index in product(k.FAMILIES, ("train", "dev"), range(12)):
            task = k.make_task(family, split, index)
            for probe in ("smoke", "stress"):
                bound = k.probe_budget(task, probe)
                for candidate in k.candidates(task)[:-1]:
                    result = k.evaluate(task, candidate, probe)
                    self.assertTrue(result["passed"], (family, split, index, result))
                    self.assertLessEqual(result["work_units"], bound["work_units"])
                    self.assertEqual(result["oracle_calls"], bound["oracle_calls"])

    def test_each_mutant_needs_stress_probe(self):
        for family, index in product(k.FAMILIES, range(8)):
            task = k.make_task(family, "dev", index)
            mutant = k.candidates(task)[-1]
            self.assertTrue(k.evaluate(task, mutant, "smoke")["passed"])
            result = k.evaluate(task, mutant, "stress")
            self.assertFalse(result["passed"])
            self.assertIsNotNone(result["witness"])
            self.assertLessEqual(result["work_units"], k.probe_budget(task, "stress")["work_units"])
            self.assertEqual(json.loads(json.dumps(result)), result)

    def test_paths_against_floyd_warshall(self):
        vertices = tuple(product(range(3), range(2)))
        for mask in range(1 << len(vertices)):
            blocked = tuple(v for i, v in enumerate(vertices) if mask & (1 << i))
            legal = [v for v in vertices if v not in blocked]
            distances = {(a, b): (0 if a == b else 1 if sum(abs(x-y) for x, y in zip(a, b)) == 1 else 999)
                         for a in legal for b in legal}
            for via in legal:
                for a in legal:
                    for b in legal:
                        distances[a, b] = min(distances[a, b], distances[a, via]+distances[via, b])
            queries = tuple((blocked, a, b) for a in vertices for b in vertices)
            expected = tuple(distances.get((a, b), 999) if distances.get((a, b), 999) < 999 else -1
                             for _, a, b in queries)
            for candidate in k._CATALOG["pathfinding"][:-1]:
                self.assertEqual(k._path_run((3, 2, queries), candidate, k._Meter()), expected)

    def test_collisions_against_lattice_point_intersections(self):
        intervals = tuple((a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a <= b)
        boxes = tuple((x0, y0, x1, y1) for (x0, x1), (y0, y1) in product(intervals, repeat=2))
        points = [set(product(range(a, c+1), range(b, d+1))) for a, b, c, d in boxes]
        expected = tuple((i, j) for i, j in combinations(range(len(boxes)), 2) if points[i] & points[j])
        for candidate in k._CATALOG["collisions"][:-1]:
            self.assertEqual(k._collision_run(boxes, candidate, k._Meter()), expected)

    def test_schedule_stability_and_cancellation_exhaustively(self):
        for times in product((0, 1), repeat=4):
            events = tuple((time, 10-i) for i, time in enumerate(times))
            for bits in range(16):
                cancelled = tuple(10-i for i in range(4) if bits & (1 << i))
                # Independent time-bucket enumeration in original input order.
                expected = tuple(identity for time in (0, 1) for when, identity in events
                                 if when == time and identity not in cancelled)
                for candidate in k._CATALOG["scheduling"][:-1]:
                    self.assertEqual(k._schedule_run((events, cancelled), candidate, k._Meter()), expected)

    def test_replay_against_edit_history_sums(self):
        operations = (("add", 2), ("move", -1), ("undo", 1), ("undo", 9), ("reset", 0), ("query", 0))
        for commands in product(operations, repeat=4):
            history, expected = [], []
            for op, value in commands:
                if op in ("move", "add"):
                    history.append((op, value))
                elif op == "undo":
                    for _ in range(min(value, len(history))):
                        history.pop()
                elif op == "reset":
                    history.clear()
                expected.append((sum(x for t, x in history if t == "move"),
                                 sum(x for t, x in history if t == "add")))
            for candidate in k._CATALOG["replay"][:-1]:
                self.assertEqual(k._replay_run(commands, candidate, k._Meter()), tuple(expected))

    def test_snapshot_after_long_undo_then_branch(self):
        commands = tuple([("add", 1)]*20 + [("undo", 13)] + [("move", 2)]*9 + [("undo", 5), ("reset", 0)])
        self.assertEqual(k._replay_run(commands, "snapshot", k._Meter()), k._replay_oracle(commands))

    def test_workload_changes_which_correct_candidate_is_cheapest(self):
        for family in k.FAMILIES:
            winners = set()
            for index in range(40):
                task = k.make_task(family, "dev", index)
                outcomes = [k.evaluate(task, c, "stress") for c in k.candidates(task)[:-1]]
                winners.add(min(outcomes, key=lambda x: x["work_units"])["candidate"])
            self.assertGreaterEqual(len(winners), 2, family)

    def test_budget_does_not_execute_any_candidate_or_oracle(self):
        task = k.make_task("pathfinding", "dev", 0)
        with patch.dict(k._RUNNERS, {"pathfinding": lambda *a: self.fail("candidate executed")}), \
             patch.dict(k._ORACLES, {"pathfinding": lambda *a: self.fail("oracle executed")}):
            self.assertGreater(k.probe_budget(task, "stress")["work_units"], 0)

    def test_regeneration_is_exact_and_global_rng_independent(self):
        for family in k.FAMILIES:
            a = k.make_task(family, "dev", 7)
            k.make_task(family, "train", 2)
            b = k.make_task(family, "dev", 7)
            self.assertEqual(a, b)
            self.assertEqual(k.evaluate(a, "reference", "stress"), k.evaluate(b, "reference", "stress"))

    def test_roots_disjoint_and_public_brief_has_no_private_identifiers(self):
        roots = set()
        for family, split, index in product(k.FAMILIES, ("train", "dev"), range(16)):
            task = k.make_task(family, split, index)
            self.assertNotIn(task.root_id, roots)
            roots.add(task.root_id)
            public = task.public_brief()
            self.assertEqual(set(public), {"family", "objective", "candidates", "work_measure", "probes"})
            self.assertNotIn(task.root_id, json.dumps(public))

    def test_final_access_and_invalid_inputs_fail_closed(self):
        for split in ("final", "confirm", "test", "validation", ""):
            with self.assertRaises(ValueError):
                k.make_task("replay", split, 0)
        for index in (-1, True, 1.0):
            with self.assertRaises(ValueError):
                k.make_task("replay", "train", index)
        task = k.make_task("replay", "train", 0)
        for candidate, probe in (("external-code", "smoke"), ("reference", "final")):
            with self.assertRaises(ValueError):
                k.evaluate(task, candidate, probe)
        with self.assertRaises(ValueError):
            k.evaluate(replace(task, split="final"), "reference")

    def test_task_frozen_and_hashes_bind_probe_candidate_and_source(self):
        task = k.make_task("replay", "train", 0)
        with self.assertRaises(FrozenInstanceError):
            task.family = "collisions"
        a = k.evaluate(task, "reference", "smoke")
        b = k.evaluate(task, "variant_a", "smoke")
        c = k.evaluate(task, "reference", "stress")
        self.assertNotEqual(a["artifact_sha256"], b["artifact_sha256"])
        self.assertEqual(a["workload_sha256"], b["workload_sha256"])
        self.assertNotEqual(a["workload_sha256"], c["workload_sha256"])
        with patch.object(k.Path, "read_bytes", return_value=b"changed implementation"), \
             patch.dict(k._RUNNERS, {"replay": lambda *a: self.fail("drifted source executed")}):
            with self.assertRaisesRegex(ValueError, "source changed after import"):
                k.evaluate(task, "reference", "smoke")


if __name__ == "__main__":
    unittest.main()
