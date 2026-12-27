"""Пересказ после поиска. Каждое предложение опирается на записи пункта."""
from ..endings.reader import NAME, inflect, KIN, possessive
from ..endings.events import AURA, WANTS, object_name
from ...data.dictionary import ITEMS
# Наблюдение описывает свойство, которое сам герой уже видел у вещи.
# Для последствий на всё село словарь другой (AURA).
SEEN=dict(cold='сковывает воду льдом',warm='даёт тепло',light='светится',noise='гремит',
          sleep='усыпляет людей',poison='отравляет людей',force='придаёт силы',
          flight='поднимает в воздух',blood='пахнет кровью',gold='блестит золотом',
          mirror='отражает чары',lure='притягивает людей',fear='внушает страх',
          veil='скрывает от чужих глаз',truth='раскрывает тайны',forget='стирает память',
          ward='служит защитой',nourish='даёт еду',heal='лечит',rot='портит припасы',
          sharp='режет',sticky='не даёт сдвинуться с места')

GOALS=dict(return_dead='вернуть умершего',hunt='победить чудовище',revenge='отомстить',
           avenge='отомстить',save='освободить близкого',ransom='выкупить пленника',
           power='обрести дар',fear='защититься',envy='получить чужое',greed='разбогатеть',
           glory='прославиться',youth='вернуть молодость',heal='исцелить близкого',
           restore='вернуть утраченное',safety='защитить село',defence='защитить село',
           tribute='избежать дани',toll='пройти заставу',revolt='свергнуть правителя',
           wealth='разбогатеть',influence='собрать сторонников',peace='добиться мира',
           love='помочь любимому человеку',affection='добиться любви',explore='найти сокровища',
           cleanse='снять чары',redeem='освободить душу')
MOVES=dict(shield='заступничество',bargain='сделка',**{'raise':'просьба поднять мёртвого'},bind='подчинение',
           ask='просьба',buy='покупка',steal='кража',seize='отъём',**{'yield':'уступка'},
           demand='требование',plea='прошение',edict='приказ',open='вскрытие тайника',
           fight='отпор',lie='обман',hide='уловка',band='сбор отряда',refuse='отказ',
           flee='бегство',attack='нападение',release='освобождение',bury='просьба о покое',
           retain='отказ отпустить',appeal='заступничество',graft='пересадка',bounty='награда',
           seek='поиски трофея',impostor='обвинение в обмане',new='новое знакомство',believe='доверие',
           execute='казнь',offer='дар',avenge='месть',abandon='отречение')
RESULT=dict(gullible='потеря рассудительности',eye='потеря глаза',remember='восстановление памяти',laugh='потеря смеха',sleep='бессонница',hand='потеря руки',leg='потеря ноги',
            smell='потеря обоняния',lineage='утрата потомства',magic='утрата дара',
            rest='возвращение в могилу',death='гибель',homeless='потеря дома',
            banish='изгнание',forget='забвение',forget_skill='утрата ремесла',
            abandon='отказ от цели',possession='потеря вещи',transformation='превращение',
            estrangement='отчуждение',hatred='ненависть',distrust='недоверие',aging='старение',
            captivity='плен',capture='плен',curse='проклятие',release='освобождение',
            injury='увечье',decay='порча трофея',ruin='разорение',bite='укус',sign='уродство',
            binding='подчинение',hearing='потеря слуха',voice='потеря голоса',fear='утрата страха',
            shadow='потеря тени',sight='слепота',health='утрата здоровья',barren='бездетность')
TITLES=dict(restore='Мастерская',wealth='Звон монет',influence='Голос на площади',
            cleanse='Другая цена',revolt='Сила для мятежа',return_dead='Вторая встреча',heal='Цена исцеления',youth='Время взаймы',
            hunt='Охотничья доля',power='Дар донора',explore='По ту сторону двери',
            save='Клятва',avenge='Долг крови',ransom='Выкуп',tribute='Срок дани',
            defence='Объявленная награда',safety='Слово на сходе',toll='Плата за проход',
            peace='Ответный подарок',affection='Обещание любви',glory='Год славы')


def item(e,case=0):
    key=e.delta['key']
    return ITEMS[key][case] if key in ITEMS else (object_name(key) if case else key)


def describe(ctx,g,ids,start,aim):
    """Пол, вид, имя и родство не входят ни в один из ключей.
    Отдельно блокируем одинаковый договор, механизм гибели и развязку.
    """
    acts=[]
    wonders=[]
    locks=set()
    title=TITLES.get(aim.purpose,'Цена желания')
    for j in ids:
        f,e=g.facts[j],ctx.log[j]
        if f.action and not (f.action=='ask' and e.kind=='ask_desire'):
            acts.append(MOVES.get(f.action,f.action))
        if any(loss=='fear' for _,loss in f.losses):
            locks.add(('price','fear'))
        if e.kind=='return_cost':
            acts.append(dict(estranged='отчуждение',stranger='забвение',service='отработка',
                             upkeep='содержание',feast='пир',secret='раскрытие тайны').get(e.why,'плата'))
        if e.kind=='kill' and j!=ids[-1]:
            acts.append('гибель на охоте' if e.why=='hunt' else 'убийство')
            locks.add(('death','battle' if e.why=='hunt' else e.why))
        if e.kind=='brawl42':
            acts.append('драка')
        if e.kind=='pact':
            price=e.delta.get('price','')
            locks.add(('price',price))
            locks.add(('wish',e.why))
            wonders.append('желание за плату')
        elif e.kind=='place_state':
            wonders.append('чары на селе — '+AURA[e.why])
            if ctx.log[start].kind=='item_change':
                # Даже разная аура не должна выдавать за разные истории
                # один и тот же путь приобретения вещи и спора со сходом.
                locks.add(('conflict','possession'))
        elif e.kind=='bind_body':
            wonders.append('служба мёртвого')
        elif e.kind=='organ_graft':
            wonders.append('дар чудовища')
        elif e.kind=='peril' and f.rule:
            wonders.append(dict(stone='окаменение',bite='жажда крови',sleep='волшебный сон',
                                freeze='стужа').get(e.why,'чары чудовища'))
        elif e.kind in ('gate_open','hex'):
            wonders.append('проклятие')
        elif e.kind=='attack' and e.delta.get('method') in ('fire','ice'):
            wonders.append('стихия чудовища')
        elif e.kind=='devastation':
            wonders.append('разрушение села')
        elif e.kind=='item_change' and j==start:
            title=item(e).capitalize()
    final=g.facts[ids[-1]].theme
    if final=='death':
        # Укус, гибель на операции и гибель в бою после потери страха
        # должны различаться независимо от того, как началась беда.
        cause=next((g.facts[j].theme for j in reversed(ids[:-1])
                    if g.facts[j].theme in ('fear','bite','operation','ruin','reprisal')
                    or any(k=='fear' for x,k in g.facts[j].losses)),g.facts[ids[-2]].theme)
        if any(k=='fear' for j in ids for x,k in g.facts[j].losses):
            cause='fear'
        locks.add(('death',cause))
    if final in ('rest','possession','homeless','banish','abandon','transformation','forget'):
        locks.add(('ending',final))
    if final in ('remember','distrust','forget'):
        locks.add(('memory','relation'))
    if 'служба мёртвого' in wonders:
        title='Просьба у могилы'
        locks.add(('conflict','binding'))
    if 'дар чудовища' in wonders:
        title='Часть зверя'
    if final=='death' and ('death','fear') in locks:
        acts.append('бой без страха')
    outcome=RESULT.get(final,final)
    if final=='injury' and ctx.log[ids[-1]].kind=='maim':
        loss=ctx.log[ids[-1]].delta.get('loss')
        outcome=RESULT.get(loss,outcome)
    pattern=(GOALS.get(aim.purpose,aim.purpose),' и '.join(dict.fromkeys(wonders)) or 'чары',
             ' → '.join(acts),outcome)
    return pattern,frozenset(locks),title


def compose(ctx,g,ids,start,aim):
    hero=aim.actor
    n,v=ctx.n,ctx.v
    log=ctx.log
    known=set()
    labels={}
    first=ids[0]
    h=ctx.h
    job=h.get(('person',hero),'job',first-1)
    profession=ctx.w.d.JOBS[job][int(ctx.w.p[hero].female)] if isinstance(job,int) and 0<=job<len(ctx.w.d.JOBS) else ''
    if h.get(('person',hero),'realms',first-1):
        profession=v(hero,'правитель','правительница')
    if not profession or h.get(('person',hero),'beast',first-1):
        return
    groups=[]
    rules=set()
    # Вначале объясняем, ради кого принимается решение. Для смерти
    # используем последний момент, когда брак ещё действовал.
    def relation(i,j):
        r=h.relation(i,hero,j-1)
        if not r and not h.get(('person',i),'alive',j-1):
            dead=h.source(('person',i),'alive',j-1)
            if dead:
                r=h.relation(i,hero,dead-1)
        return r

    def show(m):
        i,case=int(m[1]),m[2]
        beast=h.get(('person',i),'beast',j-1)
        known.add(i)
        if beast and beast in ctx.w.d.BEASTS:
            return inflect(ctx.w.d.BEASTS[beast][0],case)
        word=inflect(ctx.names[i],case)
        if i in labels:
            return word
        labels[i]=j
        if i==hero:
            return inflect(profession,case)+' '+word
        rel=relation(i,j)
        if rel in KIN:
            if f.actor==hero and case!='n':
                return possessive(rel,case)+' '+inflect(rel,case)+' '+word
            return v(hero,'его','её')+' '+inflect(rel,case)+' '+word
        if e.kind=='seek_trophy':
            return inflect(v(i,'покупатель','покупательница'),case)+' '+word
        if e.kind in ('assembly','village_plea','crown_answer','place_harm'):
            return inflect(v(i,'сосед','соседка'),case)+' '+word
        if e.kind=='organ_graft':
            return inflect(v(i,'мастер','мастерица'),case)+' '+word
        if e.kind=='item_change' and e.why=='give':
            return '?'
        if e.kind=='item_change':
            return inflect(v(i,'хозяин','хозяйка'),case)+' '+word
        if e.kind=='ask_raise' and i==e.b:
            return word
        if e.kind=='attack' and i==e.b:
            return inflect(v(i,'противник','противница'),case)+' '+word
        if e.kind in ('peril','roof_lost','wound'):
            return inflect(v(i,'житель','жительница'),case)+' '+word
        if e.kind=='kill' and i==e.a:
            return inflect('убийца',case)+' '+word
        # Нового участника без понятной роли не пропускаем.
        return '?'

    for j in ids:
        f,e=g.facts[j],log[j]
        a,b,k=e.a,e.b,e.kind
        text=f.text
        if j==first and k in ('kill','natural'):
            victim=e.delta['dead']
            r=relation(victim,j)
            if r not in KIN:
                if log[start].why!='friend':
                    return
                r=v(victim,'друг','подруга')
            labels[victim]=j
            text=f'{n(hero)} {v(hero,"потерял","потеряла")} {inflect(r,"a")} {n(victim,"a")}.'
        if j==first and k=='plea' and e.delta.get('obstacle')=='livelihood':
            text=f'{n(hero)} из-за увечья с трудом {v(hero,"справлялся","справлялась")} с работой.'
        if k=='summons':
            text=f'{n(hero)} {v(hero,"получил","получила")} поручение убить {n(b,"a")} за награду.'
        if k=='observe_property':
            effect=SEEN.get(e.delta['observed'])
            if not effect:
                return
            text=f'{n(hero)} {v(hero,"заметил","заметила")}, что вещь под названием «{item(log[start])}» {effect}.'
        if k=='seek_property':
            change=log[start]
            plan={'earn':'заработать','guard':'защититься','hide':'спрятать вещь',
                  'bury':'закопать вещь','destroy':'уничтожить вещь',
                  'strike':'ударить по врагу','plant':'подбросить вещь'}.get(e.delta.get('plan'))
            want=v(hero,'захотел','захотела')
            text=f'{n(hero)} {WANTS[e.why]} {want} получить {item(change,1)}.'
            if plan:
                text=f'{n(hero)} {WANTS[e.why]} {want} {plan}. Для этого {v(hero,"ему","ей")} нужно было получить {item(change,1)}.'
        if k=='place_state':
            source={'item_change':'Вещь', 'hex':'Проклятие','organ_graft':'Пересадка'}.get(log[groups[-1][0][-1]].kind if groups else '')
            what={'Вещь':'У вещи оказались чары, которые действовали на всё село',
                  'Проклятие':'От проклятия досталось и соседям',
                  'Пересадка':'Чары пересаженного органа задели и соседей'}.get(source,'Чары задели и соседей')
            text=f'{what}. Там, где {v(a,"жил","жила")} {n(a)}, {AURA[e.why]}.'
        if k=='assembly' and f.action=='demand':
            text=f'На сходе {n(a)} {v(a,"потребовал","потребовала")}, чтобы {n(b)} {v(b,"избавился","избавилась")} от источника чар.'
        if k=='plea' and e.why=='return_dead':
            text=f'О гибели {n(b,"g")} {v(a,"узнал","узнала")} {n(a)}.'
        if k=='ask_raise':
            text=f'{n(a)} {v(a,"попросил","попросила")} {v(b,"некроманта","некромантку")} {n(b,"a")} вернуть {n(e.c,"a")}.'
        if k=='bind_body':
            text=f'{n(a)} {v(a,"поднял","подняла")} {n(b,"a")} из могилы.'
        if k=='ask_rest':
            text=f'Теперь {n(a)} {v(a,"просил","просила")} {n(e.c,"a")} дать {n(b,"d")} покой.'
        if k=='attack' and e.why=='hunt':
            text=f'{n(a)} {v(a,"напал","напала")} на {n(b,"a")}.'
            if any(log[i].kind=='maim' and log[i].delta.get('loss')=='fear' and
                   e.refs.get(i)=='motive' for i in ids):
                text='Лишившись страха, '+text
        if k=='maim' and e.why=='wound':
            text='Из-за раны '+text
        if k=='harm_choice' and e.why=='forget' and groups and any(log[i].kind=='wound' for i in ids[:ids.index(j)]):
            text='После ранения '+text
        if k=='form_change' and e.delta.get('wild'):
            text=text.rstrip('.')+' и '+v(a,'лишился','лишилась')+' дома и ремесла.'
        if k=='hex' and j!=ids[-1] and groups and log[groups[-1][0][-1]].kind=='cursed_land':
            # Личное действие чар не обязательно сыграет в беде села.
            # Название и исток нужны, перечень побочных свойств убираем.
            groups[-1][0].append(j)
            groups[-1][1]=NAME.sub(show,f'Через этот проход на землю пришло проклятие. '+text)
            continue
        if k=='threat_demand':
            what='дань' if e.why=='tribute' else 'плату за проход'
            text=f'С {n(b,"g")} {n(a)} {v(a,"потребовал","потребовала")} {what}.'
        if k=='item_change' and j==start:
            verb=v(f.actor,'украл','украла') if e.why=='steal' else v(f.actor,'купил','купила')
            text=f'{n(f.actor)} {verb} {item(e,1)} у {n(f.target,"g")}.'
        if k=='item_change' and e.why=='seize':
            text=f'{n(f.actor)} {v(f.actor,"отобрал","отобрала")} у {n(f.target,"g")} {item(e,1)}.'
        if k=='recognition_choice' and e.why=='impostor':
            how=f'Получив письмо от {n(b,"g")},' if e.delta.get('mode')=='letter' else 'При встрече'
            text=f'{how} {n(a)} {v(a,"принял","приняла")} {n(b,"a")} за {v(b,"самозванца","самозванку")}.'
        if k=='brawl42':
            won=e.why=='won'
            winner,loser=(a,b) if won else (b,a)
            text=f'Дело дошло до драки. {n(winner)} {v(winner,"одолел","одолела")} {n(loser,"a")}.'
        if k=='village_plea':
            work=next((log[i] for i,r in e.refs.items() if r=='evidence' and log[i].kind=='magic_work'),None)
            help_word={'guard':'защищает село','mend':'лечит людей','feed':'кормит село'}.get(work.why if work else '','помогает селу')
            text=f'Но {n(a)} напомнил, что {n(b)} {help_word}, и попросил оставить {v(b,"его","её")}.'
            if ctx.w.p[a].female:
                text=text.replace('напомнил','напомнила').replace('попросил','попросила')
        if k=='attack' and e.why=='avenge' and not any(
                z<j and log[z].kind=='vow' and log[z].b==b for z in ids):
            return
        if k=='graft_choice' and e.delta.get('effect'):
            effect=e.delta['effect']
            gift='обрести способность исцелять свои раны' if effect=='заживление ран' else 'получить '+effect
            text=f'{n(a)} {v(a,"решился","решилась")} на пересадку, чтобы {gift}.'
        if k=='item_change' and e.why=='give':
            text=f'{n(f.target)} {v(f.target,"подарил","подарила")} {item(e,1)} {n(f.actor,"d")}.'
        if k=='item_change' and e.why=='seize' and groups and log[groups[-1][0][-1]].kind=='yield42':
            text=f'{n(f.target)} {v(f.target,"отдал","отдала")} {item(e,1)} {n(f.actor,"d")}.'
        if k=='seek_trophy' and e.why in ('revolt','hunt','avenge','save'):
            goal={'revolt':'свергнуть правителя','hunt':'одолеть чудовище',
                  'avenge':'отомстить','save':'освободить пленника'}[e.why]
            text=f'Чтобы {goal}, '+text
        if k=='place_harm':
            text='От этих чар '+text
        if k=='maim' and e.delta.get('deal'):
            text='Через год '+text.replace('Дьявол','дьявол')
        if k=='harm_effect' and e.why=='unlearn':
            text='Когда пришёл срок платить, '+text
        line=NAME.sub(show,text)
        if k=='observe_property':
            line+=' '+WANTS[aim.purpose].capitalize()+' '+v(hero,'он','она')+' '+v(hero,'захотел','захотела')+' получить эту вещь.'
        if k=='seek_property' and first!=j:
            groups[-1][0].append(j)
            if plan:
                groups[-1][1]=groups[-1][1].replace('получить эту вещь.',plan+'.')
            continue
        if '?' in line or 'кто-то' in line or not line:
            return
        if j==first and hero not in known:
            return
        if f.rule and f.rule not in rules:
            rules.add(f.rule)
            if k!='place_state':
                line=f.rule.rstrip('.')+'. '+upper(line)
        if groups:
            last=log[groups[-1][0][-1]]
            # Одна схватка, объявление цены и согласие или два сообщения
            # об одном последствии не требуют двух отдельных карточек.
            same=(last.kind,k) in {('attack','kill'),('attack','wound'),('offer_price','pact'),
                 ('plea','ask_desire'),('seek_trophy','organ_sale'),('yield42','item_change'),
                 ('service_due','unbound'),('rest_granted','unbound'),('return_cost','unbound'),
                 ('peril','kill'),('vault_open','gate_open'),('cursed_land','hex'),
                 ('organ_graft','disfigured'),('disfigured','form_change'),('harm_choice','lost_purpose')}
            if last.kind=='plea' and k=='ask_desire' and last.why!='return_dead':
                groups[-1][0].append(j)
                groups[-1][1]+=' Поэтому '+line
                continue
            if last.kind=='peril' and k=='kill' and last.why=='bite' and last.b==b:
                groups[-1][0].append(j)
                groups[-1][1]=groups[-1][1].rstrip('.')+', и '+NAME.sub(show,n(b))+' '+v(b,'погиб','погибла')+'.'
                continue
            if last.kind=='brawl42' and k=='wound':
                winner=last.a if last.why=='won' else last.b
                if a!=(last.b if last.why=='won' else last.a):
                    return
                groups[-1][0].append(j)
                groups[-1][1]=groups[-1][1].rstrip('.')+' и '+v(winner,'ранил','ранила')+' '+v(a,'его','её')+'.'
                continue
            if same and last.kind=='attack' and k=='kill' and a==last.a and b==last.b:
                groups[-1][0].append(j)
                groups[-1][1]=groups[-1][1].rstrip('.')+' и '+v(a,'убил','убила')+' '+v(b,'его','её')+'.'
                continue
            if same and last.kind=='plea' and last.why=='return_dead':
                line='Тогда '+line
            if same and groups[-1][1].count('.')+line.count('.')<=2:
                groups[-1][0].append(j)
                groups[-1][1]+=' '+upper(line)
                continue
            link={'assembly':'Поэтому ', 'attack':'Тогда ', 'ask_raise':'Тогда ',
                  'ask_desire':'Тогда ', 'banish42':'Но ', 'brawl42':'На сходе ',
                  'yield42':'В ответ ', 'item_change':'Тогда ', 'recoil':'Но ',
                  'rest_granted':'И всё же ' if last.kind=='village_plea' else 'В ответ ', 'keep_bound':'Однако ',
                  'organ_taken':'После победы ', 'graft_choice':'',
                  'harm_choice':'Когда пришёл срок платить, ' if any(log[p].kind=='pact' for p in ids) else '',
                  'roof_lost':'Вместе с остальными '}.get(k,'')
            if k=='assembly' and line.startswith('На сходе'):
                line='Поэтому на сходе'+line[len('На сходе'):]
            if link and text.startswith('@') and not line.startswith(f.rule or '---'):
                line=link+line
        groups.append([[j],upper(line)])
    if hero not in known or not groups or len({ctx.names[i] for i in known})<len(known):
        return
    # Если вмешательство основано на работе мёртвого, сохраняем и эту
    # прямую ссылку. Она объясняет свидетеля, не подменяет его решение.
    for ns,_ in groups:
        for i in tuple(ns):
            if log[i].kind=='village_plea':
                ns.extend(n for n,r in log[i].refs.items()
                          if r=='evidence' and log[n].kind=='magic_work')
    return tuple((tuple(ns),s) for ns,s in groups),known


def upper(s):
    return s[0].upper()+s[1:]
