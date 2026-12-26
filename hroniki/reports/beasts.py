"""Статистика по видам и цепочки по ID конкретных чудовищ."""
from collections import Counter,defaultdict
from types import SimpleNamespace
from packs.fantasy.creatures.bestiary import SPECIES
from packs.fantasy.base.travel import date


def stats(w):
    harmful=Counter()
    active=Counter()
    effects=Counter()
    peaks=Counter()
    kills=Counter()
    for e in w.log[1:]:
        if e.kind=='peril':
            effects[e.why]+=1
            peaks[e.a]=max(peaks[e.a],e.delta['level'])
        elif e.kind=='kill' and e.a in w.beasts:
            kills[w.p[e.a].beast]+=1
        elif e.kind in ('feather','thaw','repel','dispel','revive','blight','reflect','rest'):
            effects[e.kind]+=1
        elif e.kind=='aid' and e.why=='oath':
            effects['oath']+=1
    for i in w.beasts:
        x=w.p[i]
        harmful[x.beast]+=1
        if x.alive:
            active[x.beast]+=1
    return dict(spawned=harmful,alive=active,effects=effects,slain_by_beasts=kills,
                bounties=w.hits['bounty'],prizes=len(w.payouts),petrified=len(w.stone),
                peak_levels=Counter(peaks.values()),ice=len(w.ice))


def audit_beasts(w):
    assert sum(w.p[i].beast=='hoard' for i in w.beasts)==1
    assert set(w.dangers)=={i for i in w.beasts if w.p[i].alive}
    assert all(w.p[i].home==a and i in w.dangers for a,i in w.lairs.items())
    assert all(w.p[i].alive and w.p[i].capture==n and w.p[w.p[i].prisoner].beast=='basilisk'
               for i,n in w.stone.items())
    prizes=set()
    for e in w.log[1:]:
        d=e.delta
        if e.kind=='peril':
            x=w.p[e.a]
            assert x.beast in SPECIES and (not x.death or e.id<x.death)
            assert 1<=d['level']<=5
            if e.why in ('toll','tribute'):
                assert d['amount']>0 and e.b
        elif e.kind=='prize':
            assert e.b not in prizes and w.p[e.b].death in e.refs
            assert d['reward']>=0 and d['gold']>=0
            if d['reward']:
                contract=next(w.log[n] for n,r in e.refs.items() if r=='bounty')
                assert contract.b==e.b and d['reward']<=contract.delta['reward']
            prizes.add(e.b)
        elif e.kind=='blight':
            assert d['normal']>d['actual']>=1
        elif e.kind=='revive':
            assert any(w.log[n].why=='stone' and w.log[n].b==e.a for n in e.refs)
        elif e.kind=='awaken' and e.why=='skeleton':
            assert w.p[e.b].death in e.refs and w.p[e.b].service in (e.c,0)     # присяга кончается со смертью господина
    assert prizes==set(w.payouts)


def ledger(w,r):
    yield 'Дата\tСобытие\tID существа\tВид\tИмя\tМесто\tФакт\tУровень\tПричины'
    for e in w.log[1:]:
        if e.kind in ('awaken','peril','thaw','feather','blight','rest','dispel'):
            i=e.a
        elif e.kind in ('bounty','summons','prize','repel','reflect'):
            i=e.b
        elif e.kind in ('attack','kill','aid','turn','release') and any(j in w.beasts for j in (e.a,e.b,e.c)):
            i=next(j for j in (e.a,e.b,e.c) if j in w.beasts)
        elif e.kind=='revive':
            i=w.log[next(n for n,v in e.refs.items() if v=='curse')].a
        else:
            continue
        yield '\t'.join(map(str,(date(e.day),e.id,i,r.role(i,0),r.names[i],w.d.PLACES[e.loc],
                 r.event(e.id,0,set()),e.delta.get('level',''),','.join(map(str,e.refs)))))


def victories(w,r):
    """Собираем цепочку о гибели особи. Учитываем прежнюю потерю
    и подтверждённые последствия победы."""
    perils=defaultdict(list)
    victims=defaultdict(list)
    calls={}
    revived={}
    thaws={}
    for e in w.log[1:]:
        if e.kind=='peril':
            perils[e.a].append(e)
        if e.kind=='bounty':
            calls[e.b]=e
        if e.kind=='kill' and e.a in w.beasts:
            victims[e.a].append(e)
        if e.kind=='revive':
            revived[next(n for n,k in e.refs.items() if k=='curse')]=e
        if e.kind=='thaw':
            thaws[next(n for n,k in e.refs.items() if k=='cause')]=e
    for death in w.log[1:]:
        if death.kind!='kill' or death.b not in perils:
            continue
        beast=death.b
        harm=perils[beast][0]
        core={harm.id,death.id}
        extra=set()
        history=set()
        loss=victims[beast][-1] if victims[beast] else None
        if beast in calls:
            extra.add(calls[beast].id)
        if beast in w.payouts:
            core.add(w.payouts[beast])
        if death.id in thaws:
            thaw=thaws[death.id]
            core.discard(harm.id)
            core.update((thaw.id,next(n for n,r in thaw.refs.items() if r=='ice')))
        for h in perils[beast]:
            if h.id in revived and revived[h.id].id>death.id:
                core.discard(harm.id)
                core.update((h.id,revived[h.id].id))
                break
        win=w.log[next(iter(death.refs))]
        if win.kind=='win':
            attack=w.log[next(n for n,k in win.refs.items() if k=='contest')]
            if attack.why=='avenge':
                loss=next((v for v in victims[beast] if v.b==attack.c),None)
                if not loss:
                    continue
            core.add(attack.id)
            for j,k in win.refs.items():
                if k!='support':
                    continue
                core.add(j)
                ally=w.log[j]
                # Известно, почему спутник вступился. Показываем давнее
                # спасение, если в журнале оно прямо названо причиной помощи.
                for n,reason in ally.refs.items():
                    bond=w.log[n]
                    if reason!='bond' or bond.kind!='release' or bond.delta['free']!=ally.a:
                        continue
                    cell=next((i for i,t in bond.refs.items() if t=='cell'),0)
                    if cell and w.log[cell].a==beast:
                        history.update((cell,bond.id))
            extra.add(win.id)
            extra.update(n for n in attack.refs if w.log[n].kind=='summons')
        elif win.kind=='reflect':
            core.add(win.id)
        else:
            continue
        if loss:
            core.add(loss.id)
            prior=w.log[next(iter(loss.refs))]
            if prior.kind=='win':
                strike=w.log[next(n for n,k in prior.refs.items() if k=='contest')]
                if strike.a==loss.b and strike.b==beast:
                    core.add(strike.id)
        for ids in ([core|history,core] if history else [core]):
            candidate=SimpleNamespace(goal=SimpleNamespace(owner=death.a),core=sorted(ids),
                                      optional=sorted(extra-ids))
            cards=r.fit(candidate)
            if cards:
                break
        if cards:
            assert len(cards) in (4,6,8) and all(len(t.split())<=15 for _,t in cards)
            yield death.id,beast,cards


def defeats(w,r):
    """Финалом неудачной охоты может стать смерть или окаменение героя.
    Такая запись сохраняется, даже если другой человек когда-нибудь победит."""
    for end in w.log[1:]:
        if not (end.kind=='kill' or end.kind=='peril' and end.why=='stone'):
            continue
        if end.a not in w.beasts:
            continue
        win=next((w.log[j] for j in end.refs if w.log[j].kind=='win'),None)
        if not win or win.a!=end.a or win.b!=end.b:
            continue
        attack=w.log[next(j for j,k in win.refs.items() if k=='contest')]
        if attack.why!='hunt' or attack.a!=end.b:
            continue
        start=next((w.log[n] for n in attack.refs if w.log[n].kind=='summons'),None)
        if not start:
            continue
        harm=next(n for n,k in start.refs.items() if k=='peril')
        core={harm,start.id,attack.id,end.id}
        core.update(n for n,k in win.refs.items() if k=='support')
        core.update(e.id for e in r.by_origin[win.id] if e.kind=='kill' and e.why=='aid')
        optional={win.id}
        optional.update(n for n,k in start.refs.items() if k=='bounty' and n>harm)
        candidate=SimpleNamespace(goal=SimpleNamespace(owner=end.b),core=sorted(core),
                                  optional=sorted(optional-core))
        cards=r.fit(candidate)
        if cards:
            yield end.id,end.a,cards


def adventures(w,r):
    for _,i,cards in sorted([*victories(w,r),*defeats(w,r)]):
        assert len(cards) in (4,6,8) and all(len(text.split())<=15 for _,text in cards)
        yield i,cards


def books(w,r):
    for j,(i,cards) in enumerate(adventures(w,r),1):
        yield f'Хроника {j}. Существо №{i}. События '+', '.join(str(n) for ids,_ in cards for n in ids)
        for k,(_,text) in enumerate(cards,1):
            yield f'{k}. {text}'
        yield ''
