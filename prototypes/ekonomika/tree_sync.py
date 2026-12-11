#!/usr/bin/env python3
"""Дерево умений для игры: база редактора (prototypes/derevo/tree.json) + правки PV (prototypes/derevo/edits.json,
снимок db-коллекции `edits` редактора) -> prototypes/ekonomika/skill-tree.json. Сборка build.py вшивает его вместо @@TREE@@.

    python3 prototypes/ekonomika/tree_sync.py

Правила слияния как в редакторе: правка поверх базы, neu = новый узел, del = убран, r "-"/"~" = корень/отцеплен,
rq "all" = нужны все родители, f = развилка «или» (узлы с f у одного родителя в одной ветке взаимоисключающие).
"""
import json, os
D = os.path.dirname(os.path.abspath(__file__))
DV = os.path.join(D, '..', 'derevo')
rd = lambda p: json.load(open(p, encoding='utf-8'))
T, E = rd(os.path.join(DV, 'tree.json')), rd(os.path.join(DV, 'edits.json'))
E.pop('_', None)
FIELDS = ('b', 'n', 'd', 'c', 'mx', 'k', 't', 'r', 'rq', 'f', 'tg', 'note', 'x', 'y')
base = {n['id']: n for n in T['nodes']}
ids = [n['id'] for n in T['nodes']] + [k for k, v in E.items() if v.get('neu') and k not in base]
out = []
for i in ids:
    e = E.get(i, {})
    if e.get('del'): continue
    o = dict(base.get(i, {}))
    for k in FIELDS:
        if e.get(k) not in (None, ''): o[k] = e[k]
    r = o.get('r')
    o['r'] = [] if r in (None, '-', '~') else [p for p in r.split(',') if p]
    for k in ('f', 'tg'):
        if o.get(k) == '-': o.pop(k)
    if o.get('rq') != 'all' or len(o['r']) < 2: o.pop('rq', None)
    o['mx'] = int(o.get('mx') or 1); o['k'] = int(o.get('k') or 0); o['c'] = int(o.get('c') or 1)
    for k in ('lv', 't', 'neu', 'at', 'del'): o.pop(k, None)
    o['id'] = i
    out.append({k: o[k] for k in ['id', 'b', 'n', 'd', 'c', 'mx', 'k', 'r', 'rq', 'f', 'tg', 'note', 'x', 'y'] if k in o})
live = {n['id'] for n in out}
for n in out: n['r'] = [p for p in n['r'] if p in live]
hubs = {k[4:]: [v['x'], v['y']] for k, v in E.items() if k.startswith('hub_') and 'x' in v}
res = {'branches': T['branches'], 'genres': T['genres'], 'hubs': hubs, 'nodes': out}
p = os.path.join(D, 'skill-tree.json')
json.dump(res, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
from collections import Counter
print('skill-tree.json:', len(out), 'узлов', dict(Counter(n['b'] for n in out)))
