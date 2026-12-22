#!/usr/bin/env python3
"""Рассказчик: premise игрока + маршрут из engine.py + слова жанра = 12 карточек текста.
Сам жанров не знает: всё жанровое лежит в packs/<жанр>/entities.json (сущности, формат ТЗ пакета 2026-12-22)
и packs/<жанр>/words.txt (фразы к ходам).

  python3 tell.py fantasy --premises                     какие premise складываются, а какие нет и почему
  python3 tell.py fantasy --hero Фома --thing пирог --event свадьба --start s_debt --end e_ally [--ids]
  python3 tell.py noir --books 4 --seed 2                несколько случайных книг, ходы между книгами не повторяются

Premise = герой (слабость) + вещь (скрытое свойство) + событие (чужое дело). Подвох есть, если
  weakness_trigger[слабость] содержит trigger свойства, а harm свойства входит в broken_by события."""
import argparse, itertools, json, os, random, re
from collections import Counter
from engine import HERE, Graph, load_moves, why

CASE = {'р': 'род', 'д': 'дат', 'в': 'вин', 'т': 'тв', 'п': 'пр', None: 'им'}
MAX_WORDS = 24            # потолок карточки: PV просит короче; длиннее — печатаем пометку для правки


class Pack:
    """Пакет жанра с диска. words: {ход: [поля строки]}; graph — граф только из ходов, к которым есть слова."""
    def __init__(self, name):
        d = os.path.join(HERE, 'packs', name)
        self.e = json.load(open(os.path.join(d, 'entities.json'), encoding='utf-8'))
        self.words = {}
        for line in open(os.path.join(d, 'words.txt'), encoding='utf-8'):
            if line.strip() and line[0] != '#':
                k, *v = self.split(line)
                self.words[k] = v
        moves = load_moves()
        assert not set(self.words) - set(moves), set(self.words) - set(moves)
        self.graph = Graph({k: m for k, m in moves.items() if k in self.words})

    @staticmethod
    def split(line):
        """Режет строку по « | », не трогая «|» внутри слотов вида {Г?он|она}."""
        return [x.strip() for x in re.split(r'\|(?![^{}]*\})', line)]

    def person(self, pid):
        return next(p for p in self.e['people'] if p['id'] == pid)


def twist(pack, hero, thing, event):
    """Складывается ли premise. Выход: (свойство, None) или (None, причина отказа словами для игрока)."""
    reasons = []
    for p in thing['properties']:
        if not p['hidden']:
            continue
        if p['trigger'] not in pack.e['weakness_trigger'][hero['weakness']]:
            reasons.append(f"{hero['name']} ({hero['weakness']}) не станет «{p['trigger']}»")
        elif p['harm'] not in event['broken_by']:
            reasons.append(f"«{p['harm']}» не сорвёт дело «{event['name']}»")
        else:
            return p, None
    return None, '; '.join(reasons)


def render(pack, path, hero, thing, event, prop):
    """Маршрут -> 12 строк. Подставляет сущности в слоты, другого изменения текста нет."""
    power, _, gain, *echo = pack.words[path[0].id]
    echo = dict(zip(('paid', 'stays', 'turned'), echo))
    who = {'Г': hero, 'Д': pack.person(event['who_needs']), 'С': pack.person(power), 'В': thing}
    part = {'ремесло': hero['craft'], 'дело': event['ask'], 'намёк': prop['hint'], 'отговорка': hero['excuse'],
            'спасение': event['saved'],
            # имя только что прозвучало в отговорке, поэтому дальше местоимение
            'срабатывание': re.sub(r'^\{Г\} ', '{Г?Он|Она} ', prop['fires']), 'срыв': event['fail'][prop['harm']], 'добыча': gain,
            'эхо': echo[next(iter(path[-1].give & set(echo)))]}

    met = set()                                 # кого читатель уже знает: Д при первом появлении зовём с титулом

    def slot(m):
        if m[1] in part:
            return part[m[1]]
        p = who[m[1]]
        if m[3] is not None:
            return m[4] if p['gender'] == 'ж' else m[3]
        title = '' if m[1] in met or 'title' not in p else p['title'][CASE[m[2]]] + ' '
        met.add(m[1])
        return title + p['cases'][CASE[m[2]]]

    out = []
    for m in path:
        t = pack.words[m.id][1 if m.step == 1 else 0]
        for _ in range(2):                      # второй проход — слоты внутри подставленных фраз
            t = re.sub(r'\{([^{}.?|]+)(?:\.(.))?(?:\?([^|{}]*)\|([^{}]*))?\}', slot, t)
        out.append(re.sub(r'(^|[.!?»] )([«]?)([а-яё])', lambda k: k[1] + k[2] + k[3].upper()
                          if not k[1].startswith(('!', '?', '»')) else k[0], t))
    return out


def book(pack, start, end, hero, thing, event, rnd, fresh, ids=False):
    """Собрать и напечатать одну книгу. fresh — счётчик ходов прошлых книг (см. Graph.sample)."""
    prop, no = twist(pack, hero, thing, event)
    if no:
        return print('Premise не складывается:', no)
    path = pack.graph.sample(start, end, rnd, fresh)
    if not path:
        return print(f'Пара {start} -> {end} не сходится на словах этого жанра')
    fresh.update(m.id for m in path[1:11])
    print(f"\n### {hero['name']} ({hero['weakness']}) + {thing['name']} ({prop['effect']}) + {event['name']}"
          f" | {path[0].gloss} -> {path[-1].gloss} | маршрутов {pack.graph.count(start, end)}")
    for i, (m, t) in enumerate(zip(path, render(pack, path, hero, thing, event, prop)), 1):
        n = len(re.findall(r'[\w-]+', t))
        print(f'{i}. {t}' + (f'  [{m.id}]' if ids else '') + (f'  !!{n}' if n > MAX_WORDS else ''))
    if ids:
        print('   причины:', ' '.join(f'{a}→{b}:{f}' for a, b, f in why(path)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pack')
    for k in ('hero', 'thing', 'event', 'start', 'end'):
        ap.add_argument('--' + k)
    ap.add_argument('--premises', action='store_true')
    ap.add_argument('--ids', action='store_true')
    ap.add_argument('--books', type=int, default=1)
    ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    pack, rnd, fresh = Pack(a.pack), random.Random(a.seed), Counter()
    pick = lambda kind, want: [x for x in pack.e[kind] if not want or x['name'] == want]
    trios = list(itertools.product(pick('hero', a.hero), pick('thing', a.thing), pick('event', a.event)))
    if a.premises:
        for t in trios:
            print(' + '.join(x['name'] for x in t), '->', twist(pack, *t)[1] or 'ДА')
        return
    if len(trios) > 1:
        trios = [t for t in trios if twist(pack, *t)[0]]
    starts = [a.start] if a.start else [m.id for m in pack.graph.by[1]]
    ends = [a.end] if a.end else [m.id for m in pack.graph.by[12]]
    rnd.shuffle(trios); rnd.shuffle(starts); rnd.shuffle(ends)
    for i in range(a.books):
        book(pack, starts[i % len(starts)], ends[i % len(ends)], *trios[i % len(trios)], rnd, fresh, a.ids)


if __name__ == '__main__':
    main()
