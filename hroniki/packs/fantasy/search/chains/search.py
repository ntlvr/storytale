"""Сбор пригодных объяснений и оценка целой цепочки, без рангов круга 1."""
from collections import Counter
from dataclasses import dataclass
from modules.chains import routes, responses, closure
from .facts import Journal, roles, aims, admissible
from .telling import compose, describe


@dataclass(frozen=True)
class Story:
    seed: int
    ids: tuple
    pivot: int
    decision: int
    replies: tuple
    cards: tuple
    title: str
    pattern: tuple
    locks: frozenset
    long: bool
    rank: tuple

    @property
    def strong(self):
        # Пять — нижняя граница отмены своего достижения в closure.
        # Одного тяжёлого ущерба постороннему для отбора мало.
        return self.rank[0]>=5


def branch(ctx,g,path):
    """Желание и цена часто выходят разными рёбрами из решения.
    Возвращаем прямое подтверждение полученного до наступления платы.
    """
    ids=set(path)
    for j in path[:-1]:
        f=g.facts[j]
        # Цена и рана бывают записаны сбоку от основного пути.
        # Не подставляем их как причину ответа. Они лишь уточняют цену.
        k=ctx.log[j].kind
        if k in ('brawl42','bind_body','place_state'):
            for u in g.children[j]:
                x=ctx.log[u]
                if u>=path[-1]:
                    continue
                if k=='brawl42' and x.kind=='item_change' and x.why=='seize' and (
                        x.refs.get(j)=='motive' and x.delta['carrier']==ctx.log[j].delta['carrier']):
                    ids.add(u)
                if k=='brawl42' and x.kind=='wound' and x.refs.get(j)=='result':
                    ids.add(u)
                if k=='bind_body' and x.kind=='return_cost' and x.refs.get(j)=='binding':
                    if x.why in ('service','upkeep','feast','estranged','stranger','secret'):
                        ids.add(u)
                if k=='place_state' and x.kind=='place_harm' and x.refs.get(j)=='state':
                    if any(ctx.log[t].kind=='assembly' and ctx.log[t].a==x.a and u<t for t in path):
                        ids.add(u)
        if ctx.log[j].kind=='pact' and not f.gains:
            gifts=[k for k in g.children[j] if k<path[-1] and g.facts[k].gains
                   and g.facts[k].rule==f.rule and g.facts[k].theme!='training']
            if not gifts:
                return ()
            ids.add(gifts[0])
    return tuple(sorted(ids))


def strength(g,ids,start,aim,ending,replies):
    """Отделяем дорогую развязку от мелкого ущерба и истечения срока.
    Выбор в пользу временного блага сам по себе ещё ничего не стоит.
    """
    name,level=ending
    first,last=g.facts[start],g.facts[ids[-1]]
    changes=[g.facts[i] for i in ids]
    if not any(f.losses for f in changes[1:]):
        return 0
    if last.theme=='distrust' and first.motive in ('avenge','save','ransom'):
        return 0
    if last.theme in ('remember','acquaintance','believe'):
        return 0
    if last.theme in ('bite','decay','injury','binding','service','sign','curse','payment','exposure'):
        return 0
    if last.theme=='rest' and not any(f.theme in ('fear','hatred','estrangement','appeal') for f in changes):
        return 0
    # На верхней ступени (7, выше прямого удара по ставке) столкнулись
    # две противоположные просьбы, разрушена сама цель или герой стал
    # тем, с кем боролся. Смерть без этой связи сама по себе не важнее.
    if last.theme=='rest' and any(f.theme=='appeal' for f in changes):
        return 7
    if last.theme=='distrust' and any(
            f.ward==last.target and f.actor==last.actor for f in changes):
        return 7
    if last.theme=='banish' and last.target==aim.actor:
        return 5
    if last.theme=='death':
        # Отдельное случайное нападение не становится ответом даже при
        # наличии ссылки на старую рану.
        if changes[-2].theme not in ('battle','operation','reprisal','ruin'):
            return 0
        if any(k=='fear' for f in changes for x,k in f.losses if x==aim.actor):
            return 5
        if any(f.theme=='battle' and f.rule for f in changes) and last.target==aim.actor:
            return 5
        if not any(f.losses for f in changes[1:-1]) and not replies:
            return 0
    if last.theme=='possession' and not any(f.theme=='brawl' for f in changes):
        return 0
    if last.theme=='possession' and not any(f.theme=='injury' for f in changes):
        return 0
    if any(k=='purpose' for _,k in last.losses):
        return 7
    if set(first.opposes).intersection(last.becomes) and last.actor==aim.actor:
        return 7
    if last.theme=='forget' and first.motive in ('avenge','save','ransom'):
        # Полученные деньги и сила не доказывают, что герой успел
        # исполнить задуманное. Без итога такой пересказ оборван.
        return 0
    if last.theme=='forget' and first.motive=='return_dead' and not any(
            f.theme=='distrust' for f in changes):
        # Обещанная цена без следующего поворота слабее реальной
        # попытки вернуть отношения. Остаётся для слепого сравнения.
        return 3
    if last.theme=='forget' and not any(f.ward and f.ward in (last.actor,last.target) for f in changes):
        return 0
    if last.theme in ('forget_skill','aging') and name!='stake':
        return 0
    if level<4 and not replies and last.actor!=aim.actor:
        return 0
    if name=='return' and not any(x==aim.actor for x,k in last.losses):
        return 0
    if level>=4 and last.theme=='rest' and not any(f.theme=='appeal' for f in changes):
        return 3
    return level


def search(w, rates=None, start=None):
    """Вызов для одного готового мира. Во время калибровки передаём
    пустые частоты. В игре и для выпуска загружаем замороженную таблицу.
    """
    if rates is None:
        from .calibration import read
        rates=read()
    ctx=Journal(w,start)
    g=ctx.graph()
    goals=dict(aims(ctx,g))
    # Поворот может задеть и третью сторону. Это ещё не финал, поэтому
    # не требуем, чтобы уже здесь пострадал тот, с кого всё началось.
    pivots=[j for j,f in g.facts.items() if f.losses or f.becomes or f.theme=='operation']
    stats=Counter(pivots=len(pivots))
    pending={}
    for start_id,pivot,path in routes(g,goals,pivots):
        stats['walks']+=1
        aim=goals[start_id]
        if not admissible(ctx,g,path):
            continue
        stats['linked']+=1
        ids=branch(ctx,g,path)
        if not ids:
            continue
        stats['explained']+=1
        trail=aim.prefix+ids
        if not any(g.facts[j].rule for j in trail):
            continue
        stats['magic']+=1
        answer=tuple(responses(path,ctx.log,g,roles))
        # Новая сторона должна решить что-то после поворота, увидеть
        # именно основание решения и оставить последствие. Её поступок
        # связан с выбором первого через направленный путь, не через дату.
        linked=tuple(r for r in answer if r.actor!=aim.actor and
                     pivot<=r.reason<r.event<path[-1])
        long=bool(linked)
        if not long and (any(r.actor!=aim.actor for r in answer)
                         or not g.facts[path[-1]].losses):
            continue
        stats['response' if long else 'single']+=1
        end=closure(aim,g.facts,ids,pivot,linked)
        if not end:
            continue
        stats['closing']+=1
        level=strength(g,ids,start_id,aim,end,linked)
        # Одинаковый путь виден от нескольких поворотов. Не умножаем
        # частоту на их количество. Оставляем самое раннее основание.
        key=(start_id,trail,long)
        pending.setdefault(key,(pivot,linked,end,level))
    stats['closed']=len(pending)
    best={}
    patterns=set()
    for (decision,ids,long),(pivot,replies,end,level) in pending.items():
        aim=goals[decision]
        shown=compose(ctx,g,ids,decision,aim)
        if not shown:
            continue
        cards,cast=shown
        if len(cast)>(5 if long else 4):
            continue
        stats['clear']+=1
        if not ((7<=len(cards)<=10) if long else (4<=len(cards)<=5)):
            continue
        stats['size']+=1
        pattern,locks,title=describe(ctx,g,ids,decision,aim)
        patterns.add((decision,pattern))
        freq=rates.get(pattern,0)
        # При равной цене выбираем конечное последствие, если новое
        # решение и его эффект усилили развязку той же истории.
        rank=(level,g.facts[ids[-1]].severity,-freq,-len(cards))
        story=Story(w.seed,ids,pivot,decision,replies,cards,title,pattern,locks,long,rank)
        key=decision,long
        if key not in best or best[key].rank<rank:
            best[key]=story
    # Не предлагать короткий обрывок, когда продолжение сильнее
    # и содержит ту же самую развязку как промежуточную ступень.
    stories=[s for s in best.values() if s.long or not (
        (t:=best.get((s.decision,True))) and t.rank[:2]>=s.rank[:2]
        and s.ids[-1] in t.ids[:-1])]
    for s in stories:
        stats['long' if s.long else 'short']+=1
        if s.strong:
            stats['pass_long' if s.long else 'pass_short']+=1
    return stories,stats,Counter(p for _,p in patterns)
