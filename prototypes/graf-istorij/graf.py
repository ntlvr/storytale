#!/usr/bin/env python3
"""Пилот «граф историй»: маршрут от любого начала к любой концовке, 12 карточек = 12 шагов мономифа.

Зачем: проверить идею PV (2026-12-21) — история это маршрут по карте событий, а не готовый сюжет.
Данные: events.txt (события, написаны вручную, формат описан в его шапке). Цикл данных:
  load_events -> routes (все маршруты пары, поиск С КОНЦА) -> pick_books (по одной книге на пару) -> render.
С игрой, engine2 и love/StoryTale пока не связан: это отдельный стенд.

Запуск:
  python3 graf.py                книги всех 9 пар текстом
  python3 graf.py --stats        сколько маршрутов у каждой пары и насколько похожи выбранные книги
  python3 graf.py --ids          те же книги + id событий (для правки events.txt)
  python3 graf.py --seed 5       другое зерно = другие книги
"""
import argparse, collections, itertools, os, random, re

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = 12                                   # решение PV 2026-12-22: 12 шагов = 12 карточек
STARTS = {'s_lie': 'klim', 's_debt': 'foma', 's_ring': 'dunya'}      # начало -> герой
ENDS = {'END_DR': 'сам стал драконом', 'END_K': 'корона', 'END_M': 'памятник'}
HOOK0 = {'s_lie': 'lie', 's_debt': 'debt', 's_ring': 'ring'}         # главный крючок каждого начала
MAX_WORDS = 24                               # потолок слов в карточке (PV: «должно быть короче»)

# Имена по падежам: n — кто, g — кого, d — кому, a — кого (вин.), i — кем; sex: m/f. Нужны render().
PEOPLE = {
    'klim':   dict(n='Клим', g='Клима', d='Климу', a='Клима', i='Климом', sex='m'),
    'foma':   dict(n='Фома', g='Фомы', d='Фоме', a='Фому', i='Фомой', sex='m'),
    'dunya':  dict(n='Дуня', g='Дуни', d='Дуне', a='Дуню', i='Дуней', sex='f'),
    'tishka': dict(n='Тишка', g='Тишки', d='Тишке', a='Тишку', i='Тишкой', sex='m'),
    'fedka':  dict(n='Федька', g='Федьки', d='Федьке', a='Федьку', i='Федькой', sex='m'),
    'rita':   dict(n='Рита', g='Риты', d='Рите', a='Риту', i='Ритой', sex='f'),
    'prohor': dict(n='Прохор', g='Прохора', d='Прохору', a='Прохора', i='Прохором', sex='m'),
}


def load_events(path=os.path.join(HERE, 'events.txt')):
    """events.txt -> список событий. «a/b» в «нужно» разворачивается в отдельные варианты того же id.
    Событие: id, step, need (факты-причины), ban (запрещённые факты), give, hooks (что обязано
    сработать позже), partner (кого вводит), text. Зовёт main; читает routes и render."""
    out = []
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        eid, step, need, give, text = [p.strip() for p in line.split('|', 4)]
        toks = need.split()
        ban = frozenset(t[1:] for t in toks if t[0] == '-')
        gives = give.split()
        partner = next((g[2:] for g in gives if g.startswith('K=')), None)
        gives = [g for g in gives if not g.startswith('K=')]
        base = dict(id=eid, step=int(step), ban=ban, partner=partner, text=text,
                    give=frozenset(g.lstrip('*') for g in gives),
                    hooks=frozenset(g[1:] for g in gives if g[0] == '*'))
        for combo in itertools.product(*[t.split('/') for t in toks if t[0] != '-']):
            out.append(dict(base, need=frozenset(combo)))
    return out


def forward_ok(route):
    """Проверка маршрута вперёд, от 1-й карточки к 12-й. Вход: список событий. Выход: True/False.
    1) у каждого события к его шагу есть все причины и нет запретов;
    2) каждый открытый крючок использован ПОЗЖЕ (иначе это ружьё, которое не выстрелило).
    Зовёт routes: поиск с конца не видит запретов и крючков, открытых «в нагрузку»."""
    facts = set()
    for i, e in enumerate(route):
        if not e['need'] <= facts or e['ban'] & facts:
            return False
        facts |= e['give']
        for h in e['hooks']:
            if not any(h in later['need'] for later in route[i + 1:]):
                return False
    return True


def routes(events, start, end):
    """Все маршруты от начала start к развязке end. Выход: список маршрутов (по 12 событий).
    Идём С КОНЦА: open_ — факты, которые ещё надо чем-то объяснить. На шаг берём только событие,
    которое даёт хотя бы один такой факт. Поэтому карточек «ни для чего» не бывает по построению:
    каждая нужна какой-то более поздней. Зовут pick_books и stats."""
    by = collections.defaultdict(list)
    for e in events:
        by[e['step']].append(e)
    found, seen = [], set()

    def back(step, open_, tail):
        if step == 0:
            ids = tuple(e['id'] for e in tail)
            if not open_ and ids not in seen and forward_ok(tail):
                seen.add(ids)            # один и тот же путь через разные «a/b» считаем один раз
                found.append(tail)
            return
        for e in by[step]:
            if step == 1 and e['id'] != start:
                continue
            if step == STEPS and end not in e['need']:
                continue
            if step < STEPS and not e['give'] & open_:
                continue
            back(step - 1, (open_ - e['give']) | e['need'], [e] + tail)

    back(STEPS, frozenset(), [])
    return found


def touches(route, hook):
    """Сколько карточек 3–11 двигают главный крючок начала. 0 = о нём забыли до финала (штраф в pick_books)."""
    return sum(hook in e['need'] for e in route[2:11])


def pick_books(events, seed):
    """По одной книге на каждую из 9 пар. Выход: {(начало, конец): маршрут}, {пара: число маршрутов}.
    Цена маршрута = сколько раз его события уже стоят в других книгах (квадрат, чтобы третий повтор был
    дороже второго) + 3, если главный крючок не двигался в середине. Число 3 ≈ цена трёх повторов.
    Несколько кругов: каждую книгу перевыбираем при остальных восьми, пока сумма падает.
    Качество текста тут НЕ оценивается: какая книга хорошая, решает PV."""
    rnd = random.Random(seed)
    pool = {(s, e): routes(events, s, e) for s in STARTS for e in ENDS}
    for r in pool.values():
        rnd.shuffle(r)
    books = {}
    for _ in range(6):
        for pair, rs in pool.items():
            if not rs:
                continue
            used = collections.Counter(e['id'] for p, b in books.items() if p != pair for e in b[2:11])
            books[pair] = min(rs, key=lambda r: sum(used[e['id']] ** 2 + used[e['id']] for e in r[2:11])
                              + (0 if touches(r, HOOK0[pair[0]]) else 3))
    return books, {p: len(r) for p, r in pool.items()}


def render(route):
    """Маршрут -> список из 12 готовых строк. Подставляет имена и род в {H…}/{K…}; больше текст не меняет."""
    who = {'H': PEOPLE[STARTS[route[0]['id']]]}
    who['K'] = next((PEOPLE[e['partner']] for e in route if e['partner']), None)

    def slot(m):
        p = who[m[1]]
        if m[3] is not None:                       # {H?он|она}
            return m[3] if p['sex'] == 'm' else m[4]
        return p[m[2] or 'n']                      # {H}, {H.g}

    return [re.sub(r'\{([HK])(?:\.(\w))?(?:\?([^|}]*)\|([^}]*))?\}', slot, e['text']) for e in route]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--ids', action='store_true')
    ap.add_argument('--stats', action='store_true')
    a = ap.parse_args()
    events = load_events()
    books, counts = pick_books(events, a.seed)
    if a.stats:
        ids = {e['id'] for e in events}
        print('событий:', len(ids), '| в книгах:', len({e['id'] for b in books.values() for e in b}))
        for p, n in counts.items():
            print(p[0], '->', ENDS[p[1]], ': маршрутов', n)
        mid = {p: {e['id'] for e in b[2:11]} for p, b in books.items()}
        over = sorted(((len(mid[x] & mid[y]), x, y) for x, y in itertools.combinations(mid, 2)), reverse=True)
        print('общих карточек середины (из 9) у пар книг: макс', over[0], 'среднее',
              round(sum(o[0] for o in over) / len(over), 2))
        print('чаще всего:', collections.Counter(i for m in mid.values() for i in m).most_common(8))
        print('ни в одном маршруте:', ids - {e['id'] for s in STARTS for t in ENDS
                                             for r in routes(events, s, t) for e in r})
        return
    for n, (p, b) in enumerate(books.items(), 1):
        print(f'\n{n}. {p[0]} -> {ENDS[p[1]]}')
        for i, (e, t) in enumerate(zip(b, render(b)), 1):
            words = len(re.findall(r'[\w-]+', t))
            print(f'{i}. {t}' + (f'   [{e["id"]}]' if a.ids else '') + (f' !!{words} слов' if words > MAX_WORDS else ''))


if __name__ == '__main__':
    main()
