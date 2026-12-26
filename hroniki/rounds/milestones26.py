"""Факты для полных жизней. Никаких изменений симуляции или отбора историй."""
from collections import Counter, defaultdict

from packs.fantasy.telling.guild_reader import coins
from packs.fantasy.base.lives import VIOLENT
from packs.fantasy.telling.russian import form as decline

WISH = dict(rich='купить землю', learn='найти наставника', serve='поступить на службу',
            glory='прославиться в поединке', family='вступить в брак',
            relic='раздобыть волшебную вещь', rule='занять престол')
# Та же цель могла исполниться по другому поводу. Например, на предложение
# руки и сердца ответили отказом, а позже человек вступил в другой брак.
SUCCESS = dict(land='rich', study='learn', graduation='learn', serve='serve',
               fame='glory', marry='family', trade='relic', take='relic', crown='rule',
               relic_pass='relic', **{'pass':'relic'})
HAZARD = dict(cell='плена', death='гибели', defeat='поражения', creature='чудовища')


def ref(w, e, label):
    return next((w.log[n] for n, role in e.refs.items() if role == label), None)


def oath_text(oath):
    return ('клятва щадить людей и не подчинять мёртвых'
            if oath and oath.delta.get('forbid_binding') else 'клятва щадить людей')


def milestones(r, birth, marriages, person, verb, add):
    w, i = r.w, birth.c
    x = w.p[i]
    death = w.log[x.death]
    kin = {}
    for parent in x.parents:
        for j in w.p[parent].children:
            if j != i:
                kin[j] = 'сестра' if w.p[j].female else 'брат'
        kin[parent] = 'мать' if w.p[parent].female else 'отец'
    for j in x.children:
        kin[j] = 'дочь' if w.p[j].female else 'сын'

    def relation(j, e):
        if marriages.get(j, x.death) <= e.id:
            return 'жена' if w.p[j].female else 'муж'
        return kin.get(j)

    def name(j, e):
        if j == i:
            return r.names[i]
        if w.p[j].beast:
            return f'{person(j, e)} {r.names[j]}'
        link = relation(j, e)
        if link:
            return ('её ' if x.female else 'его ') + link + ', ' + person(j,e) + ','
        return person(j, e)

    def cap(s):
        return s[0].upper() + s[1:]

    def v(j, word, feminine=''):
        return (feminine or word+'а') if w.p[j].female else word

    # Даты берутся только у самих вех. Более ранние основания и более
    # поздние подтверждения идут под текстом и не сдвигают возраст.
    groups = defaultdict(list)
    def note(e, text, *proof):
        groups[e.kind,text].append((e,text,proof))

    wins, fears, rejected, ghosts = defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(list)
    fulfilled = {}
    rescues = {}
    for e in w.log[birth.id+1:death.id]:
        a, b, d, k = e.a, e.b, e.delta, e.kind
        if k in SUCCESS and (a==i or k=='marry' and b==i):
            fulfilled[SUCCESS[k]] = e.id
        if k == 'win':
            # Удар помощника определяет, за чью сторону он бился.
            target = next((h['target'] for h in d.get('hits',()) if h['actor']==i),None)
            if i in (a,b):
                target = b if a==i else a
            if target in (a,b):
                role = 'lead' if i in (a,b) else 'aid'
                wins[role,target,person(target,e)].append((e,target==b))
        elif k == 'field_battle':
            for owner, team in zip((d['attacker'],d['defender']),d['rolls']):
                if i==owner or i in team:
                    result = 'победило' if a==owner else 'проиграло'
                    action = verb('Участвовал') if i in team else 'Его войско' if not x.female else 'Её войско'
                    place = w.d.PLACES[e.loc]
                    if i in team:
                        text = f"{action} в сражении. Место — {place}. Войско {person(owner,e,'g')} {result}"
                    else:
                        text = f"{action} {result} в сражении. Место — {place}"
                    note(e,text)
                    break
        elif k == 'risk' and a == i and b and e.why in VIOLENT | {'aid','join'}:
            if d['afraid'] and not d['accept']:
                ward = e.c if e.why=='save' else 0
                source = ref(w,e,'motive')
                form = source.why if source and source.kind=='form_take' else ''
                fears[b,d['fear'],bool(ward),form,person(b,e)].append((e,source))
        elif k in ('wound','spare','survive') and i in (a,b):
            if k=='wound':
                text = (f"{verb('Получил')} ранение от {person(b,e,'g')}" if a==i
                        else f"{verb('Ранил')} {person(a,e,'a')}")
            elif k=='spare':
                text = (f"{verb('Пощадил')} {person(b,e,'a')}" if a==i
                        else f"{'Её' if x.female else 'Его'} {v(a,'пощадил')} {person(a,e)}")
            else:
                text = (f"{verb('Пережил')} смертельный удар" if a==i
                        else f"{cap(person(a,e))} {v(a,'пережил')} смертельный удар")
            note(e,text,ref(w,e,'result'),ref(w,e,'blow'))
        elif d.get('prisoner'):
            j = d['prisoner']
            if j!=i and a!=i and not relation(j,e):
                continue
            stone = k=='peril' and e.why=='stone'
            if a==i:
                text = f"{verb('Взял')} в плен {person(j,e,'a')}"
            elif j==i:
                text = f"{verb('Попал')} в плен. "
                text += (f"{cap(name(a,e))} {v(a,'обратил')} {'её' if x.female else 'его'} в камень"
                         if stone else f"В плен {v(a,'взял')} {name(a,e).rstrip(',')}")
            else:
                who = relation(j,e).capitalize()
                pronoun = 'её' if w.p[j].female else 'его'
                text = f"{who}, {person(j,e)}, {v(j,'попал')} в плен. "
                if stone:
                    text += f"{cap(name(a,e))} {v(a,'обратил')} {pronoun} в камень"
                else:
                    text = f"{cap(name(a,e))} {v(a,'взял')} в плен "
                    text += {'мать':'мать','отец':'отца','сын':'сына','дочь':'дочь','жена':'жену',
                             'муж':'мужа','сестра':'сестру','брат':'брата'}[relation(j,e)]
                    text += ', ' + person(j,e,'a')
            note(e,text,ref(w,e,'result'),ref(w,e,'battle'))
        elif d.get('free') or k=='remembered_aid' and e.why=='stone':
            j = d.get('free') or b
            cell = ref(w,e,'cell') or ref(w,e,'identity')
            cause = ref(w,e,'cause')
            if cell:
                rescues[cell.id] = e
            saver = cause.a if k=='free' and e.why=='tribute' and cause else a
            if j!=i and saver!=i and not relation(j,e):
                continue
            victim = name(j,e)
            if k=='free' and e.why in ('vacant','defeat'):
                why = 'смерти' if e.why=='vacant' else 'поражения'
                text = f"{cap(victim)} {v(j,'вышел','вышла')} на свободу после {why} {person(b,e,'g')}"
            elif j==saver:
                text = f"{cap(victim)} {v(j,'вырвался','вырвалась')} из плена"
                if k=='bribe':
                    text = f"{cap(victim)} {v(j,'заплатил')} за свободу {coins(d['paid'])}"
            else:
                cause_stone = cell and cell.why=='stone'
                action = 'выкупил' if k in ('ransom','bargain') else 'снял' if cause_stone else 'освободил'
                what = (f"окаменение с {person(j,e,'g')}" if cause_stone else
                        f"{person(j,e,'a')} из плена")
                text = f"{cap(name(saver,e))} {v(saver,action)} {what}"
                if k in ('ransom','bargain'):
                    text += ' за ' + coins(d.get('price') or d.get('paid'))
                elif k=='remembered_aid':
                    text = f"{cap(name(saver,e))} {v(saver,'оплатил')} снятие окаменения с {person(j,e,'g')}. Лечение — {person(e.c,e)}"
            result = ref(w,e,'result')
            allies = [w.log[n] for n,role in result.refs.items()
                      if role=='support' and w.log[n].kind=='aid' and w.log[n].b==saver] if result else []
            if allies:
                text += '. Помощь в бою — ' + ' и '.join(person(h.a,h) for h in allies)
            note(e,text,cell,cause,result,ref(w,e,'dead'),ref(w,e,'defeat'),*allies)
        elif k=='pact' and (a==i or relation(a,e)):
            vow = ref(w,e,'vow')
            reason = ''
            if vow:
                if vow.why=='save' and vow.c:
                    reason = 'спасти ' + person(vow.c,e,'a')
                    if vow.c in w.p[a].children:
                        reason = 'спасти ' + ('дочь, ' if w.p[vow.c].female else 'сына, ') + person(vow.c,e,'a')
                    elif vow.c in w.p[a].parents:
                        reason = 'спасти ' + ('мать, ' if w.p[vow.c].female else 'отца, ') + person(vow.c,e,'a')
                elif vow.why in ('revolt','hunt') and vow.b:
                    reason = ('свергнуть ' if vow.why=='revolt' else 'одолеть ') + person(vow.b,e,'a')
                elif vow.why=='avenge' and vow.b:
                    reason = 'отомстить ' + person(vow.b,e,'d')
                    if vow.c and vow.c != a:
                        reason += ' за ' + person(vow.c,e,'a')
            actor = cap(name(a,e))+' ' if a!=i else ''
            text = f"{actor}{v(a,'заключил')} сделку с дьяволом"
            text += ', чтобы ' + reason if reason else '. Мотив неизвестен'
            text += '. Цена — ' + d.get('price_name','неизвестна')
            note(e,cap(text),vow,ref(w,vow,'cause') if vow else None)
        elif k=='oath_broken' and (a==i or relation(a,e)):
            why = dict(rescue='спасение из завала',mend='лечение раны',
                       feed='голод',farm='голод').get(e.why,'причина неизвестна')
            text = f"{cap(name(a,e))} {v(a,'нарушил')} клятву и {v(a,'лишился','лишилась')} сана паладина. Причина — {why}"
            if e.c:
                text += '. В опасности — ' + name(e.c,e).rstrip(',')
            note(e,text,*(w.log[n] for n in e.refs))
        elif k in ('recognition','recoil','old_enemy','old_help','reject_aid') and e.why=='ghost' and b==i and relation(a,e):
            ghosts[a,d['identity']].append(e)
        elif k=='deny' and d['request']=='marry' and i in (a,b):
            origin = ref(w,e,'origin')
            calculated = bool(origin and origin.delta.get('calculation'))
            potion = bool(origin and origin.kind=='spellbound')
            rejected[a==i,calculated,potion].append((e,origin))
        elif k=='runaway' and i in (a,b):
            if b==i:
                text = f"{cap(person(a,e))} {v(a,'отказался','отказалась')} от брака ради {person(e.c,e,'g')}"
            else:
                text = f"{verb('Отказался','Отказалась')} от брака с {person(b,e,'i')} ради {person(e.c,e,'g')}"
            note(e,text,ref(w,e,'cause'))

    for (role,foe,_), fights in wins.items():
        events = [e for e,won in fights]
        n = sum(won for e,won in fights)
        target = person(foe,events[0],'i')
        text = ('В составе отряда ' if role=='aid' else '') + verb('сражался','сражалась') + ' с ' + target
        outcome = verb('победил') if n else verb('проиграл')
        if len(fights)==1:
            text += ' и ' + outcome
        elif n in (0,len(events)) and len(events) in (2,3):
            text += '. ' + ('Оба' if len(events)==2 else 'Все три') + ' боя ' + (verb('выиграл') if n else outcome)
        else:
            text += f". Побед — {n}, поражений — {len(events)-n}"
        add(events[0],cap(text), series=events)
    for (foe, hazard, ward, form, _), risks in fears.items():
        e = risks[0][0]
        events = [item for item,src in risks]
        evidence = [src for _,src in risks if src]
        text = f"{verb('Побоялся','Побоялась')} {HAZARD.get(hazard,'исхода боя')} и не {verb('вступил')} в бой с {person(foe,e,'i')}"
        if form:
            stolen = {src.id:src.delta.get('stolen',0) for src in evidence if src.kind=='form_take'}
            creature = decline(w.d.BEASTS[form][0],'g') if form in w.d.BEASTS else 'чудовища'
            text = f"{cap(person(foe,e))} в облике {creature} {v(foe,'отнял')} у {decline(r.names[i],'g')} "
            text += f"{coins(sum(stolen.values()))} за несколько нападений" if len(stolen)>1 else coins(sum(stolen.values()))
            text += f". {r.names[i]} {verb('побоялся','побоялась')} {HAZARD.get(hazard,'исхода боя')}"
        if w.p[foe].beast:
            text += f" ({r.names[foe]})"
        if ward:
            wards = dict.fromkeys(person(item.c,item,'a') for item,_ in risks)
            text += '. Цель — спасти ' + ' и '.join(wards)
        if len(events)>1 or form:
            text += f". Отказов от боя — {len(events)}"
        late = [rescues[src.id] for item,src in risks if src and src.id in rescues and rescues[src.id].id<item.id]
        if late:
            text += '. ' + ('Решение принято' if len(events)==1 else 'Один из отказов записан') + ' после освобождения'
        add(e,text,*evidence,*late,series=events)
    for (ghost,identity), events in ghosts.items():
        origin = w.log[identity]
        desc = {'мать':'матери','отец':'отца','муж':'мужа','жена':'жены','сын':'сына','дочь':'дочери','брат':'брата','сестра':'сестры'}
        text = f"Призрак {desc[relation(ghost,events[0])]}, {person(ghost,origin,'g')}"
        if any(e.kind=='recognition' for e in events):
            text += ', узнал ' + person(i,events[0],'a')
        if any(e.kind=='recoil' for e in events):
            text += '. ' + verb('Испугался','Испугалась') + ' призрака'
        if any(e.kind=='reject_aid' for e in events):
            text += '. ' + verb('Отказался','Отказалась') + ' от помощи'
        for job,n in Counter(e.delta['job'] for e in events if e.kind=='old_help').items():
            act = dict(guard='защитил',feed='накормил',mend='вылечил',rescue='выручил').get(job,'помог')
            whom = ('ей' if x.female else 'ему') if act=='помог' else ('её' if x.female else 'его')
            count = {1:'',2:'дважды ',3:'трижды '}.get(n,'')
            text += f". Дух {count}{act} {whom}"
            if n>3:
                text += f'. Случаев помощи — {n}'
        text += f". Душу из мира мёртвых {v(origin.a,'вернул')} {name(origin.a,origin).rstrip(',')}"
        add(events[0],text,origin,*(ref(w,e,'evidence') for e in events),series=events)
    for (outgoing,calculated,potion), proposals in rejected.items():
        names = list(dict.fromkeys(person(e.b if outgoing else e.a,e,'d') for e,_ in proposals))
        text = (verb('Предложил') + ' брак ' + ' и '.join(names) + ', но ' + verb('получил') + ' отказ'
                if outgoing else verb('Отказал') + ' в браке ' + ' и '.join(names))
        if potion:
            text += '. Причина влюблённости — любовное зелье'
        if calculated:
            text += '. Сватовство было по расчёту'
        if len(proposals)>len(names):
            text += f'. Число отказов — {len(proposals)}'
        add(proposals[0][0],text,*(origin for _,origin in proposals),series=[e for e,o in proposals])

    # Не считать первое «нет» финалом мечты. Проверяем исполнение до смерти.
    denied = set()
    for g in x.goals:
        wish = w.log[g.start]
        if wish.kind!='wish' or g.key not in WISH or (g.end and not g.lost) or fulfilled.get(g.key,0)>wish.id:
            continue
        if g.key in denied:
            continue
        denied.add(g.key)
        add(wish,f"{verb('Мечтал')} {WISH[g.key]}. Мечта не сбылась",death)
    for items in groups.values():
        events = [e for e,text,proof in items]
        text = items[0][1]
        if len(items)>1:
            text += f'. Таких случаев — {len(items)}'
        add(events[0],text,*(p for e,txt,proof in items for p in proof),series=events)
