"""Доверие между людьми, проверка обещаний, цена одержимости."""
from .parties import Expedition,capacity
from engine.model import because


class Fellowship(Expedition):
    stage=3

    def __init__(self,*args,**kwargs):
        self.bonds={}
        self.passion=set()
        self.pledges={}
        self.burdens=set()
        super().__init__(*args,**kwargs)

    def bond(self,i,j):
        pair=tuple(sorted((i,j)))
        if pair not in self.bonds:
            z=self.p[i]
            self.bonds[pair]=40+25*(j in self.kin(z))+20*(j in z.friends)-45*(j in z.enemies)
        return self.bonds[pair]

    def change(self,i,j,by,n):
        value=max(-100,min(100,self.bond(i,j)+by))
        self.bonds[tuple(sorted((i,j)))]=value
        for x,y in ((self.p[i],j),(self.p[j],i)):
            if value>=70:
                x.friends[y]=n
                x.enemies.pop(y,None)
            elif value<=0:
                x.enemies[y]=n
                x.friends.pop(y,None)
        return value

    def propose(self,x,z,a,danger,fee):
        yes,trust,loyalty,score,veto=super().propose(x,z,a,danger,fee)
        mutual=[self.bond(z.id,i) for i in self.teams[x.id]]
        worst=min(mutual,default=40)
        bias=self.bond(z.id,x.id)-40+(worst-40)//2
        veto=veto or worst<0
        if self.stage>=37 and x.id in self.influence37 and not veto:
            bias+=self.log[self.influence37[x.id]].delta['authority']
        return not veto and score+bias>=64,trust+bias//2,loyalty,score+bias,veto

    def recruit(self,x,a,danger=0):
        z=super().recruit(x,a,danger)
        if z:
            m=self.teams[x.id][z.id]
            self.change(x.id,z.id,5,m.join)
            self.pledges[m.join]='open'
            if a.vow in self.passion:
                m.morale-=12
        return z

    def council(self,x,a):
        members=self.teams[x.id]
        over=max(0,len(members)-capacity(x))
        for i,m in list(members.items()):
            z=self.p[i]
            if not z.alive or z.prisoner or not self.can_help(z,x):
                self.leave(x,i,'separated')
                continue
            others=[self.bond(i,j) for j in members if j!=i]
            disputes=sum(b<25 for b in others)
            burden=over*12+disputes*8+int(a.vow in self.passion)*5+int(z.money<3)*7
            m.morale=min(100,m.morale+x.leadership//22-2-burden)
            m.loyalty=min(100,m.loyalty+(self.bond(i,x.id)-40)//15)
            if m.morale<28 or m.loyalty<18 or m.trust<10:
                n=self.leave(x,i,'desert')
                self.change(i,x.id,-20,n)
                self.pledges[m.join]='desert'
                for j in members:
                    self.change(i,j,-10,n)
            elif len(members)>1 and z.money>=6:
                poor=min((j for j in members if j!=i),key=lambda j:self.p[j].money)
                if self.p[poor].money<2 and self.bond(i,poor)>=40 and z.traits[1]>=5:
                    z.spend(2)
                    n=self.step_of(a,'ration',i,recipient=poor,paid=2)
                    self.p[poor].receive(2,n)
                    self.change(i,poor,18,n)
                    members[poor].morale+=8

    def pursue(self,a):
        x=self.p[a.owner]
        if x.alive and x.id not in self.trips and not x.prisoner and not (a.goal and a.goal.end):
            if a.vow not in self.passion and a.intensity>=95:
                self.passion.add(a.vow)
                self.step_of(a,'obsession',intensity=a.intensity)
                if a.goal:
                    a.goal.value+=60
            if self.teams.get(x.id) and self.day%90==0:
                self.council(x,a)
            if self.day%180==0 and self.day>self.log[a.vow].day:
                if a.vow in self.passion and x.money and a.key in ('grain','master') and x.money<self.d.GRAIN_LOT:
                    amount=x.money
                    if a.key=='grain' and x.home==self.log[a.cause].loc:
                        x.spend(amount)
                        self.meals[x.home]+=1
                        a.spent+=amount
                        self.step_of(a,'last_coin',paid=amount,food=1)
                if a.vow not in self.passion and (x.food or x.debts) and a.spent:
                    a.intensity=max(0,a.intensity-6)
                    if a.intensity<60:
                        return self.close(a,'quit')
        return super().pursue(a)

    def after_action(self,x,g):
        super().after_action(x,g)
        a=self.current.get(x.id)
        if a and g is a.goal and x.alive and not g.end and g.last and g.last not in self.burdens:
            self.burdens.add(g.last)
            delta=6 if x.traits[3]+x.traits[0]>=10 else -5
            a.intensity=min(100,a.intensity+delta)
            self.step_of(a,'resolve',refs={g.last:'setback'},intensity=a.intensity,change=delta)
            if a.intensity>=95 and g.tries<6 and self.log[g.last].kind in (
                    'deny','spare','wound','capture','survive','shelter'):
                g.cancelled=False
                x.blocked=self.t+1
                self.wakeup(x)

    def kill_or_save(self,x,y,n,why):
        # Только участник именно этого боя может заслонить проигравшего.
        e=self.log[n]
        if e.kind=='win' and e.b==y.id and 'life' not in y.goods and self.teams.get(y.id):
            a=self.current[y.id]
            defenders={self.log[j].a for j in e.refs if self.log[j].kind=='aid' and self.log[j].b==y.id}
            for i,m in sorted(self.teams[y.id].items(),key=lambda p:-p[1].loyalty):
                z=self.p[i]
                if i not in defenders or not z.alive or z.prisoner:
                    continue
                will=m.loyalty+m.trust+m.morale//3+z.traits[0]*3
                if will<122 or z.fear=='death' or z.odd=='lone':
                    continue
                s=self.step_of(a,'sacrifice',i,refs={n:'battle',m.join:'promise'},will=will)
                fate=super().kill_or_save(x,z,n,'shield')
                y.hurt=self.step_of(a,'shelter',i,refs={s:'sacrifice',fate:'result'},saved=y.id)
                return y.hurt
        return super().kill_or_save(x,y,n,why)

    def fight(self,x,y,g,act,refs):
        start=len(self.log)
        super().fight(x,y,g,act,refs)
        for e in self.log[start:]:
            if e.kind!='win':
                continue
            for captain in (e.a,e.b):
                team=self.teams.get(captain)
                if not team:
                    continue
                fighters=[self.log[n].a for n in e.refs if self.log[n].kind=='aid'
                          and self.log[n].a in team and self.log[n].b==captain]
                for i in fighters:
                    m=team[i]
                    won=captain==e.a
                    m.morale=min(100,m.morale+(12 if won else -25))
                    m.trust+=8 if won else -10
                    self.change(i,captain,12 if won else -9,e.id)
                    for j in fighters:
                        if j<i:
                            self.change(i,j,15,e.id)

    def distribute(self,x,prize):
        a=self.current[x.id]
        if x.traits[2]>=8 and a.vow in self.passion:
            for i,m in list(self.teams[x.id].items()):
                if m.fights:
                    n=self.step_of(a,'cheat',i,refs={prize:'split'},kept=True)
                    self.change(x.id,i,-85,n)
                    self.pledges[m.join]='broken'
                    self.leave(x,i,'desert',n)
            return
        super().distribute(x,prize)
        for i,m in self.teams[x.id].items():
            if m.fights and any(self.log[j].kind=='share' and self.log[j].b==i for j in a.history):
                self.pledges[m.join]='paid'
                m.loyalty=min(100,m.loyalty+12)
                self.change(i,x.id,20,prize)

    def die(self,y,n,killer=None):
        leader=self.captain.get(y.id)
        super().die(y,n,killer)
        if leader:
            for i,m in self.teams[leader].items():
                m.morale-=20
                m.trust-=10
                self.change(i,leader,-8,n)
        a=self.current.get(y.id)
        if not a or not self.teams.get(y.id) or a.key not in ('hunt','save','grain','avenge'):
            return
        if a.goal and (not self.p[a.goal.b].alive or a.goal.end or a.goal.cancelled):
            return
        for i,m in sorted(self.teams[y.id].items(),key=lambda item:-item[1].loyalty):
            z=self.p[i]
            if (z.simple or z.prisoner or z.home!=y.home or i in self.trips or
                    i in self.current or m.loyalty<40 or (a.goal and i in (a.goal.b,a.goal.c))):
                continue
            if a.key=='save' and self.p[a.goal.c].prisoner!=a.goal.b:
                continue
            inherit=self.step_of(a,'succession',i,refs={n:'dead',m.join:'promise'},goal=a.key)
            self.leave(y,i,'succession',inherit)
            g=None
            if a.goal:
                g=self.aim(z,a.key,a.goal.b,a.goal.c,inherit,78)
                if not g:
                    g=next((g for g in z.goals if not (g.end or g.cancelled) and
                            (g.key,g.b,g.c)==(a.key,a.goal.b,a.goal.c)),None)
            self.consider(z,a.key,inherit,70,g)
            if i in self.current:
                for j,other in list(self.teams[y.id].items()):
                    if self.bond(i,j)>=55 and self.p[j].alive:
                        self.leave(y,j,'succession',inherit)
                        other.join=self.step_of(self.current[i],'join',j,fee=0,share=True,
                             capacity=capacity(z),refs={inherit:'promise'})
                        self.teams[i][j]=other
                        self.captain[j]=i
                break
