"""Разбор объявлений войны по журналу и наблюдению за набором.

Для исходной версии использовать чистую копию 1e9241c с отдельным hroniki.
Из каталога, где лежит этот скрипт, выполнить в новом процессе

python3 wars_audit26.py --engine /path/to/base/hroniki --out before.json

Без --engine используется соседний движок. Наблюдатель старых миров только
запоминает отказы уже выполненного muster. Исходный движок менять не нужно.
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path


def observe(w):
    failures = defaultdict(list)
    original = w.muster

    def monitor(group, cause, request=0):
        result = original(group, cause, request)
        if not result and cause and w.log[cause].kind == 'war':
            lands = [p for p in w.provinces.values() if p.realm == group.id and not p.master]
            failures[cause].append((group.id, group.ruler, len(lands),
                                    sum(p.people for p in lands), request))
        return result

    w.muster = monitor
    try:
        w.run()
    finally:
        del w.muster
    return w, failures


def audit(w, failures):
    """Считаем войны, а не годы. Если не смогли обе стороны, берём первый отказ."""
    failed = {int(k): v for k, v in failures.items()}
    wars = {e.id: e for e in w.log[1:] if e.kind == 'war'}
    causes = {n: e.id for e in w.log[1:] if e.kind == 'field_battle'
              for n, tag in e.refs.items() if tag == 'cause' and n in wars}
    assert causes == w.campaigns
    missing = wars.keys() - causes.keys()
    out = Counter(wars=len(wars), with_battle=len(causes), no_battle=len(missing),
                  no_battle_failed=len(missing & failed.keys()),
                  fought_after_failure=len(causes.keys() & failed.keys()))
    # Набеги меняли владельца провинции для целей сбора только с этапа 26.
    realm, last, defense, fields = {}, {}, {}, defaultdict(set)
    crowns = defaultdict(list)
    for e in w.log[1:]:
        d = e.delta
        if e.kind == 'census':
            realm[e.loc] = d['realm']
        elif e.kind == 'annex' or e.kind == 'conquer' and w.stage == 26:
            loc = d.get('site', e.loc)
            if realm[loc] != d['realm']:
                realm[loc], last[loc] = d['realm'], e.kind
        elif e.kind == 'crown':
            crowns[d['realm']].append((e.id, e.day, e.a))
        elif e.kind == 'proclaim' and e.why == 'war' and d['fact'] in missing:
            if d['clan'] != wars[d['fact']].delta['realm']:
                defense[d['fact']] = d['clan']
        elif e.kind == 'returns' and not d['master']:
            # Ежегодный срез до выходов в поле.
            fields[e.day, d['realm']].add(e.loc)
        elif e.kind == 'war' and e.id in missing and e.id in failed:
            attempts = failed[e.id]
            side, ruler, count, people, request = attempts[0]
            out['attacker_first' if side == d['realm'] else 'defender_first'] += 1
            out['both_failed'] += len({entry[0] for entry in attempts}) > 1
            seat = w.g[side].seat
            if realm[seat] != side:
                out['lost_seat'] += 1
                out['lost_to_' + last[seat]] += 1
            else:
                out['held_seat'] += 1
            if not ruler:
                out['no_ruler'] += 1
            elif people < 400:
                out['under_400'] += 1
            elif not request and int(people * .185) < 140:
                out['cannot_reach_140'] += 1
            else:
                out['draw_under_140'] += 1
    for n in missing - failed.keys():
        # У обеих армий есть люди. Проверяем, оставалась ли цель у защитника.
        war = wars[n]
        side = defense[n]
        stop = min(w.day + 1, war.day + ((war.delta['term']+3)//4)*360)
        days = range(war.day + (90-war.day)%360, stop, 360)
        sites = [fields[t, side] for t in days]
        def sovereign(realm, default, day):
            return next((who for n, when, who in reversed(crowns[realm])
                         if n > war.id and when <= day), default)
        if sites and all(sovereign(war.delta['realm'], war.a, t) == sovereign(side, war.b, t)
                         for t in days):
            out['shared_ruler'] += 1
        elif sites and all(x == {w.g[side].seat} for x in sites):
            out['only_seat'] += 1
        elif sites and all(not (x - {w.g[side].seat}) for x in sites):
            out['no_field'] += 1
        else:
            out['other'] += 1
    return dict(out)


def measure(args):
    stage, seed, engine = args
    sys.path.insert(0, str(engine))
    from packs.fantasy.courage21 import world
    w, failures = observe(world(seed, 100, stage))
    return dict(seed=seed, stage=stage, **audit(w, failures))


def summary(rows, stage, count):
    totals = Counter()
    for row in [r for r in rows if r['stage'] == stage][:count]:
        totals.update({k: v for k, v in row.items() if k not in ('seed','stage')})
    return dict(totals)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--engine', type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument('--workers', type=int, default=3)
    parser.add_argument('--out', type=Path, default=Path('wars.json'))
    opts = parser.parse_args()
    tasks = [(s, seed, opts.engine.resolve())
             for seed in range(861601, 861621) for s in (23, 26)]
    with ProcessPoolExecutor(opts.workers, max_tasks_per_child=1) as pool:
        rows = list(pool.map(measure, tasks))
    for count in (8, 20):
        for stage in (23, 26):
            print(stage, count, summary(rows, stage, count))
    opts.out.write_text(json.dumps(rows, indent=2)+'\n', encoding='utf-8')
