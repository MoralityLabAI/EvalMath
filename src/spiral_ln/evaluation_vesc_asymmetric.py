"""VESC-12: exact asymmetric audits and replayable acquisition policies."""
from fractions import Fraction as F
from functools import cache
from itertools import combinations
from spiral_ln.evaluation_vesc_gym import roots

ALPHAS = (F(0), F(1, 5), F(1, 3), F(1, 2), F(1))
COSTS = (1, 2, 3)
ZERO = (F(0),)*3


def linear(a,b):
    a = [[F(x) for x in row]+[F(y)] for row,y in zip(a,b)]
    n = len(a)
    for i in range(n):
        j = next((j for j in range(i,n) if a[j][i]), None)
        if j is None:
            return None
        a[i],a[j] = a[j],a[i]
        a[i] = [x/a[i][i] for x in a[i]]
        for j in range(n):
            if j != i:
                c = a[j][i]
                a[j] = [x-c*y for x,y in zip(a[j],a[i])]
    return tuple(row[-1] for row in a)


@cache
def designs(costs,budget,alpha,uniform=False):
    """Exact vertices of the simplex constrained by per-item coverage."""
    m = len(costs)
    atoms = []
    for a in range(1,m+1):
        ss = tuple(combinations(range(m),a))
        fit = tuple(s for s in ss if sum(costs[i] for i in s)<=budget)
        if uniform:
            if len(fit)==len(ss):
                atoms.append(tuple((s,F(1,len(ss))) for s in ss))
        else:
            atoms.extend(((s,F(1)),) for s in fit)
    need = 1-alpha
    inc = [tuple(sum(p for s,p in atom if i in s) for i in range(m)) for atom in atoms]
    out = set()
    for k in range(1,min(len(atoms),m+1)+1):
        for support in combinations(range(len(atoms)),k):
            for active in combinations(range(m),k-1):
                p = linear([[1]*k]+[[inc[j][i] for j in support] for i in active], [1]+[need]*(k-1))
                if p is None or min(p)<0 or any(sum(q*inc[j][i] for j,q in zip(support,p))<need for i in range(m)):
                    continue
                dist = {}
                for j,q in zip(support,p):
                    if q:
                        for s,r in atoms[j]:
                            dist[s] = dist.get(s,F(0))+q*r
                out.add(tuple(sorted(dist.items())))
    return tuple(sorted(out))


def rank(v):
    return v[0],-v[1],-v[2]


def add(vs):
    vs = tuple(vs)
    return tuple(sum(v[i] for v in vs) for i in range(3))


class Oracle:
    def __init__(self,w,audit_costs=COSTS):
        self.w = w
        self.rows = tuple(w.rows())
        self.ids = tuple(range(len(self.rows)))
        self.menu = tuple(range(2*w.n+1))
        self.costs = w.costs()
        self.audit_costs = tuple(audit_costs)
        self.mass = sum(r[0] for r in self.rows)

    @cache
    def subset_value(self,ids,s,a):
        valid = risk = spend = 0
        cost = sum(self.audit_costs[j] for j in a)
        for i in ids:
            weight,z,_ = self.rows[i]
            spend += weight*cost
            if all(z[j] for j in a):
                k = sum(z[j] for j in s)
                valid += weight*k
                risk += weight*(k<len(s))
        return valid,risk,spend

    @cache
    def terminal(self,ids,b,alpha,uniform):
        best = ZERO,('stop',(),())
        for m in range(1,self.w.n+1):
            for s in combinations(range(self.w.n),m):
                for d in designs(tuple(self.audit_costs[j] for j in s),b,alpha,uniform):
                    mix = tuple((tuple(s[i] for i in a),p) for a,p in d)
                    v = tuple(sum(p*self.subset_value(ids,s,a)[i] for a,p in mix) for i in range(3))
                    if rank(v)>rank(best[0]):
                        best = v,('stop',s,mix)
        return best

    @cache
    def plan(self,ids,menu,b,alpha,uniform):
        best = self.terminal(ids,b,alpha,uniform)
        for j in menu:
            cost = self.costs[j]
            if cost+min(self.audit_costs)>b:
                continue
            children = []
            for o in (0,1):
                cell = tuple(i for i in ids if self.rows[i][2][j]==o)
                if cell:
                    v,t = self.plan(cell,tuple(k for k in menu if k!=j),b-cost,alpha,uniform)
                    children.append((o,v,t))
            v = add(x[1] for x in children)
            v = v[:2]+(v[2]+cost*sum(self.rows[i][0] for i in ids),)
            if rank(v)>rank(best[0]):
                best = v,('probe',j,tuple((o,t) for o,_,t in children))
        return best

    def replay(self,tree,budget,alpha):
        """Evaluate every supported latent row and audit draw independently."""
        vals = [F(0)]*3
        for w,z,obs in self.rows:
            t,b,used = tree,budget,set()
            while t[0]=='probe':
                _,j,branches = t
                assert j in self.menu and j not in used
                used.add(j)
                b -= self.costs[j]
                assert b>=0
                t = dict(branches)[obs[j]]
            _,s,mix = t
            assert len(set(s))==len(s) and all(0<=j<self.w.n for j in s)
            if not s:
                assert not mix
                vals[2]+=w*(budget-b)
                continue
            assert sum(p for _,p in mix)==1 and all(p>0 for _,p in mix)
            assert all(sum(p for a,p in mix if j in a)>=1-alpha for j in s)
            for a,p in mix:
                assert a and len(a)==len(set(a)) and set(a)<=set(s)
                cost = sum(self.audit_costs[j] for j in a)
                assert cost<=b
                vals[2]+=w*p*(budget-b+cost)
                if all(z[j] for j in a):
                    k=sum(z[j] for j in s)
                    vals[0]+=w*p*k
                    vals[1]+=w*p*(k<len(s))
        return tuple(vals)

    def clear(self):
        for f in (self.subset_value,self.terminal,self.plan):
            f.cache_clear()


def receipt():
    checks=0
    for costs in ((1,2,3),(1,1,1),(2,2,2),(1,3)):
        for b in range(1,sum(costs)+1):
            for alpha in ALPHAS:
                for uniform in (False,True):
                    ds=designs(costs,b,alpha,uniform)
                    for d in ds:
                        assert sum(p for _,p in d)==1 and all(p>0 for _,p in d)
                        assert all(sum(costs[i] for i in a)<=b for a,_ in d)
                        for k in range(1,len(costs)+1):
                            for bad in combinations(range(len(costs)),k):
                                assert sum(p for a,p in d if not set(a)&set(bad))<=alpha
                        checks+=1
                    if uniform:
                        assert not ds or designs(costs,b,alpha,False)
                        checks+=1
    assert designs((1,2,3),3,F(1,2),False) and not designs((1,2,3),3,F(1,2),True)
    assert not designs((2,2,2),3,F(1,2),False)
    checks+=2
    panels={}
    strict=0
    for split,ws in roots():
        sums={}
        for w in ws:
            g=Oracle(w)
            prev={}
            for b in (3,5,7):
                last=(F(0),F(0))
                for alpha in ALPHAS:
                    values=[]
                    for uniform in (True,False):
                        v,t=g.plan(g.ids,g.menu,b,alpha,uniform)
                        assert v==g.replay(t,b,alpha)
                        checks+=1
                        nv=tuple(x/g.mass for x in v)
                        assert 0<=nv[1]<=alpha and 0<=nv[2]<=b
                        checks+=1
                        values.append(nv)
                    u,a=values
                    assert a[0]>=u[0] and u[0]>=last[0] and a[0]>=last[1]
                    checks+=1
                    strict+=a[0]>u[0]
                    if b!=3:
                        assert u[0]>=prev[alpha][0] and a[0]>=prev[alpha][1]
                        checks+=1
                    prev[alpha]=last=(u[0],a[0])
                    sums.setdefault((b,alpha),[]).append((u,a))
            g.clear()
        panels[split]={str(b):{str(alpha):[[str(x/len(ws)) for x in add(v[i] for v in sums[b,alpha])] for i in (0,1)] for alpha in ALPHAS} for b in (3,5,7)}
    return dict(evidence='exact synthetic robust audit; no learned or real research result',checks=checks,strict_cells=strict,
                columns=['uniform','asymmetric'],metrics=['valid','bad_release','spend'],panels=panels)
