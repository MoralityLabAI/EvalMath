import unittest
from spiral_ln.harnessgym import (ARMS, FAULTS, WORKFLOWS, Context, action, callback,
                                  census, compile_graph, guarded, mutate, receipt)


class HarnessGymTests(unittest.TestCase):
    def test_clean(self):
        for family in WORKFLOWS:
            for step, name in enumerate(WORKFLOWS[family]):
                c = Context(family, 'boundary', step)
                self.assertTrue(guarded(c, receipt(c), name))
                self.assertEqual(callback(c, receipt(c)), action(c, name))
                self.assertFalse(guarded(c, receipt(c), 'other'))

    def test_mutations(self):
        for family in WORKFLOWS:
            c = Context(family, 'boundary', 1)
            for fault in FAULTS[1:]:
                changed, observed = mutate(c, receipt(c), fault)
                self.assertFalse(guarded(changed, observed, WORKFLOWS[family][1]), fault)
                self.assertIsNone(callback(changed, observed), fault)

    def test_graph_scope(self):
        graph = compile_graph()
        self.assertEqual(len(graph), 12)
        self.assertNotIn(('corpus', 0), graph)

    def test_census(self):
        rows, totals, frozen = census('audit')
        self.assertEqual(len(rows), 128 * len(ARMS))
        self.assertEqual(len({(r['root'], r['fault'], r['arm']) for r in rows}), len(rows))
        self.assertEqual(frozen, census('dev')[2])
        for arm in ARMS[:3]:
            self.assertEqual(totals[arm]['correct'], 128)
            self.assertEqual(totals[arm]['completed_clean'], 8)
            self.assertEqual(totals[arm]['violations'], 0)
        self.assertEqual(totals['callback']['callbacks'], 272)
        self.assertEqual(totals['handwritten']['skips'], 152)
        self.assertEqual(totals['learned']['skips'], 114)
        self.assertEqual(totals['receipt_only_sham']['violations'], 78)


if __name__ == '__main__':
    unittest.main()
