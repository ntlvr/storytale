#!/usr/bin/env python3
"""Проверка пакета и ядра. Перебирает ВСЕ истории, какие возможны, и требует бюджет PV (шапка pack.txt).

Берёт из engine.py World, plans, play, tell, cast, shelf. Бюджет меряется по готовому тексту, а не по плану:
лишнее существо или вещь в самой фразе тоже считается нарушением. Запуск: python3 check.py"""
from collections import Counter

from engine import World, cast, plans, play, shelf, tell

MAX_WORDS, MAX_MEAN, MAX_CAST = 18, 14, 5  # бюджет: слов в пункте, слов в среднем, действующих лиц
w = World()


def words(line):
    """Число слов: тире и прочие знаки отдельно не считаются."""
    return sum(any(c.isalpha() for c in x) for x in line.split())


def stem(name):
    """Основа имени, по которой его видно в любом падеже: «водяного» и «водяной» -> «водян»."""
    return name.lower()[:max(3, len(name) - 2)]


bad, n, means, forms = Counter(), 0, [], Counter()
names = {i: stem(w.ent[i][1][0]) for k in ('beast', 'helper', 'thing', 'hero') for i in w.kind[k]}
for h in w.kind['hero']:
    for z in w.kind['goal']:
        for p in plans(w, h, z):
            for s in play(w, p):
                out = tell(w, s)
                n += 1
                forms[s['kind']] += 1
                people, things = cast(s)
                if len(people) > MAX_CAST or len(things) > 1 or len(out) != 12:
                    bad['состав', h] += 1
                size = [words(x) for x in out]
                means.append(sum(size) / 12)
                if means[-1] > MAX_MEAN:
                    bad['среднее', h] += 1
                for i, line in enumerate(out, 1):
                    if size[i - 1] > MAX_WORDS:
                        bad['длинно', line] += 1
                    if set('{}[]|') & set(line) or '  ' in line:
                        bad['дыра', line] += 1
                    low = [t.strip('«».,!?:—') for t in line.lower().split()]
                    for i2, st in names.items():
                        if i2 not in people | things and any(t.startswith(st) for t in low):
                            bad['чужой', i2, line] += 1
print('историй', n, dict(forms), 'слов на пункт: в среднем', round(sum(means) / n, 1), 'максимум по книге', round(max(means), 1))
for k, v in bad.most_common(40):
    print('НАРУШЕНИЕ', v, *k)
rep = Counter()
for seed in range(20):
    b = shelf(w, seed, 5)
    rep[len({s['foe'] for s in b})] += 1
print('разных главных противников на 5 книг', dict(rep))
raise SystemExit(bool(bad))
