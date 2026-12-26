"""Read-only editorial ranking. The package supplies motifs and visible evidence."""
from collections import Counter
from random import Random

WEIGHTS = dict(coherence=18, conflict=8, cost=10, reversal=10, ending=10,
               relations=5, originality=7, genre=15, irony=10, focus=7)


def rank(candidates, weights=None):
    weights = {**WEIGHTS, **(weights or {})}
    frequency = Counter(r['motif'] for r in candidates)
    for r in candidates:
        r['features']['originality'] = frequency[r['motif']]**-.4
        r['scores'] = {k:round(w*r['features'][k],3) for k,w in weights.items()}
        r['score'] = round(sum(r['scores'].values()),3)
    return sorted(candidates,key=lambda r:(-r['score'],r['anchor'],r['variant']))


def shortlist(rows, used_motifs=(), used_themes=None):
    """Hard exclusions apply equally to the winners and random controls."""
    used=set(used_motifs)
    themes=Counter(used_themes or {})
    heroes,seen=set(),set()
    result=[]
    pool=[r for r in rows if r['motif'] not in used]
    while pool:
        winner=max(pool,key=lambda r:r['score']-min(24,8*themes[r['theme']]))
        theme=winner['theme']
        result.append(dict(winner,repeat_penalty=min(24,8*themes[theme])))
        themes[theme]+=1
        used.add(winner['motif'])
        heroes.add(winner['hero_name'])
        seen.update(winner['plot'])
        pool=[r for r in pool if r['hero_name'] not in heroes and r['motif'] not in used
              and not seen.intersection(r['plot'])]
    return result


def edition(batches):
    """Reserve rare motifs for worlds with fewer choices. No hand-picked seeds."""
    picked={}
    used=set()
    themes=Counter()
    for seed,rows in sorted(batches,key=lambda b:len({r['motif'] for r in b[1]})):
        pool=shortlist(rows,used,themes)
        if len(pool)<10:
            raise ValueError(f'{seed}: only {len(pool)} distinct stories')
        rng=Random(f'PV-15/{seed}')
        slots=list(range(7))+rng.sample(range(7,len(pool)),3)
        rng.shuffle(slots)
        picked[seed]=[(i+1,pool[i]) for i in slots]
        used.update(pool[i]['motif'] for i in slots)
        themes.update(pool[i]['theme'] for i in slots)
    return picked
