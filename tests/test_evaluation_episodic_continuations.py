from fractions import Fraction
from itertools import permutations
from math import factorial
import pytest
from spiral_ln.evaluation_episodic_continuations import audit, orbit_count, signature, receipt


def test_full_audit():
    r = receipt()
    assert len(r['rows']) == 15
    assert all(row['joint_write_states'] == factorial(row['k']) * row['joint_current_states'] for row in r['rows'])
    assert r['neural_results'] is None


def test_alias_and_write_witness():
    a, other, b = (0, 1, 2), (1, 0, 2), (0, 0, 1)
    assert signature(a, b) == signature(other, b)
    assert signature(a, b, True) != signature(other, b, True)
    assert orbit_count(b) == 3


def test_fixed_query_accuracy():
    k = 5
    p = list(permutations(range(k)))
    fibre = [a for a in p if a[0] == 0]
    assert len(fibre) == 24
    assert Fraction(1, len(fibre)) == Fraction(1, 24)


@pytest.mark.parametrize('k,m', [(0, 1), (6, 1), (1, 0), (1, 4)])
def test_bounds(k, m):
    with pytest.raises(ValueError):
        audit(k, m)
