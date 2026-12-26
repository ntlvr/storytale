"""Проверка мира на повторы: одно и то же решение, вещь или повод в каждой истории.

Зачем модуль. PV нашёл, что во всех историях один холод и один сундук, а ревью
этого не заметило: оно смотрело, правильны ли события, а не разные ли они.
Считает на живых мирах, без подложенных вещей, доли внутри каждой группы.

Запуск из папки hroniki:
    python -m packs.fantasy.repeats43 ЭТАП ЗЕРНО [ЗЕРНО ...]
Выход: таблица «группа → что встречается → доля» и пометка «ПОВТОР», если одно
занимает больше LIMIT. Работает с этапа 40: читает только журнал.
"""
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

LIMIT = .25        # больше четверти одинаковых — повтор (обещано PV 2026-12-26)
FEW = 12           # на меньшем числе случаев доля ничего не значит


def repeats(w):
    """Мир после run() → {группа: Counter}. Группы независимы, одно событие
    может попасть в несколько."""
    c=defaultdict(Counter)
    log=w.log
    # Кто что решил о вредной вещи: сосед (seek_property) или сам хозяин.
    for e in log[1:]:
        k,d=e.kind,e.delta
        if k=='place_state':
            c['что действует на село'][e.why]+=1
        elif k=='seek_property':
            motive=log[d['reason']]
            c['из-за чего берут вещь'][e.why]+=1
            c['что с ней хотят сделать'][d.get('plan','')]+=1
            c['ради какого свойства'][d['property']]+=1
            if motive.kind=='observe_property' and e.why=='fear':
                c['ответ на вредную вещь'][d.get('plan','')]+=1
                c['чего испугались'][motive.delta['observed']]+=1
                c['цепочка: испуг → ответ'][motive.delta['observed']+' → '+d.get('plan','')]+=1
        elif k=='threat_reply':
            c['ответ на дань и пошлину'][e.why]+=1
        elif k=='burden_choice':
            c['ответ на своё проклятие'][e.why]+=1
        elif k=='vow':
            c['клятвы'][e.why]+=1
        elif k=='insight43':
            c['ответ на вредную вещь'][d['plan']]+=1
            c['чего испугались'][e.why]+=1
            c['цепочка: испуг → ответ'][e.why+' → '+d['plan']]+=1
        elif k=='item_use':
            c['что стало с вещью'][e.why]+=1
        elif k in ('bury43','tame43'):
            c['что стало с вещью'][k[:-2]]+=1
        elif k=='item_change':
            c['что стало с вещью'][e.why]+=1
        elif k=='assembly':
            c['повод схода'][e.why]+=1
            c['чего требует сход'][d.get('step',d['blamed'])]+=1
        elif k=='devil_wrath' or k=='devil_answer' and e.why!='reclaim':
            c['ответ дьявола'][k+':'+e.why]+=1
        elif k=='wonder43':
            c['откуда вещи'][e.why]+=1
            c['свойство новой вещи'].update(d['props'])
    return c


def one(job):
    from .courage21 import world
    stage,seed=job
    w=world(seed,100,stage)
    w.run()
    return repeats(w)


def report(total):
    bad=[]
    for group,c in total.items():
        n=sum(c.values())
        top=', '.join(f'{k or "?"} {v} ({v/n:.0%})' for k,v in c.most_common(7))
        worst=c.most_common(1)[0]
        flag=n>=FEW and worst[1]/n>LIMIT
        if flag:
            bad.append((group,worst[0],worst[1]/n))
        print(f'{"ПОВТОР " if flag else "       "}{group} [{n}, разных {len(c)}]: {top}')
    return bad


if __name__=='__main__':
    stage,*seeds=map(int,sys.argv[1:])
    total=defaultdict(Counter)
    with ProcessPoolExecutor(4) as pool:
        for c in pool.map(one,[(stage,s) for s in seeds]):
            for k,v in c.items():
                total[k].update(v)
    report(total)
