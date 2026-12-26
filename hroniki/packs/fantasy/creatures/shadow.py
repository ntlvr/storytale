"""Stocks and flows. Named people exist outside the aggregate accounts."""
from collections import Counter, defaultdict
from dataclasses import dataclass,field
from random import Random
from time import perf_counter
from engine.model import because
from engine.runtime import YEAR

SPECIALISTS=dict(captain=('guard','hunting'),courier=('scout','horses','letters'),
                 healer=('medicine',),soldier=('guard','hunting','scout'),survivor=('food','timber','trade'))

@dataclass
class Province:
    loc:int
    realm:int
    people:int
    capacity:int
    graves:int
    grain:int
    money:int
    loyalty:int=75
    ruins:int=0
    master:int=0
    last:int=0
    plague:int=0
    memory:int=0

@dataclass
class Host:
    id:int
    owner:int
    realm:int
    loc:int
    size:int
    drill:int
    supply:int
    loyalty:int
    dead:bool=False
    last:int=0
    victories:int=0
    defeats:int=0
    origins:dict=field(default_factory=dict)
    allies:tuple=()
    roles:dict=field(default_factory=dict)
    history:list=field(default_factory=list)
    def remember(self,n):
        self.last=n
        self.history.append(n)

def odds(a,b):
    return a*a/(a*a+b*b) if a or b else .5

def degree(p):
    return 'rout' if p>=.9 else 'clear' if p>=.65 else 'narrow' if p>=.4 else 'upset'

class Shadow:
    def __init__(self,seed,**kw):
        self.field_rng=Random(f'fields/{seed}')
        self.field_calendar=True
        self.shadow_seconds=self.decision_seconds=0.
        self.provinces={}
        self.rolls=[]
        self.armies={}
        self.field_hosts={}
        self.undead={}
        self.commissions={}
        self.promotions=[]
        self.born_here=0
        self.cleared=0
        self.flows=Counter()
        self.muster_job=None
        self.veteran_of={}
        self.campaigns={}
        self.served=set()
        super().__init__(seed,**kw)
        r=self.field_rng
        for s in self.s.values():
            city=self.g[s.group].seat==s.id
            pop=r.randint(3000,10000) if city else r.randint(100,500)
            p=Province(s.id,s.group,pop,pop,r.randint(pop//3,pop),pop//2,pop)
            self.provinces[s.id]=p
            p.last=self.record('census',0,loc=s.id,why='city' if city else 'village',
                       living=pop,graves=p.graves,realm=s.group,grain=p.grain,money=p.money)
        self.emerged=0                  # именных из безымянных за год, см. year и officer
        self.initial=self.inventory()
        self.rolls.append(self.initial)
        self.initial_named=len(self.p)
        self.initial_humans=sum(not x.beast for x in self.p.values())

    def inventory(self):
        lands=self.provinces.values()
        return dict(civil=sum(p.people for p in lands),
            troops=sum(u.size for u in self.armies.values() if not u.dead),
            graves=sum(p.graves for p in lands),dead=sum(u.size for u in self.armies.values() if u.dead),
            named=sum(len(s.people) for s in self.s.values()),cleared=self.cleared,
            emerged=len(self.promotions),births=self.born_here)

    def reconcile(self):
        a=self.inventory()
        b=self.initial
        assert a['civil']+a['troops']+a['emerged']==b['civil']+a['births']-self.flows['died'],(a,self.flows)
        assert a['graves']+a['dead']+a.get('free_dead',0)+a['cleared']==b['graves']+self.flows['died'],(a,self.flows)
        assert all(min(p.people,p.money,p.grain,p.graves)>=0 for p in self.provinces.values())
        assert all(u.size>=0 for u in self.armies.values())
        return a

    def decide(self,x):
        start=perf_counter()
        try:
            return super().decide(x)
        finally:
            self.decision_seconds+=perf_counter()-start

    def year(self):
        self.served.clear()
        self.emerged=0
        super().year()

    def life_month(self):
        result=super().life_month()
        if self.day%YEAR==90:
            start=perf_counter()
            self.season_of_war()
            self.reconcile()
            self.shadow_seconds+=perf_counter()-start
        if self.day%YEAR==330:
            self.rolls.append(self.inventory())
        return result

    def run(self):
        result=super().run()
        self.rolls[-1]=self.reconcile()
        return result

    record_kinds={'plague','crown','dark_end','dark_lord','dead_rise'}
    def after_record(self,e):
        p=self.provinces.get(e.loc)
        if not p:
            return
        if e.kind=='plague':
            p.plague=e.id
        elif e.kind=='crown':
            for land in self.provinces.values():
                if land.realm==e.delta['realm'] and not land.master:
                    land.loyalty=min(95,land.loyalty+10)
            u=self.field_hosts.get(e.delta['realm'])
            if u and u.size:
                u.owner=e.a
                u.loyalty=max(10,u.loyalty-12)
                u.remember(self.record('command',e.a,e.b,why='succession',loc=u.loc,
                         refs={e.id:'title',u.last:'army'},host=u.id,loyalty=u.loyalty))
        elif e.kind=='dark_end':
            u=self.undead.pop(e.a,None)
            if u and u.size:
                self.crumble(u,u.size,e.id,'master')
        elif e.kind=='dead_rise':
            u=self.undead.get(e.a)
            e.delta['shadow']=u.size if u else 0

    def can_bind_named(self,x):
        # Individual memories also consume magical power.
        return len(self.legion)*65<self.command_power(x)

    def command_power(self,x):
        base=450+x.career.rank*32+max(x.skills[:2])*80+len(self.legion)*25
        if x.hurt and self.t-self.log[x.hurt].t<8:
            base//=2
        if x.prisoner or 'magic' in self.scars.get(x.id,{}):
            base//=5
        return base

    def crumble(self,u,count,source,why):
        if not count:
            return
        u.size-=count
        self.cleared+=count
        self.flows['dust']+=count
        u.remember(self.record('crumble',u.owner,why=why,loc=u.loc,refs=because((u.last,'army'),(source,'cause')),
                        host=u.id,dust=count,remaining=u.size))

    def raise_host(self):
        if not self.lord:
            return
        x=self.p[self.lord]
        u=self.undead.get(x.id)
        limit=self.command_power(x)
        if u:
            u.loyalty=max(10,min(100,100*limit//max(1,u.size)))
        if u and u.size>limit:
            self.crumble(u,u.size-limit,x.capture or x.hurt or self.dark_origin,'weakened')
        if x.prisoner or not self.present(x.id):
            return
        if not u:
            u=self.new_host(x.id,-1,x.home,True)
            self.undead[x.id]=u
        # Only accessible graves can be opened. Fallen troops are buried at the battlefield.
        near={x.home,u.loc,*self.s[u.loc].links}
        p=max((self.provinces[i] for i in sorted(near)),key=lambda z:z.graves)
        take=min(p.graves,max(0,limit-u.size),100+x.career.rank*4+len(self.legion)*6)
        if take:
            p.graves-=take
            self.flows['raised']+=take
            u.size+=take
            p.last=self.record('raise_host',x.id,why='cemetery',loc=p.loc,
                    refs=because((self.dark_origin,'origin'),(u.last,'army'),(p.last,'ground')),
                    host=u.id,raised=take,total=u.size,limit=limit,left=p.graves,named=len(self.legion))
            u.remember(p.last)

    def harvest_shadow(self,p):
        s=self.s[p.loc]
        r=self.field_rng
        old=p.people
        # Grain is measured in annual rations. War damage reduces production.
        yield_=max(.1,s.crop/max(1,s.food))*(1-p.ruins/140)
        crop=int((p.capacity*.22+old*.92)*yield_) if old else 0
        p.grain=min(p.capacity*2,p.grain//2+crop)
        short=max(0,old-p.grain)
        p.grain=max(0,p.grain-old)
        natural=int(old*r.uniform(.014,.024))
        hunger=int(short*.085)
        plague=int(old*r.uniform(.05,.17)) if p.plague else 0
        lost=min(old,natural+hunger+plague)
        born=int((old-lost)*max(.008,.019+.037*(1-old/p.capacity))*(1-.6*short/max(1,old))+r.random())
        p.people+=born-lost
        p.graves+=lost
        self.born_here+=born
        self.flows.update(died=lost,plague=plague,famine=hunger)
        clean=min(p.graves,int(p.graves*(.024 if short or p.master else .055)))
        self.cleared+=clean
        self.flows['cleared']+=clean
        p.graves-=clean
        tax=p.people//5
        p.money=min(p.capacity*2,p.money+tax)
        p.ruins=max(0,p.ruins-(2 if short else 9))
        p.loyalty=max(5,min(100,p.loyalty+4-12*bool(short)-9*bool(plague)-5*bool(p.master)))
        p.last=self.record('returns',0,why='plague' if plague else 'hunger' if short else 'harvest',
              refs=because((p.last,'ground'),(p.plague,'cause'),(s.famine,'famine')),loc=p.loc,
              realm=p.realm,master=p.master,births=born,loss=lost,sick=plague,starved=hunger,
              living=p.people,cleared=clean,graves=p.graves,crop=crop,tax=tax,ruins=p.ruins)
        p.plague=0
        if short or p.ruins>20:
            self.migrate(p,p.people//(16 if short else 30),p.last,'flight')

    def migrate(self,p,count,source,why):
        if not count:
            return
        dest=max((self.provinces[j] for j in self.s[p.loc].links),
                 key=lambda q:(not q.master,q.capacity-q.people+q.grain-q.ruins*10))
        moved=min(count,p.people,max(0,int(dest.capacity*1.35)-dest.people))
        if not moved:
            return
        dest.people+=moved
        p.people-=moved
        self.flows[why]+=moved
        p.last=dest.last=self.record('migration',0,why=why,loc=p.loc,
            refs=because((p.last,'ground'),(dest.last,'haven'),(source,'cause')),moved=moved,dest=dest.loc)

    def new_host(self,owner,realm,loc,dead=False):
        r=self.field_rng
        u=Host(len(self.armies)+1,owner,realm,loc,0,r.randint(40,80),100,r.randint(60,95),dead)
        self.armies[u.id]=u
        return u

    def recruiting_lands(self,group):
        return [p for p in self.provinces.values() if p.realm==group.id and not p.master]

    def levy_size(self,available,request=0):
        want=request or int(available*self.field_rng.uniform(.085,.185))
        return want if available>=400 and want>=140 else 0

    def campaign_site(self,other):
        return max((p for p in self.recruiting_lands(other) if p.loc!=other.seat),
                   key=lambda q:q.money+q.people,default=None)

    def war_terms(self,g,other):
        if not self.field_calendar:
            return super().war_terms(g,other)
        # No levy, fee or public decree until both sides can actually fight.
        target=self.campaign_site(other)
        if not target:
            return
        levies=[]
        for side in (g,other):
            u=self.field_hosts.get(side.id)
            if u and u.size and u.owner==side.ruler:
                levies.append(0)  # The standing host needs no fresh recruits.
                continue
            available=sum(p.people for p in self.recruiting_lands(side))
            size=self.levy_size(available)
            if not size:
                return
            levies.append(size)
        return dict(loc=target.loc,levies=levies)

    def muster(self,group,cause,request=0):
        if not group.ruler:
            return None
        u=self.field_hosts.get(group.id)
        if u and u.size and u.owner==group.ruler:
            return u
        if u and u.size:
            self.dismiss(u,'succession',cause)
        lands=self.recruiting_lands(group)
        available=sum(p.people for p in lands)
        want=self.levy_size(available,request)
        if not want:
            return None
        u=self.new_host(group.ruler,group.id,group.seat)
        self.field_hosts[group.id]=u
        origin=[]
        for p in lands:
            amount=min(p.people//4,round(want*p.people/available))
            p.people-=amount
            u.size+=amount
            origin.append((p.loc,amount))
        u.origins=dict(origin)
        self.flows['muster']+=u.size
        u.remember(self.record('muster',u.owner,why='levy',loc=u.loc,
              refs=because((cause,'cause'),(group.office,'title'),*((p.last,'ground') for p in lands)),
              host=u.id,total=u.size,origin=origin,realm=u.realm,drill=u.drill,loyalty=u.loyalty))
        for p in lands:
            p.last=u.last
        return u

    def upkeep_host(self,u):
        if not u.size or u.dead:
            return
        need=u.size
        grain=pay=0
        for p in self.provinces.values():
            if (p.realm not in (u.realm,*u.allies) or p.master) and p.master!=u.owner:
                continue
            food=min(need-grain,p.grain)
            cash=min(need-pay,p.money)
            grain+=food
            pay+=cash
            p.grain-=food
            p.money-=cash
        u.supply=100*min(grain,pay)//need
        u.loyalty=max(5,min(100,u.loyalty+4-(100-u.supply)//3))
        gone=min(need,round(need*(100-u.supply)/260))
        u.size-=gone
        self.provinces[u.loc].people+=gone
        self.flows['deserted']+=gone
        u.remember(self.record('army_pay',u.owner,why='shortage' if gone else 'paid',loc=u.loc,
            refs={u.last:'army'},host=u.id,rations=grain,pay=pay,deserted=gone,supply=u.supply,remaining=u.size))

    def dismiss(self,u,why,source):
        count=u.size
        if not count:
            return
        p=self.provinces[self.g[u.realm].seat if u.realm in self.g else u.loc]
        u.size=0
        origins=u.origins or {p.loc:1}
        share=sum(origins.values())
        left=count
        back={}
        for loc,amount in sorted(origins.items(),key=lambda item:item[1]):
            part=round(left*amount/share) if share else 0
            self.provinces[loc].people+=part
            back[loc]=part
            left-=part
            share-=amount
        assert not left
        self.flows['home']+=count
        u.remember(self.record('demobilize',u.owner,why=why,loc=p.loc,
             refs=because((u.last,'army'),(source,'cause')),host=u.id,returned=count,places=back))

    def eligible_officer(self,x,role):
        return (x.alive and not x.beast and not x.prisoner and self.present(x.id) and
                self.adult(x) and x.id not in self.captain and not self.guarding(x) and
                x.id not in self.current and not self.ruler(x.id) and x.id not in self.served
                and x.id not in self.contracts and not self.commanding23(x.id)
                and not self.teams.get(x.id) and x.career.trade in SPECIALISTS[role]
                and (role!='captain' or x.leadership>=20 or x.hero.rank or x.career.rank>=42))

    def officer(self,loc,role,owner,source,allow_new=False):
        r=self.field_rng
        ready=[self.p[i] for i in self.s[loc].people if self.eligible_officer(self.p[i],role)
               and self.p[i].service in (0,owner) and i!=owner and owner not in self.p[i].enemies]
        if ready:
            x=max(ready,key=lambda z:(z.service==owner,z.career.rank+z.leadership))
        else:
            p=self.provinces[loc]
            if not allow_new or self.emerged>=5 or not p.people:
                return
            p.people-=1
            self.emerged+=1
            self.muster_job=r.choice([j for j,t in enumerate(self.d.TRADES) if t in SPECIALISTS[role]])
            try:
                x=self.add(loc,r.randint(37,46) if role=='captain' else r.randint(19,31),r.random()<.5)
            finally:
                self.muster_job=None
            origin=self.record('emerge',x.id,owner,why=role,loc=loc,refs={source:'need',p.last:'ground'},
                               job=x.job,trade=x.career.trade,age=(self.t-x.born)//4)
            p.last=origin
            self.promotions.append(x.id)
            source=origin
            self.wakeup(x)
        self.served.add(x.id)
        self.commissions[x.id]=self.record('commission',x.id,owner,why=role,loc=loc,
                             refs={source:'need'},rank=x.career.rank,trade=x.career.trade)
        return x

    def staff(self,u):
        if u.dead or u.realm<0:
            return []
        home=self.g[u.realm].seat if u.realm in self.g else u.loc
        team=[]
        for role in ('captain','healer','soldier'):
            x=self.officer(home,role,u.owner,u.last,role=='captain' and u.size>=400 and self.field_rng.random()<.45)
            if x:
                u.roles[x.id]=role
                team.append(x)
        return team

    def campaign_side(self,u,members,wall):
        command=getattr(self.p[u.owner],'leadership',0)
        for x in members:
            if u.roles.get(x.id)=='captain':
                command=max(command,x.leadership)
        factor=(.5+u.drill/100)*(.45+.55*u.supply/100)*(.5+u.loyalty/200)*(1+command/130)
        return u.size*factor*(1+.13*wall)

    def damage(self,u,count,p):
        u.size-=count
        if u.dead:
            self.flows['dust']+=count
            self.cleared+=count
        else:
            p.graves+=count
            self.flows.update(died=count,fallen=count)

    def battle23(self,a,b,p,source,*,party=(),boost=1.,siege=False):
        if not a or not b or min(a.size,b.size)<=0 or a.owner==b.owner:
            return None
        r=self.field_rng
        sides=(a,b)
        teams=(self.staff(a),self.staff(b))
        wall=self.s[p.loc].wall
        left=self.campaign_side(a,teams[0],0)
        right=self.campaign_side(b,teams[1],wall)*boost
        chance=odds(left,right)
        roll=r.random()
        winner,loser=(a,b) if roll<chance else (b,a)
        prob=chance if winner==a else 1-chance
        old=[u.size for u in sides]
        lost=[max(1,round(u.size*r.uniform(*((.025,.10) if u==winner else (.14,.35))))) for u in sides]
        members=[x.id for side in teams for x in side]
        refs=because((a.last,'attacker'),(b.last,'defender'),(source,'cause'),(p.last,'land'),
                      *((self.commissions[i],'duty') for i in members))
        n=self.record('field_battle',winner.owner,loser.owner,why=degree(prob),loc=p.loc,refs=refs,
             many=members,hosts=[a.id,b.id],attacker=a.owner,defender=b.owner,counts=old,losses=lost,
             left=round(left,2),right=round(right,2),wall=wall,support=round(boost,3),
             drill=[u.drill for u in sides],supply=[u.supply for u in sides],loyalty=[u.loyalty for u in sides],
             commanders=[next((x.id for x in team if u.roles[x.id]=='captain'),u.owner) for u,team in zip(sides,teams)],
             rolls=[[x.id for x in team] for team in teams],probability=prob,roll=roll,
             fate='taken' if winner==a else 'held',siege=siege,party=list(party))
        p.last=p.memory=n
        p.ruins=min(90,p.ruins+(24 if winner==a else 10))
        p.loyalty=max(5,p.loyalty-12)
        for u,death in zip(sides,lost):
            u.loc=p.loc
            self.damage(u,death,p)
            u.drill=min(100,u.drill+3)
            u.loyalty=min(100,max(5,u.loyalty+(5 if u==winner else -12)))
            u.victories+=u==winner
            u.defeats+=u==loser
            u.remember(n)
        for u,team,death,count in zip(sides,teams,lost,old):
            for x in team:
                if not x.alive:
                    continue
                enemy=b if u==a else a
                role=u.roles.pop(x.id)
                links={n:'battle',self.commissions.pop(x.id):'duty'}
                if r.random()<death/count:
                    m=self.kill_or_save(self.p[enemy.owner],x,n,'campaign')
                    if self.log[m].kind=='kill':
                        self.log[m].refs.update(links)
                        self.log[m].delta['role']=role
                elif u==loser and r.random()<.09 and self.p[enemy.owner].alive:
                    m=self.record('capture',enemy.owner,x.id,why='campaign',loc=p.loc,refs=links,prisoner=x.id,role=role)
                    self.captive(self.p[enemy.owner],x,m)
                else:
                    m=self.record('homecoming',x.id,u.owner,why=role,refs=links,loc=x.home,field=p.loc)
                    self.veteran_of[x.id]=m
        for dead,team in zip((a,b),reversed(teams)):
            if dead.dead:
                for x in team:
                    for i in (*x.parents,*x.children,x.spouse):
                        if i in self.legion and x.alive:
                            meet=self.record('kin_at_arms',x.id,i,dead.owner,why='bound',loc=p.loc,
                                    refs={n:'battle',self.legion[i]:'raised'})
                            x.enemies[dead.owner]=meet
                            self.aim(x,'avenge',dead.owner,i,meet,80)
        self.migrate(p,p.people//10,n,'flight')
        return n

    def war_round(self):
        active={self.provinces[self.front_open.goal].realm} if self.front_open else set()
        for g in self.g.values():
            # Decide and mobilize together. Nobody can capture the target or
            # displace a crown between the check and departure of the hosts.
            if self.field_calendar:
                self.war_council(g)
            if not g.war or self.log[g.war].delta['realm']!=g.id:
                continue
            other=self.g[g.enemy]
            if other.war!=g.war:
                continue
            active.update((g.id,other.id))
            if g.war in self.campaigns:
                continue
            requests=self.log[g.war].delta.get('levies',(0,0))
            u,v=(self.muster(t,g.war,r) for t,r in zip((g,other),requests))
            if not u or not v:
                continue
            for host in (u,v):
                self.upkeep_host(host)
            # Recruitment and rations change population and wealth. Do not
            # re-rank the lands after the armies have already been sent out.
            p=(self.provinces[self.log[g.war].loc] if self.field_calendar
               else self.campaign_site(other))
            if not p:
                continue
            n=self.battle23(u,v,p,g.war)
            if n:
                self.campaigns[g.war]=n
                if self.log[n].a==u.owner:
                    p.realm=g.id
                    p.last=self.record('annex',u.owner,v.owner,why='war',loc=p.loc,refs={n:'battle'},realm=g.id)
        for k,u in self.field_hosts.items():
            if u.size and k not in active:
                self.dismiss(u,'peace',u.last)
            elif u.size and self.day>self.log[u.last].day:
                self.upkeep_host(u)

    def season_of_war(self):
        for p in self.provinces.values():
            self.harvest_shadow(p)
        self.raise_host()
        self.war_round()
        self.rivalries()
        for p in self.provinces.values():
            if p.people>p.capacity*1.1:
                self.migrate(p,p.people//60,p.last,'settled')

