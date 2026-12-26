"""Планирование работ по свойствам. Здесь нет имён, ролей героев и сценариев."""
from dataclasses import dataclass
from itertools import combinations


@dataclass(frozen=True)
class Offer:
    worker: int                 # тело, человек или существо, одно действие за сезон
    owner: int                  # распорядитель и получатель выручки
    kind: str
    powers: dict
    source: int=0
    cost: int=0
    name: str=''
    wage: int=0                 # только для наёмного труда


@dataclass(frozen=True)
class Need:
    job: str
    urgency: int
    target: int=0
    cause: int=0
    reward: int=0
    detail: int=0


# Независимые способы получить один и тот же физический результат.
# Одна возможность может оплачивать разные работы. Одно умение нельзя
# собрать из двух подмастерьев. Подъёмную силу, наоборот, можно сложить.
RECIPES={
    'farm':({'force':3},{'growth':2},{'food':45}),
    'mine':({'force':4},{'mining':40}),
    'forge':({'forging':45,'heat':2},),
    'guard':({'force':3},{'ward':3},{'guard':50},{'heat':4}),
    'mend':({'life':3},{'medicine':55}),
    'dispel':({'ward':2,'insight':2},{'magic':75,'ward':1}),
    'thaw':({'heat':4},),
    'preserve':({'cold':2},{'ward':2,'life':1}),
    'repair':({'force':4,'stone':25},{'growth':3,'timber':25}),
    'rescue':({'force':5},{'force':2,'insight':2},{'flight':3}),
    'supply':({'flight':3},{'force':3,'path':1}),
    'feed':({'food_magic':2},{'life':1,'growth':3}),
}
ADDITIVE={'force','heat','flight','ward','life','cold','growth'}
JOBS=dict(farm='пашня',mine='рудник',forge='кузница',guard='охрана',mend='лечение',
          dispel='снятие порчи',thaw='оттепель',preserve='хранение зерна',repair='ремонт стен',
          rescue='разбор завала',supply='доставка припасов',feed='помощь голодающим')

# Справочник источников задаёт только свойства, никогда не занятие.
GIFTS={
    'dryad':dict(growth=4,life=2,timber=60), 'guardian':dict(ward=3,flight=2,life=1),
    'firebird':dict(heat=5,flight=3,life=1), 'ember':dict(heat=3,life=4),
    'spirit':dict(flight=4,force=4,insight=3,ward=2),
    'herd':dict(life=4,ward=2), 'frost':dict(cold=4,force=5),
    'dragon':dict(heat=5,flight=4,force=4), 'ghost':dict(insight=4,ward=3,path=2),
    'pact':dict(force=6,heat=2), 'lore':dict(insight=4,magic=80),
    'might':dict(force=5), 'path':dict(path=4,insight=2,flight=1),
    'blade':dict(heat=4,force=3), 'blessing':dict(ward=3,life=3),
    'flame':dict(heat=4,ward=1), 'rime':dict(cold=4,ward=1),
    'wind':dict(flight=3,force=3), 'spring':dict(life=3,growth=3),
    'runes':dict(ward=3,insight=3), 'force':dict(force=5),
}
# Чем свойство вещи (properties40.P) полезно в работе, на языке нужд Need.
# Сила работы = сила вещи 1..3 + 2: слабая вещь стоит наёмного работника.
WORK=dict(cold=('cold',),warm=('heat',),light=('insight',),heal=('life','growth','food_magic'),
    flight=('flight','path'),truth=('insight',),ward=('ward',),force=('force',),sharp=('force',),
    veil=('path',),mirror=('ward',),sleep=('life',))


def work_powers(props,might):
    """Свойства вещи -> силы для Offer. Зовёт arcana.person_gifts."""
    return {p:might+2 for k in props for p in WORK.get(k,())}


NAMES=dict(dryad='дриада',guardian='фея',firebird='жар-птица',ember='феникс',
    spirit='джинн',herd='единорог',frost='ледяной великан',dragon='дракончик',ghost='дух хранителя',
    pact='дар дьявола',lore='реликвия мудрости',might='реликвия силы',path='реликвия пути',
    blade='легендарный меч',blessing='святыня',flame='огонь',rime='холод',wind='ветер',
    spring='чары жизни',runes='защитные руны',force='чары силы',dead='поднятый мертвец',hand='наёмный работник')
SPELLS=('flame','rime','wind','spring','runes','force')


def potential(group,base=None):
    out=dict(base or {})
    for offer in group:
        for prop,value in offer.powers.items():
            out[prop]=(out.get(prop,0)+value if prop in ADDITIVE else max(out.get(prop,0),value))
    return out


def fits(job,powers):
    for rule in RECIPES[job]:
        for prop,n in rule.items():
            if powers.get(prop,0)<n:
                break
        else:
            return True
    return False


def options(needs,offers,base=None):
    """Перебор одиночных исполнителей и пар. Без лишнего второго участника."""
    made=[]
    for need in needs:
        # В кузнице уже есть горн. Остальные источники тепла позволяют
        # обойтись без стационарной печи, но не без мастерства кузнеца.
        site=(base or {}).get(need.job,{})
        def feasible(o):
            return (o.wage<=need.reward and not (o.worker==need.target and
                    need.job in ('mend','dispel','feed','forge')))
        singles=[]
        useful=set().union(*RECIPES[need.job])
        for o in offers:
            if not feasible(o) or not useful.intersection(o.powers):
                continue
            p=potential([o],site)
            if fits(need.job,p):
                made.append((need,(o,),p))
            else:
                singles.append(o)
        for a,b in combinations(singles,2):
            if a.worker==b.worker or a.wage+b.wage>need.reward:
                continue
            p=potential((a,b),site)
            if fits(need.job,p):
                made.append((need,(a,b),p))
    return made
