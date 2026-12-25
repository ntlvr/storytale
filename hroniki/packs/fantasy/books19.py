"""Explore a strong event, assemble the visible changes and narrate by kind."""
from collections import Counter
from .troubles_data import CURSES,LOSSES,NEEDS
from .select17 import Editor
from .words17 import Voice,tell,NOM,KIN
from .epics import FEATS
from .russian import form
from .incidents import who as N

TRADE=dict(food='приготовление еды',medicine='врачевание',forging='кузнечное дело',mining='добычу руды',
           timber='работу в лесу',trade='торговлю',letters='писарское дело',guard='сторожевую службу',
           song='пение',magic='колдовство',hunting='охоту',scout='разведку')
CAUSES={'attack','wound','accident','peril','cursed_land','curse_pass','soul_taken',
        'organ_sale','organ_graft','pact','capture','kill','vow','blight','epic_fail',
        'form_change','form_still','news','release','escape','dead_rise','spellbound','drink'}
AFTER={'remembered_aid','cleanse','restore','refuse_wish','harm_choice','recoil','curse_pass',
       'form_change','reject_aid','unbound','kill','attack','capture','spare','release',
       'ransom','wound','judgement','compensation','verdict','epic_fail','epic_win'}
STRONG={'cleanse','soul_return','remembered_aid','restore','refuse_wish','curse_pass','form_change','reject_aid',
        'kill','spare','release','capture','compensation','verdict','attack'}
PIVOTS={'wood','reject','company','forget','challenge','unread','retrain','helper','stay','route'}


def doors(ed,anchor):
    """Find a strand incident to this fact. Add independently proven branches
    for a decision and its consequence, without expanding the whole biography."""
    g=ed.graph
    h=anchor.a
    def value(e):
        if e==anchor:
            return 9
        if h not in (e.a,e.b,e.c) or e.kind in ('maim','hex'):
            return 0
        if e.kind in STRONG or e.kind=='harm_choice' and e.why in PIVOTS:
            return 5
        return 3 if e.kind in CAUSES|AFTER else 0
    region=g.collect(anchor.id,radius=6)
    source=g.before(anchor,'cause')
    if not source:
        return
    links=list(g.children(anchor))
    changes=[e for e in links if e.kind=='harm_choice']
    if not changes:
        return
    choices=next(g.strands(anchor.id,value,radius=6),())
    facts={anchor.id:anchor}
    def add(e):
        if e and (e.id in region or e.id in anchor.refs or source.refs.get(e.id)=='vow'):
            facts[e.id]=e
    # Subject-bearing causes. Do not traverse a bystander's entire career.
    for i in choices:
        e=g.log[i]
        if i<anchor.id and e.kind in ('form_still','organ_sale','peril','attack') and value(e):
            add(e)
    if source.kind in CAUSES:
        add(source)
    if source.kind=='fiend':
        add(ed.child(source,'soul_taken','origin'))
    if source.kind=='wound':
        add(g.before(g.before(source,'result'),'contest'))
    if source.kind in ('ash_trial','epic_oath'):
        add(g.before(source,'vow'))
        add(ed.child(anchor,'epic_fail','result'))
        for e in g.children(source):
            if e.kind=='soul_return' and e.delta['feat']=='underworld':
                add(e)
            if e.kind=='epic_win' and e.delta['feat']=='souls':
                add(e)
    if source.kind=='organ_graft':
        sign=ed.child(source,'form_sign','trigger')
        add(ed.child(sign,'form_change','change'))
    if source.kind=='pact_due':
        pact=g.before(source,'cause')
        add(pact)
        goal=g.before(pact,'vow')
        if goal and goal.why in ('save','revolt','hunt','avenge'):
            add(goal)
        for win in g.children(pact,'pact'):
            if win.kind=='win' and h in (win.a,win.b):
                add(win)
                for e in g.children(win,'result','blow'):
                    if e.kind in AFTER and h in (e.a,e.b):
                        add(e)
    if source.kind=='curse_pass':
        add(g.before(source,'cause'))
    if source.kind=='cursed_land':
        # Regional disaster and local effect can be conveyed on the same card.
        facts.pop(source.id,None)
    seen=set()
    # A cost can be charged to a captive, but the book cannot make a
    # petrified person shop or speak. Look for a later actual decision.
    stone=source.kind=='peril' and source.why=='stone'
    free=next((r.id for r in g.children(source,'cell') if r.delta.get('free')==h),len(g.log))
    for e in links:
        if e.kind=='harm_choice':
            if stone and e.id<free and e.why not in ('delay','stay','rest'):
                continue
            if e.why=='withdraw' and 'goal' not in e.delta and seen:
                continue
            if e.why not in seen and (not seen or e.why in PIVOTS):
                add(e)
                seen.add(e.why)
        elif e.kind in ('cleanse','restore','refuse_wish','remembered_aid','reject_aid','curse_pass'):
            if e.kind!='cleanse' or anchor.kind=='hex' and e.refs.get(anchor.id)=='cause':
                add(e)
        elif e.kind=='recoil' and e.delta.get('relation') in ('family','child'):
            if not any(x.kind=='recoil' for x in facts.values()):
                add(e)
        elif e.kind=='attack' and e.a==h:
            if any(x.kind=='attack' and x.id>e.id and x.a==h and x.b==e.b for x in links):
                continue
            add(e)
            win=ed.child(e,'win','contest')
            if win:
                for outcome in g.children(win,'blow','result','contest'):
                    if outcome.kind in AFTER|{'evade'} and h in (outcome.a,outcome.b):
                        facts[outcome.id]=outcome
    for e in list(facts.values()):
        if e.kind=='curse_pass':
            add(g.before(e,'cause'))
        if e.kind=='remembered_aid':
            if any(x.kind=='recoil' and x.b!=e.a for x in facts.values()):
                for x in list(facts.values()):
                    if x.kind=='recoil' and x.b!=e.a:
                        facts.pop(x.id)
        if e.kind=='attack' and e.why=='save':
            add(g.before(e,'motive'))
    # A cure does not by itself resolve theft of a soul or imprisonment.
    # Carry the release forward only when the same victim and source agree.
    for e in list(facts.values()):
        if e.kind=='soul_taken':
            release=ed.child(e,'soul_return','origin')
            if release and release.b==h and release.id>anchor.id:
                facts[release.id]=release
        if e.kind=='peril' and e.why=='stone' and e.b==h:
            release=next((x for x in g.children(e,'cell') if x.delta.get('free')==h),None)
            if release and release.kind in ('release','ransom'):
                facts[release.id]=release
        if e.kind=='attack' and e.why=='save' and e.c and e.a==h:
            cell=g.before(e,'motive')
            if cell and cell.kind=='capture':
                add(cell)
    for e in list(facts.values()):
        if e.kind=='kill':
            fight=g.before(g.before(e,'blow'),'contest')
            if fight and fight.kind=='attack' and h in (fight.a,fight.b):
                facts[fight.id]=fight
    for e in list(facts.values()):
        if e.kind=='attack' and e.why=='avenge':
            news=g.before(e,'motive')
            if news and news.kind=='news':
                death=g.before(news,'report')
                if death and death.kind=='kill':
                    facts[news.id]=news
                    if news.why!='witness':
                        facts[death.id]=death
        if e.kind=='attack' and e.why=='recover':
            loot=g.before(e,'motive')
            if loot and loot.kind=='rob':
                facts[loot.id]=loot
                plan=g.before(g.before(loot,'result'),'contest')
                if plan:
                    facts.pop(plan.id,None)
    if not any(e.kind=='harm_choice' for e in facts.values()):
        return
    complete(ed,anchor,facts)
    return sorted(facts.values(),key=lambda x:x.id)


MIN_CARDS=8
MAX_CARDS=12


def participants(e):
    if e.kind=='harm_choice' and (e.why in ('wood','helper') or e.why=='gift' and e.delta['purpose']=='stranger'):
        return (e.a,)
    if e.kind=='ransom':
        return (e.delta['free'],)
    if e.kind=='cleanse' and not e.delta.get('paid') and e.why!='memory':
        return (e.a,)
    return (e.a,e.b,e.c)


def complete(ed,anchor,facts):
    """Follow the decision back to its cause and forward to the cost or
    resolution. A branch is inseparable from its outcome. Never top up by date."""
    g=ed.graph
    h=anchor.a
    def include(*events):
        group={e.id:e for e in events if e}
        merged=facts|group
        people={i for e in merged.values() for i in participants(e)
                if i and i in ed.w.p and not ed.w.p[i].beast}
        if len(merged)<=MAX_CARDS and len(people)<=4:
            facts.update(group)
            return True
        return False

    def fight_of(e):
        return g.before(g.before(e,'blow','result','trigger'),'contest')

    def resolve(fight):
        win=ed.child(fight,'win','contest')
        if win:
            return next((x for x in g.children(win,'blow','result')
                         if x.kind in ('kill','capture','wound','spare','release','survive')),None)

    source=g.before(anchor,'cause')
    if source.kind=='survive':
        include(fight_of(source),source)
    if source.kind=='organ_graft':
        # The new form may provoke a hunt. Only follow the encounter that
        # actually led to the confrontation, not an arbitrary later victim.
        sign=ed.child(source,'form_sign','trigger')
        if sign:
            for mercy in g.children(sign,'change'):
                if mercy.kind=='form_mercy' and any(e.kind=='harm_choice' and e.b==mercy.b for e in facts.values()):
                    include(mercy)
            for hit in g.children(sign,'change'):
                if hit.kind not in ('form_still','form_take'):
                    continue
                hunts=[a for a in g.children(hit,'motive') if a.kind=='attack' and a.b==h]
                if any(result and result.kind in ('kill','capture','spare')
                       and include(hit,hunt,result) for hunt in hunts for result in [resolve(hunt)]):
                    break
        link=g.before(source,'origin')
        taken=g.before(link,'origin') if link and link.kind=='organ_sale' else link
        if taken and taken.kind=='organ_taken':
            kill=g.before(taken,'dead')
            if kill and kill.kind=='kill' and kill.a==taken.a:
                include(kill,taken)
            else:
                include(taken)

    for e in list(facts.values()):
        if e.kind=='kill' and e.why=='aid':
            win=g.before(e,'blow')
            for ally in g.children(g.before(win,'contest'),'contest'):
                if ally.kind=='aid' and ally.a==e.b:
                    include(ally)
        if e.kind=='soul_return':
            vow=g.before(e,'vow')
            if vow and vow.delta.get('feat')=='souls':
                include(vow)
            dead=g.before(e,'dead')
            if dead and dead.kind in ('natural','kill'):
                include(dead)
        if e.kind=='soul_taken':
            fiend=g.before(e,'origin')
            gate=g.before(fiend,'origin')
            if gate and gate.kind=='gate_open' and (gate.a==e.b or e.day-gate.day<360):
                include(gate)
        if e.kind=='release':
            rescue=fight_of(e)
            if rescue and rescue.kind=='attack' and rescue.why=='save':
                include(rescue)
        if e.kind=='vow':
            cause=g.before(e,'cause')
            if cause and cause.kind in ('news','letter','epic_call'):
                cause=g.before(cause,'report','origin')
            if cause and cause.kind in ('turn','capture','peril','seed_riot','birthright','soul_taken'):
                include(cause)
        if e.kind=='attack':
            motive=g.before(e,'motive')
            if motive and motive.kind in ('peril','capture','form_still','form_take','turn','seed_riot'):
                include(motive)
            # Previous attempts matter only when something changed.
            for prev in ed.attempts(e)[:-1]:
                outcome=resolve(prev)
                if not outcome:
                    continue
                if outcome.kind=='capture' and outcome.b==e.a:
                    free=next((r for r in g.children(outcome,'cell') if r.kind in ('release','ransom')
                               and r.delta.get('free')==e.a and r.id<e.id),None)
                    if free:
                        include(outcome,free)
                elif outcome.kind=='wound' and outcome.a==e.a:
                    include(prev,outcome)
        if e.kind=='win':
            if e.why in ('revolt','claim','rule'):
                crown=next((x for x in ed.j.after[e.id] if x.kind=='crown' and x.a==e.a),None)
                include(crown)
            fight=g.before(e,'contest')
            if fight and fight.kind=='attack' and fight.why in ('hunt','save','avenge','revolt'):
                include(fight)
        if e.kind=='curse_pass':
            earlier=g.before(e,'burden')
            if earlier and earlier.id!=anchor.id:
                choice=next((x for x in g.children(earlier,'burden') if x.kind=='harm_choice'
                             and x.why!='withdraw' and x.id<e.id),None)
                if choice:
                    if include(earlier,choice):
                        facts.pop(e.id,None)

    if source.kind=='wound':
        fight=fight_of(source)
        if fight:
            for win in g.children(anchor,'injury'):
                if win.kind!='win':
                    continue
                retry=g.before(win,'contest')
                if (not retry or retry.kind!='attack' or retry.a!=fight.a or retry.why!=fight.why
                        or g.before(retry,'motive')!=g.before(fight,'motive')):
                    continue
                end=resolve(retry)
                if end and end.kind in ('spare','kill','release','wound'):
                    include(retry,end)

    # Capture the consequence of a wound, or how the rescued soul helped.
    # Do not splice in a separate campaign just because the hero was there.
    for e in list(facts.values()):
        if e.kind=='attack':
            win=ed.child(e,'win','contest')
            spirit=g.before(win,'spirit')
            if spirit and spirit.id in facts:
                include(win)
            if e.why=='save':
                cell=g.before(e,'motive')
                if cell and cell.kind in ('capture','peril'):
                    include(cell)
            if e.why=='save' and win:
                for r in g.children(win,'result'):
                    if r.kind=='release':
                        include(r)
        if e.kind=='capture' or e.kind=='peril' and e.why=='stone':
            free=next((r for r in g.children(e,'cell') if r.kind in ('release','ransom')
                       and r.delta.get('free')==e.b),None)
            if free:
                include(free)



class Narrator(Voice):
    def trouble(self,e):
        d=e.delta
        who=self.name(e.a)
        key=d['trouble']
        if e.kind=='hex':
            source=self.before(e,'cause')
            prefix='Вместе со всей округой под проклятие '+self.v(e.a,'попал')+' ' if source.kind=='cursed_land' else ''
            title=CURSES[key].title
            if source.kind=='curse_pass':
                if source.id not in self.visible:
                    return f'Проклятие «{title}» перешло от {self.name(e.b,"g")} к {self.name(e.a,"d")}'
                return f'Так {who} {self.v(e.a,"получил")} проклятие «{title}». {CURSES[key].effect.capitalize()}'
            line=prefix+who if prefix else f'На {self.name(e.a,"a")} пало проклятие «{title}»'
            return f'{line}. {CURSES[key].effect.capitalize()}'
        item=LOSSES[key]
        source=self.before(e,'cause')
        if source.kind=='pact_due':
            first=f'Через год дьявол забрал у {self.name(e.a,"g")} {item.price}'
        elif source.kind in ('organ_graft','epic_oath'):
            first=f'За это {who} {self.v(e.a,"отдал")} {item.price}'
        else:
            first=f'{who} {self.v(e.a,"потерял")} {item.price}'
        return first+'. '+item.effect.capitalize()

    def line(self,e):
        self.e=e
        i,j,k,q,d=e.a,e.b,e.kind,e.why,e.delta
        n=self.name
        x=n(i) if i else ''
        y=n(j) if j else ''
        v=lambda w:self.v(i,w)
        if k=='news' and q=='rumor':
            rel=self.kin(e.c,i,e)
            obj=KIN.get(rel,rel) or n(e.c,'g')
            claim=self.name(d['belief'],'a')
            return f'До {n(i,"g")} дошёл слух. В убийстве {obj} обвинили {claim}'
        if k=='soul_return' and d.get('feat')=='souls':
            vow=self.before(e,'vow')
            win=self.cite(self.ed.child(vow,'epic_win','vow'))
            count=win.delta['count'] if win else 1
            if count%10 in (2,3,4) and count%100 not in (12,13,14):
                return f'{x} {v("вырвал")} из рук дьявола {count} пленённые души. Среди них была и душа {n(j,"g")}'
            if count%10==1 and count%100!=11 and count>1:
                return f'{x} {v("освободил")} пленников дьявола. Среди них {self.sex(j,"был","была")} и {y}'
        if k=='survive':
            return f'Оберег спас {n(i,"a")} от смертельного удара'
        if k=='spare':
            return f'{x} {v("пощадил")} {n(j,"a")}'
        if k=='vow' and q=='avenge' and e.c==i:
            return f'{x} {v("поклялся")} отомстить {n(j,"d")}'
        if k=='attack' and q=='avenge' and e.c==i:
            motive=self.before(e,'motive')
            if motive and motive.kind=='turn':
                return f'{x} {v("напал")} на {n(j,"a")}, чтобы отомстить за предательство'
            return f'{x} {v("напал")} на {n(j,"a")}'
        if k=='rob':
            return f'{x} {v("ограбил")} {n(j,"a")}'
        if k=='evade':
            return f'{x} {v("ускользнул")} от {n(j,"g")}'
        if k=='release':
            cell=self.before(e,'cell')
            if cell and cell.why=='stone':
                return f'{x} {v("вернул")} {n(d["free"],"d")} человеческий облик'
        if k=='harm_choice':
            if q=='credit':
                return f'{x} {v("решил")} взять денег в долг'
            if q=='feed':
                return f'{x} {v("поужинал")} репой'
            if q=='rest':
                return f'{x} на время {v("оставил")} свои дела'
            if q=='roam':
                return f'{x} {v("отправился")} в соседнее селение'
            if q=='deceive':
                return f'{x} {v("обманул")} {n(j,"a")}'
            if q=='borrow':
                return f'{x} {v("занял")} денег у {n(j,"g")}'
            if q=='consent':
                return f'С третьей просьбы {x} {v("подал")} милостыню {n(j,"d")}'
            if q=='shelter':
                return f'{x} {v("попросил")} приюта у {n(j,"g")}'
            if q=='watch':
                return f'{x} {v("попросил")} {n(j,"a")} посторожить'
            if q=='rescue':
                return f'{x} {v("решил")} выручить {n(j,"a")} из плена'
            if q=='fast':
                return f'{x} {v("отказался")} от еды'
            if q=='follow':
                return f'За {n(i,"i")} увязалось стадо'
            if q=='beast':
                return f'В волчьем обличье {x} {v("ранил")} {n(j,"a")}'
            if q=='replace':
                return f'{x} {v("заплатил")} за замену'
            if q=='silent':
                return f'{x} не {v("смог")} заговорить с {n(j,"i")}'
            if q=='deaf':
                return f'{x} не {v("услышал")} {n(j,"a")}'
            if q=='refuse':
                return f'{x} {v("отказался")} нападать на {n(j,"a")}'
            if q=='buy':
                return f'{x} {v("потратил")} деньги на {NEEDS[d["item"]]}'
            if q=='gift':
                if d['purpose']=='stranger':
                    return f'{x} {v("дал")} первому встречному денег на еду'
                return f'{x} {v("отдал")} часть своих денег {n(j,"d")}'
            if q=='discard':
                return f'{x} {v("остался")} без оружия' if d['slot']=='weapon' else f'{x} {v("лишился")} снаряжения'
            if q=='retrain':
                return f'{x} {v("сменил")} {TRADE.get(d["old"],"прежнее занятие")} на {TRADE[d["trade"]]}'
            if q=='wood':
                part='ногу' if d['trouble']=='leg' else 'руку'
                return f'{x} {v("заказал")} себе деревянную {part}'
            if q=='helper':
                return f'{x} {v("нанял")} {n(j,"a")} в помощники'
            if q=='withdraw':
                if 'goal' not in d:
                    return f'{x} на сезон {v("оставил")} свои дела'
                plan=dict(serve='поступить на службу',hunt='выйти на охоту',family='завести семью',raid='идти в набег',duel='биться на поединке',revolt='поднять мятеж')
                return f'{x} {v("передумал")} {plan[d["goal"]]}'
            if q=='miss_work':
                return f'{x} больше не {v("мог")} работать без помощи'
            if q=='company':
                return f'{n(j)} не {self.v(j,"взял")} {n(i,"a")} в отряд'
            if q=='challenge':
                return f'{x} {v("решил")} выследить {n(j,"a")}'
            if q=='route':
                return f'{x} {v("отправился")} в путь '+('верхом' if d['mode']=='horse' else 'пешком')
            if q=='invite':
                return f'{x} {v("попросил")} приглашения у {n(j,"g")}'
            if q=='forget':
                if d['trouble']=='memory':
                    return f'{x} больше не {v("помнил")} {n(j,"a")}'
                if d['trouble']=='face':
                    return f'{y} больше не {self.v(j,"узнал")} {n(i,"a")}'
                rel=self.kin(j,i,e)
                return f'{x} {v("вышел")} за порог. Даже {NOM.get(rel,"")} {y} больше не {self.v(j,"узнал")} {n(i,"a")}'.replace('  ',' ')
            if q=='quarrel':
                return f'{x} {v("поссорился")} с {n(j,"i")}'
            if q=='reject':
                trigger=self.before(e,'response')
                cause=self.before(trigger,'cause')
                if not cause or cause.why!='family':
                    return f'{y} {self.v(j,"испугался")} {n(i,"g")}'
                return f'Свадьба {n(i,"g")} и {n(j,"g")} расстроилась'
            if q=='confide':
                return f'{x} {v("доверился")} {n(j,"d")}'
            if q=='unread':
                news=self.before(self.before(e,'response'),'cause')
                if news and news.kind=='kill':
                    return f'{x} не {v("смог")} прочесть письмо о гибели {n(news.b,"g")}'
                return f'{x} не {v("смог")} прочитать письмо'
            if q in ('stay','delay','seek'):
                item=next((rule[2] for rule in CURSES.get(d['trouble'],LOSSES.get(d['trouble'])).rules if rule[1]=='buy'),None)
                if not item and q=='delay':
                    return f'{x} на время {v("отложил")} дела'
                target=NEEDS.get(item,'')
                return {'stay':f'{x} не {v("смог")} уехать из дома','delay':f'На {target} не хватило денег. {x} на сезон {v("отложил")} дела',
                        'seek':f'{x} целый сезон {v("искал")} опасности'}[q]
            if q in ('truth','lie','age'):
                return f'{x} {v("назвал")} имя {n(j,"g")}'
        if k=='attack' and q in ('raid','rob','recover','revolt','duel','claim','rule'):
            action={'raid':'отправился в набег','rob':'напал','recover':'напал','revolt':'поднял мятеж','duel':'вызвал','claim':'поднял мятеж','rule':'поднял мятеж'}[q]
            if q=='duel':
                again=' снова' if self.prior('attack',i,j) else ''
                return f'{x}{again} {v("вызвал")} {n(j,"a")} на поединок'
            if q in ('rule','revolt','claim'):
                return f'{x} {v("поднял")} мятеж против {n(j,"g")}'
            if q=='recover':
                if self.prior('attack',i,j):
                    return f'{x} снова {v("попытался")} отобрать своё у {n(j,"g")}'
                return f'{x} {v("напал")} на {n(j,"a")}, пытаясь вернуть отнятое'
            return f'{x} {v("отправился")} в набег на {n(j,"a")}' if q=='raid' else f'{x} {v("решил")} ограбить {n(j,"a")}'
        if k=='reject_aid':
            return f'{y} {self.v(j,"отказался")} принять помощь {n(i,"g")}'
        if k=='judgement':
            decision=dict(kill='убить',spare='пощадить',court='отвести в суд',payment='потребовать плату')
            return f'{x} {v("решил")} '+decision[q]
        if k=='recoil' and q=='hex':
            rel=self.kin(j,i,e)
            return f'{NOM.get(rel,"")} {y} в ужасе {self.v(j,"отшатнулся")} от {n(i,"g")}'.strip()
        if k=='remembered_aid':
            rel=self.kin(i,j,e)
            start=(NOM[rel]+' ' if rel else '')+x
            if self.prior('harm_choice',j,i):
                start='А '+start
            return f'{start} {v("заплатил")} за исцеление {n(j,"g")}'
        if k=='cleanse':
            if q=='memory':
                return f'{y} {self.v(j,"снял")} с {n(i,"g")} проклятие'
            if d.get('paid',0) and j:
                return f'{x} {v("заплатил")} {n(j,"d")} за снятие проклятия'
            return f'Проклятие утратило силу. {x} вновь {self.sex(i,"свободен","свободна")}'
        if k in ('restore','refuse_wish'):
            loss=LOSSES[d['loss']].price
            return (f'За все сбережения {x} {v("вернул")} себе {loss} с помощью джинна' if k=='restore'
                    else f'Джинн предложил вернуть {loss} за все сбережения. {x} {v("отказался")}')
        if k=='peril':
            if q not in ('sleep','bite','stone','web','hide'):
                return f'{x} {v("стал")} угрозой для путников'
            if q=='web':
                return f'{x} {v("затянул")} дорогу паутиной'
            if q=='hide':
                return f'{x} {v("устроил")} засаду на дороге'
            return {'sleep':f'В дороге {y} {self.v(j,"погрузился")} в колдовской сон',
                    'bite':f'В дороге {n(j,"a")} укусило чудовище'}.get(q,f'Василиск обратил {n(j,"a")} в камень')
        if k=='accident':
            return f'{x} {v("пострадал")} за работой'
        if k=='blight':
            return 'Ледяной великан заморозил поля'
        if k=='vow' and q=='hunt' and j and self.p[j].beast:
            return f'{x} {v("поклялся")} убить {n(j,"a")}'
        if k=='vow' and d.get('feat') not in (None,'underworld','seal'):
            return f'{x} {v("поклялся")} {FEATS[d["feat"]]}'
        if k=='epic_fail':
            return f'{n(i,"d")} так и не удалось {FEATS[d["feat"]]}'
        if k=='epic_win':
            return f'{x} {v("освободил")} пленников дьявола'
        if k=='attack' and q not in ('save','avenge','hunt','recover'):
            if q=='relic':
                return f'Ради реликвии {x} {v("напал")} на {n(j,"a")}'
            if q=='escape':
                return f'{x} {v("попытался")} сбежать от {n(j,"g")}'
        if k=='wound':
            return f'{y} {self.v(j,"ранил")} {n(i,"a")}'
        if k=='curse_pass':
            return f'Проклятие {n(j,"g")} перешло на убийцу — {n(i,"a")}'
        return super().line(e)



def consecutive(ed,count=20):
    """Keep the first complete chronological run. If the variety of endings
    is too small, relax only the editorial limits for the entire run."""
    rows=list(series(ed,count,diverse=True))
    if len(rows)<count:
        rows=list(series(ed,count,diverse=False))
    yield from rows


def series(ed,count,diverse):
    published=Counter()
    names=set()
    used=set()
    variants=Counter()
    endings=Counter()
    for anchor in ed.w.log[1:]:
        if anchor.kind not in ('maim','hex'):
            continue
        h=anchor.a
        key=anchor.delta['trouble']
        if published[key]>=2 or ed.j.names[h] in names:
            continue
        facts=doors(ed,anchor)
        if not facts or not MIN_CARDS<=len(facts)<=MAX_CARDS or any(e.id in used for e in facts):
            continue
        if not any(e.id>anchor.id and (e.kind in STRONG or e.kind=='harm_choice' and e.why in PIVOTS) for e in facts):
            continue
        if facts[-1].kind in ('attack','recoil','wound') or facts[0].kind in ('hex','maim') and not any(
                e.kind in ('remembered_aid','curse_pass','restore','refuse_wish') or e.why in PIVOTS for e in facts[1:]):
            continue
        finish=facts[-1].why if facts[-1].kind=='harm_choice' else facts[-1].kind
        if diverse and endings[finish]>=3:
            continue
        if any(e.kind=='vow' and e.why not in ('epic','save','hunt','revolt','avenge') for e in facts):
            continue
        if facts[-1].kind in ('harm_choice','recoil') and facts[-1].why not in PIVOTS|{'quarrel','withdraw'}:
            continue
        pattern=tuple((e.kind,e.why if e.kind=='harm_choice' else '') for e in facts)
        if diverse and variants[pattern]:
            continue
        cast=[h]
        for e in facts:
            for person in participants(e):
                if person and person in ed.w.p and not ed.w.p[person].beast and person not in cast:
                    cast.append(person)
        if len(cast)>4 or len(set(ed.j.names[i] for i in cast))!=len(cast):
            continue
        row=tell(ed,[e.id for e in facts],h,cast,Narrator)
        row.update(trouble=key,anchor=anchor.id)
        published[key]+=1
        endings[finish]+=1
        variants[pattern]+=1
        names.add(row['hero_name'])
        used.update(row['plot'])
        yield row
        if sum(published.values())==count:
            return

