"""Длинная проверка. Считаем все миры подряд, даже без ковки."""
from collections import Counter
from statistics import median
import beast_report
from road_report import summary
from news_report import information
import json
from chapters import world_type
from craft_run import TradeReader, inspect, search, audit, measures, OUT


def run_seed(seed):
    w=world_type(7)(seed).run()
    r=TradeReader(w)
    inspect(w,r)
    audit(w,search(w,r))
    m=measures(w)
    assert m['preserved']==m['forged']
    (OUT/f'market-sample-{seed}.json').write_text(json.dumps(m,indent=2),encoding='utf-8')
    sales=list(e.delta['price'] for e in w.log[1:] if e.kind=='sale' and e.why=='arm')
    row=dict(seed=seed,travel=summary(w),information=information(w),beasts=beast_report.stats(w),**m)
    print(seed,m['forged'],m['cached'],m['found'],flush=True)
    return row,sales


def main():
    import argparse
    from engine.batch import run_worlds
    parser=argparse.ArgumentParser()
    parser.add_argument('--jobs',type=int,default=3)
    args=parser.parse_args()
    OUT.mkdir(exist_ok=True)
    samples=run_worlds(run_seed,(*range(1,14),314159),jobs=args.jobs)
    report=[r for r,_ in samples]
    sales=[price for _,prices in samples for price in prices]
    print('forged',sum(m['forged'] for m in report),'histogram',Counter(m['forged'] for m in report))
    if sales:
        print('prices',min(sales),median(sales),max(sales))
    print('top20',median(m['top20'] for m in report))
    print('rulers',sum(m['comparisons'] for m in report),'below',sum(m['below'] for m in report))
    assert all(m['below']==0 for m in report)
    assert .73<=median(m['top20'] for m in report)<=.85
    print('cached',sum(m['cached'] for m in report),'found',sum(m['found'] for m in report))
    (OUT/'market_check.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
