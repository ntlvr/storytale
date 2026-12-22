"""Проверка пакета: сходятся ли все пары «начало × конец» и не одна ли это история.
Зовёт engine.load/build/tell. Запуск: python3 check.py [сколько полок]. Полка = все пары подряд с одним seed.
Печатает: сходимость, похожесть середин, типы ходов, бюджет понятности (PV: до 5 лиц, до 18 слов в пункте)."""
import re, sys, time
from collections import Counter
from multiprocessing import Pool
from itertools import combinations
import engine as E

pack, shelves = E.load(), int(sys.argv[1]) if len(sys.argv) > 1 else 30
pairs = [(s, e) for s in pack['начало'] for e in pack['конец']]
fail, long, crowd, same, kinds, seen, books, faces, bad, helper, t0 = Counter(), Counter(), Counter(), [], Counter(), set(), 0, Counter(), Counter(), Counter(), time.time()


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
            if n > (20 if k == 12 else 18):   # в финале две судьбы, героя и помощника
                long[k, st['line'][k]['id'], n] += 1
        # Имена: «Герой и Помощник» парой не больше двух раз; помощник назван на шагах 6–11 или у дела, и в 12.
        L, text = st['line'], E.tell(pack, st)
        h, c = (pack['лицо'][w]['имя'].split() for w in (L[1]['кто'][0], next(w for w in L[4]['кто'] if pack['лицо'].get(w, {}).get('роль'))))
        both = '|'.join(set(h)), '|'.join(set(c))
        pair = len(re.findall(r'\b(?:%s) и (?:%s)\b|\b(?:%s) и (?:%s)\b' % (*both, *both[::-1]), ' '.join(text)))
        if pair > 2:
            bad['пара имён больше 2 раз'] += 1
        if not re.search(r'\b(%s)\b' % both[1], ' '.join(text[5:11])):
            bad['помощник не назван на шагах 6–11'] += 1
        if not re.search(r'\b(%s)\b' % both[1], text[11]):
            bad['помощника нет в финале'] += 1
        if 'король' in L[2]['кто'] and not any('король' in L[k]['кто'] for k in range(3, 12)):
            bad['король позвал и больше не появился'] += 1
        helper[L[4]['id']] += 1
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
print('длиннее 18 слов (финал 20):', dict(long) or 'нет')
print('больше 5 лиц:', dict(crowd) or 'нет')
print('помощник, книг:', ', '.join(f'{k} {v}' for k, v in helper.most_common()))
print('судьбы и имена:', dict(bad) or 'всё чисто')
