"""Tournament selection and seals. Never depend on text rendering or PV votes."""
from hashlib import sha256
from collections import Counter
from pathlib import Path
import json,random,time
from run import digest
from round233 import ROOT,OUT as BASE,TEMP,fetch,results,save,read,batch
from round234 import WORLDS,OUT,baseline
from validate233 import locked
from packs.fantasy.drama234 import candidates,order

FILES=['round234.py','contest234.py','checks234/model.json','checks234/protocol.md',
       'packs/fantasy/drama234.py','packs/fantasy/wonder233.py',
       'packs/fantasy/wonder_data233.py','checks233/frequencies.json']
def sums():
    return {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in FILES}

def seal():
    locked()
    path=OUT/'rules.json'
    if path.exists():
        assert read(path)==sums(),'Selection rules changed'
    else:
        save(path,sums())

def layout():
    rng=random.Random('chernila/234/matched/1')
    worlds=list(WORLDS)
    places=[0,1]*(len(worlds)//2)
    rng.shuffle(worlds)
    rng.shuffle(places)
    return list(zip(worlds,places))

def pick(seed):
    w=fetch((23,seed))
    assert w.checksum==digest(w)
    old=baseline(seed)
    t=time.perf_counter()
    raw=candidates(w)
    new=order(raw,read(OUT/'model.json'))
    assert w.checksum==digest(w)
    return dict(seed=seed,checksum=w.checksum,old=old[0] if old else None,
                new=new[0] if new else None,oldCount=len(old),newCount=len(new),
                sources=dict(Counter(x['reason'] for x in new)),
                changedOutcome=sum(x['action'] in ('living_song','own_will') or
                    w.log[x['witness']].kind in ('cure','form_life') for x in new))

def select():
    seal()
    picked={}
    for seed,res in batch(pick,WORLDS,4):
        picked[seed]=res
        print(seed,flush=True)
    data=[]
    for seed,index in layout():
        item=picked[seed]
        data.append(dict(item,experimentSide=index))
    path=OUT/'selection.json'
    if path.exists():
        assert read(path)==json.loads(json.dumps(data)), 'different winners'
    else:
        save(path,data)
    save(OUT/'selection.sha256',sha256(path.read_bytes()).hexdigest()+'\n')

def retrieve():
    seal()
    path=OUT/'selection.json'
    assert (OUT/'selection.sha256').read_text('utf8').strip()==sha256(path.read_bytes()).hexdigest()
    data=read(path)
    assert [(a['seed'],a['experimentSide']) for a in data]==layout()
    return data

