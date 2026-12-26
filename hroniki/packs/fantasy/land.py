"""Земля: какая карта, дороги, урожаи и кто населяет глушь в ЭТОМ мире.

Зачем модуль. Раньше карта была одна на все миры: те же пять округов, те же
одиннадцать дорог, та же долина с хлебом, паук всегда в тех же пещерах.
Теперь у места постоянны только имя и природа (TERRAIN: «Рудник» всегда
рудник, у «Брода» всегда переправа), а всё остальное раздаёт зерно мира:
в чьей державе место, с кем оно соединено, где стоят ворота, как родит земля.

Кто зовёт: guilds.GuildWorld.__init__ -> chart(d,seed), до создания людей.
Что отдаёт: дописывает в пакет d поля REALMS, EDGES, DAYS, GATES, SUPPLY,
STATIONS, HAUNTS, WILD_COUNTS, DEN_COUNTS, DEVIL_AT. Дальше их читают world.init_map,
travel.days, bestiary.settle, arcana и guilds (где можно работать).
"""
from random import Random

# Природа места (номер — строка fantasy.PLACES). Слова значат:
#   ore — есть что добывать; forge — исконная кузня; lore — место силы и книг;
#   game — дичь; bridge — переправа, где берут плату; wood, cave, rock, height —
#   кому из чудовищ здесь уютно (bestiary.json, поле haunts).
TERRAIN = ('height','game','lore','bridge ore','rock',
           'rock','game wood height','lore','bridge','',
           '','ore cave forge','wood cave game','rock ore height','lore',
           'cave rock','wood cave game height','bridge lore','cave rock ore','game',
           '','bridge','rock ore lore','game wood','wood height forge')
WORK = dict(mining='ore',magic='lore',hunting='game')   # ремесло -> без какой природы никак
VALLEY = 40        # столько пайков родит лучшая земля мира, остальные 16–25
CROSS = (10,14)    # дорог между державами; пять из них замыкают круг, чтобы мир был связан
WALLS = (4,8)      # застав на этих дорогах


def tagged(tag):
    return tuple(i for i,t in enumerate(TERRAIN) if tag in t.split())


def realms(r,places,size):
    """Раздаёт места державам по size штук. Первое место — столица. В каждой
    державе есть хотя бы два вида промысла, иначе ей нечем жить."""
    while True:
        r.shuffle(places)
        rows=[tuple(places[k:k+size]) for k in range(0,len(places),size)]
        if all(sum(any(t in TERRAIN[i].split() for i in row) for t in ('ore','lore','game','bridge'))>=2 for row in rows):
            return rows


def chart(d,seed):
    """Наносит карту мира seed на пакет d (он у каждого мира свой)."""
    r=Random(f'land/{seed}')
    rows=realms(r,list(range(len(d.PLACES))),len(d.PLACES)//len(d.LANDS))
    owner={i:k for k,row in enumerate(rows) for i in row}
    d.REALMS=rows
    # Внутри державы дороги идут кольцом, 5–9 дней на переход.
    days={}
    for row in rows:
        for a,b in zip(row,row[1:]+row[:1]):
            days[min(a,b),max(a,b)]=r.randint(5,9)
    # Между державами: сначала круг, потом случайные, 10–20 дней.
    cross=[]
    ring=r.sample(range(len(rows)),len(rows))
    for a,b in zip(ring,ring[1:]+ring[:1]):
        cross.append((r.choice(rows[a]),r.choice(rows[b])))
    want=r.randint(*CROSS)
    while len(cross)<want:
        a,b=r.sample(range(len(d.PLACES)),2)
        if owner[a]!=owner[b] and (a,b) not in cross and (b,a) not in cross:
            cross.append((a,b))
    cross=list(dict.fromkeys((min(e),max(e)) for e in cross))
    for e in cross:
        days[e]=r.randint(10,20)
    d.EDGES,d.DAYS=list(days),days
    # Застава стоит на своём конце чужой дороги. Одно место — одни ворота,
    # одна дорога — одни ворота, и хотя бы одна дорога остаётся открытой.
    d.GATES={}
    for e in r.sample(cross,min(len(cross)-1,r.randint(*WALLS))):
        a=next((i for i in r.sample(e,2) if i not in d.GATES),None)
        if a is not None:
            d.GATES[a]=e
    d.SUPPLY=[r.randint(16,25) for _ in d.PLACES]
    d.SUPPLY[r.choice(tagged('forge')+tagged('game'))]=VALLEY
    d.STATIONS={trade:tagged(tag) for trade,tag in WORK.items()}
    # Кузница есть в каждой столице и там, где она была исстари.
    d.STATIONS['forging']=tuple(dict.fromkeys([row[0] for row in rows]+list(tagged('forge'))))
    d.HAUNTS={tag:tagged(tag) for tag in ('wood','cave','rock','height','bridge')}
    # Лесной народ и логова: в одном мире много единорогов, в другом пауков.
    d.WILD_COUNTS={k:max(1,r.randint(n//2,n+n//2)) for k,n in d.WILD_COUNTS.items()}
    # Наибольшее число одновременно живущих тварей вида: 0..предел+1.
    d.DEN_COUNTS={}
    for k in sorted(d.DEN_KINDS):
        n=d.DEN_KINDS[k]
        d.DEN_COUNTS[k]=r.choice((0,n,n,n+1))
    if sum(d.DEN_COUNTS.values())<3:
        d.DEN_COUNTS=dict(d.DEN_KINDS)
    d.DEVIL_AT=r.randrange(len(d.PLACES))
    d.TREES=r.sample(d.TREE_NAMES,r.randint(2,min(4,len(d.TREE_NAMES))))
