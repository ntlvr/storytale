#!/usr/bin/env python3
"""TODO-derevo.md из кода дерева (src/js/04e-tree.js: TSTUB, TPART) и skill-tree.json.
    python3 prototypes/ekonomika/tree_todo.py"""
import re, json, os
from collections import defaultdict
D = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(D, 'src/js/04e-tree.js'), encoding='utf-8').read()
T = json.load(open(os.path.join(D, 'skill-tree.json'), encoding='utf-8'))
NM = {n['id']: n for n in T['nodes']}; BR = {b['id']: b['n'] for b in T['branches']}
MAIN = ['craft', 'read', 'life', 'home', 'market', 'fame']
def obj(name):
    body = s[s.index('const %s={' % name):]; body = body[:body.index('};')]
    return re.findall(r"(\w+):'([^']*)'", body)
st, pt = obj('TSTUB'), obj('TPART')
opn = re.findall(r"'([^']*)'", s[0:0])  # заглушка
ui = open(os.path.join(D, 'src/ui/04c-tree.js'), encoding='utf-8').read()
body = ui[ui.index('const TODO_OPEN=['):]; body = body[:body.index('];')]
opn = re.findall(r"'([^']*)'", body)
out = ['# Дерево умений в прототипе экономики: заглушки и TODO', '',
 'Генерируется `python3 prototypes/ekonomika/tree_todo.py` из кода (`src/js/04e-tree.js`: TSTUB — заглушки, TPART — упрощено; `src/ui/04c-tree.js`: TODO_OPEN). В игре то же — кнопка «Заглушки и TODO» на вкладке «Автор → Умения».', '',
 '## Как устроено',
 '- Узлы, цены, развилки — из редактора дерева: `prototypes/derevo/tree.json` + снимок правок PV `prototypes/derevo/edits.json` → `python3 prototypes/ekonomika/tree_sync.py` → `skill-tree.json` → `build.py` вшивает вместо `@@TREE@@`.',
 '- Свежие правки PV из редактора: снять db-коллекцию `edits` артефакта редактора в `edits.json`, затем tree_sync.py, tree_todo.py и build.py.',
 '- Очки: 1 за уровень автора (макс. 99, кривая `ALV_XP`/`ALV_P` в 04e-tree.js). Опыт автора = весь опыт навыков. Разум: 33% на 2 очка за уровень, за прошлые уровни бросок при взятии.',
 '- Развилки: узлы с буквой у одного родителя в одной ветке взаимоисключающие (как в редакторе). Заглушки покупаются (нужны как проход), эффекта нет.', '',
 '## Заглушки (механики в прототипе нет)']
g = defaultdict(list)
for i, t in st: g[NM[i]['b']].append(f'- **{NM[i]["n"]}** — {t}')
for b in MAIN:
    if g[b]: out += [f'### {BR[b]}'] + g[b]
out += ['', '## Упрощено (работает, но не во всём как в описании)'] + [f'- **{NM[i]["n"]}** — {t}' for i, t in pt]
out += ['', '## Открытые вопросы (не трогал)'] + ['- ' + x for x in opn]
out += ['', f'Узлов в 6 ветках: {sum(1 for n in T["nodes"] if n["b"] in MAIN)}, заглушек {len(st)}, упрощено {len(pt)}. Жанровые ветки ({sum(1 for n in T["nodes"] if n["b"] not in MAIN)} узлов) — заглушка целиком.']
open(os.path.join(D, 'TODO-derevo.md'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print('TODO-derevo.md:', len(st), 'заглушек,', len(pt), 'упрощено')
