"""Повторяемые полные века. Сводка включает отказы и незавершённые сроки."""
import csv
import gzip
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import sys

from engine.runtime import YEAR
from packs.fantasy.audit23 import replay
from packs.fantasy.consequences import audit_consequences
from packs.fantasy.desires37 import FORCE
from packs.fantasy.people27 import link
from packs.fantasy.russian import Reader
from verify35 import check

SEEDS = [*range(950001,950021), *range(861601,861621), *range(970001,970021)]
CACHE = Path('__pycache__/proof37')
OUT = Path('checks37')


def inspect(w, operations):
    replay(w)
    audit_consequences(w)
    log=w.log
    paid={}
    reactions={}
    transfers={}
    used={}
    decisions=[]
    deals=[]
    trophies=[]
    for e in log[1:]:
        if e.kind=='maim' and e.delta.get('deal'):
            n=e.delta['deal']
            assert n not in paid
            paid[n]=e
        if e.kind in ('harm_choice','harm_effect','risk','news','doubt'):
            source=e.delta.get('source') or e.delta.get('price_source') or link(e,'price')
            if source:
                reactions.setdefault(source,e.id)
        if e.kind in ('organ_sale','organ_pass') and link(e,'purpose'):
            transfers[link(e,'purpose')]=e.id
        if e.kind=='organ_graft':
            used[link(e,'origin')]=e
        if e.kind in ('pact','refuse_pact') or e.kind=='graft_choice' and e.b==w.devil.id:
            decisions.append(e)
    assert len({e.a for e in decisions})==len(decisions)
    assert all(b.day-a.day>=YEAR for a,b in zip(decisions,decisions[1:]))
    assert len(decisions)==sum(e.kind=='offer_price' for e in log[1:])
    for e in decisions:
        terms=log[link(e,'terms')]
        ask=log[link(terms,'wish')]
        d=e.delta
        assert (ask.kind,terms.kind)==('ask_desire','offer_price')
        assert ask.a==terms.b==e.a and terms.a==e.b==w.devil.id
        assert ask.refs and ask.id<terms.id<e.id and terms.why==d['price']
        assert terms.delta['person']==d['person']
        graft=e.kind=='graft_choice'
        accepted=e.kind=='pact' or (graft and d['accept'])
        gift=0
        loss=paid.get(e.id)
        if graft:
            assert ask.delta['urgency'] in ('vow','wound')
            assert link(ask,'vow') or link(ask,'wound')
            assert terms.delta['due']==e.day
            if accepted:
                gift,=[o['event'] for o in operations if link(log[o['event']],'consent')==e.id]
                loss,=[z for z in log[gift+1:] if z.kind=='maim' and gift in z.refs and z.a==e.a]
        else:
            assert d['obstacle'] and link(e,'vow') and ask.why==e.why
            assert d['due']==terms.delta['due']==e.day+YEAR
            assert d['bonus']==8*int(accepted and e.why in FORCE)
            if accepted:
                gift=w.gifts37[e.a]
                assert gift==e.id if e.why in FORCE else link(log[gift],'pact')==e.id
                if e.why in ('ransom','wealth'):
                    gold=log[gift].delta
                    assert gold['after']-gold['before']==gold['amount']>0
                if e.why=='revelation':
                    fact=log[link(log[gift],'fact')]
                    assert fact.kind=='kill' and (fact.a,fact.b)==(log[gift].b,log[gift].c)
                if e.why=='youth':
                    assert log[gift].delta['before']-log[gift].delta['after']==20
        if loss:
            assert accepted and loss.day==terms.delta['due']
            assert (loss.delta['loss'],loss.delta['person'])==(terms.why,d['person'])
            state='paid'
        elif not accepted:
            state='refused'
        elif w.p[e.a].death and log[w.p[e.a].death].day<=terms.delta['due']:
            state='died'
        else:
            assert terms.delta['due']>w.day
            state='pending'
        deals.append(dict(seed=w.seed,decision=e.id,day=e.day,who=e.a,
            wish=ask.why,obstacle=ask.delta['urgency'] if graft else d['obstacle'],
            graft=e.why if graft else '',target=ask.b,ward=ask.c,price=terms.why,person=d['person'],
            status=state,gift=gift,loss=loss.id if loss else 0,
            reaction=reactions.get(loss.id,0) if loss else 0))
    for i in w.turned35:
        assert not any(w.p[i].equipment.values()) and i not in w.armed
        assert not w.p[i].plots
    for e in log[1:]:
        if e.kind!='seek_trophy':
            continue
        assert link(e,'vow') or link(e,'wound')
        sale=transfers.get(e.id,0)
        op=used.get(sale)
        if sale:
            assert log[sale].a==e.b and log[sale].b==e.a and log[sale].delta['paid']==e.delta['price']
        trophies.append(dict(seed=w.seed,request=e.id,who=e.a,owner=e.b,motive=e.why,
             kind=e.delta['species'],trip=e.loc!=e.delta['dest'],transfer=sale,
             gift=e.delta['gift'],operation=op.id if op else 0))
    if '--logs' in sys.argv:
        CACHE.mkdir(exist_ok=True,parents=True)
        names=Reader(w).names
        people={i:[names[i],x.female,x.beast,x.born,x.death,x.parents,getattr(x,'occupations',[])]
                for i,x in w.p.items()}
        with gzip.open(CACHE/f'{w.seed}.gz','wt',encoding='utf8',compresslevel=1) as f:
            f.write(json.dumps(people,ensure_ascii=False)+'\n')
            for e in log[1:]:
                f.write(json.dumps([e.id,e.day,e.kind,e.a,e.b,e.c,e.why,e.refs,e.delta,e.loc],
                                   ensure_ascii=False,separators=(',',':'))+'\n')
    return deals,trophies


def run(seed):
    # ProcessPool на Windows передаёт аргументы командной строки дочерним процессам.
    return check(seed,37,inspect)


if __name__=='__main__':
    worlds,operations,deals,trophies=[],[],[],[]
    results={}
    seeds=[int(s) for s in sys.argv[1:] if s.isdecimal()] or SEEDS
    with ProcessPoolExecutor(4) as pool:
        jobs={pool.submit(run,seed):seed for seed in seeds}
        for job in as_completed(jobs):
            seed=jobs[job]
            try:
                results[seed]=job.result()
                print(seed,len(results[seed][2][0]),len(results[seed][2][1]),flush=True)
            except Exception:
                import traceback
                print('ERROR',seed,flush=True)
                traceback.print_exc()
    assert len(results)==len(seeds)
    for seed in seeds:
        identity,ops,(offers,visits)=results[seed]
        worlds.append(dict(zip(('seed','digest','events'),identity)))
        operations.extend(ops)
        deals.extend(offers)
        trophies.extend(visits)
    if seeds==SEEDS:
        OUT.mkdir(exist_ok=True)
        for name,table in [('worlds',worlds),('operations',operations),('deals',deals),('trophies',trophies)]:
            with (OUT/(name+'.csv')).open('w',newline='') as f:
                writer=csv.DictWriter(f,fieldnames=list(table[0]))
                writer.writeheader()
                writer.writerows(table)
    print(Counter(d['status'] for d in deals))
    print(Counter(d['wish'] for d in deals if d['gift']))
