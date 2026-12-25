"""Generation and census of optional stages. No hand-entered per-book choices."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from itertools import chain
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import json
from engine.drama import rank,WEIGHTS
from packs.fantasy.courage21 import world
from packs.fantasy.binding21 import audit_binding
from packs.fantasy.select17 import Editor
from packs.fantasy.threads21 import genre,disjoint,proposals
from packs.fantasy.book21 import compose
from packs.fantasy.cut20 import compose as old_compose
from round17 import entry,write
from round20 import manuscript,collect as previous
from audit21 import audit,summary
from run import digest

ROOT=Path(__file__).resolve().parent
SEEDS=range(19012,19044)


def collect(w):
    ed=Editor(w)
    accepted=[]
    classified={}
    rejected=Counter()
    seen=set()
    for raw in proposals(ed):
        route=genre(w.log,w.p,raw)
        if route=='romance':
            if raw[-1] not in classified:
                freq=Counter(i for n in raw for i in (w.log[n].a,w.log[n].b,w.log[n].c)
                             if i in w.p and not w.p[i].beast)
                if freq:
                    love=old_compose(ed,freq.most_common(1)[0][0],raw)
                    if isinstance(love,dict):
                        classified[raw[-1]]=dict(package='romance',seed=w.seed,events=love['plot'],hero=love['hero'])
            continue
        if route!='fantasy':
            continue
        try:
            r=compose(ed,raw)
        except ValueError as err:
            rejected[str(err)[:48]]+=1
            continue
        if tuple(r['plot']) in seen:
            continue
        seen.add(tuple(r['plot']))
        accepted.append(r)
    reserve=disjoint(rank(accepted))
    for r in reserve:
        _,_,proof=entry(ed,1,r)
        proof['facts'].update({str(i):vars(w.log[i]) for i in r['proof']})
        r['proof_data']=proof
    return reserve,list(classified.values()),dict(candidates=len(accepted),rejected=rejected)


def analyze(w):
    stats=audit(w)
    if w.stage==22:
        from packs.fantasy.mind22 import cognition,examples
        stats['mind']=cognition(w)
        stats['examples']=examples(w)
    if w.stage==19:
        rows,_=previous(w)
        romance=[r for r in rows if genre(w.log,w.p,r['plot'])=='romance']
        candidates=[]
        for r in rows:
            if genre(w.log,w.p,r['plot'])=='fantasy':
                r['resolution']=r['actions'][-1]
                candidates.append(r)
        reserve=disjoint(rank(candidates))
        stats.update(candidates=len(candidates))
    else:
        reserve,romance,details=collect(w)
        stats.update(details)
    stats.update(books=len(reserve),romance=len(romance),long=sum(len(r['plot'])>=8 for r in reserve),
                 endings=Counter(r['resolution'] for r in reserve))
    return stats,reserve,romance


def batch(pair):
    stage,seed=pair
    w=world(seed,stage=stage).run()
    w.checksum=digest(w)
    if stage==19:
        baseline=json.loads((ROOT/'checks20/stats.json').read_bytes())['worlds']
        assert next(x for x in baseline if x['seed']==seed)['checksum']==w.checksum
    else:
        audit_binding(w)
    result=analyze(w)
    assert digest(w)==w.checksum
    return result


def fresh(stage):
    return range(stage*1000+1,stage*1000+45)


def draw(shelves):
    """Fixed stream, one pass. Never skip a published title by number or name."""
    used=Counter()
    selected=[]
    for shelf in shelves:
        for row in shelf:
            if len(row['cards'])<8 or any(row['hero_name']==t['hero_name'] for t in selected):
                continue
            actions=set(row['actions'])
            keys=[('end',row['resolution']),('seed',row['seed'])]
            keys.extend(('trouble',t) for t in row['troubles'])
            keys.extend(('motif',t) for t in actions&{'legend_stolen','law_strike','spellbound',
                         'pact','gate_open','soul_return','bind_struggle','wolf_answer','deathless_love'})
            if any(len(actions & set(other['actions']))/len(actions | set(other['actions']))>=.82 for other in selected):
                continue
            if used['end',row['resolution']] and row['resolution'] in ('ransom','jilted','sealed_inside','verdict','law_confess','bind_counter','refuse_wish','rest_granted','law_wage'):
                continue
            if any(t['resolution']==row['resolution'] or t['verbs'][:2]==row['verbs'][:2] for t in selected[-2:]):
                continue
            if row['resolution']=='law_wage' and actions.intersection({'keep_bound','rest_granted'}):
                continue
            if any(t['actions'][-4:]==row['actions'][-4:] for t in selected):
                continue
            if 'form_change' in actions and used['change']>=6:
                continue
            if 'ask_rest' in actions:
                keys.append(('motif','ask_rest'))
            if 'ask_rest' in actions and 'old_enemy' in actions:
                continue
            if used['start',row['verbs'][0]]>=5 or any(used[k]>=2 for k in keys):
                continue
            if used['opening',tuple(row['verbs'][:4])]:
                continue
            used.update(keys)
            used['change']+=int('form_change' in actions)
            used['start',row['verbs'][0]]+=1
            used['opening',tuple(row['verbs'][:4])]+=1
            selected.append(row)
            if len(selected)==20:
                return selected
    raise ValueError(f'Insufficient material: {len(selected)}')


def report(all_stats):
    rows=defaultdict(list)
    for s in all_stats:
        rows[s['stage']].append(s)
    stages=sorted(rows)
    lines=[summary(all_stats),'## Сравнение по зёрнам','',
        'В каждой ячейке через косую черту идут бои, убийства, все самостоятельные книги и книги по 8–12 карточек. '
        'Для первого столбца применён поиск круга 20 с общей проверкой жанра. '
        'Старый поиск допускает только полные книги. В новых мирах короткие развязки по 6–7 карточек учтены отдельно от вычитки. '
        'У книг одного мира нет общих персонажей из списка имён и общих событий доказательства. На одну развязку допускается до двух книг.','',
        '| Зерно | '+' | '.join('Этап '+str(s) for s in stages)+' |','|---|'+'---:|'*len(stages)]
    for group in zip(*(rows[s] for s in stages),strict=True):
        assert len({s['seed'] for s in group})==1
        lines.append(f"| {group[0]['seed']} | "+' | '.join('/'.join(str(s[k]) for k in ('fights','kills','books','long')) for s in group)+' |')
    if 22 in rows:
        lines+=['','## Интеллект и выбор','',
                'Ошибка в процентных пунктах равна среднему модулю разницы между личной оценкой и шансом при начале боя. '
                'Учитываются состоявшиеся столкновения с сохранённой оценкой. Состав участников, подкрепления и условия у групп различаются. '
                'Пересмотр означает, что следующий план отличается от остатка предыдущего. Заработок означает выбор работы вместо исходного действия. '
                'План фиксирует намерение, успешное выполнение каждого шага не гарантируется.','',
                '| Интеллект | Жители | Бои | Ошибка, п. п. | Изменили решение | Выбрали работу | Планов после отказа | Несколько шагов | Пересмотр |',
                '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
        for i,band in enumerate(('1–3','4–6','7–10')):
            counts=Counter()
            for r in rows[22]:
                counts.update(r['mind'].get(i,r['mind'].get(str(i),{})))
            err=100*counts['error']/max(1,counts['fights'])
            lines.append(f"| {band} | {counts['people']} | {counts['fights']} | {err:.2f} | {counts['changed']} | {counts['earn']} | {counts['plans']} | {counts['multiple']} | {counts['revised']} |")
        from audit21 import TERMS
        lines+=['','## Решения жителей','',
            'Первый в каждом журнале переход от грабежа к оплаченной работе, первый начатый план из нескольких шагов и первый бой после подготовки. Числа со знаком № обозначают записи журнала. Указаны личные оценки, а не результат броска.','']
        for r in rows[22]:
            for key,item in r['examples'].items():
                title=f"- Зерно {r['seed']}, житель {item['resident']}, интеллект {item['iq']}. "
                if key=='wage':
                    text=f"Вместо грабежа выбрана работа №{item['decision']}. Заработано {item['gain']} монет по записи №{item['result']}."
                elif key=='steps':
                    plan=' → '.join(TERMS.get(step,step).lower() for step in item['steps'])
                    text=f"План №{item['decision']} «{plan}». Первое действие №{item['result']}."
                else:
                    text=f"Отказ №{item['decision']} при шансе {item['before']:.0%}. Решение №{item['prep']} «{TERMS[item['action']]}». Новая оценка №{item['again']} составила {item['after']:.0%}. Нападение №{item['result']}."
                lines.append(title+text)
    return '\n'.join(lines)+'\n'


def publish(stage,baseline,measured,new):
    from review_pv import build
    assert [s['seed'] for s,_,_ in measured]==list(SEEDS)
    assert [s['seed'] for s,_,_ in new]==list(fresh(stage))
    selected=draw([rs for _,rs,_ in new])
    out=ROOT/f'checks{stage}'
    out.mkdir(exist_ok=True)
    text=manuscript(selected)
    data=[dict(seed=r['seed'],versions=[{k:v for k,v in r.items() if k!='proof_data'}],
               evidence=r['proof_data']) for r in selected]
    write(out/'evidence.json',data)
    stats=[s for s,_,_ in measured]
    write(out/'stats.json',dict(worlds=stats,previous=baseline,draw=[dict(seed=s['seed'],checksum=s['checksum'],
          reserve=[r['anchor'] for r in rs]) for s,rs,_ in new],manuscript=sha256(text.encode()).hexdigest(),weights=WEIGHTS))
    write(out/'romance.json',[r for _,_,rs in [*measured,*new] for r in rs])
    write(out/'balance.md',report(baseline+stats))
    write(out/'stories.txt',text)
    numbered=[]
    for i,r in enumerate(selected,1):
        numbered.append(f"№ {i} · {r['hero_name']} · Зерно {r['seed']}")
        numbered.extend(f"{k}. [{c['id']}] {c['text']}" for k,c in enumerate(r['cards'],1))
        numbered.append('')
    write(out/'journal.txt','\n'.join(numbered))
    page=build(stage)
    write(out/'index.html',page)
    with ZipFile(out/'PV.zip','w',compression=ZIP_DEFLATED) as archive:
        for name in ('index.html','stories.txt','journal.txt'):
            archive.write(out/name,name)
    if stage==21:
        write(ROOT/'checks16/index.html',page)
    print(out,sha256(text.encode()).hexdigest())


def main():
    from argparse import ArgumentParser
    args=ArgumentParser(description=__doc__)
    args.add_argument('--stage',type=int,choices=(21,22),default=21)
    args.add_argument('--workers',type=int,default=5)
    args=args.parse_args()
    stage=args.stage
    with ProcessPoolExecutor(args.workers) as pool:
        def generate(s,seeds):
            for result in pool.map(batch,[(s,i) for i in seeds]):
                print(s,result[0]['seed'],result[0]['checksum'],flush=True)
                yield result
        previous_stats=[r for s in ((19,) if stage==21 else (19,21)) for r,_,_ in generate(s,SEEDS)]
        publish(stage,previous_stats,list(generate(stage,SEEDS)),list(generate(stage,fresh(stage))))


if __name__=='__main__':
    main()

