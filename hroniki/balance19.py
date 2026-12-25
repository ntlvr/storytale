"""Reproducible census. A case, a trigger, and a changed decision are different units."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from packs.fantasy.troubles import world,ALL,CURSES,LOSSES
from round17 import write
from run import digest

ROOT=Path(__file__).with_name('checks19')
SEEDS=range(19002,19012)


def measure(w):
    cases=Counter()
    triggers=Counter()
    changes=Counter()
    changed=set()
    sources=Counter()
    justice=Counter()
    for e in w.log[1:]:
        key=e.delta.get('trouble')
        if e.kind in ('hex','maim'):
            cases[key]+=1
            assert key in (w.pool if e.kind=='hex' else w.loss_pool)
            assert 'cause' in e.refs.values()
            if e.kind=='maim':
                sources[e.delta['origin_type']]+=1
        elif e.kind=='harm_trigger':
            triggers[key]+=1
        elif e.kind=='harm_choice':
            n=e.delta['source']
            assert n in e.refs and w.log[n].delta['trouble']==key
            assert any(w.log[i].kind=='harm_trigger' for i in e.refs)
            changes[key]+=1
            changed.add(n)
        elif e.kind=='judgement':
            justice[e.why]+=1
    injuries=sum(cases[k] for k in LOSSES)
    impact=Counter(w.log[n].delta['trouble'] for n in changed)
    return dict(seed=w.seed,checksum=digest(w),population_peak=max(w.survey,key=lambda s:s[1]/max(1,s[2])),
        pool=w.pool,loss_pool=w.loss_pool,injuries=injuries,largest=max(cases[k] for k in LOSSES)/max(injuries,1),
        cases=cases,triggers=triggers,changes=changes,changed_cases=impact,sources=sources,justice=justice)


def census(seed):
    row=measure(world(seed).run())
    print(seed,row['injuries'],round(row['largest'],3),row['population_peak'],flush=True)
    return row


def report(rows):
    ROOT.mkdir(exist_ok=True)
    write(ROOT/'stats.json',rows)
    parts=['# Проклятия и увечья · 10 миров по 100 лет','',
           'В каждой ячейке указаны случаи и изменённые решения. Один случай может повлиять на несколько решений. '
           'В последнем столбце показано число случаев хотя бы с одним изменённым решением. '
           'Срабатывания без выбора, например сама рана, в решения не входят. Прочерк означает отсутствие беды в пуле.','']
    for label,keys in [('Проклятия',CURSES),('Увечья и потери',LOSSES)]:
        parts.extend(['## '+label,'','| Беда | '+' | '.join(str(r['seed']) for r in rows)+' | Всего | С влиянием |',
                      '|---|'+'---:|'*(len(rows)+2)])
        for key in keys:
            cells=[]
            total=[0,0,0]
            for row in rows:
                count,choices,affected=(row[t].get(key,0) for t in ('cases','changes','changed_cases'))
                total=[a+b for a,b in zip(total,(count,choices,affected))]
                cells.append(f'{count} / {choices}' if key in row['pool']+row['loss_pool'] else '—')
            parts.append('| '+ALL[key].title+' | '+' | '.join(cells)+f' | {total[0]} / {total[1]} | {total[2]} |')
        parts.append('')
    parts.extend(['## Баланс','','| Зерно | Пик доли проклятых за месяц | Увечья | Наибольшая доля одного увечья | Убить | Пощадить | Плата | Суд |',
                  '|---|---:|---:|---:|---:|---:|---:|---:|'])
    for row in rows:
        _,n,p=row['population_peak']
        parts.append(f"| {row['seed']} | {n} из {p} ({n/p:.1%}) | {row['injuries']} | {row['largest']:.1%} | "+
                     ' | '.join(str(row['justice'].get(k,0)) for k in ('kill','spare','payment','court'))+' |')
    write(ROOT/'balance.md','\n'.join(parts)+'\n')
    missing=[k for k in ALL if not sum(r['changes'].get(k,0) for r in rows)]
    assert not missing,missing
    assert all(r['largest']<=.25 for r in rows)


if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        report(list(pool.map(census,SEEDS)))

