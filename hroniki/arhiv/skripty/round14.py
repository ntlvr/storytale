"""Independent search on the unmodified round 13 world. No feeds back to the simulation."""
import argparse
import json
from review14 import publish_review
from pathlib import Path
from collections import Counter

from engine.packages import create
from engine.story_search import WEIGHTS, blind
from packs.fantasy.incidents import NODES, search
from run import digest

SEEDS=(3454,31415,67)
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'checks14'


def write(path,data):
    if not isinstance(data,str):
        data=json.dumps(data,ensure_ascii=False,indent=2)
    path.write_text(data.rstrip()+'\n',encoding='utf8')


def publish(root, batches):
    """Only cards travel to the blind HTML. The answer key is a separate file."""
    lines,answers,selected=[],[],[]
    for seed,rows in batches:
        order=blind(rows,seed)
        answers.append(f'Зерно {seed}')
        for pos,rank in enumerate(order,1):
            row=rows[rank]
            title=f'Зерно {seed} · История {pos}'
            lines.extend([title,''])
            text=[c['text'] for c in row['cards']]
            lines.extend(f'{n}. {t}' for n,t in enumerate(text,1))
            lines.append('')
            selected.append((seed,pos,row))
            label='семёрка' if rank<7 else 'случайная'
            answers.append(f"{pos}. {label} · место {rank+1} · {NODES[row['node']]} · "
                           f"узел № {row['anchor']} · {row['score']:.2f} балла")
        answers.append('')
    write(root/'stories.txt','\n'.join(lines))
    write(root/'key.txt','\n'.join(answers))
    publish_review(root,selected)


def run(seed,years,root,enabled,weights):
    w=create('fantasy',seed,years=years).run().world
    baseline=digest(w)
    rows,info=search(w,enabled,weights)
    if baseline!=digest(w):
        raise RuntimeError('Journal mutated by search')
    info.update(seed=seed,years=years,sha256=baseline,events=len(w.log)-1,goals=len(w.arcs),
                enabled=[k for k in NODES if k in enabled],
                lengths=Counter(len(r['cards']) for r in rows))
    print(seed,info,flush=True)
    ids={i for row in rows for edge in row['edges'] for i in edge[:2]}
    ids.update(link['marriage'] for r in rows for link in r['relations'] if link['marriage'])
    people={i for row in rows for i in row['people']}
    from packs.fantasy.russian import Reader
    reader=Reader(w)
    names=reader.names
    write(root/f'{seed}.json',dict(info=info,nodes=NODES,weights=weights,stories=rows))
    write(root/f'{seed}-evidence.json',dict(
        people={i:dict(name=names[i],parents=w.p[i].parents,death=w.p[i].death,
                       female=w.p[i].female,role=reader.role(i,0)) for i in sorted(people)},
        marriages=[[e.a,e.b,e.id] for e in w.log[1:] if e.kind=='marry'
                   and e.a in people and e.b in people]+
                  [list(pair)+[0] for pair in sorted({p.parents for p in w.p.values()
                   if len(p.parents)==2 and p.born<0 and set(p.parents)<=people})],
        facts={i:vars(w.log[i]) for i in sorted(ids)}))
    return rows,info


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--nodes',choices=NODES,nargs='*',default=list(NODES))
    cli.add_argument('--without',choices=NODES,nargs='+',default=[])
    cli.add_argument('--weights',type=Path)
    cli.add_argument('--seeds',type=int,nargs='+',default=list(SEEDS))
    cli.add_argument('--years',type=int,default=100)
    cli.add_argument('--out',type=Path)
    cli.add_argument('--control',action='store_true',help='Run the separate 300-year control')
    args=cli.parse_args()
    weights=WEIGHTS.copy()
    if args.weights:
        overrides=json.loads(args.weights.read_text(encoding='utf8'))
        if overrides.keys()-weights.keys():
            cli.error('Unknown criterion')
        weights.update(overrides)
    enabled=set(args.nodes)-set(args.without)
    custom=(set(NODES)!=enabled or args.weights or args.years!=100 or tuple(args.seeds)!=SEEDS)
    root=args.out or (OUT/'trial' if custom else OUT)
    root.mkdir(parents=True,exist_ok=True)
    batches,stats=[],[]
    for seed in args.seeds:
        rows,info=run(seed,args.years,root,enabled,weights)
        stats.append(info)
        if len(rows)>=10:
            batches.append((seed,rows))
    if len(batches)==len(args.seeds):
        publish(root,batches)
    else:
        print('Fewer than ten stories in a world. Only the search JSON was updated.')
    if args.control:
        _,info=run(1,300,root,enabled,weights)
        stats.append(info)
    write(root/'stats.json',stats)


if __name__=='__main__':
    main()
