"""VESC-11: exact risk-constrained acquisition with frozen uniform audits."""
from fractions import Fraction as F
from functools import cache
from itertools import combinations, product
from math import comb, lcm
from spiral_ln.evaluation_vesc_gym import World, roots


AUDIT_COST = 2
ZERO = (0, 0)  # scaled, unnormalized (bad-release probability, valid releases)
ALPHAS = (F(0), F(1, 100), F(1, 20), F(1, 10), F(1, 3), F(1))


def hull(points):
    """Upper-left Pareto convex chain, sorted by increasing risk."""
    best = {}
    for r, u in points:
        best[r] = max(u, best.get(r, u))
    out = []
    for r, u in sorted(best.items()):
        if out and u <= out[-1][1]:
            continue
        while len(out) > 1:
            a, b = out[-2:]
            if (b[1]-a[1])*(r-b[0]) > (u-b[1])*(b[0]-a[0]):
                break
            out.pop()
        out.append((r,u))
    return tuple(out)


def sum_hulls(a, b):
    return hull((r+s,u+v) for r,u in a for s,v in b)


def at_risk(chain, cap):
    """Value allowing independent randomization of complete feasible policies."""
    if chain[0][0] > cap:
        raise ValueError('infeasible risk cap')
    for (r,u),(s,v) in zip(chain, chain[1:]):
        if cap < s:
            return F(u) + (cap-r)*F(v-u,s-r)
    return F(chain[-1][1])


class Frontier:
    def __init__(self, world):
        self.world = world
        self.rows = tuple(world.rows())
        self.ids = tuple(range(len(self.rows)))
        self.menu = tuple(range(2*world.n+1))
        self.costs = world.costs()
        self.scale = lcm(*(comb(m,a) for m in range(1,world.n+1) for a in range(1,m+1)))
        self.mass = sum(row[0] for row in self.rows)*self.scale

    @cache
    def split(self, ids, j):
        return tuple(cell for o in (0,1) if (cell := tuple(i for i in ids if self.rows[i][2][j] == o)))

    @cache
    def release(self, ids, s, a):
        m = len(s)
        factor = self.scale//comb(m,a)
        risk = utility = 0
        for i in ids:
            w,z,_ = self.rows[i]
            k = sum(z[j] for j in s)
            passing = w*comb(k,a)*factor
            risk += passing*(k<m)
            utility += passing*k
        return risk, utility

    @cache
    def terminal(self, ids, budget):
        return hull([ZERO]+[self.release(ids,s,a) for m in range(1,self.world.n+1)
                          for s in combinations(range(self.world.n),m)
                          for a in range(1,min(m,budget//AUDIT_COST)+1)])

    @cache
    def chain(self, ids, menu, budget):
        pts = list(self.terminal(ids,budget))
        for j in menu:
            cost = self.costs[j]
            if cost+AUDIT_COST <= budget:
                rest = tuple(k for k in menu if k!=j)
                acc = (ZERO,)
                for cell in self.split(ids,j):
                    acc = sum_hulls(acc,self.chain(cell,rest,budget-cost))
                pts.extend(acc)
        return hull(pts)

    @cache
    def robust(self, ids, menu, budget, alpha):
        """Uniform bound conditional on every frozen nonempty pool and its labels.

        Maximize valid releases over all mixtures of positive sample sizes whose
        mean size is >= m*(1-alpha), with a hard budget on every size.
        """
        best = F(0)
        for m in range(1,self.world.n+1):
            need = m*(1-alpha)
            limit = min(m,budget//AUDIT_COST)
            if limit < max(1,need):
                continue
            for s in combinations(range(self.world.n),m):
                # In (sample size, utility) space, intersect simplex with mean constraint.
                for a in range(1,limit+1):
                    u = self.release(ids,s,a)[1]
                    if a >= need:
                        best = max(best,u)
                    else:
                        for b in range(a+1,limit+1):
                            if b >= need:
                                v = self.release(ids,s,b)[1]
                                best = max(best, F(u)+(need-a)*F(v-u,b-a))
        for j in menu:
            cost = self.costs[j]
            if cost+AUDIT_COST <= budget:
                rest = tuple(k for k in menu if k!=j)
                best = max(best,sum(self.robust(cell,rest,budget-cost,alpha) for cell in self.split(ids,j)))
        return best

    def clear(self):
        for f in (self.split,self.release,self.terminal,self.chain,self.robust):
            f.cache_clear()


def explicit_release(gym, ids, s, a):
    r=u=F(0)
    audits = tuple(combinations(s,a))
    for i in ids:
        w,z,_ = gym.rows[i]
        k = sum(z[j] for j in s)
        for audit in audits:
            if all(z[j] for j in audit):
                r += F(w*(k<len(s))*gym.scale,len(audits))
                u += F(w*k*gym.scale,len(audits))
    return r,u


def brute(gym, ids, menu, budget):
    """Enumerate deterministic policy outcome pairs without convex pruning."""
    out = {ZERO}
    for m in range(1,gym.world.n+1):
        for s in combinations(range(gym.world.n),m):
            for a in range(1,min(m,budget//AUDIT_COST)+1):
                out.add(explicit_release(gym,ids,s,a))
    for j in menu:
        c = gym.costs[j]
        if c+AUDIT_COST <= budget:
            children = [brute(gym,cell,tuple(k for k in menu if k!=j),budget-c) for cell in gym.split(ids,j)]
            out.update((sum(v[0] for v in vs),sum(v[1] for v in vs)) for vs in product(*children))
    return out


def receipt():
    checks = 0
    for w in (World((1,3),1,(0,1)),World((2,2),2,(1,1)),World((3,1),3,(1,0))):
        g=Frontier(w)
        for m in (1,2):
            for s in combinations(range(2),m):
                for a in range(1,m+1):
                    assert g.release(g.ids,s,a)==explicit_release(g,g.ids,s,a)
                    checks+=1
        for b in range(2,6):
            ch=g.chain(g.ids,g.menu,b)
            assert ch==hull(brute(g,g.ids,g.menu,b))
            checks+=1
        g.clear()
    panels={}
    rows=[]
    for split,ws in roots():
        sums={}
        for w in ws:
            g=Frontier(w)
            vals={}
            previous=None
            for b in (3,5,7):
                ch=g.chain(g.ids,g.menu,b)
                prev=(F(0),F(0))
                for alpha in ALPHAS:
                    bayes=at_risk(ch,alpha*g.mass)/g.mass
                    robust=F(g.robust(g.ids,g.menu,b,alpha))/g.mass
                    assert 0<=robust<=bayes<=g.world.n
                    assert robust>=prev[0] and bayes>=prev[1]
                    if previous is not None:
                        assert robust>=previous[str(alpha)][0] and bayes>=previous[str(alpha)][1]
                        checks+=1
                    if alpha==1:
                        assert robust==bayes
                        checks+=1
                    checks+=2
                    prev=(robust,bayes)
                    vals.setdefault(str(b),{})[str(alpha)]=prev
                    x=sums.setdefault((b,str(alpha)),[F(0),F(0)])
                    x[0]+=robust
                    x[1]+=bayes
                previous=vals[str(b)]
            rows.append(dict(split=split,truth=w.truth,source=w.source,noise=w.noise,
                             values={b:{a:list(map(str,v)) for a,v in av.items()} for b,av in vals.items()}))
            g.clear()
        panels[split]={str(b):{str(a):list(map(str,(v/len(ws) for v in sums[b,str(a)]))) for a in ALPHAS} for b in (3,5,7)}
    return dict(evidence='exact finite synthetic frontier; uniform perfect audits; no learned or empirical scale result',
                checks=checks,columns=['poolwise_robust','episode_bayes'],panels=panels,rows=rows)
