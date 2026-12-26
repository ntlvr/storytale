"""Мир с чудом и без него: одна вещь меняет одно селение, всё прочее то же.

Запуск:  python3 bench42.py ЭТАП ЗЕРНО СКОЛЬКО ЛЕТ     (например 42 93550001 12 40)
Что делает. Для каждого зерна прогоняет варианты VARIANTS. В начале 11-го года
один и тот же житель одного и того же селения получает вещь `probe` с разными
свойствами. «без» — ничего, «пустяк» — бесполезный огонёк: он отделяет обычный
разброс (любая мелочь сдвигает кубики мира) от влияния чуда.
Что печатает. След вещи по ссылкам причин (event.refs): до скольких людей,
мест и видов событий он дошёл, и насколько селение разошлось с миром «без».
Связан с places/place.py (правила места) и things/holding.py (вещи).
"""
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from statistics import mean
from engine.runtime import YEAR
from packs.fantasy.things import properties as properties40
from packs.fantasy.base.courage import world

VARIANTS = {'без':None,'пустяк':('light',),'приманка':('gold','lure'),'холод':('cold',),'забвение':('forget',)}
START = 10       # год, когда появляется вещь
DEPTH = 14       # дальше стольких ссылок причину уже не считаем


def give_probe(w, props):
    """Выбрать селение и владельца одинаково во всех вариантах (контрольная
    сумма зерна, wits41.guess41). Выход: (селение, номер вещи или 0)."""
    loc = max((s.id for s in w.s.values() if len(w.targets(s.id)) >= 12), key=lambda i:w.guess41(i,'probe',0))
    x = min((y for i in w.targets(loc) if w.adult(y := w.p[i]) and not w.ruler(i) and not y.goods
             and w.local(y,loc) and w.t-y.born < 180), key=lambda y:w.guess41(y.id,'own',0))
    if props is None:
        return loc,0
    n = w.record('held',x.id,why='probe',item='probe')
    w.give('probe',x,n)
    return loc,w.goods40['probe'].origin


def run(args):
    """Один прогон. Выход: население селений по годам и след вещи."""
    stage,seed,years,name = args
    properties40.AURA['probe'] = VARIANTS[name] or ('light',)
    w = world(seed,years,stage)
    w.d.RELIC_PRICE.setdefault('probe',2000)
    people,state,month = {},{},w.month_start
    def step():
        if w.day == START*YEAR+30:
            state['loc'],state['thing'] = give_probe(w,VARIANTS[name])
        if state and w.day%YEAR == 330:
            people[w.day//YEAR-START] = len(w.s[state['loc']].people)
        month()
    w.month_start = step
    w.run()
    depth,who,where,kinds = {},set(),set(),Counter()
    if state['thing']:
        depth[state['thing']] = 0
        for e in w.log[state['thing']+1:]:
            back = [depth[n] for n in e.refs if depth.get(n,DEPTH) < DEPTH]
            if back:
                depth[e.id] = 1+min(back)
                who |= {e.a,e.b}
                where.add(e.loc)
                kinds[e.kind] += 1
    return seed,name,people,(len(who),len(where),len(kinds),kinds['assembly'],kinds['move'])


def main():
    stage,first,count,years = map(int,sys.argv[1:5])
    jobs = [(stage,s,years,v) for s in range(first,first+count) for v in VARIANTS]
    with ProcessPoolExecutor() as pool:
        done = {(s,v):(p,t) for s,v,p,t in pool.map(run,jobs)}
    for v in list(VARIANTS)[1:]:
        trail = [mean(c) for c in zip(*(done[s,v][1] for s in range(first,first+count)))]
        gap = [abs(done[s,v][0][y]-done[s,'без'][0][y]) for s in range(first,first+count) for y in range(4,11) if y in done[s,v][0]]
        print(f'{v:9} людей {trail[0]:.0f}, мест {trail[1]:.1f}, видов событий {trail[2]:.0f}, сходов {trail[3]:.1f}, '
              f'переездов {trail[4]:.0f}'
              + (f'; расхождение населения через 4-10 лет {mean(gap):.1f}' if gap else ''))


if __name__ == '__main__':
    main()
