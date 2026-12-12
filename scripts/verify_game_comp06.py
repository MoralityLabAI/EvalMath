"""Independent bitwise audit of GAME-COMP-06 packed confirmation traces."""
import argparse, collections, gzip, hashlib, json
from pathlib import Path

A=tuple((op,i,j) for op in ('xor','swap') for i in range(6) for j in range(6)
        if i!=j and (op=='xor' or i<j))


def replay(x,w):
    b=[int(bool(x&(1<<i))) for i in range(6)]
    for a in w:
        op,i,j=A[a]
        if op=='xor':b[i]=(b[i]+b[j])%2
        else:b[i],b[j]=b[j],b[i]
    return b


def observed(x,w,qs):
    b=replay(x,w);s=sum(v<<i for i,v in enumerate(b))
    return sum(replay(s,qw)[i]<<k for k,(qw,i,_) in enumerate(qs))


def verify(path):
    receipt=json.loads(path.read_text());trace=path.with_suffix('.jsonl.gz')
    assert hashlib.sha256(trace.read_bytes()).hexdigest()==receipt['trace_sha256']
    totals=collections.defaultdict(collections.Counter);paired={};records=0
    with gzip.open(trace,'rt') as f:
        for line in f:
            r=json.loads(line);records+=1;rank=r['rank'];q=r['q'];eq=r['eq'];key=f"r{rank}/{r['arm']}";tot=totals[key]
            coeff=[sum(v<<i for i,v in enumerate(a)) for a in r['alpha']]
            span={0}
            for _,_,v in q:span|={s^v for s in span}
            assert len(span)==1<<rank
            for w,i,v in q+eq:
                assert v==sum(replay(1<<j,w)[i]<<j for j in range(6))
            for j,(_,_,v) in enumerate(eq):
                assert r['span'][j]==(v in span)
                if v in span:
                    x=0
                    for k,(_,_,u) in enumerate(q):
                        if coeff[j]>>k&1:x^=u
                    assert x==v
            for idx,(s,d,c,cf,b,p,bc,pc,mask) in enumerate(zip(*(r[k] for k in ('source','donor','clean','cf','base','pred','bc','pc','mask')))):
                assert observed(s,r['prefix'],eq)==c and observed(d,r['prefix'],eq)==cf
                assert observed(s,r['prefix'],q)^observed(d,r['prefix'],q)==mask
                assert sum(a!=b for a,b in zip(replay(s,r['prefix']),replay(d,r['prefix'])))==1
                e=bc^pc^mask;tot['basis_errors']+=e.bit_count();tot['basis_bits']+=rank
                for j,a in enumerate(coeff):
                    if not r['span'][j]:continue
                    c0=(b>>j&1)^((a&bc).bit_count()&1);c1=(p>>j&1)^((a&pc).bit_count()&1)
                    ce=c0^c1;be=(a&e).bit_count()&1;t=(b^p^c^cf)>>j&1
                    assert t==ce^be
                    tot.update(identity_checks=1,clean_inconsistent=c0,edited_inconsistent=c1,
                               continuation_only=int(ce and not be),basis_only=int(be and not ce),cancellation=ce&be,transport_errors_in_span=t)
                if r['arm']=='free':
                    pair=(r['root'],r['depth'],rank,idx);assert pair not in paired
                    paired[pair]=(s,d,c,cf,b,p)
    for key,c in totals.items():
        for k,v in c.items():assert v==receipt['confirm']['totals'][key][k],(key,k,v,receipt['confirm']['totals'][key][k])
    return receipt,totals,paired,records


def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);a=p.parse_args();runs={};counts=collections.Counter();common=collections.defaultdict(collections.Counter)
    for path in sorted(a.directory.glob('706*.json')):
        r,t,paired,records=verify(path);runs[r['seed'],r['arm']]=paired
        counts.update(files=1,records=records,identity_checks=sum(c['identity_checks'] for c in t.values()))
    assert len(runs)==6
    for seed in sorted({s for s,_ in runs}):
        p=runs[seed,'plain'];q=runs[seed,'consistent'];assert p.keys()==q.keys()
        for key,(s,d,c,cf,b,yp) in p.items():
            ss,dd,cc,ccf,bb,yq=q[key];assert (s,d,c,cf)==(ss,dd,cc,ccf)
            eligible=~(b^c)&~(bb^c)&((1<<48)-1);changed=c^cf;aff=eligible&changed;unaff=eligible&~changed
            m=common[str(key[2])];m.update(affected=aff.bit_count(),unaffected=unaff.bit_count(),
                 plain_affected=(aff&~(yp^cf)).bit_count(),consistent_affected=(aff&~(yq^cf)).bit_count(),
                 plain_unaffected=(unaff&~(yp^cf)).bit_count(),consistent_unaffected=(unaff&~(yq^cf)).bit_count(),
                 joint_eligible=int(bool(aff)),plain_joint=int(bool(aff) and not (eligible&(yp^cf))),
                 consistent_joint=int(bool(aff) and not (eligible&(yq^cf))))
    print(json.dumps(dict(audit=counts,common_clean_support=common),indent=2))
if __name__=='__main__':main()
