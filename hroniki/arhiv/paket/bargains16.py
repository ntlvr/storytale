"""Cross an obligation with its consequences, even after the original quest ends."""
from .incidents import who as N, verb, female
from .russian import years


def detect(j):
    yield from gates(j)
    yield from contracts(j)


def gates(j):
    for gate in j.kind['gate_open']:
        vault=j.before(gate,'origin')
        if not vault or vault.kind!='vault_open' or vault.a!=gate.a:
            continue
        for victory in j.children(gate,'epic_win',edge='origin'):
            if victory.delta.get('feat')!='seal':
                continue
            actor=victory.a
            def v(word):
                return verb(j.w,actor,word)
            vow=j.before(victory,'vow')
            seal=j.before(victory,'result')
            call=j.before(vow,'cause')
            if not seal or seal.kind!='sealed_inside' or not call or gate.id not in call.refs:
                continue
            for strike in j.children(gate,'fiend',edge='origin'):
                if strike.b!=actor or not vow.id<strike.id<seal.id:
                    continue
                taken=j.child(strike,'soul_taken',edge='origin')
                release=j.child(taken,'soul_return',edge='origin')
                if (not release or release.id<=seal.id or release.b!=actor or taken.b!=actor
                        or seal.delta.get('dead')!=actor):
                    continue
                hero=N(actor)
                owner=vault.a==actor
                proof=[call,strike,victory]
                cards=[]
                relic=vault.delta['artifact']
                if owner:
                    key=j.before(vault,'vow')
                    if key and key.a==actor and key.why=='explore':
                        cards.append((key,f'{hero} {v("решил")} разыскать сокровищницу в древних руинах.'))
                    cards.append((vault,f'Среди сокровищ {hero} {v("нашёл") if not female(j.w,actor) else "нашла"} реликвию «{relic}».'))
                    cards.append((gate,'Но вместе с дверью сокровищницы распахнулись и врата в царство мёртвых.'))
                else:
                    cards.append((gate,f'В поисках сокровищ {N(gate.a)} {verb(j.w,gate.a,"открыл")} врата в царство мёртвых.'))
                prior=[x for x in j.children(gate,'fiend',edge='origin') if x.id<vow.id]
                if prior:
                    cards.append((prior[0],'Через эти врата в мир живых стали пробираться бесы.'))
                distance=(vow.day-gate.day)//360
                when='Спустя '+years(distance)+' ' if distance>=2 else ''
                if owner:
                    goal=f'{hero} {v("решил")} закрыть врата, которые {v("открыл")} собственными руками.'
                else:
                    goal=f'{hero} {v("вызвался")} запечатать врата. А запечатать их можно было только изнутри.'
                cards.append((vow,when+goal))
                cards.append((taken,f'У самих врат дьявол завладел душой {N(actor,"g")}.'))
                oath=j.before(seal,'previous')
                if oath and oath.kind=='epic_oath' and oath.refs.get(vow.id)=='vow':
                    cards.append((oath,f'{hero} всё же {v("переступил")} порог царства мёртвых.'))
                cards.append((seal,f'{"Она" if female(j.w,actor) else "Он"} {v("запечатал")} врата изнутри и {"погибла" if female(j.w,actor) else "погиб"} по ту сторону.'))
                cards.append((release,f'Лишь после гибели {N(actor,"g")} {N(release.a)} {verb(j.w,release.a,"вырвал")} {"её" if female(j.w,actor) else "его"} душу из рук дьявола.'))
                yield dict(hero=actor,theme='gate',motif='gate/own' if owner else 'gate/ransom',
                           cards=cards,proof=proof,goal=vow,obstacle=strike,choice=oath or vow,
                           turn=taken,cost=seal,ending=seal,epilogue=release,magic=gate)


def contracts(j):
    for pact in j.kind['pact']:
        actor=pact.a
        debt=j.child(pact,'collect_sight',edge='cause')
        scar=j.child(debt,'maim',edge='cause')
        vow=j.before(pact,'vow')
        origin=j.before(vow,'cause')
        if not (scar and origin and vow.a==actor==scar.a and scar.delta['loss']=='sight'):
            continue
        def v(word):
            return verb(j.w,actor,word)
        hero=N(actor)
        foe=vow.b
        proof=[debt]
        cards=[]
        if vow.why=='save':
            cell=j.before(origin,'report')
            if not cell or cell.kind!='capture' or (cell.a,cell.b)!=(foe,vow.c):
                continue
            kin=j.kin(vow.c,actor,cell)
            if not kin:
                continue
            proof.append(origin)
            cards.append((cell,f'{N(foe)} {verb(j.w,foe,"взял")} в плен {N(vow.c,"a")}.'))
            cards.append((vow,f'{hero} {v("поклялся")} вернуть {kin} {N(vow.c,"a")} домой.'))
        elif vow.why=='revolt' and origin.kind in ('birthright','seed_riot'):
            if origin.kind=='birthright':
                cards.append((origin,f'{hero} не {"сомневалась" if female(j.w,actor) else "сомневался"}, что трон по праву рождения принадлежит {"ей" if female(j.w,actor) else "ему"}.'))
            else:
                cards.append((origin,'В краю начался голодный бунт.'))
            cards.append((vow,f'{hero} {v("решил")} свергнуть {N(foe,"a")}.'))
        elif vow.why=='avenge' and origin.kind=='turn':
            bond=j.before(origin,'bond')
            if not bond or bond.kind!='spare' or (bond.a,bond.b)!=(actor,foe):
                continue
            cards.append((bond,f'Однажды {hero} {v("пощадил")} в бою {N(foe,"a")}.'))
            cards.append((origin,f'В другой битве {N(foe)} {verb(j.w,foe,"перешёл") if not female(j.w,foe) else "перешла"} на сторону врага.'))
            cards.append((vow,f'За это предательство {hero} {v("поклялся")} отомстить.'))
        elif vow.why=='hunt' and origin.kind=='peril' and origin.why=='stone' and origin.b and origin.a==foe:
            cards.append((origin,f'Взгляд василиска обратил {N(origin.b,"a")} в камень.'))
            cards.append((vow,f'{hero} {v("решил")} убить чудовище.'))
        else:
            continue
        cards.append((pact,f'За год нечеловеческой силы {hero} {v("пообещал")} дьяволу своё зрение.'))
        fights=[]
        for win in j.children(pact,'win',edge='pact'):
            act=j.before(win,'contest')
            if not act or act.a!=actor or act.b!=foe or act.refs.get(vow.id)!='vow' or win.id>=debt.id:
                continue
            end=j.child(win,'release','spare','capture','kill','wound','crown')
            if end:
                fights.append((act,win,end))
        if not fights:
            continue
        act,win,outcome=fights[-1]
        proof.extend([act,win])
        ending=outcome
        if vow.why=='save':
            if outcome.kind=='release' and outcome.delta.get('free')==vow.c and outcome.a==actor:
                cards.append((win,f'С дьявольской силой {hero} {v("одолел")} {N(foe,"a")}.'))
                cards.append((outcome,f'{N(vow.c)} снова {"была свободна" if female(j.w,vow.c) else "был свободен"}.'))
                key='rescued'
            else:
                conclusion=j.child(vow,'reckoning')
                other=j.before(conclusion,'result')
                if (not other or other.kind not in ('ransom','release') or other.a==actor or
                    other.delta.get('free')!=vow.c or other.refs.get(cell.id)!='cell' or
                    not outcome.id<other.id<debt.id or win.b!=actor):
                    continue
                kin2=j.kin(vow.c,other.a,other)
                if not kin2:
                    continue
                proof.append(conclusion)
                cards.append((win,f'Даже с силой дьявола {hero} не {v("сумел")} одолеть {N(foe,"a")}.'))
                action='выкупил' if other.kind=='ransom' else 'освободил'
                cards.append((other,f'А {N(other.a)} {verb(j.w,other.a,action)} {kin2} {N(vow.c,"a")} из плена.'))
                ending=other
                key='too_late'
        elif vow.why=='revolt':
            if outcome.kind=='capture' and outcome.b==actor:
                cards.append((win,f'Дьявольской силы не хватило. {N(foe)} {verb(j.w,foe,"разбил")} мятежников.'))
                cards.append((outcome,f'Вместо трона {hero} {v("получил")} место в темнице.'))
                key='prison'
            elif outcome.kind=='crown' and outcome.a==actor:
                cards.append((win,f'Силой, взятой взаймы у дьявола, {hero} {v("одолел")} {N(foe,"a")}.'))
                cards.append((outcome,f'Престол достался {N(actor,"d")}.'))
                key='crown'
            else:
                continue
        elif outcome.kind=='kill' and (outcome.a,outcome.b)==(actor,foe):
            if vow.why=='hunt':
                cards.append((win,f'Силы, взятой у дьявола, хватило, чтобы одолеть василиска.'))
                cards.append((outcome,f'{hero} {v("убил")} чудовище с губительным взглядом.'))
                key='gaze'
            else:
                spared=[(a,b,c) for a,b,c in fights[:-1] if c.kind=='spare' and c.b==actor]
                if not spared:
                    continue
                for n,(a,b,c) in enumerate(spared[:2]):
                    proof.extend([a,b])
                    prefix='И во второй раз' if n else 'В первом поединке'
                    cards.append((c,f'{prefix} {N(foe)} {verb(j.w,foe,"пощадил")} {N(actor,"a")}.'))
                cards.append((outcome,f'Когда верх наконец {"взяла" if female(j.w,actor) else "взял"} {hero}, то {v("убил")} {N(foe,"a")}.'))
                key='mercy'
        else:
            continue
        when='Когда истёк год, дьявол пришёл за платой.'
        if key=='too_late':
            when='Дьявол всё равно забрал своё.'
        cards.append((scar,f'{when} {hero} {"ослеп" if not female(j.w,actor) else "ослепла"}.'))
        yield dict(hero=actor,theme='pact',motif='pact/'+key,cards=cards,proof=proof,
                   goal=vow,obstacle=origin,choice=pact,cost=scar,turn=win,
                   ending=ending,epilogue=scar,magic=pact)

