"""Seeded synthetic calibration. Only the design arithmetic is exact."""
import hashlib
import json
import math
import random
from pathlib import Path
from fractions import Fraction as F
from spiral_ln.evaluation_cv import FACTORS, levels, projected_variance, allocate

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261207


def schedule():
    roots = [f'r{i}' for i in range(12)]
    return tuple((roots[(2*s+j)%12], f's{s}', str(f))
                 for s in range(5) for f in range(2) for j in range(4))


def plans(keys):
    fits = sorted({(s,f) for _,s,f in keys})
    root_splits = sorted({(r,s) for r,s,_ in keys})
    return {
        'ADD_FRESH_ROOTS': (keys+tuple(('fresh',s,f) for s,f in fits), 1),
        'ADD_FIT_SEEDS': (keys+tuple((r,s,'2') for r,s in root_splits), 1),
        'RESAMPLE_SPLITS': (keys+tuple((f'r{i}','s5',str(f)) for i in [0,1,10,11] for f in range(2)), 1),
    }


def panel(keys, variances, rng, gaussian):
    draws = [{} for _ in FACTORS]
    out = {}
    for k in keys:
        total = 0
        for i, name in enumerate(FACTORS):
            lev = levels(k)[i]
            if lev not in draws[i]:
                draws[i][lev] = (rng.gauss(0, math.sqrt(variances[name])) if gaussian
                                 else math.isqrt(variances[name])*rng.choice([-1,1]))
            total += draws[i][lev]
        out[k] = total
    return out


def run():
    rng = random.Random(SEED); keys = schedule(); candidates = plans(keys)
    results = []
    for dominant in FACTORS:
        v = {name: 16 if name == dominant else 1 for name in FACTORS}
        prior = projected_variance(keys, v)
        truth = {a: (prior-projected_variance(k,v))/cost for a,(k,cost) in candidates.items()}
        best = max(truth.values()); wins = 0; regrets = []; no_action = 0
        for _ in range(120):
            y = {k: x+30 for k,x in panel(keys,v,rng,False).items()}
            decision = allocate(y,candidates)['decision']
            if decision not in truth:
                no_action += 1
            actual = truth.get(decision,F(0))
            wins += actual == best
            regrets.append(float(best-actual))
        naive = F(sum(v.values()),len(keys)); rejected = [0,0]; ss = 0.0
        for _ in range(2000):
            y = panel(keys,v,rng,True); mean = sum(y.values())/len(keys); ss += mean**2
            for j, variance in enumerate([naive,prior]):
                rejected[j] += abs(mean)>1.959963984540054*math.sqrt(float(variance))
        results.append({'dominant':dominant,'true_variances':v,'true_mean_variance':str(prior),
                        'empirical_null_second_moment':round(ss/2000,6),
                        'oracle_best_actions':[a for a,g in truth.items() if g==best],
                        'oracle_gain_per_cost':{a:str(g) for a,g in truth.items()},
                        'planner_correct':wins,'planner_trials':120,'planner_no_action':no_action,
                        'mean_absolute_regret':round(sum(regrets)/120,6),
                        'null_trials':2000,'naive_known_marginal_rejections':rejected[0],
                        'oracle_known_covariance_rejections':rejected[1]})
    paths = ['src/spiral_ln/evaluation_cv.py','tests/test_evaluation_cv.py','scripts/verify_evaluation_cv.py']
    return {'schema':'EvalMath/CV-01/v1','evidence':'synthetic_model_only','seed':SEED,
            'design_rows':len(keys),'independent_root_labels':len({r for r,_,_ in keys}),
            'candidate_costs':'illustrative equal cost; real costs must be measured',
            'limits':'Independent additive factors, no training overlap or model execution; null tests use known variance, not the fitted planner. No confirmation authorization.',
            'source_sha256':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths},
            'results':results}


if __name__ == '__main__':
    print(json.dumps(run(),indent=2,sort_keys=True))
