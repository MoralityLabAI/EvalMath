from fractions import Fraction
import pytest
from spiral_ln.evaluation_episodic_binding import audit, receipt, worlds


def test_exact_fibres():
    for k in range(1, 6):
        _, result = audit(k)
        assert result["a_only"] == result["b_only"] == result["none"] == Fraction(1, k)
        assert result["both"] == result["query_cue_and_b"] == 1


def test_receipt():
    r = receipt()
    assert sum(row["worlds"] for row in r["rows"]) == 15017
    assert r["neural_results"] is None
    assert len(r["source_sha256"]) == 64


@pytest.mark.parametrize("k", [0, 6])
def test_bounds(k):
    with pytest.raises(ValueError):
        list(worlds(k))
