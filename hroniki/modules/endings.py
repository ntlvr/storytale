"""От перемены назад к выбору. Здесь нет ни кодов событий, ни словаря мира.

На входе разреженный граф. Пакет сам говорит, какие записи являются
решениями и что означают их ссылки. Участник — любой хешируемый ключ.
Изменение — пара (кому, что). Из двух утрат в разных местах нельзя вывести
ни смену ролей, ни отмену достижения, даже если текст совпадает дословно.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
from math import log2


@dataclass(frozen=True, slots=True)
class Fact:
    text: str
    theme: str
    actor: object = 0
    motive: str = ''
    action: str = ''
    gains: tuple = ()
    losses: tuple = ()
    rule: str = ''
    requires: tuple = ()
    becomes: tuple = ()
    opposes: tuple = ()
    target: object = 0
    severity: int = 0
    # За кого вступился действующий, если это не он сам.
    ward: object = 0
    # Желаемое состояние. Достичь его без новой цены ещё не переворот.
    desired: tuple = ()


@dataclass(frozen=True)
class Arc:
    ids: tuple
    choice: int
    turn: str
    strength: tuple
    outcome: tuple
    # Для проверки оставляем только рёбра внутри объяснения.
    edges: tuple


def outcome(f, hero, close):
    """Кому достался результат, включая отличия между выгодой и ущербом."""
    def role(x):
        return 'self' if x == hero else 'near' if close(x) else 'other'
    return tuple(sorted({(sign, role(x), what[0] if isinstance(what,tuple) else what) for sign, changes in
                         (('+', f.gains), ('-', f.losses)) for x, what in changes}))


class Rates:
    """Счётчики заполняет только отдельная серия калибровки.

    Единица наблюдения — решение. Один и тот же исход вследствие одного
    решения учитывается однажды, даже если к нему ведут разные пути.
    Не считаем десяток отказов от одного дела десятком разных исходов.
    """
    def __init__(self):
        self.situations, self.choices, self.effects = Counter(), Counter(), Counter()

    def add(self, rows):
        for situation, action, results in rows:
            self.situations[situation] += 1
            self.choices[situation, action] += 1
            self.effects.update((situation, action, result) for result in set(results))

    def counts(self, situation, action, result):
        return (self.situations[situation], self.choices[situation, action],
                self.effects[situation, action, result])

    def score(self, counts):
        # Один условный успех и неуспех (сглаживание Лапласа). Без примеров
        # в группе нет основания награждать её за экзотичность.
        n, a, r = counts
        surprise = lambda total, hit: log2((total + 2) / (hit + 1)) if total else 0
        return surprise(n, a) + surprise(a, r)


class Graph:
    """Обратный граф фактов. Единственный источник рёбер — адаптер пакета."""
    def __init__(self, facts, links, close):
        self.facts, self.close = facts, close
        self.parents, self.children = {}, defaultdict(list)
        for i in sorted(facts):
            # Ссылка на общий повод у результата часто дублирует ссылку на
            # сам поступок. Убираем дальнее ребро, если оно уже объяснено
            # более конкретным предшественником. Не теряем независимые причины.
            keep = []
            for j in sorted(set(links[i]), reverse=True):
                if j in facts and 0 < j < i and not self.reaches(keep, j):
                    keep.append(j)
                    self.children[j].append(i)
            self.parents[i] = tuple(keep)

    def reaches(self, stack, target, allowed=None):
        seen, todo = set(), list(stack)
        while todo:
            i = todo.pop()
            if i == target:
                return True
            if i > target and i not in seen and (allowed is None or i in allowed):
                seen.add(i)
                todo.extend(self.parents[i])
        return False

    def paths(self, end):
        # Одна ось от беды к развязке. Восемь — предел длины карточек
        # из задания. Не обрезаем начало уже найденной длинной истории.
        stack = [(end,)]
        while stack:
            path = stack.pop()
            yield path
            if len(path) < 8:
                stack.extend((j,) + path for j in self.parents[path[0]])

    def situation(self, i):
        f = self.facts[i]
        if f.motive:
            return f.motive
        return next((self.facts[j].motive or self.facts[j].theme
                     for j in self.parents[i]), '')

    def observe(self):
        """Все распознанные решения, в том числе без интересной развязки."""
        effects = defaultdict(set)
        for end, f in self.facts.items():
            if f.gains or f.losses:
                for path in self.paths(end):
                    i = path[0]
                    a = self.facts[i]
                    if a.action and i != end:
                        effects[i].add(outcome(f, a.actor, lambda x: self.close(i, a.actor, x)))
        for i, a in self.facts.items():
            if a.action and self.situation(i):
                yield self.situation(i), a.action, sorted(effects[i])

    def reverse(self, ids, i):
        """Сравниваем стороны одного решения с последствиями, не названия событий."""
        a, last = self.facts[i], self.facts[ids[-1]]
        hero = a.actor
        near = lambda x: bool(x and (x == a.ward or self.close(i, hero, x)))
        prior = [self.facts[j] for j in ids[:-1]]
        after = [self.facts[j] for j in ids[:-1] if j >= i]
        paid = {x for x, _ in last.losses}
        helped = {x for x, _ in last.gains}
        hurt = hero in paid or any(near(x) for x in paid)
        benefit = hero in helped or any(near(x) for x in helped)
        # Ранги — редакционный порядок, не вероятность. Сильнее всего
        # точное противоречие, затем личная расплата, потом косвенный вред.
        if set(a.desired).intersection(last.gains) and not hurt:
            return '', 0
        if last.actor == hero and set(last.becomes).intersection(a.opposes):
            return 'identity', 5
        if (a.target and hero != a.target and last.actor == a.target and
                (last.target == hero or hero in paid | helped)):
            if any(x == a.target and (hero, what) in last.losses
                   for f in after for x, what in f.losses):
                return 'swap', 5
            if benefit and any(a.target == x for f in after for x, _ in f.gains):
                return 'exchange', 4
        if (last.actor == hero and last.action == a.action and
                last.motive == a.motive and any(hero in {x for x, _ in f.losses}
                                                for f in after)):
            return 'repeat', 5
        # Нельзя отменить чужое случайное приобретение. Выигрыш должен
        # состояться в самом решении или на выходе из него.
        direct = {pair for j in ids[:-1] if j == i or i in self.parents[j]
                  for pair in self.facts[j].gains}
        if any(x == hero or near(x) for x, _ in direct.intersection(last.losses)):
            return 'undo', 5
        if hurt:
            if any(x == hero or near(x) for x, _ in direct):
                return 'cost', 4
            if a.target != hero or a.ward or a.motive:
                return 'return', 3
        if benefit and any(f.losses and f.rule for f in prior):
            # Требуем именно использования источника беды, а не простого
            # исцеления от неё. Его действие идёт через решение героя.
            if any(self.facts[j].losses and self.facts[j].rule
                   and j in self.facts[i].requires for j in ids if j < i):
                return 'rescue', 4
        return '', 0

    def trim(self, ids, pins):
        """Проверка удалением. Сохраняем только доказательство поворота.

        Проверяем, что от каждой необходимой опоры по-прежнему есть путь
        к решению или через решение к результату. Для параллельного выигрыша
        нужен собственный путь от того же поступка.
        """
        keep = set(ids)
        obligations = [(a,b) for a in pins for b in pins
                       if a < b and self.reaches([b], a, keep)]
        for j in sorted(keep - pins):
            test = keep - {j}
            if all(self.reaches([b], a, test) for a,b in obligations):
                keep = test
        return tuple(sorted(keep))

    def explain(self, end):
        last = self.facts[end]
        for path in self.paths(end):
            # Начинаем с явного мотива или с беды. Без одного из них даже
            # очень редкая цепочка остаётся лишь диагностикой.
            first = self.facts[path[0]]
            if not (first.motive or first.losses):
                continue
            for i in path[:-1]:
                a = self.facts[i]
                if not a.action or not a.actor or not self.situation(i):
                    continue
                # Если мотив уже назван в решении, более раннее событие
                # оправдано только самостоятельной ставкой или бедой.
                if path[0] != i and first.action and first.actor != a.actor and not first.losses:
                    continue
                side = [j for j in self.children[i] if j < end and j not in path
                        and self.facts[j].rule and not self.facts[j].action
                        and any(x in (a.actor, a.ward, a.target) for x, _ in self.facts[j].gains)]
                # Независимая выгода нужна лишь там, где без неё не
                # виден обмен. Если уже есть её свидетельство, не повторяем.
                if any(self.facts[k].gains for k in path if i <= k < end):
                    side = []
                ids = tuple(sorted((*path, *side[:1])))
                turn, rank = self.reverse(ids, i)
                if not rank:
                    continue
                pins = {ids[0], i, end}
                if turn in ('undo', 'cost', 'exchange'):
                    pins.update(j for j in ids if j >= i and self.facts[j].gains)
                ids = self.trim(ids, pins)
                if not self.reaches([end], i, set(ids)) or self.reverse(ids, i)[0] != turn:
                    continue
                edges = tuple((j, k) for k in ids for j in self.parents[k] if j in ids)
                result = outcome(last, a.actor, lambda x: self.close(i, a.actor, x))
                yield Arc(ids, i, turn, (rank, last.severity), result, edges)
