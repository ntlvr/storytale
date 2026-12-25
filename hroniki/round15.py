"""Rebuild the blind collection from the same three 100-year journals."""
from pathlib import Path
import json
from collections import Counter
from time import perf_counter
from engine.packages import create
from engine.story_search import blind
from engine.edition import edition, WEIGHTS
from packs.fantasy.edition import search
from packs.fantasy.incidents import NODES
from packs.fantasy.russian import Reader
from review14 import publish_review
from round14 import SEEDS, OUT as PREVIOUS, write
from run import digest

OUT=Path(__file__).resolve().parent/'checks15'


def previous(seed):
    old=json.loads((PREVIOUS/f'{seed}.json').read_bytes())
    rows=old['stories']
    return old['info']['sha256'],[{c['id'] for c in rows[i]['cards']} for i in blind(rows,seed)]


def evidence(w,rows):
    reader=Reader(w)
    people={i for r in rows for i in r['people']}
    ids={i for r in rows for edge in r['edges'] for i in edge[:2]}
    ids.update(i for r in rows for i in r['closing'])
    marriages=[[e.a,e.b,e.id] for e in w.log[1:] if e.kind=='marry'
               and e.a in people and e.b in people]
    marriages.extend(list(pair)+[0] for pair in sorted({p.parents for p in w.p.values()
                     if len(p.parents)==2 and p.born<0 and set(p.parents)<=people}))
    return dict(people={i:dict(name=reader.names[i],parents=w.p[i].parents,death=w.p[i].death,
                        female=w.p[i].female,role=reader.role(i,0),born=w.p[i].born,
                        folk=w.p[i].career.folk) for i in sorted(people)},
                marriages=marriages,facts={n:vars(w.log[n]) for n in sorted(ids)})


def inspect_world(w,seed,root):
    old,prior=previous(seed)
    before=digest(w)
    if before!=old:
        raise ValueError(f'Journal mismatch before reading seed {seed}')
    rows,info=search(w,prior)
    if digest(w)!=before:
        raise ValueError('Search changed the journal')
    info.update(seed=seed,years=100,events=len(w.log)-1,sha256=before,round14=old)
    write(root/f'{seed}-evidence.json',evidence(w,rows))
    write(root/f'{seed}.json',dict(stories=rows,info=info,weights=WEIGHTS,nodes=NODES))
    print(seed,len(rows),info['motifs'],round(info['total'],3),before,flush=True)
    return rows,info


def publish(batches,stats,root):
    choices=edition(batches)
    key,stories,selected=[],[],[]
    for info in stats:
        seed=info['seed']
        group=choices[seed]
        info.update(selected=Counter(r['node'] for _,r in group),
                    lengths=[len(r['cards']) for _,r in group])
        for pos,(index,r) in enumerate(group,1):
            selected.append((seed,pos,r))
            no=len(selected)
            label='семёрка' if index<=7 else 'случайная'
            key.append(f"{no}. {seed} · {label} · место {index} · {NODES[r['node']]} · {r['motif']} · {r['anchor']}")
            stories.extend([f'№ {no} · Зерно {seed}', '', 'Вступление',r['intro'],''])
            for n,c in enumerate(r['cards'],1):
                if c['id']==r['closing'][0]:
                    stories.extend(['','Эпилог'])
                stories.append(f"{n}. {c['text']}")
            stories.append('')
    write(root/'key.txt','\n'.join(key))
    write(root/'stories.txt','\n'.join(stories))
    write(root/'stats.json',stats)
    publish_review(root,selected,edition=15)


def main():
    OUT.mkdir(exist_ok=True)
    batches,stats=[],[]
    for seed in SEEDS:
        start=perf_counter()
        w=create('fantasy',seed,years=100).run().world
        seconds=perf_counter()-start
        rows,info=inspect_world(w,seed,OUT)
        info['simulation']=seconds
        batches.append((seed,rows))
        stats.append(info)
        del w
    publish(batches,stats,OUT)


if __name__=='__main__':
    main()

