"""Перевод отдельных записей чуда в факты для modules.endings.

read вызывается при построении словаря событий. Здесь нет ни поиска путей,
ни баллов за конкретные события. Смысл полей a, b, c проверяем отдельно
для каждого вида записи. Сила потери на общей шкале Fact: 1 — расход,
2 — существенная перемена, 3 — смерть или необратимая смена облика.
Неудача и отказ тоже нужны при подсчёте частот решений.
"""
from modules.endings import Fact
from ...data.troubles_data import LOSSES
from ...things.anatomy import GIFTS
from ...things.forms import SHAPES


# Срок обычной сделки из Desires.bargain37, исключение с оплатой в тот же
# день из Masters.consent. Поднятый служит и помнит, но остаётся мёртвым.
DEAL = 'Дьявол исполняет желание сразу, а плату забирает через год.'
BIND = 'Мёртвые помнят прежнюю жизнь, но служат тому, кто их поднял.'
GRAFT = 'С органом чудовища можно получить его дар или самому стать чудовищем.'


def _wish(e, ctx):
    """Сформулированное желание из ask_desire. Для явной цели спасения
    важнее подопечный c, чем противник b. Нельзя приписывать успех просьбе.
    """
    a, b, c, why = e.a, e.b, e.c, e.why
    n = ctx.n
    if e.delta.get('effect'):
        return f'провести операцию и дать {e.delta["effect"]}'
    if why == 'return_dead' and b:
        return f'вернуть к жизни {n(b, "a")}'
    if why == 'heal' and b:
        return f'вылечить {n(b, "a")}'
    if why == 'revelation' and c:
        return f'назвать убийцу {n(c, "g")}'
    if why == 'affection' and b:
        return f'приворожить {n(b, "a")}'
    if why == 'redeem' and b:
        return 'освободить свою душу' if b == a else f'освободить душу {n(b, "g")}'
    if why == 'ransom' and c:
        return f'дать денег на выкуп {n(c, "g")}'
    if why == 'save' and c:
        return f'дать силы освободить {n(c, "a")}'
    if why == 'avenge' and c:
        return f'дать силы отомстить за {n(c, "a")}'
    if why == 'hunt' and b:
        return f'дать силы одолеть {n(b, "a")}'
    if why == 'revolt' and b:
        return f'дать силы свергнуть {n(b, "a")}'
    if why == 'restore':
        # Утрата в ссылке cause просьбы, а не в описании нынешнего тела.
        for i in e.refs:
            for j, role in ctx.log[i].refs.items():
                loss = ctx.log[j].delta.get('loss')
                if role == 'cause' and loss in LOSSES:
                    return f'вернуть {LOSSES[loss].price}'
        return 'исцелить увечье'
    return {'cleanse': 'снять проклятие', 'glory': 'даровать славу',
            'youth': 'вернуть молодость', 'wealth': 'дать денег',
            'influence': 'помочь собрать сторонников для восстания'}.get(why)


# «Препятствие» бывает самостоятельной бедой. Не повторяем здесь саму
# просьбу. Например, допускаем зависть только по прямой отметке Motives39.
REASON = {
    'aging': ('состарился', 'состарилась'),
    'prove': ('хотел показать, чего стоит', 'хотела показать, чего стоит'),
    'shame': ('хотел смыть позор', 'хотела смыть позор'),
    'bound': ('давно жил под проклятием', 'давно жила под проклятием'),
    'alone': ('не имел соратников для мятежа', 'не имела соратников для мятежа'),
    'disabled': ('страдал от увечья', 'страдала от увечья'),
    'no_witness': ('не смог найти свидетеля убийства', 'не смогла найти свидетеля убийства'),
    'shortfall': ('не мог собрать выкуп', 'не могла собрать выкуп'),
    'untreated': ('не мог найти лекаря поблизости', 'не могла найти лекаря поблизости'),
}


def _terms(e, ctx):
    """offer_price — условие, платёж ещё не состоялся. Кто в итоге постарел
    или забыл близкого, указано позднее в harm_effect и harm_choice.
    """
    n, v = ctx.n, ctx.v
    x, other = e.b, e.delta.get('person')
    if e.why == 'memory' and other:
        return f'Взамен {n(x)} {v(x, "должен", "должна")} забыть {n(other, "a")}.'
    if e.why == 'estrangement' and other:
        return f'За это {n(other)} забудет {n(x, "a")}.'
    if e.why == 'child_years' and other:
        return f'Дьявол потребовал десять лет молодости {n(other, "g")}.'
    return f'Дьявол потребовал взамен {e.delta["price_name"]}.'


def _contract(e, ctx):
    k, d, why, a, b, c = e.kind, e.delta, e.why, e.a, e.b, e.c
    n, v = ctx.n, ctx.v
    if k == 'plea':
        obstacle = d.get('obstacle')
        if obstacle in REASON:
            return Fact(f'{n(a)} {v(a, *REASON[obstacle])}.', why, a, obstacle, target=c or b)
        if obstacle == 'livelihood':
            return Fact(f'Увечье мешало {n(a, "d")} работать.', why, a, obstacle)
        if obstacle == 'desire' and b:
            return Fact(f'{n(a)} безответно {v(a, "любил", "любила")} {n(b, "a")}.',
                        'love', a, 'unrequited', target=b)
        if obstacle == 'envy' and b:
            return Fact(f'{n(a)} {v(a, "завидовал", "завидовала")} богатству {n(b, "g")}.',
                        'wealth', a, 'envy', target=b)
        if obstacle in ('famine', 'denied') and why == 'wealth':
            return Fact(f'У {n(a, "g")} не хватало денег на еду.', 'hunger', a, 'hunger')
        # При bereaved смерть уже рассказана отдельной записью.
    if k == 'ask_desire' and (wish := _wish(e, ctx)):
        return Fact(f'{n(a)} {v(a, "попросил", "попросила")} дьявола {wish}.',
                    why, a, why, target=b or a, ward=c if c != a else 0)
    if k == 'offer_price':
        return Fact(_terms(e, ctx), why, a, target=b)
    if k == 'refuse_pact':
        return Fact(f'{n(a)} {v(a, "отказался", "отказалась")} от сделки.',
                    'refusal', a, why, 'refuse', target=d.get('target') or a, ward=d.get('ward') or 0)
    if k == 'pact':
        # Непосредственное усиление записано в самом договоре. Остальные
        # дары находятся в собственных событиях с их фактическим получателем.
        bonus = bool(d.get('bonus'))
        text = v(a, 'согласился на сделку', 'согласилась на сделку')
        if bonus:
            text += v(a, ' и обрёл силу', ' и обрела силу')
        return Fact(f'{n(a)} {text}.',
                    'contract', a, why, 'bargain', rule=DEAL,
                    target=d.get('target') or a, ward=d.get('ward') or 0,
                    gains=((a, 'power'),) if bonus else ())
    if k == 'second_life':
        # Номер новой жизни c важен для последующих событий. Владельцем
        # утраченной и возвращённой жизни остаётся исходный человек b.
        return Fact(f'{n(b)} {v(b, "вернулся", "вернулась")} к жизни.',
                    'revival', a, target=b, gains=((b, 'life'),), rule=DEAL)
    if k == 'devil_youth':
        return Fact(f'{n(a)} {v(a, "помолодел", "помолодела")} на {d["before"] - d["after"]} лет.',
                    'youth', a, gains=((a, 'youth'),), rule=DEAL)
    if k == 'devil_restore' and d.get('loss') in LOSSES:
        # Потеря руки не отменяет возвращения зрения. Для утраченной
        # способности сравниваем ровно тот же ключ, что хранит запись maim.
        return Fact(f'Дьявол вернул {n(a, "d")} {LOSSES[d["loss"]].price}.',
                    'healing', a, gains=((a, d['loss']),), rule=DEAL)
    if k == 'devil_heal':
        return Fact(f'Рана {n(b, "g")} затянулась.', 'healing', a, target=b,
                    gains=((b, 'health'),), rule=DEAL)
    if k == 'cleanse' and 'pact' in e.refs.values():
        return Fact(f'Дьявол снял проклятие с {n(a, "g")}.', 'healing', a,
                    gains=((a, 'health'),), rule=DEAL)
    if k == 'devil_gold':
        return Fact(f'Дьявол дал {n(a, "d")} золото.', 'wealth', a,
                    gains=((a, 'money'),), rule=DEAL)
    if k == 'devil_voice':
        return Fact(f'{n(a)} на год {v(a, "обрёл", "обрела")} дар убеждения.',
                    'influence', a, gains=((a, 'power'),), rule=DEAL)
    if k == 'revelation' and c and b:
        return Fact(f'Дьявол открыл, что {n(c, "a")} {v(b, "убил", "убила")} {n(b)}.',
                    'truth', a, target=b, gains=((a, 'knowledge'),), rule=DEAL)
    if k == 'spellbound' and any(ctx.log[i].kind == 'pact' for i in e.refs):
        return Fact(f'Под действием чар {n(a)} {v(a, "полюбил", "полюбила")} {n(b, "a")}.',
                    'love', a, target=b, gains=((b, 'love'),), rule=DEAL)
    if k == 'borrowed_fame':
        return Fact(f'На год {n(a)} {v(a, "стал знаменит", "стала знаменита")} среди соседей.',
                    'glory', a, gains=((a, 'glory'),), rule=DEAL)
    if k == 'devil_lesson':
        return Fact(f'Дьявол научил {n(a, "a")} поднимать мёртвых.',
                    'training', a, gains=((a, 'trade'),), becomes=('necromancer',), rule=DEAL)
    if k == 'soul_taken':
        return Fact(f'Дьявол забрал душу {n(b, "g")}.', 'capture', a, 'capture', target=b,
                    losses=((b, 'soul'),), severity=2,
                    rule='Дьявол может пленить душу живого человека.')
    if k == 'soul_choice' and why in ('forsake', 'bargain'):
        if why == 'forsake':
            return Fact(f'{n(a)} {v(a, "отрёкся", "отреклась")} от {n(b, "g")}.',
                        'estrangement', a, 'capture', 'abandon', target=b,
                        losses=((b, 'kin'),), severity=2)
        soul = 'свою душу' if a == b else f'душу {n(b, "g")}'
        return Fact(f'{n(a)} {v(a, "решил", "решила")} выкупить {soul}.',
                    'ransom', a, 'capture', 'ransom', target=b)
    if k == 'soul_return' and why == 'redeem':
        return Fact(f'Дьявол отпустил душу {n(b, "g")}.', 'release', a, target=b,
                    gains=((b, 'soul'),), rule=DEAL)


def _payment(e, ctx):
    """maim хранит должника, но не всегда пострадавшего. При забывании,
    потере ремесла или лет берём факт исполнения из harm_*, даже если у
    просителя с того дня сменилась цель или умер указанный в договоре сын.
    """
    k, d, why, a, b = e.kind, e.delta, e.why, e.a, e.b
    n, v = ctx.n, ctx.v
    if k == 'maim':
        if d.get('origin_type') not in ('pact', 'graft'):
            return
        price = d.get('loss')
        if price not in LOSSES or price in ('memory', 'estrangement', 'child_years', 'craft'):
            return
        if d.get('deal') or d.get('origin_type') == 'graft':
            return Fact(f'Дьявол забрал у {n(a, "g")} {LOSSES[price].price}.',
                        price, a, losses=((a, price),), severity=2)
    if k == 'harm_effect':
        if why == 'age_child' and b:
            years = d['after'] - d['before']
            return Fact(f'{n(b)} в один день {v(b, "постарел", "постарела")} на {years} лет.',
                        'aging', b, losses=((b, 'youth'),), severity=2)
        if why == 'barren' and b:
            return Fact(f'У {n(a, "g")} и {n(b, "g")} больше не могло быть детей.',
                        'barren', a, target=b, losses=((a, 'lineage'),), severity=2)
        if why == 'unlearn':
            return Fact(f'{n(a)} {v(a, "забыл", "забыла")} всё своё ремесло.',
                        'forget_skill', a, losses=((a, 'trade'),), severity=2)
    if k == 'harm_choice' and why == 'forget' and b and len(e.affected) <= 1:
        return Fact(f'{n(a)} {v(a, "забыл", "забыла")} {n(b, "a")}.',
                    'forget', a, target=b, losses=((a, 'memory'),), severity=2)
    if k == 'lost_purpose' and b:
        purpose = 'спасать' if why == 'save' else 'мстить за'
        return Fact(f'{n(a)} больше не {v(a, "собирался", "собиралась")} {purpose} {n(b, "a")}.',
                    'abandon', a, target=b, losses=((a, 'purpose'),), severity=2)
    if k == 'recognition_choice' and b:
        # Узнать заново, поверить чужим словам и вернуть старую память
        # — три разных исхода. Только последний отменяет саму потерю памяти.
        if why == 'impostor':
            whom = v(b, 'самозванца', 'самозванку')
            return Fact(f'{n(a)} {v(a, "принял", "приняла")} {n(b, "a")} за {whom}.',
                        'distrust', a, target=b, losses=((b, 'trust'),), severity=2)
        if why == 'new':
            return Fact(f'{n(a)} и {n(b)} познакомились заново.',
                        'acquaintance', a, target=b, gains=((a, 'trust'),))
        if why == 'believe':
            return Fact(f'{n(a)} {v(a, "поверил", "поверила")}, что они с {n(b, "i")} давно знакомы.',
                        'believe', a, target=b, gains=((b, 'trust'),))
        if why == 'remember':
            return Fact(f'{n(a)} вновь {v(a, "вспомнил", "вспомнила")} {n(b, "a")}.',
                        'remember', a, target=b, gains=((a, 'memory'),))


def _price_of_return(e, ctx):
    """Magic.raise_for и Prices.cost34: a просил, b поднят, c зависит от why.
    Просить за покойника не значит иметь власть над его желаниями.
    """
    a, b, c, why = e.a, e.b, e.c, e.why
    n, v = ctx.n, ctx.v
    if why == 'estranged':
        return Fact(f'{n(b)} {v(b, "отвернулся", "отвернулась")} от {n(a, "g")} и '
                    f'{v(b, "потребовал", "потребовала")} покоя.',
                    'estrangement', b, target=a, losses=((a, 'trust'),), severity=2)
    if why == 'stranger':
        return Fact(f'Для {n(b, "g")} {n(a)} {v(a, "оказался чужим", "оказалась чужой")}.',
                    'estrangement', b, target=a, losses=((a, 'trust'),), severity=2)
    if why == 'service':
        return Fact(f'Прежде чем обрести покой, {n(b)} {v(b, "должен", "должна")} '
                    f'отработать у {n(c, "g")}.', 'service', b, target=c)
    if why == 'revenge':
        return Fact(f'{n(b)} {v(b, "назвал", "назвала")} своего убийцу — {n(c, "a")}.',
                    'revelation', b, target=c, gains=((a, 'knowledge'),))
    if why == 'secret':
        return Fact(f'Узнав тайну {n(b, "g")}, {n(a)} {v(a, "возненавидел", "возненавидела")} '
                    f'{v(b, "его", "её")}.', 'hatred', a, target=b,
                    losses=((b, 'trust'),), severity=2)
    if why == 'grudge':
        return Fact(f'Из-за старой обиды {n(b, "g")} {n(a)} '
                    f'{v(a, "невзлюбил", "невзлюбила")} {n(c, "a")}.',
                    'grudge', a, target=c, losses=((c, 'trust'),), severity=1)
    if why == 'unfinished' and (ward := e.delta.get('ward')):
        return Fact(f'{n(a)} {v(a, "взялся", "взялась")} вместо {n(b, "g")} '
                    f'освободить {n(ward, "a")}.', 'rescue', a, 'captivity', 'rescue',
                    target=c, ward=ward)
    if why == 'favour' and not e.delta.get('paid'):
        return Fact(f'Теперь {n(a)} за {n(b, "a")} в долгу перед {n(c, "i")}.',
                    'debt', a, target=c, losses=((a, 'obligation'),), severity=1)
    if e.delta.get('paid'):
        reason = {'upkeep': f'за содержание {n(b, "g")}',
                  'feast': f'за поминки по просьбе {n(b, "g")}',
                  'favour': f'за услугу, оказанную {n(b, "d")}',
                  'arrears': f'в счёт долга {n(b, "g")}'}.get(why)
        if reason:
            return Fact(f'{n(a)} {v(a, "заплатил", "заплатила")} {n(c, "d")} {reason}.',
                        why, a, target=c, losses=((a, 'money'),), gains=((c, 'money'),), severity=1)


def _grave(e, ctx):
    k, d, why, a, b, c = e.kind, e.delta, e.why, e.a, e.b, e.c
    n, v = ctx.n, ctx.v
    if k == 'ask_raise':
        role = v(b, 'некроманта', 'некромантку')
        return Fact(f'{n(a)} {v(a, "попросил", "попросила")} {role} {n(b, "a")} '
                    f'поднять {n(c, "a")} из могилы.', 'return', a, 'bereaved',
                    'raise', target=b, ward=c)
    if k == 'deny_raise':
        return Fact(f'{n(a)} {v(a, "отказался", "отказалась")} поднимать {n(c, "a")}.',
                    'refusal', a, 'request', 'refuse', target=b)
    if k == 'bind_body':
        # Источник need бывает и просьбой, и недостатком рабочих рук.
        # При отсутствии доказательства не приписываем хозяину намерений.
        need = next((ctx.log[j] for j, r in e.refs.items() if r == 'need'), None)
        requested = need and need.kind == 'ask_raise'
        return Fact(f'{n(a)} {v(a, "поднял", "подняла")} {n(b, "a")} из могилы.',
                    'binding', a, 'request' if requested else '', 'bind' if need else '',
                    gains=((b, 'presence'),), losses=((b, 'freedom'), (a, 'money')),
                    rule=BIND, target=b, severity=2)
    if k == 'return_cost':
        return _price_of_return(e, ctx)
    if k == 'service_due' and why == 'served':
        return Fact(f'{n(b)} {v(b, "отработал", "отработала")} свой долг.',
                    'payment', b, target=a)
    if k == 'unbound':
        if why == 'rest':
            return Fact(f'{n(b)} {v(b, "вернулся", "вернулась")} в могилу.',
                        'rest', b, gains=((b, 'freedom'),), losses=((b, 'presence'),), severity=2)
        return Fact(f'{n(b)} больше не {v(b, "подчинялся", "подчинялась")} {n(a, "d")}.',
                    'release', b, target=a, gains=((b, 'freedom'),), losses=((a, 'power'),), severity=2)
    if why != 'risen':
        return
    if k == 'deathless_love':
        return Fact(f'{n(a)} {v(a, "влюбился", "влюбилась")} в {n(b, "a")}.',
                    'love', a, 'love', target=b, gains=((b, 'love'),))
    if k == 'ask_rest':
        return Fact(f'{n(a)} {v(a, "попросил", "попросила")} {n(c, "a")} '
                    f'дать покой {n(b, "d")}.',
                    'burial', a, 'kin', 'bury', target=c, ward=b, desired=((b,'freedom'),))
    if k == 'village_plea':
        return Fact(f'В благодарность за помощь {n(a)} {v(a, "попросил", "попросила")} '
                    f'оставить {n(b, "a")} среди живых.',
                    'appeal', a, 'gratitude', 'appeal', target=b)
    if k == 'rest_granted':
        return Fact(f'{n(a)} {v(a, "согласился", "согласилась")} отпустить {n(b, "a")}.',
                    'consent', a, 'request', 'release', target=b)
    if k == 'keep_bound':
        paid = d.get('paid')
        tail = v(a, ' и заплатил за продление чар', ' и заплатила за продление чар') if paid else ''
        return Fact(f'{n(a)} {v(a, "отказался", "отказалась")} отпустить {n(b, "a")}{tail}.',
                    'refusal', a, 'request', 'retain', target=b,
                    losses=((a, 'money'),) if paid else (), severity=1 if paid else 0)
    if k == 'recognition':
        return Fact(f'{n(a)} и {n(b)} узнали друг друга.', 'recognize', a, target=b)
    if k == 'recoil':
        return Fact(f'{n(b)} {v(b, "узнал", "узнала")} {n(a, "a")} и в страхе '
                    f'{v(b, "отшатнулся", "отшатнулась")}.', 'fear', b, target=a)
    if k == 'old_enemy':
        other = 'своего убийцу' if d.get('relation') == 'killer' else 'старого врага'
        return Fact(f'{n(a)} {v(a, "узнал", "узнала")} {other} — {n(b, "a")}.',
                    'grudge', a, target=b)
    if k == 'old_help':
        verb = {'mend': ('вылечил', 'вылечила'), 'guard': ('защитил', 'защитила'),
                'feed': ('накормил', 'накормила'), 'rescue': ('выручил', 'выручила')}.get(d.get('job'))
        if verb:
            return Fact(f'{n(a)} {v(a, *verb)} {n(b, "a")}.', 'aid', a, target=b,
                        gains=((b, 'aid'),), rule=BIND)


def _body(e, ctx):
    """Grafts отделяет решение от покупки, а операцию от преобразования.
    Получить новый дар ещё не значит воспользоваться им или стать зверем.
    Названия органов и обликов берём из самих справочников мира.
    """
    k, d, why, a, b = e.kind, e.delta, e.why, e.a, e.b
    n, v = ctx.n, ctx.v
    shape = SHAPES.get(why)
    if k in ('disfigured', 'form_sign') and shape:
        return Fact(f'У {n(a, "g")} {shape.sign}.', 'sign', a,
                    losses=((a, 'appearance'),) if k == 'disfigured' else (),
                    severity=2 if k == 'disfigured' else 0)
    if k == 'form_change' and shape:
        wild = d.get('wild')
        if not wild and not d.get('anchors'):
            return
        # Полное превращение после пересадки исключает из двора, забирает
        # занятие. В случае власти над мёртвыми этого последствия нет.
        rule = GRAFT if wild else 'Повелитель мёртвых может и сам стать нежитью.'
        losses = ((a, 'form'), (a, 'trade'), (a, 'home')) if wild else ((a, 'form'),)
        return Fact(f'{n(a)} {v(a, "стал", "стала")} {shape.title}.',
                    'transformation', a, losses=losses, becomes=('monster',), rule=rule, severity=3)
    gift = GIFTS.get(why if k == 'graft_choice' else d.get('species'))
    if not gift:
        return
    name = gift.name
    if k == 'organ_taken':
        return Fact(f'{n(a)} {v(a, "забрал", "забрала")} как трофей {name}.',
                    'trophy', a, target=b, gains=((a, 'organ'),))
    if k == 'organ_sale':
        return Fact(f'{n(b)} {v(b, "купил", "купила")} у {n(a, "g")} {name}.',
                    'trophy', b, why, 'buy', target=a, gains=((b, 'organ'),),
                    losses=((b, 'money'),), severity=1)
    if k == 'organ_pass':
        if why == 'estate':
            return Fact(f'{n(b)} {v(b, "унаследовал", "унаследовала")} {name}.',
                        'inheritance', b, gains=((b, 'organ'),))
        if why in ('kin', 'debt'):
            return Fact(f'{n(a)} {v(a, "подарил", "подарила")} {n(b, "d")} {name}.',
                        'gift', a, why, 'give', target=b, gains=((b, 'organ'),))
    if k == 'seek_trophy':
        return Fact(f'{n(a)} {v(a, "отправился", "отправилась")} за трофеем к {n(b, "d")}.',
                    'trophy', a, why, 'seek', target=b)
    if k == 'graft_choice':
        if d['accept']:
            text = f'{n(a)} ради дара {v(a, "решился", "решилась")} на пересадку.'
            if d.get('effect'):
                text = f'Чтобы получить {d["effect"]}, {n(a)} {v(a, "решился", "решилась")} на пересадку.'
        else:
            text = f'{n(a)} {v(a, "отказался", "отказалась")} от пересадки.'
        motive = d.get('motive') or ('wound' if 'wound' in e.refs.values() else 'power')
        return Fact(text, 'risk', a, motive, 'graft' if d['accept'] else 'refuse',
                    target=d.get('foe') or a, ward=d.get('ward') or 0)
    if k == 'organ_graft':
        gained = ((a, 'power'),) if d.get('outcome') in ('gift', 'partial') else ()
        return Fact(f'{n(b)} {v(b, "пересадил", "пересадила")} {n(a, "d")} {name}.',
                    'operation', b, target=a, gains=gained, rule=GRAFT)
    if k == 'organ_lost':
        text = (f'После смерти {n(a, "g")} никто не забрал {name}.' if why == 'death'
                else f'Трофей {n(a, "g")} сгнил.')
        return Fact(text, 'decay', a, losses=((a, 'organ'),), severity=1)
    if k == 'organ_brew':
        return Fact(f'{n(a)} {v(a, "пустил", "пустила")} {name} на зелье.',
                    'remedy', a, 'protection', 'brew', target=('place', e.loc),
                    rule='Зелье из трофея исцеляет раны и защищает село от чумы.')
    if k == 'organ_heal':
        saved = why in ('shield', 'plague')
        source = 'Зелье спасло' if why == 'shield' else 'Пересаженный орган спас'
        text = (f'{source} {n(a, "a")} от чумы.'
                if saved else f'У {n(a, "g")} затянулась рана.')
        return Fact(text, 'healing', b, target=a, gains=((a, 'health'),))


CONTRACTS = frozenset("""
    plea ask_desire offer_price pact refuse_pact second_life devil_youth devil_restore
    devil_heal cleanse devil_gold devil_voice revelation spellbound borrowed_fame
    devil_lesson soul_taken soul_choice soul_return
""".split())
PAYMENTS = frozenset('maim harm_choice harm_effect recognition_choice lost_purpose'.split())
GRAVES = frozenset("""
    ask_raise deny_raise bind_body return_cost service_due unbound deathless_love
    ask_rest village_plea rest_granted keep_bound recognition recoil old_enemy old_help
""".split())
BODIES = frozenset("""
    disfigured form_sign form_change organ_taken organ_sale organ_pass seek_trophy
    graft_choice organ_graft organ_lost organ_brew organ_heal
""".split())


def read(e, ctx):
    """Обход большой ленты: до разбора полей отбрасываем посторонние виды.
    None допускает чтение другими словарями, например обычного увечья.
    """
    if e.kind in CONTRACTS:
        return _contract(e, ctx)
    if e.kind in PAYMENTS:
        return _payment(e, ctx)
    if e.kind in GRAVES:
        return _grave(e, ctx)
    if e.kind in BODIES:
        return _body(e, ctx)
