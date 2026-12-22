#!/usr/bin/env python3
"""Универсальный алгоритм истории. Про жанры не знает ничего: ни слов, ни имён, ни частных случаев.

Идея (PV + Claude, 2026-12-22): история — маршрут по графу ходов. Строится ОТ ПОДВОХА:
  back()    рекурсия назад: «что нужно, чтобы это случилось?»  шаги 6..1, до старта;
  forward() рекурсия вперёд: «что из этого следует?»           шаги 8..12, до концовки.
12 шагов мономифа = 12 карточек (решение PV).

Два правила причинности, больше никаких:
  1) у каждого хода к его шагу есть все причины (need) и нет запретов (ban);
  2) каждый открытый крючок (hooks) использован более поздним ходом. Долг не забывается.

Слои:  grammar.txt — ходы, старты, концовки без жанра;  packs/*.txt — слова жанра (читает tell.py);
       check.py — замеры схемы без текстов.
Цикл данных: load_moves -> Graph(moves) -> count()/sample() -> список из 12 ходов -> tell.py делает текст.
"""
import itertools, math, os, random
from collections import Counter, namedtuple
from functools import lru_cache

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS, TWIST_STEP = 12, 7      # 12 карточек; подвох на 7-й — сразу за серединой, после него 5 карточек последствий
# also — необязательные факты «~»: не нужны для хода, но крючок закрывают;
# need — варианты набора причин (из-за «a/b» их несколько), остальное — множества фактов
Move = namedtuple('Move', 'id step need ban also give hooks gloss')


def load_moves(path=os.path.join(HERE, 'grammar.txt')):
    """grammar.txt -> {id: Move}. Формат строки описан в шапке файла. Зовут tell.py и check.py."""
    moves = {}
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        mid, step, need, give, gloss = [p.strip() for p in line.split('|', 4)]
        toks = need.split()
        moves[mid] = Move(mid, int(step),
                          [frozenset(c) for c in itertools.product(*[t.split('/') for t in toks if t[0] not in '-~'])],
                          frozenset(t[1:] for t in toks if t[0] == '-'),
                          frozenset(f for t in toks if t[0] == '~' for f in t[1:].split('/')),
                          frozenset(g.lstrip('*') for g in give.split()),
                          frozenset(g[1:] for g in give.split() if g[0] == '*'), gloss)
    return moves


class Graph:
    """Граф ходов. Вход: {id: Move} — вся грамматика или её часть (жанр без слов к ходу просто не даёт этот ход).

    Состояние между шагами — пара (facts, owed): что уже верно и какие крючки ещё не использованы.
    Прошлое целиком помнить не надо, поэтому forward считается с памятью (lru_cache) и работает быстро."""

    def __init__(self, moves):
        self.by = {s: [m for m in moves.values() if m.step == s] for s in range(1, STEPS + 1)}
        # Больше стольких крючков один ход не закроет; этим отсекаем безнадёжные ветки в forward.
        self.width = max(len(frozenset().union(m.also, *m.need)) for m in moves.values())
        # Факты, о которых ещё спросит кто-то после шага s. Остальные забываем: состояний меньше, счёт быстрее.
        self.later = {s: frozenset(f for t in range(s + 1, STEPS + 1) for m in self.by[t]
                                   for part in (*m.need, m.ban, m.also) for f in part) for s in range(STEPS + 1)}
        self.forward = lru_cache(None)(self._forward)
        self.first = lru_cache(None)(self._first)

    # --- один ход вперёд ------------------------------------------------------------------------
    def apply(self, move, facts, owed):
        """Сделать ход. Выход: список новых (facts, owed), пустой — ход невозможен.
        Если подходят разные причины (a/b), ход закрывает их ВСЕ: одно событие может ответить двум крючкам."""
        if move.ban & facts:
            return None
        ok = [n for n in move.need if n <= facts]
        if not ok:
            return None
        return (facts | move.give) & self.later[move.step], (owed - move.also - frozenset().union(*ok)) | move.hooks

    # --- рекурсия вперёд: от подвоха к концовкам ---------------------------------------------------
    def _forward(self, step, facts, owed):
        """Куда можно дойти с шага step. Выход: Counter {концовка: число способов}; считаем сразу для всех концовок.
        Зовёт сама себя; снаружи — count и sample."""
        total = Counter()
        if len(owed) > self.width * (STEPS - step + 1):
            return total                                 # крючков больше, чем успеем закрыть
        for m in self.by[step]:
            nxt = self.apply(m, facts, owed)
            if nxt and step == STEPS:
                if not nxt[1]:                           # правило 2: долгов не осталось
                    total[m.id] += 1
            elif nxt:
                total.update(self.forward(step + 1, *nxt))
        return total

    # --- рекурсия назад: от подвоха к старту ------------------------------------------------------
    def back(self, start, step, need, tail):
        """Все начала истории (шаги 1..6), после которых подвох возможен. Отдаёт списки ходов.
        need — факты, которым ещё нужна причина. Ход берём, если он даёт такой факт или открывает крючок,
        который отработает после подвоха (это проверит forward). Пустых карточек поэтому не бывает."""
        if step == 0:
            if not need:
                yield tail
            return
        for m in self.by[step]:
            if step == 1 and m.id != start:
                continue
            if not (m.give & need or m.hooks):
                continue
            for n in m.need:
                yield from self.back(start, step - 1, (need - m.give) | n, [m] + tail)

    def _first(self, start):
        """Первые 7 карточек от старта, без повторов: [(ходы, facts, owed)]. Склейка: назад нашли, вперёд проверили."""
        out, seen = [], set()
        for twist in self.by[TWIST_STEP]:
            for need in twist.need:
                for half in self.back(start, TWIST_STEP - 1, need, [twist]):
                    ids = tuple(m.id for m in half)
                    if ids in seen:
                        continue
                    seen.add(ids)
                    st = (frozenset(), frozenset())
                    for m in half:
                        st = self.apply(m, *st)
                        if st is None:
                            break
                    if st:
                        out.append((half, *st))
        return out

    # --- наружу ---------------------------------------------------------------------------------
    def count(self, start, end):
        """Сколько разных маршрутов у пары старт–концовка. 0 — пара не сходится."""
        return sum(self.forward(TWIST_STEP + 1, f, o)[end] for _, f, o in self.first(start))

    def sample(self, start, end, rnd, fresh=None):
        """Случайный маршрут пары: 12 ходов или None. rnd — random.Random (одно зерно = одна книга).
        fresh — Counter ходов из прошлых книг: чем чаще ход был, тем реже берём его снова (вес 1/(1+n)²)."""
        w8 = lambda ms: 1.0 if not fresh else math.prod((1 + fresh[m.id]) ** -2 for m in ms)
        opts = [(h, f, o, self.forward(TWIST_STEP + 1, f, o)[end]) for h, f, o in self.first(start)]
        opts = [x for x in opts if x[3]]
        if not opts:
            return None
        # Ходы 2..6: без fresh вес = число продолжений (все маршруты равновероятны).
        half, facts, owed, _ = rnd.choices(opts, [(1 if fresh else x[3]) * w8(x[0][1:6]) for x in opts])[0]
        path = list(half)
        for step in range(TWIST_STEP + 1, STEPS + 1):
            cand = []
            for m in self.by[step]:
                if step == STEPS and m.id != end:
                    continue
                nxt = self.apply(m, facts, owed)
                n = nxt and (not nxt[1] if step == STEPS else self.forward(step + 1, *nxt)[end])
                if n:
                    cand.append((m, nxt, (1 if fresh else n) * w8([m])))
            m, (facts, owed), _ = rnd.choices(cand, [c[2] for c in cand])[0]
            path.append(m)
        return path


def why(path):
    """Связи готового маршрута: [(номер причины, номер следствия, факт)]. Нужны для проверки и для блок-схемы."""
    born, links = {}, []
    for i, m in enumerate(path, 1):
        for f in sorted({f for n in m.need if n <= set(born) for f in n} | (m.also & set(born))):
            links.append((born[f], i, f))
        for f in m.give:
            born.setdefault(f, i)
    return links
