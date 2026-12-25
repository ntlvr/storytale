"""Paired comparison on immutable, shared stage-23 journals."""
from round233 import ROOT,TEMP,batch,cached,generate,scan,fetch,results,read,save,TRAIN,SAMPLE,OUT as BASE
from pathlib import Path
from hashlib import sha256
from collections import Counter
import random,sys,json,time
from validate233 import locked

OUT=ROOT/'checks234'
WORLDS=tuple(range(24501,24521))

def prepare(i):
    key=(23,i)
    generate((key,(100,'')))
    return scan(key)

def baseline(i):
    from packs.fantasy.wonder233 import rank
    model=read(BASE/'frequencies.json')
    seen=set()
    valid=[]
    for s in rank(results((23,i))[1],model):
        key=(s['hero'],s['witness'],tuple(s['actions']),s['finish'])
        if key not in seen and s['beats']>=7:
            valid.append(s)
        seen.add(key)
    return valid

def main(mode):
    locked()
    TEMP.mkdir(exist_ok=True,parents=True)
    if mode=='prepare':
        for seed,_ in batch(prepare,WORLDS,4):
            print(seed,flush=True)
    else:
        execute(mode)

def compute(seed):
    from packs.fantasy.drama234 import candidates
    w=fetch((23,seed))
    t=time.perf_counter()
    stories=candidates(w)
    save(TEMP/f'drama-{seed}.json',stories)
    return len(stories),round(time.perf_counter()-t,2)

def training():
    from packs.fantasy.drama234 import frequencies
    for seed,n in batch(compute,TRAIN,4):
        print(seed,n,flush=True)
    save(OUT/'model.json',frequencies([read(TEMP/f'drama-{i}.json') for i in TRAIN]))
def execute(mode):
    if mode=='train':
        training()
    else:
        from contest234 import select,seal
        if mode=='select':
            select()
        elif mode=='seal':
            seal()
        elif mode=='publish':
            from publish234 import publish
            publish()
        else:
            raise ValueError(mode)
if __name__=='__main__':
    main(sys.argv[1])

