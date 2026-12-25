"""Доля годовых продаж и непрерывные серии без выручки.

python tradecheck26.py  — 20 миров протокола. Вызов sales(w) для готового мира.
Кражи, разовые заказы и наём не входят в знаменатель. Пропуск года, смена
профессии или выручка прерывают серию. Неудачная годовая попытка не означает
отсутствие других доходов. Строка all считает человека один раз за мир.
"""
from collections import Counter, defaultdict
import json

from engine.runtime import YEAR


def sales(w):
    if w.stage != 26:
        raise ValueError('Нужен этап 26')
    totals = defaultdict(Counter)
    people = defaultdict(set)
    paid = defaultdict(set)
    unpaid = defaultdict(set)
    longest = defaultdict(Counter)
    previous, peak = {}, {}
    # Входящие в годовой лимит разовые продажи учитываются при проверке баланса.
    batches = Counter()
    for e in w.log[1:]:
        if e.kind == 'profession':
            previous.pop(e.a,None)
        d = e.delta
        if e.kind not in ('work','hire') or d.get('payer_kind') != 'market':
            continue
        year, job = e.day//YEAR+1, d['profession']
        lot = year,e.loc,job
        before = batches[lot]
        batches[lot] += d['batches']
        assert batches[lot] == d['sold'] and d['gain'] == d['rate']*d['batches']
        assert (d['gain'] == 0) == (before >= d['capacity'])
        if e.kind != 'work' or e.why != 'year':
            continue
        last, prior, run = previous.get(e.a,(0,'',0))
        assert year != last
        run = 0 if d['gain'] else (run+1 if prior==job and year==last+1 else 1)
        previous[e.a] = year,job,run
        for key in ('all',job):
            t = totals[key]
            t['attempts'] += 1
            t['success'] += int(bool(d['gain']))
            t['zero'] += int(not d['gain'])
            people[key].add(e.a)
            (paid if d['gain'] else unpaid)[key].add(e.a)
            if run > longest[key][e.a]:
                longest[key][e.a] = run
            if run > t['max_run']:
                t['max_run'] = run
                peak[key] = dict(seed=w.seed, person=e.a, start=year-run+1,
                                 finish=year, job=job, last_event=e.id)
            for n in (2,3,5,10):
                t[f'runs_{n}'] += int(run==n)
    rows = {}
    for k,t in totals.items():
        rows[k] = dict(t, people=len(people[k]), ever_zero=len(unpaid[k]),
                       never_paid=len(people[k]-paid[k]), peak=peak.get(k),
                       max_run=t['max_run'], worlds_zero=int(t['zero']>0))
        for n in (2,3,5,10):
            rows[k][f'people_{n}'] = sum(v>=n for v in longest[k].values())
            rows[k][f'worlds_{n}'] = int(t['max_run']>=n)
    return rows


def aggregate(worlds):
    total, peak = defaultdict(Counter), {}
    for rows in worlds:
        for k,row in rows.items():
            t = total[k]
            if row['max_run'] > t['max_run']:
                t['max_run'],peak[k] = row['max_run'],row['peak']
            t.update({a:b for a,b in row.items() if a not in ('max_run','peak')})
    return {k:dict(t,max_run=t['max_run'],peak=peak.get(k),
                   success_pct=round(100*t['success']/t['attempts'],2))
            for k,t in sorted(total.items())}


if __name__ == '__main__':
    from packs.fantasy.courage21 import world
    print(json.dumps(aggregate(sales(world(s,years=100,stage=26).run())
                               for s in range(861601,861621)),indent=2))
