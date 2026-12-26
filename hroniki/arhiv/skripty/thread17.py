"""Read-only traversal. Neither prose, actor positions nor event kinds define an edge."""
from collections import defaultdict, deque

# A training session, a payment or co-location does not make two stories one.
LINKS = frozenset("""cause motive contest result blow support sacrifice decision evidence
    dead report retry freedom heard change trigger proof body injury hostile cell
    identity binding source petition opposition vow spirit curse burden previous
    bond promise battle rescue pact origin strike release consequence response price""".split())


class Thread:
    def __init__(self, log):
        self.log = log
        self.after = defaultdict(list)
        for e in log[1:]:
            for i, label in e.refs.items():
                if label in LINKS and 0 < i < e.id:
                    self.after[i].append(e.id)

    def context(self, links):
        """Register only explicit, independently verified relationship records.
        Never use these links to explain a choice or a result."""
        self.context_edges=defaultdict(list)
        for a,b,role in links:
            if not 0<a<b<len(self.log):
                raise ValueError((a,b,role))
            self.context_edges[a].append((b,role))
            self.context_edges[b].append((a,role))
        return self

    def neighbors(self, i):
        e = self.log[i]
        for n, label in e.refs.items():
            if label in LINKS and 0 < n < i:
                yield n, label
        for n in self.after.get(i, ()):
            yield n, self.log[n].refs[i]

    def collect(self, *seeds, radius=20):
        """Breadth first in both directions. Keep the actual path, including
        hidden steps. Weak joins are expensive, never join by a shared name."""
        seen = dict.fromkeys(seeds, 0)
        cost = dict.fromkeys(seeds, 0)
        todo = deque(seeds)
        while todo:
            i = todo.popleft()
            e = self.log[i]
            for n, label in self.neighbors(i):
                step = 1
                if label in ('previous','source','bond','vow','origin','report','identity'):
                    step += 1 if label in ('origin','identity') else 5
                if label in ('previous','source','bond','vow','report','origin'):
                    parent = min(i,n)
                    if len(self.after[parent]) > 12:
                        step += 6
                if label in ('previous','origin','source','bond','vow','report','contest','support','motive','cause'):
                    other = self.log[n]
                    if not ({e.a,e.b,e.c} & {other.a,other.b,other.c} - {0}):
                        step += 5
                d = cost[i] + step
                if d <= radius and d < cost.get(n, radius+1):
                    seen[n], cost[n] = i, d
                    todo.append(n)
        return seen

    def path(self, parents, i):
        while i:
            yield i
            i = parents[i]

    def children(self, e, *labels):
        for n in self.after.get(e.id, ()):
            dest = self.log[n]
            if not labels or dest.refs[e.id] in labels:
                yield dest

    def before(self, e, *labels):
        if e:
            return next((self.log[i] for i,k in e.refs.items() if k in labels), None)


    def strands(self, anchor, value, *, radius=9, limit=12):
        """Generic bidirectional expansion from one event. Yield coherent paths,
        not the union of every branch reachable in the world. Zero-value nodes
        are still usable as bridges. No prescribed starting/closing event types.
        """
        region = self.collect(anchor, radius=radius)
        def walk(direction):
            best = {anchor: (value(self.log[anchor]), (anchor,))}
            for n in sorted(region, reverse=direction<0):
                if n not in best:
                    continue
                score, path = best[n]
                for m,label in self.neighbors(n):
                    if m not in region or (m-n)*direction<=0:
                        continue
                    if len(path)>=radius+1:
                        continue
                    bonus = value(self.log[m])
                    penalty = 2 if label in ('previous','source','vow','report','bond') else 1
                    candidate=(score+bonus-penalty,path+(m,))
                    if candidate>best.get(m,(-1000,())):
                        best[m]=candidate
            return sorted((t for i,t in best.items() if value(self.log[i])>0),reverse=True)[:limit]
        branches=[]
        for _,left in walk(-1):
            for _,right in walk(1):
                path=left[::-1]+right[1:]
                visible=[i for i in path if value(self.log[i])>0]
                kinds={self.log[i].kind for i in visible}
                if len(visible)>limit:
                    continue
                score=(len(kinds),sum(value(self.log[i]) for i in visible),-len(path))
                branches.append((score,path))
        for _,path in sorted(branches,reverse=True):
            yield path


    def clusters(self, anchor, *, radius=20, names=4):
        """Localise a large graph around repeated interactions. Candidates are
        casts implied by two adjacent events, never by global co-occurrence.
        Return one representative for repeating actions, plus their bridges.
        """
        context=getattr(self,'context_edges',{})
        seeds=[anchor]+[i for i,_ in context.get(anchor,())]
        parents=self.collect(*seeds,radius=radius)
        for i in tuple(parents):
            for j,_ in context.get(i,()):
                parents.setdefault(j,i)
        def actors(i):
            e=self.log[i]
            return frozenset((e.a,e.b,e.c))-{0}
        parts={i:actors(i) for i in parents}
        roots=parts[anchor]
        groups=set()
        for i,a in parts.items():
            if len(a)<2:
                continue
            for j,tag in self.log[i].refs.items():
                if j not in parts or tag not in LINKS or len(a & parts[j])<2:
                    continue
                group=a|parts[j]
                if 2<=len(group)<=names and roots & group:
                    groups.add(group)
        from itertools import combinations
        by_pair=defaultdict(list)
        for i,a in parts.items():
            for pair in combinations(sorted(a),2):
                by_pair[pair].append(i)
        for group in sorted(groups,key=lambda x:tuple(sorted(x))):
            # Only travel through participants of this strand. Do not pass
            # through an unrelated duel or the global network of rumours.
            meetings=set()
            for pair in combinations(sorted(group),2):
                meetings.update(by_pair[pair])
            if len(meetings)<3:
                continue
            queue=deque([anchor])
            back={anchor:0}
            depth={anchor:0}
            while queue:
                i=queue.popleft()
                for j,label in (*self.neighbors(i),*context.get(i,())):
                    if j in back or j not in parts or not parts[j]&group:
                        continue
                    if depth[i]>=radius or not (parts[i]&parts[j]&group):
                        continue
                    if label in ('previous','bond','report','source') and min(i,j) not in meetings:
                        continue
                    back[j]=i
                    depth[j]=depth[i]+1
                    queue.append(j)
            meetings &= back.keys()
            if len(meetings)<3 or set().union(*(parts[i]&group for i in meetings))!=group:
                continue
            selected={anchor}
            unique=set()
            for i in sorted(meetings):
                e=self.log[i]
                kind=(e.kind,e.why,parts[i]&group)
                if kind not in unique:
                    unique.add(kind)
                    selected.update(self.path(back,i))
            # Include changes of state linked to a selected cause as well as
            # parent causes. Do not require their actor to have a second role.
            for i in list(selected):
                for j,label in (*self.neighbors(i),*context.get(i,())):
                    if j in back and (j<i or label in ('change','trigger','proof','sacrifice')):
                        selected.add(j)
            # Include indispensable provenance even if the last expansion
            # found only the result, and the cause involved a fifth person.
            stack=list(selected)
            while stack:
                i=stack.pop()
                for j,tag in self.log[i].refs.items():
                    if 0<j<i and j not in selected and tag in ('dead','blow','change','trigger','binding'):
                        selected.add(j)
                        stack.append(j)
            yield group,sorted(selected)

