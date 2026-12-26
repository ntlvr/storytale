"""Читаем только архивы. Порядок по моменту поднятия, затем по номеру события."""
from collections import Counter,defaultdict
import json
from person_history import load_archive
from cycles import FATES,SEEDS
from arts import JOBS
from arcane_words import WORK
from guild_reader import coins
from travel import date

ROOT=FATES/'round-11'


def volume(seed):
    data=load_archive(ROOT/f'{seed}-life.js')
    stories=json.loads((ROOT/f'{seed}-stories.json').read_text(encoding='utf8'))
    assert stories['info']['sha256']==data['sha256']
    log=data['log']
    people=data['people']
    def who(i):
        return people[str(i)]['name']
    counts=Counter()
    use=defaultdict(Counter)
    records={}
    roles=defaultdict(Counter)
    pay=Counter()
    groups=[]
    facts=[]
    made={}
    results=defaultdict(list)
    def proof(n):
        text,e=log[n]
        return f'{date(e["day"])} · № {n} · {text}'
    for text,e in log[1:]:
        k,d=e['kind'],e['delta']
        n=e['id']
        key=f'{date(e["day"])} · № {n} · {text}'
        if k=='bind_body':
            i=e['b']
            dead=log[people[str(i)]['death']]
            records[i]=[f'{date(dead[1]["day"])} · № {dead[1]["id"]} · {dead[0]}',key,
                        f'Цена поднятия — {coins(d["cost"])}. Сила — {d["force"]}. Уровень ремесла — {d["rank"]}.']
            continue
        if k=='unbound':
            records[e['b']].append(key)
            counts['released']+=1
        if k=='win':
            for j in e['refs']:
                battle=log[int(j)][1]
                if battle['kind'] in WORK and battle['why']=='guard':
                    counts['guard_in_fight']+=1
        if k=='make' and e['c']:
            artisan=e['c']
            made[n]=artisan
            sources=set()
            for j,tag in e['refs'].items():
                if tag not in ('material','metal','delivery'):
                    continue
                sources.add(int(j))
                if tag=='material':
                    sources.update(int(q) for q,r in log[int(j)][1]['refs'].items() if r=='held')
            records[artisan].append(key)
            records[artisan].extend('    Материалы · '+proof(j) for j in sorted(sources))
            counts['made_'+e['why']]+=1
        if k in ('cure','protect','unlock'):
            for j in e['refs']:
                if int(j) in made:
                    artisan=made[int(j)]
                    records[artisan].append(key+f' Основание № {j}.')
                    if k=='cure':
                        results[artisan].append(e['a'])
                        counts['cured']+=1
        if k=='relief_cart' and 'haul' in e['refs'].values():
            counts['faster_cart']+=1
        if k not in WORK:
            continue
        counts['orders']+=1
        counts['job_'+e['why']]+=1
        team=d['team']
        if len(team)>1:
            counts['pairs']+=1
            groups.append(key+'  '+' + '.join(z['name'] or who(z['worker']) for z in team))
        if len(d['alternatives'])>1:
            counts['choices']+=1
        for z in team:
            i=z['worker']
            use[z['kind']][e['why']]+=1
            if z['kind']!='dead':
                continue
            label=e['why']
            roles[i][label]+=1
            pay[i]+=z.get('paid',0)
            counts['work_dead']+=1
            counts['dead_'+label]+=1
            reason=next((j for j,t in e['refs'].items() if t=='need'),None)
            comment=[]
            if reason:
                comment.append(f'Причина № {reason} · {log[int(reason)][0]}')
            comment.append('Оценки возможных работ · '+', '.join(
                f'{JOBS[k]} {v}' for k,v in sorted(d['alternatives'].items(),key=lambda q:-q[1])))
            if 'gain' in d:
                comment.append(f'К следующему урожаю +{d["gain"]}.')
            if z.get('paid'):
                comment.append(f'Распорядителю выплачено {coins(z["paid"])}.')
            records[i].extend([key,*['    '+line for line in comment]])
    counts['bound']=len(records)
    counts['changed']=sum(len(r)>1 for r in roles.values())
    counts['stories']=len(stories['stories'])
    counts['first_bloodless']=stories['info']['bloodless']
    counts['first_peaceful']=stories['info']['peaceful']
    for i,lines in records.items():
        person=people[str(i)]
        title=f'Зерно {seed} · {who(i)} · {person["role"]} · ID {i}'
        totals=', '.join(f'{JOBS[k]} {v}' for k,v in roles[i].items())
        if results[i]:
            totals+=f'. Лекарством спасено жителей — {len(set(results[i]))}'
        entry=[title,totals,f'Выплаты распорядителю за обычные работы — {coins(pay[i])}.','',*lines,'']
        facts.extend(entry)
        folder=ROOT/'service'
        folder.mkdir(exist_ok=True)
        (folder/f'{seed}-{i}.txt').write_text('\n'.join(entry),encoding='utf8')
    return counts,use,facts,groups


def main():
    rows={}
    total=Counter()
    service=['Все случаи по порядку поднятия. Даты в формате день, месяц, год.','']
    groups=['Все совместные работы по порядку.','']
    for seed in SEEDS:
        counts,use,facts,cooperation=volume(seed)
        total.update(counts)
        rows[seed]=dict(counts=counts,sources=use)
        service.extend(facts)
        groups.extend([f'Зерно {seed}',*cooperation,''])
    rows['total']=total
    (ROOT/'service.txt').write_text('\n'.join(service),encoding='utf8')
    (ROOT/'teams.txt').write_text('\n'.join(groups),encoding='utf8')
    (ROOT/'magic.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(total)


if __name__=='__main__':
    main()
