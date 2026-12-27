"""Планирование работ по свойствам. Здесь нет имён, ролей героев и сценариев."""
from dataclasses import dataclass
from itertools import combinations
from ..people.skills import SKILLS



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
    # Пищу даёт готовая еда или выращенный урожай. Заживление
    # не создаёт пищи даже в паре с другим целителем.
    'feed':({'food_magic':2},{'growth':3},),
    # Заказы ярмарки. Мастерство 100/75/80 и обязательная сталь у
    # закалки взяты из старых трёх рецептов. Сила от 3 — нижняя ступень
    # work_powers. Работа требует И умения, И подходящего материала.
    'temper':({'smith':100,'metal':1,'force':3},{'smith':100,'metal':1,'ward':3}),
    'distill':({'heal':75,'life':3},),
    'release':({'sorcery':80,'force':3},{'sorcery':80,'heat':3}),
    # Личная вещь переносит одно доступное мастеру свойство. Порог 60
    # такой же, как у прежнего заказа в things.maker.
    'shape':({'craft':60,'material':1},),
}
ADDITIVE={'force','heat','flight','ward','life','cold','growth'}
JOBS=dict(farm='пашня',mine='рудник',forge='кузница',guard='охрана',mend='лечение',
          dispel='снятие порчи',thaw='оттепель',preserve='хранение зерна',repair='ремонт стен',
          rescue='разбор завала',supply='доставка припасов',feed='помощь голодающим')

# Код результата нужен для старого журнала и склада. Для обычной
# вещи результатом становится само выбранное свойство.
OUTPUT={'temper':'blade','distill':'remedy','release':'key'}
PROCESS={v:k for k,v in OUTPUT.items()}
JOBS.update(temper='закалка',distill='зелье',release='отмычка',shape='изделие')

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
WORK=dict(cold=('cold',),warm=('heat',),light=('insight',),heal=('life',),nourish=('food_magic',),
    flight=('flight','path'),truth=('insight',),ward=('ward',),force=('force',),sharp=('force',),
    veil=('path',),mirror=('ward',),sleep=('life',))


# Что умеет сделать мастер. Чародей может всё, прочие — своё.
MAKES = dict(forging='sharp force warm mirror ward',cloth='veil flight sticky warm sleep',song='noise lure sleep fear',
    stone='ward cold mirror',timber='force sticky light',medicine='heal poison sleep',letters='truth forget mirror',
    trade='gold lure',mining='gold light cold',hunting='blood fear poison veil',horses='flight force',
    scout='veil light flight',guard='fear ward sharp',food='nourish warm rot sleep',magic='*')


def designs(trade):
    # Звёздочка в каталоге — знаком со всеми свойствами словаря P.
    known=MAKES.get(trade,'')
    if known=='*':
        from ..things.properties import P
        return tuple(P)
    return known.split()


def capable(trade,rank,job):
    # Одинаково для живого мастера и сохранённого умения мёртвого.
    if job=='shape':
        return bool(designs(trade)) and rank>=RECIPES[job][0]['craft']
    return any(trade in SKILLS[skill] and rank>=level
               for rule in RECIPES[job] for skill,level in rule.items() if skill in SKILLS and skill not in ADDITIVE)


def craftable(trade,rank,props,metal):
    """Умение не меняет природу материала. Изученный приём не даёт
    свойства, если его нет в сырье. Партию тратит только make."""
    powers=work_powers(props,1)
    powers.update(metal=int(metal),craft=rank,material=int(bool(props)))
    for job in OUTPUT:
        if capable(trade,rank,job):
            trained={k:rank for k in SKILLS if trade in SKILLS[k] and k not in ADDITIVE}
            if fits(job,{**powers,**trained}):
                yield OUTPUT[job]
    if fits('shape',powers):
        known=designs(trade)
        yield from (k for k in props if k in known)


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
