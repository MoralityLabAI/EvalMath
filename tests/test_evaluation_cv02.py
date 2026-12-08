from fractions import Fraction as F
import numpy as np
import pytest
from spiral_ln.evaluation_cv02 import (weights, coefficients, redundancy, gain_ratio,
    crossing, grouped_splits, Planner, preflight_advice, audit_extension)
from scripts.verify_evaluation_cv02 import schedules


def test_weighting():
    keys=[('a','0','0'),('a','0','1'),('a','1','0'),('b','1','0')]
    assert weights(keys,'root')==[F(1,8),F(1,8),F(1,4),F(1,2)]
    assert weights(keys,'split')==[F(1,4),F(1,4),F(1,4),F(1,4)]
    for m in ('root','row','split'): assert sum(weights(keys,m))==1


def test_overlap_coefficients():
    k=[('a','0','0'),('b','1','0')]; t={'0':['c','d'],'1':['c','e']}
    assert coefficients(k,t)[5]==F(3,8)


def test_paper_redundancy():
    x={'a':0,'b':1,'c':2}; y={'a':0,'b':2,'c':4}; z={'q':0}
    assert redundancy([x,y,z],.2)=={'eligible_pairs':1,'rho':.8,'omega':pytest.approx(.16)}
    assert redundancy([x,z],.2)['rho'] is None
    assert redundancy([x,x],.2)['rho']==1
    assert redundancy([x,{k:-v for k,v in x.items()}],.2)['rho']==-1


def test_gain_and_crossing():
    assert gain_ratio([[1,1],[2,2],[3,3]])==1
    assert gain_ratio([[1,3],[2,2],[3,1]]) is None
    assert crossing({10:1.,20:.5,40:.25},.4,10)==4
    assert crossing({10:1.,20:.5},.4,10) is None


def test_group_splits():
    strata={str(i):i%2 for i in range(20)}; s=grouped_splits(strata,20,42)
    assert s==grouped_splits(strata,20,42)
    for p in s.values():
        assert set(p['train']).isdisjoint(p['test'])
        assert len(p['test'])==4 and sum(strata[r] for r in p['test'])==2


def test_planner_and_floor():
    k,t,c=schedules(); p=Planner(k,t,c)
    assert p.rank==6
    assert p.decide(np.zeros(len(k)))['decision']=='REDESIGN_INTERVENTION'
    assert p.decide(np.ones(len(k)))['decision']=='PILOT_ONLY'
    with pytest.raises(ValueError): p.decide(np.ones(1))


@pytest.mark.parametrize('reasons,decision,action',[
 (['heldout_unsealed'],'REDESIGN_OR_PILOT_ONLY','PILOT_ONLY'),
 (['pilot_effect_not_above_mechanistic_variation_floor'],'REDESIGN_OR_PILOT_ONLY','REDESIGN_INTERVENTION'),
 (['confirmation_underpowered'],'REDESIGN_OR_PILOT_ONLY','ADD_FRESH_ROOTS'),
 (['sham_quantile_uncalibrated'],'REDESIGN_OR_PILOT_ONLY','ADD_FRESH_ROOTS'),
 ([], 'READY_FOR_CONFIRMATION','READY_FOR_CONFIRMATION')])
def test_preflight_gate(reasons,decision,action):
    r={'reasons':reasons,'decision':decision}; a=preflight_advice(r,{})
    assert a['allocation_decision']==action and r['decision']==decision
    if action=='ADD_FRESH_ROOTS': assert a['development_allocation']['decision']=='PILOT_ONLY'


def test_fit_seed_can_be_optimal():
    k,t,c=schedules(); c={a:(keys,train,1 if a=='ADD_FIT_SEEDS' else 10000) for a,(keys,train,_) in c.items()}
    p=Planner(k,t,c)
    assert p.ranking(np.array([0.,0.,16.,0.,0.,0.]))[0][0]=='ADD_FIT_SEEDS'


def test_complete_cv_spec():
    from spiral_ln.evaluation_cv02 import digest
    k,t,c=schedules(); dev=sorted(set().union(*map(set,t.values()),{r for keys,_,_ in c.values() for r,s,f in keys}))
    d=lambda train:digest({s:sorted(v) for s,v in train.items()})
    spec={'development_only':True,'provenance_verified':True,'cost_unit':'work','development_roots':dev,'confirmation_roots':['sealed'],
          'train_by_split':t,'training_manifest_sha256':d(t),
          'rows':[{'key':key,'effect':.3+.01*i} for i,key in enumerate(k)],
          'candidates':{a:{'keys':keys,'train_by_split':tr,'cost':cost,'training_manifest_sha256':d(tr)} for a,(keys,tr,cost) in c.items()}}
    result={'decision':'REDESIGN_OR_PILOT_ONLY','reasons':['confirmation_underpowered'],'mechanistic_variation_floor':.01}
    out=preflight_advice(result,spec)
    assert out['allocation_decision']=='ADD_FRESH_ROOTS'
    assert out['development_allocation']['decision'] in ('ADD_FRESH_ROOTS','ADD_FIT_SEEDS','RESAMPLE_SPLITS')
    spec['training_manifest_sha256']='bad'
    assert preflight_advice(result,spec)['development_allocation']['decision']=='PILOT_ONLY'
