"""Сравнение поведения видов на трёх выборках. Запуск после centuries.py."""
from collections import Counter
import csv
from pathlib import Path
from evidence import read,CONTROL,FRESH

EXTRA=range(928001,928021)


def count(seed):
    one=read(32,seed)
    d=one['details']['changes32']
    assert not d['errors'],(seed,d['errors'][:5])
    dragon=d['acts']['hoard']
    row=one['row']
    c=Counter()
    for n,year,k,q,a,b,ward,loc,refs,meta in d['events']:
        if k=='threat_reply' and not ward:
            c[d['beasts'][str(b)]+'_'+q]+=1
        if k in ('threat_carried','rescue_choice','beast_response','beast_care','grain_choice',
                 'toll_lie','threat_exposed','beast_free','beast_bargain'):
            c[k+'_'+q]+=1
        if k=='kill' and d['beasts'].get(str(b))=='hoard':
            c['dead']+=1
        if k=='rescue_choice' and d['beasts'].get(str(a))=='hoard':
            c['dragon_rescue']+=1
        if k=='beast_guard':
            assert q=='favourite'
        if k=='beast_ransom' and d['beasts'].get(str(a))=='hoard':
            c['dragon_ransom']+=1
        c[k]+=1
    c.update(tribute=dragon.get('threat_demand/tribute',0),paid=dragon.get('peril/tribute',0),
             spared=dragon.get('threat_spared/tribute',0),ambush=dragon.get('attack/ambush',0),
             killed=sum(v for k,v in dragon.items() if k.startswith('kill/')),
             attacks=sum(v for k,v in dragon.items() if k.startswith('attack/')),
             custody=dragon.get('capture/tribute',0),guard=dragon.get('beast_care/guard',0),
             dragon_rescue=0,dragon_ransom=0)
    assert c['tribute']==c['paid']+c['threat_carried']+c['threat_exposed_tribute']
    assert c['paid']==c['hoard_yield']+c['hoard_help']
    return dict(seed=seed,seconds=row['seconds'],parallel=row.get('parallel',''),
                digest=row['digest'],errors=len(d['errors']),**c)


if __name__=='__main__':
    rows=[]
    groups=[('Контроль',CONTROL),('Чтение',FRESH[32]),('Дополнительно',EXTRA)]
    totals=[]
    for label,seeds in groups:
        group=[count(i) for i in seeds]
        rows.extend(group)
        totals.append(Counter({k:sum(r.get(k,0) for r in group) for k in set().union(*group)
                              if k not in ('seed','digest','seconds','parallel')}))
        print(label,max(r['seconds'] for r in group))
    path=Path('checks32')
    extra=[read(32,i)['row'] for i in EXTRA]
    with (path/'extra.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in extra for k in r)))
        writer.writeheader()
        writer.writerows(extra)
    keys=list(rows[0])[:5]+sorted(set().union(*rows)-set(list(rows[0])[:5]))
    with (path/'audit.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=keys,restval=0)
        writer.writeheader()
        writer.writerows(rows)
    lines=['# Проверка поступков','',
           'В каждом столбце двадцать миров. Первые тринадцать строк после errors относятся к великим драконам. '
           'Ниже отдельные показатели для всех видов. Строки событий и их подвидов пересекаются. '
           'Нулевое число нарушений относится только к условиям в witness32.py и verify32.py.','',
           'Показатель | Контроль | Чтение | Дополнительно','---|---:|---:|---:']
    head='errors tribute paid threat_carried threat_carried_fire attacks ambush killed dead custody guard spared dragon_rescue dragon_ransom'.split()
    for k in [*head,*sorted(set(keys[4:])-set(head))]:
        lines.append(' | '.join([k,*(str(t[k]) for t in totals)]))
    (path/'audit.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
