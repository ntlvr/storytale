"""Сроки по отдельным людям и эпизодам. Для доли берём первый
случай на человека, как и для смертей. Поздние случаи идут отдельно."""
from collections import Counter,defaultdict
from engine.runtime import YEAR
from packs.fantasy.people27 import link
from packs.fantasy.troubles_data import CURSES,LOSSES


def magic(w,k,row,data):
    dragons=[x for x in w.p.values() if x.beast=='hoard']
    assert sum(x.id not in getattr(w,'turned35',{}) for x in dragons)==1
    assert sum(x.alive for x in dragons)<=1
    paid={e.delta['deal']:e for e in k['maim'] if e.delta.get('deal')}
    reactions=defaultdict(list)
    for e in sorted(k['harm_choice']+k['harm_effect']+k['risk'],key=lambda t:t.id):
        n=e.delta.get('price_source') or e.delta.get('source')
        if n:
            reactions[n].append([e.id,e.kind,e.why])
    deals=[]
    for e in sorted(k['pact']+k['refuse_pact'],key=lambda z:z.id):
        n=link(e,'vow')
        a=w.life_index.get(n)
        loss=paid.get(e.id)
        death=w.p[e.a].death
        assert e.why==w.log[n].why and w.log[link(e,'terms')].why==e.delta['price']
        if loss:
            assert loss.delta['loss']==e.delta['price'] and link(loss,'vow')==n
        elif e.kind=='pact':
            assert death or e.delta['due']>=w.day
        deals.append(dict(id=e.id,who=e.a,wish=e.why,vow=n,terms=link(e,'terms'),target=e.delta['target'],
                    ward=e.delta['ward'],accepted=e.kind=='pact',price=e.delta['price'],
                    effect=LOSSES[e.delta['price']].effect,loss=loss.id if loss else 0,
                    actions=reactions[loss.id] if loss else [],status=a.status if a else 'unknown',
                    outcome=a.end if a else 0,death=death))
    data['deals']=deals
    data['memory']=[[e.id,e.a,e.b,e.why,e.delta['mode'],link(e,'forgot')] for e in k['recognition_choice']]
    data['dead']=[[e.id,e.a,e.b,e.why,link(e,'request'),link(e,'binding')] for e in k['return_cost']]
    for e in k['unbound']:
        if e.why in ('owner','career'):
            assert w.departed[e.b]['raised_by']==e.a and e.b in w.free_dead
    for e in k['organ_graft']:
        decision=w.log[link(e,'consent')]
        assert decision.delta['accept'] and decision.delta['risk']==e.delta['risk']
    ends={link(e,'cause'):e for e in k['cleanse']}
    seen=set()
    durations=[]
    count=Counter()
    marks=[]
    for e in k['hex']:
        disease=e.delta['trouble']
        assert disease in CURSES
        cure=ends.get(e.id)
        death=w.log[w.p[e.a].death]
        end=cure or death
        if cure:
            assert link(cure,'notes'),(w.seed,cure.id,cure.refs)
        days=(end.day if end else w.day)-e.day
        marks.extend([(e.id,1), (end.id if end else len(w.log),-1)])
        durations.append([e.id,e.a,disease,days,end.id if end else 0,len(reactions[e.id])])
        if e.a in seen:
            continue
        seen.add(e.a)
        count['late' if w.day-e.day<2*YEAR else 'long' if days>=2*YEAR else 'died' if not cure else 'lifted']+=1
    active=peak=0
    for _,v in sorted(marks):
        active+=v
        peak=max(peak,active)
    data['hex']=durations
    row.update(pacts=len(k['pact']),refused=len(k['refuse_pact']),paid=len(paid),
               acted=sum(bool(d['actions']) for d in deals),forgot=sum(e.why=='forget' for e in k['harm_choice']),
               remembered=len(k['recognition_choice']),lost_purpose=len(k['lost_purpose']),
               requests=len(k['ask_raise']),returned=len(k['return_cost']),freed=len(w.free_dead),
               cursed=len(seen),peak=peak,types=len({x[2] for x in durations}),
               long=count['long'],late=count['late'],died=count['died'],lifted=count['lifted'],
               grafts=len(k['organ_graft']),declined=sum(not e.delta['accept'] for e in k['graft_choice']),
               changes_body=sum(e.why!='lich' for e in k['form_change']),
               visits=len(k['form_visit']),dragons=sum(e.why=='hoard' for e in k['form_change']))
    if w.stage>=29:
        from witness29 import consequences
        consequences(w,k,row,data)


def summary(stage,after):
    from evidence import totals
    v=totals(after)
    def kinds(key):
        return dict(Counter(t[3] for r in after for t in r['details'][key]))
    den=v['cursed']-v['late']
    qty=[x['row']['types'] for x in after]
    peak=max(x['row']['peak'] for x in after)
    lines=[f"- Сделок {v['pacts']}, отказов {v['refused']}, оплат {v['paid']}. Прямое действие после оплаты видно у {v['acted']}.",
           f"- Забываний {v['forgot']}, отмен намерений {v['lost_purpose']}, ответов на контакт {v['remembered']}. Виды ответов {kinds('memory')}.",
           f"- Просьб поднять близкого {v['requests']}, исполнено {v['returned']}. Подвохи {kinds('dead')}. Свободных мертвецов {v['freed']}.",
           f"- Пик одновременно живущих под чарами {peak}. За век от {min(qty)} до {max(qty)} видов. "
           f"Два года прожили {v['long']} из {den} ({100*v['long']/max(1,den):.1f}%). Умерли раньше {v['died']}, исцелены раньше {v['lifted']}, поздно прокляты {v['late']}.",
           f"- Пересадок {v['grafts']}, отказов {v['declined']}, превращений от пересадки {v['changes_body']}, из них драконов {v['dragons']}. Возвращений домой {v['visits']}.",'']
    if stage>=29:
        from witness29 import results
        lines+=results(after)
    return lines
