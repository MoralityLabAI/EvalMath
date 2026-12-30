from fractions import Fraction as Q
from functools import lru_cache
import unittest
from spiral_ln.harness_budget import Case, cases, census, solve, summarize, ARMS


def independent_optimum(case):
    """Unnormalized world-mass recurrence; includes even uninformative probes."""
    def parity(w,m):
        return sum(bool(w & m & (1<<i)) for i in range(3)) % 2
    @lru_cache(None)
    def oracle(worlds, remaining, budget):
        mass = sum(case.weights[w] for w in worlds)
        stop = mass*sum(v for m,v in case.edges if len({parity(w,m) for w in worlds})>1)
        opts = [Q(stop)]
        for j in remaining:
            mask,c,p = case.probes[j]
            if c>budget: continue
            tail = tuple(k for k in remaining if k!=j)
            v = Q(c*mass)
            if p<1: v += (1-p)*oracle(worlds,tail,budget-c)
            if p:
                for z in (0,1):
                    child = tuple(w for w in worlds if parity(w,mask)==z)
                    if child: v += p*oracle(child,tail,budget-c)
            opts.append(v)
        return min(opts)
    return oracle(tuple(range(8)),tuple(range(len(case.probes))),case.cap)/sum(case.weights)


class BudgetTests(unittest.TestCase):
    def test_independent_oracle(self):
        for name,case in cases('audit'):
            r=solve(case)
            self.assertEqual(r['bellman']['total'],independent_optimum(case),name)
            for arm in ARMS:
                self.assertLessEqual(r[arm]['peak'],case.cap,name)
                self.assertLessEqual(r['bellman']['total'],r[arm]['total'],name)
                self.assertEqual(r[arm]['total'],r[arm]['acquisition']+r[arm]['residual'])

    def test_complementarity(self):
        c=Case((1,)*8,((3,5),),((1,1,Q(1)),(2,1,Q(1))),2)
        r=solve(c)
        self.assertEqual((r['myopic']['total'],r['bellman']['total']),(5,2))
        self.assertEqual(r['bellman']['peak'],2)
        c=Case(c.weights,c.edges,tuple((m,k,Q(1,2)) for m,k,_ in c.probes),2)
        r=solve(c)
        self.assertEqual((r['information']['total'],r['bellman']['total']),(Q(23,4),5))

    def test_economic_stop(self):
        c=Case((1,)*8,((1,1),),((1,2,Q(1)),),2)
        r=solve(c)
        self.assertEqual((r['information']['total'],r['bellman']['total']),(2,1))
        self.assertEqual(r['bellman']['first'],(-1,))

    def test_boundary(self):
        for edges,probes,cap in [((),(),0),(((1,0),),((1,1,Q(1)),),3),(((1,5),),((1,1,Q(0)),),3),(((1,5),),((1,1,Q(1)),),0),(((1,1),),((1,1,Q(1)),),1)]:
            c=Case((1,)*8,edges,probes,cap)
            r=solve(c)
            self.assertEqual(r['bellman']['first'],(-1,))
            self.assertEqual(r['bellman']['total'],independent_optimum(c))
        with self.assertRaises(ValueError): solve(Case((1,)*8,(),((1,0,Q(1)),),2))

    def test_census(self):
        rows=census('audit'); s=summarize(rows)
        self.assertEqual(len(rows),len({name for name,_ in rows}))
        self.assertEqual(len(rows),288)
        self.assertEqual([s[a]['total'] for a in ARMS],['4320','49371/16','2787','5287/2','9737/4'])
        self.assertEqual([s[a]['worse_than_stop'] for a in ARMS],[0,82,58,0,0])
        self.assertEqual(s['myopic']['strictly_worse_than_optimal'],80)


if __name__=='__main__': unittest.main()
