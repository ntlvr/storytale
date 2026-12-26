"""Круг 24.4. Книга не обрывается, рост героя виден, у гибели названы виновные.

Запуск из папки hroniki:
  python -m rounds.round245 cache     журналы миров показа (в __pycache__/corpus233)
  python -m rounds.round245 judge     главы -> книги -> карточки, по миру на файл
  python -m rounds.round245 publish   полка, отчёт и свидетельства в checks245/

Поток данных: журнал -> chapters244.Life (главы жизни и справки о причинах) ->
weave244.weave (отбор по фэнтези и арке) -> tell244.Teller (карточки) -> weave243.shelf.

Мир, баллы drama234 и прежние выпуски не меняются. Настраивали на зёрнах 24601–24620,
24801–24820, 24901–24920, 25001–25020, 25101–25120 и 25201–25220, показываем 25301–25320: этих миров при настройке не видели.
"""
import sys
from collections import Counter

from rounds.common import ROOT, TEMP, batch, generate, read, save
from rounds.round241 import journal

OUT = ROOT/'checks245'
WORLDS = tuple(range(25301, 25321))
WORKERS = 4
SLIM = ('seed', 'hero', 'name', 'score', 'epic', 'end', 'tags', 'namesakes')


def samples():
    return [(23, i) for i in WORLDS]


def verdict(key):
    return TEMP/('books245-%d-%d.json' % key)


def books(w):
    """Все книги мира. У героя с подвигами отдельно ищем и домашнюю историю."""
    from packs.fantasy.search.chapters244 import Life
    from packs.fantasy.search.tell244 import Teller
    from packs.fantasy.search.weave244 import weave
    life = Life(w)
    teller = Teller(w)
    teller.life = life
    out, seen = [], Counter()
    for h in list(w.p):
        if not life.human(h):
            continue
        seen.update(c.tag for c in life.chapters(h))
        first = weave(life, h)
        for b in (first, weave(life, h, plain=True) if not first or first['epic'] else None):
            if not b:
                continue
            try:
                b['cards'] = teller.tell(b)
            except (KeyError, ValueError, IndexError, AttributeError, TypeError) as err:
                b['gap'] = type(err).__name__+' '+str(err)
            # Главы с событиями в файл не кладём: хватает номеров и видов.
            b['chapters'] = [dict(tag=c.tag, year=w.log[c.a].day//360, events=sorted(c.ids)) for c in b['chapters']]
            out.append(b)
    return out, seen


def judge(key):
    """Один мир. Выход — число книг, эпики и пропусков фраз."""
    found, seen = books(journal(key))
    save(verdict(key), dict(books=found, chapters=seen))
    return len(found), sum(b['epic'] for b in found), sum('gap' in b for b in found)


def publish():
    from packs.fantasy.search.weave243 import alike
    from packs.fantasy.search.weave244 import FULL, shelf
    data = [read(verdict(k)) for k in samples()]
    every = [b for d in data for b in d['books']]
    gaps = [b for b in every if 'gap' in b]
    if gaps:
        # Нельзя молча заменить историю, для которой не нашлось слов.
        save(OUT/'gaps.json', gaps)
        raise RuntimeError('Нужны фразы, см. gaps.json. Перевыбор запрещён.')
    chosen = shelf(every)
    save(OUT/'stories.txt', '\n\n'.join(
        f'{n}. {"Эпика" if b["epic"] else "Быт"}\n'+'\n'.join(f'{i}) {c["text"]}' for i, c in enumerate(b['cards'], 1))
        for n, b in enumerate(chosen, 1))+'\n')
    # По этим строкам тест повторяет отбор полки без кэша миров.
    save(OUT/'admitted.json', [{k: b[k] for k in SLIM} | dict(cards=len(b['cards'])) for b in every])
    save(OUT/'evidence.json', [dict(no=n, **b) for n, b in enumerate(chosen, 1)])
    seen, used, top = Counter(), Counter(), Counter()
    for d in data:
        seen.update(d['chapters'])
    for b in every:
        used.update(b['tags'])
    for b in chosen:
        top.update(b['tags'])
    twins = max((alike(x, y) for i, x in enumerate(chosen) for y in chosen[:i]), default=0)
    lines = ['# 24.4 · Цельная книга', '',
             f'Двадцать новых миров, зёрна {WORLDS[0]}–{WORLDS[-1]}. Настройка шла на 24601–24620, 24801–24820, 24901–24920, 25001–25020, 25101–25120 и 25201–25220. Ручных замен на полке нет.', '',
             f'Книг: {len(every)}, из них эпика {sum(b["epic"] for b in every)}. Короче {FULL} карточек, на полку не идут: '
             f'{sum(len(b["cards"]) < FULL for b in every)}. С тёзками: {sum(bool(b["namesakes"]) for b in every)}.', '',
             f'На полке {len(chosen)}: эпика {sum(b["epic"] for b in chosen)}, быт {sum(not b["epic"] for b in chosen)}. '
             f'Разных видов глав {len(top)}, наибольшая доля общих глав у двух книг {twins:.0%}.', '',
             '|Глава|В жизнях|В книгах|На полке|', '|---|---:|---:|---:|',
             *(f'|{t}|{n}|{used[t]}|{top[t]}|' for t, n in seen.most_common()), '',
             '## Чем кончаются книги', '', '|Финал|Книг|На полке|', '|---|---:|---:|',
             *(f'|{t}|{n}|{sum(b["end"] == t for b in chosen)}|' for t, n in Counter(b['end'] for b in every).most_common()), '']
    save(OUT/'report.md', '\n'.join(lines))
    return len(chosen)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    job = sys.argv[1]
    if job == 'cache':
        for k, n in batch(generate, [(k, (100, '')) for k in samples()], WORKERS):
            print(k, n, flush=True)
    elif job == 'judge':
        for key, row in batch(judge, samples(), WORKERS):
            print(key, row)
    elif job == 'publish':
        print(publish())
