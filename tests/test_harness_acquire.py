from dataclasses import replace
from fractions import Fraction as Q
from math import comb, factorial
from pathlib import Path
import tempfile
import unittest

from spiral_ln.harness_acquire import experiment, hypotheses, partition_score, retain
from spiral_ln.harness_native import FAMILIES, fixture, git, run


class AcquisitionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = experiment(include_rows=True)

    def test_aliases_and_typed_partition(self):
        row = {'action': ('equal', 1, 1), 'bindings': {'value': 1, 'expected': 1, 'other': True}}
        h = hypotheses([row])
        self.assertEqual(len(h), 4)
        self.assertEqual(partition_score(h, row['bindings']), 0)
        preview = dict(row['bindings'], expected=2)
        self.assertEqual(partition_score(h, preview), 6)
        self.assertEqual(retain(h, {'bindings':preview,'action':('equal',1,2)}), (('value','expected'),))
        self.assertEqual(partition_score((), preview), 0)
        self.assertEqual(hypotheses([]), ())

    def test_active_and_passive(self):
        for pool in self.result['pools']:
            self.assertEqual(pool['final_hypotheses'], 1)
            self.assertEqual(pool['active_callbacks'], 3)
            self.assertEqual(pool['active'][0]['separated_pairs'], 6)
            # Independent combinatorial count: place two separators among six slots.
            hist = {3*k:comb(6-k,1)*factorial(2)*factorial(4) for k in range(1,6)}
            self.assertEqual(pool['passive_histogram'], hist)
            self.assertEqual(Q(pool['passive_mean_callbacks']), Q(7))

    def test_graph_and_audit(self):
        self.assertEqual(len(self.result['positive_graph']), 3)
        self.assertEqual(len(self.result['active_graph']), 6)
        self.assertEqual(len(self.result['traces']['audit']), 288)
        for a, n in [('callback',168),('positive',144),('learned',132),('static',132)]:
            t = self.result['totals'][a]
            self.assertEqual((t['callbacks'],t['tools'],t['stops'],t['complete'],t['correct']), (n,108,60,12,72))

    def test_accounting(self):
        e = self.result['economics']
        self.assertEqual(sum(e['passive_total_histogram'].values()), factorial(6)**3)
        self.assertEqual(Q(sum(k*v for k,v in e['passive_total_histogram'].items()), factorial(6)**3), Q(21))
        self.assertEqual((e['active_net_incremental'],e['passive_mean_net_incremental']), (3,'-9'))
        self.assertEqual((e['active_net_full'],e['passive_mean_net_full']), (9,'-3'))
        self.assertEqual(e['active_clean_break_even_vs_callback'], 14)

    def test_unseen_mismatches(self):
        graph = dict(self.result['active_graph'])
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)/'objects.git'; git(repo,'init','--bare','--object-format=sha1')
            for family, expected in [('hash','1'*64),('sum',-3),('certificate',False)]:
                task = replace(fixture(repo,family,'audit',5),expected=expected)
                a = run(repo,task,'callback')
                b = run(repo,task,'learned',graph)
                self.assertEqual(a['trace'], b['trace'])
                self.assertEqual((b['complete'],b['skips'],b['tools']), (0,2,3))


if __name__ == '__main__': unittest.main()
