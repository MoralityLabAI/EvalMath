from spiral_ln.evaluation_episodic_retention import Memory, run, receipt


def test_coalescing_loses_history():
    m = Memory('coalesce', 2)
    m.write(('s','loc','k'), 'old', 0)
    m.write(('s','loc','k'), 'new', 1)
    assert m.occupancy() == 1
    assert m.read(('s','loc','k')) == 'new'
    assert m.read(('s','loc','k'), 0) is None


def test_fifo_and_append():
    for p in ('fifo','append_reference'):
        m = Memory(p, 1)
        m.write(('a',), 1, 0)
        m.write(('b',), 2, 1)
        assert m.read(('a',)) == (1 if p == 'append_reference' else None)


def test_census():
    r = receipt()
    assert r['rows'] == 5120
    assert len(r['summary']) == 40
    for row in r['summary']:
        if row['policy'] == 'append_reference':
            assert row['full'] == row['historical'] == '1'
        if row['policy'] == 'coalesce' and row['cap'] == 64:
            assert row['full'] == '1' and row['historical'] == '0'
