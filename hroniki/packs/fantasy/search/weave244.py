"""Круг 24.3. Отбор книг: фэнтези в каждой книге и драматическая арка.

Требования PV (25 декабря): «мне нужен ФЕНТЕЗИ элемент», «драматической арки нет,
такого в отборе быть не должно», «мелодрамой попахивает». Главы связывает прежний
`weave243`, здесь новые перевёртыши и проверка готовой книги `fits`.
Зовёт `round244.books`.
"""
from .chapters243 import NOISE
from . import weave243
from .weave243 import ANCHORED, FEW, FINAL, LINK, WHOLE, grow, links

# Герой растёт: победил одного — полез на сильнейшего. Образец PV — плотник,
# который одолел дьявола и пошёл на некромантку.
ECHO = {
    ('подвиг:souls', 'подвиг:necromancer'): 5, ('подвиг:cleanse', 'подвиг:necromancer'): 3,
    ('подвиг:tribute', 'подвиг:necromancer'): 4, ('чудовище:hoard', 'подвиг:necromancer'): 4,
    ('подвиг:necromancer', 'подвиг:souls'): 5, ('чудовище:frost', 'подвиг:souls'): 3,
    ('ограблен', 'убит'): 2, ('ограблен', 'предан'): 2,
    ('мстили герою', 'подвиг:underworld'): 4, ('мстили герою', 'убит'): 2, ('сделка', 'месть'): 4,
    ('месть', 'проклятие:moon'): 4, ('чудовище', 'сделка'): 2,
}
ONCE = {'стал личом'}   # все личи живут одинаково: больше одного на полке читается повтором
FULL = 8          # карточек в книге на полке: короче PV читает как обрывок («будто пунктов не хватает»)
GAP, BIG = 5, 4   # штраф за умолчание о громком деле и с какой массы главы дело громкое
STRONG = 4        # перевёртыш слабее — просто похожие дела подряд
# Волшебное: чары, чудовища, ад, мертвецы. Остальное могло случиться и в драме.
MAGIC = {'своя душа', 'подвиг', 'сделка', 'чудовище', 'дань дракону', 'проклятие', 'стал чудовищем', 'великий некромант',
         'стал личом', 'поднял мертвеца', 'поднят из могилы', 'зелье', 'открыл врата ада', 'камень', 'исцеление', 'оловянная корона'}
# Герой сам решил: здесь начинается арка.
WILL = {'подвиг', 'сделка', 'месть', 'великий некромант', 'поднял мертвеца', 'зелье', 'открыл врата ада', 'оловянная корона'}
# Тоже решения, но засчитываются, только если и финал — поступок героя. «Стал пауком, и за
# это убили» (Лисора) — ещё не арка, а «стал троллем и отнял трон» (Ника) — уже она.
STEP = {'стал чудовищем', 'трон', 'чудовище', 'отказ'}
# В домашней истории решение скромнее: сбежать с любимым, жениться, выручить своего.
# Такая книга годится, только если дальше всё ломает волшебство (`fits`).
HOMEWILL = {'побег', 'свадьба', 'выручил'}
# С героем случилось. Книга из одних несчастий — список, а не история (Лисора).
FATE = {'камень', 'проклятие', 'увечье', 'исцеление', 'своя душа', 'плен', 'предан', 'ограблен', 'свадьба', 'мстили герою'}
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
    """Крепкие связи: вернулся человек, событие перевернулось или одно прямо сделало возможным другое."""
    return {ij for ij, (size, why) in bonds.items() if {'тот же человек', 'прямая причина'} & set(why) or turned(size, why)}


# Ссылки журнала, по которым одно дело помогло другому: облик и звание решают бой.
HELP = {'body', 'spirit'}


def direct(life, x, y):
    """Глава x прямо сделала возможной y: до её события не больше трёх ссылок.

    Пример — Ника: сила тролля (`body`) и рыцарство за убитого дракона (`training` на
    hero_promotion) стоят среди причин победы над сыном. Дальняя «причина» из
    `Life.roots` (пять шагов) бывает случайной, она крепкой не считается.
    """
    front = set(y.ids)
    for _ in range(3):
        step = set()
        for n in front:
            for r, tag in life.L[n].refs.items():
                e = life.L[r]
                if tag not in NOISE or tag in HELP or tag == 'training' and e.kind == 'hero_promotion':
                    step.add(r)
        if step & x.ids:
            return True
        front = step
    return False


def ties(life, chapters):
    """Связи `weave243.links` с пометкой «прямая причина». Вес и порядок те же."""
    bonds = links(life, chapters, ECHO)
    for i, x in enumerate(chapters):
        for j in range(i+1, len(chapters)):
            y = chapters[j]
            if x.ids & y.ids or y.key in ANCHORED or y.key == 'поднят из могилы':
                continue
            size, why = bonds.get((i, j), (0, []))
            if not why and x.a > y.a:
                # x целиком внутри y (сделка посреди долгой мести): `links` такие пары не видит.
                back = weave243.echo(x, y, ECHO)
                size, why = back+LINK*bool(x.cast & y.cast), ['тот же человек']*bool(x.cast & y.cast)+['перевёртыш']*bool(back)
            if direct(life, x, y):
                size, why = (size if 'причина' in why else size+LINK), [r for r in why if r != 'причина']+['прямая причина']
            if size:
                bonds[i, j] = size, why
    return bonds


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
    acts = book[-1].key not in FATE | {'убит', 'поднят из могилы', 'своя смерть', 'отомстили за героя', 'украли славу'}
    return any(n >= 2 and (book[i].key in will or acts and book[i].key in STEP) or book[i].key in will and ((i, last) in sharp and len(book) > 3 or home and i in far and len(book) >= FEW) for i, n in far.items())


def unfinished(life, book):
    """Книга оборвана: с врагом из неё герой потом ещё сводил счёты насмерть (Верман и Альберт)."""
    foes = {c.d['vow'].b for c in book if c.key == 'сделка'} | {c.d['foe'] for c in book if c.key in ('месть', 'мстили герою')} \
        | {c.d['vow'].b for c in book if c.tag == 'подвиг:necromancer'} | {c.d['kill'].a for c in book if c.key == 'убит'}
    ids = set().union(*(c.ids for c in book))
    return life.later(ids, {f for f in foes if f}) is not None


def left_out(chapters, book):
    """Громкие главы (масса от BIG) внутри срока книги, о которых она молчит."""
    a, z = min(chapters[k].a for k in book), chapters[book[-1]].z
    told = {chapters[k].tag for k in book}
    return [c.mass >= BIG and c.a > a and c.z < z and c.tag not in told for i, c in enumerate(chapters) if i not in book]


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
    bonds = ties(life, chapters)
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
            if len(book) < FEW or not fits(picked, inner) or unfinished(life, picked):
                continue
            total -= GAP*sum(left_out(chapters, book))
            total += 1.5*len({x.tag for x in picked})
            if best is None or total > best['score']:
                best = dict(hero=h, name=life.p[h].name, seed=life.w.seed, score=round(total, 2), epic=any(x.epic for x in picked),
                            tags=[x.tag for x in picked], end=picked[-1].end, chapters=picked,
                            bonds=[[i, j, *b] for (i, j), b in inner.items()])
    return best


def shelf(books, size=10):
    """Полка `weave243.shelf`, но с разными началами: три «вскрыл сокровищницу» подряд — одна история."""
    return weave243.shelf([b for b in books if 'gap' in b or len(b['cards']) >= FULL], size, fresh=True, once=ONCE)
