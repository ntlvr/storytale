"""Карточки и проверяемые нити памяти двенадцатого круга."""
from .guild_reader import coins

FOCUS={'recognition':'Встреча с прошлым','recoil':'Испуг при встрече','old_enemy':'Старая обида',
       'reject_aid':'Отказ от помощи','defy_order':'Отказ служить врагу',
       'forced_service':'Работа на врага','old_vow':'Незавершённая мечта','old_help':'Помощь знакомому',
       'remembered_aid':'Помощь в ответ','ask_rest':'Родня просит погребения',
       'village_plea':'Спор о погребении','deathless_love':'Любовь к умершему',
       'rest_granted':'Возвращение в могилу','keep_bound':'Отказ отпустить',
       'stay_blade':'Скелет помнит близких','leave_legion':'Побег из войска мёртвых',
       'beast_return':'Существо узнало знакомого','beast_refusal':'Существо помнит обиду'}
EVENTS=set(FOCUS)|{'old_brand'}
FORMS=dict(legion='воин мёртвых',stone='окаменение',ghost='дух-хранитель',
           skeleton='скелет на службе',brand='клеймо убийцы',risen='поднятие из могилы',hex='проклятие')
PURPOSE=dict(grain='спасти деревню от голода',family='создать семью',save='спасти близкого',
             hunt='одолеть чудовище',master='достичь вершины ремесла',rich='разбогатеть',
             escape='вырваться на свободу',explore='отыскать сокровище',
             avenge='отомстить',revolt='свергнуть правителя')


def describe_dream(w,vow):
    from ..deeds.epics import FEATS
    e=w.log[vow]
    return FEATS[e.delta['feat']] if e.why=='epic' else PURPOSE.get(e.why,'исполнить клятву')


def memory_line(book,e):
    if e.kind not in EVENTS:
        return
    k,d,i,j=e.kind,e.delta,e.a,e.b
    N,v=book.name,book.v
    x=N(i)
    if k=='old_brand':
        return 5,f'{x} {v("носил",i)} клеймо убийцы'
    b=N(j) if j else ''
    female=book.w.p[i].female
    child='дочь' if j and book.w.p[j].female else 'сына'
    tag=d.get('relation')
    if k=='recognition':
        if tag=='child':
            kin='свою дочь' if child=='дочь' else 'своего сына'
            return 10,f'{x} {v("узнал",i)} среди людей {kin} {N(j,"a")}'
        if tag=='grateful':
            return 10,f'{b} {v("узнал",j)} {N(i,"a")} и {v("вспомнил",j)} прежнюю помощь'
        if book.w.imprints[d['identity']]['spouse']==j:
            return 10,f'{x} {v("узнал",i)} '+('жену ' if book.w.p[j].female else 'мужа ')+N(j,'a')
        return 9,f'{x} и {b} узнали друг друга'
    if k=='recoil':
        if tag=='child':
            retreat='отшатнулась' if child=='дочь' else 'отшатнулся'
            return 11,f'{x} {v("узнал",i)} {child}, но '+('дочь' if child=='дочь' else 'сын')+f' в страхе {retreat}'
        return 9,f'{b} {v("узнал",j)} {N(i,"a")} и в страхе {v("отступил",j)}'
    if k=='old_enemy':
        if tag=='killer':
            return 11,f'{x} {v("узнал",i)} своего убийцу. Это {b}'
        return 8,f'Между {N(i,"i")} и {N(j,"i")} осталась старая вражда'
    if k=='reject_aid':
        if d['job']=='mend':
            return 11,f'{b} не '+('позволила' if book.w.p[j].female else 'позволил')+f' {N(i,"d")} лечить рану'
        return 10,f'{b} {v("отверг",j) if not book.w.p[j].female else "отвергла"} помощь {N(i,"g")}'
    if k=='defy_order':
        return 12,f'{x} {v("отказался",i) if not female else "отказалась"} работать на {N(j,"a")}'
    if k=='forced_service':
        who='своего убийцы' if tag=='killer' else 'врага'
        if d['job']=='forge':
            return 13,f'По приказу {N(e.c,"g")} {x} {v("выковал",i)} меч для {who} {N(j,"g")}'
        return 12,f'По приказу {N(e.c,"g")} {x} теперь на службе у {who} {N(j,"g")}'
    if k=='old_vow':
        dream=describe_dream(book.w,book.w.imprints[d['identity']]['vow'])
        return 12,f'{x} {v("вспомнил",i)} давнюю мечту — {dream}'
    if k=='old_help':
        verb=dict(mend='вылечил',guard='защитил',feed='накормил',rescue='выручил').get(d['job'])
        if verb:
            return 9,f'{x} {v(verb,i)} {N(j,"a")}'
        if d['job']=='forge':
            return 9,f'{x} {v("выковал",i)} меч для {N(j,"g")}'
        return 9,f'{x} {v("снял",i)} порчу с {N(j,"g")}'
    if k=='deathless_love':
        return 14,f'{x} {v("полюбил",i)} {N(j,"a")}, '+('которую' if book.w.p[j].female else 'которого')+f' сам'+('а' if female else '')+f' {v("поднял",i)} из могилы'
    if k=='ask_rest':
        who=('мать' if book.w.p[j].female else 'отца') if d['child'] else N(j,'a')
        past=book.w.imprints[d['identity']]
        if past['spouse']==i:
            title='Вдова' if female else 'Вдовец'
            return 12,f'{title} {x} {v("попросил",i)} {N(e.c,"a")} вернуть {who} в могилу'
        return 12,f'{x} {v("попросил",i)} {N(e.c,"a")} вернуть {who} в могилу'
    if k=='village_plea':
        cause=book.w.log[next(n for n,role in e.refs.items() if role=='evidence')]
        if cause.why=='forge' and cause.c==i:
            pronoun='ей' if female else 'ему'
            return 13,f'{x} {v("возразил",i)}. Ведь {b} '+('выковала' if book.w.p[j].female else 'выковал')+f' {pronoun} меч'
        if d['trade']=='medicine':
            return 13,f'{x} {v("возразил",i)}. Без {N(j,"g")} деревня лишится лекаря'
        return 12,f'{x} {v("напомнил",i)}, как {b} помог'+('ла' if book.w.p[j].female else '')+' людям, и '+v('возразил',i)
    if k=='keep_bound':
        if d['love']:
            return 14,f'{x} не {"смогла" if female else "смог"} отпустить {N(j,"a")} и {v("заплатил",i)} за обряд {coins(d["paid"])}'
        return 12,f'{x} {v("отказался",i) if not female else "отказалась"} вернуть {N(j,"a")} в могилу'
    if k=='rest_granted':
        return 12,f'{x} {v("согласился",i) if not female else "согласилась"} отпустить {N(j,"a")}'
    if k=='remembered_aid':
        reason='расколдовать' if e.why=='stone' else 'снять проклятие с'
        case='a' if e.why=='stone' else 'g'
        return 11,f'{x} {v("заплатил",i)} {N(e.c,"d")} {coins(d["paid"])}, чтобы {reason} {N(j,case)}'
    if k=='stay_blade':
        return 12,f'Даже после смерти {x} не {v("поднял",i)} руку на {N(j,"a")}'
    if k=='leave_legion':
        return 13,f'Узнав {N(j,"a")}, {x} {v("покинул",i)} войско мёртвых'
    if k in ('beast_return','beast_refusal'):
        subject='Дракончик' if e.why=='dragon' else x
        if k=='beast_return':
            return 9,f'{subject} снова помогает {N(j,"d")}'
        return 9,f'{subject} помнит обиду и не хочет помогать {N(j,"d")}'


def audit_past(w):
    for source,p in w.imprints.items():
        e=w.log[source]
        assert e.delta['past']==p
        if p['vow']:
            v=w.log[p['vow']]
            assert v.kind=='vow' and v.a==p['person'] and v.id<source
        if p['death']:
            assert p['death']<source and w.p[p['person']].death==p['death']
            assert p['rank']==w.p[p['person']].career.rank
        for n in w.past_events[source]:
            event=w.log[n]
            assert event.kind in EVENTS and source in event.refs and n>source
            if event.kind=='old_vow':
                assert p['vow'] in event.refs
            if event.kind=='remembered_aid':
                d=event.delta
                assert d['before'][0]-d['after'][0]==d['after'][1]-d['before'][1]==d['paid']
            if event.kind=='village_plea':
                assert 'petition' in event.refs.values() and 'evidence' in event.refs.values()
            if event.kind=='forced_service' and event.delta['relation']=='killer':
                assert p['killer']==event.b
            if event.kind=='rest_granted':
                assert event.b not in w.risen
            if event.kind=='keep_bound' and event.delta['love']:
                assert event.delta['paid']==2*w.d.JOB_PAY and event.delta['love'] in event.refs
    assert not set(w.risen).intersection(w.legion)


def turning_points(w,source):
    """Из жизни после превращения берём первые независимые последствия."""
    points=w.past_events[source]
    chosen={}
    for n in points:
        e=w.log[n]
        if e.kind in ('old_enemy','recognition','recoil'):
            continue
        if e.kind=='old_help' and e.delta['relation']=='grateful':
            continue
        if e.kind in ('old_help','remembered_aid','defy_order','reject_aid','forced_service'):
            if e.kind in chosen:
                continue
            other=e.a if e.kind=='remembered_aid' else e.b
            meeting=w.recognized.get((source,other))
            if meeting and meeting<n:
                chosen[('meet',other)]=meeting
        if e.kind in ('ask_rest','rest_granted','keep_bound','village_plea'):
            chosen[n]=n
        else:
            chosen.setdefault(e.kind,n)
    return sorted(set(chosen.values()))


def add_memories(book):
    """После гибели героя у его последней незавершённой клятвы бывает продолжение."""
    w=book.w
    seen={t for n,t in book.cards}
    ids={n for n,t in book.cards}
    for source in w.recall_by_vow.get(book.a.vow,()):
        origin=w.log[source]
        if origin.delta['form'] not in ('risen','legion','ghost','skeleton'):
            continue
        if source<=book.a.end:
            continue
        points=turning_points(w,source)
        if not points:
            continue
        for n in [source,*points]:
            if n in ids:
                continue
            e=w.log[n]
            pair=book.middle(e)
            if not pair:
                continue
            line=pair[1][0].upper()+pair[1][1:]+'.'
            if line not in seen:
                book.events.append(e)
                book.cards.append((n,line))
                ids.add(n)
                seen.add(line)
        if 'Память прошлой жизни' not in book.tags:
            book.tags.append('Память прошлой жизни')
    book.cards.sort(key=lambda t:t[0])
    book.events=sorted({e.id:e for e in book.events}.values(),key=lambda e:e.id)
