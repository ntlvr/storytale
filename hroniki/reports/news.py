"""Проверка передачи сведений и подборка по прямым ссылкам журнала."""
from collections import Counter
from statistics import median
from packs.fantasy.base.travel import date
from packs.fantasy.telling.russian import form

CHANNEL=dict(letter='письмо',witness='лично',rumor='слух',decree='глашатай',legacy='завещание')
REASON=dict(notice='сообщение',slander='оговор',mistake='ошибка',repeat='пересказ',echo='нимфа эха')


def ref(event,relation):
    return next((n for n,k in event.refs.items() if k==relation),0)


def chain(w,end):
    path=[]
    n=ref(end,'chain')
    while n:
        e=w.log[n]
        path.append(e)
        n=ref(e,'chain')
    return path[::-1]


def outcome(w,attack):
    # Боевые последствия могут включать гибель помощника прежде развязки.
    win=next(e for e in w.log[attack.id+1:attack.id+12]
             if e.kind=='win' and ref(e,'contest')==attack.id)
    return next((e for e in w.log[win.id+1:win.id+120]
                 if win.id in e.refs and e.why!='aid' and
                 e.kind in ('kill','capture','spare','wound','survive','evade')),win)


def false_attacks(w):
    for e in w.log[1:]:
        if e.kind!='attack' or e.why!='avenge':
            continue
        news=w.log[ref(e,'motive')]
        if news and news.kind=='news' and news.b!=news.delta['true']:
            yield news,e,outcome(w,e)


def late_raids(w):
    for e in w.log[1:]:
        if e.kind=='attack' and e.why=='raid':
            peace=w.truces.get(ref(e,'motive'))
            if peace and peace<e.id:
                yield w.log[peace],e


def information(w):
    wrong=list(false_attacks(w))
    late=list(late_raids(w))
    c=Counter()
    ages=[]
    for e in w.log[1:]:
        d=e.delta
        if e.kind=='send':
            c['sent_'+d['channel']]+=1
        if e.kind=='news':
            if e.why=='rumor':
                c['heard']+=1
                c['false']+=e.b!=d['true']
                c['mirror']+=bool(d['mirror'] and d['original']!=e.b)
            c['corrected']+=d['changed']
        if e.kind in ('letter','news') and e.why=='letter':
            ages.append(d['age'])
        if e.kind=='miss' and d['reason']=='recalled':
            c['recall_'+e.why]+=1
        if e.kind=='relay' and e.why=='echo':
            c['echo']+=1
    return dict(c,ignored=w.hits['doubt'],median_letter=median(ages) if ages else 0,
                wrong_attacks=len(wrong),wrong_kills=sum(e.kind=='kill' and e.b==a.b for _,a,e in wrong),
                late_corrections=sum(w.corrections.get(n.id,0)>a.id for n,a,e in wrong),
                late_raids=len(late),max_late=max((a.day-p.day for p,a in late),default=0))


def audit_post(w):
    last={}
    for e in w.log[1:]:
        d=e.delta
        if e.kind in ('letter','news','doubt','proclaim'):
            fact=w.log[d['fact']]
            assert e.day>=fact.day and ref(e,'report')==fact.id
            assert d['age']==e.day-fact.day
            if e.kind=='proclaim':
                continue
            if e.kind=='news':
                assert fact.kind=='kill' and fact.a==d['true'] and fact.b==e.c
                assert e.why=='rumor' or e.b==fact.a
            if e.why!='witness':
                route=chain(w,e)
                assert route[0].kind=='send' and route[0].b==e.a
                assert route[0].delta['fact']==d['fact']
            if e.kind!='doubt':
                key=e.a,e.kind,e.c
                assert ref(e,'previous')==last.get(key,0)
                if key in last:
                    old=w.log[last[key]].delta
                    assert (d['fact'],d['confidence'])>(old['fact'],old['confidence'])
                last[key]=e.id
        elif e.kind=='post_leg':
            assert d['origin'] in w.s[e.loc].links
            prev=w.log[ref(e,'chain')]
            assert prev.loc==d['origin'] and e.day>prev.day
        elif e.kind=='relay' and e.why=='echo':
            assert w.log[ref(e,'chain')].delta['claim']==d['claim']
        elif e.kind in ('attack','depart','ransom') and e.why in ('save','ransom','raid','avenge'):
            cause=w.log[ref(e,'motive')]
            if not cause:
                continue
            heard=w.log[ref(e,'heard')]
            if cause.kind=='war':
                assert heard and heard.why=='war' and heard.delta['war']==cause.id
            if cause.kind=='capture' and e.why in ('save','ransom'):
                assert heard and heard.a==e.a and heard.delta['fact']==cause.id
            if cause.kind=='news':
                assert cause.a==e.a and cause.b==e.b
                assert w.corrections.get(cause.id,e.id+1)>e.id


def dispatches(w,r):
    yield '№\tДата\tФакт №\tДней\tКанал\tАдресат или место\tО ком\tПереданное имя\tПринятое имя\tРешение\tМаршрут\tЦепочка'
    def name(i):
        return f'{r.names[i]} (№{i})' if i else '—'
    for e in w.log[1:]:
        if e.kind not in ('news','letter','doubt','proclaim'):
            continue
        d=e.delta
        path=chain(w,e)
        nodes=[w.d.PLACES[a.loc] for a in path if a.kind in ('send','post_leg')]
        changes=' → '.join(REASON[a.why] for a in path if a.kind in ('send','relay'))
        decision='отклонено' if e.kind=='doubt' else 'исправлено' if d.get('changed') else 'принято'
        if e.kind=='proclaim':
            decision='война' if e.why=='war' else 'мир'
        yield '\t'.join(map(str,(e.id,date(e.day),d['fact'],d['age'],CHANNEL.get(e.why,'глашатай'),
                       w.d.PLACES[e.loc] if e.kind=='proclaim' else name(e.a),name(e.c),
                       name(d.get('original')),name(e.b) if d.get('accepted') else '—',
                       decision,' → '.join(nodes),changes)))


def consequences(w,r):
    yield 'Все нападения по ложному обвинению в порядке событий. Даты указаны по календарю мира.'
    yield ''
    for j,(news,attack,end) in enumerate(false_attacks(w),1):
        fact=w.log[news.delta['fact']]
        path=chain(w,news)
        cause=next((e for e in reversed(path) if e.why in ('mistake','slander')),None)
        correction=w.corrections.get(news.id)
        events=[fact,news,attack,end]
        if correction:
            if cause:
                events.insert(1,cause)
            events.append(w.log[correction])
        yield f'Случай {j}. События '+', '.join('№'+str(e.id) for e in events)
        known=set()
        for k,e in enumerate(events,1):
            if cause and e.id==cause.id:
                actor=r.names[cause.a]
                verb=('оговорил' if cause.why=='slander' else 'по ошибке обвинил')
                verb+='а' if w.p[cause.a].female else ''
                text=f"{actor} {verb} {form(r.names[news.b],'a')}."
            elif e.id==correction:
                text=f"Гонец принёс письмо для {form(r.names[attack.a],'g')}. Свидетель указал на {form(r.names[e.b],'a')}."
            else:
                text=r.event(e.id,attack.a,known)
            yield f'{k}. {date(e.day)}  {text}'
        yield ''
    yield 'Нападения после заключения мира по ранее объявленным приказам'
    for peace,e in late_raids(w):
        yield f"{date(peace.day)}  Мир заключён. {date(e.day)}  Бой №{e.id}. {r.event(e.id,0,set())}"
