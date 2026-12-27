"""Цепочки решений для разных жанров. Работает поверх Graph из endings.

Адаптер даёт смысл цели, прямых ответов и ставок. Сама связь между
событиями проверяется по журналу. Общий участник не создаёт ребра.
"""
from dataclasses import dataclass



@dataclass(frozen=True)
class Aim:
    actor: int
    purpose: str
    # Что хотел сохранить или приобрести. Лицо, затем предмет ставки.
    stakes: tuple
    # Отдельные записи до выбора, объясняющие намерение.
    prefix: tuple = ()


@dataclass(frozen=True)
class Reply:
    event: int
    reason: int
    actor: int
    role: str


def responses(path, log, graph, roles):
    """Никаких цепочек через служебную запись для метки «ответил».
    Ответ должен ссылаться прямо на показанное основание и иметь
    отдельно подтверждённое адаптером значение поля участника.
    """
    seen = set()
    for i in path:
        event, fact = log[i], graph.facts[i]
        if fact.action and fact.actor:
            for j, role in event.refs.items():
                if j in seen and role in roles(event,log[j]):
                    yield Reply(i,j,fact.actor,role)
                    break
        seen.add(i)


def routes(graph, aims, pivots):
    """Сначала от перемены до решения. Затем от перемены до последнего
    достижимого события. Ни границы человеческой жизни, ни срока в годах
    здесь нет. Даже если встретился подходящий конец, продолжаем поиск.
    Диапазон числа пунктов применяется только после склейки текста.
    """
    for pivot in pivots:
        backward = [(pivot,)]
        while backward:
            past = backward.pop()
            i = past[0]
            if i in aims and i != pivot:
                forward = [past]
                while forward:
                    path = forward.pop()
                    yield i,pivot,path
                    forward.extend(path+(n,) for n in graph.children[path[-1]])
            backward.extend((n,)+past for n in graph.parents[i])


def closure(aim, facts, path, pivot, replies):
    """Проверяем, чью ставку перечеркнул конец и возвращалась ли цена
    к виновнику. Ответивший может принять удар на себя. Последнее
    решение без последствия само по себе ничего не закрывает.
    """
    end = facts[path[-1]]
    losses = set(end.losses)
    before = [facts[i] for i in path[:-1]]
    protected = {x for x,_ in aim.stakes}
    acquired = {pair for f in before for pair in f.gains if pair[0] in protected}
    lost = {x for x,_ in losses}
    if not losses and not end.gains:
        return None
    if losses.intersection(aim.stakes):
        return 'stake', 6
    if losses.intersection(acquired):
        return 'undo', 5
    # Окончательное прекращение беды за свой счёт.
    harmed = {pair for i in path if pivot<=i<path[-1] for pair in facts[i].losses}
    if harmed.intersection(end.gains) and any(
            x in protected and (x,k) not in end.gains for x,k in harmed):
        return 'settled', 4
    if lost.intersection(protected) and end.severity>=2:
        return 'return', 3
    if end.severity>=2:
        # Виновником может стать тот, кто вторым вмешался и сам причинил
        # вред. Жертва не становится виновником от факта присутствия.
        doers = {facts[i].actor for i in path[:-1] if facts[i].action and
                 (facts[i].losses or any(j>i and facts[j].losses for j in path[:-1]))}
        if lost.intersection(doers):
            return 'rebound', 4
        affected = {r.actor for r in replies if r.event<path[-1]}
        if lost.intersection(affected) and not lost.intersection(protected):
            return 'transfer', 3
    return None


def choose(candidates, rejected, rng):
    """Общие ограничения на весь выпуск, включая контрольную часть.
    Сначала ранжируем длинные. На ничьих сортируем по стабильным ключам.
    Случайный порядок используется только для полных отклонённых историй.
    """
    ranked = sorted(candidates,key=lambda s:(s.rank,-s.seed,s.ids),reverse=True)
    random_order = list(rejected)
    rng.shuffle(random_order)
    def draw(group, need=(True,True,False,False)):
        # При конфликте с последним местом ищем следующее допустимое
        # сочетание в единственной случайной перестановке. Перестановку
        # не меняем. Одинаковые ограничения в одном мире эквивалентны.
        if not need:
            return group
        seen=set()
        for s in random_order:
            key=(s.seed,s.title,s.locks,s.pattern)
            if s.long!=need[0] or key in seen or not compatible(s,group):
                continue
            seen.add(key)
            result=draw(group+[s],need[1:])
            if result:
                return result

    best = []
    for long,limit in ((True,6),(False,4)):
        for s in ranked:
            if (s.long == long and sum(x.long==long for x in best)<limit
                    and compatible(s,best) and draw(best+[s])):
                best.append(s)
    chosen=draw(best)
    if not chosen:
        raise ValueError('Нельзя набрать контрольные истории разных рисунков')
    rng.shuffle(chosen)
    return chosen,best


def compatible(s, others):
    return all(s.seed!=x.seed and s.title!=x.title and s.pattern!=x.pattern
               and s.locks.isdisjoint(x.locks) for x in others)
