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
    # В больших поселениях одно тело предлагают десятки некромантов
    # десяткам клиентов. Для каждой работы полезные свойства одинаковы.
    # Порядок исходных предложений и все проверки конкретных людей остаются.
    lots={}
    guards={}
    fast=getattr(w,'stage',0)>=31 and len(sources)>=80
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

        if fast:
            memories={}
            owners={}
            def separate(o):
                if o.kind!='grave':
                    return value(o)
                if o.worker not in memories:
                    memories[o.worker]=w.memory_score(need,(o,))
                if o.owner not in owners:
                    x=w.p[o.owner]
                    if x.id not in families:
                        families[x.id]=set(w.kin(x))
                    owners[x.id]=(18*bool(need.reward and x.money<w.d.YEAR_INCOME)
                        +16*bool(x.food and job in ('farm','feed'))
                        +8*bool(need.target and (need.target==x.id or need.target in families[x.id]))
                        +(x.traits[0] if job=='guard' else 0))
                return memories[o.worker]+owners[o.owner]
            score_for=separate
            if job not in lots:
                lots[job]=([(o,j) for o,j in offers if useful.intersection(o.powers)],{},{})
            source,powers,pairs=lots[job]
        else:
            score_for=value
            source=offers
        # В охране заказчик влияет на оценку, но не на допуск.
        # При равной награде один раз проверяем физическую пригодность
        # и цену. Для каждого клиента заново считаем отношение к нему.
        reuse=fast and job=='guard' and w.stage>=32
        if reuse and need.reward in guards:
            ready,partial=guards[need.reward]
            singles=partial.copy()
            for group,p,extra in ready:
                bids.append((need.urgency+extra+score_for(group[0]),need,group,p))
            source=()
        elif reuse:
            ready=[]
            guards[need.reward]=ready,singles
        for o,k in source:
            if (o.wage>need.reward or (not fast and not useful.intersection(o.powers))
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
                group=(o,)
                extra=min(12,p.get(prop,0)//8)-(o.cost+o.wage)//2
                if reuse:
                    ready.append((group,p,extra))
                bids.append((need.urgency+extra+score_for(o),need,group,p))

        # Отказываемся от перебора только когда даже сумма свойств
        # всех одиночных кандидатов не даёт нужного результата.
        if fast and len(singles)>40 and not fits(job,potential((o for o,_ in singles),site)):
            continue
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
                    score=need.urgency-cost//2-5+score_for(a)+score_for(b)+extra
                    bids.append((score,need,(a,b),p))
    return bids
