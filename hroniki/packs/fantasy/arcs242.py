"""Круг 24.1б. Допуск сцен и полка: решение героя, сильный финал, разнообразие.

Зачем. Правила круга 24.1 (`arcs241`) выкидывали любой вынужденный поступок
(Ронина, Рикон) и принимали «избежал смерти» за финал. Здесь оба правила
исправлены, остальная проверка доказательств взята из `arcs241` без изменений.

Поток данных:
  `drama241.Index.proposals` (старые виды чудес) -> `collect` ┐
  `links242.Wonders.cases`   (зелье, душа, сделка)            ┴-> `select` -> полка.
Зовёт `round242.judge` и `round242.publish`.

Ступени `step`, на которых сцена могла отпасть (подписи в `FAILED`):
  0 нет решения · 1 нет необратимой перемены · 2 чудо заменимо
  3 слабый финал · 4 допущена.
Имён, номеров событий и зёрен в правилах нет.
"""
from collections import Counter, defaultdict

from .arcs241 import agency, family, profile, ranked, scene, trace
from .drama234 import reference

FAILED = ('нет решения', 'нет необратимой перемены', 'чудо заменимо', 'слабый финал')
ADMITTED = 4
# Сколько человек должен вылечить подневольный, чтобы это было «спас многих».
# У Ронины 17, у Рикона 11; один-два случайных больных финала не делают.
MANY = 5
# Полка: PV жаловался на однотипность, поэтому не больше двух историй на вид
# чуда, на пару «решение → исход» и на каждую сквозную тему из `themes`.
LIMIT = 2
SHELF = 10


def healed(w):
    """Кто скольких вылечил ПО ПРИКАЗУ: (поднятие, лекарь) -> события cure.

    Связь идёт по двум ссылкам: cure --remedy--> make --binding--> bind_body.
    Лекарь записан в make как c (руки), хозяин — как a.
    """
    L = w.log
    out = defaultdict(list)
    for e in L[1:]:
        if e.kind == 'cure':
            make = L[reference(e, 'remedy') or 0]
            root = reference(make, 'binding') if make else 0
            if root and make.c:
                out[root, make.c].append(e.id)
    return out


def forced(w, s, h, related, cures):
    """Вынужденный поступок, который спас близкого или многих.

    Вход: сцена s, проверяемый герой h. Выход: (решение, событие-поступок, исход)
    или None. Приказ не делает поступок ничьим: лекарство сварили именно эти руки.
    """
    L = w.log
    use = L[s['witness']]
    if use.kind != 'cure' or s['finish'] != use.id:
        return None
    make = L[reference(use, 'remedy') or 0]
    if not make or make.c != h or reference(make, 'binding') != s['root']:
        return None
    if related(h, use.a, use.id):
        return 'лечит по приказу', make, 'спасает близкого после смерти'
    if len(cures[s['root'], h]) >= MANY:
        return 'лечит по приказу', make, 'спасает многих после смерти'
    return None


def weakness(w, s, arc, related):
    """Почему финал слабый. Пустая строка — финал годится.

    «Избежал смерти» засчитывается, только если спасение
      - оплачено (жертва, выкуп) или
      - вернуло герою его же прежний поступок, или
      - взято жизнью того, кто герою не чужой.
    """
    L = w.log
    use, end = L[s['witness']], L[s['finish']]
    h = s['hero']
    if use.kind == 'form_take' and s['reason'] == 'effect':
        # Погоня из-за отнятых монет, между людьми раньше ничего не было. Если же
        # ограблен тот, кто сам создал чудовище (Норвит, 7 баллов PV), сцена годится.
        return 'всё решила мелкая кража'
    if arc['end'] == 'обретает друга' and related(end.a, end.b, end.id):
        # Родные и так не чужие: пощада ничего между ними не изменила.
        return 'пощада близкому без перемены'
    if arc['end'] != 'избегает смерти':
        return ''
    if any(L[i].kind in ('sacrifice', 'bind_price') for i in arc['evidence']):
        return ''
    if end.kind == 'legend_rescue':
        # Песню помнит тот, кого герой когда-то спас: добро вернулось.
        deed = L[end.delta['fact']]
        saved = deed.delta.get('free') or (deed.b if deed.kind == 'pulled_out' else 0)
        if saved and saved == end.b:
            return ''
    if end.kind == 'relic_will' and reference(end, 'memory'):
        return ''
    if end.kind == 'form_life':
        pawn = L[reference(end, 'proof') or 0]
        death = L[reference(pawn, 'dead') or 0] if pawn else None
        if related(h, end.b, end.id) or (death and death.kind == 'kill' and death.a == h):
            return ''
    return 'просто избежал смерти'


def collect(w, data, related):
    """Сцены старых видов чудес с новыми правилами решения и финала.

    Вход: сырые варианты `round241.extract` и `Atlas.relative`.
    Выход: по одной лучшей ветви на сцену (герой, источник, поворот).
    """
    groups = defaultdict(list)
    cures = healed(w)
    for s in data['cases']:
        s['seed'] = w.seed
        events = trace(w.log, s)
        best = -1
        original = s['hero']
        for h, start in s.pop('options'):
            step, arc = agency(w, s, events, h, start, related)
            arc['weak'] = ''
            if step == 0:
                deed = forced(w, s, h, related, cures)
                if deed:
                    label, make, end = deed
                    arc.update(decision=label, actor=make.id, end=end, permanent_change=end,
                               irreversible=s['finish'], power=s['witness'],
                               evidence=sorted({*arc['evidence'], make.id}),
                               healed=len(cures[s['root'], h]))
                    step = 3
            if step == 3:
                arc['weak'] = weakness(w, {**s, 'hero': h}, arc, related)
                step = 3 if arc['weak'] else ADMITTED
            if step > best:
                s['hero'], s['opening'], best, record = h, start, step, arc
            if best == ADMITTED:
                break
        s.update(agency_switch=s['hero'] != original, step=best, arc=record, ties=[],
                 family=family(w.log[s['root']]))
        s['line'] = record['decision']+' → '+(record['end'] if record['irreversible'] else 'без перемены')
        groups[scene(s)].append(s)
    out = []
    for options in groups.values():
        first = min(options, key=lambda s: (-s['step'], *ranked(s)))
        first['branches'] = [dict(finish=t['finish'], step=t['step'], decision=t['arc']['actor'],
                                  weak=t['arc']['weak']) for t in options]
        first['variants'] = len(options)
        first['endings'] = sorted({t['finish'] for t in options})
        out.append(first)
    return out


def themes(s):
    """Сквозные темы, которые читатель узнаёт независимо от вида чуда."""
    tags = {s['family']}
    if s['arc']['end'] == 'избегает смерти':
        tags.add('спасение от смерти')
    if s['wolf']:
        tags.add('оборотень')
    if s['signature'][2] == 'form_life' or s['signature'][3] == 'form_life':
        tags.add('мертвецы')
    return tags


def select(cases):
    """Полка: лучшие по баллу, одна из мира, не больше LIMIT на тему и дугу.

    Истории с тёзками (`cards242.Cards.book`) пропускаем: их не понять с первого раза.
    Порядок показа разводит похожие истории, состав при этом не меняется.
    """
    seeds, seen = set(), set()
    lines, tags = Counter(), Counter()
    result = []
    for s in sorted(cases, key=ranked):
        if s['step'] != ADMITTED or s['seed'] in seeds or profile(s) in seen or s.get('namesakes'):
            continue
        if lines[s['line']] >= LIMIT or any(tags[t] >= LIMIT for t in themes(s)):
            continue
        seen.add(profile(s))
        seeds.add(s['seed'])
        lines[s['line']] += 1
        tags.update(themes(s))
        result.append(s)
        if len(result) == SHELF:
            break
    ordered = []
    while result:
        near = set().union(*(themes(s) for s in ordered[-2:]))
        best = min(result, key=lambda s: (len(themes(s) & near), *ranked(s)))
        result.remove(best)
        ordered.append(best)
    return ordered
