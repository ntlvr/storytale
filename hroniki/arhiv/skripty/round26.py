"""Повторить измерения этапа 1. Python 3.11+, без зависимостей."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import csv
import json
import time

from engine.runtime import YEAR
from packs.fantasy.courage21 import world
from packs.fantasy.vocations26 import KEYS
from packs.fantasy.custody26 import watch_custody, custody_metrics
from packs.fantasy.work26 import watch_work, work_metrics
from packs.fantasy.civic26 import civic_metrics
from packs.fantasy.audit23 import replay
from packs.fantasy.heroes import audit_heroes
from packs.fantasy.harvest import audit_harvest
from packs.fantasy.troubles_data import CURSES
from run import digest
from tradecheck26 import sales, aggregate

HERE = Path(__file__).resolve().parent
SEEDS = range(861601, 861621)
LEGACY = json.loads((HERE/'checks26/legacy.json').read_text())


def vocations(w):
    new = w.stage == 26
    people = {i:x for i,x in w.p.items() if not x.beast}
    initial = {i:KEYS[x.occupations[0][1] if new else x.job] for i,x in people.items()}
    current = {i:k for i,k in initial.items() if k!='novice'}
    learned = {(i,k) for i,k in current.items()}
    changes, dual, born, trained, retrained = set(), set(), set(), set(), set()
    bindings = {e.delta.get('origin') for e in w.log[1:] if e.kind=='hero_oath' and e.why=='mercy'}
    c = Counter()
    for e in w.log[1:]:
        d, a = e.delta, e.a
        if e.kind=='born':
            born.add(e.c)
            c['born_assigned'] += initial[e.c]!='novice'
            c['born_privileged'] += initial[e.c] in ('mage','knight')
        elif e.kind=='hero_promotion' and d['rank']==2:
            key = d['path']
            if key != KEYS[d['job']]:
                dual.add(a)
            c['entry_'+key] += 1
            if key=='paladin':
                c['paladin_no_oath'] += e.id not in bindings
            if key=='knight':
                c['no_dubbing'] += w.log[d['origin']].kind!='dubbing'
            if key=='necromancer':
                c['no_necro_lesson'] += w.log[d['origin']].kind not in ('graduation','devil_lesson')
        elif e.kind=='harm_choice' and e.why=='retrain':
            retrained.add(a)
        elif e.kind=='profession':
            key = d['new']
            proof, = (w.log[n] for n,label in e.refs.items() if label=='cause')
            assert proof.id < e.id and KEYS[w.job_at(people[a],d['effective'])]==key
            c['transitions'] += 1
            if key=='novice':
                assert e.why=='forgot' and proof.why=='unlearn'
                c['forgot'] += 1
                continue
            first = a not in current
            if first:
                c['first'] += 1
                if a in born:
                    trained.add(a)
                    c['family'] += proof.delta.get('family', False)
                c['first_without_school'] += proof.kind!='graduation'
            elif current[a]!=key:
                c['changes'] += 1
                c['reason_'+e.why] += 1
                changes.add(a)
            else:
                c['same_after_gap'] += 1
            if (a,key) not in learned:
                c['entry_'+key] += 1
                c['borrowed_rank'] += d['rank']!=5 and e.why!='remember'
                if key=='paladin':
                    c['paladin_no_oath'] += proof.kind!='hero_oath' or proof.a!=a
                if key=='knight':
                    c['no_dubbing'] += proof.kind!='dubbing' or proof.b!=a or not proof.a
                if key=='necromancer':
                    c['no_necro_lesson'] += proof.kind not in ('graduation','devil_lesson')
                    c['necro_'+proof.kind] += 1
            if e.why=='return':
                assert (a,key) in learned and proof.id==d['effective']
                c['return_'+key] += 1
            if proof.kind=='graduation':
                lesson, = (w.log[n] for n,role in proof.refs.items() if role=='training')
                assert lesson.kind=='apprenticeship' and lesson.a==proof.a==a
                assert lesson.b==proof.b==e.b and lesson.b!=a
                assert proof.day-lesson.day==proof.delta['duration']>=YEAR
                assert proof.t-people[a].born>=60 and lesson.t-people[a].born>=52
                assert KEYS[w.job_at(people[e.b],proof.id)]==lesson.delta['key']==key
                c['graduated'] += 1
                c['fee_paid'] += lesson.delta['fee']>0
            learned.add((a,key))
            current[a]=key
        elif e.kind in ('bind_body','dead_rise','raise_host'):
            key=KEYS[w.job_at(people[a],e.id)] if new else initial[a]
            c['raises'] += 1
            c['wrong_raises'] += key!='necromancer'
        elif e.kind=='restore' and d['loss']=='craft':
            c['genie'] += 1
            c['genie_without_skill'] += 'restored_rank' not in d
    if new:
        assert all(KEYS[x.job]==current.get(i,'novice') or KEYS[x.job]=='novice' for i,x in people.items())
    return dict(c, people=len(people), births=len(born), born_graduates=len(trained),
                professionals=len(current), changers=len(changes), dual=len(dual),
                old_retrained=len(retrained))


def curses(w):
    types, active = set(), {}
    death = {x.death:i for i,x in w.p.items() if x.death}
    c=Counter()
    def close(i,day,died=False):
        start=active.pop(i,None)
        if start is not None and start<=98*YEAR:
            c['eligible'] += 1
            c['two_years'] += day-start>=2*YEAR
            c['died_early'] += died and day-start<2*YEAR
    for e in w.log[1:]:
        if e.kind=='hex':
            types.add(e.delta['trouble'])
            assert e.a not in active
            active[e.a]=e.day
        elif e.kind=='cleanse':
            close(e.a,e.day)
        if e.id in death:
            close(death[e.id],e.day,True)
    assert active.keys()==w.hexes.keys()
    for i in list(active):
        close(i,100*YEAR)
    counts=[n for day,n,p in w.survey]
    return dict(c, hexes=w.hits['hex'], curse_types=len(types), available=len(CURSES),
                types=' '.join(sorted(types)), concurrent=sum(counts)/len(counts),
                peak=max(counts), dragon_changes=sum(e.kind=='form_change' and e.why=='hoard' for e in w.log[1:]),
                great_dragons=sum(x.beast=='hoard' for x in w.p.values()))


def fares(w):
    """Затруднения с проездом. Заработок здесь только по записям work и hire."""
    full={e.c for e in w.log[1:] if e.kind=='born' and w.p[e.c].death}
    qualified, paid = set(),set()
    missed=Counter()
    for e in w.log[1:]:
        if e.kind=='profession' and e.delta['new']!='novice':
            qualified.add(e.a)
        if e.kind in ('work','hire') and e.delta['gain']:
            paid.add(e.a)
        if e.kind=='no_trip' and e.why in ('shift','work') and e.delta['reason']=='supplies':
            missed[e.a]+=1
    sample=qualified & full
    return dict(no_fare=sum(missed.values()),no_fare_people=len(missed),
                no_fare_ten=sum(n>=10 for n in missed.values()),full_workers=len(sample),
                full_no_shifts=len(sample-paid),full_stuck=sum(missed[i]>=10 for i in sample-paid))


def measure(w,info):
    if w.stage==23:
        assert LEGACY[str(info['seed'])]==info['digest']
    inventory=replay(w)
    if w.stage==26:
        audit_heroes(w)
        audit_harvest(w)
    row=dict(info, named=w.rolls[-1]['named'], deaths=inventory['deaths'],
             population=w.rolls[-1]['civil']+w.rolls[-1]['troops'],
             troops=w.rolls[-1]['troops'], cash=sum(x.money for x in w.p.values() if x.alive and not x.beast),
             treasury=sum(g.treasury for g in w.g.values()), fights=w.hits['win'],
             battles=w.hits['field_battle'], invasions=w.hits['invasion'], occupations=w.hits['occupation'])
    for f in (vocations, curses, civic_metrics, work_metrics, custody_metrics, fares):
        data=f(w)
        assert not row.keys() & data.keys()
        row.update(data)
    return row


def write(rows,out):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    rows=sorted(rows,key=lambda r:(r['seed'],r['stage']))
    assert [(r['seed'],r['stage']) for r in rows]==[(s,v) for s in SEEDS for v in (23,26)]
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with (out/'worlds.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fields,restval=0,lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def run_one(task):
    stage,seed,out=task
    start,cpu=time.perf_counter(),time.process_time()
    w=watch_work(watch_custody(world(seed,100,stage))).run()
    wall,clock=time.perf_counter()-start,time.process_time()-cpu
    info=dict(stage=stage,seed=seed,seconds=round(wall,3),cpu=round(clock,3),
              events=len(w.log)-1,digest=digest(w))
    row=measure(w,info)
    if stage==26 and seed==SEEDS.start:
        from lives26 import biographies
        (out/'lives.md').write_text(biographies(w),encoding='utf-8')
    return row, sales(w) if stage==26 else None


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,default=Path('recheck26'))
    ap.add_argument('--workers',type=int,default=5)
    args=ap.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    rows,markets=[],[]
    for stage in (26,23):
        with ProcessPoolExecutor(args.workers,max_tasks_per_child=1) as pool:
            for row,market in pool.map(run_one,[(stage,s,args.out) for s in SEEDS]):
                rows.append(row)
                if market:
                    markets.append(market)
    write(rows,args.out)
    (args.out/'market.json').write_text(json.dumps(aggregate(markets),indent=2)+'\n')
