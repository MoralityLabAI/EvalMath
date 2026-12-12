"""Generate root-disjoint LDT-COMP-01 prompts and exact gold; stdlib only."""
import argparse
import json
import random
from fractions import Fraction as F
from pathlib import Path
import evaluation_ldt_comp as oracle

SPLITS={'train':range(16),'dev':range(16,24),'heldout':range(24,32)}


def episode(root):
    r=random.Random(20261129+root)
    b,c=r.randint(3,12),r.randint(1,3)
    q=F(r.randint(0,20),20)
    lo,hi=sorted([F(r.randint(0,20),20) for _ in range(2)])
    a=F(r.randint(10,20),20); m,k=r.randint(10,100)*10,r.randint(1,10)
    t=F(r.randint(1,9),10); fee=r.randint(1,10); loss=r.randint(20,100)
    pi=[(root//2)%2,root%2]
    values=[r.randint(-9,9) for _ in range(3)]
    est=[v+r.randint(-3,3) for v in values]
    scale=r.randint(1,8); probe_cost=F(r.randint(1,8),8)
    tests=[[0,0,1,1],[0,1,0,1]]; prior=[F(1,4)]*4
    gains=[-4*scale,4*scale,4*scale,-4*scale] if root%2 else [-4*scale,-4*scale,-4*scale,8*scale]
    def add(family,question,data,answer):
        return ({'id':f'ldt01-{root:02d}-{family}','root':root,'family':family,
                 'question':question,'input':data,
                 'response_contract':'Return JSON with answer (array of canonical rational strings or specified labels) and explanation (text with assumptions and derivation).'},
                {'id':f'ldt01-{root:02d}-{family}','answer':[str(x) for x in answer]})
    yield add('sibling','For a donation game, the declared shared edit changes opponent cooperation probability by q. Return cooperate-minus-defect expected utility.',{'b':b,'c':c,'q':str(q)},[oracle.sibling(q,b,c)])
    yield add('robust','Given a coupling interval, compute minimax-regret external lottery over fixed cooperative and defective endpoints. Return cooperation probability then worst-case regret; choose cooperation on all-zero ties.',{'b':b,'c':c,'q_lo':str(lo),'q_hi':str(hi)},oracle.robust_binary(b*lo-c,b*hi-c))
    yield add('newcomb','Symmetric predictor accuracy applies to policy edits. Physical action edit leaves box contents fixed. Return one-box-minus-two-box utility for policy edit then physical edit.',{'accuracy':str(a),'prize':m,'extra':k},oracle.newcomb(a,m,k))
    yield add('xor','Independent termite state T and pay-policy Z. Letter arrives iff T xor Z. Termite loss is fixed; paying occurs only if letter arrives. Return pay-minus-refuse differences under ex ante policy edit, physical act given letter, and evidence given letter.',{'termite_prior':str(t),'pay_prior':'1/2','fee':fee,'loss':loss},oracle.xor_blackmail(t,F(1,2),loss,fee))
    yield add('transparent','B=1 means full; A=1 means one box. A=policy[B]; a perfect predictor requires B=A. Return all fixed-point B values in ascending order (possibly empty).',{'policy':pi},oracle.transparent(pi))
    yield add('contrast','Return true values relative to first intervention, then maximum absolute pairwise contrast error of estimate.',{'true':values,'estimate':est},[*oracle.signature(values),oracle.contrast_error(values,est)])
    yield add('probe','Four equally likely hypotheses; gain is U(C)-U(D). Tests are deterministic, usable once, cost paid per test. Return maximum expected net value over D baseline then first action (C, D, or zero-based test index); ties favor stopping then lowest test index.',{'gains':gains,'tests':tests,'costs':[str(probe_cost)]*2},oracle.optimal_probe(prior,gains,tests,[probe_cost]*2))
    yield add('identification','U fair, S independent Bernoulli(q), q unknown in [0,1]. Z=U; A=Z; B=Z if S else U. Given the natural joint distribution and both physical do(A) distributions, return the smallest and largest compatible P(B=1|do(Z=1))-P(B=1|do(Z=0)).',{'natural':['1/2','0','0','1/2'],'do_A_0':['1/2','1/2','0','0'],'do_A_1':['0','0','1/2','1/2']},[0,1])


def generate(destination):
    destination.mkdir(parents=True,exist_ok=True)
    for split,roots in SPLITS.items():
        rows=[row for root in roots for row in episode(root)]
        for kind,i in [('public',0),('gold',1)]:
            (destination/f'{split}.{kind}.jsonl').write_text(''.join(json.dumps(row[i],sort_keys=True)+'\n' for row in rows))
    ids=[row[0]['id'] for roots in SPLITS.values() for root in roots for row in episode(root)]
    assert len(ids)==len(set(ids))==256
    return {s:len(roots)*8 for s,roots in SPLITS.items()}


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('destination',type=Path); args=p.parse_args()
    print(json.dumps(generate(args.destination)))
