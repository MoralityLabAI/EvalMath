from fractions import Fraction as F
from itertools import combinations
import pytest
from spiral_ln.evaluation_vesc_gym import Gym, World, explicit_release, receipt, roots
from spiral_ln.evaluation_vesc_episode import Episode


def test_receipt():
    r = receipt()
    assert r['checks'] == 1128
    assert len(r['rows']) == 24
    assert r['summaries']['confirmation']['memory']['strict_utility_roots'] == 12


def test_split_and_release():
    splits = [set(ws) for _,ws in roots()]
    assert len(splits[0]) == len(splits[1]) == 12 and not splits[0] & splits[1]
    gym = Gym(World((1,2,3),2,(1,0,1)))
    for k in range(4):
        for s in combinations(range(3),k):
            assert gym.release(gym.ids,s) == explicit_release(gym,gym.ids,s)


def test_episode_cost_freeze_and_hidden_interface():
    world = World((1,2,3),2,(1,0,1))
    episode = Episode(world,5,11,22)
    assert 'latent_seed' not in episode.public() and 'truth' not in episode.public().keys()
    assert episode.probe(0) in (0,1)
    with pytest.raises(ValueError):
        episode.probe(0)
    with pytest.raises(ValueError):
        episode.probe(4)  # target costs 3, reserve 2, remaining 4
    with pytest.raises(ValueError):
        episode.submit((0,0))
    result = episode.submit((2,0))
    assert result['frozen_submission'] == (0,2)
    assert result['audited'] in (0,2) and result['spend'] == 3
    assert result['utility'] == result['valid']-2*result['invalid']
    assert episode.public()['closed'] and episode.public()['actions'] == []
    with pytest.raises(ValueError):
        episode.submit((1,))
    with pytest.raises(ValueError):
        episode.probe(1)


def test_audit_rejects_entire_pool():
    # All labels invalid or all valid: deterministic boundary controls.
    for truth in (0,4):
        episode = Episode(World((truth,truth,truth),0,(0,0,0)),2,1,2)
        r = episode.submit((0,1,2))
        assert r['passed'] == bool(truth)
        assert r['released'] == ((0,1,2) if truth else ())
        assert r['valid'] == (3 if truth else 0)
        assert r['invalid'] == 0
