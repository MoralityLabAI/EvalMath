"""VESC-14: exact nonadditive audit pricing and fixed-pool utility optimization."""
from fractions import Fraction as F
from itertools import combinations
from random import Random



def simplex(columns, rhs, objective):
    """Max c*x, Ax<=b, x>=0, b>=0. Exact Bland pivots and dual prices."""
    n, m = len(objective), len(rhs)
    tab = [[F(x) for x in row] + [F(i == j) for j in range(m)] + [F(b)]
           for i, (row, b) in enumerate(zip(columns, rhs))]
    obj = [-F(x) for x in objective] + [F(0)]*(m+1)
    basis = list(range(n, n+m))
    pivots = 0
    while True:
        j = next((j for j,x in enumerate(obj[:-1]) if x < 0), None)
        if j is None:
            break
        eligible = [i for i in range(m) if tab[i][j] > 0]
        if not eligible:
            raise ValueError('unbounded restricted master')
        i = min(eligible, key=lambda i: (tab[i][-1]/tab[i][j],basis[i]))
        row = [x/tab[i][j] for x in tab[i]]
        tab[i] = row
        for k, other in enumerate(tab):
            if k != i and other[j]:
                q = other[j]
                tab[k] = [x-q*z for x,z in zip(other,row)]
        q = obj[j]
        obj = [x-q*z for x,z in zip(obj,row)]
        basis[i] = j
        pivots += 1
    x = [F(0)]*n
    for i,j in enumerate(basis):
        if j<n:
            x[j]=tab[i][-1]
    y = tuple(obj[n:n+m])
    assert min(x)>=0 and min(y)>=0
    assert all(sum(a*v for a,v in zip(row,x))<=b for row,b in zip(columns,rhs))
    assert all(sum(row[j]*v for row,v in zip(columns,y))>=objective[j] for j in range(n))
    assert sum(a*b for a,b in zip(objective,x))==sum(a*b for a,b in zip(rhs,y))==obj[-1]
    return tuple(x),y,obj[-1],pivots


def affordable(costs,budget):
    return tuple(s for k in range(1,len(costs)+1) for s in combinations(range(len(costs)),k)
                 if sum(costs[i] for i in s)<=budget)


def mask(s):
    return sum(1<<i for i in s)


class Utility:
    """Mixture of weighted latent validity configurations, normalized exactly."""
    def __init__(self,n,scenarios):
        self.n=n
        self.scenarios=tuple((z,F(w)) for z,w in scenarios if w)
        assert self.scenarios and all(0<=z<1<<n and w>0 for z,w in self.scenarios)
        total=sum(w for _,w in self.scenarios)
        self.scenarios=tuple((z,w/total) for z,w in self.scenarios)
        self.weights=tuple(w*z.bit_count() for z,w in self.scenarios)
        self.good=tuple(sum(1<<j for j,(z,_) in enumerate(self.scenarios) if z&(1<<i)) for i in range(n))
        self.all=(1<<len(self.scenarios))-1
        self.cache={}

    def surviving(self, live):
        if live not in self.cache:
            self.cache[live]=sum((w for j,w in enumerate(self.weights) if live&(1<<j)),F(0))
        return self.cache[live]

    def __call__(self,s):
        live=self.all
        for i in s:
            live &= self.good[i]
        return self.surviving(live)


def price(costs,budget,utility,lam):
    """Exact nonadditive pricing; suffix additive DP + surviving scenario bound."""
    n=len(costs)
    assert len(lam)==n and min(lam)>=0
    order=sorted(range(n),key=lambda i:(lam[i]/costs[i],-i),reverse=True)
    cap=min(budget,sum(costs))
    dp=[[F(0)]*(cap+1) for _ in range(n+1)]
    for j in range(n-1,-1,-1):
        i=order[j]; c=costs[i]
        for b in range(cap+1):
            dp[j][b]=max(dp[j+1][b],lam[i]+dp[j+1][b-c] if c<=b else F(0))
    best=None
    visited=pruned=0
    def dfs(j,b,live,w,s):
        nonlocal best,visited,pruned
        visited+=1
        u=utility.surviving(live)
        if s:
            candidate=(u+w,tuple(sorted(s)))
            if best is None or candidate[0]>best[0]:
                best=candidate
        if j==n:
            return
        if best is not None and u+w+dp[j][b]<=best[0]:
            pruned+=1
            return
        i=order[j]
        if costs[i]<=b:
            dfs(j+1,b-costs[i],live&utility.good[i],w+lam[i],s+(i,))
        dfs(j+1,b,live,w,s)
    dfs(0,cap,utility.all,F(0),())
    return best,visited,pruned


def master(cols,utility,t,M):
    """Shifted dual. All affordable singletons must be seeded, plus a feasible mix."""
    n=utility.n
    matrix=[[int(i in a) for i in range(n)]+[-1] for a in cols]
    rhs=[M-utility(a) for a in cols]
    x,p,_,pivots=simplex(matrix,rhs,[t]*n+[-1])
    lam,eta=x[:-1],M+x[-1]
    mix={a:q for a,q in zip(cols,p) if q}
    best=max(cols,key=utility)
    assert utility(best)==M and sum(mix.values())<=1
    if sum(mix.values())<1:
        mix[best]=mix.get(best,F(0))+1-sum(mix.values())
    value=sum(q*utility(a) for a,q in mix.items())
    assert value==eta-t*sum(lam)
    assert all(sum(q for a,q in mix.items() if i in a)>=t for i in range(n))
    return value,lam,eta,tuple(sorted(mix.items())),pivots


def solve(costs,budget,utility,t,seed):
    """Optimize fixed-pool utility at coverage t using a supplied feasible seed.

    Seed support must be feasible for t; use VESC-13 or a constructive partition.
    No optimum claim is made for infeasible seeds or variable publication pools.
    """
    n=len(costs); t=F(t)
    assert n==utility.n and 0<=t<=1 and budget>=0 and all(c>0 for c in costs)
    seed=tuple(seed)
    assert seed and sum(p for _,p in seed)==1 and all(p>0 for _,p in seed)
    assert all(a and tuple(sorted(set(a)))==a and all(0<=i<n for i in a)
               and sum(costs[i] for i in a)<=budget for a,_ in seed)
    assert all(sum(p for a,p in seed if i in a)>=t for i in range(n))
    singles=[(i,) for i,c in enumerate(costs) if c<=budget]
    M=max(map(utility,singles))
    cols=list(dict.fromkeys(singles+[a for a,_ in seed]))
    visited=pruned=rounds=pivots=0
    while True:
        value,lam,eta,mix,p=master(cols,utility,t,M)
        result,v,k=price(costs,budget,utility,lam)
        visited+=v; pruned+=k; rounds+=1; pivots+=p
        assert result is not None
        q,a=result
        if q<=eta:
            assert all(sum(costs[i] for i in a)<=budget for a,_ in mix)
            assert sum(p for _,p in mix)==1
            assert q==eta
            return dict(value=value,mix=mix,lam=lam,eta=eta,columns=len(cols),rounds=rounds,
                        visited=visited,pruned=pruned,pivots=pivots)
        assert a not in cols
        cols.append(a)


def partition_seed(costs,budget):
    """Constructive seed; each item placed in exactly one feasible bin."""
    bins=[]
    for i,c in sorted(enumerate(costs),key=lambda x:(-x[1],x[0])):
        assert c<=budget
        for j,(a,used) in enumerate(bins):
            if used+c<=budget:
                bins[j]=(a+(i,),used+c)
                break
        else:
            bins.append(((i,),c))
    return tuple((tuple(sorted(a)),F(1,len(bins))) for a,_ in bins)


def scenario_world(n,seed,count=12):
    rng=Random(seed)
    # sparse explicit scenarios with common-mode shifts and unequal weights
    return Utility(n,[(sum(int(rng.randrange(5)<p)<<i for i in range(n)),rng.randint(1,9))
                      for p in (2,4) for _ in range(count//2)])


def count_subsets(costs,b):
    dp=[1]+[0]*b
    for c in costs:
        for j in range(b,c-1,-1):
            dp[j]+=dp[j-c]
    return sum(dp)-1


def receipt():
    checks=0; panels=[]
    for n in range(2,8):
        for seed in range(4):
            rng=Random(14000+n*10+seed)
            c=tuple(rng.randint(1,4) for _ in range(n)); b=max(max(c),sum(c)//2)
            u=scenario_world(n,seed+n*100)
            seedmix=partition_seed(c,b)
            for t in (F(0),F(1,len(seedmix))):
                result=solve(c,b,u,t,seedmix)
                cols=affordable(c,b)
                M=max(u((i,)) for i in range(n))
                full=master(cols,u,t,M)[0]
                assert result['value']==full
                checks+=1
                for lam in (result['lam'],tuple(F(rng.randrange(5),3) for _ in c)):
                    q,_,_=price(c,b,u,lam)
                    assert q[0]==max(u(a)+sum(lam[i] for i in a) for a in cols)
                    checks+=1
    # Distinct larger synthetic pools; t is the feasible partition coverage.
    for n in (8,12,16,20):
        rng=Random(14001+n)
        c=tuple(rng.randint(1,6) for _ in range(n)); b=max(max(c),sum(c)//2)
        u=scenario_world(n,14002+n)
        seedmix=partition_seed(c,b); t=F(1,len(seedmix))
        r=solve(c,b,u,t,seedmix)
        assert r['value']>=sum(p*u(a) for a,p in seedmix)
        checks+=1
        panels.append(dict(n=n,costs=c,budget=b,coverage=str(t),feasible_subsets=count_subsets(c,b),
                           value=str(r['value']),seed_value=str(sum(p*u(a) for a,p in seedmix)),
                           **{k:r[k] for k in ('columns','rounds','visited','pruned','pivots')},
                           mix=[[a,str(p)] for a,p in r['mix']],lam=list(map(str,r['lam'])),eta=str(r['eta'])))
    return dict(evidence='exact fixed-pool nonadditive utility on finite synthetic scenario mixtures',checks=checks,panels=panels)


if __name__=='__main__':
    import json
    print(json.dumps(receipt(),sort_keys=True,indent=2))
