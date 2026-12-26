"""Аудит мира 30 после симуляции. Номера относятся к одному журналу.
Разделяем новые записи о привычках и решения, которые стали другими.
"""
from collections import Counter
from engine.runtime import YEAR, SEASON
from packs.fantasy.people27 import link
from packs.fantasy.russian import Reader


def inspect_changes(w,k,row,data):
    habits=[e for e in k['creature_wish'] if e.delta.get('habit')]
    changes=[e for e in k['beast_judgement'] if e.delta['changed']]
    quirks=[e for e in w.log[1:] if e.delta.get('quirk_changed')]
    mistakes=[e for e in k['belief_action'] if e.delta['mistaken']]
    reviews=[e for e in k['reconsider_deed'] if e.delta['acted'] and e.delta['mistaken']]
    tutors=[e for e in k['apprenticeship'] if link(e,'custom')]
    graduates=[e for e in k['graduation'] if link(w.log[link(e,'training')],'custom')]
    for e in habits:
        assert link(e,'memory') and e.why!=e.delta['baseline']
    for e in k['beast_judgement']:
        d=e.delta
        assert ((d['value']>=d['demand'])!=(d['before']>=d['demand']))==d['changed']
    fights={link(e,'contest'):e for e in k['win']}
    for e in k['beast_guard']:
        win=fights[link(e,'contest')]
        assert e.id in win.refs and link(e,'memory')
    for e in quirks:
        if e.kind=='risk':
            assert e.delta['without_quirk']!=e.delta['accept']
        if e.kind=='judgement':
            assert e.delta['without_quirk']!=e.why
        if e.kind=='defer_order':
            assert e.delta['available']>=e.delta['price']
    for e in k['belief_action']:
        belief=w.log[link(e,'belief')]
        assert (e.a,e.b,e.delta['mistaken'])==(belief.a,belief.b,belief.delta['mistaken'])
    for e in reviews:
        assert link(e,'action') and link(e,'evidence')
    for e in k['custom_adopt']:
        a,b=(w.log[link(e,key)] for key in ('precedent','example'))
        assert a.loc==b.loc==e.loc and b.day-a.day>=SEASON and len(set(e.delta['supporters']))>=2
    for e in k['custom_share']:
        d=e.delta
        assert d['before'][0]-d['after'][0]==d['after'][1]-d['before'][1]==d['paid']>0
        assert w.log[link(e,'accord')].a==e.b
    for e in k['custom_choice']:
        assert (e.a,e.why)!=(e.c,e.delta['previous'])
    for e in tutors:
        assert e.delta['other_job']!=e.delta['key']
    applications=tutors+k['custom_share']+k['custom_choice']
    row.update(habits=len(habits),creatures_changed=len({e.a for e in habits}),
        trust_changes=len(changes),distrust=sum(e.why=='mistrust' for e in changes),
        guards=len(k['beast_guard']),visits_beast=len(k['beast_visit']),
        quirks=len(quirks),distinct_quirks=len({e.a for e in quirks}),
        recurring=sum(bool(link(e,'same_quirk')) for e in quirks),
        opinions=len(k['deed_belief']),false_views=sum(e.delta['mistaken'] for e in k['deed_belief']),
        misled=len(mistakes),reviews=len(reviews),corrected=sum(e.delta['corrected'] for e in reviews),
        repaid=sum(e.why=='repay' for e in reviews),customs=len(k['custom_adopt']),
        used_customs=len({link(e,'custom') for e in applications}),
        custom_bids=len(k['custom_choice']),custom_costs=len(k['custom_share']),
        custom_lessons=len(tutors),custom_graduates=len(graduates),learned_custom=len(k['custom_learn']),
        opposition=len(k['custom_reject']))
    # Для повторной проверки — все изменения и ближайшие доказательства.
    # Не копируем в отчёт тяжёлые снимки состояния каждого персонажа.
    sample={e.id for e in (habits+changes+quirks+mistakes+reviews+applications+graduates+
        k['beast_guard']+k['beast_visit']+k['custom_adopt']+k['custom_reject']+k['custom_learn'])}
    for e in k['beast_guard']:
        sample.add(fights[link(e,'contest')].id)
    evidence={n for t in sample for n in w.log[t].refs}
    relevant=('species','baseline','favourite','gift','trade','visits','need','previous','paid',
              'topic','mistaken','claimed_win','true_actor','true_win','accepted','corrected','fact',
              'quirk','quirk_changed','without_quirk','accept','item','original','score','local_score',
              'before','value','demand','changed','key','other_job','profession','audience','observer')
    names=Reader(w).names
    group={}
    people=set()
    for n in sorted(sample|evidence):
        e=w.log[n]
        group[n]=[1+e.day//YEAR,e.kind,e.why,e.a,e.b,e.c,e.loc,e.refs,
            {key:val for key,val in e.delta.items() if key in relevant and isinstance(val,(str,int,float))}]
        people.update((e.a,e.b,e.c))
    data['changes30']=dict(events=group,people={i:names[i] for i in sorted(people) if i in names},
        focuses=sorted(sample),quirks=Counter(e.delta['quirk'] for e in quirks),
        review=Counter(e.why for e in reviews),custom=Counter(e.why for e in k['custom_adopt']))


def overview(after):
    from evidence import totals
    t=totals(after)
    def sums(key):
        return dict(sum((Counter(x['details']['changes30'][key]) for x in after),Counter()))
    return [f"- У {t['creatures_changed']} существ привычка изменила желание {t['habits']} раз. "
         f"Изменений ответа на предложение {t['trust_changes']}, из них из-за недоверия {t['distrust']}. "
         f"Мирных визитов {t['visits_beast']}, вступлений в бой на стороне жителя {t['guards']}.",
         f"- Причуды изменили {t['quirks']} решений у {t['distinct_quirks']} человек. Повторений одной "
         f"привычки у того же жителя {t['recurring']}. Виды {sums('quirks')}.",
         f"- Мнений {t['opinions']}, ошибочных {t['false_views']}. Поступков по ложной версии {t['misled']}. "
         f"После поступка появились новые сведения в {t['reviews']} случаях, "
         f"ошибку исправили в {t['corrected']}, заплатили в {t['repaid']}. Ответы {sums('review')}.",
         f"- Возникло обычаев {t['customs']}, виды {sums('custom')}. Повлияли на выбор или траты "
         f"{t['used_customs']}. Изменён выбор предложения {t['custom_bids']} раз, расходы разделены "
         f"{t['custom_costs']} раз. Изменён выбор учителя {t['custom_lessons']} раз, "
         f"завершили такую учёбу {t['custom_graduates']}. Передач обычая ученику {t['learned_custom']}, "
         f"отказов от обычая {t['opposition']}.",'']
