#!/usr/bin/env python3
"""История от цели героя, уложенная на 12 шагов мономифа (PV 2026-12-22: 12 шагов = 12 карточек).

Шаг задаёт РОЛЬ хода, а не сцену. Рекурсия solve ищет планы «цель -> способ -> что нужно -> у кого взять», а draft
берёт только такие, где роли закрываются ходами плана и ответами мира:
  1 обычный мир и 2 зов — из начала (world.txt);
  3 отказ — страх ровно перед той ценой, которую герой заплатит на шаге 11 (выбирается последним, поэтому всегда аукается);
  4 помощник — первый ход плана, метка help; 5 порог — второй ход, метка bold (назад не отыграть);
  6 испытание — мир отвечает на шаг 5 или срывается сам герой (answers.txt trial, weak);
  7 приближение — новый план от того, что осталось; 8–9 главное испытание и награда — ход с меткой goal и его итог;
  10 дорога назад — приходит тот, кого герой задел раньше (back); 11 развязка — выбор героя по характеру (choice);
  12 финал — что с целью и какая цена.
Цикл данных: World (4 вида таблиц) -> tell(начало, seed) -> draft -> 12 Line -> show / check.py.

  python3 story.py                      истории для сдачи: 5 начал при seed 1, начало 1 при seed 2 и 3
  python3 story.py --start 3 --seed 7 [--why]     --why дописывает id хода и номера шагов, на которые он опирается
  python3 story.py --tree 1             способы, которые перебрал алгоритм
"""
import argparse, math, os, random, re
from collections import Counter, namedtuple

HERE = os.path.dirname(os.path.abspath(__file__))
DEPTH = 3       # уровней рекурсии: помощник (4) -> порог (5) -> решающий ход (8). Глубже читатель теряет, зачем герою вещь
TRIES = 300     # сколько черновиков одного seed автор пробует, прежде чем признать, что решения нет
LATER = .6      # доля черновиков, где помощник пригодится не сразу, а после испытания или в развязке
REUSE = .7      # доля историй, где новый план обязан опереться на помощника или добычу, если это возможно
LIKE, HATE = 3, .25   # во сколько раз чаще герой берёт способ по душе и реже противный (answers.txt temper)
Act = namedtuple('Act', 'id goal when ban need add dele tags text result why')
Step = namedtuple('Step', 'act env why')            # why = «чтобы …» от хода, ради которого делается этот
Line = namedtuple('Line', 'role id text uses')      # uses = номера шагов, на факты которых опирается строка
Rule = namedtuple('Rule', 'id when ban add dele text')
Choice = namedtuple('Choice', 'id when ban kinds end text price refuse')
FACT = re.compile(r'(!?)(\w+)\(([^)]*)\)')


def facts(s):
    """'has(A,X) !strong(Z)' -> (факты, запреты); факт = кортеж (слово, аргументы…)."""
    out = ([], [])
    for m in FACT.finditer(s):
        out[m[1] == '!'].append((m[2], *(a.strip() for a in m[3].split(','))))
    return out


def var(a):
    return len(a) == 1 and 'A' <= a <= 'Z' and a != 'H'


def sub(f, env):
    return tuple(env.get(a, a) for a in f)


def match(pat, fact, env):
    """Образец + факт -> расширенная подстановка или None. Разные буквы не могут значить одно и то же."""
    if pat[0] != fact[0] or len(pat) != len(fact):
        return None
    env = dict(env)
    for p, v in zip(pat[1:], fact[1:]):
        if not var(p):
            if p != v:
                return None
        elif p in env:
            if env[p] != v:
                return None
        elif v in env.values():
            return None
        else:
            env[p] = v
    return env


def bind(pats, ban, s, env):
    """Все подстановки, при которых образцы верны в s, а запреты нет. Сортировка — ради повторяемости по seed."""
    if not pats:
        if not any(sub(b, env) in s for b in ban):
            yield env
        return
    for f in sorted(x for x in s if x[0] == pats[0][0]):
        e = match(pats[0], f, env)
        if e is not None:
            yield from bind(pats[1:], ban, s, e)


class World:
    """Все таблицы. names: имя -> {падеж: слово}; starts: № -> словарь начала."""

    def __init__(self):
        rows = lambda n: [l.rstrip('\n') for l in open(os.path.join(HERE, n), encoding='utf-8') if l.strip() and l[0] != '#']
        cells = lambda l: [c.strip() for c in l.split('|')]
        self.acts, self.names, self.base, self.starts, self.memo = [], {}, set(), {}, {}
        self.trials, self.weak, self.back, self.choices, self.temper = [], {}, {}, [], {}
        for l in rows('actions.txt'):
            i, g, w, n, a, d, tags, text, res, why = (cells(l) + [''])[:10]
            self.acts.append(Act(i, facts(g)[0][0], *facts(w), facts(n)[0], facts(a)[0], facts(d)[0], tags.split(), text, res, why))
        self.rare = {a.id: 1 / 3 for a in self.acts if 'rare' in a.tags}
        for l in rows('answers.txt'):
            k, _, v = l.partition(':')
            c = cells(v)
            if k in ('trial', 'weak'):
                r = Rule(c[0] if k == 'trial' else 'слабость', *facts(c[1]), facts(c[2])[0], facts(c[3])[0], c[4])
                if k == 'trial':
                    self.trials.append(r)
                else:
                    self.weak[c[0]] = r
            elif k == 'back':
                self.back[c[0]] = c[1:]
            elif k == 'choice':
                self.choices.append(Choice(c[0], *facts(c[1]), c[2].split(), *c[3:]))
            elif k == 'temper':
                self.temper[c[0]] = (set(c[1].split()), set(c[2].split()))
        for l in rows('world.txt'):
            k, _, v = l.partition(':')
            c = cells(v)
            if k == 'лицо':
                self.names[c[1]] = dict(zip(['sex', 'и', 'р', 'д', 'в', 'т', 'к'], c))
            elif k == 'вещь':
                self.names[c[0]] = dict(zip(['и', 'р', 'д', 'в', 'т', 'loss'], c))
            elif k == 'мир':
                self.base |= set(facts(v)[0])
            elif k == 'начало':
                goal = c[5].split(',')
                self.names[goal[0]] = dict(zip('ирдвт', goal))
                self.starts[int(c[0])] = dict(sex=c[1], hero=dict(zip('ирдв', c[2].split(','))), trait=c[3], own=c[4], goal=goal[0],
                                              facts={sub(f, {'G': goal[0]}) for f in facts(c[6])[0]})
            elif k == 'фразы':
                self.starts[int(c[0])]['say'] = dict(zip(['world', 'call', 'gain', 'who', 'keep', 'with', 'yield', 'won', 'lost'], c[1:]))

    def likes(self, trait, id):
        """Множитель веса хода по характеру героя."""
        good, bad = self.temper[trait]
        return LIKE if id in good else HATE if id in bad else 1

    def say(self, text, env, st):
        """{Z.р} = имя в падеже; {gain}, {keep}… = фразы начала; {а}, {а2} = окончания по роду героя."""
        def one(m):
            k, c = m[1], m[2] or 'и'
            if k in st['say']:
                return st['say'][k]
            if k == 'а':
                return 'а' if st['sex'] == 'ж' else ''
            if k == 'а2':
                return 'у' if st['sex'] == 'ж' else 'а'
            v = env.get(k, k)
            if c == 'его':
                return 'её' if self.names[v].get('sex') == 'ж' else 'его'
            if c == 'тот':
                return 'та' if self.names[v].get('sex') == 'ж' else 'тот'
            return st['hero'][c] if v == 'H' else self.names.get(v, {}).get(c, v)
        return re.sub(r'\{([\wа-яА-Я]+)(?:\.(\w+))?\}', one, text)


def ready(a, env, s):
    return all(sub(f, env) in s for f in a.when + a.need) and not any(sub(b, env) in s for b in a.ban)


def do(r, env, s):
    return frozenset((s - {sub(f, env) for f in r.dele}) | {sub(f, env) for f in r.add})


def solve(w, st, goal, s, depth, why='', stack=()):
    """РЕКУРСИЯ. Все планы героя, как из s получить goal: [(ходы, новое состояние)]. stack — цели выше (защита от круга)."""
    if goal in s:
        yield [], s
        return
    if depth == 0 or goal in stack:
        return
    for a in w.acts:
        env0 = match(a.goal, goal, {'A': 'H', 'G': st['goal']})
        if env0 is None or ('goal' in a.tags) == bool(stack):          # решающий ход — только на вершине дерева
            continue
        for env in bind(a.when, a.ban, s, env0):
            if any((k, v) in s for k in ('jailed', 'gone') for v in env.values()):      # узники и беглецы никому не помогут
                continue
            # нельзя прийти к человеку с его же вещью: украсть у барона меч и им же пугать барона
            if any(n[0] == 'has' and ('has', env.get(v), sub(n, env)[2]) in s for n in a.need for v in 'ZY'):
                continue
            plans = [([], s)]
            for n in a.need:
                plans = [(p + q, s2) for p, s1 in plans
                         for q, s2 in solve(w, st, sub(n, env), s1, depth - 1, w.say(a.why, env, st), stack + (goal,))]
            for p, s1 in plans:
                if ready(a, env, s1):
                    yield p + [Step(a, env, why)], do(a, env, s1)


def pick(w, st, rng, plans):
    """Выбор плана сверху вниз по дереву, как решал бы герой: способ для цели, потом для его условия и так далее.
    Вес ветки — характер героя (likes). Так побеждает не тот способ, под которым просто больше веток."""
    k = 1
    while len(plans) > 1 and len(plans[0]) >= k:
        groups = {}
        for p in plans:
            groups.setdefault((p[-k].act.id, tuple(p[-k].env.items())) if len(p) >= k else ('', ()), []).append(p)
        ids = Counter(g[0] for g in groups)          # десять мест для кражи — это всё равно один способ «украсть»
        keys = list(groups)
        plans = groups[rng.choices(keys, [w.likes(st['trait'], g[0]) * w.rare.get(g[0], 1) / ids[g[0]] for g in keys])[0]]
        k += 1
    return plans[0]


class Dead(Exception):
    """Черновик не сложился; текст — причина."""


def draft(w, num, rng):
    """Один черновик. Выход: (12 строк, исход, все планы первого хода, выбранный план)."""
    st = w.starts[num]
    G, goal = st['goal'], ('has', 'H', st['goal'])
    s = frozenset(w.base | st['facts'] | {('has', 'H', st['own']), ('goalis', G)})
    born, lines = {}, [Line('обычный мир', 'start', st['say']['world'], []), Line('зов', 'start', st['say']['call'], [1])]
    lines.append(None)                               # шаг 3 допишем в конце, когда известна цена

    def put(role, id, text, used, new, uses=()):
        """Записать шаг, запомнить, какие факты он создал, перейти в новое состояние."""
        nonlocal s
        text = re.sub(r'\s+', ' ', text).strip()
        name = st['hero']['и'] + ' '                 # два хода героя подряд: второй раз не имя, а «он»/«она»
        if role in ('порог', 'главное испытание') and text.startswith(name) and lines[-1].text.lower().startswith(name):
            text = ('она ' if st['sex'] == 'ж' else 'он ') + text[len(name):]
        lines.append(Line(role, id, text[0].upper() + text[1:], sorted({born[f] for f in used if f in born} | set(uses)) or [2]))
        new = new | {('wary', f[1]) for f in new if f[0] == 'wrong'}   # обиженный больше не доверяет
        for f in new - s:
            born[f] = len(lines)
        s = new

    def move(role, x, uses=()):
        why = f', чтобы {x.why}' if x.why and 'plain' not in x.act.tags else ''
        put(role, x.act.id, w.say(x.act.text, x.env, st) + why, [sub(f, x.env) for f in x.act.when + x.act.need], do(x.act, x.env, s), uses)

    def plans_from(depth):
        key = (num, s, depth)
        if key not in w.memo:
            w.memo[key] = [p for p, _ in solve(w, st, goal, s, depth)]
        return w.memo[key]

    everything = plans_from(DEPTH)
    # Два вида плана: помощник нужен прямо для порога (цепочка из трёх ходов) или пригодится позже (LATER):
    # тогда шаг 4 — встреча, а порог герой переходит сам. Если встреча так и не пригодилась, черновик бракуется в конце.
    plans = [p for p in everything if len(p) == 3 and 'help' in p[0].act.tags and 'bold' in p[1].act.tags]
    alone = [p for p in everything if len(p) == 2 and 'bold' in p[0].act.tags]
    meets = [p[:1] for p in everything if {'help', 'plain'} <= set(p[0].act.tags)]
    if alone and meets and (not plans or rng.random() < LATER):
        plan = pick(w, st, rng, meets) + pick(w, st, rng, alone)
        met = do(plan[0].act, plan[0].env, s)
        if not ready(plan[1].act, plan[1].env, met) or sub(plan[1].act.goal, plan[1].env) in met:
            raise Dead('встреча мешает порогу')
    elif plans:
        plan = pick(w, st, rng, plans)
    else:
        raise Dead('нет плана с помощником и порогом')
    move('помощник', plan[0])
    move('порог', plan[1])

    # 6: мир отвечает на порог или срывается сам герой; слабость берём реже ответов мира (0,4 к 1), чтобы она не стала обязательной сценой
    W = next((sub(f, plan[1].env)[2] for f in plan[1].act.add if f[0] == 'has' and f[1] == 'A'), None)
    env0 = {'A': 'H', 'G': G, **({'W': W} if W else {})}
    options = {}
    for r in w.trials + [w.weak[st['trait']]]:
        for env in bind(r.when, r.ban, s, env0):
            if any(born.get(sub(f, env)) for f in r.when) or r.id == 'слабость':
                options.setdefault(r.id, []).append((r, env))
    if not options:
        raise Dead('порог никого не задел')
    r, env = rng.choice(options[rng.choices(sorted(options), [.4 if i == 'слабость' else 1 for i in sorted(options)])[0]])
    put('испытание', r.id, w.say(r.text, env, st), [sub(f, env) for f in r.when], do(r, env, s), (1,) if r.id == 'слабость' else ())

    # 7–9: новый план от того, что осталось. Чаще (REUSE) он строится на том, что дали шаги 4–6: помощник, тайна, добыча
    done = {(x.act.id, *sorted(x.env.items())) for x in plan[:2]}
    plans = [p for p in plans_from(2) if len(p) == 2 and (p[0].act.id, *sorted(p[0].env.items())) not in done
             and not (W and ('has', 'A', 'X') in p[0].act.add and p[0].env['X'] == W)   # второй раз за той же вещью не ходят
             ]
    reuse = [p for p in plans if any(born.get(sub(f, x.env), 0) >= 4 for x in p for f in x.act.when + x.act.need)]
    if reuse and rng.random() < REUSE:
        plans = reuse
    if not plans:
        raise Dead('после испытания нет дороги')
    last = pick(w, st, rng, plans)
    move('приближение', last[0], (6,))
    move('главное испытание', last[1])
    put('награда', last[1].act.id, w.say(last[1].act.result, last[1].env, st), [], s, (8,))

    # 10: приходит тот, кого герой задел (не король-судья вообще, а конкретный человек с причиной)
    wrongs = sorted(f for f in s if f[0] == 'wrong' and f[1] != 'H' and ('jailed', f[1]) not in s
                    and (f in born) and not (f[2] in ('stolen', 'lent') and ('has', f[1], f[3]) in s)
                    and not (f[2] != 'driven' and ('gone', f[1]) in s))
    if not wrongs:
        raise Dead('никто не задет')
    f = rng.choice(wrongs)
    T, kind, X = f[1:]
    env = {'A': 'H', 'G': G, 'T': T, 'X': X}
    holder = ('holds', T) in s                   # T сам стоял у цели: только он может отнять её назад
    put('дорога назад', kind, w.say(w.back[kind][0 if holder else 1], env, st), [f], s, (9,) if holder else ())

    # 11: выбор героя; веса — характер
    opts = [(c, e) for c in w.choices if '*' in c.kinds or kind in c.kinds
            for e in bind(c.when, c.ban, s, {'A': 'H', 'T': T})]
    ids = Counter(c.id for c, _ in opts)
    if not opts:
        raise Dead('нет выбора в развязке')
    c, e = rng.choices(opts, [w.likes(st['trait'], c.id) / ids[c.id] for c, _ in opts])[0]
    put('развязка', c.id, w.say(c.text, e, st), [sub(x, e) for x in c.when], s, (10,))
    price = w.say(c.price, e, st)
    head = st['say']['won' if c.end == 'won' else 'lost']
    put('финал', c.end, f'{head}, {"но" if c.end != "lost" else "а"} {price}', [], s, (11,))
    lines[2] = Line('отказ', c.id, (lambda t: t[0].upper() + t[1:])(w.say(c.refuse, e, st)), [2])
    if not all(any(k in l.uses for l in lines[k:]) for k in (4, 5, 6)):
        raise Dead('шаг 4, 5 или 6 ни к чему не привёл')
    return lines, c.end, everything, plan


def tell(w, num, seed):
    """История начала num при данном seed: первый сложившийся черновик. Выход: (строки, исход, все планы, план, № черновика, отказы)."""
    rng, bad = random.Random(f'{num}/{seed}'), Counter()
    for i in range(1, TRIES + 1):
        try:
            return (*draft(w, num, rng), i, bad)
        except Dead as e:
            bad[str(e)] += 1
    raise SystemExit(f'начало {num}, seed {seed}: решения нет, причины отказов {dict(bad)}')


def show(w, num, seed, why):
    lines, _, _, _, n, bad = tell(w, num, seed)
    print(f'\n## начало {num}, seed {seed}' + (f' (черновик {n}, {dict(bad)})' if why else ''))
    for i, l in enumerate(lines, 1):
        print(f'{i}. {l.text}' + (f'   [{l.role}: {l.id} <- {l.uses}]' if why else ''))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--start', type=int)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--tree', type=int)
    ap.add_argument('--why', action='store_true')
    a = ap.parse_args()
    w = World()
    if a.tree:
        _, _, allp, plan, _, _ = tell(w, a.tree, a.seed)
        print('всего планов', len(allp), dict(Counter(p[-1].act.id for p in allp)))
        print('выбран', [x.act.id for x in plan])
    else:
        for n, sd in [(a.start, a.seed)] if a.start else [(1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (1, 2), (1, 3)]:
            show(w, n, sd, a.why)


if __name__ == '__main__':
    main()
