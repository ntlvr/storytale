"""Перевод отдельных записей мира в факты для modules.endings.

Слова берём из полей операции. В частности, why у kill сообщает, *в какой*
схватке погиб человек. Это не доказательство умысла победителя. У предмета
различаем переход из рук в руки и решение, ради которого его взяли.
"""
from modules.endings import Fact
from ...data.troubles_data import CURSES, LOSSES
from ...data.dictionary import ITEMS


# Действия на всё село из things/things.py, PLACE и deeds43. Формулируем
# возможности свойства отдельно от засвидетельствованной раны или изгнания.
AURA = dict(cold='холод сковывает землю', warm='жара сушит землю',
            light='даже ночью в домах светло', noise='грохот мешает спать',
            sleep='сон клонит к земле и среди дня', poison='воздух становится ядовитым',
            force='сил прибавляется и у пахарей, и у драчунов',
            flight='ветер может унести человека из дому', blood='пахнет кровью',
            gold='блеск золота отвлекает от работы', mirror='чары отражают удары',
            lure='людей против воли тянет к источнику чар', fear='жители не знают покоя от страха',
            veil='село трудно найти даже на знакомой дороге', truth='тайное становится явным',
            forget='люди забывают знакомых', ward='из села трудно выйти',
            heal='раны затягиваются', nourish='на столах появляется еда',
            rot='запасы гниют', sharp='даже воздух может порезать',
            sticky='путники вязнут на месте')

WANTS = dict(envy='из зависти', fear='из страха', revenge='ради мести',
             love='ради любимого человека', greed='из жадности', glory='ради славы')


def object_name(label):
    # В названиях реликвий изменяется только первое слово.
    head, sep, tail = label.partition(' ')
    if head.endswith('а'):
        head = head[:-1]+'у'
    elif head.endswith('я'):
        head = head[:-1]+'ю'
    return head+sep+tail


def read(e, ctx):
    k, q, a, b, c, d = e.kind, e.why, e.a, e.b, e.c, e.delta
    n, v = ctx.n, ctx.v
    if k == 'vow':
        goal = dict(explore='отыскать сокровище в руинах', grain='раздобыть хлеб',
                    rich='разбогатеть', hunt=f'выследить {n(b,"a")}',
                    avenge=f'отомстить за смерть {n(c,"g")}',
                    save=f'освободить {n(c,"a")}', revolt=f'свергнуть {n(b,"a")}',
                    family=f'сыграть свадьбу с {n(b,"i")}').get(q)
        if goal:
            return Fact(f'{n(a)} {v(a,"поклялся","поклялась")} {goal}.', q, a, q,
                        target=b, ward=c, opposes=('ruler',) if q == 'revolt' else ())
    if k == 'bounty':
        return Fact(f'{n(a)} {v(a,"объявил","объявила")} награду за голову {n(b,"g")}.',
                    'hunt', a, 'danger', 'bounty', target=b)
    if k == 'attack':
        method = d.get('method')
        from .beasts import FIRE, FROST
        rule = {'fire': FIRE, 'ice': FROST}
        how = {'fire':'огнём', 'ice':'льдом'}.get(method)
        goal = dict(rob='ограбить', hunt='убить', save='одолеть', revolt='свергнуть',
                    avenge='покарать', escape='одолеть', recover='победить').get(q)
        if how:
            line = f'{n(a)} {v(a,"ударил","ударила")} {n(b,"a")} {how}.'
        elif goal:
            line = f'{n(a)} {v(a,"вступил","вступила")} в бой, чтобы {goal} {n(b,"a")}.'
        else:
            line = f'{n(a)} {v(a,"напал","напала")} на {n(b,"a")}.'
        if q == 'hunt' and any(ctx.log[j].delta.get('loss')=='fear'
                               for j,r in e.refs.items() if r=='motive'):
            line = f'{n(a)} без страха {v(a,"напал","напала")} на {n(b,"a")}.'
        return Fact(line, 'battle', a, q if goal else '', 'attack', target=b,
                    rule=rule.get(method, ''), opposes={'revolt':('ruler',),'hunt':('monster',)}.get(q,()))
    if k == 'kill':
        return Fact(f'{n(a)} {v(a,"убил","убила")} {n(b,"a")}.', 'death', a,
                    losses=((b,'life'),), target=b, severity=3)
    if k == 'natural':
        reason = dict(age='от старости', plague='от чумы', hunger='от голода').get(q,'')
        return Fact(f'{n(a)} {v(a,"умер","умерла")} {reason}.'.replace(' .','.'),
                    'death', a, losses=((a,'life'),), severity=3)
    if k == 'wound' or k == 'place_harm':
        who = d.get('injured', a)
        return Fact(f'{n(who)} {v(who,"получил","получила")} рану.',
                    'injury', who, losses=((who,'health'),), severity=1)
    if k == 'maim' and d.get('loss') in LOSSES:
        if d['loss'] in ('memory','craft','child_years','estrangement'):
            return
        return Fact(f'{n(a)} {v(a,"потерял","потеряла")} {LOSSES[d["loss"]].price}.',
                    'injury', a, losses=((a, d['loss']),), severity=3)
    if k == 'capture':
        return Fact(f'{n(a)} {v(a,"взял","взяла")} {n(b,"a")} в плен.',
                    'capture', a, losses=((b,'freedom'),), target=b, severity=2)
    if k == 'free':
        return Fact(f'{n(a)} {v(a,"вышел","вышла")} на свободу.',
                    'release', a, gains=((a,'freedom'),), severity=2)
    if k == 'crown' and b and q == 'victory':
        return Fact(f'{n(a)} {v(a,"занял","заняла")} трон {n(b,"g")}.',
                    'rule', a, gains=((a,'power'),), losses=((b,'power'),),
                    becomes=('ruler',), target=b, severity=2)
    if k == 'sacrifice':
        return Fact(f'{n(b)} {v(b,"заслонил","заслонила")} {n(a,"a")} собой.',
                    'shield', b, 'protect', 'shield', ward=a, target=a)
    if k == 'shelter':
        return Fact(f'{n(b)} {v(b,"спас","спасла")} {n(a,"a")} от смерти.',
                    'rescue', b, gains=((a,'life'),), target=a, severity=3)
    if k == 'hunger':
        return Fact('В селе начался голод.', 'famine', ('place',e.loc), 'hunger',
                    losses=((('place',e.loc),'food'),), severity=2)
    if k == 'vault_open':
        return Fact(f'{n(a)} {v(a,"открыл","открыла")} сокровищницу и {v(a,"нашёл","нашла")} реликвию «{d["artifact"]}».',
                    'treasure', a, 'explore', 'open', gains=((a,'treasure'),))
    if k == 'gate_open':
        return Fact('Из подземелья открылся путь в ад.', 'portal', a,
                    rule='Вскрытая сокровищница может выпустить силы ада.')
    if k == 'cursed_land':
        return Fact(f'На землю легло проклятие, и оно коснулось {n(a,"g")}.',
                    'blight', a, 'curse', losses=((('place',e.loc),'safety'),))
    if k == 'hex' and d.get('trouble') in CURSES:
        harm = CURSES[d['trouble']]
        return Fact(f'На {n(a,"a")} легло заклятие «{harm.title}».', 'curse', a,
                    losses=((a,'health'),), rule=harm.effect.capitalize()+'.', severity=2)
    if k == 'harm_effect' and q == 'burn':
        return Fact(f'У {n(a,"g")} сгорела половина сбережений.', 'burn', a,
                    losses=((a,'money'),), severity=2)
    if k == 'harm_choice' and q == 'reject' and b:
        return Fact(f'{n(b)} теперь боится {n(a,"g")}.', 'fear', b, target=a,
                    losses=((a,'love'),), severity=2)
    if k == 'burden_choice' and q in ('use','cure','endure','hide'):
        step = dict(use='обратить беду себе на пользу', cure='искать исцеления',
                    endure='терпеть', hide='скрыть свою беду')[q]
        return Fact(f'{n(a)} {v(a,"решил","решила")} {step}.', 'affliction', a, 'affliction', q,
                    requires=tuple(j for j,r in e.refs.items() if r=='burden'))
    if k == 'cleanse' and q == 'hex':
        source = next((ctx.log[j] for j in e.refs if j and ctx.log[j].kind=='hex'), None)
        if source:
            return Fact(f'Чары над {n(source.a,"i")} рассеялись.', 'cure', source.a,
                        gains=((source.a,'health'),), severity=2)
    if k == 'seek_property' and q in WANTS and d.get('plan') in ('take','hide','bury','plant','destroy','stop'):
        goal = dict(take='заполучить', hide='спрятать', bury='закопать', plant='подбросить',
                    destroy='уничтожить', stop='обратить против врага')[d['plan']]
        return Fact(f'{WANTS[q].capitalize()} {n(a)} {v(a,"решил","решила")} {goal} волшебную вещь.',
                    'plan', a, q, target=c)
    if k == 'item_change' and d.get('kind40') in ('wonder','item') and a and b:
        # Вещь сохраняет carrier при всех сменах хозяина. Для проверки
        # отмены приобретения хранится её собственный ключ, а не просто «вещь».
        a, b = d['previous'], d['owner']
        key = d.get('key')
        label = ITEMS[key][1] if key in ITEMS else object_name(key)
        thing = ('item',d['carrier'])
        owner = ((a,thing),)
        if q == 'plant':
            return Fact(f'{n(a)} {v(a,"подбросил","подбросила")} {n(b,"d")} {label}.',
                        'plant', a, action='plant', target=b, losses=owner)
        if q in ('seize','sell','steal','give'):
            verb = dict(seize=('отобрал','отобрала'), sell=('купил','купила'),
                        steal=('украл','украла'), give=('получил в дар','получила в дар'))[q]
            prep = 'от' if q == 'give' else 'у'
            return Fact(f'{n(b)} {v(b,*verb)} {prep} {n(a,"g")} {label}.',
                        'possession', b, action=('buy' if q=='sell' else q) if q!='give' else '', target=a,
                        gains=((b,thing),), losses=((a,thing),), severity=1)
    if k == 'place_state' and q in AURA:
        return Fact(f'Там, где живёт {n(a)}, {AURA[q]}.', q, ('place',e.loc),
                    rule='Чары действуют на всех соседей.', target=a)
    if k == 'assembly' and d.get('step')=='demand':
        return Fact(f'{n(a)} и соседи потребовали, чтобы {n(b)} {v(b,"избавился","избавилась")} от источника чар.',
                    'protest', a, 'danger', 'demand', target=b)
    if k == 'brawl42':
        word = v(a,'победил','победила') if q=='won' else v(a,'проиграл','проиграла')
        return Fact(f'В драке с {n(b,"i")} {n(a)} {word}.', 'brawl', a, target=b)
    if k == 'yield42':
        return Fact(f'{n(a)} {v(a,"уступил","уступила")} соседям.', 'yield', a, 'pressure', 'yield')
    if k == 'banish42' and q!='protected':
        return Fact(f'Соседи выгнали {n(b,"a")} из села.', 'banish', a,
                    target=b, losses=((b,'home'),), severity=2)
