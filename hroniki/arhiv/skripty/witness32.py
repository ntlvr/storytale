"""Наблюдение за поступками, без вмешательства в выбор действий."""
import json
from collections import Counter,defaultdict
from engine.runtime import YEAR
from packs.fantasy.nature32 import KINDS
from packs.fantasy.people27 import link
from packs.fantasy.russian import Reader
from centuries import CACHE,FRESH

NEW=set(('threat_reply threat_demand beast_bargain tribute_help threat_exposed threat_spared '
         'toll_lie threat_carried blood_demand rescue_choice captor_terms exchange_free '
         'rescue_answer rescue_blocked captor_bound beast_ransom beast_free beast_spare '
         'beast_terms beast_care grain_choice beast_crowd beast_response beast_guard').split())


def observe(w):
    # Не изменяем общую таблицу обработчиков. Проверяем состояние в момент
    # поступка, пока человек ещё не успел уехать, умереть или попасть в плен.
    w._handlers=w._handlers.copy()
    w.errors32=[]
    for k in NEW|{'legend_origin','peril','attack','restore','refuse_wish','wish_crown','bargain'}:
        w._handlers[k]=(*w._handlers.get(k,()),check)


def check(w,e):
    x,y=w.p.get(e.a),w.p.get(e.b)
    def error(key):
        w.errors32.append([e.id,e.kind,e.why,key])
    if e.kind=='legend_origin':
        if not w.saw_deed32(y,w.log[e.delta['fact']],x.id):
            error('witness')
    elif e.kind in ('restore','refuse_wish','wish_crown','bargain'):
        if y and y.beast=='spirit' and not w.genie_client32(x,y):
            error('genie')
    elif e.kind=='attack' and e.why!='enforce':
        return
    elif e.kind=='peril' and e.why not in ('tribute','toll','detour'):
        return
    else:
        if not x.alive or x.prisoner or x.id in w.stone:
            error('actor')
        if e.kind in ('beast_guard','beast_care','rescue_choice','threat_demand','attack',
                      'beast_crowd','beast_response','grain_choice','peril','tribute_help'):
            if not y.alive or y.prisoner or x.home!=y.home or y.id in w.stone:
                error('meeting')
        if e.kind=='beast_guard' and e.why!='favourite':
            error('place')
        if e.kind=='rescue_choice':
            z=w.p[e.c]
            if not z.alive or z.prisoner!=y.id or z.home!=x.home or not w.present(z.id):
                error('prisoner')
        if e.kind in ('rescue_choice','beast_care') and x.beast=='devil' and not link(e,'claim'):
            error('charity')
        if e.kind=='beast_ransom':
            r=w.log[link(e,'result')]
            if not r or r.kind!='captor_terms' or not r.delta['accepted']:
                error('terms')


def brief(e):
    d=e.delta
    return [e.id,1+e.day//YEAR,e.kind,e.why,e.a,e.b,e.c,e.loc,e.refs,
            {k:d[k] for k in ('amount','price','method','bluff','power','accepted','paid',
                              'level','pressure','until','favourite','seed','bonus','changed',
                              'cash','burden','helper','offer','pledge','resolve','supply','scores') if k in d}]


def inspect32(w,kinds,row,data):
    errors=w.errors32
    refs=defaultdict(list)
    for k in ('threat_reply','threat_carried','threat_exposed','peril','blood_demand'):
        for e in kinds[k]:
            for i in e.refs:
                if w.log[i].kind=='threat_demand':
                    refs[i].append(e)
    for e in kinds['toll_lie']:
        if e.why=='passed':
            r=w.log[link(e,'reply')]
            refs[link(r,'demand')].append(e)
    for e in kinds['threat_demand']:
        children=refs[e.id]
        answers=[r for r in children if r.kind=='threat_reply']
        outcomes=[r for r in children if r.kind in ('threat_carried','threat_exposed','peril','toll_lie')]
        if len(answers)!=1 or len(outcomes)!=1:
            errors.append([e.id,'outcome'])
        if any(r.kind=='peril' and r.why==e.why and
               (r.delta.get('amount',0)<=0 or r.b!=e.b or r.a!=e.a) for r in outcomes):
            errors.append([e.id,'payment'])
        if any(r.kind=='blood_demand' for r in children) and not any(
                r.kind=='threat_carried' for r in outcomes):
            errors.append([e.id,'hostage'])
    beasts={i:x.beast for i,x in w.p.items() if x.beast and x.beast!='wolf'}
    for i in beasts:
        if w.p[i].job is not None or w.p[i].dream:
            errors.append([i,'trade'])
    acts=defaultdict(Counter)
    byid={}
    for i,k in beasts.items():
        byid.setdefault(k,i)
    byid['hoard']=w.wyrm
    wolf=next((e.a for e in kinds['harm_trigger'] if e.why in ('beast','restrained')),0)
    if wolf:
        byid['wolf']=wolf
    rev={i:k for k,i in byid.items()}
    current=set()
    histories=defaultdict(list)
    facts=[]
    actions=NEW|{'fiend','hell_tithe','soul_taken','offer_price','attack','dispel','peril'}
    for e in w.log[1:]:
        if e.kind=='harm_trigger' and e.why in ('beast','restrained'):
            current.add(e.a)
        category=beasts.get(e.a) or ('wolf' if e.a in current else '')
        if category:
            acts[category][e.kind+'/'+e.why]+=1
        if (category and w.p[e.a].death and e.id>w.p[e.a].death and
            e.kind in actions):
            errors.append([e.id,e.kind,e.why,'dead'])
        if (e.kind in NEW or e.kind in ('hell_closed','dispel','restore','refuse_wish','wish_crown','bargain')
            or e.kind=='peril' and e.why in ('tribute','toll','detour')
            or e.why=='enforce' or e.kind in ('capture','kill','accord','beast_refusal')
            and (e.a in beasts or e.b in beasts)):
            facts.append(brief(e))
        if w.seed in FRESH[32]:
            for i in rev.keys() & {e.a,e.b,e.c,*e.affected}:
                if i!=wolf or i in current:
                    histories[i].append(brief(e))
        if e.kind in ('harm_effect','harm_choice') and e.why=='amnesia':
            current.discard(e.a)
    data['changes32']=dict(errors=errors,acts=acts,events=facts,beasts=beasts)
    if w.seed in FRESH[32]:
        names=Reader(w).names
        out={}
        for k,i in byid.items():
            x=w.p[i]
            out[k]=dict(seed=w.seed,who=i,name=names[i],death=x.death,
                        kind=k,events=histories[i])
        (CACHE/f'life32-{w.seed}.json').write_text(json.dumps(out,ensure_ascii=False),encoding='utf8')


def sample():
    out=defaultdict(list)
    for seed in FRESH[32]:
        for k,v in json.loads((CACHE/f'life32-{seed}.json').read_text(encoding='utf8')).items():
            if k=='hoard' or len(out[k])<3:
                out[k].append(v)
    return [v for k in KINDS for v in out[k]]


def blind(v):
    # Имена, номера участников и признаки вида в причинах убраны.
    # Оставляем направление события и действие. Без сокращения повторов.
    for n,year,k,why,a,b,c,loc,refs,d in v['events']:
        if v['who'] not in (a,b,c):
            continue
        role='ABC'[(a,b,c).index(v['who'])]
        for token in ('wolf','devil','dragon','fairy'):
            k=k.replace(token,'unknown')
        if any(t in why for t in (*KINDS,'dragon','fairy')):
            why='-'
        yield f"{year} {role} {k} {why} {d.get('method','')}".rstrip()


def cases():
    from unittest.mock import patch
    from test_nature32 import NatureTests
    for pressure in (93,68,8):
        t=NatureTests()
        t.setUp()
        w,x,y,z=t.w,t.x,t.y,t.z
        z.receive(322-z.money)
        if pressure==68:
            z.odd='rebel'
            z.traits=(9,2,9,7)
            z.fear='defeat'
        elif pressure==8:
            z.traits=(8,1,9,1)
        before=x.money,z.money
        start=len(w.log)
        memory=t.prison()
        with patch.object(w,'pressure32',return_value=pressure):
            w.care31(x,y,memory)
        yield dict(pressure=pressure,traits=z.traits,before=before,after=[x.money,z.money],
                   prisoner=y.prisoner,events=[brief(e) for e in w.log[start:]])


if __name__=='__main__':
    from pathlib import Path
    from random import Random
    path=Path('checks32')
    seq=sample()
    labels=list(range(len(seq)))
    Random(32).shuffle(labels)
    with (path/'blind.txt').open('w',encoding='utf8') as f:
        for j,i in enumerate(labels,1):
            seq[i]['case']=j
            print(f'\n#{j}',*blind(seq[i]),sep='\n',file=f)
    for name,info in [('lives32',seq),('ransom',list(cases()))]:
        (path/f'{name}.json').write_text(json.dumps(info,ensure_ascii=False),encoding='utf8')
