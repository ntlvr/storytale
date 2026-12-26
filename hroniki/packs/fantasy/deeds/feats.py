"""Беды, ради которых идут на подвиг, и чем каждую можно взять.

Зачем модуль. Раньше у каждой беды был один прописанный конец: врата закрывают
ценой жизни, за душу отдают зрение, а решал всё один бросок. Теперь строка
таблицы говорит только, ЧТО это за беда и что против неё в принципе действует.
Путь выбирает герой по себе: epics.ways_of -> answers.answer. Провалившись,
он пробует другой путь, если хватает духа.

Пути (поле есть — путь открыт):
  force    силой вместе с отрядом, сложность hard;
  slay     убить виновника (по-настоящему, боем conflict.fight);
  cures    вещью, чарами или умением: рецепты на языке arts.RECIPES;
  guile    обмануть или переспорить, число — насколько трудно;
  gift     отдать своё: 'life' — жизнь, 'loss' — то, чем дорожит сам герой
           (prices34.price34), 'hex' — принять проклятие на себя;
  labour   долгий труд ремёсел из списка.

Кто читает: deeds/epics.py (игра), base/courage.py (риск), vocations26.professional_help
(ремёсла), telling/epic_words.py, deeds/legends.py, telling/past_words.py, search/pitch241.py (названия).
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Trouble:
    want: str                 # «поклялся …»
    cause: str                # начало рассказа
    duty: str                 # какая ценность зовёт на это дело
    hard: int                 # сила, при которой путь силы удаётся в 65 случаях из 100
    trades: tuple             # чьё умение помогает
    months: int = 2           # сколько месяцев готовятся
    price: int = 1            # расход в месяц, в дневных заработках JOB_PAY
    pull: int = 0             # насколько беда заметнее прочих (очки к выбору цели)
    needs: tuple = ()         # (черта или ценность, наименьшее значение)
    feeds: bool = False       # избавление от неё накормит голодных
    team: bool = True         # собирают ли отряд
    force: bool = False
    slay: bool = False
    cures: tuple = ()
    guile: int = 0
    gift: str = ''
    labour: tuple = ()


TROUBLES = dict(
    necromancer=Trouble('остановить некроманта','Когда павшие восстали,','justice',23,('magic','necromancy'),
        pull=50,feeds=True,slay=True,guile=13,cures=({'ward':4,'insight':3},{'life':5})),
    frost=Trouble('растопить вечный лёд','Увидев замёрзшие поля,','justice',23,('magic','forging'),
        feeds=True,force=True,slay=True,cures=({'heat':4},),guile=12,labour=('forging','timber','mining')),
    tribute=Trouble('избавить край от дани дракону','После драконьих поборов','freedom',23,('guard','hunting','magic'),
        feeds=True,force=True,slay=True,cures=({'ward':4},),guile=12),
    seal=Trouble('запечатать врата ада','Когда в руинах открылись врата,','justice',22,('magic','necromancy','stone'),
        months=3,needs=(('brave',5),),force=True,cures=({'ward':4,'insight':2},),gift='life',labour=('stone','mining')),
    souls=Trouble('забрать у дьявола души','Узнав о пленённых душах,','justice',21,('magic','necromancy'),
        pull=50,force=True,slay=True,cures=({'insight':4,'ward':2},),guile=15,gift='hex'),
    undying=Trouble('открыть секрет вечной молодости','Найдя след вечной жизни,','immortality',18,('magic','medicine','letters'),
        months=8,price=3,needs=(('immortality',60),),team=False,cures=({'life':5},),gift='loss',labour=('magic','medicine','letters')),
    underworld=Trouble('вернуть душу из мира мёртвых','Узнав о гибели близкого,','family',19,('necromancy','magic'),
        months=4,pull=50,team=False,force=True,cures=({'path':3,'insight':2},),guile=13,gift='loss'),
    egg=Trouble('вырастить дракона','Обнаружив драконье гнездо,','adventure',17,('hunting','magic'),
        months=10,team=False,force=True,cures=({'heat':3},{'life':4}),labour=('hunting','horses','food')),
    cleanse=Trouble('снять проклятие со всего края','Увидев порчу в селениях,','family',18,('magic','medicine'),
        months=3,feeds=True,cures=({'ward':3,'insight':2},{'life':5}),gift='hex',labour=('magic','medicine')),
    bridge=Trouble('освободить переправу от тролля','После поборов на переправе','freedom',14,('stone','timber'),
        months=6,price=3,force=True,slay=True,guile=9,labour=('stone','timber')),
    # Увести людей можно только уводя людей: путь здесь один по природе дела.
    evacuate=Trouble('вывести жителей из опасной долины','Узнав об угрозе долине,','family',14,('guard','horses'),feeds=True),
    convoy=Trouble('доставить святыню в осаждённый край','Когда краю понадобилась защита,','knowledge',16,
        ('guard','trade','scout'),pull=50,feeds=True,team=False,force=True,guile=9,labour=('trade','scout','horses')))
FEATS = {k:t.want for k,t in TROUBLES.items()}
CAUSES = {k:t.cause for k,t in TROUBLES.items()}
# Каким путём -> как об этом сказать (epic_words, фраза «Имя …»). Второе — для женщины.
WAYS = dict(
    force=('взял верх силой','взяла верх силой'),
    slay=('вызвал виновника на бой','вызвала виновника на бой'),
    cures=('нашёл верное средство','нашла верное средство'),
    guile=('взял хитростью','взяла хитростью'),
    gift=('заплатил собой','заплатила собой'),
    labour=('взял терпением и трудом','взяла терпением и трудом'))
# Чем кончилось для края, если герой победил: (беда, путь) или беда -> слова.
WON = {'frost':'лёд сошёл с полей','tribute':'дракон больше не брал здесь дани','seal':'врата ада закрылись навсегда',
       'egg':'из яйца вылупился дракон','cleanse':'порча ушла со всей округи','bridge':'тролль остался без добычи',
       ('bridge','labour'):'в обход тролля встал мост',('tribute','slay'):'дракона больше нет',
       ('frost','slay'):'великана больше нет, и лёд сошёл с полей',('bridge','slay'):'тролля больше нет',
       ('convoy'):'святыня защитила край'}


def victory(feat,way,female):
    """«взял хитростью: лёд сошёл с полей» — конец фразы после имени героя."""
    end=WON.get((feat,way)) or WON[feat]
    return f'{WAYS[way][female]}: {end}' if way in WAYS else end
