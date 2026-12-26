"""Fight prose. The actor's estimate and the outcome have different evidence."""
from .fantasy import PLACES
from .craft_data import ITEMS
from .guild_reader import coins
from .words17 import NOM

# Genitives for place names after «близ». Keys are the pack's geography.
NEAR=dict(zip(PLACES,('Янтаря','Камышей','Вяза','Трёх Мостов','Медного форта',
                       'Гранита','Лугов','Колодца','Пристани','Заставы','Инея',
                       'Рудника','Сосен','Кручи','Белой башни','Логова','Дубравы',
                       'Брода','Пещер','Волчьих ворот','Стоянки','Мельницы',
                       'Курганов','Степи','Тёплой долины')))
FIELD={'herbs':('собирал','лечебные травы'),'timber':('работал','в лесу'),
       'flock':('пас','стадо'),'herd':('пас','лошадей'),'ore':('добывал','руду'),
       'fish':('ловил','рыбу'),'bridge':('шёл','по мосту')}


def _link(voice,e,role):
    if e:
        return next((voice.cite(voice.j.log[r]) for r,t in e.refs.items() if t==role),None)


def _cap(s):
    return s[:1].upper()+s[1:]


def _ambush(voice,a):
    n=voice.name
    d=a.delta
    _link(voice,a,'activity')
    verb,obj=FIELD[d['activity']]
    place=PLACES[d.get('place',a.loc)]
    job='шла' if verb=='шёл' and voice.p[a.b].female else voice.v(a.b,verb)
    return f'Близ {NEAR[place]} {n(a.b)} {job} {obj}, когда на {voice.sex(a.b,"него","неё")} {voice.v(a.a,"напал")} {n(a.a)}'


def _bounty(voice,attack):
    b=_link(voice,attack,'bounty')
    if not b or b.kind!='bounty' or b.b!=attack.b or not b.delta.get('reward'):
        return ''
    patron='правительница' if b.a and voice.p[b.a].female else 'правитель'
    if b.a in voice.cast:
        patron+=' '+voice.name(b.a)
    verb=voice.v(b.a,'обещал') if b.a else 'обещал'
    return f'{_cap(patron)} {verb} {coins(b.delta["reward"])} за голову {voice.name(b.b,"g")}'


def _goal(voice,a,motive):
    i,j,t,q=a.a,a.b,a.c,a.why
    n=voice.name
    v=lambda verb:voice.v(i,verb)
    y=n(j,'a')
    if q=='hunt':
        if motive and motive.kind in ('form_take','form_still') and motive.id in voice.visible:
            return f'{v("вызвал")} {y} на бой'
        if motive and motive.kind=='form_take':
            return f'{v("вызвал")} {y} на бой после ограбления'
        if motive and motive.kind=='form_still':
            return f'{v("вызвал")} на бой {y}, {voice.sex(j,"который","которая")} {voice.v(j,"обратил") if motive.why=="basilisk" else voice.v(j,"опутал")} {voice.sex(i,"его","её")} '+('в камень' if motive.why=='basilisk' else 'паутиной')
        if not voice.p[j].beast:
            vow=_link(voice,a,'vow')
            if vow and vow.delta.get('feat')=='necromancer':
                return f'{v("выступил")} против {n(j,"g")}, чтобы остановить войско мёртвых'
            return f'{v("вызвал")} {y} на бой'
        return f'{v("вышел")} на охоту за {n(j,"i")}'
    if q=='avenge':
        vow=_link(voice,a,'vow')
        if vow and vow.id in voice.visible and vow.why=='avenge':
            return f'{v("вызвал")} {y} на бой'
        if motive and motive.kind=='turn':
            return f'{v("напал")} на {y}, чтобы отомстить за предательство'
        if motive and motive.kind=='wolf_answer':
            _link(voice,motive,'cause')
            if motive.id in voice.visible:
                if i==t:
                    return f'{v("напал")} на {y}'
                kin=voice.kin(t,i,a)
                if kin:
                    return f'{v("вступился")} за {voice.relative(t,i,a)} и {v("вызвал")} {y} на бой'
            cause='за свои раны' if i==t else 'за '+voice.relative(t,i,a)
            return f'{v("выступил")} против {n(j,"g")}, чтобы отомстить {cause}'
        if t and t!=i:
            death=_link(voice,motive,'report')
            obj=voice.relative(t,i,death or a)
            return f'{v("напал")} на {y}, чтобы отомстить за {obj}'
        return f'{v("вызвал")} {y} на бой'
    if q=='save' and t:
        vow=_link(voice,a,'vow')
        if vow and vow.id in voice.visible and vow.why=='save':
            return f'{v("выступил")} против {n(j,"g")}'
        obj=voice.relative(t,i,a)
        if motive and motive.why=='stone':
            return f'{v("вышел")} против {n(j,"g")}, чтобы вернуть человеческий облик {n(t,"d")}'
        return f'{v("выступил")} против {n(j,"g")}, чтобы вызволить {obj}'
    if q in ('claim','rule','revolt'):
        lord=voice.ruler(j,'g') if hasattr(voice,'ruler') else n(j,'g')
        return f'{v("поднял")} мятеж против {lord}'
    if q=='raid':
        return f'{v("совершил")} набег на владения {n(j,"g")}'
    if q=='duel':
        return f'{v("вызвал")} {y} на поединок'
    if q=='rob':
        return f'{v("попытался")} ограбить {y}'
    if q=='escape':
        return f'{v("попытался")} вырваться из плена у {n(j,"g")}'
    if q=='relic':
        item=ITEMS[a.delta['item']][1] if a.delta.get('item') else 'реликвию'
        return f'{v("напал")} на {y}, чтобы отобрать {item}'
    if q=='recover':
        obj='отнятое'
        if motive and motive.kind=='crown':
            obj='престол'
        elif motive and motive.delta.get('item') in ITEMS:
            obj=ITEMS[motive.delta['item']][1]
        return f'{v("напал")} на {y}, чтобы вернуть {obj}'
    return f'{v("напал")} на {y}'


def _estimate(voice,attack,risk):
    if not risk or risk.kind!='risk' or (attack.a,attack.b)!=(risk.a,risk.b):
        return ''
    d=voice.cite(risk).delta
    if not d.get('accept'):
        raise ValueError('declined fight')
    self_id=attack.a
    helpers=[z for z in d.get('team',()) if z in voice.cast and z!=self_id]
    value=d['expected']
    if d.get('cause')=='orders' and value<.4:
        return 'По приказу, почти не надеясь на победу,'
    if helpers and d.get('support') and d.get('cause') in ('revenge','rescue','love'):
        return ''
    if d.get('afraid') and value<.4:
        return 'Почти без надежды на победу' if value<.15 else 'С малой надеждой на победу'
    if d.get('cause')=='despair':
        return 'Отчаявшись'
    if d.get('cause')=='orders':
        return 'По приказу'
    if helpers and d.get('support'):
        return ''
    if d.get('support'):
        return 'Рассчитывая на свой отряд'
    if value>=.9:
        return voice.sex(self_id,'Уверенный в победе','Уверенная в победе')
    if value>=.65:
        if attack.why in ('rob','duel'):
            return 'Полагаясь на собственную силу' if d.get('proud') else 'Считая себя сильнее'
        if attack.why=='hunt':
            return 'Считая себя сильнее'
        return 'Рассчитывая на перевес'
    if d.get('afraid'):
        return 'Несмотря на опасность'
    if value<.4:
        return 'С малой надеждой на победу'
    if d.get('experience') and not d.get('support'):
        return 'Полагаясь на боевой опыт' if attack.why!='recover' else 'Положившись на свою силу'
    return 'Рассчитывая на свои силы'


def _allies(voice,attack,risk,helpers):
    n=voice.name
    team=risk.delta.get('team',()) if risk else ()
    lines=[]
    expected=[]
    for e in helpers:
        i,j=e.a,e.b
        if e.kind not in ('aid','turn') or e.refs.get(attack.id)!='contest':
            continue
        if i not in voice.cast:
            continue
        kin=voice.kin(i,j,e)
        v=lambda w:voice.v(i,w)
        if e.kind=='turn':
            voice.cite(e)
            lines.append(f'В бою {n(i)} {v("предал")} {n(j,"a")} и {v("перешёл")} на сторону {n(e.c,"g")}')
        elif i in team and j==attack.a:
            voice.cite(e)
            expected.append(voice.relative(i,j,e))
        elif kin or i==voice.h or e.why=='oath' or any(
                fact.kind=='kill' and fact.why=='aid' and fact.b==i for fact in voice.events):
            voice.cite(e)
            if kin:
                lines.append(f'За {n(j,"a")} {v("вступился")} {voice.sex(j,"его","её")} {NOM[kin]} {n(i)}')
            else:
                lines.append(f'На помощь {n(j,"d")} {v("пришёл")} {n(i)}')
    if expected:
        confidence=risk.delta['expected']
        j=attack.a
        names=', '.join(expected[:-1])+' и '+expected[-1] if len(expected)>1 else expected[0]
        prepared=_link(voice,attack,'preparation')
        shown=prepared and prepared.why=='recruit' and prepared.id in voice.visible and len(expected)==1
        if shown and confidence>=.65:
            claim=('С такой подмогой победа казалась почти верной' if confidence>=.9
                   else 'Теперь перевес казался явным')
        elif confidence>=.9:
            claim=f'Взяв с собой {names}, {n(j)} {voice.v(j,"считал")} победу почти верной'
        elif confidence>=.65:
            claim=f'В бою {n(j)} {voice.v(j,"рассчитывал")} на {names}'
        else:
            claim=f'Надежда была на {names}'
        lines.insert(0,claim)
    return lines


def intent(voice,attack,risk,helpers):
    """Entry into a fight. Never use the actual winner or roll here."""
    voice.cite(attack)
    if attack.why=='ambush':
        lead=_ambush(voice,attack)
    else:
        motive=_link(voice,attack,'motive')
        intro=''
        if attack.why=='hunt':
            if motive and motive.kind=='rethink' and motive.why=='hire' and motive.id not in voice.visible:
                intro=f'{voice.name(motive.a)} {voice.v(motive.a,"нанял")} {voice.name(attack.a,"a")} за {coins(motive.delta["paid"])}'
            elif attack.delta.get('bounty') or motive and motive.kind=='summons':
                intro=_bounty(voice,attack)
        estimate=_estimate(voice,attack,risk)
        if motive and motive.kind=='news' and motive.why=='rumor' and motive.delta.get('accepted') and not (risk and risk.delta.get('afraid')):
            estimate='Поверив слуху'
        if not estimate and intro and not helpers:
            estimate='Тогда'
        comma=estimate.startswith(('Рассчитывая','Уверен','Несмотря','Не очень','Считая','Полагаясь','Отчаявшись','Поверив'))
        prefix=estimate+(', ' if comma else ' ') if estimate else ''
        lead=prefix+voice.name(attack.a)+' '+_goal(voice,attack,motive)
        if intro:
            lead=intro+'. '+_cap(lead)
    return '. '.join([lead,*_allies(voice,attack,risk,helpers)])


def _odds(attack,win):
    p=win.delta['probability']
    return round(p if win.delta.get('attacker',attack.a)==win.a else 1-p,10)


def killing_blow(voice,attack,win,outcome):
    if (outcome.kind!='kill' or (outcome.a,outcome.b)!=(win.a,win.b)
            or not (voice.p[win.a].beast or voice.p[win.b].beast)):
        return False
    odds=_odds(attack,win)
    return attack.why in ('hunt','ambush','avenge','save') and not .65<=odds<.9


def _victory(voice,attack,win,outcome,decisive):
    """Four degrees of difficulty from the winning side's own probability."""
    i,j=win.a,win.b
    n=voice.name
    x,y=n(i),n(j,'a')
    v=lambda verb:voice.v(i,verb)
    odds=_odds(attack,win)
    beat=v('убил' if decisive else 'одолел')
    won=v('убил' if decisive else 'победил')
    strike=next((h for h in win.delta.get('hits',()) if h['actor']==i and h['target']==j),{})
    weapon=strike.get('weapon')
    if odds>=.90:
        if decisive:
            return f'{x} без труда {beat} {y}'
        if j==attack.a and attack.why=='duel':
            return f'Для {n(j,"g")} поединок обернулся унизительным разгромом. {x} {v("победил")}'
        if outcome.kind=='capture' or voice.p[i].beast:
            return f'{x} без труда {v("одолел")} {y}'
        return f'{x} {v("разгромил")} {y}' if attack.why in ('raid','revolt','rule') else f'{x} без труда {v("победил")} {y}'
    if odds>=.65:
        if weapon=='посох' and strike.get('damage')=='magic' and outcome.kind in ('capture','wound','spare'):
            return f'{x} уверенно {v("одолел")} {y} с помощью чар'
        if attack.why=='duel':
            return f'{x} уверенно {v("взял")} верх над {n(j,"i")}'
        if attack.why in ('raid','rob') and i==attack.b:
            return f'{x} уверенно {v("отбил")} нападение {n(j,"g")}'
        return f'{x} уверенно {v("одолел")} {y}'
    if odds>=.40:
        return f'{x} с трудом {won} {y}' if odds>=.50 or decisive else f'{x} едва {beat} {y}'
    if i!=attack.a and attack.why!='ambush':
        if voice.p[i].beast:
            return f'Вопреки всем шансам {x} {beat} {y}'
        return f'Вопреки всему {x} {won} {y}'
    return f'Вопреки всему {x} {beat} {y}'


def battle(voice,attack,win,outcome,supporting):
    """Express consequences once, without giving order to simultaneous hits."""
    outcome=outcome or win
    for event in (attack,win,outcome):
        voice.cite(event)
    i,j=win.a,win.b
    n=voice.name
    x,y=n(i),n(j,'a')
    v=lambda word:voice.v(i,word)
    obj=voice.sex(j,'его','её')
    decisive=killing_blow(voice,attack,win,outcome)
    base=_victory(voice,attack,win,outcome,decisive)
    pact=_link(voice,win,'pact')
    if pact and pact.id in voice.visible and pact.a==i:
        base='С дьявольской силой '+base[:1].lower()+base[1:]
    k,q,d=outcome.kind,outcome.why,outcome.delta
    if k in ('kill','wound','capture','spare','compensation'):
        judge=next((z for z in supporting if z.kind=='judgement' and
                    z.refs.get(win.id)=='result' and z.id<outcome.id),None)
        if judge:
            voice.cite(judge)
    if k=='kill' and q=='aid':
        ally=next((ev for ev in supporting if ev.kind in ('aid','turn') and
                  ev.a==outcome.b and ev.refs.get(attack.id)=='contest'),None)
        if not ally:
            raise ValueError('casualty without a side')
        voice.cite(ally)
        killer,victim=outcome.a,outcome.b
        if killer==i:
            return f'{base} и {v("убил")} {n(victim,"a")}'
        return f'{base}. В той же схватке {n(killer)} {voice.v(killer,"убил")} {n(victim,"a")}'
    if k=='kill' and (outcome.a,outcome.b)==(i,j):
        if decisive:
            return base
        if .65<=_odds(attack,win)<.9 and voice.p[j].beast and not pact:
            hit=next((h for h in win.delta.get('hits',()) if h['actor']==i and h['target']==j),None)
            if hit and hit.get('weapon')=='лук':
                return f'{x} уверенно {v("одолел")} {y} с луком в руках. {n(j)} {voice.v(j,"погиб")}'
        return f'{base} и {v("убил")} {obj}'
    if k=='capture':
        return f'{base} и {v("взял")} {obj} в плен'
    if k=='spare':
        return f'{base}, но {v("пощадил")} {obj}'
    if k=='wound':
        return f'{base} и {v("ранил")} {obj}'
    if k=='peril':
        return {'stone':f'{base} и {v("обратил")} {obj} в камень',
                'web':f'{base} и {v("опутал")} {obj} паутиной',
                'bite':f'{base} и {v("укусил")} {obj}'}.get(q,base)
    if k in ('release','free'):
        target=d['free']
        if target==i:
            return f'{base} и {v("вырвался")} на свободу'
        cell=_link(voice,outcome,'cell')
        if cell and cell.why=='stone':
            return f'{base}. {n(target)} вновь {voice.v(target,"стал")} человеком'
        return f'{base} и {v("освободил")} {voice.kin(target,i,outcome) or n(target,"a")}'
    if k=='crown':
        return f'{base} и {v("занял")} престол'
    if k=='conquer':
        return f'{base} и {v("захватил")} поселение «{PLACES[d["site"]]}»'
    if k=='take':
        action=v('вернул')+' себе' if q=='recover' else v('отобрал')
        return f'{base} и {action} {ITEMS[d["item"]][1]}'
    if k=='rob':
        return f'{base} и {v("забрал")} {coins(d["stolen"])}' if d.get('stolen') else base
    if k=='refund':
        return f'{base} и {v("вернул")} себе {coins(d["coins"])}'
    if k=='judgement':
        decision={'spare':'пощадить','kill':'убить','court':'отдать под суд','payment':'потребовать выкуп'}
        return f'{base} и {v("решил")} {decision[q]}'+('' if q=='payment' else ' '+obj)
    if k=='compensation' and d.get('paid'):
        return f'{base}, но {v("согласился")} на выкуп в {coins(d["paid"])}'
    if k=='verdict':
        if d.get('paid'):
            return f'{base}. Суд взыскал с {n(j,"g")} {coins(d["paid"])}'
        return base+'. Суд '+('признал вину '+n(j,'g') if d.get('proven') else 'оправдал '+y)
    if k=='legend_rescue':
        _link(voice,outcome,'origin')
        _link(voice,outcome,'chain')
        saved=d.get('saved') or outcome.a
        return f'{base}, но от смерти {n(saved,"a")} спасла песня о прежнем подвиге'
    if k=='survive' and d.get('item')=='life':
        return f'{base}, но от смерти {y} спас меч бессмертия'
    return base


def compact(voice,attack,win,outcome):
    """A single blow on the hunt can occupy one card with its motive."""
    if not (attack.why=='hunt' and win.a==attack.a and outcome.kind=='kill' and
            (outcome.a,outcome.b)==(win.a,win.b)):
        raise ValueError('cannot merge this battle')
    motive=_link(voice,attack,'motive')
    risk=_link(voice,attack,'risk')
    victory=battle(voice,attack,win,outcome,())
    if attack.delta.get('bounty') or motive and motive.kind=='summons':
        bounty=_bounty(voice,attack)
        if bounty:
            if victory.startswith('С дьявольской силой '):
                return bounty+'. '+victory
            return intent(voice,attack,risk,[])+'. '+_cap(victory)
    if motive and motive.kind=='rethink' and motive.why=='hire' and motive.id not in voice.visible:
        caller=voice.name(motive.a)
        return f'{caller} {voice.v(motive.a,"нанял")} {voice.name(win.a,"a")} за {coins(motive.delta["paid"])}. '+_cap(victory)
    if not voice.p[win.b].beast:
        return intent(voice,attack,risk,[])+'. '+_cap(victory)
    return 'На охоте '+victory[:1].lower()+victory[1:]
