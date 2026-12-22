#!/usr/bin/env python3
"""Ядро историй: рекурсия от цели героя. Слов жанра тут нет, всё берётся из pack.txt.

Зачем: собрать 12 карточек по 12 шагам мономифа так, чтобы каждая вытекала из предыдущих.
Цикл данных: load(pack.txt) -> obtain() ищет назад, от цели -> play() проигрывает план вперёд
  и смотрит, что вышло на деле -> tell() раскладывает случившееся по 12 шагам и достаёт фразы.
Связано: check.py зовёт World, plans, play, tell и меряет повторы и ошибки.
Запуск: python3 engine.py [seed] [сколько книг]
"""
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent


class World:
    """Пакет жанра в памяти. ent[id] = (род, [5 падежей]), kind[вид] = [id], txt[ключ] = фраза,
    sign[ключ] = знак исхода (+ - ! ~), см. шапку pack.txt."""

    def __init__(self, path=HERE / 'pack.txt'):
        self.ent, self.kind, self.txt, self.sign = {}, {}, {}, {}
        for n, line in enumerate(Path(path).read_text(encoding='utf-8').splitlines(), 1):
            if not line.strip() or line.startswith('#'):
                continue
            key, _, val = line.partition(' = ')
            assert val, f'строка {n}: нет « = »'
            if key.startswith('ent.'):
                _, kind, i = key.split('.')
                g, forms = val.split(' | ')
                forms = forms.split(', ')
                assert len(forms) == 5, f'строка {n}: нужно 5 падежей'
                self.ent[i] = (g, forms)
                self.kind.setdefault(kind, []).append(i)
                continue
            s = key[-1] if key[-1] in '+-!~' else ''
            key = key.rstrip('+-!~')
            assert key not in self.txt, f'строка {n}: повтор {key}'
            self.txt[key], self.sign[key] = val, s

    def under(self, prefix):
        """Последние части ключей с данным началом: under('rumor.dragon') -> вещи против дракона."""
        return [k.rsplit('.', 1)[1] for k in self.txt if k.rsplit('.', 1)[0] == prefix]


def obtain(w, thing, helper, busy, depth):
    """Рекурсия: как добыть вещь. Отдаёт списки шагов (хранитель, вещь, способ), первый шаг = первое дело.

    Способ 'pass': помощник справляется с хранителем. Способ 'swap': хранитель хочет другую вещь,
    и тогда сначала надо добыть её, то есть obtain() зовёт сама себя.
    busy = кто уже занят в истории, depth = сколько ещё раз можно уйти глубже."""
    for g in w.kind['beast']:
        if g in busy:
            continue
        if f'pass.{g}.{helper}' in w.txt:
            yield [(g, thing, 'pass')]
        if depth:
            for other in w.under(f'want.{g}'):
                if other != thing:
                    for sub in obtain(w, other, helper, busy | {g}, depth - 1):
                        yield sub + [(g, thing, 'swap')]


def plans(w, hero, goal, depth=1):
    """Все планы: кто держит цель -> какая вещь его берёт (по слуху) -> как её добыть."""
    for boss in w.kind['beast']:
        for thing in w.under(f'rumor.{boss}'):
            for helper in w.kind['helper']:
                for steps in obtain(w, thing, helper, {boss}, depth):
                    yield dict(hero=hero, goal=goal, boss=boss, thing=thing, helper=helper, steps=steps)


def play(w, p):
    """Проиграть план вперёд. Отдаёт список развязок или [], если история не складывается.

    Обманутый хранитель обязан вернуться: если на это нет места, история не годится.
    Вещь подвела -> остаётся умение героя, а последняя помеха решается вещью или помощником.
    Вещь сработала -> цель взята, но обманутый хранитель приходит мстить, и умение нужно против него.
    Вещь сработала, а мстить некому -> героя ничто не испытало, это не история."""
    robbed = [g for g, _, how in p['steps'] if how == 'pass' and w.sign[f'pass.{g}.{p["helper"]}'] == '!']
    if w.sign[f'use.{p["boss"]}.{p["thing"]}'] == '-':
        if f'skill.{p["boss"]}.{p["hero"]}' not in w.txt or robbed:
            return []
        return [dict(p, kind='подвела', foe=p['boss'], fix=x)
                for x in (p['thing'], p['helper']) if f'fix.{p["goal"]}.{x}' in w.txt]
    g = p['steps'][-1][0]
    if robbed == [g]:
        return [dict(p, kind='месть', foe=g, fix=None)]
    return []


def tell(w, s):
    """История s из play() -> 12 строк. Роль шага решает, какое событие на нём показать."""
    last = s['steps'][-1]
    who = dict(H=s['hero'], B=s['boss'], P=s['helper'], T=s['thing'], G=last[0], C=s['foe'])

    def say(key, **more):
        """Достать фразу и подставить имена в нужном падеже и роде; more перекрывает роли."""
        m = {**who, **more}
        t = w.txt[key]
        for name in ('rumor', 'to', 'want', 'calm', 'carry'):
            t = t.replace('{%s}' % name, m.get(name, ''))
        t = re.sub(r'\{([A-Z])(\d?)\}', lambda x: w.ent[m[x[1]]][1][int(x[2] or 1) - 1], t)
        t = re.sub(r'\[([A-Z]):([^\]]+)\]',
                   lambda x: (x[2].split('|') + ['', '', ''])['мжсн'.index(w.ent[m[x[1]]][0])], t)
        # заглавная в начале фразы и после точки (подставленные имена существ строчные)
        return re.sub(r'(^«?|[.!?]»? «?)([а-яё])', lambda x: x[1] + x[2].upper(), t)

    h, b, th, pl, goal = s['hero'], s['boss'], s['thing'], s['helper'], s['goal']
    out = [say(f'intro.{h}'), say(f'call.{goal}'), say(f'fear.{h}'),
           say(f'join.{pl}', calm=w.txt[f'calm.{h}'])]
    g = last[0]
    out.append(say('t.go', rumor=w.txt[f'rumor.{b}.{th}'], to=w.txt[f'to.{g}']))
    if last[2] == 'pass':
        out.append(say(f'pass.{g}.{pl}'))
        out.append(say(f'arrive.{b}', carry=w.txt[f'carry.{th}']) + ' ' + say(f'seen.{goal}'))
        out.append(say(f'use.{b}.{th}'))
    else:
        k, other, _ = s['steps'][0]
        out.append(say('t.swap', U=other, K=k, want=w.txt[f'want.{g}.{other}'], to=w.txt[f'to.{k}']))
        out.append(say(f'pass.{k}.{pl}', T=other) + ' ' + say('t.traded'))
        out.append(say('t.enter') + ' ' + say(f'use.{b}.{th}'))
    fight = say(f'skill.{s["foe"]}.{h}')
    if s['kind'] == 'подвела':
        out += [fight + ' ' + say(f'got.{goal}'), say(f'trouble.{goal}'), say(f'fix.{goal}.{s["fix"]}')]
    else:
        out += [say(f'grab.{goal}'), say(f'back.{g}'), fight]
    out.append(say(f'end.{goal}') + ' ' + say(f'after.{s["foe"]}.{h}'))
    return out


def shape(s):
    """Форма истории для подсчёта повторов: чем обернулась вещь + сколько раз ходили за вещами."""
    return s['kind'], len(s['steps'])


def shelf(w, seed, n):
    """n книг одного автора подряд. Автор помнит прошлые книги: чем чаще герой, цель, существо, вещь,
    помощник или форма уже были, тем реже берутся снова. Из равных выбирает жребий seed."""
    rnd, used, out = random.Random(seed), {}, []
    for _ in range(n):
        def fresh(kind):
            low = min(used.get(x, 0) for x in w.kind[kind])
            return rnd.choice([x for x in w.kind[kind] if used.get(x, 0) == low])
        hero, goal = fresh('hero'), fresh('goal')
        pool = [s for p in plans(w, hero, goal) for s in play(w, p)]

        def marks(s):
            return [hero, goal, s['boss'], s['thing'], s['helper'], shape(s)] + [x[0] for x in s['steps']] \
                + [('соперник', s['foe'])] * 3  # с кем главная встреча, заметнее всего: вес тройной
        cost = [sum(used.get(m, 0) for m in marks(s)) for s in pool]
        low = min(cost)
        s = rnd.choice([x for x, c in zip(pool, cost) if c == low])
        for m in marks(s):
            used[m] = used.get(m, 0) + 1
        out.append(s)
    return out


if __name__ == '__main__':
    world = World()
    a = [int(x) for x in sys.argv[1:]] + [1, 5][len(sys.argv) - 1:]
    for story in shelf(world, a[0], a[1]):
        print('\n##', story['hero'], story['goal'], story['boss'], story['thing'], story['helper'],
              story['steps'], story['kind'], story['fix'])
        for i, line in enumerate(tell(world, story), 1):
            print(f'{i}. {line}')
