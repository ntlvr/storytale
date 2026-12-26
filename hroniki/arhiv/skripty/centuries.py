"""Замеры столетий по ТЗ PV. Запуск из hroniki: python centuries.py 27.

Сравниваем с предшественником на тех же мирах. Оставляем по файлу на
зерно, чтобы сбой одного процесса не уничтожил уже готовые измерения.
Время включает построение и 1200 месяцев, исключает чтение и печать.
"""
import argparse
import csv
import gc
import json
import time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from packs.fantasy.courage21 import world
from run import digest

CONTROL = range(861601, 861621)
# Разные отложенные выборки, заранее фиксированы до настройки.
FRESH = {27: range(872001,872021), 28: range(883001,883021), 29: range(894001,894021),
         30: range(905001,905021), 31: range(916001,916021), 32: range(927001,927021),
         33: range(938001,938021), 34: range(949001,949021)}
CACHE = Path('__pycache__') / 'measures'


def measure(task):
    stage, seed = task
    gc.collect()
    start = time.perf_counter()
    w = world(seed, 100, stage)
    if stage>=32:
        from witness32 import observe
        observe(w)
    w.run()
    elapsed = time.perf_counter() - start
    last = w.rolls[-1]
    row = dict(seed=seed, stage=stage, seconds=round(elapsed, 4), named=last['named'],
               population=last['civil']+last['troops'], troops=last['troops'],
               cash=sum(x.money for x in w.p.values() if x.alive and not x.beast),
               treasury=sum(g.treasury for g in w.g.values()), duels=w.hits['win'],
               battles=w.hits['field_battle'], invasions=w.hits['invasion'],
               events=len(w.log)-1, digest=digest(w))
    if stage == 26 and seed in CONTROL:
        with open('checks26b/after.csv', encoding='utf-8-sig') as f:
            old = next(a for a in csv.DictReader(f) if int(a['seed'])==seed and a['stage']=='26')
        assert old['digest']==row['digest'], (seed,old['digest'],row['digest'])
    details = {}
    if stage >= 27:
        from witness27 import inspect_world
        details = inspect_world(w, row)
    (CACHE / f'{stage}-{seed}.json').write_text(
        json.dumps(dict(row=row,details=details),ensure_ascii=False), encoding='utf8')
    return seed, row['seconds']


def repeat(stage,seed):
    # Параллельные задачи делят процессор. Проверяем долгий век отдельно,
    # сохраняя и первый замер, и совпадение всей последовательности.
    path=CACHE/f'{stage}-{seed}.json'
    before=json.loads(path.read_text(encoding='utf8'))['row']
    print('Отдельно',stage,*measure((stage,seed)),flush=True)
    result=json.loads(path.read_text(encoding='utf8'))
    assert result['row']['digest']==before['digest']
    result['row']['parallel']=before['seconds']
    path.write_text(json.dumps(result,ensure_ascii=False),encoding='utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',type=int)
    parser.add_argument('--sample',type=int,help='Номер версии для отложенной выборки')
    parser.add_argument('--workers',type=int,default=3)
    parser.add_argument('--seeds',type=int,nargs='+')
    args = parser.parse_args()
    CACHE.mkdir(parents=True,exist_ok=True)
    seeds = args.seeds or (FRESH[args.sample] if args.sample else CONTROL)
    slow = []
    with ProcessPoolExecutor(args.workers) as pool:
        for result in pool.map(measure, [(args.stage,i) for i in seeds]):
            print(args.stage, *result, flush=True)
            if result[1]>20:
                slow.append(result[0])
    for seed in slow:
        repeat(args.stage,seed)
