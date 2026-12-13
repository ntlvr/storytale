#!/usr/bin/env python3
"""Сборка текстового прототипа экономики в один HTML (для артефакта).

    python3 prototypes/ekonomika/build.py              -> dist/ekonomika.html
    python3 prototypes/ekonomika/build.py out.html     -> свой путь
    python3 prototypes/ekonomika/build.py --check REF  -> собрать и сравнить с эталоном байт в байт

Состав: src/parts.txt (куски по порядку). Карточки автора берутся из author-cards.json
и вшиваются вместо метки @@AC@@ (между /*AC*/…/*/AC*/) компактным JSON.
Движок e2 (engine2/: battle.js, core.js, synopsis.js + пакеты жанров) и e2-cast.json (каст жанров,
выгружается tools/sim/e2_cast_dump.js из сборки битвы) вшиваются вместо метки @@E2@@.
"""
import json, os, sys

D = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(D, 'src')
OUT = os.path.join(D, '..', '..', 'dist', 'ekonomika.html')
rd = lambda p: open(p, encoding='utf-8').read()

E2 = os.path.join(D, '..', '..', 'engine2')
cj = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))

def e2bundle():
    """Движок e2 как CommonJS-модули в одном выражении -> {run, FORMAT, syn, cast}."""
    j = {f: json.loads(rd(os.path.join(E2, f))) for f in ('fantasy-pack.json', 'detective-pack.json', 'detective-inv.json')}
    for f in ('fantasy-pack.json', 'detective-pack.json'):
        for x in j[f]['hero']:
            if x.get('w') == 1: x.pop('w', None)
    mods = [f"(function(module,exports){{\n{rd(os.path.join(E2, n))}\n}})(__mk('./{n}'),__m['./{n}'].exports);" for n in ('battle.js', 'core.js', 'synopsis.js', 'score.js')]
    m = ','.join(f"'./{f}':{{exports:{cj(o)}}}" for f, o in j.items())
    return ("(function(){\nconst __m={" + m + ",'./fantasy-cast.json':{exports:{H:{},V:{},C:{},D:{}}}};\n"
            "const __mk=n=>(__m[n]={exports:{}}); const require=n=>__m[n].exports; require.main=null;\n"
            + "\n".join(mods)
            + "\nconst c=__m['./core.js'].exports;return {run:c.run,FORMAT:c.FORMAT,syn:__m['./synopsis.js'].exports,score:__m['./score.js'].exports,cast:"
            + cj(json.loads(rd(os.path.join(D, 'e2-cast.json')))) + "};\n})()").replace('</script', '<\\/script')

def build():
    ac = json.dumps(json.loads(rd(os.path.join(D, 'author-cards.json'))), ensure_ascii=False, separators=(',', ':'))
    out = []
    for line in rd(os.path.join(SRC, 'parts.txt')).splitlines():
        line = line.strip()
        if line and not line.startswith('#'): out.append(rd(os.path.join(SRC, line)))
    html = ''.join(out)
    assert html.count('@@AC@@') == 1, 'метка @@AC@@ должна быть ровно одна'
    assert html.count('@@E2@@') == 1, 'метка @@E2@@ должна быть ровно одна'
    assert html.count('@@TREE@@') == 1, 'метка @@TREE@@ должна быть ровно одна'
    tree = json.dumps(json.loads(rd(os.path.join(D, 'skill-tree.json'))), ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    assert html.count('@@TLAY@@') == 1, 'метка @@TLAY@@ должна быть ровно одна'
    tlay = json.dumps(json.loads(rd(os.path.join(D, 'tree-layout.json'))), ensure_ascii=False, separators=(',', ':'))
    return html.replace('@@TLAY@@', tlay).replace('@@AC@@', ac).replace('@@TREE@@', tree).replace('@@E2@@', e2bundle())

if __name__ == '__main__':
    a = sys.argv[1:]
    html = build()
    if a and a[0] == '--check':
        ref = rd(a[1])
        if ref == html: print('OK: совпадает байт в байт,', len(html), 'символов'); sys.exit(0)
        i = next((k for k, (x, y) in enumerate(zip(ref, html)) if x != y), min(len(ref), len(html)))
        print('РАЗЛИЧИЕ на символе', i, '\nэталон:', repr(ref[i-80:i+80]), '\nсборка:', repr(html[i-80:i+80])); sys.exit(1)
    out = os.path.abspath(a[0] if a else OUT)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8', newline='').write(html)
    print('собрано:', out, len(html), 'символов')
