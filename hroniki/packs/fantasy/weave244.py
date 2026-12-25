"""Круг 24.3. Отбор книг: фэнтези в каждой книге и драматическая арка.

Требования PV (25 декабря): «мне нужен ФЕНТЕЗИ элемент», «драматической арки нет,
такого в отборе быть не должно», «мелодрамой попахивает». Главы связывает прежний
`weave243`, здесь новые перевёртыши и проверка готовой книги `fits`.
Зовёт `round244.books`.
"""
from .weave243 import FEW, FINAL, LINK, WHOLE, grow, links

# Герой растёт: победил одного — полез на сильнейшего. Образец PV — плотник,
# который одолел дьявола и пошёл на некромантку.
ECHO = {
    ('подвиг:souls', 'подвиг:necromancer'): 5, ('подвиг:cleanse', 'подвиг:necromancer'): 3,
    ('подвиг:tribute', 'подвиг:necromancer'): 4, ('чудовище:hoard', 'подвиг:necromancer'): 4,
    ('подвиг:necromancer', 'подвиг:souls'): 5, ('чудовище:frost', 'подвиг:souls'): 3,
    ('ограблен', 'убит'): 2, ('ограблен', 'предан'): 2,
    ('месть', 'проклятие:moon'): 4, ('чудовище', 'сделка'): 2,
}
STRONG = 4        # перевёртыш слабее — просто похожие дела подряд
# Волшебное: чары, чудовища, ад, мертвецы. Остальное могло случиться и в драме.
MAGIC = {'своя душа', 'подвиг', 'сделка', 'чудовище', 'дань дракону', 'проклятие', 'стал чудовищем', 'великий некромант',
         'стал личом', 'поднял мертвеца', 'поднят из могилы', 'зелье', 'открыл врата ада', 'камень', 'исцеление', 'оловянная корона'}
# Герой сам решил: здесь начинается арка.
WILL = {'подвиг', 'сделка', 'месть', 'великий некромант', 'поднял мертвеца', 'зелье', 'открыл врата ада', 'оловянная корона'}
# В домашней истории решение скромнее: сбежать с любимым, жениться, выручить своего.
# Такая книга годится, только если дальше всё ломает волшебство (`fits`).
HOMEWILL = {'побег', 'свадьба', 'выручил'}
# С героем случилось. Книга из одних несчастий — список, а не история (Лисора).
FATE = {'камень', 'проклятие', 'увечье', 'исцеление', 'своя душа', 'плен', 'предан', 'ограблен', 'свадьба'}
HEART = {'свадьба', 'запрет родителей', 'побег', 'любовь ушла'}
SOFT = {'исцеление', 'свадьба', 'ожил', 'сокровище'}      # такой конец ничего не решает


def magical(c):
    """Волшебная ли глава. Месть — только чудовищу или за нападение оборотня."""
    return c.key in MAGIC or c.key == 'месть' and (c.epic or c.d['cause'].why == 'beast')


def loss(c):
    """Чего герой лишился в главе: в подвиге (scar) или по сделке (loss). None — ничего."""
    e = c.d.get('scar') or c.d.get('loss') if c.key in ('подвиг', 'сделка') else None
    return e.delta.get('loss') if e else None


def answered(bonds):
    """Связи сильнее голой причины: вернулся человек или событие крепко перевернулось."""
    return {ij for ij, (size, why) in bonds.items() if 'тот же человек' in why or turned(size, why)}


def turned(size, why):
    """Крепкий перевёртыш: его доля веса связи не меньше STRONG."""
    return 'перевёртыш' in why and size-LINK*(len(why)-1) >= STRONG


def prune(book, bonds):
    """Выбросить главы, которые ни с чем в книге крепко не связаны: каждая глава должна быть нужна.

    Вход: номера глав и все связи жизни. Выход: номера оставшихся (финал остаётся всегда).
    """
    strong = answered(bonds)
    while True:
        keep = [k for k in book if k == book[-1] or any(k in ij and set(ij) <= set(book) for ij in strong)]
        if keep == book:
            return book
        book = keep


def fits(book, bonds):
    """Годится ли книга. Вход: главы по порядку и связи {(i, j): (вес, почему)}."""
    magic = [magical(c) for c in book]
    home = not any(c.epic for c in book)
    if sum(magic) < 2 or 2*sum(magic) < len(book):
        return False
    if sum(c.key in HEART for c in book) > (2 if home else 1) or book[-1].end in SOFT:
        return False
    # Старость — конец, только если герой с ней спорил: стал личом или добыл молодость.
    if any(c.key == 'своя смерть' for c in book) and not any(
            c.key == 'великий некромант' or c.tag == 'подвиг:undying' and c.d['won'] for c in book):
        return False
    # Нельзя дважды потерять зрение: возвращение глаз осталось за кадром.
    gone = [x for x in map(loss, book) if x]
    if len(gone) != len(set(gone)):
        return False
    # После дьявола и некроманта домашняя забота финалом не станет: книга сдуется.
    if not home and not book[-1].epic and book[-1].key == 'подвиг':
        return False
    if 2*sum(c.key in FATE for c in book) > len(book):
        return False
    # Сделка ради чьей-то свободы и спасение того же человека — одно событие дважды.
    if any(x.key == 'сделка' and y.key == 'выручил' and x.cast & y.cast for x in book for y in book):
        return False
    # Арка: от решения героя к финалу ведёт цепочка сильных связей. Нужны два звена
    # (решение -> перелом -> расплата) либо одно, но с настоящим перевёртышем и ещё
    # тремя главами вокруг: просто знакомого человека в финале мало.
    strong, last = answered(bonds), len(book)-1
    sharp = {ij for ij in strong if turned(*bonds[ij])}
    far = {last: 0}
    for i in range(last-1, -1, -1):
        steps = [far[j] for a, j in strong if a == i and j in far]
        if steps:
            far[i] = max(steps)+1
    will = WILL | HOMEWILL if home and magic[-1] else WILL
    return any(book[i].key in will and (n >= 2 or (i, last) in sharp and len(book) > 3 or home and i in far and len(book) >= FEW) for i, n in far.items())


def weave(life, h, plain=False):
    """Лучшая книга жителя h, прошедшая `fits`. Вход и выход как у `weave243.weave`.

    К каждому финалу пробуем три набора глав: всю жизнь, жизнь без любовных глав и
    только волшебное с решениями героя. Иначе жадный отбор набирает свадьбы и плены,
    и книга с хорошей аркой внутри отпадает целиком.
    """
    chapters = life.chapters(h)
    if plain:
        if any(c.key in WHOLE and c.epic for c in chapters):
            return None
        chapters = [c for c in chapters if not c.epic]
    if len(chapters) < FEW:
        return None
    bonds = links(life, chapters, ECHO)
    best = None
    diets = (lambda c: True, lambda c: c.key not in HEART, lambda c: magical(c) or c.key in WILL)
    for last, c in enumerate(chapters):
        if c.end not in FINAL:
            continue
        for diet in diets:
            take = {ij: b for ij, b in bonds.items() if all(k == last or diet(chapters[k]) for k in ij)}
            if not any(j == last for _, j in take):
                continue
            total, book, _ = grow(life, h, chapters, take, last)
            book = prune(book, take)
            inner = {(book.index(i), book.index(j)): b for (i, j), b in take.items() if i in book and j in book}
            picked = [chapters[i] for i in book]
            if len(book) < FEW or not fits(picked, inner):
                continue
            total += 1.5*len({x.tag for x in picked})
            if best is None or total > best['score']:
                best = dict(hero=h, name=life.p[h].name, seed=life.w.seed, score=round(total, 2), epic=any(x.epic for x in picked),
                            tags=[x.tag for x in picked], end=picked[-1].end, chapters=picked,
                            bonds=[[i, j, *b] for (i, j), b in inner.items()])
    return best
