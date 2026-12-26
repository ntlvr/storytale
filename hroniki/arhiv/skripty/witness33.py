"""Проверка просьб, разорения и походов по журналу, без поиска книг."""
from collections import Counter
import csv,json
from pathlib import Path
from packs.fantasy.people27 import link

NEW=set(('friend_request friend_answer friend_pass seek_friend friend_miss punishment '
         'friend_shelter friend_warning fury devastation roof_lost shop_lost rebuilt shelter_cost shift_displaced '
         'distress relief_council relief_unheard relief_cancel relief_march relief_battle '
         'relief_appeal relief_miss').split())


def inspect33(w,kinds,row,data):
    counts=Counter()
    events=[]
    for e in kinds['friend_request']:
        past=w.log[link(e,'memory')]
        assert past and (past.a,past.b)==(e.b,e.a) and link(e,'need')
        assert e.a!=e.b and (not w.p[e.a].death or e.id<w.p[e.a].death)
        assert not w.p[e.b].death or e.id<w.p[e.b].death
        counts[w.p[e.b].beast+'_'+e.why]+=1
    for e in kinds['friend_answer']:
        ask=w.log[link(e,'request')]
        assert ask.kind=='friend_request' and (ask.b,ask.a)==(e.a,e.b)
    assert len(kinds['friend_answer'])==len(kinds['friend_request'])
    for k in ('friend_pass','punishment','friend_shelter'):
        for e in kinds[k]:
            answer=w.log[link(e,'answer')]
            assert answer.kind=='friend_answer' and answer.why=='accept'
            if k=='friend_pass':
                assert (answer.a,answer.b)==(e.b,e.a) and link(e,'road')
            if k=='punishment':
                assert (answer.a,answer.b,answer.c)==(e.a,e.c,e.b)
                counts[w.p[e.a].beast+'_attacks']+=1
    for e in kinds['devastation']:
        trigger=w.log[link(e,'choice')]
        assert trigger and trigger.kind=='fury' and link(trigger,'incident')
        assert trigger.loc==e.loc and 0<e.delta['percent']<=100
        counts['total_loss']+=e.delta['percent']==100
        counts['fatalities']+=e.delta['loss']
    for e in kinds['relief_battle']:
        assert w.log[link(e,'march')].kind=='relief_march'
        counts['fallen']+=e.delta['loss']
    for e in kinds['beast_care']:
        if e.why=='guard':
            assert link(e,'answer') and link(e,'need')
    for i in w.room33:
        x=w.p[i]
        home=w.houses33[w.room33[i]]
        assert x.alive and home.site==x.domicile and i in home.family
        assert bool(home.broken)==(i in w.displaced33)
    for e in w.log[1:]:
        if e.kind in NEW:
            counts[e.kind]+=1
            counts[e.kind+'/'+e.why]+=1
            events.append([e.id,e.day,e.kind,e.why,e.a,e.b,e.c,e.loc,e.refs,e.delta,e.affected])
    data['changes33']=dict(counts=counts,events=events,homes=sum(bool(h.family) for h in w.houses33.values()),
                           displaced=len(w.displaced33),closed=len(w.closed33))


if __name__=='__main__':
    from evidence import read,CONTROL,FRESH
    out=Path('checks33')
    out.mkdir(exist_ok=True)
    rows=[]
    extra=range(939001,939021)
    for group in (CONTROL,FRESH[33],extra):
        for seed in group:
            world=read(33,seed)
            x=world['details']['changes33']
            assert not world['details']['changes32']['errors'],seed
            counts=Counter(x['counts'])
            for n,day,kind,why,a,b,c,loc,refs,delta,affected in x['events']:
                if kind=='friend_answer':
                    counts[delta['service']+'_'+why]+=1
                if kind=='devastation' and delta['after']==0:
                    counts['no_roofs']+=1
                if kind=='rebuilt' and 'journey' in refs.values():
                    counts['guest_builder']+=1
            rows.append(dict(seed=seed,homes=x['homes'],displaced=x['displaced'],closed=x['closed'],**counts))
        sums=Counter()
        for row in rows[-20:]:
            sums.update(row)
        print(group[0],{k:v for k,v in sums.items() if '/' not in k or k.startswith('friend_request/')})
    keys=sorted(set().union(*rows)-{'seed'})
    with (out/'audit.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['seed',*keys],restval=0)
        writer.writeheader()
        writer.writerows(rows)
    extra_worlds=[read(33,s) for s in extra]
    with (out/'extra.csv').open('w',encoding='utf-8-sig',newline='') as f:
        keys=list(dict.fromkeys(k for w in extra_worlds for k in w['row']))
        writer=csv.DictWriter(f,fieldnames=keys)
        writer.writeheader()
        writer.writerows(w['row'] for w in extra_worlds)
    with (out/'extra.json').open('w',encoding='utf8') as f:
        json.dump({w['row']['seed']:w['details']['changes33'] for w in extra_worlds},f,ensure_ascii=False)
