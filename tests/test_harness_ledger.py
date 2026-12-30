from fractions import Fraction as Q
from itertools import product
import unittest
from spiral_ln.harness_ledger import ARMS, MODELS, SCHEDULES, census, solve, summarize, bound


def brute(schedule, models, eps, cap, price):
    """Enumerate complete plans; independent set-based accounting, no DP."""
    best=len(schedule)
    for plan in product(('fallback','use','certify'),repeat=len(schedule)):
        paid=price*plan.count('certify')
        cost=paid+plan.count('fallback')
        if paid>cap or cost>=best: continue
        certs=set(); exposed=set(); uses=0
        for k,a in zip(schedule,plan):
            if a=='fallback': continue
            if a=='certify': certs.add(k)
            if k not in certs: exposed.add(k)
            uses+=1
        if all((1-q)**len(exposed)*(1-p)**uses>=1-eps for q,p in models): best=cost
    return best


class LedgerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.rows=list(census('audit'))

    def test_census(self):
        s=summarize(self.rows)
        self.assertEqual(len(self.rows),216)
        self.assertEqual([s[a]['cost'] for a in ARMS],[1296,970,710,710,1212,700])
        self.assertEqual([s[a]['violating_cells'] for a in ARMS],[0,0,0,0,0,7])
        for _,e,r in self.rows:
            self.assertLessEqual(r['joint']['cost'],min(r[a]['cost'] for a in ARMS if a!='stale'))
            self.assertTrue(all(r[a]['worst']<=e for a in ARMS if a!='stale'))

    def test_independent_optimum(self):
        for name,e,r in self.rows:
            _,s,m,cap,*_,price=name.split('/')
            self.assertEqual(r['joint']['cost'],brute(SCHEDULES[int(s)],MODELS[int(m)],e,int(cap),int(price)),name)

    def test_persistent_and_transient(self):
        q=Q(1,20); s=SCHEDULES[0]
        self.assertEqual(solve(s,((q,Q(0)),),q,0,2,'joint')['cost'],0)
        self.assertEqual(solve(s,((q,Q(0)),),q,0,2,'per_use')['cost'],5)
        self.assertEqual(solve(s,((Q(0),q),),q,0,2,'joint')['cost'],5)

    def test_revocation(self):
        s=SCHEDULES[2]; m=((Q(1,5),Q(0)),)
        a=solve(s,m,Q(0),2,2,'joint'); b=solve(s,m,Q(0),2,2,'stale')
        self.assertEqual((a['cost'],a['worst'],b['cost'],b['worst'],b['stale_uses']),(5,0,2,Q(1,5),3))
        with self.assertRaises(ValueError): solve(('a1','a0'),m,Q(0),2,2,'joint')

    def test_off_grid(self):
        m=((Q(1,20),Q(1,20)),); s=('a0','a0'); e=Q(29,200)
        a=solve(s,m,e,0,2,'joint'); b=solve(s,m,e,0,2,'domain_union')
        self.assertEqual((a['cost'],a['worst'],b['cost']),(0,Q(1141,8000),1))

    def test_boundary_and_history(self):
        m=((Q(1,20),Q(0)),)
        # Exposure remains even if the key is subsequently certified.
        self.assertEqual(bound(m,1,1,2,'joint'),Q(1,20))
        self.assertEqual(solve((),m,Q(0),0,2,'joint')['cost'],0)
        self.assertEqual(solve(('a0',),((Q(0),Q(0)),),Q(0),0,2,'joint')['cost'],0)
        self.assertEqual(solve(('a0',),((Q(0),Q(1)),),Q(0),3,2,'joint')['cost'],1)
        with self.assertRaises(ValueError): solve(('a0',),m,Q(0),-1,2,'joint')


if __name__=='__main__': unittest.main()
