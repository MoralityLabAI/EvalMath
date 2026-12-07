from dataclasses import replace
from fractions import Fraction as Q
from functools import lru_cache
import unittest

from spiral_ln.harness_risk import ARMS, Case, COSTS, census, solve, summarize


def oracle(case, arm):
    """Unnormalized-mass recursion with separate observation implementation."""
    states = ((0,0),(0,1),(1,0),(1,1))
    start = tuple((case.prior if x else 1-case.prior)*(case.common if f else 1-case.common) for x,f in states)
    allowed = {'stop': (), 'certificate': (4,), 'aware_no_cert': (0,1,2,3)}.get(arm, tuple(range(5)))
    def channel(x,f,j,z):
        if j==4: return Q(int(x==z))
        if j==3: return Q(1,4)+Q(1,2)*(x==z)
        if arm=='naive':
            error=case.common*(1-case.noise)+(1-case.common)*case.noise
            return error if x!=z else 1-error
        return case.noise if (x+f)%2!=z else 1-case.noise
    @lru_cache(None)
    def value(weights, remaining, cap):
        mass=sum(weights)
        if not mass: return Q(0)
        if arm!='stop' and (arm!='certificate' or 4 not in remaining) and min(sum(weights[:2]),sum(weights[2:])) <= case.risk*mass:
            return Q(0)
        options=[case.traffic*mass]
        for j in remaining:
            if COSTS[j]>cap: continue
            tail=tuple(k for k in remaining if k!=j)
            children=[tuple(w*channel(x,f,j,z) for w,(x,f) in zip(weights,states)) for z in (0,1)]
            options.append(COSTS[j]*mass+sum(value(child,tail,cap-COSTS[j]) for child in children))
        return min(options)
    return value(start,allowed,case.cap)


class RiskTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=census('audit')

    def test_oracle_and_accounting(self):
        for name,c,r in self.rows:
            for a in ARMS:
                v=r[a]
                self.assertEqual(v['nominal_total'],oracle(c,a),name)
                self.assertEqual(v['total'],v['acquisition']+v['residual'])
                self.assertLessEqual(v['peak'],c.cap)
                self.assertLessEqual(v['false_auth'],v['compile_mass'])
                if a!='naive': self.assertEqual(v['total'],v['nominal_total'])

    def test_risk(self):
        for name,c,r in self.rows:
            for a in ('stop','aware','aware_no_cert','certificate'):
                self.assertLessEqual(r[a]['worst_leaf_error'],c.risk,name)
                self.assertLessEqual(r[a]['false_auth'],c.risk*r[a]['compile_mass'],name)
                self.assertEqual(r[a]['violating_mass'],0)
            self.assertEqual(r['certificate']['false_auth'],0)
            self.assertLessEqual(r['aware']['total'],r['aware_no_cert']['total'])
            self.assertLessEqual(r['aware']['total'],r['certificate']['total'])

    def test_shared_fault(self):
        c=Case(Q(1,2),Q(1,5),Q(0),Q(1,20),12,3)
        r=solve(c)
        self.assertEqual(Q(1,5)**3/(Q(1,5)**3+Q(4,5)**3),Q(1,65))
        self.assertEqual((r['naive']['total'],r['naive']['false_auth'],r['naive']['violating_mass']),(3,Q(1,5),1))
        self.assertEqual(r['aware']['total'],12)
        r=solve(replace(c,cap=4))
        self.assertEqual((r['aware']['first'],r['aware']['total'],r['aware']['false_auth']),(('probe',4),4,0))

    def test_boundaries(self):
        c=Case(Q(1,2),Q(0),Q(0),Q(0),8,1)
        r=solve(c)
        self.assertEqual((r['aware']['total'],r['aware']['false_auth']),(1,0))
        self.assertEqual(r['certificate']['total'],8)
        self.assertEqual(solve(replace(c,cap=0))['aware']['total'],8)
        self.assertEqual(solve(replace(c,traffic=0))['aware']['total'],0)
        self.assertEqual(solve(replace(c,prior=Q(1),cap=0))['aware']['total'],0)
        with self.assertRaises(ValueError): solve(replace(c,cap=-1))

    def test_census(self):
        s=summarize(self.rows)
        self.assertEqual(len(self.rows),len({n for n,_,_ in self.rows}))
        self.assertEqual(len(self.rows),288)
        self.assertEqual([s[a]['total'] for a in ARMS],['2496','2224169/2000','3182873/2500','7490349/5000','1728'])
        self.assertEqual([s[a]['risk_violations'] for a in ARMS],[0,59,0,0,0])
        self.assertEqual(s['naive']['max_leaf_error'],'1/2')


if __name__=='__main__': unittest.main()
