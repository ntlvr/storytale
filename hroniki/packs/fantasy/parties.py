"""Подцели пересчитываются из недостающих ресурсов, сведений и сил."""
from collections import defaultdict
from dataclasses import dataclass,replace
from .lives import LifeWorld,VIOLENT
from engine.model import because


@dataclass
class Member:
    person: int
    join: int
    fee: int
    trust: int
    loyalty: int
    morale: int = 65
    fights: int = 0


def capacity(x):
    return 7 if x.leadership==100 else 1+x.leadership//20


class Expedition(LifeWorld):
    stage=2

    def __init__(self,*args,**kwargs):
        self.teams=defaultdict(dict)
        self.captain={}
        self.asked=set()
        self.escort={}
        super().__init__(*args,**kwargs)

    def propose(self,x,z,a,danger,fee):
        kin=int(z.id in self.kin(x))
        debt=int(x.id in z.debts)
        friendly=int(x.id in z.friends)
        trust=25+kin*24+friendly*20+debt*14+min(15,x.skills[2])
        loyalty=min(100,trust//2+z.traits[1]*5)
        motive=z.values['adventure' if danger else 'family']//5
        if a.key=='save' and a.goal.c in self.kin(z):
            motive+=25
        if a.key=='hunt':
            motive+=z.values['fame']//6
        if a.key=='avenge':
            motive+=z.values['justice']//7
        risk=min(60,int(25*danger/(self.strength(z)+self.strength(x)))) if danger else 0
        # Важна премия за риск, а не сумма на дорожный хлеб.
        benefit=10+z.traits[2] if fee else 0
        score=trust+motive+benefit+x.charm//3+z.traits[0]*2-risk
        veto=(x.id in z.enemies or z.odd=='lone' or z.id in self.current
              or (danger and z.fear=='death' and risk>25) or (a.goal and
              (a.goal.b in self.kin(z) or z.simple and self.ruler(a.goal.b))))
        return bool(not veto and score>=64),trust,loyalty,score,bool(veto)

    def recruit(self,x,a,danger=0):
        eligible=[]
        for i in self.targets(x.home):
            if i==x.id or i in self.captain or self.teams.get(i) or (a.vow,i) in self.asked:
                continue
            if a.goal and i in (a.goal.b,a.goal.c):
                continue
            z=self.p[i]
            if (self.t-z.born<64 or self.ruler(i) or self.guarding(z) or z.service
                    or z.beast or z.id in self.current):
                continue
            if a.key=='master' and (z.career.trade!=x.career.trade or z.career.rank<=x.career.rank):
                continue
            fit=self.strength(z) if danger else z.career.rank/5
            if self.stage>=34 and self.debt34(i,x.id):
                fit+=z.traits[1]
            eligible.append((fit+10*(i in self.kin(x))+7*(i in x.friends),i))
        days=0
        if danger:
            dest=(self.log[a.vow].delta['ruin'] if a.key=='epic' else
                  self.log[a.cause].delta['ruin'] if a.key=='explore' else
                  self.informed_destination(x,self.p[a.goal.b],a.goal))
            days,_=self.itinerary(x,x.home,dest,'foot')
            if days is None:
                return
        # Даже у нанявшего спутника должны остаться деньги на его собственную
        # дорогу, еду дома и долги. Ставка не снижается при нехватке средств.
        reserve=self.provisions(x,days*2) if danger else 0
        available=max(0,self.budget(x)-reserve)
        for _,i in sorted(eligible,reverse=True)[:3]:
            z=self.p[i]
            self.asked.add((a.vow,i))
            terms=self.contract(z,danger,days) if danger else {}
            quote=sum(terms.values())
            kin=self.kin(z)
            bond=('family' if x.id in kin else 'debt' if x.id in z.debts else
                  'rescue' if a.key=='save' and a.goal.c in kin else
                  'friend' if x.id in z.friends and z.traits[1]>=7 else '')
            if self.stage>=34 and not bond and self.debt34(z.id,x.id):
                bond='debt'
            volunteer=bool(danger and bond and self.budget(z)>=terms['food'])
            fee=0 if volunteer else quote
            yes,trust,loyalty,score,veto=self.propose(x,z,a,danger,fee)
            blocked=fee>available
            yes=yes and not blocked
            n=self.step_of(a,'join' if yes else 'decline',i,fee=fee,trust=trust,
                loyalty=loyalty,score=score,veto=veto,share=bool(danger),capacity=capacity(x),
                terms=terms,quote=quote,days=days,available=available,reserve=reserve,
                blocked=blocked,volunteer=volunteer,bond=bond,leader_before=x.money,member_before=z.money)
            self.train(x,'charm',i)
            if not yes:
                # Отказ из-за денег не портит отношения. Можно вернуться
                # к этому кандидату после нескольких заказов.
                if blocked and score>=64 and not veto and a.failures<4 and (
                        fee-available <= (4-a.failures)*self.job_pay(x) and self.station(x)==x.home):
                    self.asked.discard((a.vow,i))
                    self.earn(x,a,x.money+fee-available)
                    a.failures+=1
                    self.wakeup(x)
                    return None
                continue
            x.spend(fee)
            z.receive(fee,n)
            self.log[n].delta.update(leader_after=x.money,member_after=z.money)
            a.spent+=fee
            self.teams[x.id][i]=Member(i,n,fee,trust,loyalty)
            self.captain[i]=x.id
            self.train(x,'leadership',i)
            return z

    def leave(self,x,i,reason,source=0):
        m=self.teams[x.id].pop(i)
        self.captain.pop(i)
        n=self.record('leave',i,x.id,why=reason,refs=because((m.join,'company'),(source,'result')),
                      morale=m.morale,loyalty=m.loyalty)
        if x.id in self.current:
            self.current[x.id].history.append(n)
        if self.p[i].alive:
            self.wakeup(self.p[i])
        return n

    def close(self,a,status,proof=0):
        super().close(a,status,proof)
        for i in list(self.teams.get(a.owner,())):
            self.leave(self.p[a.owner],i,'end',a.end)

    def decide(self,x):
        if x.id in self.captain:
            self.wakeup(x)
            return
        return super().decide(x)

    def allow_support(self,z,x,y,attack):
        return z.id not in self.captain and super().allow_support(z,x,y,attack)

    def mode(self,x,action):
        if self.teams.get(x.id):
            return 'foot'
        return super().mode(x,action)

    def depart(self,x,dest,act,b=0,g=None,refs=None):
        if x.id in self.captain:
            return False
        if self.teams.get(x.id) and act not in ('return','shift','explore','epic') and not (
                g and x.id in self.current and self.current[x.id].goal is g):
            return False
        if not super().depart(x,dest,act,b,g,refs):
            return False
        trip=self.trips.get(x.id)
        if not trip or not self.teams.get(x.id):
            return True
        for i,m in list(self.teams[x.id].items()):
            z=self.p[i]
            d=self.log[trip.start].delta
            cost=self.provisions(z,d['estimate'])
            if not self.can_help(z,x) or z.prisoner or z.money<cost or self.guarding(z):
                self.leave(x,i,'stranded',trip.start)
                continue
            z.spend(cost)
            n=self.record('depart',i,x.id,why='escort',refs={trip.start:'escort',m.join:'company'},
                          **dict(d,subsidy=0,paid=cost))
            self.trips[i]=replace(trip,actor=i,last=n,start=n,action='escort',goal=None)
            self.escort.setdefault(trip.start,[]).append(i)
        return True

    def move(self,x,loc,n):
        trip=self.trips.get(x.id)
        if trip and self.log[n].kind=='leg':
            for i in self.escort.get(trip.start,()):
                other=self.trips.get(i)
                if not other or other.action!='escort':
                    continue
                z=self.p[i]
                other.last=self.record('leg',i,why='escort',loc=loc,refs={other.last:'road',n:'escort'},
                    journey=other.start,origin=z.home,days=self.day-self.log[other.last].day)
                other.route=trip.route[1:]
                super().move(z,loc,other.last)
        super().move(x,loc,n)

    def detach(self,trip,reason):
        for i in self.escort.pop(trip.start,[]):
            t=self.trips.get(i)
            if t and t.action=='escort':
                self.trips.pop(i)
                self.record('miss' if reason else 'arrive',i,why='escort',refs={t.last:'road'},
                            dest=t.dest,journey=t.start,days=self.day-self.log[t.start].day,reason=reason)

    def land(self,trip,reason=''):
        self.detach(trip,reason)
        return super().land(trip,reason)

    def stop_travel(self,x,n):
        if x.id in self.trips:
            self.detach(self.trips[x.id],'death')
        return super().stop_travel(x,n)

    def reinforce(self,left,right,attack,links):
        extra=[]
        if self.log[attack].why=='duel':
            return extra
        excluded={p.id for p in left+right}
        for own,enemy,side in ((left,right[0],1),(right,left[0],-1)):
            x=own[0]
            for i,m in self.teams.get(x.id,{}).items():
                z=self.p[i]
                if (i in excluded or not z.alive or z.prisoner or not self.can_help(z,x) or
                        (side==1 and z.simple and self.ruler(enemy.id)) or m.morale<20):
                    continue
                n=self.record('aid',i,x.id,enemy.id,why='company',
                              refs={attack:'contest',m.join:'company'},side=x.id)
                m.fights+=1
                links[n]='support'
                links.update(self.power_refs(z))
                own.append(z)
                excluded.add(i)
                extra.append((i,side))
        return extra

    def subgoal(self,a,plan,**details):
        if a.plan!=plan:
            a.plan=plan
            self.step_of(a,'plan',method=plan,**details)

    def earn(self,x,a,required):
        self.subgoal(a,'supplies',needed=required)
        if self.station(x)==x.home:
            self.practice(x,x.home)
            income=self.job_pay(x)
            n=self.step_of(a,'hire',gain=income,needed=required)
            x.receive(income,n)
        elif self.station(x) is not None:
            self.depart(x,self.station(x),'shift',refs={a.vow:'vow'})

    def undertake(self,x,y,g,act,b,refs):
        a=self.current.get(x.id)
        if not a or a.goal is not g or x.prisoner or act in ('work','land'):
            return super().undertake(x,y,g,act,b,refs)
        dest=self.informed_destination(x,y,g)
        days,route=self.itinerary(x,x.home,dest,self.mode(x,act)) if x.home!=dest else (0,())
        needed=self.provisions(x,days)+(self.price(x,act,y) if act=='ransom' else 0)
        if needed>x.money and a.failures<5:
            self.earn(x,a,needed)
            a.failures+=1
            self.wakeup(x)
            return
        if act in VIOLENT and act not in ('duel','rob') and g.b:
            threat=self.strength(y)
            if act=='revolt':
                threat+=self.garrison(self.g[x.clan])
            team=self.teams[x.id]
            strength=self.strength(x)+sum(self.strength(self.p[i]) for i in team)
            if strength<threat*1.4 and len(team)<capacity(x)+int(x.charm>45):
                self.subgoal(a,'recruit',force=strength,enemy=threat)
                attempts=a.failures
                if self.recruit(x,a,threat) or a.failures>attempts:
                    self.wakeup(x)
                    return
        self.subgoal(a,'road' if days else 'contact',days=days,place=dest)
        return super().undertake(x,y,g,act,b,refs)

    def pursue(self,a):
        x=self.p[a.owner]
        if x.id in self.captain:
            self.leave(self.p[self.captain[x.id]],x.id,'own_vow',a.vow)
        if x.alive and not x.prisoner and x.id not in self.trips and self.day%30==0:
            if a.key in ('grain','master'):
                cost=self.d.GRAIN_LOT if a.key=='grain' else self.d.TUITION
                if not a.plan:
                    self.subgoal(a,'teacher' if a.key=='master' else 'stores',cost=cost)
                    z=self.recruit(x,a)
                    if z and a.key=='master':
                        x.master=z.id
                        x.school=self.teams[x.id][z.id].join
                if x.money<cost and self.t-x.born>=60 and self.day%180==0:
                    self.earn(x,a,cost)
                if a.key=='grain' and self.day%360==180:
                    for i,m in self.teams[x.id].items():
                        z=self.p[i]
                        if self.budget(z)>=cost and z.home==self.log[a.cause].loc and not z.prisoner:
                            z.spend(cost)
                            bins=self.stores if hasattr(self,'settle_harvest') else self.meals
                            bins[z.home]+=2
                            self.step_of(a,'donate',i,paid=cost,food=2,refs={m.join:'company'},
                                         **({'loc':z.home} if self.stage>=10 else {}))
            elif a.goal and a.goal.b and self.p[a.goal.b].alive and not a.goal.end:
                y=self.p[a.goal.b]
                loc=self.informed_destination(x,y,a.goal)
                if loc!=x.home and not self.itinerary(x,x.home,loc,self.mode(x,a.key))[1]:
                    self.subgoal(a,'passage',place=loc)
                    self.wakeup(x)
        return super().pursue(a)

    def die(self,y,n,killer=None):
        super().die(y,n,killer)
        if y.id in self.captain:
            self.leave(self.p[self.captain[y.id]],y.id,'death',n)
        if killer and y.id in self.payouts and self.teams.get(killer.id):
            self.distribute(killer,self.payouts[y.id])

    def distribute(self,x,prize):
        d=self.log[prize].delta
        members=[m for m in self.teams[x.id].values() if m.fights and self.can_help(self.p[m.person],x)]
        amount=(d['reward']+d['gold'])//(1+len(members))
        for m in members:
            if amount:
                x.spend(amount)
                n=self.step_of(self.current[x.id],'share',m.person,paid=amount,refs={prize:'split'})
                self.p[m.person].receive(amount,n)

    def fight(self,x,y,g,act,refs):
        start=len(self.log)
        super().fight(x,y,g,act,refs)
        if self.teams.get(x.id):
            for e in self.log[start:]:
                if e.kind=='win' and e.a==x.id and any(self.log[j].why=='company' for j in e.refs):
                    self.train(x,'leadership',y.id)
