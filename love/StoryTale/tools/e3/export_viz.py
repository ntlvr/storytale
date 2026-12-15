"""Выгрузка историй E3 для визуализатора графов (tools/e3/viz/index.html).

Зачем: артефакт-визуализатор не запускает Lua в браузере, он рисует истории, которые
посчитал настоящий движок (те же модули room/sim/e3*.lua, что в игре и на стенде e3.py).
Связи: e3.py (класс Lua, decode, VER) → run(паспорт, развилки, формат, версия) из lab.lua →
полный снимок истории v → сжатый словарь (только поля, нужные рисунку и всплывающему окну).

Запуск (из love/E3 после python3 love/StoryTale/tools/build_e3.py):
    python3 export_viz.py [выход.json]        # по умолчанию viz-stories.json рядом
Набор: 5 миров × 6 зёрен × 4 набора навыков × 2 пути развилок = 240 историй
(пути из вариантов 1–2, чтобы у всех наборов навыков были одни и те же пути).
"""
import json, sys, random
import e3

SEEDS = 6                     # зёрен на мир
SKILLS = [                    # наборы навыков: К, С(южет), П(ерсонажи), Д, Ст — как в e3.py --skills
    ('слабый 20', [20]*5),
    ('средний 50', [50]*5),
    ('сильный 90', [90]*5),
    ('Сюжет и Персонажи', [40, 85, 80, 40, 40]),
]
PATHS = 2                     # сколько разных путей развилок на паспорт

# Поля узла, которые нужны рисунку и окошку (остальное — внутренняя кухня движка).
NODE = ('id','kind','who','title','body','why','status','card','act','tick','coin','foiled',
        'others','backup','party','prep','reactKind','sacrifice','helped','trapped','tier',
        'web','line','crew')
EDGE = ('from','to','kind','label','route','active','layer')

def slim(v, label, path):
    cards = {c['event']: c for c in v['cards']}
    nodes = []
    for n in v['nodes']:
        m = {k: n[k] for k in NODE if k in n and n[k] not in (None, False)}
        c = cards.get(n['id'])
        if c:   # карточка рукописи: вода и редкость приходят из e3result
            m['water'] = bool(c.get('water')); m['rar'] = c.get('tier'); m['value'] = c.get('value')
        nodes.append(m)
    return {
        'title': v['title'], 'ending': v['ending'], 'genre': e3.GENRES[v['args'][0]-1],
        'seed': v['args'][1], 'skills': label, 'path': path,
        'score': round(v['score']['total'], 1), 'final': v.get('final'),
        'route': v.get('route', []), 'syn': v.get('syn', []),
        'nodes': nodes, 'edges': [{k: e[k] for k in EDGE if k in e} for e in v['edges']],
    }

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'viz-stories.json'
    lua = e3.Lua(); rnd = random.Random(15122026); res = []
    for g in range(1, 6):
        for s in range(SEEDS):
            seed = rnd.randint(1, 99999)
            # одни и те же кандидаты путей для всех наборов навыков: в режиме сравнения
            # визуализатор показывает тот же мир, то же зерно и тот же путь развилок
            cands = list(dict.fromkeys(''.join(rnd.choice('12') for _ in range(3)) for _ in range(12)))
            cands += [c for c in ('111', '222', '121', '212') if c not in cands]
            for label, sk in SKILLS:
                sk = sk*5 if len(sk) == 1 else sk
                prefix = ','.join(map(str, [g, seed, *sk]))
                done = set()
                for path in cands:
                    if len(done) >= PATHS: break
                    try:
                        v = e3.decode(lua.eval(f"return run({prefix},'{path}','open',{e3.VER})"))
                    except RuntimeError as exc:
                        if 'invalid E3 choice' in str(exc): continue   # в развилке нет третьей карты
                        raise
                    done.add(path); res.append(slim(v, label, path))
    json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(out, len(res), 'историй')

if __name__ == '__main__':
    main()
