"""Choose scenes by changes in one undertaking. No story labels or seed tests."""
from engine.thread17 import Thread
from .compress16 import journal


class Editor:
    def __init__(self,w):
        self.w=w
        self.j=journal(w)
        self.graph=Thread(w.log).context(relations(self.j))

    def take(self, e, *tags):
        return self.graph.before(e,*tags)

    def child(self,e,kind,*tags):
        if e:
            return next((x for x in self.graph.children(e,*tags) if x.kind==kind),None)

    def attempts(self, end):
        motive=self.take(end,'motive')
        if not motive:
            return [end]
        return [x for x in self.graph.children(motive,'motive')
                if x.kind==end.kind and x.id<=end.id and
                (x.a,x.b,x.c,x.why)==(end.a,end.b,end.c,end.why)]

    def retries(self,end,add):
        attempts=self.attempts(end)
        for n,(act,next_act) in enumerate(zip(attempts,attempts[1:])):
            win=self.child(act,'win','contest')
            if not win:
                continue
            changes=[x for x in self.graph.children(win,'result','blow') if
                     x.kind in ('capture','wound','spare','survive') and act.a in (x.a,x.b)]
            for e in changes:
                if e.kind=='spare':
                    if any(t.kind=='turn' for t in self.graph.children(e,'bond')):
                        add(e,85)
                    continue
                if e.kind=='capture':
                    release=next((r for r in self.graph.children(e,'cell') if
                        r.delta.get('free')==act.a and r.id<next_act.id),None)
                    if release:
                        add(e,81)
                        add(release,80)
                else:
                    loss=self.child(e,'maim','cause')
                    add(loss if loss and loss.id<next_act.id else e,94)
            prev={x.a for x in self.graph.children(act,'contest') if x.kind=='aid'}
            for aid in self.graph.children(next_act,'contest'):
                if aid.a in self.cast and aid.kind=='aid' and aid.b==act.a and aid.a not in prev:
                    add(aid,64)

    def aftermath(self,events,h,add):
        # A reversal of allegiance rooted in the last struggle, or a debt
        # passing to an earlier beneficiary, can close the same story.
        last=events[-1]
        win=self.take(last,'blow','result')
        if win and h in (win.a,win.b) and last.delta.get('saved')==h:
            for turn in self.graph.children(win,'hostile'):
                if turn.kind!='turn' or turn.a!=h or turn.id<=last.id:
                    continue
                for battle in self.graph.children(turn,'support'):
                    death=self.child(battle,'kill','blow')
                    if not death or death.b!=h or death.a!=turn.b:
                        continue
                    add(turn,98)
                    add(death,100)
                    last=death
                    break
        if last.kind=='kill' and last.b==h:
            helped={e.delta.get('free') for e in events}
            for news in self.graph.children(last,'report'):
                if news.a in helped and news.delta.get('belief')==last.a:
                    vow=self.child(news,'vow','cause')
                    if vow and vow.why=='avenge':
                        add(vow,105)
                        break

    def plan(self,row):
        events=[self.w.log[i] for i in row['plot']]
        h=row['hero']
        self.cast=set(row['people'])
        pool=self.graph.collect(*row['plot'],radius=13)
        weights={}
        def add(e,score):
            if e and e.id in pool:
                weights[e.id]=max(weights.get(e.id,0),score)
        for e in events:
            add(e,{'win':36,'organ_price':45,'organ_graft':77,'capture':78,
                   'magic_work':75,'legend_origin':87,'attack':89}.get(e.kind,90))
            if e.kind=='attack':
                if e.a==h or e.b==h:
                    self.retries(e,add)
            if e.kind=='capture':
                act=self.take(self.take(e,'result'),'contest')
                if act and act.a==e.b and act.why=='save':
                    cell=self.take(act,'motive')
                    if cell and cell.kind=='capture' and cell.b in row['people']:
                        add(cell,88)
            if e.kind=='news' and e.why=='witness':
                death=self.take(e,'report')
                if death and death.kind=='kill':
                    weights.pop(death.id,None)
            if e.kind=='win':
                fight=self.take(e,'contest')
                if fight and fight.kind=='attack' and fight not in events:
                    self.retries(fight,add)
        self.aftermath(events,h,add)
        if len(weights)>12 and events[0].kind=='capture' and events[1].kind=='release':
            weights.pop(events[0].id,None)
        # A win immediately restated as a killing conveys no extra information
        # unless the reader needs the circumstances of that win.
        for e in events:
            if e.kind=='win' and any(x.kind=='kill' and x.refs.get(e.id)=='blow' for x in events) and not any(
                    tag in ('spirit','pact') and i in weights for i,tag in e.refs.items()):
                weights.pop(e.id,None)
        return sorted(sorted(weights,key=lambda i:(-weights[i],i))[:12])

    def edit(self,row):
        from .words17 import tell
        return tell(self,self.plan(row),row['hero'],row['people'])


def relations(j):
    """Supplement a read-only graph with dated relationship evidence.
    Birth and marriage themselves may have no causal refs. Do not infer
    motive from them. Require a second recorded witness to the relationship.
    """
    births={}
    unions={}
    for e in j.log[1:]:
        if e.kind=='born':
            births[e.c]=e
        if e.kind=='marry':
            unions[frozenset((e.a,e.b))]=e
        past=e.delta.get('past')
        if isinstance(past,dict):
            parent=past.get('person')
            for child in past.get('children',()):
                birth=births.get(child)
                if birth and parent in (birth.a,birth.b):
                    yield birth.id,e.id,'child'
            marriage=unions.get(frozenset((parent,past.get('spouse'))))
            if marriage:
                yield marriage.id,e.id,'spouse'
        if e.delta.get('relation')=='child' and e.b in births:
            birth=births[e.b]
            if e.a in (birth.a,birth.b):
                yield birth.id,e.id,'child'
        # The team explicitly identifies the person responsible for this
        # service and its beneficiary. Keep a marriage only as cast context.
        if e.c and e.kind!='risk' and e.delta.get('team'):
            for member in e.delta['team']:
                owner=member['owner']
                wedding=unions.get(frozenset((owner,e.c)))
                if wedding and j.kin(e.c,owner,e) in ('мужа','жену'):
                    yield wedding.id,e.id,'spouse'

