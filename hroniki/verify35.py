"""Проверка операций и дальнейшей жизни без отбора миров. Python 3.12+."""
from concurrent.futures import ProcessPoolExecutor
import csv
from pathlib import Path
from collections import Counter
from packs.fantasy.courage21 import world
from packs.fantasy.grafts35 import MIN_RANK, chances, resolve
from packs.fantasy import anatomy, forms
from run import digest
from witness27 import inspect_world
from witness32 import observe


def check(seed, stage=35, inspect=None):
    w = world(seed, 100, stage)
    observe(w)
    w.run()
    row = {}
    details = inspect_world(w, row)
    assert not details['changes32']['errors'], details['changes32']['errors'][:3]
    anatomy.audit(w)
    forms.audit(w)
    rows = []
    for e in w.log[1:]:
        if e.kind != 'organ_graft':
            continue
        d, i = e.delta, e.a
        method, rank, outcome = d['surgeon'], d['rank'], d['outcome']
        assert rank >= MIN_RANK.get(method, 100)
        assert (method == 'devil') == (e.b == w.devil.id)
        assert resolve(chances(rank), d['roll']) == outcome
        after = w.log[e.id+1:]
        if method == 'devil':
            assert any(z.kind=='maim' and e.id in z.refs and z.delta['loss']==d['price'] for z in after)
        assert (i in w.grafts) == (outcome != 'death')
        assert (i in w.partial35) == (outcome == 'partial')
        assert (i in w.turned35) == (outcome == 'full')
        if outcome == 'full':
            x = w.p[i]
            assert x.beast == d['species'] and x.job is None and not x.order and not x.service
            assert not w.ruler(i) and i not in w.room33 and i not in w.captain
            assert x.alive == (i in w.dangers)
            for z in after:
                if z.kind in ('petition','verdict'):
                    assert i != z.c, (seed,i,z.id)
                if z.kind in ('work','serve','crown','profession','marry','apprenticeship','dubbing'):
                    assert z.a != i, (seed,i,z)
                if z.kind=='kill' and z.b==i:
                    assert z.delta['liability']=='monster'
        rows.append(dict(seed=seed, event=e.id, patient=i, doctor=e.b, surgeon=method,
            rank=rank, species=d['species'], roll=d['roll'], result=outcome,
            healed=sum(z.kind=='organ_heal' and z.a==i and e.id in z.refs for z in after),
            work=sum(z.kind=='work' and z.a==i for z in after),
            peril=sum(z.kind=='peril' and z.a==i for z in after),
            hunt=sum(z.kind=='kill' and z.b==i for z in after)))
    identity = seed, digest(w), len(w.log)-1
    if inspect:
        return identity, rows, inspect(w, rows)
    return identity, rows


if __name__ == '__main__':
    directory = Path('checks35')
    directory.mkdir(exist_ok=True)
    seeds = [*range(950001,950021), *range(861601,861621)]
    worlds, operations = [], []
    with ProcessPoolExecutor(4) as pool:
        for identity, rows in pool.map(check, seeds):
            print(identity[0], len(rows), flush=True)
            worlds.append(identity)
            operations.extend(rows)
    with (directory/'worlds.csv').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['seed','digest','events'])
        writer.writerows(worlds)
    with (directory/'operations.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(operations[0]))
        writer.writeheader()
        writer.writerows(operations)
    print(Counter(r['result'] for r in operations))
