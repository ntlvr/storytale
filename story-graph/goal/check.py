#!/usr/bin/env python3
"""Проверки историй из story.py. Ничего не чинит, только считает. Запуск: python3 check.py [сколько seed, по умолчанию 20].
Действия истории = id шагов 4–8, 10, 11 (шаги 1, 2 заданы началом, 3 зависит от 11, 9 — итог 8, 12 — итог 11)."""
import sys
from collections import Counter
from itertools import combinations
from multiprocessing import Pool
import story

N = int(sys.argv[1]) if len(sys.argv) > 1 else 20
w = story.World()
BODY = [3, 4, 5, 6, 7, 9, 10]


def one(num):
    """Все seed одного начала (отдельный процесс). Выход: (начало, [(seed, строки, исход, черновик, отказ)], возможные действия)."""
    out = []
    for sd in range(1, N + 1):
        try:
            lines, end, _, _, n, _ = story.tell(w, num, sd)
            out.append((sd, lines, end, n, ''))
        except SystemExit as e:
            out.append((sd, None, '', 0, str(e)))
    return num, out, {x.act.id for ps in w.memo.values() for p in ps for x in p}


def share(a, b):
    """Доля общих действий от меньшего из двух наборов."""
    return len(set(a) & set(b)) / min(len(set(a)), len(set(b)))


seqs, texts, able, slot = {}, {}, Counter(), {i: Counter() for i in BODY}
for num, out, can in Pool().map(one, w.starts, chunksize=1):
    able.update(can)
    ends = Counter()
    for sd, lines, end, n, why in out:
        if not lines:
            print(why[:200])
            continue
        assert len(lines) == 12 and all(l.uses and max(l.uses) < i for i, l in enumerate(lines, 1) if i not in (1, 4)), 'ход без причины'
        assert all('{' not in l.text for l in lines), 'незаполненная подстановка'
        seqs[num, sd] = tuple(lines[i].id for i in BODY)
        texts[num, sd] = '\n'.join(l.text for l in lines)
        ends[end] += 1
        for i in BODY:
            slot[i][lines[i].id] += 1
    k = {s for (n, _), s in seqs.items() if n == num}
    print(f'начало {num}: разных цепочек действий {len(k)} из {N}, исходы {dict(ends)}')
for a, b in combinations(w.starts, 2):
    if (a, 1) in seqs and (b, 1) in seqs and share(seqs[a, 1], seqs[b, 1]) > .5:
        print(f'seed 1, начала {a} и {b}: общих действий больше половины')
al = [share(x, y) for (a, _), x in seqs.items() for (b, _), y in seqs.items() if a < b]
print(f'пары историй с разными началами: {len(al)}, больше половины общих действий у {sum(v > .5 for v in al) / len(al):.1%}')
print('возможны меньше чем в двух началах:', sorted(a.id for a in w.acts if able[a.id] < 2) or 'нет')
for i in BODY:
    print(f'шаг {i + 1}:', ', '.join(f'{k} {n / len(seqs):.0%}' for k, n in slot[i].most_common()))
print('самая длинная фраза, слов:', max(len(l.split()) for t in texts.values() for l in t.split('\n')))
