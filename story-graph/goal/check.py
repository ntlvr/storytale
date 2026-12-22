#!/usr/bin/env python3
"""Проверки из ТЗ (раздел 6) для story.py. Ничего не чинит, только считает. Запуск: python3 check.py [сколько seed, по умолчанию 20].
Действия истории = id всех её строк, кроме беды и концовки: ходы героя, срывы из-за слабости, ответы задетых."""
import sys
from collections import Counter
from itertools import combinations
from multiprocessing import Pool
import story

N = int(sys.argv[1]) if len(sys.argv) > 1 else 20
w = story.World()
seqs, where, ends, bad = {}, {}, Counter(), []


def one(num):
    """Все seed одного начала (отдельный процесс). Выход: (начало, [(seed, строки или None, причина отказа)], возможные действия)."""
    out = []
    for sd in range(1, N + 1):
        try:
            out.append((sd, story.tell(w, num, sd)[0], ''))
        except SystemExit as e:
            out.append((sd, None, str(e)))
    can = {x.act.id for ps in w.memo.values() for p in ps for x in p}   # что вообще встречалось в деревьях этого начала
    return num, out, can


able = Counter()
for num, out, can in Pool().map(one, w.starts, chunksize=1):
    able.update(can)
    for sd, lines, why in out:
        if not lines:
            bad.append(why)
            continue
        body = lines[1:-1]
        seqs[num, sd] = tuple(l.id for l in body)
        assert all(l.uses and max(l.uses) < i for i, l in enumerate(body[1:], 3)), 'ход без причины'
        for l in body:
            where.setdefault(l.id, set()).add(num)
        ends[num, lines[-1].text.split('.')[0]] += 1
print('без решения:', bad or 'нет')
for num in w.starts:
    k = {s for (n, _), s in seqs.items() if n == num}
    print(f'начало {num}: разных последовательностей {len(k)} из {N}', dict((e, c) for (n, e), c in ends.items() if n == num))
def share(a, b):
    """Доля общих действий: от меньшего из двух наборов (строже, чем от общего числа)."""
    return len(set(a) & set(b)) / min(len(set(a)), len(set(b)))
for a, b in combinations(w.starts, 2):
    v = share(seqs[a, 1], seqs[b, 1])
    print(f'seed 1, начала {a} и {b}: общих действий {v:.0%}', '' if v <= .5 else '  БОЛЬШЕ ПОЛОВИНЫ')
al = [(share(x, y), x == y) for (a, _), x in seqs.items() for (b, _), y in seqs.items() if a < b]
print(f'все пары разных начал: {len(al)}, больше половины общих {sum(v > .5 for v, _ in al) / len(al):.1%}, одинаковых {sum(e for _, e in al)}')
print('возможны меньше чем в двух началах:', sorted(a.id for a in w.acts if 'npc' not in a.tags and able[a.id] < 2) or 'нет')
print('действия только в одном начале:', sorted(i for i, s in where.items() if len(s) < 2) or 'нет')
print('действия ни разу не встретились:', sorted({a.id for a in w.acts} - set(where)) or 'нет')
c = Counter(i for s in seqs.values() for i in set(s))
print('чаще всего:', ', '.join(f'{i} {n / len(seqs):.0%}' for i, n in c.most_common(9)))
