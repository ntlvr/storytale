"""Single-process time check. Run after bench40.py 39,40 from hroniki."""
from collections import Counter
import gc
from pathlib import Path
import sys
from time import perf_counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from bench40 import SEEDS,read
from bench39 import world
from verify40 import csvfile

if __name__=='__main__':
    rows=[['seed','single','two_workers','events']]
    for s in SEEDS:
        baseline=read(40,s)
        gc.collect()
        start=perf_counter()
        w=world(s,100,40)
        w.run()
        end=perf_counter()
        assert len(w.log)-1==baseline['events']
        assert Counter(e.kind for e in w.log[1:])==baseline['kinds']
        rows.append([s,round(end-start,3),baseline['seconds'],len(w.log)-1])
        print(*rows[-1],flush=True)
        del w
    csvfile('speed.csv',rows)
