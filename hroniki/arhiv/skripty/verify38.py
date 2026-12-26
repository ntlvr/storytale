"""Сверка причин и последствий. Запуск из hroniki, без поиска и сборки книг."""
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys

import verify37
from verify35 import check
from engine.runtime import YEAR
from packs.fantasy.afflictions38 import PERIL_CURSES
from packs.fantasy.people27 import link


def inspect(w, operations):
    verify37.CACHE = Path('__pycache__/proof38')
    verify37.inspect(w, operations)
    log = w.log
    row = dict(seed=w.seed, crowns=0, turnip_sales=0, combat_choices=0,
               unexplained=0, child_terms=0, child_paid=0, fallback=0,
               stone=0, stone_letters=0, witness_letters=0, no_witness=0,
               bite=0, turnip_bites=0, stone_hex=0, sleep_hex=0,
               restrained=0, stock_meals=0)
    statues = set()
    for e in log[1:]:
        k, key, d = e.kind, e.why, e.delta
        if k == 'graft_choice' and key in ('hoard', 'basilisk'):
            row['combat_choices'] += 1
            if not (d.get('effect') and d.get('foe') and d.get('motive')
                    and d.get('reason') in e.refs and 0 < d['reason'] < e.id
                    and (d['failures'] or d['own'] <= d['opposition'])):
                row['unexplained'] += 1
        elif k == 'offer_price' and key == 'child_years':
            row['child_terms'] += 1
            assert d['debtor'] == d['fallback'] == e.b and d['person'] != e.b
            assert d['person'] and d['years'] == 10
            # Операция оплачивается сразу. За возвращённую молодость платят через год.
            request = log[link(e, 'wish')]
            assert d['due'] == e.day + (YEAR if request.why == 'youth' else 0)
        elif k == 'maim' and d.get('loss') == 'child_years' and 'aged' in d:
            row['child_paid'] += 1
            assert d['debtor'] == e.a
            if d['aged'] == e.a:
                row['fallback'] += 1
                assert d['fallback_reason'] in ('dead', 'beast')
                if d['fallback_reason'] == 'dead':
                    assert link(e, 'death_of_child')
        elif k == 'tin_crown':
            row['crowns'] += 1
        elif k == 'turnip':
            row['turnip_sales'] += 1
        elif k == 'peril' and key == 'stone':
            statues.add(e.b)
            row['stone'] += 1
        elif k == 'revive' and key == 'stone':
            statues.discard(e.a)
        elif k == 'send' and d['channel'] == 'letter':
            row['stone_letters'] += e.a in statues
            fact = log[d['fact']]
            if fact.kind == 'peril' and fact.why == 'stone':
                assert e.a != fact.b
                row['witness_letters'] += 1
        elif k in ('letter','news','doubt') and key == 'letter':
            row['stone_letters'] += e.a in statues
        elif k == 'undelivered_news' and key == 'no_witness':
            row['no_witness'] += 1
        elif k == 'hex' and (source := link(e,'cause')):
            fact = log[source]
            if fact.kind == 'peril' and fact.why in PERIL_CURSES:
                row[{'bite':'bite', 'stone':'stone_hex', 'sleep':'sleep_hex'}[fact.why]] += 1
                assert d['trouble'] in PERIL_CURSES[fact.why]
                row['turnip_bites'] += fact.why == 'bite' and d['trouble'] == 'turnips'
        elif k == 'harm_effect' and key == 'restrained':
            row['restrained'] += 1
            purchase = log[link(log[link(e,'response')],'cause')]
            assert purchase.a == e.a and purchase.delta['source'] == d['source']
        elif k == 'harm_choice' and key == 'feed' and 'remaining' in d:
            batch = log[link(log[link(e,'response')],'cause')]
            assert d['remaining'] >= 0 and link(e,'hunger')
            row['stock_meals'] += batch.day < e.day
    assert not any(row[i] for i in ('unexplained','crowns','turnip_sales','stone_letters')), row
    return row


def run(seed):
    identity, ops, counts = check(seed, 38, inspect)
    return dict(digest=identity[1], events=identity[2], operations=len(ops), **counts)


if __name__ == '__main__':
    seeds = [int(s) for s in sys.argv[1:] if s.isdecimal()] or verify37.SEEDS
    rows = []
    with ProcessPoolExecutor(4) as pool:
        for row in pool.map(run, seeds):
            rows.append(row)
            print(row['seed'], row['events'], flush=True)
    if seeds == verify37.SEEDS:
        out = Path('checks38')
        out.mkdir(exist_ok=True)
        with (out/'worlds.csv').open('w', newline='', encoding='utf8') as f:
            writer = csv.DictWriter(f, fieldnames=['seed']+[k for k in rows[0] if k != 'seed'],
                                    lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    print({k:sum(r[k] for r in rows) for k in rows[0] if k not in ('seed','digest')})
