"""Чтение отдельных записей о чудовищах для поиска от конца.

read получает очередное событие журнала, а не готовую цепочку. Ни одно
правило здесь не ищет продолжения. Например, угроза не означает, что
плательщик уже расстался с деньгами. Намерение, выбор и результат в мире
разделены. rule ставим при действии необычного свойства, одного имени
чудовища для этого мало. Шкала severity общая для словарей поиска:
1 — мелкая потеря, 2 — серьёзная перемена, 3 — гибель.
"""
from engine.runtime import YEAR
from modules.endings import Fact


# Имена потребностей и способов их удовлетворить из people/ties.py.
# Зверь может хотеть одного, а увидеть подделку. В тексте берём gift.
WANTS = dict(meal='есть', fame='прославиться', quiet='побыть в тишине',
             company='побыть с кем-нибудь', music='услышать музыку',
             nest='свить гнездо', shelter='найти укрытие')
GIFTS = dict(meal='угощение', fame='славу', quiet='покой', company='своё общество',
             music='музыку', nest='гнездо', shelter='кров', bait='приманку',
             dummy='чучело', track='ложный след', rumour='слухи', echo='эхо')
PETRIFY = 'От взгляда чудовища человек превращается в камень.'
FIRE = 'Огненное дыхание чудовища может сжечь целое селение.'
FROST = 'Чудовище может сковать морозом целое селение.'
BOND = 'Чудовище помнит дары и может прийти на выручку знакомому.'
OATH = 'Верный слуга может и после смерти хранить присягу.'


def _peril(e, ctx):
    """В creatures/bestiary.py цель b иногда пуста, например у обоза.
    При укусе trigger указывает на запах крови, необязательно кровь жертвы.
    Чужую рану нельзя выдать за старую рану пострадавшего.
    """
    a, b, why, data = e.a, e.b, e.why, e.delta
    n = ctx.n
    place = ('place', e.loc)
    if why == 'freeze':
        return Fact(f'Из-за {n(a,"g")} земля в селе промёрзла.', 'frost', a,
                    motive='frost', losses=((place, 'warmth'),), rule=FROST, severity=2)
    if why == 'web':
        return Fact(f'{n(a)} {ctx.v(a,"затянул","затянула")} дорогу паутиной.',
                    'web', a, motive='passage')
    if why == 'hide':
        return Fact(f'{n(a)} {ctx.v(a,"скрыл","скрыла")} от путников дорогу.',
                    'maze', a, motive='passage', rule='Чары могут спрятать выход из леса.')
    if not b:
        return None
    if why == 'stone':
        return Fact(f'Под взглядом {n(a,"g")} {n(b)} {ctx.v(b,"окаменел","окаменела")}.',
                    'stone', a, 'captivity', losses=((b, 'freedom'), (b, 'form')),
                    rule=PETRIFY, target=b, severity=2)
    if why == 'bite':
        old = data.get('wounded')
        # Порог из Bestiary.feed — новая рана смертельна в течение четырёх
        # сезонов. Предыдущая рана записана отдельно от trigger.
        recent = bool(old and e.t - ctx.log[old].t < 4)
        adjective = ctx.v(b, 'раненого ', 'раненую ') if recent else ''
        rule = ('Укус упыря может добить того, чья рана ещё свежа.'
                if recent else 'Упырь чует пролитую кровь издалека.')
        return Fact(f'{n(a)} {ctx.v(a,"укусил","укусила")} {adjective}{n(b,"a")}.',
                    'bite', a, 'blood', losses=((b, 'health'),),
                    rule=rule, requires=(old,) if recent else (), target=b,
                    severity=2 if recent else 1)
    if why == 'sleep':
        return Fact(f'{n(b)} {ctx.v(b,"уснул","уснула")} в сетях {n(a,"g")}.',
                    'sleep', a, 'delay', losses=((b, 'time'),), target=b, severity=1,
                    rule='Паутина чудовища усыпляет путников.')
    if why == 'lost_path':
        return Fact(f'Из-за чар {n(a,"g")} {n(b)} {ctx.v(b,"сбился","сбилась")} с пути.',
                    'lost', a, 'delay', losses=((b, 'time'),), target=b, severity=1,
                    rule='Чары могут спрятать выход из леса.')
    if why == 'ambush':
        return Fact(f'{n(a)} {ctx.v(a,"подстерёг","подстерегла")} {n(b,"a")}.',
                    'ambush', a, 'ambush', target=b)
    if why in ('tribute', 'toll'):
        what = 'дань' if why == 'tribute' else 'плату за проход'
        return Fact(f'{n(a)} {ctx.v(a,"получил","получила")} от {n(b,"g")} {what}.',
                    'payment', a, gains=((a, 'money'),), losses=((b, 'money'),),
                    target=b, severity=1)
    if why == 'detour':
        return Fact(f'Из-за {n(a,"g")} путь {n(b,"g")} стал длиннее.',
                    'detour', a, target=b, losses=((b, 'time'),), severity=1)


# В threats.reply32 за пленника отвечает тюремщик. Его pay означает
# согласие отпустить узника. Этот выбор разбираем до общего словаря.
REPLIES = dict(fight='дать отпор', pay='заплатить', lie='солгать',
               use='защититься с помощью вещи', hide='спрятаться',
               sneak='прокрасться мимо', guide='позвать проводника',
               detour='идти в обход', help='попросить недостающее у близких',
               flee='бежать из села', band='собрать людей для отпора',
               refuse='отказать')


def _threat(e, ctx):
    """Сбор дани или встреча у переправы, creatures/threats.py."""
    k, a, b, c, why, d = e.kind, e.a, e.b, e.c, e.why, e.delta
    n, v = ctx.n, ctx.v
    if k == 'threat_demand':
        what = 'плату за проход' if why == 'toll' else 'дань'
        if why == 'tribute' and 'paid' in e.refs.values():
            what = 'повышенную дань'
        return Fact(f'{n(a)} {v(a,"потребовал","потребовала")} у {n(b,"g")} {what}.',
                    'levy', a, why, target=b)
    if k == 'threat_reply':
        if c:
            verb = v(a,'согласился','согласилась') if why == 'pay' else v(a,'отказался','отказалась')
            return Fact(f'{n(a)} {verb} отпустить {n(c,"a")}.',
                        'captivity', a, 'pressure', 'yield' if why == 'pay' else 'refuse', target=c)
        # Донос назовём только по записи, где уже есть сам пострадавший.
        if why not in REPLIES:
            return None
        cause = next((ctx.log[i].why for i, role in e.refs.items() if role == 'demand'), '')
        ability = ''
        if why not in ('pay', 'help') and cause == 'tribute':
            ability = 'На дань денег хватало, но ' if d.get('affordable') else 'На дань денег не хватало, и '
        return Fact(f'{ability}{n(a)} {v(a,"решил","решила")} {REPLIES[why]}.',
                    'resist' if why != 'pay' else 'consent', a, cause, why, target=b)
    if k == 'betrayal32':
        reply = next((ctx.log[i] for i, role in e.refs.items() if role == 'reply'), None)
        condition = 'Чтобы не платить дань,'
        if reply and reply.delta.get('affordable'):
            condition = 'На дань денег хватало, но'
        return Fact(f'{condition} {n(a)} {v(a,"указал","указала")} {n(c,"d")} на {n(b,"a")}.',
                    'betrayal', a, 'tribute', 'betray', losses=((a, 'trust'),),
                    target=b, severity=1)
    if k in ('toll_lie', 'hoard_lie'):
        ok = why == 'passed'
        verb = v(b,'поверил','поверила') if ok else v(b,'раскусил','раскусила')
        return Fact(f'{n(b)} {verb} {n(a,"d" if ok else "a")}.',
                    'deceived' if ok else 'exposed', b, target=a,
                    losses=() if ok else ((a, 'trust'),), severity=int(not ok))
    if k in ('threat_hide', 'toll_sneak'):
        verb = v(b,'заметил','заметила') if why == 'caught' else v(b,'не заметил','не заметила')
        return Fact(f'{n(b)} {verb} {n(a,"a")}.',
                    'caught' if why == 'caught' else 'hidden', b, target=a)
    if k == 'tribute_help':
        return Fact(f'{n(a)} {v(a,"добавил","добавила")} {n(b,"d")} денег на дань.',
                    'help', a, 'shortage', 'give', gains=((b,'money'),), losses=((a,'money'),),
                    target=b, severity=1)
    if k == 'threat_spared':
        what = 'платы за проход' if why == 'toll' else 'дани'
        return Fact(f'{n(a)} {v(a,"не взял","не взяла")} с {n(b,"g")} {what}.',
                    'exemption', a, 'trust', 'spare', rule=BOND, target=b)
    if k == 'toll_guide':
        return Fact(f'{n(a)} {v(a,"провёл","провела")} {n(b,"a")} в обход заставы.',
                    'guide', a, why, 'help', target=b)
    if k == 'blood_demand':
        return Fact(f'За неуплату дани {n(a)} {v(a,"решил","решила")} взять в плен {n(b,"a")}.',
                    'captivity', a, 'tribute', 'demand', target=b)
    # threat_carried лишь помечает, что отказ вызвал нападение. Способ
    # удара и противники записаны в самом attack. Повторять их не нужно.


def _ruin(e, ctx):
    """places/ruin.py и places/settlements.py. Ущерб села и поимённые
    потери дворов записаны отдельно. В roof_lost первый член семьи в роли
    a, а все оставшиеся без дома перечислены в affected, включая его.
    """
    k, a, b, why, d = e.kind, e.a, e.b, e.why, e.delta
    n, v = ctx.n, ctx.v
    place = ('place', e.loc)
    if k == 'devastation':
        # fury содержит расчёт силы удара и может иметь percent=0. Только
        # здесь видно, что действительно уцелело. При огне бывает и
        # случайный ущерб, поэтому не приписываем намерения разрушить село.
        means = dict(fire='огня', frost='мороза', smash='ударов', siege='осады')
        mode = means.get(why, 'нападения')
        scope = 'не уцелел ни один дом' if not d['after'] else 'рухнули дома'
        # Потери затрагивают безымянных жителей. Никому из названных лиц
        # смерть по этому числу не присваиваем, нужна собственная запись.
        cost = ''
        if d['loss'] and d['loss'] % 10 == 1 and d['loss'] % 100 != 11:
            cost = f', погиб {d["loss"]} человек'
        elif d['loss']:
            few = d['loss'] % 10 in (2, 3, 4) and d['loss'] % 100 not in (12, 13, 14)
            cost = f', погибли {d["loss"]} {"человека" if few else "человек"}'
        return Fact(f'От {mode} {n(a,"g")} в селе {scope}{cost}.', 'ruin', a,
                    losses=((place,'home'),), severity=3 if d['loss'] else 2,
                    rule={'fire':FIRE, 'frost':FROST}.get(why, ''))
    if k == 'roof_lost':
        members = tuple(e.affected) or (a,)
        names = [n(i) for i in members]
        if len(names) == 1:
            text = f'{names[0]} {v(a,"лишился","лишилась")} дома.'
        else:
            text = f'{", ".join(names[:-1])} и {names[-1]} остались без дома.'
        return Fact(text, 'homeless', a, 'homeless',
                    losses=tuple((i, 'home') for i in members), severity=2)
    if k == 'shelter_cost':
        if d.get('paid'):
            return Fact(f'{n(a,"d")} пришлось платить за ночлег.',
                        'lodging', a, losses=((a,'money'),), severity=1)
        return Fact(f'У {n(a,"g")} не хватило денег даже на ночлег.',
                    'exposure', a, losses=((a,'time'),), severity=1)
    if k == 'distress':
        return Fact('За помощью послали гонца к правителю.', 'distress', target=b)
    if k == 'relief_council' and why != 'march':
        reason = dict(short='не хватило войска', busy='войско уже было в походе',
                      closed='не было дороги', refuse='помогать отказались')
        if why in reason:
            return Fact(f'Помощь не пришла — {reason[why]}.', 'abandoned', a, target=b)
    if k == 'relief_march':
        return Fact(f'{n(a)} {v(a,"послал","послала")} против {n(b,"g")} войско.',
                    'defence', a, 'ruin', 'defend', target=b)
    if k == 'relief_battle':
        result = 'победило' if why == 'win' else 'потерпело поражение'
        return Fact(f'В бою с {n(b,"i")} войско {n(a,"g")} {result}.',
                    'victory' if why == 'win' else 'defeat', a, target=b)


def _gift(e, ctx):
    """Договор, его нарушение и память конкретного существа. В tastes
    даже не изменившая решение оценка порождает событие. Поиск не должен
    выдавать такое наблюдение за выбор, а близость к месту за дружбу.
    """
    k, a, b, why, d = e.kind, e.a, e.b, e.why, e.delta
    n, v = ctx.n, ctx.v
    if k == 'creature_wish' and why in WANTS:
        return Fact(f'{n(a)} {v(a,"хотел","хотела")} {WANTS[why]}.',
                    'want', a, why)
    if k == 'beast_offer' and d.get('gift') in GIFTS:
        gift = GIFTS[d['gift']]
        verb = v(a, 'предложил', 'предложила')
        method = 'trick' if why == 'trick' else 'offer'
        opening = 'Ради перемирия ' if 'threat' in e.refs.values() else ''
        return Fact(f'{opening}{n(a)} {verb} {n(b,"d")} {gift}.',
                    'gift', a, d['need'], method, target=b)
    if k == 'accord':
        # Срок берём из договора. YEAR определяет дни в году в engine.
        days = d['until'] - e.day
        duration = {YEAR:'год', 2*YEAR:'два года', 3*YEAR:'три года'}.get(days, 'полгода')
        return Fact(f'{n(b)} {v(b,"заключил","заключила")} с {n(a,"i")} мир на {duration}.',
                    'accord', b, gains=((a,'peace'),), target=a)
    if k == 'beast_habit':
        verb = v(a, 'привязался', 'привязалась') if d['favourite'] == b else v(a,'запомнил','запомнила')
        person = f'к {n(b,"d")}' if d['favourite'] == b else n(b,'a')
        return Fact(f'{n(a)} {verb} {person}.', 'trust', a, gains=((b,'trust'),), target=b)
    if k == 'beast_refusal':
        if why == 'offer':
            return Fact(f'{n(a)} {v(a,"отверг","отвергла")} дар {n(b,"g")}.',
                        'refusal', a, target=b)
        return Fact(f'Помня обиду, {n(a)} {v(a,"отказался","отказалась")} помочь {n(b,"d")}.',
                    'refusal', a, 'injury', 'refuse', target=b)
    if k == 'beast_demand' and d['changed']:
        return Fact(f'Прежние дары избаловали {n(a,"a")}.', 'spoiled', a, target=b)
    if k == 'beast_judgement' and d['changed']:
        if why == 'mistrust':
            return Fact(f'После обмана {n(a)} больше не {v(a,"верил","верила")} и другим мастерам этого дела.',
                        'distrust', a, target=b, losses=((b,'trust'),), severity=1)
        return Fact(f'{n(a)} {v(a,"сделал","сделала")} исключение для {n(b,"g")}.',
                    'favour', a, target=b)
    if k == 'see_through':
        return Fact(f'{n(a)} {v(a,"раскрыл","раскрыла")} обман {n(b,"g")}.',
                    'deception', a, losses=((b,'trust'),), target=b, severity=1)
    if k == 'accord_broken':
        grant = next((ctx.log[i] for i, role in e.refs.items() if role == 'help'), None)
        # Ties очищает и просроченный договор. Само событие не доказывает,
        # что нападение произошло во время действовавшего перемирия.
        if grant and grant.delta.get('until', 0) > e.day and grant.loc == e.loc:
            return Fact(f'Нападение {n(b,"g")} положило конец перемирию с {n(a,"i")}.',
                        'betrayal', b, losses=((b,'peace'),), target=a, severity=2)
    if k == 'beast_visit':
        return Fact(f'Вместо вылазки {n(a)} {v(a,"навестил","навестила")} {n(b,"a")}.',
                    'visit', a, 'company', 'visit', target=b)
    if k == 'beast_guard':
        return Fact(f'{n(a)} {v(a,"вступился","вступилась")} за {n(b,"a")} в бою с {n(e.c,"i")}.',
                    'protection', a, 'friendship', 'defend', rule=BOND, ward=b, target=e.c)
    if k in ('beast_follow', 'beast_reunion', 'beast_miss'):
        if k == 'beast_follow':
            return Fact(f'{n(a)} {v(a,"отправился","отправилась")} по следу {n(b,"g")}.',
                        'pursuit', a, 'friendship', 'follow', target=b)
        verb = v(a,'нашёл','нашла') if k == 'beast_reunion' else v(a,'не догнал','не догнала')
        return Fact(f'{n(a)} {verb} {n(b,"a")}.', 'search', a, target=b)
    if k == 'beast_remember':
        return Fact(f'{n(a)} {v(a,"видел","видела")}, как {v(b,"умер","умерла")} {n(b)}.',
                    'loss', a, 'grief', target=b)
    if k == 'beast_kin':
        return Fact(f'{n(a)} {v(a,"сблизился","сблизилась")} с {n(b,"i")} из семьи {n(e.c,"g")}.',
                    'friendship', a, gains=((b,'trust'),), target=b)
    if k == 'pardon_captive':
        return Fact(f'{n(a)} {v(a,"отпустил","отпустила")} {n(b,"a")} в обмен на дар {n(e.c,"g")}.',
                    'release', a, gains=((b,'freedom'),), target=b, severity=2)


# Услуга ещё не оказана, даже если зверь согласился (people/requests).
SERVICES = dict(guard='о защите', passage='о свободном проходе', shelter='о ночлеге',
                heal='об исцелении', thaw='об оттепели', mercy='о пощаде')


def _help(e, ctx):
    """Личная просьба, помощь и ответ. Подаренный мешок ещё можно вернуть,
    а полученная охрана может лишить заработка. Читаем только текущий факт.
    """
    k, a, b, c, why, d = e.kind, e.a, e.b, e.c, e.why, e.delta
    n, v = ctx.n, ctx.v
    if k == 'friend_request':
        what = f'наказать {n(c,"a")}' if why == 'punish' and c else SERVICES.get(why)
        if what:
            return Fact(f'{n(a)} {v(a,"попросил","попросила")} {n(b,"a")} {what}.',
                        'help', a, why, 'ask', target=b)
    if k == 'friend_answer':
        reply = v(a,'согласился','согласилась') if why == 'accept' else v(a,'отказался','отказалась')
        return Fact(f'{n(a)} {reply}.', 'response', a, d['service'], why, target=b)
    if k == 'friend_shelter':
        return Fact(f'{n(a)} {v(a,"приютил","приютила")} семью {n(b,"g")} на год.',
                    'haven', a, gains=tuple((i,'shelter') for i in e.affected),
                    target=b, rule=BOND, severity=2)
    if k == 'friend_pass':
        return Fact(f'{n(b)} {v(b,"пропустил","пропустила")} {n(a,"a")} по знакомству.',
                    'passage', b, target=a)
    if k == 'punishment':
        return Fact(f'По просьбе {n(c,"g")} {n(a)} {v(a,"решил","решила")} наказать {n(b,"a")}.',
                    'reprisal', a, 'friendship', 'punish', target=b, ward=c)
    if k == 'beast_care':
        gains, losses = (), ()
        if why == 'granary':
            what = 'последний мешок зерна на посев' if d['seed'] else 'мешок зерна'
            text = f'{n(a)} {v(a,"принёс","принесла")} {n(b,"d")} из общего амбара {what}.'
            losses = ((('place', e.loc),'seed' if d['seed'] else 'food'),)
        elif why in ('life','bandage','medicine'):
            method = {'life':'силой жизни', 'bandage':'перевязкой', 'medicine':'с помощью лекаря'}[why]
            text = f'{n(a)} {v(a,"залечил","залечила")} рану {n(b,"g")} {method}.'
            gains = ((b,'health'),)
        elif why in ('food','growth'):
            verb = v(a,'купил','купила') if why == 'food' else v(a,'вырастил','вырастила')
            text = f'{n(a)} {verb} для {n(b,"g")} хлеб.'
            gains = ((b,'food'),)
        elif why == 'guard':
            text = f'{n(a)} {v(a,"взял","взяла")} {n(b,"a")} под защиту.'
            gains = ((b,'safety'),)
        elif why == 'thaw':
            text = f'Ради {n(b,"g")} {n(a)} {v(a,"растопил","растопила")} лёд.'
        else:
            return None
        if d.get('paid'):
            losses = ((a,'money'),)
        return Fact(text, 'care', a, 'friendship', why, gains, losses, rule=BOND,
                    target=b, ward=b, severity=2 if gains or d.get('seed') else 1)
    if k == 'grain_choice':
        if why == 'return':
            return Fact(f'{n(a)} {v(a,"вернул","вернула")} мешок и {v(a,"остался","осталась")} без еды.',
                        'hunger', a, 'hunger', 'return', gains=((('place', e.loc),'food'),))
        return Fact(f'{n(a)} {v(a,"съел","съела")} подаренное зерно.',
                    'food', a, 'hunger', 'eat', gains=((a,'food'),))
    if k == 'beast_crowd':
        return Fact(f'{n(a)} не {v(a,"подпустил","подпустила")} к {n(b,"d")} даже нанимателей.',
                    'isolation', a, losses=((b,'work'),), target=b, severity=1)
    if k == 'beast_response':
        if why == 'resent':
            return Fact(f'{n(a)} {v(a,"затаил","затаила")} обиду на {n(b,"a")}.',
                        'grudge', a, losses=((b,'trust'),), target=b, severity=1)
        return Fact(f'{n(a)} {v(a,"поблагодарил","поблагодарила")} {n(b,"a")}.',
                    'gratitude', a, gains=((b,'trust'),), target=b)


RESCUE = dict(ransom='предложить выкуп', exchange='предложить обмен',
              thaw='предложить оттепель', dispel='снять чары',
              demand='потребовать освобождения', stone='обратить стража в камень',
              web='опутать стража паутиной', path='запутать стража')


def _rescue(e, ctx):
    """В nature.rescue пленник c, тюремщик b. Только при освобождении
    вторую позицию занимает спасённый. Записываем обе роли явно.
    """
    k, a, b, c, why, d = e.kind, e.a, e.b, e.c, e.why, e.delta
    n, v = ctx.n, ctx.v
    if k in ('rescue_choice','rescue_answer'):
        if why == 'withdraw':
            return Fact(f'{n(a)} {v(a,"отступил","отступила")}, оставив {n(c,"a")} в плену.',
                        'abandon', a, 'captivity', 'withdraw', target=b, ward=c)
        method = RESCUE.get(why) or f'напасть на {n(b,"a")}'
        return Fact(f'Чтобы спасти {n(c,"a")}, {n(a)} {v(a,"решил","решила")} {method}.',
                    'rescue', a, 'captivity', why, target=b, ward=c, rule=BOND)
    if k == 'captor_terms':
        verb = v(a,'принял','приняла') if d['accepted'] else v(a,'отклонил','отклонила')
        return Fact(f'{n(a)} {verb} предложение {n(b,"g")}.',
                    'bargain', a, why, 'accept' if d['accepted'] else 'refuse', target=b)
    if k in ('exchange_free','beast_free','beast_ransom'):
        if d.get('paid'):
            return Fact(f'{n(a)} {v(a,"выкупил","выкупила")} {n(b,"a")} у {n(c,"g")}.',
                        'ransom', a, gains=((b,'freedom'),), losses=((a,'money'),), target=b, severity=2)
        return Fact(f'{n(a)} {v(a,"освободил","освободила")} {n(b,"a")}.',
                    'release', a, gains=((b,'freedom'),), target=b, severity=2)


def read(e, ctx):
    """Диспетчер для построения графа. Через него проходят и бытовые
    записи, поэтому не склоняем имена до проверки вида события.
    """
    k, a, b = e.kind, e.a, e.b
    if k == 'peril':
        return _peril(e, ctx)
    if k == 'awaken' and b and e.c and e.delta.get('past', {}).get('person') == b:
        # В Bestiary.die погибший слуга b встаёт под отдельным номером a.
        # Источник личности — past, хозяин — c. Не приписываем слуге
        # решения воскреснуть и не считаем, что он снова жив.
        n, v = ctx.n, ctx.v
        return Fact(f'{n(b)} {v(b,"встал","встала")} из могилы, чтобы и дальше служить {n(e.c,"d")}.',
                    'service', b, gains=((b,'presence'),), rule=OATH, target=e.c)
    if k in ('aid','rest') and e.why == 'oath':
        # history указывает на предыдущую схватку и не объясняет,
        # откуда взялся защитник. Берём момент смены облика по индексу.
        origin = ctx.h.source(('person',a), 'former', e.id - 1)
        if not origin:
            return None
        birth = ctx.log[origin]
        if birth.kind != 'awaken' or birth.c != b or not birth.b:
            return None
        n, v = ctx.n, ctx.v
        person = birth.b
        if k == 'rest':
            return Fact(f'Со смертью {n(b,"g")} {n(person)} {v(person,"обрёл","обрела")} покой.',
                        'rest', person, losses=((person,'presence'),), requires=(origin,), severity=2)
        return Fact(f'Мёртвый {n(person)} вступился за {n(b,"a")}.'
                    if v(person, True, False) else f'Мёртвая {n(person)} вступилась за {n(b,"a")}.',
                    'defence', person, 'oath', 'defend', rule=OATH, requires=(origin,),
                    target=e.c, ward=b)
    if k in ('reflect','revive','dispel','thaw','feather'):
        n, v = ctx.n, ctx.v
        if k == 'reflect':
            return Fact(f'{n(a)} {v(a,"отразил","отразила")} взгляд {n(b,"g")} зеркалом.',
                        'reflection', a, 'stone', 'reflect', target=b,
                        rule='Зеркало обращает смертельный взгляд против самого чудовища.')
        if k == 'revive' and e.why == 'stone':
            return Fact(f'{n(a)} снова {v(a,"стал живым","стала живой")} человеком.',
                        'revive', a, gains=((a,'form'),), severity=2)
        if k == 'dispel':
            return Fact(f'{n(a)} {v(a,"снял","сняла")} чары с {n(b,"g")}.',
                        'dispel', a, gains=((b,'freedom'),), target=b, severity=2,
                        rule='Есть существа, способные оживить каменную статую.')
        if k == 'thaw':
            return Fact('Лёд в селе растаял.', 'thaw', gains=((('place', e.loc),'warmth'),), severity=2)
        if k == 'feather':
            return Fact(f'{n(a)} {v(a,"оставил","оставила")} в селе перо.',
                        'light', a, gains=((('place', e.loc),'light'),),
                        rule='Волшебное перо целый год даёт свет и тепло.')
    if k in ('threat_demand','threat_reply','betrayal32','threat_spared','threat_hide',
             'toll_guide','toll_lie','toll_sneak','hoard_lie','tribute_help','blood_demand'):
        return _threat(e, ctx)
    if k in ('devastation','roof_lost','distress','shelter_cost','relief_council',
             'relief_march','relief_battle'):
        return _ruin(e, ctx)
    if k in ('beast_care','beast_response','beast_crowd','grain_choice','friend_request',
             'friend_answer','friend_shelter','friend_pass','punishment'):
        return _help(e, ctx)
    if k in ('creature_wish','beast_offer','accord','beast_habit','beast_refusal',
             'beast_demand','beast_judgement','see_through','accord_broken','beast_visit',
             'beast_guard','beast_follow','beast_reunion','beast_miss','beast_remember',
             'beast_kin','pardon_captive'):
        return _gift(e, ctx)
    if k in ('rescue_choice','rescue_answer','captor_terms','exchange_free',
             'beast_free','beast_ransom'):
        return _rescue(e, ctx)
