"""Frozen journals -> miracle graph -> blind short-form desk. No simulator hooks."""
from pathlib import Path
import sys,json,gc,zlib,pickle
from concurrent.futures import ProcessPoolExecutor,as_completed
from types import SimpleNamespace
from collections import Counter,defaultdict
from engine.journal import digest

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'checks233'
TEMP=ROOT/'__pycache__'/'corpus233'
TRAIN=range(24201,24217)
SAMPLE=range(24301,24341)
FUTURE=range(24401,24441)
PREVIOUS=range(23701,23706)
def read(p):
    return json.loads(p.read_bytes())
def save(p,d):
    p.write_text(d if isinstance(d,str) else json.dumps(d,ensure_ascii=False,indent=1),encoding='utf8')
def history():
    data={}
    for p in (ROOT/'checks14').glob('[0-9]*.json'):
        if p.stem.isdigit():
            a=read(p)['info']
            data[13,int(p.stem)]=(a['years'],a['sha256'])
    for issue,stage,key in [(20,19,'worlds'),(22,22,'draw')]:
        seeds={s['seed'] for s in read(ROOT/f'checks{issue}'/'evidence.json')}
        for a in read(ROOT/f'checks{issue}'/'stats.json')[key]:
            if a['seed'] in seeds:
                data[stage,a['seed']]=(100,a['checksum'])
    for seed in PREVIOUS:
        data[23,seed]=(100,read(ROOT/'checks23'/'worlds'/f'23-{seed}.json')['checksum'])
    return data
def corpus():
    return {(23,i):(100,'') for i in [*TRAIN,*SAMPLE]}|history()
def cached(key):
    return TEMP/('%d-%d.bin'%key)
def fetch(key):
    return pickle.loads(zlib.decompress(cached(key).read_bytes()))
def generate(pair):
    key,(years,expected)=pair
    if cached(key).exists():
        return
    gc.collect()
    from packs.fantasy.base.courage import world
    from packs.fantasy.telling.russian import Reader
    stage,seed=key
    w=world(seed,years,stage).run()
    check=digest(w)
    if expected:
        assert expected==check,(key,expected,check)
    names=Reader(w).names
    people={i:SimpleNamespace(id=i,name=names[i],female=x.female,job=w.d.JOBS[x.job][x.female],
                  parents=x.parents,born=x.born,death=x.death,beast=x.beast)
            for i,x in w.p.items()}
    sample=SimpleNamespace(seed=seed,stage=stage,log=w.log,p=people,checksum=check)
    blob=pickle.dumps(sample,protocol=5)
    cached(key).write_bytes(zlib.compress(blob,1))
    return len(w.log)
def batch(work,jobs,workers):
    with ProcessPoolExecutor(workers) as pool:
        pending={pool.submit(work,item):item for item in jobs}
        for f in as_completed(pending):
            try:
                yield pending[f],f.result()
            except Exception:
                import traceback
                print(traceback.format_exc(),flush=True)
                raise
def main():
    TEMP.mkdir(exist_ok=True,parents=True)
    OUT.mkdir(exist_ok=True)
    if sys.argv[1]=='cache':
        for (key,_),n in batch(generate,corpus().items(),5):
            print(key,n,flush=True)
    else:
        process(sys.argv[1])
def scan(key):
    from packs.fantasy.search.wonder233 import Atlas,kind
    gc.collect()
    w=fetch(key)
    a=Atlas(w)
    c,g=a.search()
    counts=Counter(kind(e) for e in a.roots)
    raw=(c,g,counts)
    analysis_file(key).write_bytes(zlib.compress(pickle.dumps(raw,protocol=5),1))
    return len(g)
def analysis_file(key):
    return TEMP/('graph-%d-%d.bin'%key)
def results(key):
    return pickle.loads(zlib.decompress(analysis_file(key).read_bytes()))
def process(mode):
    from packs.fantasy.search.wonder233 import train
    if mode in ('learn','scan','search','archive'):
        keys=list(history()) if mode=='archive' else [(23,i) for i in ([*TRAIN,*SAMPLE] if mode=='scan' else TRAIN if mode=='learn' else SAMPLE)]
        for k,n in batch(scan,keys,5):
            print(k,n,flush=True)
        if mode in ('scan','learn'):
            save(OUT/'frequencies.json',train([results((23,i)) for i in TRAIN]))
    else:
        from rounds.publish233 import publish
        if mode!='publish':
            raise ValueError(mode)
        publish()
if __name__=='__main__':
    main()
