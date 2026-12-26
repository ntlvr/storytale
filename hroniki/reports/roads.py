"""Время из журнала. Одна строка на дорогу, один идентификатор на заказ."""
from collections import Counter
from statistics import median
from packs.fantasy.base.travel import date,SEASON, YEAR
from packs.fantasy.telling.russian import form

MODES=dict(foot='пешком',horse='верхом',wagon='обоз',march='поход',flight='полёт')
REASONS=dict(recalled='получена новая весть',freed='пленник свободен',death='гибель в пути',dead='смерть цели',
             changed='обстоятельства изменились',prison='цель в плену',money='не хватает денег',
             gone='цели нет на месте',closed='дорога закрыта',married='свадьба уже состоялась',
             famine='не хватает еды',supplies='нет припасов',guard='нужно охранять пленников')
ACTIONS=dict(explore='исследование руин',underground='подземелье',escort='в составе отряда',tribute='за данью',scent='по следу крови',kindle='перелёт жар-птицы',
             relocate='смена переправы',shift='смена',craft='заказ',raid='военный поход',roam='кочёвка',ravage='набег',
             pursuit='по следу единорога',marry='свадьба',serve='служба',study='обучение',
             borrow='заём',move='переселение',ransom='выкуп',save='спасение',avenge='месть',
             rule='захват власти',revolt='восстание',recover='возврат',hunt='охота',rob='грабёж',
             trade='обмен',relic='поиск реликвии',work='заработок',duel='поединок',ask='помощь',
             betray='отказ от долга',settle='возврат долга',claim='престол')
ACTIONS['return']='обратный путь'
ACTIONS['epic']='героический поход'


def inspect_roads(w):
    previous=0
    walking={}
    waiting={}
    for e in w.log[1:]:
        d=e.delta
        assert previous<=e.day<w.d.YEARS*YEAR and e.day//SEASON==e.t
        previous=e.day
        if e.kind=='depart':
            assert e.a not in walking and d['route'][0]==e.loc and d['route'][-1]==d['dest']
            walking[e.a]=e.id
        elif e.kind in ('leg','freight_leg'):
            assert d['days']>0
            if e.kind=='leg':
                assert walking[e.a]==d['journey']
                source=w.log[d['journey']]
                assert d['origin'] in w.s[e.loc].links or source.delta['mode']=='flight'
                assert e.day==w.log[next(iter(e.refs))].day+d['days']
            else:
                assert d['origin'] in w.s[e.loc].links
        elif e.kind in ('miss','arrive'):
            assert walking.pop(e.a)==d['journey']
            if e.kind=='arrive':
                assert e.loc==d['dest'] and d['days']==e.day-w.log[d['journey']].day>0
        elif e.kind in ('attack','win','marry','study','serve','pursuit','raid','ransom'):
            assert e.a not in walking and e.b not in walking,(e,walking)
        elif e.kind in ('aid','turn','practice','work','make','smelt'):
            assert e.a not in walking
        if e.kind=='dispatch' and d['lot']:
            waiting[d['lot']]=d['order']
        elif e.kind=='delivery':
            assert e.a not in walking and e.day>w.log[d['order']].day
            if d['lot']:
                assert waiting.pop(d['lot'])==d['order']
        elif e.kind in ('lost','cache'):
            waiting.pop(d['lot'],None)
        elif e.kind=='make':
            assert d['lot'] not in waiting
        elif e.kind=='win':
            assert not any(hit['lot'] in waiting for hit in d['hits'])
    assert set(walking)==set(w.trips)
    assert set(waiting)=={key for key in w.freight if key>0}


def summary(w):
    durations=[e.delta['days'] for e in w.log[1:] if e.kind=='arrive' and not w.p[e.a].beast]
    cargo=[e.delta['days'] for e in w.log[1:] if e.kind=='delivery']
    misses=Counter(e.delta['reason'] for e in w.log[1:] if e.kind=='miss')
    return dict(departed=w.hits['depart'],arrived=w.hits['arrive'],ongoing=len(w.trips),
                missed=dict(misses),median_days=median(durations) if durations else None,
                denied=w.hits['no_trip'],deliveries=len(cargo),in_transit=len(w.freight),
                median_freight=median(cargo) if cargo else None)


def roads(w,r):
    ends={e.delta['journey']:e for e in w.log[1:] if e.kind in ('arrive','miss')}
    yield '№ выезда\tДата\tID\tИмя\tЦель\tТранспорт\tПлан пути\tРасчёт дней\tЛичные расходы\tКазна\tДата исхода\tФакт дней\tИтог'
    for e in w.log[1:]:
        if e.kind!='depart':
            continue
        d=e.delta
        end=ends.get(e.id)
        reason=REASONS.get(end.delta['reason'],'прибытие') if end else 'в пути'
        route=' → '.join(w.d.PLACES[i] for i in d['route'])
        yield '\t'.join(map(str,(e.id,date(e.day),e.a,r.names[e.a],ACTIONS.get(e.why,e.why),
                    MODES[d['mode']],route,d['estimate'],d['paid'],d['subsidy'],
                    date(end.day) if end else '',end.day-e.day if end else '',reason)))


def elapsed(n):
    if n%10==1 and n%100!=11:
        return f'{n} день'
    if n%10 in (2,3,4) and n%100 not in (12,13,14):
        return f'{n} дня'
    return f'{n} дней'


def shipments(w,r):
    yield '№ заказа\tГруз\t№ лота\tОтправлен\tОткуда\tПолучатель при отправке\tДоставлен\tКуда\tКому\tДней\tСбор с продавца'
    for e in w.log[1:]:
        if e.kind!='delivery':
            continue
        n=e.delta['order']
        order=w.log[n]
        dispatch=w.log[n+1]
        if dispatch.kind!='dispatch' or dispatch.delta['order']!=n:
            dispatch=next(q for q in r.by_origin[n] if q.kind=='dispatch')
        lot=e.delta['lot']
        if lot:
            name={'horn':'рог единорога','blade':'легендарный меч','scale':'чешуя дракона',
                  'ash':'пепел феникса','heart':'сердце великана'}[w.goods[lot].kind]
        else:
            name=order.delta['item']
        yield '\t'.join(map(str,(n,name,lot or '',date(dispatch.day),w.d.PLACES[dispatch.loc],
                 r.names[dispatch.a],date(e.day),w.d.PLACES[e.loc],r.names[e.a],
                 e.delta['days'],dispatch.delta['fee'])))


def rescues(w,r):
    """Из всех сорванных спасений выводим только подтверждённые освобождения
    в промежутке между отъездом и прибытием. Идентификаторы ведут в журнал."""
    freed={}
    count=0
    for e in w.log[1:]:
        if e.delta.get('free'):
            freed[e.delta['free']]=e
        if e.kind!='miss' or e.why not in ('save','ransom') or e.delta['reason']!='freed':
            continue
        start=w.log[e.delta['journey']]
        release=freed.get(start.c)
        goal=next((i for i,reason in start.refs.items() if reason=='motive'),None)
        if not release or not goal or release.day<=start.day or release.day>=e.day:
            continue
        capture=w.log[goal]
        if capture.kind!='capture' or capture.b!=start.c or capture.id not in release.refs:
            continue
        count+=1
        yield f'Поездка {count}. События №{goal}, {start.id}, {release.id}, {e.id}'
        known=set()
        yield f'1. {date(capture.day)}  {r.event(goal,0,known)}'
        victim=form(r.names[start.c],'a')
        hero=r.names[start.a]
        if start.c in w.p[start.a].parents:
            victim=('мать ' if w.p[start.c].female else 'отца ')+victim
        went='отправилась' if w.p[start.a].female else 'отправился'
        why='выкупить' if e.why=='ransom' else 'освободить'
        yield f'2. {date(start.day)}  {hero} {went} {MODES[start.delta["mode"]]} {why} {victim}.'
        text=r.event(release.id,0,known)
        arrival=next((w.log[i] for i,reason in release.refs.items() if reason=='arrival'),None)
        if arrival:
            other=w.log[arrival.delta['journey']]
            if other.a==release.a and other.c==start.c:
                ride=MODES[other.delta['mode']]
                cost=elapsed(arrival.delta['days'])
                if release.a in w.p[start.a].parents:
                    subject=('Мать' if w.p[release.a].female else 'Отец')+' '+form(hero,'g')
                else:
                    subject=r.names[other.a]
                verb='добралась' if w.p[release.a].female else 'добрался'
                text+=f' {subject} {verb} {ride} за {cost}.'
        yield f'3. {date(release.day)}  {text}'
        arrived='прибыла' if w.p[start.a].female else 'прибыл'
        yield f'4. {date(e.day)}  {hero} {arrived} через {elapsed(e.day-release.day)} после освобождения.'
        yield ''
    if not count:
        yield 'За век не было подтверждённых освобождений между выездом и прибытием.'
