"""Generate one blind reading session from frozen stage-19 journals."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import chain
from pathlib import Path
from random import Random
from engine.drama import rank,WEIGHTS
from packs.fantasy.cut20 import compose
from packs.fantasy.discover20 import discover
from packs.fantasy.select17 import Editor
from packs.fantasy.social20 import discover_social
from packs.fantasy.troubles import world
from round17 import entry,write
from run import digest

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'checks20'
SEEDS=range(19012,19044)
DRAW='Чернила / замороженный мир / круг 20'


def collect(w):
    ed=Editor(w)
    rows=[]
    counts=Counter()
    for hero,raw in chain(discover(ed),discover_social(ed)):
        row=compose(ed,hero,raw)
        if isinstance(row,str):
            counts[row.split()[0]]+=1
            continue
        _,_,proof=entry(ed,1,row)
        proof['facts'].update({str(i):vars(w.log[i]) for i in row['proof']})
        kinds=[w.log[n] for n in row['plot']]
        row['actions']=[e.kind for e in kinds]
        row['verbs']=[e.kind+'/'+e.why for e in kinds]
        row['troubles']=sorted({e.delta['trouble'] for e in kinds if 'trouble' in e.delta})
        row['proof_data']=proof
        rows.append(row)
    return rows,counts


def batch(seed):
    w=world(seed).run()
    before=digest(w)
    rows,counts=collect(w)
    if digest(w)!=before:
        raise RuntimeError('Editing changed the journal')
    return rows,dict(seed=seed,checksum=before,candidates=len(rows),rejected=counts)


def readable(r):
    names=[p['name'] for p in r['proof_data']['people'].values()]
    if any(len(x)==len(y) and sum(a!=b for a,b in zip(x,y))<=1
           for x in names for y in names if x<y):
        return False
    facts=[r['proof_data']['facts'][str(i)] for i in r['plot']]
    for j,f in enumerate(facts):
        if f['kind']=='harm_choice' and f['why']=='challenge':
            attempt=next((t for t in facts[j+1:] if t['kind']=='attack' and t['a']==f['a']),None)
            if not attempt or attempt['b']!=f['b']:
                return False
    if 'ask_rest' in r['actions'] and not set(r['actions'])&{
            'deathless_love','village_plea','law_wage','reject_aid','sacrifice','old_enemy'}:
        return False
    if r['actions'].count('deny')>1:
        return False
    if r['actions'][0]=='wish' and r['actions'][1]=='courtship' and r['verbs'][0]!='wish/family':
        return False
    return True


def draw(rows,count=20):
    ranked=rank([r for r in rows if readable(r)])
    # Greedy draws can exhaust an overlapping pool. Keep the first complete
    # draw. Never inspect individual texts or replace individual results.
    rng=Random(DRAW)
    for _ in range(48):
        sample=sample_once(ranked,count,rng)
        if len(sample)==count:
            return sample
    raise ValueError('Недостаточно разных книг для вычитки')


def sample_once(rows,count,rng):
    """Random sampling without replacement. A group of paraphrases gets
    one ticket, regardless of how often the generator produced it."""
    shortlist=[]
    endings=Counter()
    themes=Counter()
    starts=Counter()
    troubles=Counter()
    used=set()
    names=set()
    unique={}
    for r in rows:
        if r['score']>=72:
            unique.setdefault((r['seed'],r['anchor']),r)
    def ending(r):
        last=r['plot'][-1]
        facts=r['proof_data']['facts']
        fact=facts[str(last)]
        cause=next((facts[str(i)]['kind'] for i,label in fact['refs'].items()
                    if label in ('cause','evidence','result','blow') and str(i) in facts),'')
        # One outcome shown with a different motive or a different victim
        # should not automatically displace a genuinely different ending.
        return fact['kind'],cause if fact['kind']=='maim' else ''
    def markers(r):
        return set(r['verbs'])
    def signature(r):
        kinds=r['actions']
        return frozenset(kinds)-{'wish','attack','win','letter','aid','kill','vow'}
    def close(a,b):
        x,y=markers(a),markers(b)
        if len(x&y)>=.65*len(x|y):
            return True
        u,v=signature(a),signature(b)
        return len(u&v)>=.7*max(len(u|v),1)
    def eligible(r):
        if r['hero_name'] in names or any((r['seed'],n) in used for n in r['plot']):
            return False
        # Repeated turning points can make even distinct endings feel identical.
        if any(themes[k]>=2 for k in signature(r)&{
                'turn','pact','soul_return','law_wage','recoil',
                'ask_rest','rival','bond_promise','dead_rise','rob','shelter'}):
            return False
        if any(len(set(r['actions'])&set(b['actions'])&{'recoil','ask_rest','law_wage','reject_aid','magic_work','magic_shift'})>=3 for b in shortlist):
            return False
        if any(themes[k] for k in signature(r)&{'legend_stolen','runaway','village_plea','jilted','leave_legion','petition','unwed_heir','deathless_love'}):
            return False
        if themes['sacrifice']>=3 and 'sacrifice' in signature(r):
            return False
        if any(themes[k]>=4 for k in signature(r)&{'bind_body','courtship'}):
            return False
        if any(troubles[key]>=2 for key in r['troubles']):
            return False
        return not any(close(r,b) for b in shortlist)
    # Choose a denouement first, then draw among different, well supported
    # treatments of it. No recommended seed or list of reserved stories.
    remaining=list(unique.values())
    while remaining and len(shortlist)<count:
        groups={}
        # Reserve at least a quarter of the reading time for conflicts that
        # need no battle. The final order is shuffled without partitions.
        peaceful=[r for r in remaining if 'attack' not in r['actions'] and starts[r['verbs'][0]]<3
                  and endings[ending(r)]<2]
        varied=sum('attack' not in r['actions'] for r in shortlist)
        pool=peaceful if peaceful and varied<(count+3)//4 else remaining
        for r in pool:
            end=ending(r)
            first=r['verbs'][0]
            if endings[end]>=2 or starts[first]>=3:
                continue
            groups.setdefault(end,[]).append(r)
        if not groups:
            break
        fewest=min(endings[end] for end in groups)
        groups={end:group for end,group in groups.items() if endings[end]==fewest}
        def repetition(r):
            return max((themes[x] for x in signature(r)),default=0)
        rates=[(group[0]['score']/100)**4/(1+endings[end]*6+min(repetition(r) for r in group)**2)
               for end,group in groups.items()]
        group=rng.choices(list(groups.values()),weights=rates)[0]
        # Each group is already sorted by the unchanged drama rating.
        group=[r for r in group if r['score']>=group[0]['score']-3]
        winner=rng.choices(group,weights=[(r['score']/100)**2/
            (1+starts[r['verbs'][0]]+repetition(r)**2) for r in group])[0]
        shortlist.append(winner)
        names.add(winner['hero_name'])
        used.update((winner['seed'],i) for i in winner['plot'])
        endings[ending(winner)]+=1
        starts[winner['verbs'][0]]+=1
        troubles.update(winner['troubles'])
        themes.update(signature(winner))
        remaining=[r for r in remaining if eligible(r)]
    # Prefer different adjacent openings and actions within the same draw.
    rng.shuffle(shortlist)
    ordered=[]
    while shortlist:
        def overlap(r):
            return sum((len(markers(r)&markers(x))+
                        4*(r['verbs'][0]==x['verbs'][0]))/(j+1)
                       for j,x in enumerate(ordered[:-4:-1]))
        next_book=min(shortlist,key=overlap)
        ordered.append(next_book)
        shortlist.remove(next_book)
    return ordered


def manuscript(rows):
    parts=[]
    for i,r in enumerate(rows,1):
        parts.append(f"№ {i} · {r['hero_name']}")
        parts.extend(f"{k}. {c['text']}" for k,c in enumerate(r['cards'],1))
        parts.append('')
    return '\n'.join(parts)


def proofread(rows):
    selected=draw(rows)
    assert len(selected)==20,len(selected)
    OUT.mkdir(exist_ok=True)
    write(OUT/'stories.txt',manuscript(selected))
    return selected


def publish(selected,stats):
    from hashlib import sha256
    from zipfile import ZipFile,ZIP_DEFLATED
    from review_pv import build
    OUT.mkdir(exist_ok=True)
    text=manuscript(selected)
    fingerprint=sha256(text.encode('utf8')).hexdigest()
    data=[dict(seed=r['seed'],versions=[{k:v for k,v in r.items() if k!='proof_data'}],
               evidence=r['proof_data']) for r in selected]
    write(OUT/'evidence.json',data)
    write(OUT/'stats.json',dict(worlds=stats,draw=DRAW,manuscript=fingerprint,weights=WEIGHTS))
    write(OUT/'stories.txt',text)
    numbered=[]
    for i,r in enumerate(selected,1):
        numbered.append(f"№ {i} · {r['hero_name']} · Зерно {r['seed']}")
        numbered.extend(f"{k}. [{c['id']}] {c['text']}" for k,c in enumerate(r['cards'],1))
        numbered.append('')
    write(OUT/'journal.txt','\n'.join(numbered))
    page=build(20)
    write(OUT/'index.html',page)
    with ZipFile(OUT/'PV.zip','w',compression=ZIP_DEFLATED) as archive:
        for name in ('index.html','stories.txt'):
            archive.write(OUT/name,name)
    if not (ROOT/'checks21/index.html').exists():
        write(ROOT/'checks16/index.html',page)
    print(fingerprint)


def main():
    from argparse import ArgumentParser
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--publish',action='store_true',help='Publish only if the proof has not changed.')
    args=parser.parse_args()
    stats=[]
    rows=[]
    with ProcessPoolExecutor(3) as pool:
        for candidates,info in pool.map(batch,SEEDS):
            rows.extend(candidates)
            stats.append(info)
            print(info['seed'],len(candidates),flush=True)
    if args.publish:
        selected=draw(rows)
        if len(selected)!=20 or manuscript(selected)!=(OUT/'stories.txt').read_text('utf8'):
            raise RuntimeError('Different sample. Review the new proof first.')
        publish(selected,stats)
    else:
        proofread(rows)


if __name__=='__main__':
    main()
