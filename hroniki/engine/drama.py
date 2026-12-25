"""Read-only evidence and ranking. No event taxonomy or prose in the core."""
from collections import Counter, defaultdict
from random import Random

ROLES=('goal','obstacle','choice','cost','turn','ending','epilogue','magic')
WEIGHTS=dict(convergence=20,opposition=18,consequence=21,decision=13,focus=10,
             explanation=10,rarity=8)


def evidence(log,d,allowed,modifiers=()):
    """Check the *actual* DAG, including specific relations verified by a pack.
    A shared protagonist, date or identifier never supplies a missing edge.
    """
    cards=[e.id for e,_ in d['cards']]
    if len(cards)!=len(set(cards)) or not 5<=len(cards)<=12:
        return 'size'
    if any(not t.strip() for e,t in d['cards']):
        return 'empty'
    points={k:d[k].id for k in ROLES}
    last=points['epilogue']
    if last!=max(cards) or points['ending']>=last or points['ending'] not in cards or last not in cards:
        return 'ending'
    if points['choice']>=last or points['goal']>=last or points['obstacle']>=last:
        return 'stakes'
    if len({points[k] for k in ('goal','obstacle','choice','turn','cost')})<3:
        return 'collapsed'
    if points['obstacle']==points['choice'] or points['turn']==points['goal']:
        return 'no_conflict'
    facts={e.id:e for e in [e for e,_ in d['cards']]+list(d.get('proof',[])) if e}
    if not set(points.values())<=facts.keys() or any(i>last or i<=0 or log[i]!=e for i,e in facts.items()):
        return 'unproven'
    incoming=defaultdict(set)
    primary=defaultdict(set)
    adjacent=defaultdict(set)
    edges={}
    for b,e in facts.items():
        for a,label in e.refs.items():
            if a in facts and a<b and label in allowed:
                edges[a,b]=label
    for src,dst,label in d.get('links',[]):
        a,b=src.id,dst.id
        if not a<b or a not in facts or b not in facts or not label:
            return 'invalid_link'
        edges.setdefault((a,b),'verified/'+label)
    for a,b in edges:
        adjacent[a].add(b)
        adjacent[b].add(a)
        incoming[b].add(a)
        if edges[a,b] not in modifiers:
            primary[b].add(a)
    def visit(start,graph):
        todo=[start]
        seen=set()
        while todo:
            n=todo.pop()
            if n not in seen:
                seen.add(n)
                todo.extend(graph[n]-seen)
        return seen
    if not facts.keys()<=visit(last,adjacent):
        return 'disconnected'
    causes=visit(last,incoming)-{last}
    # A handicap can affect the odds in any later fight. That alone
    # cannot turn two adventures into the same story.
    chain=visit(last,primary)-{last}
    if not causes.intersection(cards) or not chain.intersection(points[k] for k in ('goal','choice','turn','cost')):
        return 'biography'
    if not chain.intersection(sorted(cards)[:2]):
        return 'loose_opening'
    # The closing card needs a connection to something *before* the last
    # confrontation. A fresh incident following an unrelated victory cannot pass.
    earlier=causes|visit(points['ending'],incoming)
    if not any(i<points['ending'] for i in earlier.intersection(cards)):
        return 'no_return'
    if any(not adjacent[i] for i in cards):
        return 'orphan'
    # No extra leaves in the proof tree: only keep bridges and role evidence.
    keep=set(cards)|set(points.values())
    for i in sorted(facts,reverse=True):
        if i not in keep and len(adjacent[i])==1:
            n=next(iter(adjacent[i]))
            adjacent[n].discard(i)
            edges.pop((min(n,i),max(n,i)),None)
    return dict(roles=points,edges=[(a,b,v) for (a,b),v in sorted(edges.items())],
                closing=[last],plot=sorted(cards),anchor=points['turn'])


def rank(rows,weights=None):
    weights=WEIGHTS|dict(weights or {})
    freq=Counter(r['motif'] for r in rows)
    for row in rows:
        p=row['roles']
        cards=row['cards']
        visible=set(row['plot'])
        incoming=defaultdict(set)
        for a,b,_ in row['edges']:
            incoming[b].add(a)
        # Count independent visible branches meeting in a fact. Do not
        # reward shortcuts (a vow cited again alongside its consequences).
        ancestors=defaultdict(set)
        joins=0
        for b in sorted(incoming):
            legs=set(incoming[b])
            for a in incoming[b]:
                ancestors[b].update({a}|ancestors[a])
                legs-=ancestors[a]
            if len(legs)>=2 and sum(bool(({a}|ancestors[a])&visible) for a in legs)>=2:
                joins+=1
        final=ancestors[p['epilogue']]
        causal_roles={p[k] for k in ('cost','choice','turn','obstacle','goal')}
        touches=sum(any(i==row['hero'] for _,_,i in c['mentions']) for c in cards)
        m=row['measurements']
        values=dict(convergence=min(1,joins/2),
            opposition=min(1,m['opposition']/2),
            consequence=min(1,len(final&causal_roles)/3)*.55+.45*m['return'],
            decision=min(1,m['actions']/2),
            focus=min(1,1.5*touches/len(cards)),
            explanation=len(set(p.values())&visible)/len(set(p.values())),
            rarity=freq[row['motif']]**-.35)
        row['features']=values
        row['scores']={k:round(weights[k]*v,3) for k,v in values.items()}
        row['score']=round(sum(row['scores'].values()),3)
    return sorted(rows,key=lambda r:(-r['score'],r['anchor'],r['plot']))


def shelf(batches,limit=10,theme_limit=3):
    """At most one version of a collision across the entire edition."""
    candidates=[(seed,i,r) for seed,rows in batches for i,r in enumerate(rows,1)]
    motifs=set()
    resolutions=set()
    names=defaultdict(set)
    events=defaultdict(set)
    result={s:[] for s,_ in batches}
    themes=Counter()
    while candidates:
        def value(t):
            s,_,r=t
            return r['score']-themes[r['theme']]*8-len(result[s])*1.5
        seed,index,r=max(candidates,key=value)
        result[seed].append((index,r))
        motifs.add(r['motif'])
        resolutions.add((r['theme'],r['resolution']))
        themes[r['theme']]+=1
        names[seed].add(r['hero_name'])
        events[seed].update(r['plot'])
        candidates=[(s,k,v) for s,k,v in candidates if len(result[s])<limit and
                    themes[v['theme']]<theme_limit and (v['theme'],v['resolution']) not in resolutions and
                    v['motif'] not in motifs and v['hero_name'] not in names[s] and
                    not events[s].intersection(v['plot'])]
    last_seen={}
    position=0
    for s,rows in result.items():
        Random(f'PV-16/{s}').shuffle(rows)
        ordered=[]
        while rows:
            remaining=Counter(r['theme'] for _,r in rows)
            def spacing(pair):
                theme=pair[1]['theme']
                since=last_seen.get(theme,-2)
                return (since==position-1,-remaining[theme],since)
            item=min(rows,key=spacing)
            rows.remove(item)
            ordered.append(item)
            last_seen[item[1]['theme']]=position
            position+=1
        result[s]=ordered
    return result

