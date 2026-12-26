"""Подмостки для проверок: поставить человека при деле, существо у моста, вещь в руки.

Зачем. С тех пор как у каждого мира своя карта, свои звери и свои реликвии,
проверка не может рассчитывать, что тролль сидит у места 3 или что в мире есть
зеркало. Она сама ставит то, о чём спрашивает, а правила мира не подменяет.
Кто зовёт: файлы tests/test_*.py. Сам мир этими функциями не пользуется.
"""
from collections import Counter

from unittest.mock import patch

from packs.fantasy.base import guilds; from packs.fantasy.base import land
from packs.fantasy.base.courage import world as living_world
from packs.fantasy.people.vocations import JOBS,Craft

# Учебная карта: пять держав по пять соседних мест. В игре такой нет, там карту
# каждый раз чертит land.chart. Здесь она постоянна, чтобы проверка могла
# сказать «от места 0 до места 1 девять дней пути» и не зависеть от зерна.
ROADS={(4,5):12,(9,10):14,(14,15):16,(19,20):10,(0,24):13,(3,7):10,
       (8,13):15,(13,22):19,(16,24):17,(18,24):12,(11,23):20}
GATES={4:(4,5),9:(9,10),14:(14,15),19:(19,20),8:(8,13),18:(18,24),11:(11,23)}
SUPPLY=[21,24,23,18,17,22,25,21,19,17,22,19,23,19,18,22,23,19,17,16,21,24,18,16,40]


def classroom(d,seed):
    """Подмена land.chart: наносит на пакет d учебную карту."""
    land_chart(d,seed)                  # ремёсла мест, логова и прочее как в игре
    d.REALMS=[tuple(range(5*k,5*k+5)) for k in range(5)]
    d.DAYS={(min(a,b),max(a,b)):5+(a+b)%5 for row in d.REALMS for a,b in zip(row,row[1:]+row[:1])}
    d.DAYS.update(ROADS)
    d.EDGES=[(a,b) if (a,b)!=(0,24) else (24,0) for a,b in d.DAYS]
    d.GATES,d.SUPPLY=dict(GATES),list(SUPPLY)
    d.STATIONS['forging']=(0,5,10,15,20,11,24)
    d.DEN_COUNTS=dict(d.DEN_KINDS)      # каждое чудовище есть, но не толпой


land_chart=land.chart


def world(seed,years):
    """Мир на учебной карте. Правила те же, что у courage21.world."""
    with patch.object(guilds,'chart',classroom):
        return living_world(seed,years)


def be(w,x,key,rank=60):
    """Делает x взрослым работником: ремесло key из vocations26.KEYS, ранг rank.
    В самом мире сменить дело можно только через учёбу (vocations26._change);
    здесь это прошлое человека, которое началось до проверки."""
    job=JOBS[key]
    x.career=Craft(x.career.folk,job,w.d.TRADES[job],rank)
    x.skills[:2]=list(w.d.JOBS[job][2:4])
    x.seen=Counter()
    return x


def beast(w,kind,site=None):
    """Живое существо вида kind (у места site, если задано). Есть — берёт его,
    нет — селит новое в обход очереди и предела вида."""
    for i in w.dangers:
        x=w.p[i]
        if x.beast==kind and x.alive and not w.stone.get(i):
            break
    else:
        w.ready[kind]=0
        limit=w.d.DEN_COUNTS.get(kind)
        w.d.DEN_COUNTS[kind]=99
        x=w.settle(kind,site)
        if limit is None:
            del w.d.DEN_COUNTS[kind]
        else:
            w.d.DEN_COUNTS[kind]=limit
    if site is not None and x.home!=site:
        w.lairs={a:i for a,i in w.lairs.items() if i!=x.id}
        w.move(x,site,0)
        if 'bridge' in kind or kind in ('troll','spider','wood_spirit'):
            w.lairs[site]=x.id
    return x


def neighbour(w,site,same=None):
    """Соседнее с site место. same=True — той же державы, False — чужой."""
    s=w.s[site]
    for a in s.links:
        if same is None or (w.s[a].group==s.group)==same:
            return a


def hexed(w,x,key,cause):
    """Накладывает на x именно чары key (troubles_data.CURSES) по событию cause.
    Правила выбора чар (magic28.curse_for) проверяются отдельно."""
    with patch.object(w,'curse_for',return_value=key):
        return w.hex_person(x,cause)


def chooses(w,*wanted):
    """На время блока люди выбирают первый доступный ответ из wanted, иначе
    решают сами. Нужен там, где проверяется не выбор, а его последствия."""
    own=w.answer

    def answer(x,deed,reasons):
        return next((k for k in wanted if reasons.get(k) is not None),None) or own(x,deed,reasons)
    return patch.object(w,'answer',answer)
