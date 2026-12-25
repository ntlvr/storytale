"""Build the new blind edition from the original journals, without a fill quota."""
from collections import Counter
from pathlib import Path
from time import perf_counter

from engine.drama import shelf, WEIGHTS
from engine.packages import create
from packs.fantasy.compress16 import search, FINDERS
from review14 import publish_review
from round14 import SEEDS, write
from round15 import previous, evidence
from run import digest

OUT=Path(__file__).resolve().parent/'checks16'


def inspect_world(w,seed,root):
    old,_=previous(seed)
    before=digest(w)
    if before!=old:
        raise ValueError(f'Journal mismatch before reading seed {seed}')
    rows,info=search(w)
    if digest(w)!=before:
        raise ValueError('Search changed the journal')
    info.update(seed=seed,years=100,events=len(w.log)-1,sha256=before,round14=old)
    write(root/f'{seed}-evidence.json',evidence(w,rows))
    write(root/f'{seed}.json',dict(stories=rows,info=info,weights=WEIGHTS,finders=list(FINDERS)))
    print(seed,len(rows),info['motifs'],round(info['total'],3),before,flush=True)
    return rows,info


def publish(batches,stats,root):
    choices=shelf(batches)
    key,stories,selected=[],[],[]
    for info in stats:
        seed=info['seed']
        group=choices[seed]
        info.update(selected=Counter(r['finder'] for _,r in group),
                    lengths=[len(r['cards']) for _,r in group])
        print(seed,'selected',len(group),info['lengths'])
        for pos,(index,r) in enumerate(group,1):
            selected.append((seed,pos,r))
            no=len(selected)
            key.append(f"{no}. {seed} · место {index} · {r['finder']} · {r['motif']} · {r['anchor']}")
            stories.extend([f"№ {no} · {r['hero_name']} · Зерно {seed}",'','Вступление'])
            for n,c in enumerate(r['cards'],1):
                if c.get('frame')=='epilogue':
                    stories.extend(['','Эпилог'])
                stories.append(f"{n}. {c['text']}")
            stories.append('')
    write(root/'key.txt','\n'.join(key))
    write(root/'stories.txt','\n'.join(stories))
    write(root/'stats.json',stats)
    publish_review(root,selected,edition=16,page_name='archive.html')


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

