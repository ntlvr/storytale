"""Physical custody of objects, mortal remains and the end of a binding.

The optional observer below works on old worlds too. It keeps positions at
the moment of a handover, since the heirs can travel again before inspection.
"""
from collections import Counter, defaultdict

from engine.model import because
from .arts import SPELLS


def _observe_transfer(w,e):
    counts=w._custody_checks
    if e.kind in ('heirloom','pass','relic_pass'):
        new=e.b if e.kind=='heirloom' else e.a
        if new:
            counts[e.kind]+=1
            death=next((j for j,tag in e.refs.items() if tag in ('dead','cause')),None)
            site=w.log[death].loc if death else e.loc
            counts[e.kind+'_remote']+=not w.local(w.p[new],site)
    elif e.kind=='win':
        for hit in e.delta.get('hits',()):
            i=hit['actor']
            if lid:=hit.get('lot'):
                counts['blade_hits']+=1
                counts['blade_wrong']+=(lid in w.freight or w.armed.get(i)!=lid or w.goods[lid].owner!=i)


def watch_custody(w):
    """Hook this world alone. Never change the shared callback cache."""
    w._custody_checks=Counter()
    w._handlers=dict(w._handlers)
    for k in ('heirloom','pass','relic_pass','win'):
        handlers=w._handlers.get(k,())
        if _observe_transfer not in handlers:
            w._handlers[k]=(*handlers,_observe_transfer)
    return w


def custody_metrics(w):
    """Counts for an entire run, except relic registry errors measured at the end."""
    counts=Counter(dict.fromkeys(('sealed','sealed_raised','sealed_grave','dead_rise','remote_rise',
        'relics','wrong_holder','relic_discards','relic_pledges','bindings','remembered_raiser',
        'freed_workers','freed_legion','freed_host','active_orphans'),0))
    if hasattr(w,'_custody_checks'):
        for key in ('heirloom','pass','relic_pass','heirloom_remote','pass_remote',
                    'relic_pass_remote','blade_hits','blade_wrong'):
            counts[key]=w._custody_checks[key]
    holders=defaultdict(list)
    for x in w.p.values():
        for item in (x.equipment['armor'],x.equipment['weapon'],x.reserve_weapon):
            if item and not item.lot and item.source in w.relics:
                holders[item.source].append((x.id,item))
    for key,r in w.relics.items():
        counts['relics']+=1
        actual=holders[key]
        if r.owner:
            good=(len(actual)==1 and actual[0][0]==r.owner and actual[0][1] is r.item
                  and w.p[r.owner].alive and key not in w.lost_gear)
        else:
            good=not actual and w.lost_gear.get(key) is r
        counts['wrong_holder']+=not good
    for e in w.log[1:]:
        if e.kind=='sealed_inside':
            counts['sealed']+=1
            counts['sealed_grave']+=e.a in w.burials.get(e.loc,{})
        elif e.kind in ('dead_rise','bind_body'):
            grave=w.log[w.p[e.b].death]
            counts['bindings']+=1
            counts['sealed_raised']+=grave.kind=='sealed_inside'
            counts['remembered_raiser']+=w.imprints[e.id].get('raised_by')==e.a
            if e.kind=='dead_rise':
                counts['dead_rise']+=1
                counts['remote_rise']+=e.loc!=grave.loc
        elif e.kind=='unbound' and e.why in ('owner','career'):
            counts['freed_workers']+=1
        elif e.kind=='dark_end':
            counts['freed_legion']+=e.delta['released']
        elif e.kind=='host_free':
            counts['freed_host']+=e.delta['released']
        elif e.kind=='relic_lost' and e.why=='discard':
            counts['relic_discards']+=1
        elif e.kind=='bind_price' and e.why=='relic':
            counts['relic_pledges']+=1
    for owner in [z.owner for z in w.risen.values()]+[w.lord]*len(w.legion):
        counts['active_orphans']+=not owner or not w.p[owner].alive
    return dict(counts)


class Custody:
    """Stage 26. Possession requires access, independently of a claim by kin."""

    def __init__(self,*args,**kw):
        self.lost_tokens={}         # unique talismans -> last loss
        self.free_dead={}           # individual -> event releasing them
        self.free_hosts={}          # former host -> event with count and creator
        self.retired_relics={}      # key -> event paying the price or destroying the item
        super().__init__(*args,**kw)

    def die(self,y,n,killer=None):
        if self.log[n].kind=='sealed_inside':
            # A death is known, but there is no accessible body. The normal
            # spent-grave path also prevents allocation to a second service.
            self.spent_graves.add(n)
        super().die(y,n,killer)

    def accessible_heir(self,y,n):
        e=self.log[n]
        if e.kind!='sealed_inside':
            family=(*y.children,*self.kin(y))
            if getattr(self,'stage',0)>=37:
                family=self.heirs37(family)
            return next((i for i in family if self.local(self.p[i],e.loc)),0)
        return 0

    def inherit_token(self,y,n,item,old,killer):
        """The finite talismans in Person.goods, separate from gear and lots."""
        e=self.log[n]
        dest=self.accessible_heir(y,n)
        if e.kind!='sealed_inside' and killer and self.local(killer,e.loc) and (item=='curse' or not dest):
            dest=killer.id
        refs=because((n,'dead'),(old,'held'))
        if dest:
            m=self.record('pass',dest,y.id,why='estate',loc=e.loc,refs=refs,item=item)
            self.give(item,self.p[dest],m)
        else:
            self.lost_tokens[item]=self.record('token_lost',y.id,why='estate',loc=e.loc,refs=refs,
                                               item=item,sealed=e.kind=='sealed_inside')
            y.goods.pop(item)
            self.items.pop(item)
            if item=='curse':
                self.changes.get(y.id,{}).pop('brand',None)

    def recover_blades(self,workers):
        super().recover_blades(workers)
        for item,source in list(self.lost_tokens.items()):
            e=self.log[source]
            if e.delta['sealed']:
                continue
            finder=next((x for x in workers if self.local(x,e.loc)),None)
            if finder:
                self.lost_tokens.pop(item)
                n=self.record('token_found',finder.id,why='find',loc=e.loc,refs={source:'lost'},item=item)
                self.give(item,finder,n)

    def recover_antique(self,origin,item):
        """An absent heir may collect the artifact later, if it is still there."""
        e=self.log[item.last]
        if e.delta.get('sealed'):
            return
        ids=self.targets(item.place)
        claim=e.delta.get('claim')
        finder=claim if claim in ids else next((i for i in ids
            if self.p[i].career.trade in ('scout','mining') and self.p[i].career.rank>=40),0)
        if finder:
            item.owner=finder
            item.last=self.record('relic_found',finder,why='explore',loc=item.place,refs={item.last:'antique'},
                                  ruin=origin,artifact=item.name,claim=claim)

    def apply_rule(self,x,n,op,arg,cause,other):
        if op=='discard' and hasattr(self,'relics'):
            relic=self._worn(x.equipment.get(arg))
            if relic:
                # Rust destroys a weapon. The silk curse merely forces the owner
                # to drop armor, preserving its charge and earlier deeds.
                broken=self.log[n].delta['trouble']=='rust'
                m=self.action(x,n,op,cause=cause,slot=arg,item=relic.item.name,
                              relic_id=relic.item.source,destroyed=broken)
                self.log[m].refs[relic.history[-1]]='kit'
                x.equipment[arg]=None
                relic.owner,relic.place=0,self.log[m].loc
                if broken:
                    self.retired_relics[relic.item.source]=m
                    del self.relics[relic.item.source]
                    return
                self.lost_gear[relic.item.source]=relic
                self._relic_note(relic,'relic_lost',x.id,0,op,m)
                return
        return super().apply_rule(x,n,op,arg,cause,other)

    def _can_receive(self,x,r,loc):
        if r.owner and self.p[r.owner].death:
            if self.log[self.p[r.owner].death].kind=='sealed_inside':
                return False
        if not r.owner:
            loss=self.log[r.history[-1]]
            source=self.log[loss.delta['origin']]
            if source.kind=='sealed_inside':
                return False
            if loss.a==x.id and loss.why=='discard' and any(
                    j in source.refs for j,_ in self.active_harms(x.id)):
                return False
        return super()._can_receive(x,r,loc)

    def execute_work(self,s,need,group,p,score,alternatives):
        # Offers are collected before assignments. A spell chosen in this or
        # a previous bid can end the very binding on which the bid depends.
        for o in group:
            if o.kind=='dead':
                worker=self.risen.get(o.worker)
                if not worker or worker.owner!=o.owner or worker.source!=o.source:
                    return False
                if any(a.owner==o.owner and a.cost and a.kind in SPELLS for a in group):
                    return False
        return super().execute_work(s,need,group,p,score,alternatives)

    def local_fallen(self,x):
        return [i for i in self.fallen if self.available_grave(i,x.home)]

    def leave_necromancy(self,x,cause):
        """Also used when a living necromancer takes up a different trade."""
        for i,z in list(self.risen.items()):
            if z.owner==x.id:
                self.release_body(i,cause,'career')
        if x.id==self.lord:
            self._end_darkness(cause)
            d=self.powers.get(x.id)
            if d and not d.end and (d.kind=='necromancer' or d.army and d.army.dead):
                self.settle_front(d,'career',cause)
                if not d.end and d.kind=='necromancer':
                    # A lord cannot continue taxing the same lands or start a
                    # new invasion in the name of a command that has ended.
                    freed=self.lift_rule(d,cause)
                    d.end=d.remember(self.record('power_end',x.id,why='career',
                        refs=because((cause,'career'),(d.last,'history'),(d.origin,'origin')),
                        freed=freed,hoard=d.wealth,force=d.kind,offices=list(d.clients)))
                    self.provinces[d.base].money+=d.wealth
                    d.wealth=0
                    self.disband_clients(d,d.end)

    record_kinds={'bind_body','dead_rise','unbound','dark_end','bind_price','leave_legion','relic_found_gear'}

    def after_record(self,e):
        if e.kind in ('bind_body','dead_rise'):
            # Past.imprint has already taken a snapshot. Never alter an older
            # event through an alias to departed, even on a later soul return.
            past=dict(self.imprints[e.id],raised_by=e.a,raised_at=e.id)
            self.departed[e.b]=self.imprints[e.id]=e.delta['past']=past
        elif e.kind=='dark_end':
            e.delta['freed']=True
            for i,source in self.legion.items():
                self.free_dead[i]=e.id
                e.refs[source]='binding'
        elif e.kind=='unbound' and e.why in ('owner','career'):
            self.free_dead[e.b]=e.id
            e.delta['freed']=True
        elif e.kind=='leave_legion':
            self.free_dead[e.a]=e.id
        elif e.kind=='bind_price' and e.why=='relic':
            self.retired_relics[e.delta['relic_id']]=e.id
        elif e.kind=='relic_found_gear' and self.log[e.delta['origin']].why=='discard':
            e.delta['discarded']=True

    def crumble(self,u,count,source,why):
        if why!='master' or not count:
            return super().crumble(u,count,source,why)
        # These troops are free, not dust. They leave command permanently.
        assert count==u.size
        u.size=0
        n=self.record('host_free',u.owner,why='dark_end',loc=u.loc,
                      refs=because((u.last,'army'),(source,'cause')),host=u.id,
                      released=count,raised_by=u.owner)
        self.flows['freed']+=count
        self.free_hosts[u.id]=n
        u.remember(n)

    def inventory(self):
        stocks=super().inventory()
        stocks['free_dead']=self.flows['freed']
        return stocks

    def knows_binding(self,x):
        return self.hero_path(x)=='necromancer' and 'magic' not in self.scars.get(x.id,{})

    def can_bind_named(self,x):
        return self.knows_binding(x) and super().can_bind_named(x)

    def raise_host(self):
        if self.lord and self.knows_binding(self.p[self.lord]):
            return super().raise_host()
