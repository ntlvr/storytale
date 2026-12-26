"""Сравнение по тем же событиям для 33 и 34. Никаких решений за мир."""
from collections import Counter,defaultdict
from packs.fantasy.people27 import link


def inspect34(w,k,row,data):
    c=Counter()
    ids=defaultdict(list)
    def count(key,e):
        c[key]+=1
        ids[key].append(e.id)
    for i in data['paths']:
        n=w.p[i].death
        if n:
            count('boss_'+w.log[n].why,w.log[n])
        else:
            c['boss_alive']+=1
    for e in k['first_claim']:
        c['claim_'+e.why]+=1
        if e.b in data['paths']:c['major_'+e.why]+=1
        c['claim_beast' if w.p[e.b].beast else 'claim_human']+=1
        c['claim_major']+=e.b in data['paths']
    claims={link(e,'risk') for e in k['first_claim']}
    for e in k['rethink']:
        if e.why in ('train','hire','arm','recruit','work') and link(e,'risk'):
            risk=w.log[link(e,'risk')]
            if (risk.a,risk.b)==(e.a,e.delta.get('target')) and risk.id in claims:
                count('prepare_'+e.why,e)
    for e in k['pact']:
        count('price_'+e.delta['price'],e)
    for e in k['maim']:
        if e.delta.get('deal'):
            count('paid_'+e.delta['loss'],e)
    for e in k['return_cost']:
        count('cost_'+e.why,e)
    for e in k['service_due']:
        assert link(e,'cost') and (e.why!='served' or (link(e,'work') and e.delta['shifts']))
        count('service_result_'+e.why,e)
    for e in k['justice_blocked']:
        assert w.log[link(e,'fact')].delta['liability']=='murder'
    for e in k['remembered_choice']:
        assert link(e,'obligation') and e.delta['changed_by_past']==(e.delta['before']!=e.delta['after'])
    for e in k['oath_choice']:
        if len(e.delta['scores'])>1:
            count('temptation',e)
            for motive in e.delta['scores']:
                if motive!='mercy':c['tempt_'+motive]+=1
    for e in k['friend_answer']:
        if e.delta['service']=='punish':
            count('beast_'+e.why,e)
            if e.why=='refuse':
                c['reject_'+e.delta.get('reason','trust' if e.delta['trust']<e.delta['cost'] else 'other')]+=1
    from lives26 import revenge_text
    for e in k['kill']:
        if e.why=='avenge':
            m=w.log[link(e,'decision')]
            if m and m.kind=='judgement' and m.c and (not w.p[m.c].death or w.p[m.c].death>=e.id):
                count('living_revenge',e)
                if m.c==e.a: count('own_revenge',e)
                assert 'смерть' not in revenge_text(w,e,m,None)
    sources=set()
    changed=set()
    for e in k['risk']+k['judgement']+k['remembered_choice']+k['join']+k['return_service']+k['aid']:
        n=e.delta.get('obligation') or link(e,'obligation')
        if n and w.log[n].kind=='old_obligation':
            sources.add(n)
            if e.kind in ('join','aid','return_service'):count('repaid_inherited',e)
            if e.delta.get('changed_by_past'):changed.add(n)
        if e.kind=='remembered_choice':
            count('memory_'+e.why,e)
            if e.delta.get('changed_by_past'):c['different_'+e.why]+=1
    c['used_inherited']=len(sources)
    c['changed_inherited']=len(changed)
    c['long_clean']=len(data['old'])
    def family(case):
        event=w.log[case]
        return [j for j in w.departed.get(event.b,{}).get('family',())
                if j!=event.a and (not w.p[j].death or w.p[j].death>case)]
    for n,case in data['kill'].items():
        if case['answer']!='none':continue
        kin=family(n)
        victim=case['victim']
        reports=[e for e in k['news'] if e.delta.get('fact')==n and e.a in kin]
        right=[e for e in reports if e.b==case['killer']]
        why='no_family' if not kin else 'too_young' if all(w.log[n].t-w.p[j].born<36 for j in kin) else (
            'no_news' if not reports else 'wrong_person' if not right else 'unresolved')
        blocks=[e for e in k['justice_blocked'] if link(e,'fact')==n and e.a in kin]
        if why=='unresolved':
            # Сначала взрослые, знающие действительного виновника.
            seen={e.a for e in right}
            matches=[e for e in blocks if e.a in seen and e.b==case['killer']]
            if case['wrong']:why='wrong_action'
            elif matches:why=matches[-1].why
            elif w.p[case['killer']].death:why='suspect_dead'
            elif all(w.p[j].death for j in seen):why='bereaved_dead'
            elif w.day-w.log[n].day<90:why='late'
            elif all(not g.first for i in seen for g in w.p[i].goals if g.key=='avenge' and g.c==victim):why='not_started'
        case.update(reason=why,kin=kin,reports=[e.id for e in reports],blocks=[e.id for e in blocks])
        c['unanswered_'+why]+=1
    for e in k['justice_blocked']:
        count('block_'+e.why,e)
    trace=sorted(k['justice_blocked']+k['service_due']+k['remembered_choice']+
                 [e for e in k['rethink'] if link(e,'risk') in claims],key=lambda e:e.id)
    data['audit34']=dict(counts=c,proof=ids,events=[[e.id,e.day,e.kind,e.why,e.a,e.b,e.c,e.refs,e.delta] for e in trace])
