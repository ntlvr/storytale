"""Частоты целых рассказов. Запуск из hroniki через python -m
packs.fantasy.search.chains.calibration. Контрольных миров здесь нет.
"""
import json
from collections import Counter
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

from ...base.courage import world
from ..endings.history import initial
from .search import search

SERIES=range(45000001,45000013)
TABLE=Path(__file__).with_name('patterns.json')


def count(seed):
    w=world(seed,100)
    start=initial(w)
    w.run()
    return search(w,{},start=start)[2]


def save(rows):
    # Один рисунок на одно исходное решение. Несколько маршрутов
    # до одного исхода и несколько положений поворота не плодят копий.
    total=sum(rows,Counter())
    pairs=sorted(total.items(),key=lambda p:(-p[1],p[0]))
    TABLE.write_text(json.dumps(pairs,ensure_ascii=False,indent=1)+'\n',
                     encoding='utf8',newline='\n')


def read():
    return {tuple(p):n for p,n in json.loads(TABLE.read_text(encoding='utf8'))}


if __name__=='__main__':
    # Число процессов ограничивает расход памяти, не влияет на порядок.
    with ProcessPoolExecutor(6) as pool:
        save(pool.map(count,SERIES))
