"""Последствия походов. Читаем только зафиксированные в бою источники силы.

Ссылка на увечье подтверждает участие с этим увечьем, но не доказывает,
что без него исход был бы иным. Связь с духом — только через spirit.
"""
from .incidents import who, verb
from .russian import years
from .anatomy import GIFTS


def _side(win, hero):
    return [h for h in win.delta['hits'] if h['actor']==hero]


def _v(j, i, word):
    if j.w.p[i].female:
        if word in ('погиб','умер'):
            return word+'ла'
        if word=='пошёл':
            return 'пошла'
        if word=='вышел':
            return 'вышла'
    return verb(j.w,i,word)


def _time(first, last):
    gap=last.day-first.day
    if gap>=720:
        return 'Спустя '+years(gap//360)+' '
    if gap>=360:
        return 'Год спустя '
    if gap>=90:
        return 'Через несколько месяцев '
    return ''


def _death(j, dead, vow):
    h,s=vow.a,vow.b
    if not dead or dead.delta.get('dead')!=s:
        return
    relative=j.kin(s,h,dead)
    if not relative:
        return
    noun={'мать':'мать','отца':'отец','жену':'жена','мужа':'муж','сына':'сын',
          'дочь':'дочь','сестру':'сестра','брата':'брат'}[relative]
    if dead.kind=='natural':
        why={'age':'от старости','plague':'от чумы','hunger':'от голода'}.get(dead.why)
        if why:
            return f'У {who(h,"g")} {why} {_v(j,s,"умер")} {noun} — {who(s)}'
    if dead.kind=='kill':
        return f'В бою {_v(j,s,"погиб")} {noun} {who(h,"g")} — {who(s)}'


def _returned(j, hero, win, scar, oath, vow):
    soul=next((j.log[n] for n,t in win.refs.items()
               if t=='spirit' and j.log[n].a==hero and j.log[n].kind=='soul_return'),None)
    if not (soul and soul.delta['feat']=='underworld' and soul.b==vow.b
            and soul.refs.get(vow.id)=='vow' and scar.delta['loss']=='sight'
            and oath.delta['feat']=='underworld' and oath.a==hero
            and oath.refs.get(vow.id)=='vow' and oath.id<soul.id<scar.id):
        return
    dead=j.before(soul,'dead')
    call=j.before(vow,'cause')
    line=_death(j,dead,vow)
    if not line or not call or call.refs.get(dead.id)!='origin':
        return
    name=who(hero)
    s=soul.b
    kin=j.kin(s,hero,dead)
    relation={'мать':'матери','дочь':'дочери','жену':'жены','сестру':'сестры'}.get(kin,kin)
    cards=[
        (dead,line),
        (vow,f'{name} {_v(j,hero,"решил")} вернуть {kin} из царства мёртвых'),
        (soul,f'{"Ей" if j.w.p[hero].female else "Ему"} удалось вернуть душу {who(s,"g")}'),
        (scar,f'За возвращение {relation} {name} {_v(j,hero,"отдал")} зрение'),
    ]
    if vow.day-dead.day>=3*360:
        cards[1]=(vow,f'{_time(dead,vow)}{name} {_v(j,hero,"решился")} спуститься за душой {relation} в царство мёртвых')
        cards[2]=(soul,f'Душу {who(s,"g")} удалось вернуть')
        cards[3]=(scar,f'Сам{"а" if j.w.p[hero].female else ""} {name} {"ослепла" if j.w.p[hero].female else "ослеп"} — такова была цена')
    return cards,[call,oath],soul


def _trial(j, hero, scar, trial, vow):
    fail=j.child(scar,'epic_fail',edge='result')
    origin=j.before(fail,'origin')
    if not (fail and origin and not trial.delta['success'] and trial.a==hero
            and trial.refs.get(vow.id)=='vow' and fail.refs.get(vow.id)=='vow'
            and fail.a==hero and fail.delta['feat']==trial.delta['feat']):
        return
    k=fail.delta['feat']
    loss={'hand':'руку','sight':'зрение','magic':'дар колдовать'}[scar.delta['loss']]
    name=who(hero)
    if k=='underworld':
        start=_death(j,origin,vow)
        if not start:
            return
        aim=f'вернуть {who(vow.b,"a")} из царства мёртвых'
        place='На пути в мир мёртвых'
        final=f'Душа {who(vow.b,"g")} осталась по ту сторону'
    elif k=='seal' and origin.kind=='gate_open':
        start=f'{who(origin.a)} {_v(j,origin.a,"вскрыл")} сокровищницу и {_v(j,origin.a,"открыл")} врата в мир мёртвых'
        aim='запечатать врата изнутри'
        place='У самого порога'
        final='Врата так и остались открыты'
    elif k=='cleanse' and origin.kind=='cursed_land':
        start='На долину легло проклятие'
        aim='снять проклятие со всей долины'
        place='В борьбе с порчей'
        final='Порча не отступила'
    elif k=='frost' and origin.kind=='peril' and origin.why=='freeze':
        start='Ледяной великан заморозил поля'
        aim='растопить вечный лёд'
        place='На ледяных полях'
        final='Лёд так и не растаял'
    elif k=='convoy' and origin.kind=='gate_open':
        start='В руинах распахнулись врата в мир мёртвых'
        aim='доставить туда святыню, чтобы уберечь жителей от нечисти'
        place='В походе'
        final='Доставить святыню не удалось'
    elif k=='souls' and origin.kind=='soul_taken':
        start=f'Дьявол забрал душу {who(origin.b,"g")}'
        aim=f'вызволить {who(origin.b,"a")} и других пленников дьявола'
        place='В схватке за пленные души'
        final=f'Душа {who(origin.b,"g")} осталась у дьявола'
    else:
        return
    cards=[(origin,start),(vow,f'{name} {_v(j,hero,"поклялся")} {aim}'),
           (scar,f'{place} {name} {_v(j,hero,"потерял")} {loss}'),(fail,final)]
    return cards,[trial],None


def _challenge(j, win, fight, hero, scar, soul, cards, proof):
    """Add the action which caused the encounter, not just the opponent."""
    motive=j.before(fight,'motive')
    a,b=fight.a,fight.b
    v=lambda i,word:_v(j,i,word)
    blind=scar.delta['loss']=='sight'
    desc={'sight':'слепая' if j.w.p[hero].female else 'слепой',
          'hand':'однорукая' if j.w.p[hero].female else 'однорукий',
          'magic':'лишившись дара колдовать,'}[scar.delta['loss']]
    if not motive and fight.why=='hunt' and a==hero:
        oath=j.before(fight,'vow')
        call=j.before(oath,'cause')
        rise=j.before(call,'origin')
        if not rise or rise.kind!='dead_rise' or rise.a!=b or rise.id<scar.id:
            return
        if win.refs.get(rise.id)!='army' or oath.delta.get('feat')!='necromancer':
            return
        title='Некромантка' if j.w.p[b].female else 'Некромант'
        cards.extend([(rise,f'{title} {who(b)} {v(b,"поднял")} из могилы ещё одного бойца для своего войска'),
                      (fight,f'Чтобы остановить армию мертвецов, {desc} {who(a)} {v(a,"вызвал")} {who(b,"a")} на бой')])
        proof.extend([call,oath])
        return 'legion',rise
    if (fight.why=='raid' and a==hero and motive and motive.kind=='war' and blind
            and win.b==hero and fight.day-scar.day<=720 and not soul):
        cards.append((fight,f'{_time(scar,fight)}{desc} {who(hero)} {v(hero,"пошёл")} в набег на {who(b,"a")}'))
        proof.append(motive)
        return 'raid',fight
    if not motive or motive.id<=scar.id:
        return
    time=_time(scar,motive)
    if fight.why=='hunt' and motive.kind in ('form_still','form_take') and (motive.a,motive.b)==(b,a):
        sign=j.before(motive,'change')
        graft=j.before(sign,'trigger')
        body=j.child(sign,'form_change',edge='change')
        if not (body and body.id<motive.id and body.a==b and win.refs.get(body.id)=='body'
                and graft and graft.kind=='organ_graft' and graft.a==b and body.why==motive.why):
            return
        monster={'spider':'гигантским пауком','basilisk':'василиском','troll':'троллем'}
        k=body.why
        if k not in monster:
            return
        proof.append(sign)
        if b==hero:
            if graft.id<scar.id:
                return
            reason={'spider':' для защиты от чумы','troll':' для исцеления ран'}.get(k,'')
            cards.extend([(graft,f'{_time(scar,graft)}{who(graft.b)} {v(graft.b,"пересадил")} {who(hero,"d")} {GIFTS[k].name}{reason}'),
                          (body,f'Вскоре {who(hero)} {v(hero,"стал")} {monster[k]}')])
            time=''
        else:
            proof.extend([body,graft])
        if k=='spider':
            action=f'{v(b,"опутал")} {who(a,"a")} паутиной на три месяца'
        elif k=='basilisk':
            action=f'{v(b,"обратил")} {who(a,"a")} в камень на полгода'
        else:
            action=f'{v(b,"ограбил")} {who(a,"a")}'
        if b==hero:
            cards.append((motive,f'{_time(body,motive)}{who(b)} {action}'))
        else:
            cards.append((motive,f'{time}{who(b)}, {"превратившаяся" if j.w.p[b].female else "превратившийся"} в {dict(spider="гигантского паука",basilisk="василиска",troll="тролля")[k]}, {action}'))
        when='В ответ '
        if motive.kind=='form_still':
            if fight.t<motive.delta['until']:
                return
            when='Освободившись, ' if k=='spider' else 'Когда чары рассеялись, '
        actor=desc+' '+who(a) if a==hero else who(a)
        cards.append((fight,f'{when}{actor} {v(a,"объявил")} охоту на {who(b,"a")}'))
        return ('hunter' if a==hero else 'creator' if graft.b==a else 'prey'),motive
    if fight.why=='save' and a==hero and fight.c and (motive.a,motive.b)==(b,fight.c):
        captive=fight.c
        rel=j.kin(captive,a,motive)
        if not rel or scar.delta['loss']=='magic':
            return
        if motive.kind=='peril' and motive.why=='stone' and hero==a:
            cards.append((motive,f'{time}василиск обратил в камень {who(captive,"a")}'))
            cards.append((fight,f'{desc} {who(a)} {v(a,"вышел")} на бой с василиском, чтобы спасти {rel}'))
            return 'stone',motive
        if motive.kind=='capture':
            cards.append((motive,f'{time}{who(b)} {v(b,"взял")} в плен {who(captive,"a")}'))
            cards.append((fight,f'Чтобы освободить {rel}, {desc} {who(a)} {v(a,"напал")} на {who(b,"a")}'))
            return 'rescue',motive
    if fight.why=='hunt' and a==hero and motive.kind=='summons' and motive.why=='frost':
        danger=j.before(motive,'peril')
        if not danger or danger.a!=b or not any(e.kind=='peril' and e.a==b for e,_ in cards):
            return
        cards.append((motive,f'{who(hero)} {v(hero,"узнал")}, что за голову великана назначена награда'))
        cards.append((fight,f'Тогда {desc} {who(a)} {v(a,"вышел")} на бой с самим великаном'))
        proof.append(danger)
        return 'frost',motive


def _finish(j, hero, win, end, soul, cards, proof, kind, vow):
    """Show paid returns on the exact battle. An ally is named by role."""
    enemy=win.b if win.a==hero else win.a
    plus=[j.log[n] for n,t in win.refs.items()
          if t=='support' and j.log[n].kind=='aid' and j.log[n].b==hero
          and j.log[n].delta['side']==hero and _side(win,j.log[n].a)]
    name=who(hero)
    v=lambda i,word:_v(j,i,word)
    if plus:
        proof.extend(plus)
    foe={'stone':'василиска','frost':'ледяного великана'}.get(kind,who(enemy,'a'))
    if soul:
        kin=j.kin(soul.b,hero,j.before(soul,'dead'))
        spirit='дух '+{'мать':'матери','дочь':'дочери','жену':'жены','сестру':'сестры'}.get(kin,kin)
        if len(plus)==1:
            ally='спутница' if j.w.p[plus[0].a].female else 'спутник'
            combat=f'В бою {who(hero,"d")} помогли {ally} и {spirit}'
        elif plus:
            combat=f'Вместе с {who(hero,"i")} сражались товарищи и {spirit}'
        else:
            combat=f'На помощь {who(hero,"d")} пришёл {spirit}'
        if win.b==hero:
            combat+=f', но верх {"взяла" if j.w.p[enemy].female else "взял"} {who(enemy)}'
    elif plus:
        help_from='товарищей'
        if len(plus)==1:
            helper=plus[0].a
            help_from='спутницы' if j.w.p[helper].female else 'спутника'
            kin=j.kin(helper,hero,win)
            if kin:
                help_from={'сына':'сына','дочь':'дочери','мать':'матери','отца':'отца',
                           'жену':'жены','мужа':'мужа','брата':'брата','сестру':'сестры'}[kin]
        if win.b==hero:
            combat=f'Даже с помощью {help_from} {name} не {v(hero,"одолел")} {foe}'
        else:
            combat=f'С помощью {help_from} {name} {v(hero,"одолел")} {foe}'
    elif win.a==hero:
        combat=f'{name} {v(hero,"одолел")} {foe}'
    else:
        combat=f'{name} {v(hero,"проиграл")} бой'
    cards.append((win,combat))

    if end.kind=='legend_rescue' and soul and end.a==hero and end.delta['saved']==hero:
        song=j.before(end,'origin')
        deed=j.before(song,'origin')
        if not (song and deed and deed.kind=='epic_win' and deed.a==hero and
                deed.refs.get(vow.id)=='vow' and deed.b==soul.b and
                deed.delta['feat']=='underworld' and end.delta['fact']==deed.id):
            return
        proof.append(deed)
        cards.append((song,f'О том, как {name} {v(hero,"вернул")} душу {who(soul.b,"g")}, сложили песню'))
        cards.append((end,f'От смерти {who(hero,"a")} спасла та самая песня. Её всё ещё пели'))
        return 'song'
    if end.kind=='release' and end.a==hero:
        freed=end.delta['free']
        if kind=='stone':
            alive=j.child(end,'revive',edge='release')
            if not alive or alive.a!=freed:
                return
            proof.append(end)
            cards.append((alive,f'{who(freed)} {v(freed,"ожил")}. Камень вновь стал плотью'))
        else:
            cards.append((end,f'{name} {v(hero,"освободил")} {who(freed,"a")} из плена'))
        return kind
    if end.kind=='kill' and (end.a,end.b)==(win.a,win.b):
        killer={'stone':'Василиск','frost':'Ледяной великан'}.get(kind,who(end.a)) if end.b==hero else who(end.a)
        victim=foe if end.a==hero else who(hero,'a')
        if soul and kind=='hunter' and end.a==hero:
            victim='чудовище'
        if kind=='creator' and end.b==hero:
            past='ту, которую' if j.w.p[hero].female else 'того, кого'
            self='она сама' if j.w.p[end.a].female else 'он сам'
            cards.append((end,f'{killer} {v(end.a,"убил")} {victim} — {past} {self} {v(end.a,"превратил")} в чудовище'))
        else:
            cards.append((end,f'{killer} {v(end.a,"убил")} {victim}'))
        return kind
    if end.kind=='spare' and end.b==hero and kind=='legion':
        cards.append((end,f'{who(end.a)} {v(end.a,"пощадил")} {who(hero,"a")}'))
        return kind


def detect(j):
    for win in j.kind['win']:
        fight=j.before(win,'contest')
        if not fight or fight.kind!='attack' or fight.why not in ('raid','save','hunt'):
            continue
        if {fight.a,fight.b}!={win.a,win.b}:
            continue
        injuries=[j.log[n] for n,t in win.refs.items() if t=='injury' and j.log[n].kind=='maim'
                  and j.log[n].a in (win.a,win.b) and j.log[n].why=='epic']
        if not injuries:
            continue
        _,end=j.outcome(fight)
        if not end:
            continue
        for scar in injuries:
            hero=scar.a
            vow=j.before(scar,'vow')
            rite=j.before(scar,'cause')
            if (not vow or vow.a!=hero or not rite or not _side(win,hero) or scar.id>=fight.id):
                continue
            if rite.kind=='epic_oath':
                first=_returned(j,hero,win,scar,rite,vow)
            elif rite.kind=='ash_trial' and fight.a==hero:
                first=_trial(j,hero,scar,rite,vow)
            else:
                continue
            if not first:
                continue
            cards,proof,soul=first
            action=_challenge(j,win,fight,hero,scar,soul,cards,proof)
            if not action:
                continue
            kind,obstacle=action
            if not soul and kind in ('hunter','creator','prey','legion'):
                continue
            result=_finish(j,hero,win,end,soul,cards,proof,kind,vow)
            if not result:
                continue
            cards.sort(key=lambda row:row[0].id)
            cards=[(e,text[:1].upper()+text[1:]) for e,text in cards]
            if not 5<=len(cards)<=12 or cards[-2][0]!=win:
                continue
            theme='spirit' if soul else 'scar'
            yield dict(hero=hero, theme=theme, motif=theme+'/'+result,
                       cards=cards, proof=proof, links=[], goal=vow, obstacle=obstacle,
                       choice=fight if hero==fight.a else soul, cost=scar, turn=win,
                       ending=win, epilogue=cards[-1][0], magic=soul or vow)
            # Multiple scars may be counted in one fight. Publish the ending once.
            break

