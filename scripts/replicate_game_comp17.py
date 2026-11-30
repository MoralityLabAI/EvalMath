"""Fresh confirmation panel with the frozen GAME-COMP-17 development fit."""
import argparse, hashlib, json, multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import game_comp17 as g


def main():
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);p.add_argument('--workers',type=int,default=4);a=p.parse_args()
    dev=a.directory/'dev.json';g.MODELS,g.KEYS=g.fit(json.loads(dev.read_text())['roots'])
    jobs=[(r,j,f) for r in (2,3,5) for j in (3,4) for f in g.CONF]
    with ProcessPoolExecutor(max_workers=a.workers,mp_context=mp.get_context('fork')) as pool:
        results=list(pool.map(g.confirm_job,jobs))
    out=dict(roots=results,price=g.PRICE,training_sha256=hashlib.sha256(dev.read_bytes()).hexdigest(),source_sha256=hashlib.sha256(Path(g.__file__).read_bytes()).hexdigest(),replication_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (a.directory/'replication.json').write_text(json.dumps(out,separators=(',',':'))+'\n')

if __name__=='__main__':main()
