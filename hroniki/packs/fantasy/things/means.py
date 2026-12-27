"""Чем человек может помочь себе в беде: вопрос всегда к СВОЙСТВУ, не к имени.

Зачем модуль. Раньше полсотни мест спрашивали «есть ли у него меч бессмертия»
или «есть ли амулет от чумы». Новая вещь с тем же свойством не работала, а
старая работала даже в чужих руках, если звалась как надо. Теперь правило
одно: место, где случилась беда, называет НУЖДУ, таблица USES говорит, какое
свойство и какой силы её закрывает, а thing_for ищет подходящую вещь при себе.

Кто зовёт: бой (conflict, relics, guilds, loyalty), смерть и голод (world,
harvest, legends), дороги (travel, routes, world), слухи (tidings), чары
(consequences, magic28, burdens39), чудовища (bestiary, ties29, requests33).
Что отдаёт: Thing (matter) или номер события, которым вещь попала к
человеку. Номер идёт в refs, поэтому журнал знает, что именно помогло.

Удары чудовищ описаны рядом, в guard41.GUARDS: там та же мысль, ключ —
природа удара. Нужда, которой нет в USES, ищется в GUARDS.
"""
from collections import Counter
from .shields import GUARDS
from ..data.dictionary import ITEMS

# Нужда -> варианты (свойство, наименьшая сила 1..3) по порядку предпочтения.
USES = dict(
    death=(('heal',3),),                  # вернуть с того света может только сильное лечение
    food=(('nourish',1),),                # хлеб, в том числе в дорогу
    wound=(('heal',1),),                  # никакой подмены хлеба лечением
    plague=(('ward',1),('heal',2)),
    curse=(('ward',1),),
    lie=(('truth',1),),                   # проверить слух
    flight=(('flight',1),),
    reflect=(('mirror',1),),              # вернуть взгляд василиску
    guile=(('truth',1),('ward',1)),       # чужая хитрость: морок, петля, подмена
    ruin=(('ward',1),),                   # уцелеть в разгромленном селе
    income=(('gold',1),))
# Природа помехи -> чьё ремесло и с какого мастерства её обходит. Это умение, а
# не право: тот же опыт даёт и сама жизнь, см. wise_to.
CRAFT = dict(web=(('hunting',50),), maze=(('timber',0),('scout',0)))
SCHOOLED = 2       # столько раз попасться, чтобы запомнить уловку навсегда
BY_HAND = ('item','wonder','graft','organ')   # что действует само, пока при человеке


class Means:
    def __init__(self,*a,**kw):
        self.caught=Counter()             # (житель, природа помехи) -> сколько раз попался
        super().__init__(*a,**kw)

    def thing_for(self,x,need):
        """Лучшая вещь x против нужды need или None. Спрятанная, закопанная и
        потраченная не помогают: её нет под рукой."""
        held=self.held.get(x.id)
        if not held:
            return None
        uses=USES.get(need) or tuple((k,1) for k in GUARDS[need])
        for key,least in uses:
            best=max((t for t in held.values() if key in t.props and t.kind in BY_HAND and not t.hidden
                      and key not in self.without40 and not (need=='food' and self.active40(x.id,'rot'))
                      and self.power43(t)>=least and self.usable(t)),
                     key=lambda t:(self.power43(t),-t.origin),default=None)
            if best:
                return best
        return None

    def means(self,x,need):
        """То же, но номером события владения (0 — помочь нечем)."""
        t=self.thing_for(x,need)
        return t.last if t else 0

    def cheats_death(self,x):
        """У кого есть вещь, что возвращает с того света: цель стареющего
        правителя (front23). Выход: номер владельца или 0."""
        return next((t.owner for t in self.things40.values() if t.kind in ('item','wonder') and t.owner!=x.id
                     and not t.spent and not t.hidden and 'heal' in t.props and self.power43(t)>=3
                     and self.p[t.owner].alive and not self.p[t.owner].beast and self.usable(t)),0)

    def wise_to(self,y,nature):
        """Обойдёт ли y помеху умом: ремесло из CRAFT или собственный опыт."""
        return (self.caught[y.id,nature]>=SCHOOLED
                or any(y.career.trade==trade and y.career.rank>=rank for trade,rank in CRAFT.get(nature,())))

    def slips_past(self,y,nature):
        """Пройдёт ли y мимо помехи: вещью или умением. Зовут bestiary.crossing,
        requests33.safe_route и ties29.safe_route — одно условие на всех."""
        return bool(self.thing_for(y,nature) or self.wise_to(y,nature))

    def evil(self,item):
        """Злая реликвия: в ней нет ни одного полезного свойства. Такая
        переходит к убийце и клеймит владельца (custody26, past)."""
        from .things import PLACE
        t=self.goods40.get(item)
        return all(PLACE[k][1][1]<0 for k in (t.props if t else ITEMS[item][2]))

    record_kinds={'peril'}

    def after_record(self,e):
        """Каждая удавшаяся ловушка учит того, кто в неё попал."""
        from .shields import NATURE
        if e.b and e.why in NATURE:
            self.caught[e.b,NATURE[e.why]]+=1
