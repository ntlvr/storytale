"""Круг 24.2. Книга из связанных глав одной жизни и полка без повторов.

Зачем. Главы (`chapters243`) сами по себе — список происшествий. История выходит,
когда поздняя глава отвечает ранней: тот же человек, та же причина или
перевёртыш (ему вернули душу, потом он сам пошёл за чужими). Здесь считаются
такие связи, по ним выбираются 3–6 глав и финал.

`weave(life, h)` -> лучшая книга жителя или None. Зовёт `round243.judge`.
`shelf(books)` -> полка: половина эпики, половина быта, без похожих книг.
Имён, зёрен и готовых сюжетов нет.
"""
from itertools import combinations

# Перевёртыши: ранняя глава -> поздняя, которая ей отвечает. Число — вес связи.
# 3 — столько же, сколько общий человек; 5 — ирония, которую видно сразу.
ECHO = {
    ('своя душа', 'подвиг:souls'): 6, ('сделка', 'подвиг:souls'): 4, ('открыл врата ада', 'подвиг:seal'): 6,
    ('открыл врата ада', 'своя душа'): 5, ('открыл врата ада', 'подвиг:souls'): 4, ('открыл врата ада', 'подвиг:cleanse'): 4,
    ('подвиг:seal', 'подвиг:souls'): 3, ('сделка', 'своя душа'): 4, ('своя душа', 'сделка'): 4,
    ('подвиг:necromancer', 'великий некромант'): 6, ('подвиг:necromancer', 'поднят из могилы'): 5,
    ('подвиг:necromancer', 'поднял мертвеца'): 5, ('великий некромант', 'поднят из могилы'): 6,
    ('поднял мертвеца', 'поднят из могилы'): 6, ('подвиг:undying', 'своя смерть'): 6, ('подвиг:undying', 'убит'): 5,
    ('подвиг:undying', 'поднят из могилы'): 5, ('стал личом', 'своя смерть'): 4, ('великий некромант', 'стал личом'): 4,
    ('великий некромант', 'своя смерть'): 3, ('дань дракону', 'подвиг:tribute'): 6, ('дань дракону', 'чудовище:hoard'): 6,
    ('подвиг:underworld', 'подвиг:souls'): 3, ('подвиг:tribute', 'чудовище:hoard'): 4, ('подвиг:egg', 'чудовище:hoard'): 5,
    ('плен', 'выручил'): 2, ('отказ', 'трон'): 2, ('трон', 'свергнут'): 5, ('чудовище:spider', 'стал чудовищем:spider'): 6,
    ('чудовище:troll', 'стал чудовищем:troll'): 6, ('чудовище:basilisk', 'стал чудовищем:basilisk'): 6,
    ('стал чудовищем', 'убит'): 4, ('проклятие:moon', 'проклятие:moon'): 3, ('поднял мертвеца', 'подвиг:necromancer'): 3,
    ('свадьба', 'камень'): 3, ('камень', 'свадьба'): 3, ('камень', 'любовь ушла'): 5, ('месть', 'камень'): 3,
    ('отказ', 'оловянная корона'): 4, ('свергнут', 'оловянная корона'): 5, ('оловянная корона', 'трон'): 6,
    ('оловянная корона', 'сделка'): 3, ('увечье', 'исцеление'): 3, ('любовь ушла', 'зелье'): 5, ('запрет родителей', 'побег'): 3,
    ('сокровище', 'открыл врата ада'): 4, ('увечье', 'сделка'): 3, ('камень', 'чудовище:basilisk'): 6,
}
# Сколько стоит финал: смерть и расплата закрывают книгу сильнее свадьбы.
FINAL = {'гибнет на подвиге': 5, 'подвиг': 4, 'цена подвига': 2, 'расплата': 3, 'месть': 2,
         'гибнет от врага': 4, 'пощада': 2, 'победа над чудовищем': 5, 'спасение': 2, 'удар по близкому': 4,
         'отпустил мертвеца': 3, 'не отпустил мертвеца': 3, 'слуга после смерти': 3, 'свадьба': 2, 'трон': 4,
         'свергнут': 4, 'убит': 3, 'отомстили за героя': 4, 'своя смерть': 2,
         'ожил': 4, 'славу вернули': 4, 'слава досталась другому': 5, 'исцеление': 2, 'оловянная корона': 5, 'сокровище': 2}
LINK = 3          # одна общая причина или общий человек
FEW, MANY = 3, 6  # глав в книге: по 1–2 карточки на главу, выходит 6–12 карточек
WHOLE = ('великий некромант', 'стал личом', 'стал чудовищем')
ANCHORED = ('украли славу', 'исцеление')     # главы, которым нужен свой ранний факт в той же книге
SHORT = 6         # карточек на полке не меньше: «слишком коротко, прям совсем» (PV)
PEOPLE = 5        # названных людей кроме героя, больше PV считает перебором
NEED = 3          # меньше этого глава только занимает место: связь есть, а событие пустое
SAME = 1          # глав одного вида в книге: повторы и были жалобой PV


def echo(x, y, more={}):
    """Вес перевёртыша. more — добавочная таблица следующих кругов (`weave244.ECHO`)."""
    return max(max(t.get((a, b), 0) for t in (ECHO, more)) for a in (x.key, x.tag) for b in (y.key, y.tag))


def links(life, chapters, more={}):
    """Веса связей между главами: {(i, j): (вес, почему)}, i раньше j."""
    roots = [life.roots(c.ids) for c in chapters]
    out = {}
    for i, j in combinations(range(len(chapters)), 2):
        x, y = chapters[i], chapters[j]
        if y.a <= x.a or y.z <= x.z:
            continue
        why, size = [], 0
        if roots[j] & x.ids and not x.ids & y.ids:
            size, why = size+LINK, why+['причина']
        both = {p for p in x.cast & y.cast}
        if both:
            size, why = size+LINK, why+['тот же человек']
        back = echo(x, y, more)
        if back:
            size, why = size+back, why+['перевёртыш']
        # Поднять могут любого мёртвого. Это ответ на прежнюю жизнь, только если
        # поднял знакомый читателю человек или герой сам имел дело с мертвецами.
        if y.key == 'поднят из могилы' and why == ['причина']:
            continue
        # Украденная слава понятна, только если в книге есть сам подвиг, а
        # возвращённая рука — если читатель видел, как герой её потерял.
        if y.key in ANCHORED and y.d['fact'].id not in x.ids:
            continue
        if size:
            out[i, j] = size, why
    return out


def clash(life, h, x, y):
    """Главы спорят друг с другом, и рядом им в книге не место.

    1. Пока герой стоит камнем, он ничего не делает. Мир иногда об этом забывает
       (письма и клятвы каменных людей — известная ошибка мира), книга не должна.
    2. Два брака подряд без объяснения, куда делся первый супруг.
    """
    for a, b in ((x, y), (y, x)):
        if a.key == 'камень' and any(a.a < n < a.z and life.L[n].a == h and life.L[n].kind != 'hex' for n in b.ids):
            return True
    mates = {i for i in x.cast | y.cast if frozenset((h, i)) in life.unions}
    return len(mates) > 1


def grow(life, h, chapters, bonds, last):
    """Книга с финалом last: идём назад и берём главы, связанные с уже взятыми."""
    book, people = [last], set(chapters[last].cast)
    total = FINAL[chapters[last].end]+chapters[last].mass
    joined = []
    while len(book) < MANY:
        best = None
        for i in range(last):
            x = chapters[i]
            if x.key in ANCHORED and not any((k, i) in bonds for k in book):
                continue
            if i in book or sum(chapters[k].key == x.key and (x.tag == chapters[k].tag or x.key != 'подвиг') for k in book) >= SAME:
                continue
            if any(clash(life, h, x, chapters[k]) for k in book):
                continue
            if len(people | x.cast) > PEOPLE or any(x.ids & chapters[k].ids for k in book):
                continue
            tie = sum(bonds[min(i, k), max(i, k)][0] for k in book if (min(i, k), max(i, k)) in bonds)
            # Новый человек, который больше нигде не нужен, читателю в тягость.
            gain = tie+x.mass-1.2*len(x.cast-people)
            if tie and gain > NEED and (best is None or gain > best[0]):
                best = gain, i
        if not best:
            break
        total += best[0]
        book.append(best[1])
        people |= chapters[best[1]].cast
        joined.append(best[1])
    return total, sorted(book), people


def weave(life, h, plain=False):
    """Лучшая книга жителя h. None, если связной истории нет.

    plain — только бытовые главы. Так у человека, который однажды сходил в поход,
    может найтись и домашняя история. Великих некромантов и чудовищ сюда не
    пускаем: промолчать о таком значило бы обмануть читателя.
    """
    chapters = life.chapters(h)
    if plain:
        if any(c.key in WHOLE for c in chapters):
            return None
        chapters = [c for c in chapters if not c.epic]
    if len(chapters) < FEW:
        return None
    bonds = links(life, chapters)
    best = None
    for last, c in enumerate(chapters):
        if c.end not in FINAL:
            continue
        # Финал обязан отвечать чему-то раньше: смерть от чумы через 13 лет
        # после истории ничему не отвечает и финалом не станет.
        if not any((i, last) in bonds for i in range(last)):
            continue
        total, book, people = grow(life, h, chapters, bonds, last)
        if len(book) < FEW or not any((i, last) in bonds for i in book[:-1]):
            continue
        kinds = {chapters[i].tag for i in book}
        total += 1.5*len(kinds)
        if best is None or total > best['score']:
            picked = [chapters[i] for i in book]
            # Быт — книга, где боссов и подвигов нет вовсе. Проклятия, зелья и
            # ожившие мертвецы остаются: это тот же фэнтези-мир, только без войн.
            best = dict(hero=h, name=life.p[h].name, seed=life.w.seed, score=round(total, 2), epic=any(x.epic for x in picked),
                        tags=[x.tag for x in picked], end=picked[-1].end, chapters=picked,
                        bonds=[[book.index(i), book.index(j), *bonds[i, j]] for i, j in bonds if i in book and j in book])
    return best


def alike(x, y):
    """Доля общих глав у двух книг: 0 — ничего общего, 1 — одна и та же."""
    a, b = set(x['tags']), set(y['tags'])
    return len(a & b)/min(len(a), len(b))


def shelf(books, size=10, fresh=False, once=()):
    """Полка: поровну эпики и быта (решение PV), одна книга из мира.

    Похожая книга теряет балл вчетверо сильнее, чем весит обычная связь, поэтому
    вторая книга с теми же главами попадает на полку только при нехватке других.
    fresh — ещё и начинаться книги должны по-разному (круг 24.3), пока есть из чего выбрать.
    once — главы, которым на полке хватит одной книги (круг 24.4: личи).
    """
    chosen, seeds = [], set()
    half = {True: size//2, False: size-size//2}
    rest = [b for b in books if not b.get('namesakes') and 'gap' not in b and len(b['cards']) >= SHORT]
    while len(chosen) < size:
        best = None
        turn = not (len(chosen) % 2)               # чередуем: эпика, быт
        turn = turn if half[turn] else not turn
        for b in rest:
            if any(t in once and t in c['tags'] for t in b['tags'] for c in chosen):
                continue
            if b['seed'] in seeds or b['epic'] != turn or any(c['name'] == b['name'] for c in chosen):
                continue
            used = [t for c in chosen for t in c['tags']]
            heads = [t.split(':')[0] for t in used]
            again = 100*(fresh and any(c['tags'][0] == b['tags'][0] for c in chosen))
            fine = again+4*LINK*max((alike(b, c) for c in chosen), default=0)+4*sum(used.count(t) for t in b['tags']) \
                + 2*sum(heads.count(t) for t in {t.split(':')[0] for t in b['tags']}) + 8*sum(c['end'] == b['end'] for c in chosen)
            value = b['score']-fine
            if best is None or (value, -b['seed']) > (best[0], -best[1]['seed']):
                best = value, b
        if not best:
            if half[turn] and half[not turn]:
                half[turn] = 0
                continue
            break
        half[turn] -= 1
        chosen.append(best[1])
        seeds.add(best[1]['seed'])
    return chosen
