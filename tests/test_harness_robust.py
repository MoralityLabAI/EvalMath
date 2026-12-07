from fractions import Fraction as Q
import unittest
from spiral_ln.harness_robust import ARMS, SCENARIOS, census, solve, summarize


class RobustTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(census('audit'))

    def test_census_and_replay(self):
        self.assertEqual(len(self.rows), len({n for n, *_ in self.rows}))
        self.assertEqual(len(self.rows), 108)
        for _, cap, eps, traffic, r in self.rows:
            for a in ARMS:
                self.assertLessEqual(r[a]['cost'], sum(traffic))
                self.assertTrue(all(v['peak'] <= cap for v in r[a]['reports']))
                self.assertTrue(all(v['wrong'] <= v['worst'] for v in r[a]['reports']))
                if a in ('joint', 'union', 'certificate'):
                    self.assertTrue(all(v['worst'] <= eps and not v['violating_mass'] for v in r[a]['reports']))
                if a == 'certificate':
                    self.assertTrue(all(v['wrong'] == 0 for v in r[a]['reports']))

    def test_nested_policy_costs(self):
        for _, _, _, _, r in self.rows:
            self.assertLessEqual(r['joint']['cost'], r['union']['cost'])
            self.assertLessEqual(r['joint']['cost'], r['certificate']['cost'])
            self.assertLessEqual(r['edgewise']['cost'], r['joint']['cost'])

    def test_common_mode(self):
        r = solve(SCENARIOS[0], (10, 10), Q(1, 20), 2)
        self.assertEqual(r['joint']['cost'], 2)
        self.assertEqual(r['union']['cost'], 11)
        self.assertEqual(r['joint']['reports'][1]['worst'], Q(1, 20))

    def test_independent_noise(self):
        r = solve(SCENARIOS[1], (10, 10), Q(1, 20), 2)
        self.assertEqual(r['edgewise']['reports'][1]['worst'], 1-Q(19, 20)**2)
        self.assertEqual(r['edgewise']['reports'][1]['violating_mass'], 1)
        self.assertEqual(r['joint']['cost'], 11)

    def test_boundaries(self):
        r = solve(SCENARIOS[2], (10, 10), Q(0), 0)
        self.assertTrue(all(r[a]['cost'] == 20 for a in ARMS))
        r = solve(SCENARIOS[2], (10, 10), Q(0), 6)
        self.assertEqual(r['certificate']['cost'], 6)
        self.assertTrue(all(v['worst'] == 0 for v in r['joint']['reports']))
        r = solve(SCENARIOS[2], (0, 0), Q(0), 6)
        self.assertTrue(all(r[a]['cost'] == 0 for a in ARMS))

    def test_totals(self):
        s = summarize(self.rows)
        self.assertEqual([s[a]['cost'] for a in ARMS], ['1296', '486', '392449/600', '445249/600', '418849/600', '999'])
        self.assertEqual([s[a]['violating_cells'] for a in ARMS], [0, 45, 18, 0, 0, 0])


if __name__ == '__main__':
    unittest.main()
