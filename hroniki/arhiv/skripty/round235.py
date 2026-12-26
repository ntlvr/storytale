"""Publish the two searches with a shared reader history."""
from round234 import TEMP,ROOT,OUT as PRIOR,WORLDS,read,save,fetch,batch,baseline
from packs.fantasy.drama234 import candidates,order
from packs.fantasy.read234 import project
from packs.fantasy.read235 import Reader235
from packs.fantasy.shelf235 import choose,previous
import sys

OUT=ROOT/'checks235'

def prepare(i):
    w=fetch((23,i))
    a=baseline(i)
    b=order(candidates(w),read(PRIOR/'model.json'))
    save(TEMP/f'variety-{i}.json',[a,b])
    return len(a),len(b)

def build(worker):
    for seed,n in batch(worker,WORLDS,4):
        print(seed,n,flush=True)

def pool(i):
    w=fetch((23,i))
    from run import digest
    assert w.checksum==next(x['checksum'] for x in read(PRIOR/'selection.json') if x['seed']==i)==digest(w)
    reader=Reader235(w)
    a,b=read(TEMP/f'variety-{i}.json')
    b.extend(reader.index.extra())
    out=[]
    for side,group in enumerate((a,b)):
        records={}
        for s in group:
            p=project(s)
            d=reader.present(p)
            if not d:continue
            k=d['text']
            d.update(seed=i,side=side,source=s.get('source','search'),score=s['score'],proof=p.ids)
            if k not in records or records[k]['score']<d['score']:records[k]=d
        out.append(list(records.values()))
    save(TEMP/f'read235-{i}.json',out)
    return len(out[0]),len(out[1])

def memory():
    history=[previous(e,e['seed'],e['events']) for e in read(ROOT/'checks233/evidence.json')]
    seeds={d['key']:d['seed'] for d in read(PRIOR/'key.json')['pairs']}
    for d in read(PRIOR/'evidence.json'):
        for side in ('left','right'):
            s=d[side]
            history.append(previous(s,seeds[d['key']],s['facts']))
    return history

def next_shelf(groups,folder=OUT):
    """For new issues use the latest impressions, even without a vote file.
    Replaying the published experiment below always uses the pre-issue state.
    """
    marked=folder/'reader-history.json'
    return choose(groups,read(marked if marked.exists() else folder/'history.json'))

def select():
    groups={i:read(TEMP/f'read235-{i}.json') for i in WORLDS}
    pairs=choose(groups,memory())
    OUT.mkdir(exist_ok=True)
    save(OUT/'selection.json',pairs)
    print(len(pairs))
    for pair in pairs:
        for s in pair:print(s['seed'],s['text'])

if __name__=='__main__':
    steps=sys.argv[1:] or ['prepare','pool','select','publish']
    for step in steps:
        if step=='prepare':build(prepare)
        elif step=='pool':build(pool)
        elif step=='select':select()
        elif step=='publish':
            from publish235 import publish
            publish()
        else:raise ValueError(step)
