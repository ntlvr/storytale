"""Conflicts between a dead person's binding, promises and family.

No searches by name or by coincidence of dates. A second intervention after a
refused burial requires the same active binding and the original petitioner.
"""
from .incidents import who as N, verb, female
from .russian import years


def _gender(j, person, male, woman):
    return woman if female(j.w, person) else male


def _title(j, person):
    return _gender(j, person, 'Некромант', 'Некромантка')


def _verb(j, person, word):
    return verb(j.w, person, word)


def _relation(j, person, other, death):
    # An existing marriage is visible up to, and including, the death.
    return j.kin(person, other, death)


def _duration(first, last):
    delay=(last.day-first.day)//360
    if delay<1:
        return ''
    return 'Через '+('год' if delay==1 else years(delay))+' '


def _service(j, work, binding, client, *, kin=''):
    """The body must actually have supplied the recorded service."""
    if not work or work.c!=client or work.refs.get(binding.id)!='source':
        return
    if not any(t.get('kind')=='dead' and t['worker']==binding.b and t['source']==binding.id
               for t in work.delta.get('team',())):
        return
    i=binding.b
    action=lambda word: _verb(j,i,word)
    need=j.before(work,'need')
    if work.why=='guard':
        domain={'war':'Пока шла война, ','restless':'Во время набега мертвецов ',
                'fiend':'Во время нашествия бесов '}.get(need.kind if need else '','')
        return f'{domain}{N(i)} {action("взял")} под защиту {kin}{N(client,"a")}'
    if work.why=='forge':
        # Some workers only supply the heat in a two-person forge.
        if not any(t['worker']==i and t['powers'].get('forging') for t in work.delta['team']):
            return
        return f'В кузнице {N(i)} {action("выковал")} меч для {N(client,"g")}'
    if work.why=='mend':
        return f'{N(i)} {action("вылечил")} {kin}{N(client,"a")}'
    if work.why=='dispel':
        return f'{N(i)} {action("снял")} порчу с {N(client,"g")}'


def _rescue(j, death, relative, master):
    """Was the fallen trying to save the very person now seeking burial?"""
    if death.kind!='kill' or death.a!=master:
        return
    battle=j.before(death,'blow')
    attack=j.before(battle,'contest')
    cell=j.before(attack,'motive')
    if (not cell or cell.kind!='capture' or (cell.a,cell.b)!=(master,relative) or
        attack.why!='save' or (attack.a,attack.b,attack.c)!=(death.b,master,relative)):
        return
    i=attack.a
    kin=_relation(j,relative,i,death)
    if not kin:
        return
    return battle,[
        (cell,f'{_title(j,master)} {N(master)} {_verb(j,master,"взял")} в плен {N(relative,"a")}'),
        (attack,f'Чтобы освободить {kin} {N(relative,"a")}, {N(i)} {_verb(j,i,"напал")} на {N(master,"a")}'),
        (death,f'{N(master)} {_verb(j,master,"убил")} {N(i,"a")} в бою')]


def _aftermath(j, verdict, binding, request, meeting):
    """Return only a concrete cost/benefit tied to the contested service."""
    hero,i,owner=request.a,request.b,request.c
    if verdict.kind=='rest_granted':
        release=j.child(verdict,'unbound',edge='cause')
        if (release and release.refs.get(binding.id)=='binding' and
                release.why=='rest' and (release.a,release.b)==(owner,i)):
            yield 'rest',[(release,f'Останки {N(i,"g")} вернули в могилу. Служба кончилась')],[],[]
        return

    # A retained servant may have frightened the relative who then rejects
    # aid. Prefer a documented subsequent service to precisely that person.
    refusal=next((e for e in j.children(meeting,'reject_aid',edge='evidence')
                  if e.id>verdict.id and (e.a,e.b)==(i,hero) and e.delta['identity']==binding.id
                  and e.delta['job'] in ('guard','mend')),None)
    refusal_cards=[]
    if refusal:
        line=(f'Даже ради исцеления {N(hero)} не {_verb(j,hero,"решился")} подпустить к себе {N(i,"a")}'
              if refusal.delta['job']=='mend' else
              f'Когда {N(i)} {_gender(j,i,"пришёл","пришла")} охранять {N(hero,"a")}, {N(hero)} в страхе {_verb(j,hero,"отказался")} от защиты')
        refusal_cards.append((refusal,line))
    for work in j.children(binding,'magic_shift','magic_work','magic_forge',edge='source'):
        if work.id<=(refusal or verdict).id:
            continue
        aid=j.child(work,'old_help',edge='evidence')
        if (not aid or aid.delta['identity']!=binding.id or (aid.a,aid.b)!=(i,hero)
                or aid.delta['relation'] not in ('family','child')):
            continue
        line=_service(j,work,binding,hero)
        if not line:
            continue
        if refusal and work.why=='guard':
            line=f'Позже {N(i)} всё-таки {_verb(j,i,"взял")} под защиту {N(hero,"a")}'
            if (need:=j.before(work,'need')) and need.kind=='war':
                line=f'Но во время войны на защиту {N(hero,"g")} {_verb(j,i,"встал")} именно {_gender(j,i,"покойный","покойная")} {N(i)}'
        # Without the refused request, release_body(...,'rest') removes
        # this precise source. The later job cannot be performed by it.
        link=(verdict,work,'Отказ в погребении сохранил привязку, указанную в этой работе для просителя')
        yield ('fear' if refusal else 'aid'),refusal_cards+[(aid,line)],[work],[link]
        break

    for strike in j.children(binding,'law_strike',edge='binding'):
        work=j.before(strike,'cause')
        wage=j.child(strike,'law_wage',edge='cause')
        if (not wage or not work or work.id<=(refusal or verdict).id or
            work.refs.get(binding.id)!='source' or
            (strike.a,strike.b,strike.c)!=(owner,i,hero) or
            (wage.a,wage.b,wage.c)!=(owner,i,hero)):
            continue
        link=(verdict,work,'После отказа в погребении продолжалась служба по той же привязке, за которую потребовали плату')
        tail=refusal_cards+[
            (strike,f'{N(i)} {_verb(j,i,"отказался")} работать дальше, пока за труд не заплатят {N(hero,"d")}'),
            (wage,f'{N(hero)} {_verb(j,hero,"просил")} вернуть {_gender(j,i,"покойного","покойную")} в могилу. Вместо этого {N(owner)} {_verb(j,owner,"отдал")} {N(hero,"d")} заработок {N(i,"g")}')]
        yield 'wage',tail,[work],[link]
        break


def _burial(j):
    for decision in j.kind['rest_granted']+j.kind['keep_bound']:
        request=j.before(decision,'evidence')
        oppose=j.before(decision,'opposition')
        binding=j.before(decision,'identity')
        if not (binding and binding.kind=='bind_body' and request and request.kind=='ask_rest'
                and request.delta['identity']==binding.id and not decision.delta['love']):
            continue
        owner,i,hero=decision.a,decision.b,decision.c
        if (binding.a,binding.b)!=(owner,i) or (request.a,request.b,request.c)!=(hero,i,owner):
            continue
        death=j.before(binding,'dead')
        meeting=j.before(request,'evidence')
        if (not death or not meeting or meeting.delta['identity']!=binding.id or
                (meeting.a,meeting.b)!=(i,hero) or meeting.kind not in ('recognition','recoil')):
            continue
        relation=_relation(j,i,hero,death)
        if not relation:
            continue
        proof=[]
        links=[(binding,meeting,'Член семьи встретил поднятого из этой могилы родственника')]
        cards=[]
        rescue=_rescue(j,death,hero,owner)
        if rescue:
            proof.append(rescue[0])
            cards.extend(rescue[1])
            cards.append((binding,f'{_duration(death,binding)}{N(owner)} {_verb(j,owner,"поднял")} из могилы {N(i,"a")} и {_verb(j,owner,"заставил")} служить себе'))
        else:
            cards.append((binding,f'{_title(j,owner)} {N(owner)} {_verb(j,owner,"поднял")} из могилы {N(i,"a")} и {_verb(j,owner,"заставил")} служить себе'))
        line=f'{N(hero)} {_verb(j,hero,"узнал")} в {_gender(j,i,"мертвеце","покойнице")} {relation}'
        if meeting.kind=='recoil':
            line+=f' и в ужасе {_verb(j,hero,"отшатнулся")}'
        cards.append((meeting,line))
        cards.append((request,f'{N(hero)} {_verb(j,hero,"попросил")} {N(owner,"a")} отпустить {relation} на покой'))
        if oppose:
            if (oppose.kind!='village_plea' or oppose.refs.get(request.id)!='petition'
                    or oppose.delta['identity']!=binding.id):
                continue
            service=j.before(oppose,'evidence')
            statement=_service(j,service,binding,oppose.a)
            if not statement:
                continue
            need=j.before(service,'need')
            if need:
                proof.append(need)
            cards.append((service,statement))
            debt={'guard':'за защиту','mend':'за исцеление','dispel':'за снятую порчу','forge':'за меч'}[service.why]
            cards.append((oppose,f'А {N(oppose.a)} в благодарность {debt} {_verb(j,oppose.a,"попросил")} оставить {N(i,"a")} в деревне'))
        # When the family was already receiving help, their choice has an
        # observable cost even without a counter-petition from neighbours.
        benefit=None
        for work in j.children(binding,'magic_work','magic_shift','magic_forge',edge='source'):
            if work.id>=request.id:
                break
            aid=j.child(work,'old_help',edge='evidence')
            if not aid or (aid.a,aid.b)!=(i,hero) or aid.delta['identity']!=binding.id:
                continue
            line=_service(j,work,binding,hero)
            if line:
                benefit=work
                proof.append(aid)
                if work.why=='forge' and oppose and service.why=='forge' and service.id<work.id:
                    line=f'Ещё один меч {N(i)} {_verb(j,i,"выковал")} для {N(hero,"g")}'
                if work.why=='guard' and oppose and service.why=='guard' and service.id<work.id:
                    line=f'Под защитой {N(i,"g")} теперь {_verb(j,hero,"оказался")} и {N(hero)}'
                cards.append((work,line))
                break
        if not oppose and not benefit:
            continue
        if decision.kind=='rest_granted':
            if not benefit:
                continue
            end=f'{N(owner)} {_verb(j,owner,"уступил")} {N(hero,"d")} и {_verb(j,owner,"снял")} заклятие'
        else:
            end=f'{N(owner)} {_verb(j,owner,"отказал")} {N(hero,"d")}. {N(i)} {_verb(j,i,"остался")} на службе'
        cards.append((decision,end))
        for kind,tail,extra,connections in _aftermath(j,decision,binding,request,meeting):
            if kind=='aid' and benefit:
                continue
            if kind=='rest':
                if not oppose or benefit.why!='guard':
                    continue
                tail=[(tail[0][0],f'{N(i,"a")} похоронили. Так {N(hero)} {_verb(j,hero,"лишился")} {_gender(j,i,"своего защитника","своей защитницы")}')]
            all_cards=sorted(cards+tail,key=lambda x:x[0].id)
            if len(all_cards)>12:
                continue
            yield dict(hero=hero,theme='burial',motif='burial/'+kind,
                       cards=all_cards,proof=proof+extra,links=links+connections,
                       goal=request,obstacle=oppose or binding,choice=request,
                       cost=death if rescue else decision,turn=tail[0][0] if kind=='fear' else decision,
                       ending=all_cards[-2][0],epilogue=all_cards[-1][0],magic=binding)


def _oaths(j):
    """A witnessed abstention, not merely a missing aid roll."""
    for stay in j.kind['stay_blade']:
        awakening=j.before(stay,'identity')
        clash=j.before(stay,'evidence')
        denial=j.before(clash,'motive')
        death=j.before(awakening,'origin')
        if not (awakening and awakening.why=='skeleton' and clash and clash.kind=='attack'
                and denial and denial.kind=='deny' and denial.delta.get('request')=='serve'
                and clash.why=='revolt' and death and death.kind=='kill'):
            continue
        i,other,master=stay.a,stay.b,stay.c
        if ((awakening.b,awakening.c)!=(i,master) or (clash.a,clash.b)!=(other,master)
                or (denial.a,denial.b)!=(other,master) or death.b!=i):
            continue
        # A genuine earlier defence proves who the skeleton served and why.
        defence=next((e for e in j.kind['aid'] if e.why=='oath' and e.b==master
                      and e.a==awakening.a and awakening.id<e.id<stay.id
                      and e.refs.get(awakening.id)=='history'),None)
        oath=j.before(defence,'bond')
        if not oath or oath.kind!='serve' or (oath.a,oath.b)!=(i,master) or oath.id>=death.id:
            continue
        kin=_relation(j,other,i,death)
        if not kin and other in awakening.delta['past']['friends']:
            kin=_gender(j,other,'друга','подругу')
        if not kin:
            continue
        win,end=j.outcome(clash)
        if not end or win.b!=other or win.a!=master or end.kind not in ('capture','wound','kill'):
            continue
        if any(y.a==awakening.a for y in j.children(clash,'aid',edge='contest')):
            continue
        action={'wound':'ранил','kill':'убил','capture':'взял'}[end.kind]
        target='в плен ' if end.kind=='capture' else ''
        end_line=f'И без помощи {N(i,"g")} {N(master)} {_verb(j,master,action)} {target}{N(other,"a")}'
        if j.w.p[death.a].beast=='ghoul' and death.why=='blood':
            demise=f'Упырь выпил кровь {N(i,"g")}'
        else:
            demise=f'{N(i)} {_gender(j,i,"погиб","погибла")} на службе'
        cards=[
            (oath,f'{N(i)} {_verb(j,i,"присягнул")} на верность {_gender(j,master,"правителю","правительнице")} {N(master,"d")}'),
            (denial,f'{N(other)} тоже {_verb(j,other,"попросился")} на службу к {N(master,"d")}, но {_verb(j,other,"получил")} отказ'),
            (death,demise),
            (awakening,f'Клятва пережила смерть. Из могилы {N(i)} {_verb(j,i,"вернулся")} в обличье скелета'),
            (defence,f'Даже в таком виде {N(i)} {_verb(j,i,"вступился")} за {N(master,"a")} в бою'),
            (clash,f'За давний отказ {N(other)} {_verb(j,other,"поднял")} мятеж против {N(master,"g")}'),
            (stay,f'Но на {kin} {N(other,"a")} {N(i)} руки не {_verb(j,i,"поднял")}'),
            (end,end_line)]
        if denial.id<oath.id:
            cards[1]=(denial,f'{N(master)} {_verb(j,master,"отказался")} принять {N(other,"a")} на службу')
            cards[0]=(oath,f'А {N(i)} {_verb(j,i,"поступил")} на службу к {_gender(j,master,"правителю","правительнице")} {N(master,"d")} и {_verb(j,i,"принёс") if not female(j.w,i) else "принесла"} присягу')
        # The outcome is that of the very clash in which aid was withheld.
        # We make no claim that the refusal caused the opponent to lose.
        links=[(oath,awakening,'При жизни на службе у того же правителя. Без присяги скелет не пробуждается'),
               (awakening,stay,'Остановить руку смог именно оживший слуга из этого пробуждения'),
               (awakening,defence,'Скелет вступился за господина по прежней клятве')]
        yield dict(hero=i,theme='oath',motif='oath/mercy',cards=sorted(cards,key=lambda x:x[0].id),
                   proof=[win],links=links,goal=oath,obstacle=clash,choice=stay,cost=death,
                   turn=awakening,ending=stay,epilogue=end,magic=awakening)


def _desertions(j):
    """A sacrifice to save a living leader is repaid by conscription after death."""
    for leave in j.kind['leave_legion']:
        muster=j.before(leave,'identity')
        meeting=j.before(leave,'evidence')
        death=j.before(muster,'dead')
        battle=j.before(death,'blow')
        sacrifice=j.child(battle,'sacrifice',edge='battle')
        enlist=j.before(sacrifice,'promise')
        if (not enlist or enlist.kind!='join' or not meeting or meeting.kind!='recoil'
                or not death or death.why!='shield' or death.kind!='kill'
                or muster.kind!='dead_rise' or sacrifice.b!=death.b or enlist.b!=death.b
                or enlist.a!=sacrifice.a or leave.a!=death.b or leave.b!=meeting.b
                or meeting.a!=death.b or meeting.delta['identity']!=muster.id):
            continue
        i,kin,master=leave.a,leave.b,muster.a
        relation=_relation(j,kin,i,death)
        if not relation:
            continue
        cards=[
            (enlist,f'{N(i)} {_verb(j,i,"вступил")} в отряд {N(enlist.a,"g")}'),
            (sacrifice,f'В бою {N(i)} {_verb(j,i,"закрыл")} {N(enlist.a,"a")} собой'),
            (death,f'Удар, предназначенный {_gender(j,enlist.a,"предводителю","предводительнице")}, стоил {N(i,"d")} жизни'),
            (muster,f'{_title(j,master)} {N(master)} {_verb(j,master,"поднял")} {N(i,"a")} для своего войска'),
            (meeting,f'Среди живых {N(i)} {_verb(j,i,"узнал")} {relation} {N(kin,"a")}. {_gender(j,kin,"Тот","Та")} в ужасе {_verb(j,kin,"отшатнулся")}'),
            (leave,f'После этой встречи {N(i)} {_verb(j,i,"покинул")} войско мёртвых')]
        links=[(sacrifice,death,'Пал, прикрыв вождя в том же бою'),
               (muster,meeting,'Живой испугался родича, поднятого в этом войске')]
        yield dict(hero=i,theme='oath',motif='oath/desertion',cards=cards,proof=[battle],links=links,
                   goal=enlist,obstacle=muster,choice=sacrifice,cost=death,turn=meeting,
                   ending=meeting,epilogue=leave,magic=muster)


def detect(j):
    yield from _burial(j)
    yield from _oaths(j)
    yield from _desertions(j)

