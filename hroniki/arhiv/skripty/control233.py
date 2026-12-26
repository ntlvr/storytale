"""Archive-only diagnostics. Control labels never reach rank(), train() or draw()."""
from rounds.validate233 import *
import base64,gzip
def load_volume(path):
    d=json.loads(gzip.decompress(base64.b64decode(path.read_text('utf8').split('"')[1])))
    people={int(i):SimpleNamespace(id=int(i),job=x['role'],name=x['name'],born=x['born'],parents=(),beast='')
            for i,x in d['people'].items()}
    log=[None]+[SimpleNamespace(**e[1]) for e in d['log'][1:]]
    w=SimpleNamespace(seed=d['seed'],stage=d['stage'],log=log,p=people)
    assert digest(w)==d['sha256']
    w.checksum=d['sha256']
    for e in log[1:]:
        e.refs={int(k):v for k,v in e.refs.items()}
        if e.kind=='born' and e.c in people:
            people[e.c].parents=(e.a,e.b)
        if e.kind=='awaken' and e.a in people:
            people[e.a].beast=e.why
    return w
def controls():
    locked()
    m=read(OUT/'frequencies.json')
    w=load_volume(ROOT/'chronicles_fates/round-11/1-life.js')
    a=Atlas(w)
    story=rank(a.search()[1],m)
    evidence=[]
    for e in w.log[1:]:
        if e.kind=='make' and e.why=='remedy' and e.c and w.p[e.c].name=='Ронина':
            root=next(i for i,v in e.refs.items() if v=='binding')
            cures=[x.id for x in w.log[1:] if x.kind=='cure' and e.id in x.refs]
            parents,proof=a.trace(w.log[root])
            evidence.append(dict(archive=w.checksum,hero=e.c,root=root,make=e.id,cures=cures,worker=e.c in actors(e),
                               in_graph=sum(j in parents for j in cures),found=any(s['hero']==e.c and set(cures)&set(s['post']) for s in story)))
    del a,w
    w=fetch((13,1))
    matches=[dict(hero=s['hero'],root=s['root'],score=s['score'],turn=s['turn'],finish=s['finish']) for s in rank(results((13,1))[1],m)
             if w.p[s['hero']].name=='Савус' and w.p[s['hero']].job=='оружейник' and w.log[s['turn']].kind=='deathless_love']
    army=rank(results((23,23703))[1],m)
    gleb=[s['root'] for s in army if s['hero']==604]
    record=dict(medicine=evidence,love=matches,other=gleb)
    save(OUT/'controls.json',record)
    print(record)
if __name__=='__main__':
    controls()
