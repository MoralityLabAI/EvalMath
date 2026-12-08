from fractions import Fraction as F
from itertools import product, combinations
import pytest
from spiral_ln.evaluation_cv import (FACTORS, CELLS, levels, pair_cell,
    design_coefficients, projected_variance, estimate_components, audit_manifest, allocate)


def design():
    return tuple((r, s, f) for s, roots in [('s0', ['a','b']), ('s1', ['b','c'])]
                 for f in ['0','1'] for r in roots)


def test_exact_coefficients():
    k = design()
    assert design_coefficients(k) == dict(zip(FACTORS, map(F, ['3/8','1/2','1/4','1/4','1/8'])))
    assert projected_variance(k, dict.fromkeys(FACTORS, 1)) == F(3,2)


def test_covariance_oracle():
    k = design()
    v = dict(zip(FACTORS, [1,2,3,4,5]))
    oracle = sum(sum(v[name] for name, a, b in zip(FACTORS, levels(i), levels(j)) if a == b)
                 for i, j in product(k, repeat=2))/F(len(k)**2)
    assert projected_variance(k, v) == oracle


@pytest.mark.parametrize('factor', FACTORS)
def test_moments_exact_in_expectation(factor):
    k = design(); i = FACTORS.index(factor)
    cells = {levels(x)[i] for x in k}
    # Enumerate independent Rademacher signs for each level of one component.
    means = dict.fromkeys(FACTORS, F(0))
    for signs in product([-1,1], repeat=len(cells)):
        values = dict(zip(sorted(cells), signs))
        fit = estimate_components({x: values[levels(x)[i]] for x in k})
        for name in FACTORS:
            means[name] += fit['raw'][name]/2**len(cells)
    assert means == {name: F(name == factor) for name in FACTORS}


def test_manifest_and_leakage():
    k = design(); train = {'s0':['c'], 's1':['a']}
    assert audit_manifest(k, train, 'abc', 'z')['observed_groups'] == 3
    with pytest.raises(ValueError): audit_manifest(k, train, 'abc', 'b')
    with pytest.raises(ValueError): audit_manifest(k, {'s0':['a'], 's1':['a']}, 'abc', 'z')
    with pytest.raises(ValueError): audit_manifest(k[:-1], train, 'abc', 'z')


def test_missing_support_and_duplicates():
    k = design()
    with pytest.raises(ValueError): estimate_components({x: 1 for x in k if x[2]=='0'})
    with pytest.raises(ValueError): design_coefficients(k+(k[0],))


def test_zero_pilot_stays_closed():
    assert allocate(dict.fromkeys(design(), 0), {})['decision'] == 'REDESIGN_INTERVENTION'
    assert allocate(dict.fromkeys(design(), 1), {})['decision'] == 'PILOT_ONLY'


def test_root_dominated_allocation():
    k = design()
    y = {x: {'a':1,'b':2,'c':3}[x[0]] for x in k}
    fresh = k+tuple(('d', s, f) for s,f in sorted({(s,f) for _,s,f in k}))
    seeds = k+tuple((r,s,'2') for r,s in sorted({(r,s) for r,s,_ in k}))
    result = allocate(y, {'ADD_FRESH_ROOTS':(fresh,1), 'ADD_FIT_SEEDS':(seeds,1)})
    assert result['decision'] == 'ADD_FRESH_ROOTS'
    assert result['evidence'] == 'EXPLORATORY_ALLOCATION_ONLY'
    with pytest.raises(ValueError): allocate(y, {'RESAMPLE_SPLITS':(fresh,1)})
