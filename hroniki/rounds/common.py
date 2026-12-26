"""Общие для кругов поиска вещи: кэш миров, чтение и запись, счёт в несколько потоков.

Цикл: `generate` считает мир и кладёт журнал в rounds/__pycache__/corpus, `fetch`
достаёт его, скрипт круга (round242 … round245) выбирает книги и пишет выпуск в
свою папку checks24x. Старые выпуски построены на прежних мирах, сегодня те же
зёрна дадут другие истории.
"""
from pathlib import Path
import json,gc,zlib,pickle
from concurrent.futures import ProcessPoolExecutor,as_completed
from types import SimpleNamespace
from engine.journal import digest

ROOT=Path(__file__).resolve().parent
TEMP=ROOT/'__pycache__'/'corpus'


def read(p):
    return json.loads(p.read_bytes())


def save(p,d):
    p.write_text(d if isinstance(d,str) else json.dumps(d,ensure_ascii=False,indent=1),encoding='utf8')


def cached(key):
    return TEMP/('%d-%d.bin'%key)


def fetch(key):
    """Журнал мира из кэша. Перед этим нужен запуск круга со словом cache."""
    return pickle.loads(zlib.decompress(cached(key).read_bytes()))


def generate(pair):
    """Посчитать мир и сохранить его журнал в кэш. Вход: ((23,зерно),(лет,'')). Выход: число событий.
    Число 23 в ключе — имя кэша, а не версия мира: мир всегда нынешний."""
    key,(years,_)=pair
    if cached(key).exists():
        return
    gc.collect()
    from packs.fantasy.base.courage import world
    from packs.fantasy.telling.russian import Reader
    stage,seed=key
    w=world(seed,years)
    w.run()
    check=digest(w)
    names=Reader(w).names
    people={i:SimpleNamespace(id=i,name=names[i],female=x.female,job="" if x.job is None else w.d.JOBS[x.job][x.female],
                  parents=x.parents,born=x.born,death=x.death,beast=x.beast)
            for i,x in w.p.items()}
    sample=SimpleNamespace(seed=seed,stage=stage,log=w.log,p=people,checksum=check)
    blob=pickle.dumps(sample,protocol=5)
    cached(key).write_bytes(zlib.compress(blob,1))
    return len(w.log)


def batch(work,jobs,workers):
    with ProcessPoolExecutor(workers) as pool:
        pending={pool.submit(work,item):item for item in jobs}
        for f in as_completed(pending):
            try:
                yield pending[f],f.result()
            except Exception:
                import traceback
                print(traceback.format_exc(),flush=True)
                raise
