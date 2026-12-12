"""Post-hoc forced-initiation control isolates the trained halting gate."""
import json,sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import game_comp36 as m

def main(p):
    fit=json.loads((p/'fit36.json').read_text());models,cal,held=m.train_models(fit['records']);assert cal==fit['calibration'] and held==fit['held'];m.ARMS=('forced_full','forced_halt');roots=json.loads((p/'manifest36.json').read_text())['roots'];rows=[]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for row in pool.map(m.evaluate,[(r,models,cal) for r in roots]):rows.append(row)
    m.g.dump(p/'forced36.json',rows)
if __name__=='__main__':main(Path(sys.argv[1]))
