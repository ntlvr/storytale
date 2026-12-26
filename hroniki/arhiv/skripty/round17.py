"""Reissue the archived selection, then the first ten rows from a declared seed."""
import json,re
from hashlib import sha256
from pathlib import Path
from random import Random
from zipfile import ZipFile,ZIP_DEFLATED
from engine.packages import create
from packs.fantasy.compress16 import search
from packs.fantasy.select17 import Editor
from review14 import prepare
from run import digest

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'checks17'
NEW=17001


def write(path,obj):
    path.write_text(obj if isinstance(obj,str) else json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')


def entry(ed,no,*versions):
    j=ed.j
    people={i for row in versions for i in row['people']}
    facts={i for r in versions for c in r['cards'] for i in c.get('sources',[c['id']])}
    evidence=dict(people={str(i):dict(name=j.names[i],parents=j.w.p[i].parents,
        role=j.roles[i],female=j.w.p[i].female,death=j.w.p[i].death) for i in people},
        marriages=[[a,b,e.id] for (a,b),e in j.weddings.items() if a in people and b in people]
                  +[[a,b,0] for a,b in j.initial if a in people and b in people],
        facts={str(i):vars(j.log[i]) for i in sorted(facts)})
    items=[]
    for row in versions:
        page,data=prepare(ed.w.seed,no,row,evidence)
        nums=iter(row['plot'])
        page=re.sub('<time>.*?</time>',lambda m:f'<time>Событие № {next(nums)}</time>',page)
        items.append(dict(data,html=page))
    public=dict(seed=ed.w.seed,hero=versions[0]['hero_name'],versions=items)
    return public,versions,evidence


def publish(folder,edition,title,books):
    folder.mkdir(exist_ok=True,parents=True)
    rows=[b[0] for b in books]
    key=sha256(str([[v['key'] for v in row['versions']] for row in rows]).encode()).hexdigest()[:12]
    batch=dict(edition=edition,title=title,rows=rows,key=key)
    css=(ROOT/'review14.html').read_text('utf8').split('<style>')[1].split('</style>')[0]
    page=(ROOT/'review17.html').read_text('utf8').replace('/*BASE*/',css)
    write(folder/'index.html',page.replace('/*DATA*/',json.dumps(batch,ensure_ascii=False).replace('<',r'\u003c')))
    lines=[]
    for i,(row,versions,_) in enumerate(books,1):
        lines.append(f"№ {i} · {row['hero']} · Зерно {row['seed']}")
        for k,r in enumerate(versions):
            if len(versions)>1:
                lines.append(('Первая','Вторая')[k])
            lines.extend(f"{n}. {c['text']}  [№ {c['id']}]" for n,c in enumerate(r['cards'],1))
            lines.append('')
    write(folder/'stories.txt','\n'.join(lines))
    write(folder/'evidence.json',[dict(seed=b[0]['seed'],versions=b[1],evidence=b[2]) for b in books])
    with ZipFile(folder/'PV.zip','w',compression=ZIP_DEFLATED) as z:
        for name in ('index.html','stories.txt'):
            z.write(folder/name,name)


def baseline(seed):
    w=create('fantasy',seed,years=100).run().world
    before=digest(w)
    rows,info=search(w)
    assert digest(w)==before
    return w,rows,before


def main():
    old=ROOT/'checks16'
    key=[tuple(map(int,re.findall('[0-9]+',line)[1:3])) for line in
         (old/'key.txt').read_text('utf8').splitlines()]
    books=[]
    answers=[]
    stats={}
    rng=Random('Чернила • слепое сравнение 17')
    orders=[0,1]*(len(key)//2)
    rng.shuffle(orders)
    for seed in dict.fromkeys(s for s,_ in key):
        w,rows,checksum=baseline(seed)
        archived=json.loads((old/f'{seed}.json').read_bytes())
        assert archived['info']['sha256']==checksum
        ed=Editor(w)
        for s,idx in key:
            if s!=seed:
                continue
            r=archived['stories'][idx-1]
            assert r['plot']==rows[idx-1]['plot']
            new=ed.edit(r)
            no=len(books)+1
            order=orders[no-1]
            books.append(entry(ed,no,*((r,new) if order else (new,r))))
            answers.append(f"{no}. {r['hero_name']} · новая версия {order+1}")
        stats[seed]=dict(checksum=checksum,total=len(rows))
        assert digest(w)==checksum
        del w,ed
    assert len(books)==14
    publish(OUT,17,'Круг 17 · Сравнение',books)
    write(OUT/'key.txt','\n'.join(answers))
    w,rows,checksum=baseline(NEW)
    ed=Editor(w)
    assert len(rows)>=10
    batch=[entry(ed,i,ed.edit(r)) for i,r in enumerate(rows[:10],1)]
    assert digest(w)==checksum
    stats[NEW]=dict(checksum=checksum,total=len(rows),published=10)
    publish(OUT/'new',17,'Круг 17 · Новое зерно',batch)
    write(OUT/'stats.json',stats)


if __name__=='__main__':
    main()

