#!/usr/bin/env python3
"""Ядро историй: рекурсия от цели героя. Слов жанра тут нет, всё берётся из pack.txt.

Зачем: собрать 12 карточек по 12 шагам мономифа так, чтобы каждая вытекала из предыдущих.
Цикл данных: World(pack.txt) -> plans() ищет назад, от цели -> play() проигрывает план вперёд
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
    sign[ключ] = знак исхода (+ - ! ~ *), см. шапку pack.txt."""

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
            s = key[-1] if key[-1] in '+-!~*' else ''
            key = key.rstrip('+-!~*')
            assert key not in self.txt, f'строка {n}: повтор {key}'
            self.txt[key], self.sign[key] = val, s

    def under(self, prefix):
        """Последние части ключей с данным началом: under('rumor.dragon') -> вещи против дракона."""
        return [k.rsplit('.', 1)[1] for k in self.txt if k.rsplit('.', 1)[0] == prefix]


def plans(w, hero, goal):
    """Рекурсия от цели назад: цель у врага -> врага берёт вещь (по слуху) -> вещь у хранителя -> его проходит
    помощник. Глубже одного похода за вещью не ходим: это бюджет PV, с обменами читатель теряется."""
    for foe in w.kind['beast']:
        for thing in w.under(f'rumor.{foe}'):
            for guard in w.kind['beast']:
                if guard == foe:
                    continue
                for helper in w.under(f'pass.{guard}'):
                    yield dict(hero=hero, goal=goal, boss=foe, thing=thing, guard=guard, helper=helper)


def play(w, p):
    """Проиграть план вперёд. Отдаёт список развязок или [], если история не складывается.

    Вещь подвела -> врага берёт умение героя, потом упирается сама цель; решает помощник или бывший враг.
    Вещь сработала -> цель взята, но обманутый хранитель приходит за вещью, и умение нужно против него.
    Обманутый хранитель обязан вернуться, а не обманутому возвращаться незачем: иначе ход без причины."""
    failed = w.sign[f'use.{p["boss"]}.{p["thing"]}'] == '-'
    robbed = w.sign[f'pass.{p["guard"]}.{p["helper"]}'] == '!'
    if failed == robbed:
        return []
    if robbed:
        return [dict(p, kind='месть', foe=p['guard'], fix=None)]
    fixes = [p['helper']]
    if w.sign[f'skill.{p["boss"]}.{p["hero"]}'] != '*':  # уснувший враг помочь уже не может
        fixes.append('foe')
    return [dict(p, kind='подвела', foe=p['boss'], fix=x) for x in fixes]


def cast(s):
    """Все, кого читатель должен запомнить: (действующие лица, вещи). Бюджет проверяет check.py."""
    return {s['hero'], s['helper'], s['guard'], s['boss'], s['goal']}, {s['thing']}


def tell(w, s):
    """История s из play() -> 12 строк. Роль шага решает, какое событие на нём показать."""
    who = dict(H=s['hero'], B=s['boss'], P=s['helper'], T=s['thing'], G=s['guard'], C=s['foe'], Z=s['goal'])

    def say(key, **more):
        """Достать фразу, вставить куски more ({win}, {calm}...) и имена в нужном падеже и роде."""
        t = w.txt[key]
        for name, val in more.items():
            t = t.replace('{%s}' % name, val)
        t = re.sub(r'\{([A-Z])(\d?)\}', lambda x: w.ent[who[x[1]]][1][int(x[2] or 1) - 1], t)
        t = re.sub(r'\[([A-Z]):([^\]]+)\]',
                   lambda x: (x[2].split('|') + ['', '', ''])['мжсн'.index(w.ent[who[x[1]]][0])], t)
        # заглавная в начале фразы и после точки (подставленные имена существ строчные)
        return re.sub(r'(^«?|[.!?]»? «?)([а-яё])', lambda x: x[1] + x[2].upper(), t)

    h, b, g, th, goal = s['hero'], s['boss'], s['guard'], s['thing'], s['goal']
    out = [say(f'intro.{h}'), say(f'call.{goal}'), say(f'fear.{h}'),
           say(f'join.{s["helper"]}', calm=w.txt[f'calm.{h}']),
           say('t.go', rumor=w.txt[f'rumor.{b}.{th}'], to=w.txt[f'to.{g}']),
           say(f'pass.{g}.{s["helper"]}'),
           say(f'arrive.{b}', carry=w.txt[f'carry.{th}']),
           say(f'use.{b}.{th}')]
    failed = s['kind'] == 'подвела'
    fight = say(f'skill.{s["foe"]}.{h}', win=w.txt['win.foe' if failed else 'win.guard'])
    if failed:
        out += [fight, say(f'trouble.{goal}'), say(f'fix.{goal}.{s["fix"]}')]
    else:
        out += [say(f'grab.{goal}'), say(f'back.{g}'), fight]
    return out + [say(f'end.{goal}') + ' ' + say(f'after.{s["foe"]}.{h}')]


def shelf(w, seed, n):
    """n книг одного автора подряд. Автор помнит прошлые книги: чем чаще герой, цель, существо, вещь,
    помощник или форма уже были, тем реже берутся снова. Из равных выбирает жребий seed."""
    rnd, used, out = random.Random(seed), {}, []

    def marks(s):
        # с кем главная встреча, заметнее всего, поэтому её вес тройной
        return [s[k] for k in ('hero', 'goal', 'boss', 'guard', 'thing', 'helper', 'kind')] + [('враг', s['foe'])] * 3
    for _ in range(n):
        pool = [s for h in w.kind['hero'] for z in w.kind['goal'] for p in plans(w, h, z) for s in play(w, p)]
        cost = [sum(used.get(m, 0) for m in marks(s)) for s in pool]
        low = min(cost)
        s = rnd.choice([x for x, c in zip(pool, cost) if c == low])
        for m in marks(s):
            used[m] = used.get(m, 0) + 1
        out.append(s)
    return out


if __name__ == '__main__':
    world = World()
    a = [int(x) for x in sys.argv[1:]] + [1, 1][len(sys.argv) - 1:]
    for story in shelf(world, a[0], a[1]):
        print('\n##', *story.values())
        for i, line in enumerate(tell(world, story), 1):
            print(f'{i}. {line}')
