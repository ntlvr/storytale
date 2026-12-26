"""Разбор готового века. Ничего не меняет в мире, не ищет сюжетов.
Для каждой угрозы и каждой смерти оставляем проверяемые номера событий.
"""
from collections import Counter,defaultdict
from packs.fantasy.audit23 import replay
from packs.fantasy.people27 import link
from packs.fantasy.russian import Reader
from packs.fantasy.bestiary import SPECIES
from lives26 import life
from milestones26 import WISH,SUCCESS


def milestones(w,events):
    # Связь подтверждается поступками именно этой пары. Исключаем
    # безымянные симпатии и изменения уже после смерти.
    ties=defaultdict(list)
    for (i,j),rel in w.sentiments.items():
        valid=[n for n,k,v in rel.memory if not w.p[i].death or n<=w.p[i].death]
        if valid:
            score=sum((1 if k in ('love','gratitude','friendship') else -1)*v
                      for n,k,v in rel.memory if n in valid and k!='rivalry')
            if score:
                ties[i].append((score,j,valid[-1]))
    records={}
    for i,x in w.p.items():
        if x.beast:
            continue
        pair=ties[i]+[(0,0,0)]
        records[i]=dict(dream=x.dream,success=0,secret=[],name=w.byname.get(i,0),
                        friend=max(pair),enemy=min(pair),legacy=[])
    for e in events:
        if e.kind in SUCCESS:
            for i in (e.a,e.b) if e.kind=='marry' else (e.a,):
                if i in records and records[i]['dream']==SUCCESS[e.kind] and not records[i]['success']:
                    records[i]['success']=e.id
        if e.kind in ('blackmail','testify') and e.b in records:
            records[e.b]['secret'].append([e.id,e.a])
        if e.kind in ('graduation','inherit') and e.b in records:
            records[e.b]['legacy'].append([e.id,e.kind,e.a])
    return records


def inspect_world(w,row):
    replay(w)
    events=w.log[1:]
    kinds=defaultdict(list)
    for e in events:
        kinds[e.kind].append(e)
    paths={}
    for i,n in w.motives.items():
        d=w.powers.get(i)
        if not d:
            continue
        steps=[e for e in events if (e.a==i and e.kind in
            ('resolve_power','grave_plan','dark_lord','ambition','exaction','raise_host','dead_rise',
             'war_council','invasion','occupation','power_end','kill','capture','pursuit')) and e.id>=n]
        # Два отдельных побора с целой области либо поход, одного намерения мало.
        if sum(e.kind=='exaction' and e.delta['subjects']>=100 for e in steps)<2 and not any(
            e.kind in ('occupation','invasion') for e in steps):
            continue
        paths[i]=dict(reason=w.log[n].why,source=w.log[n].refs,kind=d.kind,
                      steps=[[e.id,e.kind,e.why] for e in steps])
    cases={}
    bosses=[]
    for e in kinds['kill']:
        if e.b in paths or w.p[e.b].beast in SPECIES and w.p[e.b].beast!='herd':
            blow=w.log[link(e,'blow')]
            plan=w.log[link(blow,'approach')] if blow else None
            method=plan.why if plan and (plan.delta.get('effect') or plan.why=='mirror') else (
                'strength' if blow and blow.kind=='win' else blow.kind if blow else 'unknown')
            bosses.append([e.id,e.a,e.b,method,plan.id if plan else 0])
        if e.delta.get('liability')=='murder' and not w.p[e.a].beast and not w.p[e.b].beast:
            cases[e.id]=dict(killer=e.a,victim=e.b,answer='none',proof=[],wrong=[])
    for e in events:
        if e.kind=='verdict':
            # Жалоба, основанная на конкретной вести, а не всякий суд этой пары.
            fact=next((w.log[z].delta.get('fact') for n in e.refs for z in [n,*w.log[n].refs]
                       if w.log[z].kind=='news'),0)
        elif e.kind=='attack' and e.why=='avenge' and e.c in w.p:
            fact=w.p[e.c].death
        else:
            continue
        if fact in cases and fact<e.id:
            c=cases[fact]
            if e.b!=c['killer']:
                c['wrong'].append(e.id)
            else:
                c['proof'].append(e.id)
                if c['answer']=='none':
                    c['answer']='trial' if e.kind=='verdict' else 'revenge'
    effects=[(e.id,e.a,e.delta['character_source'],e.delta['accept']) for e in kinds['risk']
             if 'character_source' in e.delta]
    people=milestones(w,events)
    row.update(threats=len(paths),changes=len({e.a for e in kinds['character_change']}),
               increased=sum(e.delta['after']>e.delta['before'] for e in kinds['character_change']),
               decreased=sum(e.delta['after']<e.delta['before'] for e in kinds['character_change']),
               changed_choice=len(effects),changed_people=len({t[1] for t in effects}),
               trust=sum('trust_shift' in e.delta for e in kinds['risk']),
               forgiven=len(kinds['forgive']),first=len(kinds['first_claim']),
               murder=len(cases),wrong=sum(bool(c['wrong']) for c in cases.values()),
               inquiries=len(kinds['inquiry']),suspect_errors=sum(e.b!=e.delta['actual'] for e in kinds['accusation']),
               councils=len(kinds['war_council']),wait=sum(e.why=='wait' for e in kinds['war_council']),
               oaths=len(kinds['oath_choice']),broken=len(kinds['oath_broken']),names=len(w.byname))
    for key in ('trial','revenge','none'):
        row[key]=sum(c['answer']==key for c in cases.values())
    data=dict(paths=paths,kill=cases,boss=bosses,choices=effects,
              oaths=[[e.id,e.a,e.b,e.why,e.delta] for e in kinds['oath_choice']])
    if w.stage>=28:
        from witness28 import magic
        magic(w,kinds,row,data)
    if w.stage>=30:
        from witness30 import inspect_changes
        inspect_changes(w,kinds,row,data)
    if w.stage>=31:
        from witness31 import inspect31
        inspect31(w,kinds,row,data)
    if w.stage>=32:
        from witness32 import inspect32
        inspect32(w,kinds,row,data)
    if w.stage>=33:
        from witness33 import inspect33
        inspect33(w,kinds,row,data)
        from witness34 import inspect34
        inspect34(w,kinds,row,data)
    if w.seed%1000==1 and w.seed//1000==872+(w.stage-27)*11:
        r=Reader(w)
        births=[e for e in kinds['born'] if e.c in people and w.p[e.c].death][:5]
        data['lives']=[]
        for number,e in enumerate(births,1):
            record=people[e.c]
            body=life(r,e,number)
            for key,label in [('friend','Ближе всех'),('enemy','Самая сильная неприязнь')]:
                score,j,proof=record[key]
                if j:
                    body+=f'\n{label} — {r.names[j]} (№{proof}).'
            if n:=record['name']:
                body+=f"\nПрозвище — {w.log[n].delta['title']} (№{n})."
            for n,j in record['secret']:
                body+=f'\nТайну узнал свидетель — {r.names[j]} (№{n}).'
            for n,k,j in record['legacy']:
                body+='\n'+('Ученик' if k=='graduation' else 'Наследник')+f' — {r.names[j]} (№{n}).'
            data['lives'].append(body)
    return data
