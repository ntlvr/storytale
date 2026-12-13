#!/usr/bin/env python3
"""Сборка прототипа «Битва на странице» в один HTML (для артефакта).

    python3 build.py              -> dist/bitva-na-stranice.html
    python3 build.py out.html     -> свой путь
    python3 build.py --check REF  -> собрать и сравнить с эталоном байт в байт

Состав: bitva/parts.txt (старая база по кускам, по порядку) + блок e2
(<style id="engine2-v131"> + <script id="engine2-v131-js">) из engine2/ и e2ui/.
"""
import json, os, re, sys, base64

R = os.path.dirname(os.path.abspath(__file__))
B, E, U = (os.path.join(R, d) for d in ('bitva', 'engine2', 'e2ui'))
rd = lambda *p: open(os.path.join(*p), encoding='utf-8').read()

def base():
    out = []
    for line in rd(B, 'parts.txt').splitlines():
        line = line.strip()
        if not line or line.startswith('#'): continue
        t = rd(B, line)
        # шрифты лежат бинарными файлами, в CSS — метка @@B64:путь@@
        t = re.sub(r'@@B64:([\w./-]+)@@', lambda m: base64.b64encode(open(os.path.join(B, m.group(1)), 'rb').read()).decode(), t)
        out.append(t)
    return ''.join(out)

def bundle():
    """Движок e2 как CommonJS-модули в одном IIFE -> window.E2."""
    pack, packD, invD = (json.loads(rd(E, f)) for f in ('fantasy-pack.json', 'detective-pack.json', 'detective-inv.json'))
    for P in (pack, packD):
        for x in P['hero']:
            if x.get('w') == 1: x.pop('w', None)
    js = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
    mods = [f"(function(module,exports){{\n{rd(E, n)}\n}})(__mk('./{n}'),__m['./{n}'].exports);" for n in ('battle.js', 'core.js', 'synopsis.js', 'score.js')]
    return ("/* v131: движок «Герой — Злодей — Автор», исходники project-files prototypes/engine2/ */\n(function(){\n"
            "const __m={'./fantasy-pack.json':{exports:" + js(pack) + "},'./detective-pack.json':{exports:" + js(packD)
            + "},'./detective-inv.json':{exports:" + js(invD) + "},'./fantasy-cast.json':{exports:{H:{},V:{},C:{},D:{}}}};\n"
            "const __mk=n=>(__m[n]={exports:{}}); const require=n=>__m[n].exports; require.main=null;\n"
            + "\n".join(mods)
            + "\nwindow.E2={run:__m['./core.js'].exports.run,FORMAT:__m['./core.js'].exports.FORMAT,syn:__m['./synopsis.js'].exports,score:__m['./score.js'].exports};\n})();\n")

CSS = ['mod.css', 'karta.css', 'ui2.css']
JS = ['adapter.js', 'fight.js', 'cards.js', 'handcards.js', 'karta.js', 'boylog.js', 'ui2.js', 'plan15.js']  # storyboard.js выключен (v142)

def e2block():
    return ('<style id="engine2-v131">\n' + ''.join(rd(U, f) for f in CSS) + '</style>\n<script id="engine2-v131-js">\n'
            + bundle().replace('</script', '<\\/script') + '\n' + '\n'.join(rd(U, f) for f in JS) + '</script>\n')

def build():
    return base() + e2block()

if __name__ == '__main__':
    a = sys.argv[1:]
    html = build()
    if a and a[0] == '--check':
        ref = open(a[1], encoding='utf-8').read()
        if ref == html: print('OK: совпадает байт в байт,', len(html), 'символов'); sys.exit(0)
        i = next((k for k, (x, y) in enumerate(zip(ref, html)) if x != y), min(len(ref), len(html)))
        print('РАЗЛИЧИЕ на символе', i, '\nэталон:', repr(ref[i-80:i+80]), '\nсборка:', repr(html[i-80:i+80])); sys.exit(1)
    out = a[0] if a else os.path.join(R, 'dist', 'bitva-na-stranice.html')
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, 'w', encoding='utf-8').write(html)
    print(out, len(html), 'символов')
