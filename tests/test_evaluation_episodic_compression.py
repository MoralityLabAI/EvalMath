from spiral_ln.evaluation_episodic_compression import insert, read, receipt


def test_noop_keeps_original_time():
    r = []
    for t,v in enumerate(['a','a','b']):
        insert(r, ('key',v,t), 'change_fifo', 4)
    assert len(r)==2
    assert read(r,'key',1)=='a'
    assert read(r,'key',2)=='b'


def test_current_first_eviction():
    r=[]
    for t,(k,v) in enumerate([('a',1),('b',2),('a',3),('c',4)]):
        insert(r,(k,v,t),'current_first',3)
    assert read(r,'a')==3 and read(r,'b')==2 and read(r,'c')==4
    assert read(r,'a',0) is None


def test_census():
    r=receipt()
    assert r['rows']==5760 and r['lossless_streams']==384
    assert len(r['summary'])==45
    assert all(x['changed']<=x['raw'] for x in r['savings'])
    assert r['neural_results'] is None
    assert all(x['historical']==128 for x in r['summary'] if x['policy']=='anchor_checkpoint')
