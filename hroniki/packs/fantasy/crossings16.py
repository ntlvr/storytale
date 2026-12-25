"""Trace a cost back to its maker, or a saving intervention back to its cause."""
from .incidents import who as N, verb
from .anatomy import GIFTS
from .forms import SHAPES


def _v(j,i,word):
    return verb(j.w,i,word)


def _p(j,i):
    return 'она' if j.w.p[i].female else 'он'


def _gear(e):
    gear=e.delta['gear']
    if gear in ('латы','кольчуга','мантия'):
        return gear
    # Numbered suffixes on unrelated relics are not relevant to a recognition.
    name=e.delta['title']
    return f'{gear} «{name}»' if not name[-1:].isdigit() else gear


def _charged(j,stop):
    """A consumed charge, not just an earlier mention of the item."""
    if stop.kind!='relic_will' or stop.why=='refuse':
        return
    prev=j.before(stop,'previous')
    if (prev and prev.kind=='relic_mark' and prev.a==stop.a==stop.delta['saved']
            and prev.delta['relic_id']==stop.delta['relic_id']
            and prev.delta['charge']==1 and stop.delta['charge']==0):
        return prev


def _form(j,hit):
    sign=j.before(hit,'change')
    graft=j.before(sign,'trigger')
    body=j.child(sign,'form_change',edge='change')
    if (not body or not graft or graft.kind!='organ_graft' or
            body.id>=hit.id or not hit.a==body.a==sign.a==graft.a or
            body.why!=graft.delta['species'] or body.why!=hit.why):
        return
    loss=j.child(graft,'organ_price',edge='sacrifice')
    if not loss or loss.a!=hit.a or loss.delta['organ']!=graft.delta['organ']:
        return
    return graft,loss,sign,body


def _injury(j,hit):
    a,b=hit.a,hit.b
    if hit.why=='spider':
        return f'{N(a)} {_v(j,a,"опутал")} {N(b,"a")} паутиной на три месяца'
    if hit.why=='basilisk':
        return f'От одного взгляда {N(a,"g")} {N(b)} на полгода {_v(j,b,"обратился")} в камень'
    return f'{N(a)} {_v(j,a,"отнял")} у {N(b,"g")} деньги'


def _price(j,e,gift):
    a=e.a
    trade={'hunting':'охоты','magic':'колдовства','medicine':'врачевания',
           'forging':'ковки','guard':'ратного дела','letters':'писарского дела'}
    skill=trade.get(e.delta['trade'])
    what=f'часть секретов {skill}' if skill else 'многое из того, что умел' + ('а' if j.w.p[a].female else '')
    return f'За {gift.effect} пришлось заплатить памятью. {N(a)} {_v(j,a,"забыл")} {what}'


def _desire(kind):
    return {'spider':'уберечься от чумы','basilisk':'обращать врагов в камень',
            'troll':'залечивать раны без лекаря','hoard':'обрести силу дракона',
            'firebird':'обрести силу жар-птицы'}[kind]


def _forms(j):
    """Violence provoked by a transformation. Require a return to the maker,
    an earlier deed protecting the perpetrator, or the same weapon intervening.
    Survival through a song can coincide with a doctor turning on a patient."""
    for attack in j.kind['attack']:
        hit=j.before(attack,'motive')
        if not hit or hit.kind not in ('form_still','form_take') or (hit.a,hit.b)!=(attack.b,attack.a):
            continue
        chain=_form(j,hit)
        if not chain:
            continue
        graft,loss,sign,body=chain
        win,end=j.outcome(attack)
        if not end or win.refs.get(body.id)!='body':
            continue
        a,t=hit.a,hit.b
        seller=j.before(graft,'origin')
        sold=(seller and seller.kind=='organ_sale' and seller.a==t and seller.b==a
              and seller.delta['organ']==graft.delta['organ'])
        doctor=graft.b==t
        gift=GIFTS[body.why]
        wish=_desire(body.why)
        cards=[]
        proof=[sign]
        links=[]
        if sold:
            cards.append((seller,f'Чтобы {wish}, {N(a)} {_v(j,a,"купил")} у {N(t,"g")} {gift.name}'))
            part={'spider':'эту железу','basilisk':'этот глаз','troll':'костный мозг'}.get(body.why,'это сердце')
            graft_line=f'{N(graft.b)} {_v(j,graft.b,"пересадил")} {N(a,"d")} {part}'
        else:
            graft_line=f'{N(a)} {_v(j,a,"хотел")} {wish}. Ради этого {N(graft.b)} {_v(j,graft.b,"пересадил")} {N(a,"d")} {gift.name}'
        cards.extend([(graft,graft_line),(loss,_price(j,loss,gift)),
                      (body,f'После пересадки {_p(j,a)} {_v(j,a,"стал")} {SHAPES[body.why].title}'),
                      (hit,_injury(j,hit))])
        if attack.why=='recover':
            hunt=f'{N(t)} {_v(j,t,"попытался")} силой вернуть отнятое'
        else:
            when='Освободившись, ' if hit.why=='spider' else 'В ответ '
            if hit.kind=='form_still' and attack.t<hit.delta['until']:
                continue
            hunt=f'{when}{N(t)} {_v(j,t,"открыл")} охоту на {N(a,"a")}'
        cards.append((attack,hunt))
        for ally in j.children(attack,'aid',edge='contest'):
            if (ally.a==graft.b and ally.b==t and ally.c==a and
                    win.refs.get(ally.id)=='support' and ally.delta.get('side')==t):
                cards.append((ally,f'Против {N(a,"g")} {_v(j,ally.a,"выступил")} и {N(ally.a)} — {"та самая, что" if j.w.p[ally.a].female else "тот самый, кто"} {_v(j,ally.a,"сделал")} пересадку'))
                break
        hero=a
        choice=graft
        goal=seller if sold else graft
        obstacle=hit
        if end.kind=='legend_rescue' and win.b==a and end.delta['saved']==a:
            song=j.before(end,'origin')
            deed=j.before(song,'origin')
            if (not deed or deed.kind!='kill' or deed.id!=end.delta['fact']
                    or deed.a!=a or j.w.p[deed.b].beast!=body.why
                    or song.id>=graft.id or not song.delta['win']):
                continue
            motif='slayer_saved_by_song'
            taken=j.before(seller,'origin') if sold else None
            if taken and taken.kind=='organ_taken' and taken.b!=deed.b and body.why=='spider':
                cards[0]=(seller,f'Чтобы {wish}, {N(a)} {_v(j,a,"купил")} у {N(t,"g")} железу другого паука')
            first=f'{N(a)} {_v(j,a,"сразил")} {N(deed.b,"a")}'
            cards.extend([(deed,first),(song,f'Об этой победе сложили песню'),
                          (win,f'{N(t)} {_v(j,t,"одолел")} чудовище'),
                          (end,f'От смерти {N(a,"a")} спасла песня о том, как {_p(j,a)} {"сама" if j.w.p[a].female else "сам"} {_v(j,a,"убил")} {N(deed.b,"a")}')])
        elif sold and end.kind=='relic_will' and win.b==t:
            mark=_charged(j,end)
            taken=j.before(seller,'origin')
            deed=j.before(taken,'dead')
            if (not mark or not taken or taken.kind!='organ_taken' or not deed or deed.kind!='kill'
                    or deed.a!=t or deed.b!=taken.b or mark.refs.get(deed.id)!='cause'
                    or taken.delta['organ']!=seller.delta['organ'] or mark.delta['slot']!='weapon'):
                continue
            hero=t
            goal=attack
            choice=attack
            obstacle=hit
            motif='weapon_and_prey'
            proof.append(taken)
            cards[0]=(seller,f'{N(t)} {_v(j,t,"продал")} {N(a,"d")} {gift.name}. Покупатель{"ница" if j.w.p[a].female else ""} {_v(j,a,"хотел")} {wish}')
            neuter=mark.delta['gear']=='копьё'
            links.append((mark,end,'После победы над донором оружие сохранило заряд до смертельного удара по продавцу органа'))
            cards.extend([(deed,f'{N(t)} {_v(j,t,"сразил")} {N(deed.b,"a")}'),
                          (mark,f'После этой победы {_gear(mark)} в руках {N(t,"g")} {"стало" if neuter else "стал"} сильнее'),
                          (win,f'На этот раз сильнее {_v(j,a,"оказался")} {N(a)}'),
                          (end,f'Жизнь {N(t,"d")} {"спасло" if neuter else "спас"} {_gear(mark)}. Свою силу {"оно получило" if neuter else "он получил"} за победу над первым чудовищем')])
        elif end.kind=='kill' and (sold or doctor) and end.b==win.b:
            motif='gift_against_maker' if doctor else 'gift_against_seller'
            cards.append((win,f'В схватке верх {_v(j,win.a,"взял")} {N(win.a)}'))
            if end.a==t:
                if doctor:
                    tail=f'{N(t,"d")} пришлось убить {"собственную пациентку" if j.w.p[a].female else "собственного пациента"}'
                else:
                    tail=f'{N(t)} {_v(j,t,"убил")} {N(a,"a")} — {"ту, которой" if j.w.p[a].female else "того, кому"} {_v(j,t,"продал")} {gift.name}'
            elif doctor:
                tail=f'{N(a)} {_v(j,a,"убил")} {N(t,"a")} — {"ту, что" if j.w.p[t].female else "того, кто"} {_v(j,t,"сделал")} пересадку'
            else:
                tail=f'{N(a)} {_v(j,a,"убил")} {N(t,"a")} — {"ту, что сама" if j.w.p[t].female else "того, кто сам"} {_v(j,t,"продал")} {"ей" if j.w.p[a].female else "ему"} {gift.name}'
            cards.append((end,tail))
        else:
            continue
        yield dict(hero=hero,theme='metamorphosis',motif=motif,cards=sorted(cards,key=lambda p:p[0].id),
                   proof=proof,goal=goal,obstacle=obstacle,choice=choice,cost=loss if hero==a else win,
                   turn=body,ending=win,epilogue=end,magic=body,links=links)


def _vendetta(j):
    """The curse followed one killing. A relative's counterattack carries it
    back only if the news, first hex and second transfer all agree."""
    for back in j.kind['curse_pass']:
        inherited=j.before(back,'burden')
        first=j.before(inherited,'cause')
        death=j.before(back,'cause')
        if not first or first.kind!='curse_pass' or not death or death.kind!='kill':
            continue
        foe=first.a
        victim=first.b
        a=back.a
        if not (inherited.a==foe==back.b==death.b and a==death.a):
            continue
        win=j.before(death,'blow')
        attack=j.before(win,'contest')
        news=j.before(attack,'motive')
        if not news or news.kind not in ('news','letter') or attack.why!='avenge' or (attack.a,attack.b)!=(a,foe):
            continue
        dead=j.before(first,'cause')
        original=j.before(first,'burden')
        if (not dead or dead.kind!='kill' or news.refs.get(dead.id)!='report' or news.a!=a
                or news.delta.get('belief')!=foe or (dead.a,dead.b)!=(foe,victim)
                or not original or original.kind!='hex' or original.a!=victim):
            continue
        kin=j.kin(victim,a,dead)
        battle=j.before(dead,'blow')
        chase=j.before(battle,'contest')
        hit=j.before(chase,'motive')
        if (not kin or not hit or hit.kind not in ('form_still','form_take') or
                (hit.a,hit.b)!=(victim,foe) or chase.a!=foe):
            continue
        shape=_form(j,hit)
        if not shape:
            continue
        graft,loss,sign,body=shape
        if battle.refs.get(body.id)!='body':
            continue
        family={'мать':'матери','отца':'отцу','сына':'сыну','дочь':'дочери','жену':'жене','мужа':'мужу','сестру':'сестре','брата':'брату'}
        intro=f'{N(graft.b)} {_v(j,graft.b,"пересадил")} {GIFTS[body.why].name} {N(victim,"d")}'
        heard=f'{N(a)} {_v(j,a,"узнал")}, что {N(foe)} {_v(j,foe,"убил")} {"её" if j.w.p[a].female else "его"} {kin} {N(victim,"a")}'
        unborn=j.w.p[a].born>graft.t
        if j.kin(victim,a,graft)==kin and (not unborn or kin in ('мать','отца')):
            future=('будущей ' if kin=='мать' else 'будущему ') if unborn else ''
            intro+=f' — {future}{family[kin]} {N(a,"g")}'
            relation={'мать':'матери','дочь':'дочери','жену':'жены','сестру':'сестры'}.get(kin,kin)
            heard=f'До {N(a,"g")} дошла весть о гибели {relation}'
        land=j.before(original,'cause')
        curse=f'На {N(victim,"a")} пало проклятие'
        if land and land.kind=='cursed_land':
            curse=f'Вместе со всей округой под проклятие {_v(j,victim,"попал")} и {N(victim)}'
        cards=[
            (graft,intro),
            (body,f'После пересадки {N(victim)} {_v(j,victim,"стал")} {SHAPES[body.why].title}'),
            (hit,_injury(j,hit)),
            (original,curse),
            (chase,f'{N(foe)} {_v(j,foe,"выследил")} чудовище'),
            (dead,f'В схватке {N(foe)} {_v(j,foe,"убил")} {N(victim,"a")}'),
            (news,heard),
            (first,f'Проклятие {N(victim,"g")} перешло на убийцу'),
            (attack,f'Чтобы отомстить за {kin}, {N(a)} {_v(j,a,"напал")} на {N(foe,"a")}'),
            (death,f'{N(a)} {_v(j,a,"убил")} {N(foe,"a")}'),
            (back,f'Проклятие вернулось в семью. Теперь оно легло на {N(a,"a")}')
        ]
        yield dict(hero=a,theme='curse',motif='inherited_vengeance',cards=sorted(cards,key=lambda p:p[0].id),
                   proof=[sign,battle,inherited,win]+([land] if land and land.kind=='cursed_land' else []),goal=attack,obstacle=dead,choice=attack,
                   cost=back,turn=first,ending=death,epilogue=back,magic=first,links=[])


def _armor(j):
    """Helping a prisoner empowers the armour which later saves its owner
    in a second rescue. Verify actual charge, equipment, kin and both cells."""
    for end in j.kind['relic_will']:
        mark=_charged(j,end)
        if (not mark or mark.why!='rescue' or mark.delta['slot']!='armor' or
                mark.delta['power']<=mark.delta['before']):
            continue
        release=j.before(mark,'cause')
        previous=j.before(release,'cell')
        win=j.before(end,'blow')
        fight=j.before(win,'contest')
        capture=j.before(fight,'motive')
        if (not previous or not release or release.kind!='release' or previous.kind!='capture'
                or not capture or capture.kind!='capture' or fight.why!='save'
                or not mark.id<capture.id<fight.id or capture.a!=fight.b or capture.b!=fight.c):
            continue
        a=mark.a
        p=previous.b
        if (not a==fight.a==win.b==release.a or not release.delta['free']==mark.b==p
                or not any(hit.get('target')==a and hit.get('relic_guard')==end.delta['relic_id']
                           for hit in win.delta['hits'])):
            continue
        relation=j.kin(p,a,previous)
        again=j.kin(capture.b,a,capture)
        if not relation or not again:
            continue
        gear=mark.delta['gear']
        suffix={'латы':'и','кольчуга':'а','мантия':'а'}.get(gear,'')
        cards=[
            (previous,f'{N(p)} {_v(j,p,"попал")} в плен'),
            (release,f'{N(a)} {_v(j,a,"освободил")} {relation} {N(p,"a")}'),
            (mark,f'После этого подвига {gear} {N(a,"g")} стал{suffix} прочнее'),
            (capture,f'{N(capture.a)} {"снова " if p==capture.b else ""}{_v(j,capture.a,"взял")} в плен {N(capture.b,"a")}'),
            (fight,f'{N(a)} {_v(j,a,"бросился")} спасать {again} {N(capture.b,"a")}'),
            (win,f'На этот раз {N(a)} {_v(j,a,"проиграл")} бой'),
            (end,f'Но смертельный удар принял{suffix} на себя {gear}, {"окрепшие" if gear=="латы" else "окрепшая"} после первого спасения')
        ]
        if p==capture.b:
            cards[3]=(capture,f'{N(p)} снова {_v(j,p,"оказался")} в плену, теперь у {N(capture.a,"g")}')
        payout=j.child(capture,'ransom',edge='cell')
        if payout and payout.id>end.id and payout.delta['free']==capture.b and payout.a not in (a,capture.b):
            kin=j.kin(payout.a,capture.b,payout)
            if kin in ('сестру','брата','сына','дочь','мать','отца'):
                role={'мать':'мать','отца':'отец','сына':'сын','дочь':'дочь','брата':'брат','сестру':'сестра'}[kin]
                cards.append((payout,f'{N(capture.b,"a")} из плена {_v(j,payout.a,"выкупил")} {"его" if not j.w.p[capture.b].female else "её"} {role} {N(payout.a)}'))
        yield dict(hero=a,theme='relic',motif='rescuers_armor',cards=cards,proof=[],goal=fight,obstacle=capture,
                   choice=fight,cost=win,turn=end,ending=cards[-2][0],epilogue=cards[-1][0],magic=end,
                   links=[(mark,end,'После спасения усиленная броня выдержала удар и израсходовала единственный заряд')])


def detect(j):
    yield from _forms(j)
    yield from _vendetta(j)
    yield from _armor(j)

