"""Чтение законченного журнала. Фигуры ничего не знают о словаре,
фамилиях и номерах мест. Свидетельство — ориентированный путь в журнале.
Считаем судьбой интервал цели, при публикации берём одного человека раз.
"""
from collections import Counter, deque
from dataclasses import dataclass
from math import log2


@dataclass
class Candidate:
    goal: object
    figure: str
    path: list
    core: list
    optional: list
    score: float=0
    cards: tuple=()


def trace(w,a,b):
    """Кратчайшее доказательство a -> b. Учитываем только существующие рёбра."""
    if not a or a>b:
        return []
    q=deque([(b,[b])])
    seen={b}
    while q:
        n,path=q.popleft()
        if a==n:
            return path
        for p in w.log[n].refs:
            if p>=a and p not in seen:
                seen.add(p)
                q.append((p,[p]+path))
    return []


def via(w,*points):
    route=[points[0]]
    for a,b in zip(points,points[1:]):
        part=trace(w,a,b)
        if not part:
            return []
        route+=part[1:]
    return route


def related(w,e,reason):
    return next((w.log[n] for n,k in e.refs.items() if k==reason),None)


def witnesses(w,g,spine):
    """На выходе имя отношения, доказательство, существенные факты и
    возможные пояснения. Условия видны в журнале до вызова этой функции."""
    start,last=w.log[g.start],w.log[g.end]
    hero=g.owner
    if start.kind=='summons' and g.key=='hunt':
        harm=related(w,start,'peril')
        bounty=related(w,start,'bounty')
        ending=getattr(w,'payouts',{}).get(g.b)
        core=[harm.id]
        if bounty and bounty.id>harm.id:
            core.append(bounty.id)
        if ending and w.log[ending].a==hero:
            core.append(ending)
        yield 'hunt',via(w,harm.id,start.id,g.first,g.end),core,[]
    if start.kind=='news' and start.b!=start.delta['true'] and g.key=='avenge' and not g.lost:
        death=related(w,start,'report')
        yield 'false',via(w,death.id,start.id,last.id),[death.id],[]
    if start.kind=='legacy' and not g.lost and hero in w.p[start.b].children:
        death=related(w,start,'dead')
        task=related(w,start,'task')
        yield 'legacy',via(w,task.id,start.id,last.id),[task.id,death.id],[]
    if start.kind=='deny' and g.key=='revolt' and start.b==g.b:
        prompt=related(w,start,'motive')
        yield 'refusal',spine,[prompt.id] if prompt else [],[]
    if start.kind=='turn' and g.key=='avenge' and g.c==hero:
        incident=related(w,start,'contest')
        yield 'payback',spine,[incident.id],[]
    if start.kind=='capture' and g.key=='escape':
        defeat=related(w,start,'result')
        if defeat and defeat.kind=='win':
            before=related(w,defeat,'contest')
            if before.why=='save' and before.a==hero and before.c!=hero:
                old=related(w,before,'motive')
                yield 'reversal',via(w,before.id,start.id,last.id),[old.id,before.id],[defeat.id]
    if g.key=='recover' and start.kind in ('take','crown','rob') and not g.lost:
        if ((last.kind=='take' and start.delta.get('item')==last.delta.get('item')) or
                (last.kind=='crown' and start.kind=='crown') or last.kind=='refund'):
            yield 'return',spine,[],[]
    if g.key=='repay' and last.kind=='settle':
        for n in spine:
            e=w.log[n]
            if e.kind=='rob' and e.a==hero and n in last.delta['funds']:
                yield 'loot',spine,[e.id],[]
    for n in spine:
        e=w.log[n]
        if e.kind=='attack' and e.delta.get('treason') and e.a==hero:
            oath=related(w,e,'oath')
            if oath and oath.b==e.b:
                yield 'betrayal',via(w,oath.id,n,last.id),[oath.id],[]
        if e.kind!='win':
            continue
        for m in e.refs:
            friend=w.log[m]
            if friend.kind not in ('turn','aid') or hero!=friend.b:
                continue
            bond=related(w,friend,'bond')
            if bond and bond.kind in ('release','ransom','spare','settle','study','borrow','ask','marry'):
                pair={bond.a,bond.delta.get('free',bond.b)}
                if pair=={hero,friend.a}:
                    path=via(w,bond.id,m,n,last.id)
                    yield 'debt' if friend.kind=='aid' else 'betrayal',path,[bond.id,m],[]
            if friend.kind=='aid':
                # Оба последствия порождены боем. Самоотверженность
                # доказывает цепочка помощь -> бой -> смерть участника.
                for h in w.losses.get(n,()):
                    if w.log[h].b==friend.a:
                        yield 'cost',via(w,m,n,h),[m,h],[]


FIGURES=('false','legacy','refusal','payback','reversal','return','loot','debt','betrayal','cost')


def search(w,renderer,limit=20):
    w.losses={}
    for e in w.log[1:]:
        if e.kind=='kill' and e.why=='aid':
            w.losses.setdefault(next(iter(e.refs)),[]).append(e.id)
    first,second,candidates=[],[],[]
    for g in w.goals:
        if not g.end or not g.first:
            continue
        spine=via(w,g.start,g.first,g.end)
        if not spine:
            continue
        first.append(g)
        found=set()
        for f,path,required,extra in witnesses(w,g,spine):
            if not path or f in found:
                continue
            core=set(required+[g.start,g.end])
            # Важный источник средств, в том числе наследство или добыча,
            # может быть вне кратчайшего пути до траты.
            for m,amount in w.log[g.end].delta.get('funds',{}).items():
                if m and amount>=3 and w.log[m].kind in ('inherit','rob','work','refund','borrow'):
                    core.add(m)
            opt=set(extra)
            for n in spine:
                if w.log[n].kind in ('win','work'):
                    opt.add(n)
                else:
                    core.add(n)
            # Не теряем повторный вклад уже знакомого помощника.
            introduced={i for n in core for i in (w.log[n].a,w.log[n].b,w.log[n].c)}
            for n in spine:
                if w.log[n].kind=='win':
                    for j in w.log[n].refs:
                        event=w.log[j]
                        if event.kind in ('turn','aid') and event.a in introduced and event.b==g.owner:
                            core.add(j)
            for n in sorted(core):
                e=w.log[n]
                if e.kind in ('aid','turn'):
                    bond=related(w,e,'bond')
                    if bond and bond.kind in ('marry','spare','study','release','ransom'):
                        core.add(bond.id)
                if e.kind=='attack' and e.a==g.owner and e.why=='raid' and w.log[g.start].kind=='war':
                    # При смене противника нужен источник новых полномочий.
                    war=w.log[g.start]
                    if e.b not in (war.a,war.b):
                        step=next((j for j in range(n-1,0,-1) if w.log[j].kind=='crown' and w.log[j].a==e.b),0)
                        core.add(step)
                if e.kind=='attack' and n<g.start:
                    cause=related(w,e,'motive')
                    if cause and cause.kind in ('news','capture','deny','turn','legacy'):
                        opt.add(cause.id)
                if e.kind in ('attack','kill') and e.why=='aid':
                    opt.update(e.refs)
                if e.kind=='kill' and e.why!='aid':
                    win=related(w,e,'blow')
                    if win and win.kind=='win':
                        opt.add(win.id)
            if not all(core):
                continue
            found.add(f)
            candidates.append(Candidate(g,f,path,sorted(core),sorted(opt-core)))
        if found:
            second.append(g)
    freq=Counter(c.figure for c in candidates)
    # Один уровень даёт 2 балла. Логарифм не даёт толпе затмить личную
    # судьбу. Смерть, плен, лишение положения и утрата имущества — цена.
    for c in candidates:
        g=c.goal
        ids=set(c.core+c.path)
        people=set()
        price=0
        for n in ids:
            e=w.log[n]
            people.update([e.a,e.b,e.c,*e.affected])
            price+=dict(kill=5,natural=3,capture=3,turn=2,rob=1,take=2,crown=2).get(e.kind,0)
        c.score=(2*(g.final-g.level)+min(8,price)+log2(len(people-{0})+1)
                 +2*log2((len(second)+1)/(freq[c.figure]+1)))
        c.cards=renderer.fit(c)
    pool=sorted((c for c in candidates if c.cards),key=lambda c:(-c.score,c.goal.end))
    counts=Counter()
    seen=set()
    used=set()
    shapes=Counter()
    out=[]
    def features(c):
        return (c.figure,c.goal.key,w.p[c.goal.owner].job)
    while len(out)<limit:
        choices=[c for c in pool if c.goal.owner not in seen and
                 (not out or all(a!=b for a,b in zip(features(c),features(out[-1]))))]
        if not choices:
            break
        # Разносим по всей полке повторы одних и тех же причин и исходов.
        def merit(c):
            a,b,j=features(c)
            shape=tuple(w.log[i].kind for i in c.core)
            overlap=bool(set(c.core)&used)
            return (c.score-6*counts[a]-4*counts['goal',b]-2*counts['job',j]
                    -20*overlap-12*shapes[shape])
        c=max(choices,key=merit)
        out.append(c)
        used.update(c.core)
        shapes[tuple(w.log[i].kind for i in c.core)]+=1
        seen.add(c.goal.owner)
        a,b,j=features(c)
        counts.update([a,('goal',b),('job',j)])
    return out,first,second,freq,candidates
