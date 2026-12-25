"""Read-only, genre-independent search over a completed journal."""
from collections import Counter, defaultdict
from random import Random
from math import log2

WEIGHTS = dict(coherence=25, conflict=15, cost=15, reversal=15, ending=15,
               originality=10, relations=5)


class Index:
    def __init__(self, log, allowed):
        self.log = log
        self.allowed = allowed
        self.kind = defaultdict(list)
        self.after = defaultdict(list)
        for event in log[1:]:
            self.kind[event.kind].append(event)
            for n, label in event.refs.items():
                if label in allowed and 0 < n < event.id:
                    self.after[n].append(event)

    def before(self, event, *labels):
        if event:
            return next((self.log[i] for i, label in event.refs.items()
                         if label in labels and 0 < i < event.id), None)

    def children(self, event, *kinds, edge=None):
        if event:
            for e in self.after.get(event.id, ()):
                if e.kind in kinds and (not edge or e.refs[event.id] == edge):
                    yield e

    def child(self, event, *kinds, edge=None):
        return next(self.children(event, *kinds, edge=edge), None)

    def evidence(self, selected, extra, verified=()):
        # Only explicit, semantically whitelisted paths. Never infer causality
        # from actors, names, locations, adjacency, or object identity.
        ids = set(selected) | set(extra)
        graph = defaultdict(set)
        edges = []
        for i in sorted(ids):
            for j, label in self.log[i].refs.items():
                if j in ids and 0 < j < i and (label in self.allowed or (j,i,label) in verified):
                    graph[i].add(j)
                    graph[j].add(i)
                    edges.append((j, i, label))
        # A disconnected explanation can never be rescued by its score.
        seen = set()
        todo = [min(selected)]
        while todo:
            n = todo.pop()
            if n not in seen:
                seen.add(n)
                todo.extend(graph[n] - seen)
        return edges if ids <= seen else []


class Search:
    def __init__(self, index, enabled):
        self.index = index
        self.enabled = set(enabled)
        self.candidates = []
        self.rejected = Counter()

    def submit(self, node, anchor, cards, *, opening, ending, proof=(), features,
               variant='', people=(), relations=(), mentions=None, verified=()):
        if node not in self.enabled:
            return
        ids = sorted(cards)
        def reject(reason):
            self.rejected[node, reason] += 1
        if not 3 <= len(ids) <= 12 or len(set(people)) > 4:
            return reject('size')
        if (not opening or not ending or opening.id != ids[0] or ending.id != ids[-1]
                or anchor.id not in cards or not opening.id <= anchor.id <= ending.id):
            return reject('incomplete')
        if any(not cards[i] for i in ids) or len(set(cards.values())) != len(ids):
            return reject('unclear')
        edges = self.index.evidence(ids, [e.id for e in proof if e], verified)
        if not edges:
            return reject('disconnected')
        log = self.index.log
        kinds = [log[n].kind for n in ids]
        self.candidates.append(dict(node=node, anchor=anchor.id, variant=variant,
            cards=[dict(id=i, year=log[i].day//360+1, text=cards[i],
                        mentions=(mentions or {}).get(i,[])) for i in ids],
            people=sorted(set(people)), relations=list(relations), edges=edges,
            pattern=kinds, features=features))

    def weave(self, names):
        """Join two independently proven incidents when the first outcome
        actually leads to the next decision. No pairwise scan of the journal."""
        by_end = defaultdict(list)
        rows = list(self.candidates)
        for row in rows:
            by_end[row['cards'][-1]['id']].append(row)
        for tail in rows:
            before = defaultdict(set)
            for a,b,_ in tail['edges']:
                before[b].add(a)
            todo, ancestors = [tail['anchor']], set()
            while todo:
                n=todo.pop()
                if n not in ancestors:
                    ancestors.add(n)
                    todo.extend(before[n])
            for point in sorted(ancestors-{tail['anchor']}):
                for head in by_end.get(point,()):
                    if head['anchor']==tail['anchor']:
                        continue
                    # A second, independent introduction spliced into the
                    # first one makes the opening unintelligible.
                    start={c['id'] for c in head['cards']}
                    if any(c['id']<point and c['id'] not in start for c in tail['cards']):
                        continue
                    people=sorted(set(head['people']+tail['people']))
                    if len(people)>4 or len(set(names[i] for i in people))!=len(people):
                        continue
                    cards={c['id']:c for c in tail['cards']}
                    cards.update({c['id']:c for c in head['cards']})
                    selected=[cards[i] for i in sorted(cards)]
                    if not 8<=len(cards)<=12 or len({c['text'] for c in selected})!=len(cards):
                        continue
                    # An extra episode must explain at least two more facts.
                    if len(cards)<max(len(head['cards']),len(tail['cards']))+2:
                        continue
                    features={k:max(v,tail['features'][k]) for k,v in head['features'].items()}
                    features['ending']=tail['features']['ending']
                    features['reversal']=1
                    combined=dict(head,people=people,cards=selected,features=features,
                        continuation=dict(node=tail['node'],anchor=tail['anchor'],via=point),
                        edges=sorted(set(head['edges']+tail['edges'])),
                        relations=head['relations']+tail['relations'],
                        pattern=[self.index.log[i].kind for i in sorted(cards)])
                    self.candidates.append(combined)

    def rank(self, weights=None):
        weights = {**WEIGHTS, **(weights or {})}
        # Repeated attempts at the same incident and duplicate discoveries.
        unique = {}
        for row in self.candidates:
            ids = tuple(c['id'] for c in row['cards'])
            key = (row['node'], row['anchor'])
            if key not in unique or len(ids) > len(unique[key]['cards']):
                unique[key] = row
        pool = list(unique.values())
        self.admitted = len(pool)
        self.by_node = Counter(row['node'] for row in pool)
        frequency = Counter(tuple(r['pattern']) for r in pool)
        for r in pool:
            count = frequency[tuple(r['pattern'])]
            distinct = len({x for e in r['edges'] for x in e[:2]})
            f = dict(r['features'])
            f['coherence'] = min(1, len(r['cards']) / distinct)
            f['originality'] = 1/(1+log2(count))
            r['scores'] = {k:round(weights[k]*f[k], 3) for k in WEIGHTS}
            r['raw'] = round(sum(r['scores'].values()), 3)
            r['penalties'] = dict(overlap=0, repetition=0)
        # Greedy marginal ranking. Suppress re-tellings of one event, penalise
        # similar structures even if every name changed.
        result, seen, patterns = [], set(), Counter()
        variants, nodes = Counter(), Counter()
        while pool:
            row = max(pool, key=lambda r:(r['score'] if 'score' in r else r['raw'], -r['anchor'],r['node']))
            pool.remove(row)
            row.setdefault('score',row['raw'])
            result.append(row)
            seen.update(c['id'] for c in row['cards'])
            patterns[tuple(row['pattern'])] += 1
            variants[row['node'],row['variant']] += 1
            nodes[row['node']] += 1
            remaining = []
            for r in pool:
                ids = {c['id'] for c in r['cards']}
                common = len(ids & seen)
                if common >= len(ids)*.6 or r['anchor'] in seen or row['anchor'] in ids:
                    self.rejected[r['node'],'overlap'] += 1
                    continue
                penalty = dict(overlap=common*9,
                               repetition=min(18, 6*nodes[r['node']]) +
                                          min(18, 12*variants[r['node'],r['variant']]) +
                                          min(20, 15*patterns[tuple(r['pattern'])]))
                r['penalties'] = penalty
                r['score'] = max(0,round(r['raw'] - sum(penalty.values()), 3))
                remaining.append(r)
            pool = remaining
        return result


def blind(rows, seed):
    """Uniform sample without replacement outside the seven winners."""
    if len(rows) < 10:
        raise ValueError('Less than ten eligible stories')
    rng = Random(f'PV-14/{seed}')
    slots = list(range(7)) + rng.sample(range(7,len(rows)), 3)
    rng.shuffle(slots)
    return slots
