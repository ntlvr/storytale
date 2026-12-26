"""Regional power grows out of deeds and their price. No scheduled invasion."""
from dataclasses import dataclass,field
from random import Random
from collections import Counter
from engine.model import because
from .shadow23 import odds,degree

@dataclass
class Power:
    who:int
    kind:str
    origin:int
    last:int
    cause:str
    base:int
    events:list=field(default_factory=list)
    lands:dict=field(default_factory=dict)
    clients:dict=field(default_factory=dict)
    wealth:int=0
    victims:int=0
    refusals:int=0
    campaign:int=0
    army:object=None
    heir:int=0
    crown:int=0
    end:int=0
    def remember(self,n):
        self.last=n
        self.events.append(n)
        return n

@dataclass
class Offensive:
    who:int
    start:int
    kind:str
    goal:int
    pressure:float
    size:int
    steps:list=field(default_factory=list)
    defeats:int=0
    taken:list=field(default_factory=list)
    sides:set=field(default_factory=set)
    loss:int=0
    named:int=0
    relief:bool=False
    result:str=''
    end:int=0

class Front:
    def __init__(self,seed,**kw):
        self.politics=Random(f'front/{seed}')
        self.powers={}
        self.waves=[]
        self.alert=0.
        self.scar_events=[]
        self.pressures=[]
        self.scars_last=Counter()
        self.contracts={}
        self.opponents={}
        self.front_open=None
        self.resilience=self.politics.uniform(.83,1.24)
        super().__init__(seed,**kw)

    record_kinds={'peril','form_change','dark_lord','annex','kill','capture','field_battle',
                  'war','crown','dead_rise','restless','homecoming','free','plague','blood_demand'}
    def after_record(self,e):
        k=e.kind
        if k in ('field_battle','plague','war','crown'):
            self.scar_events.append(e.id)
        if k in ('kill','capture','blood_demand','restless','dead_rise'):
            d=self.powers.get(e.a)
            if d and not d.end and k!='blood_demand':
                if k!='dead_rise':
                    d.victims+=1
                d.events.append(e.id)
        if not e.a or k not in ('peril','form_change','dark_lord','annex','war','homecoming'):
            return
        x=self.p[e.a]
        if k=='dark_lord':
            kind,reason='necromancer','grave'
        elif k=='form_change':
            kind,reason='changed','grudge' if x.enemies else 'hunger'
        elif k=='peril' and x.beast=='hoard' and e.why=='tribute':
            kind,reason='dragon','gold'
        elif k in ('war','annex') and self.ruler(e.a) and (k=='annex' or max(x.traits[2:])>=6):
            kind,reason='tyrant','conquest' if k=='annex' else 'border'
        elif k=='homecoming' and e.why=='captain' and self.log[next(iter(e.refs))].a==e.b and x.traits[2]>=8:
            kind,reason='tyrant','victory'
        else:
            return
        if self.stage>=27 and not x.beast:
            if not self.intent(x,e,kind):
                return
            reason=self.log[self.motives[x.id]].why
        prior=self.powers.get(x.id)
        if prior:
            if k=='form_change':
                prior.events.append(e.id)
            if k in ('annex','peril'):
                prior.victims+=1
            if kind=='necromancer' and not prior.campaign:
                prior.kind=kind
                prior.events.append(e.id)
            return
        d=Power(e.a,kind,e.id,e.id,reason,x.home)
        self.powers[e.a]=d
        d.remember(self.record('ambition',x.id,e.b,why=reason,loc=x.home,refs={e.id:'deed'},
              force=kind,trade=x.job,dream=x.dream,spouse=x.spouse,grudges=list(x.enemies),
              shape=e.why if kind=='changed' else '',ruler=self.ruler(e.a)))

    def pressure(self):
        diff=self.flows-self.scars_last
        self.scars_last=self.flows.copy()
        lands=self.provinces.values()
        people=sum(p.people for p in lands) or 1
        deserted=sum(p.capacity for p in lands if p.loyalty<50)/people
        exposed=sum(p.graves for p in lands if p.ruins or p.master)/people
        injury=(1.12*diff['fallen']+diff['famine']+.76*diff['plague']+.33*diff['flight']
                +.033*diff['muster']+.10*diff['exacted'])/people
        relief=(diff['settled']+.04*diff['cleared'])/people
        self.alert=max(0,self.alert*.996+injury+.006*deserted+.014*exposed-relief)
        self.causes=dict(wounds=round(injury,5),refuge=round(relief,5),graves=round(exposed,4),
                         weak=round(deserted,4),loss=diff['fallen'],plague=diff['plague'],hunger=diff['famine'])
        self.alert_event=self.record('unrest',0,loc=0,why='loss' if injury else 'recovery',
            refs=because((getattr(self,'alert_event',0),'previous'),*((i,'shock') for i in self.scar_events)),
            level=round(self.alert,5),cohesion=round(self.resilience,5),**self.causes)
        self.scar_events.clear()

    def collect_dues(self,d):
        x=self.p[d.who]
        r=self.politics
        if x.prisoner or not self.present(x.id):
            return
        near=[self.provinces[i] for i in {x.home,*self.s[x.home].links,*d.lands}]
        near=[p for p in near if p.people and p.master in (0,x.id)]
        if self.stage>=27 and x.id in self.motives:
            foe=self.p.get(self.log[self.motives[x.id]].b)
            if foe and foe.alive:
                near=[p for p in near if p.loc==foe.home]
        if not near:
            return
        p=max(near,key=lambda z:(z.master==x.id,z.money*r.random()))
        g=self.g[p.realm]
        threat=min(.9,.28+.04*len(d.clients)+.01*min(20,d.victims)+self.alert*.42+.2*(g.ruler==x.id))
        if r.random()>threat and not p.master:
            d.refusals+=1
            if g.ruler and g.ruler!=x.id:
                d.remember(self.record('refuse_dues',g.ruler,x.id,why='protection',loc=p.loc,
                        refs=because((d.last,'demand'),(g.office,'title'),(p.last,'land')),resolve=p.loyalty))
            return
        amount=min(p.money,max(1,p.people//(12 if p.master else 40)))
        if not amount:
            return
        p.money-=amount
        d.wealth+=amount
        self.flows['exacted']+=amount
        p.loyalty=max(5,p.loyalty-7)
        p.last=d.remember(self.record('exaction',x.id,g.ruler if x.id!=g.ruler else 0,loc=p.loc,
             why='revenge' if d.refusals else 'fear',refs={p.last:'ground',d.last:'power'},
             amount=amount,hoard=d.wealth,subjects=p.people))
        d.refusals=0
        if r.random()<.35:
            self.migrate(p,p.people//35,p.last,'flight')
        if r.random()<.44 and len(d.clients)<5:
            self.recruit_client(d,p)

    def recruit_client(self,d,p):
        locals_=[self.p[i] for i in self.targets(p.loc) if i!=d.who and i not in self.contracts and
                 i not in self.powers and i not in self.served and self.adult(self.p[i]) and
                 not self.ruler(i) and not self.p[i].service and d.who not in self.p[i].enemies
                 and not self.guarding(self.p[i]) and not self.p[i].beast and i not in self.current]
        if not locals_ or d.wealth<8:
            return
        x=max(locals_,key=lambda x:x.traits[2]-x.traits[1]+(d.who in x.friends)*5)
        motive='friend' if d.who in x.friends else 'profit' if x.traits[2]>=5 else 'shelter'
        amount=min(20,d.wealth//2)
        d.wealth-=amount
        n=d.remember(self.record('dark_service',x.id,d.who,why=motive,loc=p.loc,
                      refs={d.last:'patron'},fee=amount,trade=x.job))
        x.receive(amount,n)
        self.feel(x.id,d.who,'gratitude',8,n)
        d.clients[x.id]=self.contracts[x.id]=n

    def potential(self,d):
        x=self.p[d.who]
        command=self.undead.get(d.who)
        troop=command.size if command else 0
        # A lich and its host draw on the same spell. Count that source of power once.
        body=self.living_forms.get(d.who)
        standing=.65 if self.ruler(d.who) else 1.1 if x.beast or (body and body.changed and not command) else 0.
        return (min(2.8,d.wealth/440)+len(d.clients)*.37+min(d.victims/8,1.3)+
                min(1,troop/1800)+standing+x.traits[0]/12)

    def rivalries(self):
        self.pressure()
        ready=[]
        for d in list(self.powers.values()):
            x=self.p[d.who]
            if not x.alive or d.end:
                continue
            d.clients={i:n for i,n in d.clients.items() if self.p[i].alive}
            if self.politics.random()<.68 or d.campaign:
                self.collect_dues(d)
            if self.potential(d)>3.6:
                self.succession_plan(d)
            if not x.prisoner and not d.campaign and not (x.id in self.contracts and not self.ruler(x.id)):
                ready.append((self.potential(d),d))
        best=sorted(ready,key=lambda z:-z[0])
        self.pressures.append((round(self.alert,4),[(round(v,2),d.kind,d.who) for v,d in best[:5]]))
        self.challenge(best)


    def commanding23(self,i):
        return i==self.lord or bool(self.front_open and self.front_open.who==i)

    def volunteers(self,d):
        if d.who in self.undead and self.undead[d.who].size:
            return self.undead[d.who]
        # Contracts open local recruiting grounds. Shadow pay stays separate from named purses.
        access={d.base,self.p[d.who].home,*(self.p[i].home for i in d.clients)}
        sponsors={self.provinces[i].realm for i in access}
        lands=[p for p in self.provinces.values() if p.realm in sponsors and not p.master]
        maximum=min(d.wealth*2,1200+420*len(d.clients))
        counts={p.loc:int(p.people*.19) for p in lands}
        total=sum(counts.values())
        if min(total,maximum)<250:
            return
        u=self.new_host(d.who,-1,d.base)
        for loc,count in counts.items():
            take=int(count*min(1,maximum/total))
            self.provinces[loc].people-=take
            u.origins[loc]=take
            u.size+=take
        self.flows['muster']+=u.size
        fee=u.size//2
        d.wealth-=fee
        u.remember(self.record('muster',u.owner,why='contract',loc=d.base,
            refs=because((d.last,'power'),*((p.last,'ground') for p in lands),
                         *((n,'recruiter') for n in d.clients.values())),host=u.id,
            total=u.size,origin=list(u.origins.items()),realm=-1,fee=fee,loyalty=u.loyalty,drill=u.drill))
        for p in lands:
            p.last=u.last
        return u

    def provision(self,d,u):
        # Caravans buy grain from the districts where the companies were raised.
        if u.dead:
            return
        need=u.size
        pay=min(need,d.wealth*4)
        d.wealth-=(pay+3)//4
        food=0
        for i in dict.fromkeys([*d.lands,*u.origins]):
            p=self.provinces[i]
            amount=min(need-food,p.grain)
            p.grain-=amount
            food+=amount
        u.supply=100*min(pay,food)//need
        u.loyalty=max(0,min(100,u.loyalty+6-(100-u.supply)//4))
        gone=round(need*(100-u.supply)/350)
        self.provinces[u.loc].people+=gone
        self.flows['deserted']+=gone
        u.size-=gone
        u.remember(self.record('army_pay',u.owner,why='shortage' if gone else 'paid',loc=u.loc,
            refs={u.last:'army',d.last:'patron'},host=u.id,rations=food,pay=pay,deserted=gone,
            supply=u.supply,remaining=u.size))

    def challenge(self,best):
        if self.front_open:
            self.advance_front(self.front_open)
            return
        for value,d in best:
            if value<3 or self.alert*(.78+.04*value)<.304*self.resilience:
                break
            # A nearby rival with a seat, troops and movable wealth is worth invading.
            x=self.p[d.who]
            candidates=[p for p in self.provinces.values() if self.g[p.realm].seat==p.loc and
                        self.g[p.realm].ruler not in (0,x.id) and not p.master and p.people>=900]
            if not candidates or not self.present(x.id):
                continue
            target=max(candidates,key=lambda p:(self.g[p.realm].ruler in x.enemies,
                        (p.money+p.grain)/(p.loyalty+30)+200*(p.realm==self.provinces[x.home].realm)))
            if self.stage>=27:
                target=self.invasion_council(x,d,candidates,target)
                if not target:
                    continue
            u=self.volunteers(d)
            if not u:
                continue
            d.army=u
            n=d.remember(self.record('invasion',d.who,self.g[target.realm].ruler,why=d.cause,
                refs={d.last:'power',self.alert_event:'unrest',u.last:'army',d.origin:'origin'},
                loc=target.loc,host=u.id,strength=round(value,3),force=d.kind,total=u.size,
                dead=u.dead,pressure=round(self.alert,4),wealth=d.wealth,clients=list(d.clients),
                victims=d.victims,feud=self.g[target.realm].ruler in x.enemies))
            d.campaign=n
            self.front_open=Offensive(d.who,n,d.kind,target.loc,self.alert,u.size)
            self.waves.append(self.front_open)
            self.migrate(target,target.people//20,n,'flight')
            # The opening levy survives the winter. It may be recalled by a separate border war.
            border=self.muster(self.g[target.realm],n)
            if border and self.log[border.last].kind=='muster':
                self.upkeep_host(border)
            return

    def confederacy(self,g,w,cause):
        lands=[q for q in self.provinces.values() if not q.master and
               self.g[q.realm].ruler not in (0,w.who) and q.people]
        rulers=sorted({self.g[q.realm].ruler for q in lands}-{g.ruler})
        if not rulers:
            return
        enemy=[i for i in rulers if i in self.p[g.ruler].enemies or
               (g.war and self.g[g.enemy].ruler==i)]
        n=self.record('league',g.ruler,w.who,why='truce' if enemy else 'defence',many=rulers,
                     refs={cause:'threat'},loc=g.seat,foes=enemy)
        w.sides.update(rulers)
        for i in enemy:
            self.feel(i,g.ruler,'friendship',16,n)
        rate=self.politics.uniform(.37,.45)
        u=self.new_host(g.ruler,g.id,g.seat)
        u.allies=tuple(sorted({p.realm for p in lands}))
        for q in lands:
            take=int(q.people*rate)
            q.people-=take
            u.size+=take
            u.origins[q.loc]=take
            q.loyalty=min(q.loyalty+10,100)
        self.flows['muster']+=u.size
        u.remember(self.record('muster',u.owner,why='league',loc=u.loc,
                   refs=because((n,'league'),*((p.last,'ground') for p in lands)),
                   host=u.id,total=u.size,origin=list(u.origins.items()),realm=u.realm,
                   loyalty=u.loyalty,drill=u.drill))
        for q in lands:
            q.last=u.last
        w.relief=True
        return u

    def sortie(self,d,w,p,g):
        r=self.politics
        boss=self.p[d.who]
        possibilities=[]
        for loc in dict.fromkeys([p.loc,g.seat,*self.s[p.loc].links]):
            for i in self.targets(loc):
                x=self.p[i]
                if (i==d.who or i in self.contracts or not self.eligible_officer(x,'soldier')
                    or x.service not in (0,g.ruler)):
                    continue
                kin=next((j for j in self.kin(x) if self.p[j].prisoner==d.who),0)
                why=('rescue' if kin else 'revenge' if d.who in x.enemies else 'duty' if x.service
                     else 'home' if x.home==p.loc else 'pay')
                if why=='pay' and p.money<20:
                    continue
                possibilities.append((why,kin,x))
        r.shuffle(possibilities)
        accepted=[]
        motives=[]
        for motive,ward,z in sorted(possibilities,key=lambda q:
                (q[0] not in ('revenge','rescue'),q[0]=='pay') if self.stage>=27 else q[0]=='pay'):
            if len(accepted)>=4:
                break
            others=[j for _,_,j in possibilities if j.id!=z.id][:3]
            k=self.weigh(z,boss,'save' if ward else 'join',w.start,ward or g.ruler,others,
                         base=.52+.035*len(others)-.02*len(d.clients))
            if not self.log[k].delta['accept']:
                continue
            accepted.append((z,k))
            motives.append(motive)
        if len(accepted)<2:
            return 1.,[],w.start
        ids=[z.id for z,k in accepted]
        self.served.update(ids)
        w.sides.update(ids)
        traitor=next((i for i in d.clients if self.p[i].traits[1]<4 and not self.p[i].prisoner
                      and i not in self.served and not self.ruler(i)),0)
        mission=('betray' if traitor and r.random()<.45 else 'break_spell' if d.army.dead
                 else 'cut_food' if d.army.supply>50 else 'rally')
        chance=min(.92,.24+sum(min(.16,.03+self.strength(z)/140) for z,k in accepted)
                   +.13*(mission=='betray')-.018*len(d.clients))
        success=r.random()<chance
        n=d.remember(self.record('sortie',ids[0],d.who,traitor if mission=='betray' else 0,loc=p.loc,
             many=ids[1:],why=mission,refs=because((d.last,'threat'),(w.start,'campaign'),
                   (d.clients.get(traitor) if mission=='betray' else 0,'contract'),
                   *((k,'risk') for z,k in accepted)),motives=motives,success=success,
             probability=round(chance,4),party=ids,patron=g.ruler))
        for (z,k),why in zip(accepted,motives):
            if why=='pay':
                p.money-=5
                z.receive(5,n)
        if success:
            if mission=='betray':
                self.contracts.pop(traitor,None)
                d.clients.pop(traitor)
                self.opponents[d.who]=(traitor,n)
                self.p[traitor].enemies[d.who]=n
                d.army.loyalty//=2
            elif mission=='break_spell':
                self.crumble(d.army,d.army.size//5,n,'spell')
            elif mission=='cut_food':
                d.army.supply//=3
            return 1.38,ids,n
        x=accepted[-1][0]
        if r.random()<.45:
            m=d.remember(self.record('capture',d.who,x.id,why='sortie',refs={n:'risk'},loc=p.loc,prisoner=x.id))
            self.captive(boss,x,m)
        return 1.,ids,n

    def occupy23(self,d,p,source):
        p.master=d.who
        p.loyalty=20
        amount=min(p.money,p.people//2)
        p.money-=amount
        d.wealth+=amount
        g=self.g[p.realm]
        p.last=d.lands[p.loc]=d.remember(self.record('occupation',d.who,g.ruler,why='conquest',
                loc=p.loc,refs={source:'victory'},taken=amount,subjects=p.people,seat=p.loc==g.seat))
        self.migrate(p,p.people//6,p.last,'flight')

    def advance_front(self,w):
        d=self.powers[w.who]
        x=self.p[d.who]
        r=self.politics
        u=d.army
        if x.prisoner or not u.size:
            self.settle_front(d,'captured' if x.prisoner else 'routed',x.capture or u.last)
            return
        self.provision(d,u)
        if u.size<90 or (not u.dead and u.loyalty<10):
            self.settle_front(d,'mutiny' if not u.dead and u.loyalty<10 else 'routed',u.last)
            return
        seat=self.provinces[w.goal]
        g=self.g[seat.realm]
        if not g.ruler or g.ruler==x.id:
            self.settle_front(d,'rule' if g.ruler else 'split',d.last)
            return
        w.sides.add(g.ruler)
        # Roads must be secured before a siege. Previously annexed provinces change the route.
        flank=[q for q in self.provinces.values() if q.realm==g.id and q.loc!=w.goal and not q.master]
        if not flank and not w.steps:
            # Without outlying forts the defenders still fight outside the city walls.
            flank=[self.provinces[i] for i in self.s[seat.loc].links if not self.provinces[i].master
                    and self.g[self.provinces[i].realm].ruler!=x.id and i!=seat.loc]
        p=max(flank,key=lambda q:q.people) if flank and len(w.taken)<2 else seat
        if not w.relief and w.steps:
            v=self.confederacy(g,w,d.last)
        else:
            v=None
        if not v:
            v=self.muster(g,d.last)
        if v and (self.day>self.log[v.last].day or self.log[v.last].kind=='muster'):
            self.upkeep_host(v)
        boost,party,source=self.sortie(d,w,p,g)
        n=self.battle23(u,v,p,source,party=party,boost=boost,siege=True)
        if v and v.allies:
            self.dismiss(v,'league',n or source)
        if not n:
            n=self.record('surrender',g.ruler,x.id,why='undefended',refs={d.last:'threat'},loc=p.loc)
        d.remember(n)
        w.steps.append(n)
        e=self.log[n]
        if e.kind=='field_battle':
            w.loss+=sum(loss for loss,i in zip(e.delta['losses'],e.delta['hosts']) if not self.armies[i].dead)
            w.sides.update(e.delta['rolls'][1])
            w.named+=sum(self.log[j].kind=='kill' and n in self.log[j].refs for j in range(n+1,len(self.log)))
        if e.kind=='surrender' or e.a==x.id:
            self.occupy23(d,p,n)
            w.taken.append(p.loc)
            if p.loc==seat.loc:
                self.settle_front(d,'rule',p.last)
        else:
            w.defeats+=1
            d.refusals+=1
            if w.defeats>=2:
                if w.taken and d.wealth>=100 and r.random()<.44:
                    payment=min(d.wealth,seat.people//3)
                    d.wealth-=payment
                    seat.money+=payment
                    deal=self.record('armistice',x.id,g.ruler,why='ransom',loc=p.loc,
                                     refs={n:'battle'},amount=payment)
                    self.settle_front(d,'deal',deal)
                else:
                    self.last_stand(d,w,n,party,g.ruler)

    def last_stand(self,d,w,n,party,ruler):
        r=self.politics
        traitor,proof=self.opponents.get(d.who,(0,0))
        chances=[i for i in [traitor,*party] if i and self.p[i].alive and not self.p[i].prisoner]
        if chances and r.random()<.67:
            killer=chances[0]
            m=self.kill_or_save(self.p[killer],self.p[d.who],n,'betrayal' if killer==traitor else 'breach')
            if proof and self.log[m].kind=='kill':
                self.log[m].refs[proof]='betrayal'
            if self.p[d.who].alive:
                self.settle_front(d,'routed',m)
        else:
            self.settle_front(d,'split' if w.taken else 'routed',n)

    def settle_front(self,d,why,source):
        w=self.front_open
        if not w or w.who!=d.who:
            return
        self.front_open=None
        p=self.provinces[w.goal]
        g=self.g[p.realm]
        x=self.p[d.who]
        ruler=g.ruler
        candidate=0
        if why=='rule':
            if not x.beast and (not self.ruler(x.id) or x.id==ruler):
                candidate=x.id
            else:
                candidate=next((i for i in d.clients if self.p[i].alive and not self.p[i].prisoner
                                and not self.ruler(i)),0)
            if candidate and ruler and ruler!=candidate:
                d.crown=self.seat(g,self.p[candidate],self.p[ruler],source,'conquest')
                self.p[ruler].enemies[candidate]=d.crown
                self.aim(self.p[ruler],'claim',candidate,0,d.crown,90)
        freed=[]
        if why not in ('rule','split','deal'):
            freed=self.lift_rule(d,source)
        elif why=='split':
            for i in list(d.lands)[1:]:
                self.provinces[i].master=0
                freed.append(i)
                del d.lands[i]
        w.result=why
        w.end=d.remember(self.record('war_end',x.id,ruler,candidate,why=why,loc=w.goal,
            refs=because((w.start,'invasion'),(source,'result'),(d.crown,'throne')),
            lost=w.loss,named=w.named,held=list(d.lands),freed=freed,opposed=sorted(w.sides),
            dead=not x.alive))
        if d.army and not d.army.dead:
            self.dismiss(d.army,'settled',w.end)
        self.alert*=.16 if w.relief else .34
        if not d.lands:
            d.end=w.end
            if x.alive:
                self.provinces[d.base].money+=d.wealth
                d.wealth=0
                self.disband_clients(d,w.end)
        if x.alive and why in ('routed','mutiny','captured'):
            self.release_subjects(d,w.end)

    def release_subjects(self,d,n):
        for i,cap in list(self.captives.items()):
            if self.p[i].prisoner==d.who:
                m=self.record('free',i,d.who,why='defeat',refs={cap:'cell',n:'defeat'},free=i)
                self.release(self.p[i],m)

    def disband_clients(self,d,n):
        for i,old in d.clients.items():
            self.contracts.pop(i,None)
            x=self.p[i]
            if not x.alive:
                continue
            cause=self.log[n]
            killer=cause.a if cause.kind=='kill' else 0
            if killer and killer!=i and x.traits[1]>=6 and self.p[killer].alive:
                m=self.record('vendetta',i,killer,d.who,why='patron',refs={n:'dead',old:'service'})
                x.enemies[killer]=m
                self.aim(x,'avenge',killer,d.who,m,68)
        d.clients.clear()

    def lift_rule(self,d,n):
        freed=list(d.lands)
        for i in freed:
            q=self.provinces[i]
            q.master=0
            q.loyalty=min(100,q.loyalty+35)
            q.last=q.memory=self.record('liberation',d.who,why='release',loc=i,
                            refs={d.lands[i]:'occupation',n:'cause'},subjects=q.people)
        d.lands.clear()
        return freed

    def succession_plan(self,d):
        x=self.p[d.who]
        if x.beast or self.t-x.born<4*52 or (d.heir and self.p[d.heir].alive):
            return
        possible=[i for i in [*x.children,*d.clients] if self.p[i].alive and self.adult(self.p[i])
                  and not self.p[i].prisoner and i not in self.powers]
        if possible:
            d.heir=max(possible,key=lambda i:self.p[i].traits[1]+5*(i in x.children))
            d.remember(self.record('designate',x.id,d.heir,why='child' if d.heir in x.children else 'lieutenant',
                refs=because((d.last,'power'),(d.clients.get(d.heir),'service'))))
        elif not getattr(d,'quest',0) and 'life' not in x.goods:
            d.quest=d.remember(self.record('seek_life',x.id,why='age',refs={d.last:'power'}))
            if self.items.get('life'):
                self.aim(x,'relic',self.items['life'],0,d.quest,85)

    def die(self,y,n,killer=None):
        d=self.powers.get(y.id)
        super().die(y,n,killer)
        if not d or d.end:
            return
        oath=self.contracts.get(killer.id) if killer else None
        death=self.log[n]
        why=('betrayal' if death.why=='betrayal' or oath and killer.id in d.clients else
             'slain' if killer else death.why)
        if self.front_open and self.front_open.who==y.id:
            self.front_open.named+=1
            self.settle_front(d,why,n)
        freed=self.lift_rule(d,n)
        heir=d.heir if d.heir and self.p[d.heir].alive else 0
        d.end=d.remember(self.record('power_end',y.id,killer.id if killer else 0,heir,why=why,
            refs=because((n,'dead'),(d.last,'history'),(d.origin,'origin')),
            freed=freed,hoard=d.wealth,force=d.kind,offices=list(d.clients)))
        if heir and d.wealth:
            self.p[heir].receive(d.wealth,d.end)
            for i in d.clients:
                if i!=heir and self.p[i].alive and self.p[i].traits[2]>6:
                    self.p[i].enemies[heir]=d.end
                    self.feel(i,heir,'hatred',45,d.end)
        elif d.wealth:
            self.provinces[d.base].money+=d.wealth
        d.wealth=0
        self.disband_clients(d,n)

    def fight(self,x,y,g,act,refs):
        d=self.powers.get(y.id)
        u=self.undead.get(y.id) or (d.army if d else None)
        if not u and self.ruler(y.id):
            u=next((v for v in self.field_hosts.values() if v.owner==y.id and v.size),None)
        if u and self.stage>=40 and (cover:=self.active40(x.id,'veil')) and not self.lit(y.home):
            refs[cover]='cover'
            u=None
        if u and u.size and not x.beast and not y.prisoner and act!='escape':
            # Only the retinue is present inside a commander's quarters.
            bid=min(15,x.money)
            pay=bid if bid>=8 and x.traits[2]<6 else 0
            chance=min(.95,.27+.025*x.skills[0]+.025*(100-u.loyalty)/5+pay*.025)
            slipped=self.politics.random()<chance
            m=self.record('infiltrate',x.id,y.id,why='bribe' if pay else 'stealth',
                    refs=because((g.start if g else 0,'motive'),(u.last,'army')),paid=pay,
                    host=u.id,success=slipped,probability=round(chance,3))
            if pay:
                x.spend(pay)
                u.loyalty=max(5,u.loyalty-5)
            if not slipped:
                x.blocked=max(x.blocked,self.t+1)
                return
            refs[m]='access'
        return super().fight(x,y,g,act,refs)

