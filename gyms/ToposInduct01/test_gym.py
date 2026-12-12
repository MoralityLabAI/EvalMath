import tempfile
import unittest
from pathlib import Path
from itertools import product
import json
import gym


class ToposTests(unittest.TestCase):
    def test_catalog(self):
        c = gym.catalog()
        self.assertGreater(len(c), 16)
        self.assertEqual(len(c), len({gym.signature(e, 3) for e in c}))
        self.assertTrue(all(gym.cost(e) <= 2 for e in c))

    def test_independent_interpreters(self):
        labels = ("q", "z", "a", "t")
        u = frozenset(labels)
        for e in gym.catalog():
            for a, b in product(range(16), repeat=2):
                v = gym.set_eval(e, gym.to_set(a, labels), gym.to_set(b, labels), u)
                self.assertEqual(gym.to_mask(v, labels), gym.bit_eval(e, a, b, 15))

    def test_identification_and_active_queries(self):
        for i in range(16):
            r = gym.make_root("dev", i)
            self.assertEqual(gym.version_space(r, range(64)), [r["target"]])
            self.assertTrue(gym.verify_transfer(r, r["target"]))
            self.assertFalse(gym.verify_transfer(r, None))
            chosen = gym.active_support(r, r["support"][:3], 4)
            self.assertEqual(len(chosen), len(set(chosen)))
            self.assertIn(r["target"], gym.version_space(r, chosen))
            self.assertLessEqual(len(chosen), 7)
        with self.assertRaises(ValueError):
            gym.make_root("confirm", 0)

    def test_library_and_sham(self):
        prefix = gym.fit_library([gym.make_root("train", i) for i in range(64)])
        self.assertGreater(len(prefix), 0)
        for i in range(3):
            sham = gym.sham_library(prefix, i)
            self.assertFalse(set(prefix) & set(sham))
            self.assertEqual([gym.cost(gym.catalog()[j]) for j in prefix],
                             [gym.cost(gym.catalog()[j]) for j in sham])
            self.assertEqual(sorted(gym.order_with(sham)), list(range(len(gym.catalog()))))
        root = gym.make_root("dev", 1)
        self.assertEqual(gym.infer(root, [], [], 0), (None, 0))
        for n in gym.BUDGETS:
            _, inspected = gym.infer(root, root["support"][:n], gym.order_with(prefix))
            self.assertLessEqual(inspected, gym.SEARCH_CAP)

    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            gym.run(path)
            r = json.loads((path/"receipt.json").read_text())
            p = json.loads((path/"preflight_input.json").read_text())
            self.assertEqual(len(r["rows"]), 64 * 3)
            self.assertEqual(len(p["pilot"]), 64)
            self.assertFalse(p["heldout_sealed"])
            records = [json.loads(s) for s in (path/"train_verified.jsonl").read_text().splitlines()]
            self.assertEqual(len(records), r["n_verified_train_records"])
            self.assertTrue(all(x["split"] == "train" and x["verification"]["passed"] for x in records))


if __name__ == "__main__":
    unittest.main()
