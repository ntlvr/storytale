#!/usr/bin/env python3
"""Замер схемы БЕЗ текстов: python3 check.py. Отвечает на три вопроса:
сколько из 400 пар старт–концовка сходится, сколько маршрутов у пары, насколько повторяется середина.
Середина — карточки 2..11 без подвоха (он по замыслу один на всех, его разнообразие даёт premise)."""
import itertools, random, statistics
from collections import Counter
from engine import Graph, load_moves, why, TWIST_STEP


def main():
    moves = load_moves()
    g = Graph(moves)
    starts = [m.id for m in g.by[1]]
    ends = [m.id for m in g.by[12]]
    n = {(s, e): g.count(s, e) for s in starts for e in ends}
    print(f'стартов {len(starts)}, концовок {len(ends)}, ходов между ними {len(moves) - len(starts) - len(ends)}')
    print('сошлось пар:', sum(v > 0 for v in n.values()), 'из', len(n))
    print('не сошлись:', [p for p, v in n.items() if not v])
    vals = sorted(n.values())
    print('маршрутов на пару: мин', vals[0], 'медиана', int(statistics.median(vals)), 'макс', vals[-1])
    print('концовки по бедности:', sorted((min(n[s, e] for s in starts), e) for e in ends)[:6])

    rnd = random.Random(1)
    for name, fresh in (('без памяти о прошлых книгах', None), ('с памятью', Counter())):
        books = {}
        for p in n:
            if n[p]:
                books[p] = g.sample(*p, rnd, fresh)
                if fresh is not None:
                    fresh.update(m.id for m in books[p][1:11])
        mid = {p: {m.id for i, m in enumerate(b, 1) if 1 < i < 12 and i != TWIST_STEP} for p, b in books.items()}
        over = [len(mid[a] & mid[b]) for a, b in itertools.combinations(mid, 2)]
        print(f'{name}: общих карточек середины из 9 — среднее {statistics.mean(over):.2f}, '
              f'доля пар книг с 7+ общими {sum(o >= 7 for o in over) / len(over):.2%}, '
              f'одинаковых середин {len(mid) - len({frozenset(x) for x in mid.values()})}')
        used = Counter(i for m in mid.values() for i in m)
        print('  чаще всего:', used.most_common(6), '\n  не встретились:', [m for m in moves if moves[m].step in range(2, 12) and m not in used])
        # самопроверка правил: у каждого крючка есть использование, у каждой карточки 2..12 есть причина
        for b in books.values():
            links = why(b)
            for i, m in enumerate(b, 1):
                assert all(any(f == h and a == i or f == h for a, c, f in links if c > i) for h in m.hooks), (i, m.id)
                assert i == 1 or any(c == i for a, c, f in links)


if __name__ == '__main__':
    main()
