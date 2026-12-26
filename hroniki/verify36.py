"""Пересадки, дороги, условия и оплата. Те же сорок миров, что в verify35."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
from pathlib import Path

from engine.runtime import YEAR
from packs.fantasy.people27 import link
from verify35 import check


def inspect(w, rows):
    trips, offers = [], []
    events = w.log
    arrivals = {}
    for row in rows:
        e = events[row['event']]
        arrival = link(e, 'arrival')
        choice = events[link(e, 'consent')]
        terms = link(choice, 'terms')
        row.update(arrival=arrival, price=e.delta['price'], terms=terms)
        assert e.day - events[w.organs[e.delta['organ']].origin].day < YEAR
        if arrival:
            a = events[arrival]
            assert a.kind=='arrive' and a.why=='seek_master' and a.a==e.a
            assert a.loc==e.loc and a.day==e.day and e.b==events[a.delta['journey']].b
            assert arrival not in arrivals and not terms
            arrivals[arrival] = e.id
        if row['surgeon']=='devil':
            assert terms and choice.delta['price']==row['price'] and not arrival
        else:
            assert not terms and not row['price']
    ends = {e.delta['journey']:e for e in events[1:] if e.kind in ('miss','arrive') and e.why=='seek_master'}
    for e in events[1:]:
        if e.kind=='depart' and e.why=='seek_master':
            end = ends.get(e.id)
            assert e.loc!=e.delta['dest'] and link(e,'consent') and link(e,'organ')
            result = arrivals.get(end.id,0) if end else 0
            reason = (end.delta.get('graft_miss') or end.delta['reason']) if end else 'pending'
            assert bool(result)!=bool(reason)
            trips.append(dict(seed=w.seed,start=e.id,patient=e.a,doctor=e.b,origin=e.loc,
                dest=e.delta['dest'],days=end.day-e.day if end else '',paid=e.delta['paid'],
                end=end.id if end else 0,operation=result,miss=reason))
        if e.kind=='graft_choice' and e.delta['surgeon']=='devil':
            terms=events[link(e,'terms')]
            ask=events[link(terms,'wish')]
            assert terms.kind=='offer_price' and terms.why==e.delta['price'] and terms.delta['due']==e.day
            assert ask.kind=='ask_desire' and ask.a==terms.b==e.a and ask.id<terms.id<e.id
            assert link(ask,'organ')==link(e,'organ')
            matches=[r for r in rows if r['terms']==terms.id]
            assert len(matches)==int(e.delta['accept'])
            payment=0
            if matches:
                n=matches[0]['event']
                loss,=[z for z in events[n+1:] if z.kind=='maim' and n in z.refs and z.a==e.a]
                assert loss.delta['loss']==terms.why and loss.day==e.day
                assert loss.delta['person']==terms.delta['person']
                payment=loss.id
            offers.append(dict(seed=w.seed,decision=e.id,patient=e.a,wish=ask.why,
                trade=ask.delta['trade'],urgency=ask.delta['urgency'],remaining=ask.delta['remaining'],
                price=terms.why,person=terms.delta['person'],payment=payment))
    assert sum(bool(t['operation']) for t in trips)==len(arrivals)
    return trips,offers


def run(seed):
    return check(seed,36,inspect)


if __name__=='__main__':
    folder=Path('checks36')
    folder.mkdir(exist_ok=True)
    worlds,operations,trips,offers=[],[],[],[]
    seeds=[*range(950001,950021), *range(861601,861621)]
    with ProcessPoolExecutor(4) as pool:
        for identity,rows,(roads,terms) in pool.map(run,seeds):
            print(identity[0],len(rows),len(roads),len(terms),flush=True)
            worlds.append(dict(zip(('seed','digest','events'),identity)))
            operations.extend(rows)
            trips.extend(roads)
            offers.extend(terms)
    for name,table in [('worlds',worlds),('operations',operations),('trips',trips),('offers',offers)]:
        with (folder/(name+'.csv')).open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(table[0]))
            writer.writeheader()
            writer.writerows(table)
    for key in ['surgeon','price','result']:
        print(Counter(r[key] for r in operations))
    print(Counter(t['miss'] for t in trips))
