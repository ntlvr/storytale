from pathlib import Path
from itertools import combinations
import re,json,hashlib
base=Path(__file__).resolve().parents[1]
def read(f):return (base/f).read_text(encoding='utf8')
def write(f,lines):(base/f).write_text('\n'.join(lines)+'\n',encoding='utf8')
g=json.loads(read('game/genres.json'))
cat=json.loads(read('checks/catalog.json'))
ids=[x['id'] for x in g if len(x['bases'])==1]
assert len(ids)==len(set(ids))==8 and len(g)==len({i['id'] for i in g})==36
assert {frozenset(x['bases']) for x in g if len(x['bases'])==2}==set(map(frozenset,combinations(ids,2)))
names={i['id']:i['ru'] for i in g}
rows=['# 36 жанров StoryTale','','8 основных и 28 пар. Названия из раздела 4.3 сводки проекта. Покрытие относится к локальной экономике, включая встроенный E2. Материалы гибридов старого движка сохраняем отдельно. Порядок жанров не создаёт дубль.','','|№|Название|Состав|В экономике|В E2|','|--:|---|---|---|---|']
for i,x in enumerate(g,1):
 n=x['ru']
 pair=' + '.join(names[k] for k in x['bases']) if len(x['bases'])==2 else 'Базовый'
 rows.append(f"|{i}|{n}|{pair}|{'Да' if n in cat['genres'] else '—'}|{'Да' if n in cat['e2'] else '—'}|")
write('docs/genres.md',rows)
out=['# Указатель исходников','','Строки относятся к снимкам reference. Список объявлений по тексту, включая вложенные функции. Повторения возможны.']
for f in sorted((base/'reference').rglob('*')):
 if not f.is_file() or f.suffix not in ('.lua','.html','.glsl','.pyw'):continue
 s=f.read_text(encoding='utf8')
 out+=['',f'## {f.relative_to(base).as_posix()}','',f'{len(s.splitlines())} строк · SHA256 `{hashlib.sha256(f.read_bytes()).hexdigest()}`','']
 for i,line in enumerate(s.splitlines(),1):
  for m in re.finditer(r'\b(?:function|def)\s+([\w.]+)\s*\(|\bconst\s+(\w+)\s*=\s*(?:\([^)]{0,70}\)|\w+)\s*=>',line):
   out.append(f"- {i} · `{m[1] or m[2]}`")
write('docs/index.md',out)
print('8 + 28 OK',len(out))
