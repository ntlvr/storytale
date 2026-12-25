"""Короткие карточки читаются только из подтверждённых фактов."""
from .guild_reader import coins


def epic_intro(book):
    from .epics import FEATS,CAUSES
    key=book.vow.delta['feat']
    title=book.r.role(book.hero,0)
    cause=CAUSES[key]
    want=FEATS[key]
    if key in ('evacuate','convoy'):
        source=book.w.log[book.w.epic_tasks[book.a.vow].source]
        cause='Когда открылись врата,' if source.kind=='gate_open' else 'Когда пришла порча,'
        if key=='evacuate':
            want='вывести жителей из долины'
    if key=='underworld':
        want=f"вернуть из царства мёртвых душу {book.name(book.vow.b,'g')}"
    if key=='necromancer':
        want+=' '+book.name(book.vow.b,'a')
    return f'{cause} {title} {book.h} {book.v("мечтал")} {want}'


def epic_line(book,e):
    from .epics import EPICS
    if e.kind not in EPICS:
        return None
    k,d=e.kind,e.delta
    N,v=book.name,book.v
    i,j=e.a,e.b
    if k=='blood_demand':
        return 10,f'Вдобавок к золоту дракон потребовал в жертву {N(j,"a")}'
    if k=='fiend':
        return 10,f'Демон из открытых врат напал на {N(j,"a")}'
    if k=='hell_break':
        return 12,'Собрав три души, дьявол прорвался в мир живых'
    if k=='hold_pass':
        return 12,f'{N(i)} {v("удерживал",i)} переправу, пока жители уходили'
    if k=='epic_pay':
        if d['effort']!=1:
            return None
        return 6,f'{N(i)} {v("потратил",i)} на подготовку {coins(d["cost"])}'
    if k=='epic_step':
        return 5,f'{N(i)} {v("добрался",i) if not book.w.p[i].female else "добралась"} до края «{book.w.d.PLACES[e.loc]}»'
    if k=='dead_rise':
        return 12,f'{N(i)} {v("поднял",i)} из могилы {N(j,"a")}'
    if k=='dark_lord':
        return 9,f'{N(i)} {v("начал",i)} собирать войско из павших'
    if k=='restless':
        return 10,f'Мертвецы ограбили {N(j,"a")}'
    if k=='soul_taken':
        return 10,f'Дьявол забрал душу {N(j,"g")}'
    if k=='hell_tithe':
        return 6,f'Дьявол взыскал с {N(j,"g")} {coins(d["paid"])}'
    if k=='gate_open':
        return 9,f'Вскрыв сокровищницу, {N(i)} {v("открыл",i)} врата в мир мёртвых'
    if k=='epic_oath':
        action=dict(seal='шагнул за порог',souls='разорвал договоры',frost='разжёг священный огонь',
                    tribute='отстоял право края на свободу',underworld='отдал зрение за душу',
                    undying='отдал магический дар за вечную молодость',cleanse='собрал проклятия края',
                    convoy='донёс святыню',bridge='закрепил последнюю сваю',egg='услышал стук изнутри')
        verb,_,rest=action.get(d['feat'],'принял обет').partition(' ')
        female={'разжёг':'разожгла','донёс':'донесла'}
        word=female.get(verb,v(verb,i)) if book.w.p[i].female else verb
        return 8,f'{N(i)} {word} {rest}'
    if k=='egg_found':
        return 8,'Драконье яйцо осталось без хозяина' if d.get('lost') else f'{N(i)} {v("забрал",i)} яйцо из гнезда'
    if k=='egg_feed' and d['month']==8:
        return 9,f'Восемь месяцев {N(i)} {v("согревал",i)} яйцо у огня'
    if k=='egg_hatch':
        return 8,'Из скорлупы выбрался детёныш дракона'
    if k=='refugees':
        return 10,f'{N(i)} {v("отправил",i)} жителей в край «{book.w.d.PLACES[d["place"]]}»'
    if k=='procession':
        return 10,f'{N(i)} {v("передал",i)} святыню «{d["artifact"]}» на хранение {N(j,"d")}'
    if k=='sealed_inside':
        return 14,f'{N(i)} {v("закрыл",i)} врата с той стороны и {v("погиб",i)}'
    if k=='soul_return':
        return 9,f'{N(i)} {v("освободил",i)} душу {N(j,"g")}'
    if k=='ash_trial':
        return 4,('Испытание оказалось по силам' if d['success'] else 'Сил на последний шаг не хватило')
    if k=='dark_end':
        if d.get('freed'):
            return 10,'Мёртвые вышли из повиновения'
        return 10,'Войско мёртвых рассыпалось в прах'
    if k=='bridge_open':
        return 9,'Строители закончили мост в обход логова тролля'
    if k=='cursed_land':
        return 7,'Порча добралась до соседних домов'
    if k=='epic_call':
        return 3,f'{N(i)} {v("узнал",i)} об опасности'
    if k=='epic_win':
        return 10,f'{N(i)} {v("совершил",i)} подвиг'
    if k=='epic_fail':
        return 8,f'{N(i)} {v("потерпел",i)} поражение'
    return None


def epic_outcome(book):
    h,v,N=book.h,book.v,book.name
    d=book.proof.delta
    if book.proof.kind=='epic_fail':
        if not book.tail.delta['alive'] and book.w.p[book.hero].death<book.a.end:
            return f'{h} {v("погиб")} в походе'
        if d['reason'] in ('scar','defeat'):
            return dict(egg='Скорлупа так и не треснула',
                        seal='Врата остались открыты',souls='Дьявол сохранил власть над душами',
                        underworld='Душа осталась в царстве мёртвых',undying='Тайна вечной молодости так и осталась тайной',
                        tribute='Дракон продолжил требовать дань',bridge='Переправа осталась в руках тролля',
                        frost='Лёд на полях не растаял',cleanse='Снять порчу с деревень не удалось',
                        convoy='Святыню не удалось доставить в срок').get(d['feat'],'Подвиг не удался')
        return dict(late='Цель исчезла до завершения похода',time='За шесть лет подвиг так и не состоялся',
                    blocked='Путь к спасению оказался закрыт',battle='Некромант отбил нападение',
                    evacuation='До безопасного места никто не добрался',
                    ).get(d['reason'],'Попытка окончилась неудачей')
    if book.proof.kind!='epic_win':
        return None
    return dict(necromancer='Некромант пал. Войско мёртвых рассыпалось в прах',
                frost='На замёрзших полях сошёл лёд',tribute='Дракон больше не мог брать дань в этих землях',
                seal='Врата захлопнулись. Из мира мёртвых больше никто не вышел',
                souls=f'Дьявол потерял власть над пленниками. Освобождено душ — {d["count"]}',
                undying=f'{h} {v("перестал")} стареть',underworld=f'Освобождённая душа стала оберегать {N(book.hero,"a")}',
                egg='Молодой дракон стал защищать своего воспитателя',
                cleanse='С земли и соседних селений сняли порчу',
                bridge='Мост открыл дорогу в обход тролля',
                evacuate=f'Из опасной долины удалось вывести людей. Спасено — {d["count"]}',
                convoy='Святыня защитила край от новых проклятий')[d['feat']]


def epic_after(book):
    d=book.tail.delta
    when='Год спустя' if book.tail.day-book.w.log[book.a.end].day>=360 else 'К концу века'
    k=d['feat']
    if k=='necromancer':
        return f'{when} в строю мертвецов — {d["army"]}'
    if k=='frost':
        return f'{when} подо льдом оставалось земель — {d["ice"]}'
    if k=='seal':
        return f'{when} врата всё ещё '+('открыты' if d['rift'] else 'запечатаны')
    if k=='souls':
        return f'{when} в плену у дьявола оставалось душ — {d["souls"]}'
    if k=='tribute' and d['exempt']:
        return f'{when} жители по-прежнему не платили дань'
    if k=='bridge' and d['bridge']:
        return f'{when} переправа оставалась бесплатной'
    if k=='evacuate' and d['refugees']:
        return f'{when} живы и всё ещё за пределами долины — {d["refugees"]}'
    if k=='egg' and d['egg']:
        return f'{when} дракон всё ещё охранял {book.name(book.hero,"a")}'
    if k=='cleanse':
        return f'{when} порча '+('снова терзала край' if d['cursed'] else 'не угрожала селению')
    if k=='convoy' and d['protected']:
        return f'{when} святыня по-прежнему защищала край'
    return None


def audit_epics(w):
    from .epics import FEATS,EPICS
    assert sum(x.beast=='hoard' for x in w.p.values())==1
    assert not (w.egg_owner and w.hatchling)
    assert all(w.p[i].death and w.log[n].b==i for i,n in w.legion.items())
    assert not set(w.souls).intersection(w.saved_souls)
    assert all(w.log[n].kind=='gate_open' for n in w.portals.values())
    assert all(w.log[n].kind=='bridge_open' for n in w.bridges.values())
    for n,t in w.epic_tasks.items():
        assert w.log[n].kind=='vow' and w.log[n].why=='epic' and t.kind in FEATS
        assert t.source<n and t.site in w.s
    for e in w.log[1:]:
        if e.kind in EPICS:
            assert e.refs and all(0<i<e.id for i in e.refs)
            if e.kind=='dead_rise':
                assert w.p[e.b].death in e.refs
            if e.kind=='sealed_inside':
                assert w.p[e.a].death==e.id and not w.p[e.a].alive
            if e.kind=='ash_trial':
                assert e.delta['success']==(e.delta['roll']<e.delta['chance'])
            if e.kind in ('epic_win','epic_fail'):
                assert e.delta['feat'] in FEATS and e.delta['cost']>=0
