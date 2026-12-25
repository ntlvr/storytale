"""Подсчёт по всем фактам, а не по количеству карточек в читалке."""
from collections import Counter
import json
from cycles import FATES,SEEDS
from person_history import load_archive
from past_words import EVENTS
from arcane_words import WORK

ROOT=FATES/'round-12'


def read_seed(seed):
    data=load_archive(ROOT/f'{seed}-life.js')
    log=data['log']
    archive=json.loads((ROOT/f'{seed}-memory.json').read_text(encoding='utf8'))
    assert archive['sha256']==data['sha256']
    rows=archive['stories']
    total=Counter(cases=len(rows))
    verdicts=[]
    for r in rows:
        assert len(r['names'])<=4
        ids=[n for n,t in r['cards']]
        assert ids==sorted(set(ids)) and all(0<len(t.split())<=15 for _,t in r['cards'])
        assert [log[n][1]['day'] for n in ids]==r['dates']
    for text,e in log[1:]:
        d,k=e['delta'],e['kind']
        p=d.get('past')
        if p:
            total['state_'+d['form']]+=1
            if p['vow']:
                total['unfinished_'+d['form']]+=1
        if k in EVENTS:
            total[k]+=1
        if k=='recoil' and d['relation']=='child' and e['why']=='risen':
            total['children_afraid']+=1
        if k=='reject_aid':
            a=log[d['identity']][1]['delta']['past']
            if e['b'] in a['children'] and d['job']=='mend' and e['why']=='risen':
                total['child_refused_healing']+=1
        if k=='forced_service' and d['job']=='forge' and d['relation']=='killer':
            total['armed_killer']+=1
        if k=='village_plea' and d['trade']=='medicine':
            total['healer_plea']+=1
        if k=='remembered_aid':
            total['paid_'+e['why']]+=1
        if k in WORK and d.get('memory_score'):
            total['weighted_work']+=1
        if k in ('keep_bound','rest_granted'):
            total['kept_for_love']+=int(k=='keep_bound' and d['love'] and d['keep']-100<=d['mercy'])
            opposition=next((int(j) for j,t in e['refs'].items() if t=='opposition'),0)
            verdicts.append(dict(ritual=d['identity'],verdict=e['id'],outcome=k,
                                 opposing_witness=opposition,love=d['love'],release=d['mercy'],
                                 retain=d['keep'],paid=d['paid']))
    return dict(sha256=data['sha256'],counts=total,verdicts=verdicts)


if __name__=='__main__':
    seeds={i:read_seed(i) for i in SEEDS}
    total=sum((v['counts'] for v in seeds.values()),Counter())
    print(total)
    (ROOT/'memory-stats.json').write_text(json.dumps(dict(seeds=seeds,total=total),
        ensure_ascii=False,indent=2)+'\n',encoding='utf8')
