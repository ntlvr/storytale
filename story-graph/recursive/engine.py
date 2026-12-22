"""Ядро «начало + конец -> недостающие этапы» (алгоритм PV, 2026-12-22).

Зачем. Игрок (или кубик) выбирает НАЧАЛО и КОНЕЦ, а ядро строит путь между ними делением промежутков:
сначала кульминация между началом и концом, потом событие между началом и кульминацией, потом между
кульминацией и концом, и так далее, пока не заняты все 12 шагов мономифа.

Цикл данных: pack.txt -> load() -> build() (дерево промежутков + откат) -> tell() (текст); порядок сборки печатает main().
Проверка всех пар: check.py. Слов жанра здесь нет: события, факты, лица и фразы лежат в пакете.

Как события сцепляются. Событие «надо» фактов до себя, «даёт» и «снимает» факты после себя.
Факт «долг:» обязан быть снят до конца книги (беда не может просто забыться).
Факт «ружьё:» обязан кому-то понадобиться позже (подсказка или вещь не лежит без дела).

Запуск: python3 engine.py [seed] [начало конец]   # без пары пишет все пары подряд
"""
import os, random, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAST = 12        # карточек всегда 12: по одной на шаг мономифа (решение PV)
CLIMAX = 8       # шаг «главное испытание»: с него начинается деление
DEBT = 'долг:'
GUN = 'ружьё:'
TRAIT_STEPS = (2, CLIMAX)   # тут событие обязано вырасти из черты героя (поле «черта» начала); третий раз черта звучит в финале
FAR = 99         # «отсюда не добраться» в оценке расстояния
STEPS = ['', 'обычный мир', 'зов', 'отказ', 'наставник', 'порог', 'испытания', 'приближение',
         'главное испытание', 'награда', 'дорога назад', 'последняя проверка', 'возвращение']


def load(path=None):
    """Читает пакет жанра. Выход: {'лицо': {id: карточка}, 'начало': …, 'конец': …, 'событие': …}.
    Формат записи описан в шапке pack.txt. Зовут main и check.py."""
    pack, cur = {'лицо': {}, 'начало': {}, 'конец': {}, 'событие': {}}, None
    for line in open(path or os.path.join(HERE, 'pack.txt'), encoding='utf-8'):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        if line.startswith('['):
            kind, name = line[1:-1].split(' ', 1)
            assert name not in pack[kind], 'повтор ' + name
            cur = pack[kind][name] = {'id': name, 'надо': [], 'даёт': [], 'снимает': [], 'ушёл': [], 'нельзя': [], 'кто': [], 'шаги': []}
            continue
        key, val = [s.strip() for s in line.split(':', 1)]
        if key in ('надо', 'даёт', 'снимает', 'ушёл', 'нельзя', 'кто'):
            val = val.split()
        elif key == 'шаги':
            val = [int(x) for x in val.split()]
        cur[key] = val
    return pack


def split_order():
    """Порядок сборки: [(шаг, левый край, правый край), …]. Первым кульминация, дальше каждый
    промежуток делится пополам, слой за слоем: 8 | 5 10 | 3 7 9 11 | 2 4 6."""
    out, queue = [(CLIMAX, 1, LAST)], [(1, CLIMAX), (CLIMAX, LAST)]
    while queue:
        l, r = queue.pop(0)
        if r - l > 1:
            m = (l + r + 1) // 2
            out.append((m, l, r))
            queue += [(l, m), (m, r)]
    return out


def distance(events, have):
    """Сколько событий минимум нужно, чтобы из фактов have получить каждый факт (снятия не учитываем,
    это оценка, а не план). Выход: {факт: число событий}. Зовёт build для сортировки кандидатов."""
    d = {f: 0 for f in have}
    changed = True
    while changed:
        changed = False
        for e in events:
            cost = 1 + max([d.get(n, FAR) for n in e['надо']] or [0])
            for g in e['даёт']:
                if cost < d.get(g, FAR):
                    d[g], changed = cost, True
    return d


def replay(line):
    """Строгая проверка готовой цепочки слева направо. line: {шаг: событие}.
    Выход: список связей (шаг-причина, шаг-следствие, факт) или None, если история не сходится.
    Требует: всё нужное есть в этот момент; ничего не узнают и не получают дважды; каждая карточка
    2..11 пригодилась позже; ружья выстрелили; долги сняты;
    ни одно лицо не пропало без объяснения."""
    state, links = {}, []            # state: факт -> шаг, который его дал последним
    for k in range(1, LAST + 1):
        e = line[k]
        for n in e['надо']:
            if n not in state:
                return None
            links.append((state[n], k, n))
        if any(n in state for n in e['нельзя']):
            return None
        for x in e['снимает']:
            if x not in state:       # снимать нечего: событие тут не к месту
                return None
            del state[x]
        for g in e['даёт']:
            if g in state:           # второй раз то же самое = пустая карточка
                return None
            state[g] = k
    # Судьба лиц: у каждого, кто вошёл в историю, последнее появление должно объяснять, что с ним стало.
    # Помощника (событие с полем «итог») закрывает фраза в пункте 12, см. tell().
    last = {w: e for k, e in sorted(line.items()) if 1 < k < LAST for w in e['кто'] if not e.get('итог')}
    if any(w not in e['ушёл'] for w, e in last.items()):
        return None
    useful, fired = {a for a, _, _ in links}, {(a, n) for a, _, n in links}
    if any(g.startswith(GUN) and (k, g) not in fired for k, e in line.items() for g in e['даёт']):
        return None
    if any(k not in useful for k in range(2, LAST)) or any(f.startswith(DEBT) for f in state):
        return None
    return links


def build(pack, start, end, seed=1, used=None):
    """Строит историю. Вход: id начала и конца, кубик, used = {событие, тип хода или лицо: сколько раз было раньше}.
    Выход: {'line': {шаг: событие}, 'links': причины, 'order': порядок сборки, 'tries': откатов} или None."""
    rnd, used = random.Random(f'{seed}/{start}/{end}'), used if used is not None else {}
    events = list(pack['событие'].values())
    line = {1: pack['начало'][start], LAST: pack['конец'][end]}
    plan, stat = split_order(), {'tries': 0}
    trait = pack['начало'][start]['черта']
    at = {k: [e for e in events if k in e['шаги'] and (k not in TRAIT_STEPS or trait in e['надо'])]
          for k in range(2, LAST)}   # кто годится на шаг

    removable = {x for e in events for x in e['снимает']}   # факты, которые вообще могут исчезнуть
    memo = {}

    def dist(have):
        """distance() с памятью: одни и те же наборы фактов встречаются при откатах тысячи раз."""
        key = frozenset(have)
        if key not in memo:
            memo[key] = distance(events, key)
        return memo[key]

    def open_needs(frm):
        """Чего не хватает уже поставленным карточкам правее шага frm."""
        return {n for k, e in line.items() if k > frm for n in e['надо']
                if not any(j < k and n in line[j]['даёт'] for j in line)}

    def possible():
        """Быстрый отсев до отката. Идём слева направо и копим всё, что МОГЛО случиться к каждому шагу:
        у занятого шага одно событие, у пустого любые, чьи условия уже достижимы. Если занятому шагу
        чего-то не хватает или пустой шаг нечем занять, эта ветка мертва."""
        can, fit = set(), {}
        for k in range(1, LAST + 1):
            if k in line:
                if not all(n in can for n in line[k]['надо']):
                    return False
                can.update(line[k]['даёт'])
            else:
                fit[k] = [x for x in at[k] if all(n in can for n in x['надо'])]
                if not fit[k]:
                    return False
                can.update(*[x['даёт'] for x in fit[k]])
        # Обещания: ружьё и долг с уже поставленной карточки ещё можно закрыть правее.
        for k, e in line.items():
            for g in e['даёт']:
                key = 'снимает' if g.startswith(DEBT) else 'надо' if g.startswith(GUN) else None
                if key and not any(g in x[key] for j in range(k + 1, LAST + 1)
                                   for x in ([line[j]] if j in line else fit[j])):
                    return False
        # Карточка, которая уже никому не пригодится, тоже губит ветку.
        for k, e in line.items():
            if k < LAST and not any(g in x['надо'] for j in range(k + 1, LAST + 1)
                                    for x in ([line[j]] if j in line else fit[j]) for g in e['даёт']):
                return False
        return True

    def cost(e, m, left):
        """Насколько событие далеко от обоих краёв промежутка: слева до его условий, справа от его
        следствий до нехватки. Чем меньше, тем лучше. К этому 6 за каждый повтор события
        1 за повтор типа хода 2 за каждое лицо, которое уже было, и ещё 4, если оно было при этом же конце, в прошлых книгах (чтобы книги не были одинаковыми) и кубик 0..2, который решает между близкими вариантами."""
        have = {f for k, x in line.items() if k <= left for f in x['даёт']}
        a = dist(have)
        b = dist(have | set(e['даёт']))
        lft = max([a.get(n, FAR) for n in e['надо']] or [0])
        rgt = max([b.get(n, FAR) for n in open_needs(m)] or [0])
        return lft + rgt + 6 * used.get(e['id'], 0) + used.get(e['вид'], 0) + \
            sum(2 * used.get('лицо ' + w, 0) + 4 * used.get(f'лицо {w} {end}', 0) for w in e['кто']) + 2 * rnd.random()

    def fill(i):
        """Ставит i-ю по порядку сборки карточку; не вышло дальше = откат к следующему кандидату."""
        if i == len(plan):
            return replay(line)
        m, left, _ = plan[i]
        # Факт, который не исчезает, второй раз не дают: такие кандидаты отпадают сразу.
        have = {g for x in line.values() for g in x['даёт']} - removable
        here = [e for e in at[m] if not have & set(e['даёт'])]
        for _, _, e in sorted((cost(e, m, left), e['id'], e) for e in here):
            line[m] = e
            got = fill(i + 1) if possible() else None
            if got:
                return got
            del line[m]
            stat['tries'] += 1
        return None

    links = fill(0)
    if not links:
        return None
    for k in range(2, LAST):
        for key in (line[k]['id'], line[k]['вид']):
            used[key] = used.get(key, 0) + 1
    for w in {w for k in range(2, LAST) for w in line[k]['кто']}:
        for key in ('лицо ' + w, f'лицо {w} {end}'):
            used[key] = used.get(key, 0) + 1
    return {'line': line, 'links': links, 'order': plan, 'tries': stat['tries']}


def say(pack, line, text):
    """Подставляет имена. {Г} {Гр} {Гд} {Гв} {Гт} = герой в падежах, {С…} = спутник, {Г:он|она} = форма по роду.
    Герой = «кто» начала, спутник = лицо с ролью «спутник» из любого события книги."""
    cast = {'Г': pack['лицо'][line[1]['кто'][0]]}
    for e in line.values():
        for w in e['кто']:
            if pack['лицо'].get(w, {}).get('роль') == 'спутник':
                cast['С'] = pack['лицо'][w]

    def sub(m):
        if m[1] == 'Т':              # титул из конца: король|королева по роду героя
            forms = line[LAST]['титулом' if m[2] else 'титул'].split('|')
            return forms[-1 if cast['Г']['род'] == 'ж' else 0]
        who, case, forms = cast[m[1]], m[2], m[3]
        if forms is not None:
            return forms.split('|')[who['род'] == 'ж']
        return who['имя'].split()['_рдвт'.index(case or '_')]
    text = re.sub(r'\{([ГСТ])([рдвт]?)(?::([^}]*))?\}', sub, text)
    return re.sub(r'(^|[.!?…»] )([а-яё])', lambda m: m[1] + m[2].upper(), text)


def tell(pack, story):
    """12 строк для читателя. Пункт 12 = «финал» начала (чем кончилась черта героя) с титулом
    из конца + итог помощника (поле «итог» у события, где он появился)."""
    line = story['line']
    out = [say(pack, line, line[k]['текст']) for k in range(1, LAST)]
    ends = [line[1]['финал']] + [line[k]['итог'] for k in range(2, LAST) if line[k].get('итог')]
    return out + [' '.join(say(pack, line, t) for t in ends)]


def main():
    pack, args = load(), sys.argv[1:]
    seed = int(args[0]) if args else 1
    pairs = [(args[1], args[2])] if len(args) > 2 else [(s, e) for s in pack['начало'] for e in pack['конец']]
    used = {}
    for s, e in pairs:
        st = build(pack, s, e, seed, used)
        print(f'\n=== {s} -> {e}')
        if not st:
            print('НЕ СОШЛОСЬ')
            continue
        text = tell(pack, st)
        for i, t in enumerate(text, 1):
            print(f'{i}. {t}')
        print('сборка:', ' | '.join(f'{m}({l}–{r}) {st["line"][m]["id"]}' for m, l, r in st['order']), '| откатов', st['tries'])


if __name__ == '__main__':
    main()
