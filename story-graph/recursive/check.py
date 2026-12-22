"""Проверка пакета: сходятся ли все пары «начало × конец» и не одна ли это история.
Зовёт engine.load/build/tell. Запуск: python3 check.py [сколько полок]. Полка = все пары подряд с одним seed.
Печатает: сходимость, похожесть середин, типы ходов, бюджет понятности (PV: до 5 лиц, до 18 слов в пункте)."""
import sys, time
from collections import Counter
from multiprocessing import Pool
from itertools import combinations
import engine as E

pack, shelves = E.load(), int(sys.argv[1]) if len(sys.argv) > 1 else 30
pairs = [(s, e) for s in pack['начало'] for e in pack['конец']]
fail, long, crowd, same, kinds, seen, books, faces, t0 = Counter(), Counter(), Counter(), [], Counter(), set(), 0, Counter(), time.time()


def make(seed):
    """Одна полка: все пары подряд с общей памятью о повторах. Полки независимы, поэтому считаются параллельно."""
    used = {}
    return [(s, e, E.build(pack, s, e, seed, used)) for s, e in pairs]


with Pool() as pool:
    done = pool.map(make, range(1, shelves + 1), 1)
for seed, books_of in enumerate(done, 1):
    shelf = []
    for s, e, st in books_of:
        if not st:
            fail[s, e] += 1
            continue
        books += 1
        ids = [st['line'][k]['id'] for k in range(2, E.LAST)]
        shelf.append((s, e, set(ids)))
        seen.add(tuple(ids))
        kinds.update({st['line'][k]['вид'] for k in range(2, E.LAST)})
        for k, t in enumerate(E.tell(pack, st), 1):
            n = len([w for w in t.split() if any(c.isalpha() for c in w)])
            if n > 18:
                long[k, st['line'][k]['id'], n] += 1
        faces.update({w for k in range(2, E.LAST) for w in st['line'][k]['кто']})
        who = {w for x in st['line'].values() for w in x['кто']}
        if len(who) > 5:
            crowd[tuple(sorted(who))] += 1
    for a, b in combinations(shelf, 2):
        same.append((len(a[2] & b[2]), seed, a[:2], b[:2]))
print(f'книг {books}, не сошлось {dict(fail) or 0}, {time.time() - t0:.1f} с')
print('разных середин', len(seen))
first = [x[0] for x in same if x[1] == 1]
print('общих событий из 10 у двух книг полки: первая полка в среднем %.1f, максимум %d; все полки в среднем %.1f, максимум %d'
      % (sum(first) / len(first), max(first), sum(x[0] for x in same) / len(same), max(x[0] for x in same)))
print('тип хода, в какой доле книг:', ', '.join(f'{k} {v * 100 // books}%' for k, v in kinds.most_common()))
print('лицо, в какой доле книг:', ', '.join(f'{k} {v * 100 // books}%' for k, v in faces.most_common()))
print('длиннее 18 слов:', dict(long) or 'нет')
print('больше 5 лиц:', dict(crowd) or 'нет')
