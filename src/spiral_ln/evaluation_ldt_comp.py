"""LDT-COMP-01: finite exact intervention contracts, no neural claims."""
from fractions import Fraction as F
from itertools import product
from functools import lru_cache
import json
import hashlib
from pathlib import Path


def signature(values):
    return tuple(v - values[0] for v in values)


def regret(values):
    return tuple(max(values) - v for v in values)


def contrast_error(a, b):
    d = [x-y for x,y in zip(a,b)]
    return max(d)-min(d)


def sibling(q, benefit, cost):
    """Difference U(cooperate)-U(defect) under declared endpoint edits."""
    return benefit*q-cost


def robust_binary(lo, hi):
    """External lottery over two fixed intervention endpoints; minimax regret."""
    lo, hi = F(lo), F(hi)
    if lo > hi:
        raise ValueError('reversed interval')
    if lo >= 0:
        return F(1), F(0)
    if hi <= 0:
        return F(0), F(0)
    return hi/(hi-lo), -lo*hi/(hi-lo)


def agreement_witness(q):
    """U~Bernoulli(1/2), S~Bernoulli(q), Z=U, A=Z, B=Z if S else U."""
    q = F(q)
    if not 0 <= q <= 1:
        raise ValueError('q must be a probability')
    def joint(edit=None, value=None):
        out = [F(0)]*4
        for u,s in product(range(2), repeat=2):
            w = (q if s else 1-q)/2
            z = value if edit=='Z' else u
            a = value if edit=='A' else z
            b = z if s else u
            out[2*a+b] += w
        return tuple(out)
    def p_b(law):
        return law[1]+law[3]
    return (joint(),joint('A',0),joint('A',1),
            p_b(joint('Z',1))-p_b(joint('Z',0)))


def newcomb(accuracy, prize, extra):
    """Symmetric predictor accuracy under policy edit; fixed box under act edit."""
    return prize*(2*F(accuracy)-1)-extra, -extra


def xor_blackmail(termite_prior, pay_prior, loss, fee):
    """Letter iff T xor policy-to-pay. T independent of policy in prior."""
    r,p = F(termite_prior),F(pay_prior)
    if not 0<r<1 or not 0<p<1:
        raise ValueError('positive support required')
    # Pay-minus-refuse: policy ex ante, physical act given receipt, evidence given receipt.
    return (-fee*(1-r), -fee, loss-fee)


def transparent(policy):
    """A=1 means one box, B=1 means full; perfect predictor imposes B=A."""
    return tuple(b for b in (0,1) if policy[b]==b)


def optimal_probe(prior, gains, tests, costs):
    """Finite Bayesian experiment selection; deterministic tests, additive cost.

    Prior and gains index hypotheses; gains are U(C)-U(D). Each test is a
    vector of outcomes. Stop value uses D as zero; action-independent offsets
    cancel by iterated expectation. Tests are available once, in any order.
    """
    prior=tuple(map(F,prior)); gains=tuple(map(F,gains)); costs=tuple(map(F,costs))
    if sum(prior)!=1 or min(prior)<0 or any(c<0 for c in costs):
        raise ValueError('invalid probability/cost')
    @lru_cache(None)
    def solve(support, remaining):
        mass=sum(prior[i] for i in support)
        gain=sum(prior[i]*gains[i] for i in support)/mass
        best=(max(F(0),gain), 'C' if gain>0 else 'D')
        for t in remaining:
            groups={}
            for i in support:
                groups.setdefault(tests[t][i],[]).append(i)
            if len(groups)==1:
                continue
            val=-costs[t]
            for group in groups.values():
                group=tuple(group)
                val+=sum(prior[i] for i in group)/mass*solve(group,tuple(j for j in remaining if j!=t))[0]
            if val>best[0]:
                best=(val,t)
        return best
    return solve(tuple(i for i,p in enumerate(prior) if p),tuple(range(len(tests))))


def verify():
    counts={}
    grid=list(product(range(-2,3),repeat=3))
    n=0; sharp=False
    for a,b in product(grid,repeat=2):
        assert (signature(a)==signature(b))==(regret(a)==regret(b))
        err=contrast_error(a,b)
        for j,v in enumerate(b):
            if v==max(b):
                r=regret(a)[j]
                assert r<=err
                sharp |= (r==err and err>0)
                n+=1
    assert sharp
    counts['contrast_optimizer_checks']=n
    counts['quotient_pairs']=len(grid)**2
    # Every q has identical observational and physical-action distributions.
    ref=agreement_witness(F(0))[:3]
    for k in range(101):
        q=F(k,100)
        assert agreement_witness(q)==(*ref,q)
    counts['indistinguishable_models']=101
    # Independent exhaustive rational lottery-grid lower bound; analytic endpoint equalization.
    n=0
    for i,j in product(range(-8,9),repeat=2):
        if i>j: continue
        lo,hi=F(i),F(j); p,r=robust_binary(lo,hi)
        def risk(x): return max(x*max(-lo,0),(1-x)*max(hi,0))
        assert risk(p)==r
        for k in range(101):
            assert risk(F(k,100))>=r; n+=1
    counts['lottery_grid_checks']=n
    assert [len(transparent(pi)) for pi in product(range(2),repeat=2)]==[1,2,0,1]
    counts['transparent_policies']=4
    assert newcomb(F(9,10),1000,1)==(799,-1)
    assert xor_blackmail(F(1,4),F(1,2),1000,1)==(F(-3,4),-1,999)
    # Independent bit tests: neither alone resolves parity; together do.
    prior=[F(1,4)]*4; gains=[-4,4,4,-4]
    assert optimal_probe(prior,gains,[],[])==(0,'D')
    assert optimal_probe(prior,gains,[[0,0,1,1]],[1])==(0,'D')
    assert optimal_probe(prior,gains,[[0,0,1,1],[0,1,0,1]],[F(1,2)]*2)==(1,0)
    # Branch-dependent information: only pay for second test if needed.
    gains=[-4,-4,-4,8]
    value,first=optimal_probe(prior,gains,[[0,0,1,1],[0,1,0,1]],[F(1,2)]*2)
    assert (value,first)==(F(5,4),0)
    counts['probe_fixtures']=4
    return {'evidence':'finite exact checks; no neural inference or logical counterfactual semantics inferred',
            'checks':counts,'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'witness':{'same_laws':[list(map(str,x)) for x in ref], 'q_range':['0','1'],
                       'b':5,'c':1,'optimal_external_lottery':[str(x) for x in robust_binary(F(-1),F(4))]},
            'probe':{'parity_joint_net_value':'1','branch_dependent_net_value':'5/4'}}


if __name__=='__main__':
    print(json.dumps(verify(),indent=2))
