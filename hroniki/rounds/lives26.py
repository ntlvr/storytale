"""Проверка этапа 1. Пять последовательных жизней по checks26/protocol.md."""
from collections import defaultdict

from engine.runtime import YEAR
from rounds.milestones26 import milestones, oath_text
from packs.fantasy.deeds.epics import FEATS
from packs.fantasy.telling.guild_reader import coins
from packs.fantasy.telling.russian import Reader, form, years
from packs.fantasy.data.troubles_data import CURSES, LOSSES


def sample(w):
    if w.stage != 26:
        raise ValueError('Для биографий нужен этап мира 26')
    births = [e for e in w.log[1:] if e.kind == 'born' and not w.p[e.c].beast and w.p[e.c].death]
    start = w.seed % max(1, len(births) - 4)
    return births[start:start + 5]


def source(w, e, relation):
    return next((w.log[n] for n, role in e.refs.items() if role == relation), None)


def revenge_text(w, e, decision, person):
    if not decision or decision.kind != 'judgement' or not decision.c:
        return ' из мести'
    if decision.c == e.a:
        return ' в отместку за нападение на себя'
    death = w.p[decision.c].death
    if death and death < e.id and w.log[death].kind == 'kill':
        return f' в отместку за смерть {person(decision.c, e, "g")}'
    return ' из мести'


def period(first, last):
    return str(first) if first == last else f'{first}–{last}'


def life(r, birth, number):
    w = r.w
    i = birth.c
    x = w.p[i]
    death = w.log[x.death]
    rows, groups = [], defaultdict(list)
    relatives = {j: 'мать' if w.p[j].female else 'отец' for j in x.parents}
    marriages = {}
    last_seen = {}
    school = defaultdict(list)
    unwed = {}
    for ev in w.log[1:death.id]:
        if ev.kind in ('apprenticeship','graduation','lesson_lost'):
            school[ev.a].append(ev)
        if ev.kind == 'unwed_heir' and i in (ev.b,ev.c):
            unwed[ev.a] = ev
    for ev in w.log[birth.id:death.id+1]:
        if i in (ev.a,ev.b,ev.c):
            for j in (ev.a,ev.b,ev.c):
                last_seen[j] = max(last_seen.get(j,0),ev.id)
            if ev.kind == 'marry':
                mate = ev.b if ev.a == i else ev.a
                marriages[mate] = ev.id
                last_seen[mate] = max(last_seen[mate],min(w.p[mate].death or x.death,x.death))

    def person(j, event, case='n'):
        role = r.role(j, 0, event.id)
        if w.p[j].beast and j not in getattr(w, 'turned35', {}):
            return form(role, case)
        if role in ('ученик','ученица'):
            last = next((v for v in reversed(school[j]) if v.id <= event.id),None)
            if not last or last.kind != 'apprenticeship':
                return form(r.names[j], case)
        if role.endswith('шая') and case in ('g','i'):
            return f"{role[:-2]}ей {form(r.names[j], case)}"
        return f'{form(role, case)} {form(r.names[j], case)}'

    def verb(m, f=None):
        return (f or m+'а') if x.female else m

    def add(e, text, *evidence, series=None):
        events = series or [e]
        ids = sorted({v.id for v in [*events, *evidence] if v})
        if len(ids) > 6 and series and e.kind in ('plot_rent','work','hire','crown_income','no_trip'):
            label = f'{ids[0]}…{ids[-1]} ({len(ids)} зап.)'
        else:
            label = ', '.join(map(str, ids))
        rows.append((events[0].id, events[-1].id, text, label))

    def group(key, e, value=0):
        if key[0] in ('stranded','trade','unsold','orders','pupils'):
            entry = next(n for n, _ in reversed(x.occupations) if n <= e.id)
            key = (*key,entry)
        groups[key].append((e, value))

    def family_change(e):
        j = e.a
        proof = source(w,e,'cause')
        prior = person(j,w.log[e.delta['effective']-1])
        title = r.role(j,0,e.id)
        who = relatives[j].capitalize()
        if proof.kind == 'graduation':
            teacher = person(e.b,proof)
            if e.b == i and j in marriages:
                teacher = ('жена, ' if x.female else 'муж, ') + teacher
            method = 'Учительница' if w.p[e.b].female else 'Учитель'
            reason = f'{method} — {teacher}'
            if e.why == 'better':
                reason += '. Цель — больший заработок'
            elif e.why == 'injury':
                reason += '. Причина — увечье'
            elif e.why == 'local':
                reason += '. Два года были трудности с заработком'
            elif e.why == 'study' and e.b != i:
                reason += ', подруга' if w.p[e.b].female else ', друг'
            add(e,f'{who}, {prior}, сменила профессию. Теперь {title}. {reason}' if w.p[j].female
                else f'{who}, {prior}, сменил профессию. Теперь {title}. {reason}',
                source(w,proof,'training'),proof)
        else:
            why = {'oath':oath_text(proof), 'pact':'сделка и учёба у дьявола',
                   'return':'возвращение к прежнему делу', 'dubbing':'посвящение правителем',
                   'beast':'победа над чудовищем', 'forgot':'утрата памяти о ремесле',
                   'remember':'восстановление памяти о ремесле'}.get(e.why,'причина неизвестна')
            if proof.kind == 'bind_body':
                why = f"из могилы {'подняла' if w.p[j].female else 'поднял'} {person(proof.b,proof,'a')}"
            add(e,f'{who}, {prior}, теперь {title}. Причина перемены — {why}',proof,source(w,proof,'pact'))

    def widowhood(n, mate):
        e = w.log[n]
        partner = w.p[mate]
        name = person(mate, e)
        if e.kind == 'sealed_inside':
            action = 'запечатала' if partner.female else 'запечатал'
            detail = f"{name} {action} врата изнутри и {'погибла' if partner.female else 'погиб'}"
        elif e.kind == 'kill':
            detail = f"{person(e.a,e)} {'убила' if w.p[e.a].female else 'убил'} {person(mate,e,'a')}"
        else:
            reason = {'age':' от старости', 'plague':' от чумы', 'hunger':' от голода'}.get(e.why,'')
            detail = f"{name} {'умерла' if partner.female else 'умер'}{reason}"
        add(e, f"{verb('Овдовел')}. {detail[0].upper() + detail[1:]}")

    def profession(e):
        proof = source(w, e, 'cause')
        title = r.role(i, 0, e.id)
        reason = e.why
        if proof and proof.kind == 'graduation':
            lesson = source(w, proof, 'training')
            teacher = 'Учительница' if w.p[lesson.b].female else 'Учитель'
            relation = ''
            if lesson.b in x.parents:
                relation = 'мать, ' if w.p[lesson.b].female else 'отец, '
            years_old = (lesson.day - birth.day)//YEAR
            intent = {'better':' ради большего заработка', 'injury':' из-за увечья',
                      'study':' у друга', 'rebuild':' после утраты ремесла'}.get(reason, '')
            if reason == 'study' and w.p[lesson.b].female:
                intent = ' у подруги'
            if marriages.get(lesson.b, x.death) < lesson.id:
                relation = 'жена, ' if w.p[lesson.b].female else 'муж, '
                if reason == 'study':
                    intent = ''
            obstacle = None
            if reason == 'local':
                obstacle = source(w, lesson, 'cause')
                intent = ' после двух лет трудностей с заработком'
                if obstacle and obstacle.kind == 'no_trip' and obstacle.delta.get('reason') == 'supplies':
                    intent += '. На поездку к прежней работе не хватило денег'
                elif obstacle and obstacle.kind in ('work','hire') and obstacle.delta.get('batches') == 0:
                    intent += '. За смену не удалось ничего продать'
            action = 'учиться' if reason == 'first' else 'переучиваться'
            if reason == 'local':
                action = 'осваивать местное ремесло'
            detail = (f"В {years(years_old)} {verb('начал')} {action}{intent}. "
                      f"{teacher} — {relation}{person(lesson.b, lesson)}")
            if lesson.delta.get('fee'):
                detail += f". За учёбу {verb('заплатил').lower()} {coins(lesson.delta['fee'])}"
            add(e, f'Профессия — {title}. {detail}', lesson, proof, obstacle)
        elif reason == 'dubbing':
            lord = 'правительница' if w.p[proof.a].female else 'правитель'
            action = 'посвятила' if w.p[proof.a].female else 'посвятил'
            add(e, f'В рыцари {action} {lord} {r.names[proof.a]}', proof, source(w, proof, 'deed'))
        else:
            why = {'oath':oath_text(proof), 'pact':'обучение у дьявола после сделки',
                   'forgot':'утрата памяти о ремесле', 'remember':'возвращение утраченного умения',
                   'beast':'победа над чудовищем',
                   'return':{'mage':'применение заклинания', 'thief':'кража',
                             'necromancer':'поднятие мёртвого'}.get(e.delta['new'])}
            cause = why.get(reason) or 'причина неизвестна'
            add(e, f'Теперь {title}. Причина перемены — {cause}', proof)

    def ending(e):
        if e.kind == 'kill':
            v = 'убила' if w.p[e.a].female else 'убил'
            text = f"{'Её' if x.female else 'Его'} {v} {person(e.a, e)}"
            decision = source(w, e, 'decision')
            if e.why == 'avenge':
                text += revenge_text(w, e, decision, person)
            elif e.why == 'ambush':
                text += ' в засаде'
            add(e, text, decision)
        elif e.kind == 'sealed_inside':
            add(e, verb('Запечатал')+' врата изнутри и '+verb('погиб','погибла'))
        else:
            reason = {'age':'от старости', 'plague':'от чумы', 'hunger':'от голода','graft':'при пересадке органа'}.get(e.why)
            add(e, verb('Умер', 'Умерла')+' '+(reason or 'по неизвестной причине'))

    add(birth, f"{verb('Родился','Родилась')} ({w.d.PLACES[birth.loc]}). "
               f"Мать — {person(birth.a, birth)}, отец — {person(birth.b, birth)}")
    for e in w.log[birth.id+1:death.id]:
        k, a, b, c, d = e.kind, e.a, e.b, e.c, e.delta
        if k in ('magic_work','magic_shift','magic_forge','magic_rescue'):
            pay = sum(v.get('paid',0) for v in d['team'] if v['owner'] == i)
            if pay:
                group(('orders',), e, pay)
        if (i not in (a,b,c) and d.get('free') != i and d.get('prisoner') != i
                and not (k == 'profession' and a in relatives)):
            continue
        if k == 'born' and i in (a, b):
            other = b if a == i else a
            group(('children', other, c in unwed), e)
        elif k == 'marry' and i in (a, b):
            mate = b if a == i else a
            relatives[mate] = 'жена' if w.p[mate].female else 'муж'
            text = f"{'Жена' if w.p[mate].female else 'Муж'} — {person(mate, e)}"
            origin, earlier = source(w,e,'origin'), source(w,e,'retry')
            if earlier and earlier.kind == 'deny' and earlier.delta.get('request')=='marry':
                text += '. На этот раз ' + ('предложение приняли' if a==i else verb('принял')+' предложение')
            if origin and origin.delta.get('calculation'):
                text += '. Сватовство было по расчёту'
            add(e, text, origin, earlier)
            n = w.p[mate].death
            if e.id < n < death.id:
                widowhood(n, mate)
        elif k == 'spellbound' and a == i:
            add(e, f"После любовного зелья {verb('влюбился','влюбилась')} в {person(b,e,'a')}",
                source(w,e,'cause'))
        elif k == 'profession' and a == i:
            profession(e)
        elif k == 'profession' and a in relatives and e.id < last_seen.get(a,0):
            family_change(e)
        elif k == 'profession' and b == i:
            group(('pupils', d['new'], a in x.children), e)
        elif k == 'no_trip' and a == i and e.why in ('work','shift') and d['reason'] == 'supplies':
            group(('stranded',w.job_at(x,e.id)), e)
        elif k in ('work', 'hire') and a == i and d.get('gain'):
            group(('trade', d['activity'], w.job_at(x, e.id)), e, d['gain'])
        elif k in ('work', 'hire') and a == i and d.get('batches') == 0:
            group(('unsold', d['activity']), e)
        elif k == 'sale' and a == i:
            product = w.d.MATERIALS.get(d['material']) or w.d.PRODUCTS.get(d['material'],'товар')
            add(e, f"{verb('Продал')} {product} за {coins(d['price'])}")
        elif k == 'plot_rent' and a == i:
            group(('rent',), e, d['net'])
        elif k == 'crown_income' and a == i:
            group(('stipend',), e, d['amount'])
        elif k == 'inherit' and a == i:
            add(e, f"{verb('Унаследовал')} {coins(d['coins'])} от {person(b, e, 'g')}")
        elif k == 'land' and a == i:
            add(e, f"{verb('Купил')} землю за {coins(d['spent'])} ({w.d.PLACES[e.loc]})")
        elif k == 'plot_inherit' and a == i:
            group(('plots', b, e.loc), e)
        elif k == 'heirloom' and b == i:
            add(e, f"{verb('Унаследовал')} реликвию «{d['artifact']}» от {person(a,e,'g')}")
        elif k == 'serve' and a == i:
            ruler = 'правительница' if w.p[b].female else 'правитель'
            age = (e.t-w.p[b].born)//4
            arrival = source(w,e,'arrival')
            travel = f"Место службы — {w.d.PLACES[e.loc]}. " if arrival and arrival.why=='serve' else ''
            add(e, f"{verb('Присягнул')} на службу. {travel}На престоле — {person(b,e)} "
                   f"({ruler}, {years(age)})", source(w,e,'title'),arrival)
        elif k == 'crown' and i in (a,b):
            verb1 = verb('Занял') if a == i else verb('Потерял')
            add(e, f"{verb1} престол ({w.d.LANDS[d['realm']]})")
        elif k == 'move' and a == i:
            arrival, motive = source(w,e,'arrival'), source(w,e,'motive')
            trip = w.log[arrival.delta['journey']] if arrival and arrival.delta.get('journey') else None
            why = ' из-за голода' if motive and motive.kind=='hunger' else ''
            route = f"{w.d.PLACES[trip.loc]} → " if trip else ''
            add(e, f"{verb('Переехал')}{why}. {route}{w.d.PLACES[d['dest']]}",motive,trip,arrival)
        elif k == 'rob' and a == i and d.get('stolen'):
            add(e, f"{verb('Отнял')} {coins(d['stolen'])} у {person(b,e,'g')}")
        elif k == 'refund' and b == i:
            add(e, f"{verb('Вернул')} {coins(d['coins'])} после поражения в схватке")
        elif k == 'poaching' and a == i:
            group(('fine',), e, d['paid'])
        elif k == 'kill' and a == i:
            add(e, f"{verb('Убил')} {person(b,e,'a')}")
        elif k == 'bind_body' and a == i:
            add(e, f"{verb('Поднял')} из могилы {person(b,e,'a')}")
        elif k == 'magic_forge' and c == i:
            for v in d['team']:
                if v['kind'] != 'dead' or not v['powers'].get('forging'):
                    continue
                z = v['worker']
                why = ' для службы' if d.get('purpose') == 'service' else ''
                detail = f"Меч{why} {'выковала' if w.p[z].female else 'выковал'} "
                detail += f"{person(z,e)}. Из могилы {'её' if w.p[z].female else 'его'} "
                detail += f"{'подняла' if w.p[v['owner']].female else 'поднял'} {person(v['owner'],e)}"
                add(e, detail, w.log[v['source']], source(w,e,'need'))
        elif k == 'village_plea' and a == i:
            petition = source(w,e,'petition')
            verdict = next((v for v in w.log[e.id+1:death.id] if v.refs.get(e.id)=='opposition'
                            and v.kind in ('keep_bound','rest_granted')), None)
            text = f"{verb('Попросил')} оставить на службе {person(b,e,'a')}. "
            if c in w.p[b].children:
                text += ('Её' if w.p[b].female else 'Его') + (' дочь, ' if w.p[c].female else ' сын, ')
                text += person(c,e) + ', '
            else:
                other = person(c,e)
                text += other[0].upper() + other[1:] + ' '
            text += ('просила' if w.p[c].female else 'просил') + ' дать покой мёртвому'
            if verdict:
                text += '. Мертвеца отпустили' if verdict.kind == 'rest_granted' else '. Мертвеца оставили на службе'
            add(e, text, petition, verdict)
        elif k == 'organ_graft' and a == i and 'outcome' in d:
            from packs.fantasy.things.anatomy import GIFTS
            gift = GIFTS[d['species']]
            doctor = 'Дьявол' if d['surgeon']=='devil' else person(b,e)
            text = f"{doctor} {'пересадила' if w.p[b].female else 'пересадил'} {gift.name}"
            if d['outcome'] in ('gift','partial'):
                text += '. '+verb('Получил')+' '+gift.effect
            add(e, text, source(w,e,'consent'))
        elif k == 'disfigured' and a == i:
            add(e, 'После пересадки '+d['sign']+'. Люди стали сторониться', source(w,e,'graft'))
        elif k == 'form_change' and a == i and d.get('wild'):
            from packs.fantasy.things.forms import SHAPES
            add(e, verb('Стал')+' '+SHAPES[e.why].title, source(w,e,'change'))
        elif k == 'hex' and a == i:
            curse = CURSES.get(d.get('trouble'))
            add(e, f'Проклятие «{curse.title}». {curse.effect[0].upper()+curse.effect[1:]}' if curse
                else 'На человека наложили проклятие')
        elif k == 'cleanse' and a == i:
            proof = next((w.log[n] for n in e.refs if w.log[n].delta.get('feat')=='cleanse'), None)
            scope = ' при очищении всего края' if proof else ''
            work, practice = source(w,e,'work'), source(w,e,'practice')
            if work:
                team = [person(v['owner'],work) + (f" («{v['name']}»)" if v['name'] and not w.p[v['owner']].beast else '')
                        for v in work.delta['team']]
                scope = 'сняли' if len(team)>1 else ('сняла' if w.p[b].female else 'снял')
                add(e, f"Проклятие {scope} " + ' и '.join(team),work)
            else:
                if practice and practice.why == 'medicine':
                    scope += '. Применила врачебное мастерство' if w.p[b].female else '. Применил врачебное мастерство'
                if d.get('paid'):
                    scope += f". Плата за лечение — {coins(d['paid']).replace('монету','монета')}"
                add(e, f"Проклятие {'сняла' if w.p[b].female else 'снял'} {person(b, e)}{scope}", proof,practice)
        elif k == 'cleanse' and b == i:
            work = source(w,e,'work')
            if work and work.delta.get('team'):
                aids = ['«'+v['name']+'»' if not w.p[v['owner']].beast and v['name']
                        else person(v['owner'],work) for v in work.delta['team']
                        if v['name'] or v['owner'] != i]
                text = f"{verb('Снял')} проклятие с {person(a,e,'g')}"
                if aids:
                    text += ('. Помогли ' if len(aids)>1 else '. Помощь — ') + ' и '.join(aids)
                add(e, text, work)
            else:
                group(('cures',), e, d.get('paid',0))
        elif k == 'soul_taken' and b == i:
            add(e, f"Душу {'забрала' if w.p[a].female else 'забрал'} {person(a,e)}")
        elif k == 'soul_return' and b == i:
            add(e, f"Душу {'вернула' if w.p[a].female else 'вернул'} {person(a,e)}")
        elif k == 'soul_return' and a == i and d.get('feat') == 'underworld':
            add(e, f"{verb('Вернул')} из мира мёртвых душу {person(b,e,'g')}")
        elif k in ('maim','restore') and a == i and d.get('loss') in LOSSES:
            context = {'work':' на работе', 'magic':' из-за магии'}.get(d.get('origin_type'),'')
            change = verb('Потерял') if k == 'maim' else verb('Восстановил')
            add(e, f"{change} {LOSSES[d['loss']].price}{context}")
        elif k == 'epic_win' and a == i and d.get('feat') in FEATS:
            result = source(w, e, 'result')
            if d['feat'] != 'underworld' and not (result and result.kind == 'kill' and result.a == i):
                trial = source(w,result,'result') if result else None
                detail = ''
                if trial and trial.kind=='ash_trial' and trial.affected:
                    detail = '. В испытании участвовали также ' + ', '.join(person(j,trial) for j in trial.affected)
                    if len(trial.affected)==1:
                        detail = f". В испытании также {'участвовала' if w.p[trial.affected[0]].female else 'участвовал'} {person(trial.affected[0],trial)}"
                add(e, f"Удалось {FEATS[d['feat']]}{detail}",trial,result)
        elif k == 'obey' and i in (a,b):
            mate = b if a == i else a
            parent = 'мать' if w.p[c].female else 'отец'
            if c in w.p[mate].parents:
                parent += ' невесты' if w.p[mate].female else ' жениха'
            else:
                parent += ' невесты' if x.female else ' жениха'
            add(e, f"{'Невеста' if w.p[mate].female else 'Жених'} — {person(mate,e)}. "
                   f"{parent.capitalize()}, {person(c,e)}, {'воспротивилась' if w.p[c].female else 'воспротивился'} браку. "
                   "Свадьба не состоялась", source(w,e,'cause'))

    for key, records in groups.items():
        events, amounts = zip(*records)
        total, count = sum(amounts), len(events)
        e, kind = events[0], key[0]
        if kind == 'trade':
            text = f"{key[1].capitalize()}. {verb('Получил')} {coins(total)}"
        elif kind == 'orders':
            text = f"За участие в магических работах {verb('получил')} {coins(total)}"
        elif kind == 'stranded':
            text = f"Не хватило денег на дорогу до работы. Сорвано поездок — {count}"
            if not any(k[0] in ('trade','orders') for k in groups):
                text += '. Выручки за рабочие смены не было'
        elif kind == 'unsold':
            text = f"{key[1].capitalize()}. Число смен без выручки — {count}"
        elif kind == 'plots':
            plots = 'земельный участок' if count == 1 else f'несколько участков ({count})'
            text = f"{verb('Унаследовал')} {plots} от {person(e.b, e, 'g')} ({w.d.PLACES[e.loc]})"
        elif kind == 'rent':
            text = f"Доход с земли после налога — {coins(total).replace('монету', 'монета')}"
        elif kind == 'stipend':
            text = f"Из казны за время правления {verb('получил')} {coins(total)}"
        elif kind == 'fine':
            text = f"За браконьерство {verb('заплатил')} {coins(total)}"
        elif kind == 'pupils':
            family = sum(v.a in x.children for v in events)
            if count == 1:
                relation = ('дочь' if w.p[e.a].female else 'сын') if family else ('ученица' if w.p[e.a].female else 'ученик')
                text = f"{verb('Обучил')} своему делу. {relation.capitalize()} — {person(e.a,e)}"
            elif family == count:
                text = f"{verb('Обучил')} своему делу собственных детей. Их имена — " + ', '.join(r.names[v.a] for v in events)
            else:
                text = f"{verb('Обучил')} своему делу. Выпускников за это время — {count}"
                if family:
                    text += f', из них собственных детей — {family}'
        elif kind == 'children':
            children = ['дочь ' + r.names[v.c] if w.p[v.c].female else 'сын ' + r.names[v.c] for v in events]
            text = ('Родились ' if count > 1 else ('Родилась ' if w.p[e.c].female else 'Родился ')) + ', '.join(children)
            if key[2]:
                parent = 'Отец' if x.female else 'Мать'
                text += f" вне брака. {parent} — {person(key[1],e)}"
                add(e, text, *(unwed[v.c] for v in events), series=events)
                continue
        elif kind == 'cures':
            times = 'раза' if count%10 in (2,3,4) and count%100 not in (12,13,14) else 'раз'
            text = f"{verb('Снял')} проклятие с {person(e.a,e,'g')}" if count == 1 else f"{verb('Снял')} проклятия {count} {times}"
            if total:
                text += f" и {verb('получил')} {coins(total)}"
        add(e, text, series=events)

    milestones(r,birth,marriages,person,verb,add)
    ending(death)
    title = f"## {number}. {r.names[i]} · {birth.day//YEAR+1}–{death.day//YEAR+1} гг."
    lines, refs = [title, ''], []
    for n, m, text, label in sorted(rows):
        first, last = w.log[n].day, w.log[m].day
        dates = period(first//YEAR+1, last//YEAR+1)
        age1, age2 = (first-birth.day)//YEAR, (last-birth.day)//YEAR
        age = years(age2) if age1 == age2 else f'{age1}–{years(age2)}'
        lines.append(f"- **{'Год' if first//YEAR==last//YEAR else 'Годы'} {dates} · {age}** — {text}.")
        refs.append(label)
    lines.extend(['','ID событий по строкам — ' + ' / '.join(refs) + '.'])
    return '\n'.join(lines)


def biographies(w):
    births = sample(w)
    r = Reader(w)
    blocks = [life(r, e, n) for n, e in enumerate(births, 1)]
    if len(births) < 5:
        blocks.insert(0, f'Полных жизней в журнале меньше пяти. Показаны все ({len(births)}).')
    return '\n\n'.join(blocks)
