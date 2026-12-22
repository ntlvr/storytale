#!/usr/bin/env python3
"""Проверка пакета и ядра. Берёт World, plans, play, tell, shelf из engine.py, печатает цифры.

1. Полнота: у каждого существа есть умение каждого героя и последствие, у каждого слуха есть исход.
2. Все истории, какие вообще возможны, собираются в 12 строк без дыр и лишних скобок.
3. Полки по 5 книг: сколько общих фраз у соседних книг и какие формы выпадают.
Запуск: python3 check.py"""
from collections import Counter
from itertools import combinations

from engine import World, plans, play, shape, shelf, tell

w = World()
for b in w.kind['beast']:
    for h in w.kind['hero']:
        assert f'skill.{b}.{h}' in w.txt and f'after.{b}.{h}' in w.txt, (b, h)
    for x in w.under(f'rumor.{b}'):
        assert w.sign.get(f'use.{b}.{x}') in ('+', '-'), (b, x)
    assert f'back.{b}' in w.txt and f'arrive.{b}' in w.txt, b

total, forms, long, fixes = Counter(), Counter(), Counter(), Counter()
for h in w.kind['hero']:
    for g in w.kind['goal']:
        for p in plans(w, h, g):
            for s in play(w, p):
                out = tell(w, s)
                assert len(out) == 12
                for i, line in enumerate(out, 1):
                    assert not set('{}[]|') & set(line) and '  ' not in line, line
                    long[i] = max(long[i], len(line.split()))
                total[h, g] += 1
                forms[shape(s)] += 1
                fixes[s['helper']] += 1
print('историй всего', sum(total.values()), 'на пару герой+цель от', min(total.values()), 'до', max(total.values()))
print('формы', dict(forms), '\nпомощники', dict(fixes), '\nсамая длинная карточка, слов', dict(long))

same, pairs, seen = Counter(), 0, Counter()
for seed in range(200):
    books = shelf(w, seed, 5)
    seen.update(shape(s) for s in books)
    for a, b in combinations([tell(w, s) for s in books], 2):
        same[len(set(a) & set(b))] += 1
        pairs += 1
print('одинаковых карточек у двух книг одной полки', {k: f'{v / pairs:.0%}' for k, v in sorted(same.items())})
print('формы на полках', dict(seen))
