#!/usr/bin/env python3
"""История от цели героя (ТЗ PV 2026-12-22, этап 1: голые цепочки без литературы).

Беда -> цель -> способы -> что нужно для каждого -> у кого взять -> … рекурсивно (solve).
Потом план исполняется (tell): задетые люди получают СВОИ цели и решают их той же рекурсией по той же таблице
действий (answer). План сломался — герой строит новый от текущего состояния. Сюжетов, этапов и условий
«если герой такой-то» в коде нет: всё о мире лежит в world.txt, всё о действиях — в actions.txt.
Цикл данных: load -> tell(начало, seed) [solve -> pick -> run -> answer] -> список Line -> show / check.py.

  python3 story.py               цепочки для сдачи: начала 1–5 при seed 1, начало 1 при seed 2 и 3
  python3 story.py --start 3 --seed 7
  python3 story.py --tree 1 --seed 1   дерево способов первого плана
"""
import argparse, math, os, random, re
from collections import namedtuple

HERE = os.path.dirname(os.path.abspath(__file__))
DEPTH = 5            # сколько уровней «а для этого нужно…» под целью; глубже цепочка не влезает в 8 строк
MIN_L, MAX_L = 6, 8  # строк в истории вместе с бедой и концовкой (ТЗ, раздел 7)
WEAK = 0.3           # шанс, что слабость героя сработает на подходящем ходу (не каждый раз, иначе это обязательная сцена)
TRIES = 400          # сколько раз автор переигрывает черновик одного seed, прежде чем признать, что решения нет
Act = namedtuple('Act', 'id goal when ban need add dele tags text why')
Step = namedtuple('Step', 'act env goal reason')              # ход плана; reason = зачем он (готовая фраза)
Line = namedtuple('Line', 'kind id text reason uses')         # строка истории; uses = номера строк, на факты которых опирается
FACT = re.compile(r'(!?)(\w+)\(([^)]*)\)')


def facts(s):
    """'has(A,X) !dear(W)' -> (факты, запреты); факт = кортеж (слово, аргументы…)."""
    out = ([], [])
    for m in FACT.finditer(s):
        out[m[1] == '!'].append((m[2], *(a.strip() for a in m[3].split(','))))
    return out


def var(a):
    return len(a) == 1 and 'A' <= a <= 'Z' and a != 'H'       # H — всегда герой, это не переменная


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


def bind(pats, state, env):
    """Все подстановки, при которых список образцов верен в state. Сортировка — ради повторяемости по seed."""
    if not pats:
        yield env
        return
    for f in sorted(x for x in state if x[0] == pats[0][0]):
        e = match(pats[0], f, env)
        if e is not None:
            yield from bind(pats[1:], state, e)


class World:
    """Данные: действия, имена с падежами, общие факты, слабости, начала."""

    def __init__(self):
        self.memo = {}                           # (цель, состояние, дни, крайние меры) -> планы; см. draft
        rows = lambda n: [l.rstrip('\n') for l in open(os.path.join(HERE, n), encoding='utf-8') if l.strip() and l[0] != '#']
        self.acts, self.names, self.base, self.weak, self.starts = [], {}, set(), {}, {}
        for l in rows('actions.txt'):
            i, g, w, n, a, d, tags, text, why = [c.strip() for c in l.split('|')]
            when, ban = facts(w)
            self.acts.append(Act(i, facts(g)[0][0], when, ban, facts(n)[0], facts(a)[0], facts(d)[0], tags.split(), text, why))
        for l in rows('world.txt'):
            k, _, v = l.partition(':')
            c = [x.strip() for x in v.split('|')]
            if k == 'имя':
                self.names[c[0]] = dict(zip('ирдвкт', c))
            elif k == 'мир':
                self.base |= set(facts(v)[0])
            elif k == 'слабость':
                self.weak[c[0]] = (c[1].split(), facts(c[2])[0], facts(c[3])[0], facts(c[4])[0], c[5])
            elif k == 'начало':
                self.starts[int(c[0])] = c[1:]

    def say(self, text, env, hero):
        """Подставить имена в нужном падеже: {Z.р}. Латинские r,d,v,k в таблицах = род, дат, вин, куда."""
        case = {'r': 'р', 'd': 'д', 'v': 'в', 'k': 'к', 't': 'т', None: 'и'}

        def one(m):
            v = 'H' if m[1] == 'H' else env.get(m[1], m[1])
            return hero[case[m[2]]] if v == 'H' else self.names.get(v, {}).get(case[m[2]], v)
        return re.sub(r'\{(\w)(?:\.(\w))?\}', one, text)


def ready(a, env, s):
    """Можно ли сделать ход прямо сейчас: условия и подцели верны, запретов нет."""
    return all(sub(f, env) in s for f in a.when + a.need) and not any(sub(b, env) in s for b in a.ban)


def do(a, env, s):
    return frozenset((s - {sub(f, env) for f in a.dele}) | {sub(f, env) for f in a.add})


def solve(w, who, goal, s, depth, reason, hero, days=99, last=True, stack=()):
    """РЕКУРСИЯ. Все планы, которыми who из состояния s добьётся goal: [(ходы, новое состояние)].
    stack — цели выше по дереву (защита от круга), days — сколько дней осталось (ходы slow их тратят),
    last — разрешены ли крайние меры (метка last)."""
    if goal in s:
        yield [], s
        return
    if depth == 0 or goal in stack:
        return
    for a in w.acts:
        if ('npc' if who == 'H' else 'hero') in a.tags or 'last' in a.tags and not last:
            continue
        env0 = match(a.goal, goal, {'A': who})
        if env0 is None:
            continue
        for env in bind(a.when, s, env0):
            if any(sub(b, env) in s for b in a.ban):
                continue
            # нельзя прийти к человеку с его же вещью: занять у чёрта карты и ими же обыграть чёрта
            if any(n[0] == 'has' and ('has', env.get(v), sub(n, env)[2]) in s for n in a.need for v in 'ZY'):
                continue
            plans = [([], s)]
            for n in a.need:
                g, why = sub(n, env), w.say(a.why, env, hero)
                plans = [(p + q, s2) for p, s1 in plans
                         for q, s2 in solve(w, who, g, s1, depth - 1, why, hero, days, last, stack + (goal,))]
            for p, s1 in plans:
                p = p + [Step(a, env, goal, reason)]
                if ready(a, env, s1) and sum('slow' in x.act.tags for x in p) <= days:
                    yield p, do(a, env, s1)


def pick(rng, plans, used):
    """Выбор плана сверху вниз по дереву, как решал бы герой: сначала способ для самой цели, потом способ для его условия
    и так далее. Иначе побеждает не лучший способ, а тот, под которым больше веток.
    Вес ветки: каждый лишний ход её кратчайшего плана — в e^0.35 = 1,4 раза реже, уже испытанное действие — в e^1.5 = 4,5 раза реже."""
    k = 1
    while len(plans) > 1:
        groups = {}
        for p in plans:
            groups.setdefault((p[-k].act.id, tuple(p[-k].env.items())) if len(p) >= k else None, []).append(p)
        keys = list(groups)
        ws = [math.exp(-0.35 * min(map(len, groups[g])) - 1.5 * (g is not None and g[0] in used)) for g in keys]
        plans = groups[rng.choices(keys, ws)[0]]
        if len(plans[0]) < k:
            break
        k += 1
    return plans[0]


# обида -> (чего хочет задетый, почему). Общие правила: лицо не важно. {Z} задетый, {X} вещь, {A} обидчик.
WRONGS = [
    ('robbed', ('has', 'Z', 'X'), '{X.v} забрали нечестно'),
    ('lent', ('has', 'Z', 'X'), '{X.v} давали только на время'),
    ('deceived', ('hurt', 'H'), '{Z} понимает, что {A} врёт'),
    ('grudge', ('hurt', 'H'), '{Z} хочет отомстить'),
]


def answer(w, wrong, s, rng, hero):
    """Ответ задетого: обида превращается в его цель, дальше та же solve (глубина 2). Выход: (план, причина) или None."""
    for kind, goal, why in WRONGS:
        if wrong[0] == kind:
            env = dict(zip('ZXA' if len(wrong) == 4 else 'ZA', wrong[1:]))
            z = env['Z']
            if ('gone', z) in s and kind != 'grudge' or ('jailed', z) in s or z == 'H':
                return None
            g = sub(goal, env)
            if g[0] == 'has' and not any(f[0] == 'has' and f[2] == g[2] for f in s):
                return None
            plans = [p for p, _ in solve(w, z, g, s - {('hurt', 'H')}, 2, w.say(why, env, hero), hero) if p]
            return pick(rng, plans, ()) if plans else None


def broken_deals(s):
    """Общий закон расплаты: если вещь, которой герой заплатил, у получателя отобрали (она была краденой или чужой),
    сделка рвётся. Обменявшийся хочет своё назад (robbed), одаренный больше не верит и сердится (grudge)."""
    for f in sorted(s):
        if f[0] == 'deal' and ('has', f[1], f[3]) not in s:
            s = (s - {f}) | {('robbed', f[1], f[2], f[4])}
        elif f[0] == 'present' and ('has', f[1], f[2]) not in s:
            s = (s - {f, ('trust', f[1], f[3])}) | {('grudge', f[1], f[3])}
    return frozenset(s)


class Dead(Exception):
    """Черновик не сложился; текст исключения — причина."""


def draft(w, num, rng):
    """Один черновик истории. Выход: (строки, состояние, первый план, все первые планы, был ли перелом)."""
    who, weak, trouble, wish, goal, extra, days, mustnot = w.starts[num]
    hero = dict(zip('ирдв', who.split(',')))
    goal, days = facts(goal)[0][0], int(days) or 99
    s = frozenset(w.base | set(facts(extra)[0]))
    born = {}                                    # факт -> номер строки, где он появился
    lines = [Line('беда', 'start', f'{hero["и"].capitalize()} ({weak}) {trouble}. Хочет {wish}', '', [])]
    wrongs = {f: 0 for f in s if f[0] in ('robbed', 'lent', 'deceived', 'grudge')}
    clock, used, first, twist, weakdone, why0 = 0, set(), None, False, False, f'цель: {wish}'
    done = set()                                 # уже сделанные ходы вместе с тем, с кем и чем
    fail = None                                  # номер строки, из-за которой сорвался прошлый план

    def put(kind, id, text, reason, uses, new, old):
        """Дописать строку; запомнить, какие факты она создала."""
        lines.append(Line(kind, id, text[0].upper() + text[1:], reason, sorted(set(uses))))
        for f in new - old:
            born[f] = len(lines)
            if f[0] in ('robbed', 'lent', 'deceived', 'grudge'):
                wrongs[f] = clock

    def world_turn(force=False):
        """Задетые отвечают. Обман и кражу замечают не сразу: через ход героя (force — в конце все счета закрываются)."""
        nonlocal s
        for f in sorted(wrongs, key=lambda f: (wrongs[f], f)):
            if f not in s or (not force and clock - wrongs[f] < 1):
                continue
            del wrongs[f]
            p = answer(w, f, s, rng, hero)
            if not p:
                continue
            for st in p:
                old, s = s, do(st.act, st.env, s) - {('hurt', 'H')}
                s = broken_deals(s)
                uses = [born[x] for x in [f] + [sub(y, st.env) for y in st.act.when + st.act.need] if x in born]
                put('ответ', st.act.id, w.say(st.act.text, st.env, hero), st.reason, uses, s, old)
            return True
        return False

    while True:
        if goal in s or ('jailed', 'H') in s:
            if ('jailed', 'H') not in s and world_turn(True):
                if goal not in s:                # взятое отняли назад: это и есть перелом, герой думает заново
                    twist, fail = True, len(lines)
                continue
            break
        if len(lines) >= MAX_L:
            raise Dead('не уложился в 8 строк')
        key = (goal, s, days, bool(fail))        # черновики начинаются одинаково: дерево из того же состояния не строим заново
        if key not in w.memo:
            w.memo[key] = [p for p, _ in solve(w, 'H', goal, s, DEPTH, why0, hero, days, bool(fail))]
        plans = [p for p in w.memo[key] if not any((x.act.id, *x.env.items()) in done for x in p)]  # дважды одной уловкой не берут
        if not plans:
            break                                # способов не осталось: это концовка «не достиг»
        if first is None:
            allp = plans
        plan = pick(rng, plans, used)
        first = first or plan
        for n, st in enumerate(plan):
            a, env = st.act, st.env
            if ('jailed', 'H') in s or not ready(a, env, s):
                twist, fail = True, len(lines)
                break
            uses = [born[x] for x in [sub(y, env) for y in a.when + a.need] if x in born]
            reason = st.reason
            if n == 0 and fail:
                uses.append(fail)
                reason = 'прошлый способ сорвался; ' + reason
            clock += 1
            used.add(a.id)
            done.add((a.id, *env.items()))
            days -= 'slow' in a.tags
            trig, cond, add, dele, text = w.weak[weak]
            tenv = dict(env)
            tenv.setdefault('Z', tenv.get('Y', tenv.get('K', '')))
            for d in a.need:                     # что герой держал в руках ради этого хода
                if d[0] == 'has':
                    tenv['W'] = sub(d, env)[2]
            if not weakdone and a.id in trig and rng.random() < WEAK and all(sub(c, tenv) in s for c in cond) and ('{W' not in text or 'W' in tenv):
                old, s = s, frozenset((s - {sub(f, tenv) for f in dele}) | {sub(f, tenv) for f in add})
                put('слабость', 'слабость', w.say(text, tenv, hero), f'герой {weak}' if weak[-1] != 'я' else f'героиня {weak}',
                    uses or [1], s, old)
                weakdone = twist = True
                fail = len(lines)
                break
            old, s = s, do(a, env, s)
            put('ход', a.id, w.say(a.text, env, hero), reason, uses, s, old)
            before = s
            if world_turn() and (goal in before) and goal not in s:
                twist, fail = True, len(lines)
        if goal not in s and not fail:
            fail = len(lines)
    lost = [w.names[f[2]]['и'] for f in sorted(s) if f[0] == 'paid' and f[1] == 'H']
    angry = [w.names[f[1]]['и'] for f in sorted(s) if f[0] == 'grudge' and f[2] == 'H' and ('jailed', f[1]) not in s]
    price = (['потеряно: ' + ', '.join(lost)] if lost else []) + (['темница'] if ('jailed', 'H') in s else []) \
        + (['позор'] if ('exposed', 'H') in s or ('shame', 'H') in s else []) + (['враги: ' + ', '.join(angry)] if angry else [])
    lines.append(Line('конец', 'end', ('Цель не достигнута' if goal not in s else 'Получил не то, чего хотел' if ('jailed', 'H') in s
        or any(f in s for f in facts(mustnot)[0]) else 'Цель достигнута') + '. Цена: ' + ('; '.join(price) or 'никакой'), '', [len(lines)]))
    if not twist:
        raise Dead('нет перелома')
    if not price:
        raise Dead('герой ничем не заплатил')
    if not MIN_L <= len(lines) <= MAX_L:
        raise Dead('длина не 6–8 строк')
    if any(not l.uses for l in lines[2:]):
        raise Dead('ход не опирается на предыдущие')
    return lines, s, first, allp


def tell(w, num, seed):
    """История начала num при данном seed. Автор переигрывает черновики одного генератора, пока не сойдутся требования ТЗ.
    Выход: (строки, первый план, все планы, номер удачного черновика, причины отказов)."""
    rng, bad = random.Random(f'{num}/{seed}'), {}
    for i in range(1, TRIES + 1):
        try:
            lines, _, first, allp = draft(w, num, rng)
            return lines, first, allp, i, bad
        except Dead as e:
            bad[str(e)] = bad.get(str(e), 0) + 1
    raise SystemExit(f'начало {num}, seed {seed}: решения нет, причины отказов {bad}')


def show(w, num, seed):
    lines, _, _, n, bad = tell(w, num, seed)
    print(f'\n## начало {num}, seed {seed} (черновик {n}, отказы {bad})')
    for i, l in enumerate(lines, 1):
        print(f'{i}. {l.text}' + (f' ({l.reason})' if l.reason else '') + f'   [{l.id} <- {l.uses}]')


def tree(w, num, seed):
    """Первый уровень дерева: способы для цели, сколько планов через каждый, самый короткий; что выбрано."""
    _, first, allp, _, _ = tell(w, num, seed)
    hero = dict(zip('ирдв', w.starts[num][0].split(',')))
    groups = {}
    for p in allp:
        groups.setdefault(p[-1].act.id, []).append(p)
    print(f'\nвсего планов {len(allp)}; выбран: ' + ' -> '.join(w.say(x.act.text, x.env, hero) for x in first))
    for k, ps in sorted(groups.items(), key=lambda t: -len(t[1])):
        print(f'* {k}: планов {len(ps)}, от {min(map(len, ps))} ходов')
        for sig in sorted({' -> '.join(w.say(x.act.text, x.env, hero) for x in p) for p in ps}, key=len)[:4]:
            print('    ', sig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--start', type=int)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--tree', type=int)
    a = ap.parse_args()
    w = World()
    if a.tree:
        tree(w, a.tree, a.seed)
    elif a.start:
        show(w, a.start, a.seed)
    else:
        for n, sd in [(1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (1, 2), (1, 3)]:
            show(w, n, sd)


if __name__ == '__main__':
    main()
