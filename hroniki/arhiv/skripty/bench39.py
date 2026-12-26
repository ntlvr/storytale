"""Парные прогоны мира, без вызова поиска. Сырые журналы остаются локально."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import perf_counter
import gzip
import json
import pickle
import sys

from packs.fantasy.courage21 import world
from packs.fantasy.russian import Reader
from run import digest

OLD = list(range(883001, 883004))
NEW = list(range(19673201, 19673221))
CACHE = Path('__pycache__/world39')


def sample(job):
    stage, seed, tag = job
    start = perf_counter()
    w = world(seed, 100, stage)
    w.run()
    seconds = round(perf_counter() - start, 3)
    living = [x for x in w.p.values() if x.alive and not x.beast]
    result = dict(seed=seed, stage=stage, seconds=seconds, people=len(living),
                  cash=sum(x.money for x in living), empty=sum(x.money==0 for x in living),
                  events=len(w.log)-1, kinds=Counter(e.kind for e in w.log[1:]))
    stock=w.reconcile()
    result.update(civilians=stock['civil'], soldiers=stock['troops'],
                  provincial=sum(p.money for p in w.provinces.values()),
                  treasury=sum(g.treasury for g in w.g.values()))
    if seed in OLD:
        result['digest'] = digest(w)
    if stage >= 39:
        from packs.fantasy import anatomy, forms
        from packs.fantasy.audit23 import replay
        replay(w)
        anatomy.audit(w)
        forms.audit(w)
    names = Reader(w).names
    p = {i:(names[i],x.female,x.beast,x.parents,getattr(x,'occupations',[]),x.born,x.death)
         for i,x in w.p.items()}
    CACHE.mkdir(exist_ok=True, parents=True)
    dest = CACHE / f'{tag}{stage}-{seed}'
    with gzip.open(dest.with_suffix('.gz'), 'wb', compresslevel=1) as f:
        pickle.dump((p,w.log),f,protocol=5)
    dest.with_suffix('.json').write_text(json.dumps(result),encoding='utf8')
    return (stage,seed,seconds,len(living),len(w.log)-1,result['kinds']['hex'])


def load(stage, seed, tag=''):
    with gzip.open(CACHE / f'{tag}{stage}-{seed}.gz','rb') as f:
        return pickle.load(f)


if __name__=='__main__':
    versions=[int(s) for s in sys.argv[1].split(',')]
    seeds={'old':OLD,'new':NEW,'all':OLD+NEW,'one':OLD[:1]}[sys.argv[2]]
    tag=sys.argv[3] if len(sys.argv)>3 else ''
    with ProcessPoolExecutor(4) as pool:
        for row in pool.map(sample,[(v,s,tag) for s in seeds for v in versions]):
            print(row,flush=True)
