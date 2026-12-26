"""Запуск без параметров: три мира, полка, доказательства, контроль и замеры.
Стандартная библиотека. Генерация не читает прежнюю выдачу. Время измеряется
до сериализации, чтобы размер диска и кодировка терминала не влияли на замер.
"""
from pathlib import Path
from hashlib import sha256
from random import Random
from time import perf_counter
import json
import sys

from packs.fantasy.base.world import World
from packs.fantasy.telling.russian import Reader,FIG,GOALS,REASONS
from sieve import search,via,FIGURES
from checks import audit,mechanics
from packs.fantasy.data import dictionary as pack

OUT=Path(__file__).resolve().parent/'out'


def dump(name,lines):
    text='\n'.join(lines)+'\n'
    (OUT/name).write_text(text,encoding='utf-8')
    return text


def raw(w):
    for e in w.log[1:]:
        yield json.dumps(vars(e),ensure_ascii=False,separators=(',',':'))


def digest(w):
    h=sha256()
    for line in raw(w):
        h.update((line+'\n').encode())
    return h.hexdigest()


def shelf(out):
    for i,c in enumerate(out,1):
        yield f'Хроника {i}'
        for j,(_,text) in enumerate(c.cards,1):
            yield f'{j}. {text}'
        yield ''


def seq(ids):
    return ' → '.join(map(str,ids))


def evidence(w,r,out):
    for i,c in enumerate(out,1):
        g=c.goal
        yield f'{i}. {r.names[g.owner]} (житель {g.owner}). {GOALS[g.key]}. {FIG[c.figure]}.'
        yield f'Якоря {g.start} и {g.end}. Уровни {g.level} → {g.final}.'
        main=via(w,g.start,g.first,g.end)
        yield 'Путь цели  '+seq(main)
        yield 'Фигура     '+seq(c.path)
        yield 'Карточки   '+' | '.join(', '.join(str(n) for n in ns) for ns,_ in c.cards)
        ids={j for ns,t in c.cards for j in ns}|set(main)|set(c.path)
        # Включаем прямые причины сжатых карточек и их боевые развилки.
        for n in tuple(ids):
            ids.update(w.log[n].refs)
        for n in tuple(ids):
            if w.log[n].kind=='win':
                ids.update(w.log[n].refs)
        for n in sorted(ids):
            e=w.log[n]
            text=r.event(n,g.owner,set())
            refs=', '.join(f'{k} ({REASONS.get(v,v)})' for k,v in e.refs.items())
            yield f'  №{n} · год {1+e.t//4}, сезон {1+e.t%4} · {pack.PLACES[e.loc]} · {text}'
            if refs:
                yield '    Причины  '+refs
            if e.kind=='win':
                yield '    Шанс нападающего {:.3%}, выпало {:.4f}'.format(e.delta['probability'],e.delta['roll'])
            if 'funds' in e.delta:
                yield '    Потрачены монеты  '+str(e.delta['funds'])+' (0 — накопления)'
        yield ''


def lives(w,r,out):
    """Выборка до просмотра биографий. Воспроизводимый независимый жребий.
    Интервалы берём равномерно из личных фактов, не ищем кульминацию.
    Не считаем всеобщую эпидемию действием каждого из жителей."""
    used={c.goal.owner for c in out}
    population=[i for i,x in w.p.items() if not x.beast and i not in used]
    sample=Random(w.seed).sample(population,5)
    for i in sample:
        x=w.p[i]
        facts=[e.id for e in w.log[1:] if i in (e.a,e.b,e.c)
               and (not x.death or e.id<=x.death)
               and e.kind not in ('win','need','legacy','news','peace','wish')]
        count=min(6,len(facts))
        ids=([facts[round(j*(len(facts)-1)/(count-1))] for j in range(count)]
             if count>1 else facts)
        label=r.role(i,i).capitalize()+' '+r.names[i]
        yield f'{label} (житель {i}, {len(facts)} личных событий)'
        if not facts:
            yield 'Личных событий в журнале нет.'
        for j,t in r.render(i,ids,dated=True):
            yield f'  Год {w.log[j].t//4+1}. {t} [№{j}]'
        yield ''


def compute(seed):
    start=perf_counter()
    w=World(seed,pack).run()
    sim=perf_counter()-start
    t=perf_counter()
    r=Reader(w)
    result=search(w,r)
    search_time=perf_counter()-t
    audit(w,result)
    out,one,two,freq,cs=result
    info=dict(seed=seed,events=len(w.log)-1,births=w.births,
              living=sum(x.alive and not x.beast for x in w.p.values()),
              first=len(one),second=len(two),first_people=len({g.owner for g in one}),
              second_people=len({g.owner for g in two}),progress=sum(g.final>g.level for g in one),
              fit=len({id(c.goal) for c in cs if c.cards}),figures=dict(freq),
              seconds=round(sim,3),search=round(search_time,3),sha256=digest(w))
    return w,r,out,info


def main():
    if hasattr(sys.stdout,'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    OUT.mkdir(exist_ok=True)
    mechanics()
    stats=[]
    for seed in (1,2,3):
        w,r,out,info=compute(seed)
        stats.append(info)
        if seed!=1:
            continue
        print(dump('20.txt',shelf(out)))
        dump('events.jsonl',raw(w))
        dump('goals.jsonl',(json.dumps(vars(g),ensure_ascii=False) for g in w.goals))
        dump('people.tsv',(f'{i}\t{r.names[i]}\t{r.role(i,0)}\t{x.born}\t{x.death}\t{x.odd}\t{x.dream}\t{x.fear}'
                           for i,x in w.p.items()))
        dump('proof.txt',evidence(w,r,out))
        print(dump('first3.txt',evidence(w,r,out[:3])))
        print(dump('control.txt',lives(w,r,out)))
    print(dump('stats.json',[json.dumps(stats,ensure_ascii=False,indent=2)]))
    # Проверяется весь журнал, и, отдельно, результат компрессии.
    w,r,out,repeat=compute(1)
    assert repeat['sha256']==stats[0]['sha256']
    assert (OUT/'20.txt').read_text(encoding='utf-8')=='\n'.join(shelf(out))+'\n'
    print('Все проверки пройдены. Повтор зерна 1 дал тот же журнал и те же карточки.')


if __name__=='__main__':
    main()
