"""Сравнение одних и тех же восьми миров. Запуск из hroniki:
python checks-grief/measure.py after
Для исходной версии запустить с before на коммите с исправлением taboo.
"""
import json
import sys
from pathlib import Path
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter

ROOT = Path(__file__).resolve().parent
SEEDS = range(44730001,44730009)


def measure(seed, secs, people, log):
    # Восстанавливаем состав людей на день убийства. Ребёнок мог умереть,
    # снова ожить или стать зверем, окончательного среза недостаточно.
    # У вернувшегося сохраняется дата рождения, но до возвращения
    # в мире нет второго человека. Список родителей берём на дату события.
    revived={e.c:e.b for e in log[1:] if e.kind=='second_life'}
    def original(i):
        return revived.get(i,i)
    children=defaultdict(list)
    for i,row in people.items():
        for parent in row[4]:
            children[original(parent)].append(i)
    dead=set(revived)
    turned={e.a for e in log[1:] if e.kind=='form_change' and e.delta.get('wild')}
    beasts={i for i,r in people.items() if r[1] and i not in turned}
    cohort={}
    links={}
    first={}
    outward=set()
    notices=set()
    vows={}
    causes=Counter()
    families=defaultdict(Counter)
    changes=Counter()
    makers=Counter()
    motives=Counter()
    counts=Counter()
    trained=Counter()
    origins=Counter()
    vows_from=Counter()
    acceptance=Counter()
    physical=Counter()
    for e in log[1:]:
        k,d=e.kind,e.delta
        if k=='form_change' and d.get('wild'):
            beasts.add(e.a)
        if k=='second_life':
            dead.discard(e.c)
            children[e.c]=children[e.b]
        if k=='kill' and e.a in beasts and e.b not in beasts:
            for i in children[e.b]:
                if i not in dead and i not in beasts and e.t-people[i][0]>=52:
                    cohort[e.id,i]=(e.b,e.day)
        if d.get('dead') and k in ('kill','natural'):
            dead.add(d['dead'])
        if k=='turning_point':
            origins[e.why]+=1
        if k=='grief_turn' and any(role=='previous' and log[j].why=='train' for j,role in e.refs.items()):
            trained[e.why]+=1
        if k=='hunger':
            counts['hunger']+=1
            counts['hungry']+=len(e.affected)
        elif k=='natural' and e.why=='hunger':
            counts['starved']+=1
        elif k=='make':
            makers[e.why]+=1
        elif k=='seek_property' and e.why=='love':
            motives[log[d['reason']].kind]+=1
        elif k=='grief':
            families[d['loss']][e.why]+=1
        elif k=='grief_turn':
            changes[e.why]+=1
        elif k=='vow' and people[e.a][5]==0:
            # Начальное честолюбие не меняем. Отдельно отмечаем причинную
            # связь клятвы с потрясением (в отличие от просто более поздней).
            if original(e.a) not in vows:
                vows_from[d.get('grief_cause','other')]+=1
            vows.setdefault(original(e.a),e.why)
            causes[d.get('grief_cause','other')]+=1
        if k in ('family_loaf','food_spoiled','grave_failure','grief_help','grave_visit','grief_lesson'):
            physical[k+' '+e.why]+=1
        if k=='property_use' and d.get('relief')=='food':
            physical['food via '+d['property']]+=1
        if k=='property_effect' and e.why=='nourish':
            physical['fed '+d.get('action','')]+=1
        if k=='bereaved' or k=='fall_notice' and e.why=='witness':
            for case in e.refs:
                if (case,e.a) in cohort:
                    notices.add((case,e.a))
        if k=='news' and (d.get('fact'),e.a) in cohort:
            key=d['fact'],e.a
            notices.add(key)
            links[e.id]=key
            continue
        # На обеих версиях считаем первое решение самого ребёнка.
        # Наследство, новость, смена черты, учёба по старому договору
        # и чужая месть не являются решениями по поводу этой смерти.
        if k not in ('grief','grief_turn','inquiry','ask_raise','plea','blood_feud','accusation',
                     'vow','attack','risk','depart','foster','move','vendetta','trial','plan',
                     'bond_promise','rethink','grief_aid','grief_lesson','grief_help','grave_visit'):
            continue
        actor=e.b if k=='grief_help' else e.a
        for ref in e.refs:
            key=links.get(ref,(ref,actor))
            if key in cohort and key[1]==actor and e.day-cohort[key][1]<=3600:
                break
        else:
            continue
        links[e.id]=key
        if k in ('grief','grief_turn'):
            answer=e.why
        elif k=='inquiry': answer='seek'
        elif k in ('ask_raise','plea') and (k=='ask_raise' or e.why=='return_dead'): answer='restore'
        elif k in ('blood_feud','vendetta') or e.why=='avenge': answer='avenge'
        elif k in ('accusation','trial','grief_help'): answer='ask'
        elif k=='move': answer='leave'
        elif k in ('foster','bond_promise','grief_aid'): answer='care'
        elif k=='grief_lesson': answer='train'
        elif k=='grave_visit' or e.why=='visit_grave': answer='restore'
        elif e.why=='seek_witness': answer='seek'
        else: continue
        first.setdefault(key,answer)
        if k in ('inquiry','ask_raise','plea','attack','depart','foster','move','trial',
                 'grief_aid','grief_lesson','grief_help','grave_visit') and e.why!='short':
            outward.add(key)
    for (case,i),answer in first.items():
        if answer=='accept':
            acceptance[log[case].delta.get('liability','unknown')]+=1
    counts.update(cases=len(cohort),unheard=len(cohort.keys()-notices),
                  silent_unheard=len(cohort.keys()-notices-first.keys()),
                  outward=len(outward),simple_vowed=len(vows),simple=sum(r[5]==0 and i not in revived for i,r in people.items()),
                  population=sum(r[2] and not r[1] for r in people.values()),events=len(log)-1)
    return dict(seed=seed,seconds=round(secs,3),counts=counts,make=makers,love=motives,
                response=Counter(first.get(key,'none') for key in cohort),
                answers=families,turns=changes,trained=trained,origins=origins,vows_from=vows_from,
                physical=physical,acceptance=acceptance,first_vow=Counter(vows.values()),vow_cause=causes)


def run(seed):
    sys.path.insert(0,str(Path.cwd()))
    from packs.fantasy.base.courage import world
    start=perf_counter()
    w=world(seed,100)
    w.run()
    secs=perf_counter()-start
    data={i:(x.born,x.beast,x.alive,x.death,x.parents,getattr(x,'ambition',None),
             getattr(x,'simple',None)) for i,x in w.p.items()}
    return measure(seed,secs,data,w.log)


if __name__=='__main__':
    if sys.argv[1:] not in (['before'],['after'],['review']):
        raise SystemExit('python checks-grief/measure.py before | after | review')
    tag=sys.argv[1]
    with ProcessPoolExecutor(4) as pool:
        rows=list(pool.map(run,SEEDS))
    total={k:sum((Counter(row[k]) for row in rows),Counter()) for k in rows[0]
           if k not in ('seed','seconds','answers')}
    total['seconds']=round(sum(row['seconds'] for row in rows)/len(rows),3)
    total['answers']={k:sum((Counter(row['answers'][k]) for row in rows),Counter())
                      for k in sorted(set().union(*(r['answers'] for r in rows)))}
    print(total)
    (ROOT/(tag+'.json')).write_bytes((json.dumps(dict(total=total,worlds=rows),ensure_ascii=False,indent=2)+'\n').encode())
