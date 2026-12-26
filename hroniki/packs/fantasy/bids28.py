"""Ускорение многолюдной ярмарки без отбрасывания вариантов.

Вход — те же нужды, работники и запасы, что в arts.options. Выход —
ставки в прежнем порядке, включая ничьи. На каждой ярмарке могут быть
сотни предложений поднять одно и то же тело. Сумма сил у одинаковых
пар одна, но прошлое, хозяева и мотивы у всех разные. Поэтому сохраняем
отдельную ставку каждой пары. Кэш действует только до начала работ.
"""
from .arts import RECIPES, potential, fits

VALUE=dict(farm='food',forge='forging',mine='mining',guard='guard',mend='medicine')


def market(w,needs,sources,base):
    bids=[]
    families={}
    # Номер набора свойств позволяет не сравнивать словари в каждой паре.
    ids={}
    offers=[(o,ids.setdefault(tuple(o.powers.items()),len(ids))) for o in sources]
    for need in needs:
        job=need.job
        site=base.get(job,{})
        useful=set().union(*RECIPES[job])
        prop=VALUE.get(job,'force')
        singles=[]
        powers={}
        bonus={}
        pairs={}

        def value(o):
            key=id(o)
            if key in bonus:
                return bonus[key]
            x=w.p[o.owner]
            points=w.memory_score(need,(o,))+6*(o.kind=='dead')
            if not x.beast:
                if need.reward and x.money<w.d.YEAR_INCOME:
                    points+=18
                if x.food and job in ('farm','feed'):
                    points+=16
                if x.id not in families:
                    families[x.id]=set(w.kin(x))
                if need.target and (need.target==x.id or need.target in families[x.id]):
                    points+=8
                if job=='guard':
                    points+=x.traits[0]
            bonus[key]=points
            return points

        for o,k in offers:
            if (o.wage>need.reward or not useful.intersection(o.powers)
                    or job=='forge' and o.owner==need.target
                    or o.worker==need.target and job in ('mend','dispel','feed','forge')
                    or o.kind=='grave' and o.worker==o.owner):
                continue
            if k not in powers:
                p=potential((o,),site)
                powers[k]=p if fits(job,p) else None
            p=powers[k]
            if p is None:
                singles.append((o,k))
            elif o.kind!='hand':
                score=need.urgency-(o.cost+o.wage)//2+value(o)+min(12,p.get(prop,0)//8)
                bids.append((score,need,(o,),p))

        for pos,(a,i) in enumerate(singles):
            cache=pairs.setdefault(i,{})
            grave=a.kind=='grave'
            for b,j in singles[pos+1:]:
                if (a.worker==b.worker or a.wage+b.wage>need.reward
                    or grave and a.owner in (b.worker,b.owner)
                    or b.kind=='grave' and b.owner in (a.worker,a.owner)
                    or a.kind==b.kind=='hand'):
                    continue
                if j not in cache:
                    p=potential((a,b),site)
                    cache[j]=(p,min(12,p.get(prop,0)//8)) if fits(job,p) else None
                pair=cache[j]
                if pair:
                    p,extra=pair
                    cost=a.cost+a.wage+b.cost+b.wage
                    score=need.urgency-cost//2-5+value(a)+value(b)+extra
                    bids.append((score,need,(a,b),p))
    return bids
