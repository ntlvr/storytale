"""Мир 37. Сначала нужда и препятствие, затем предложение и выбор человека."""
from dataclasses import dataclass

from engine.model import Life, because
from engine.runtime import YEAR
from .people27 import link
from .tidings import Message

FORCE = {'hunt','avenge','save','revolt'}
PERSONAL = {'heal','cleanse','return_dead','restore','youth'}


@dataclass
class Need:
    x: object
    wish: str
    target: int
    ward: int
    cause: int
    urgency: int
    obstacle: str
    arc: object = None
    proof: int = 0
    coins: int = 0


class Desires:
    def __init__(self,*args,**kwargs):
        self.influence37 = {}
        self.mysteries37 = {}
        self.destitute37 = {}
        self.contracts37 = {}
        self.gifts37 = {}
        super().__init__(*args,**kwargs)

    record_kinds={'inquiry','join','decline','ransom','news','deny'}

    def after_record(self,e):
        if e.kind=='deny' and e.delta.get('request') in ('ask','borrow'):
            self.destitute37[e.a]=e.id
        elif e.kind=='inquiry' and e.why=='unknown':
            self.mysteries37[e.a,e.c]=e.id
        elif e.kind=='news' and e.why!='rumor':
            self.mysteries37.pop((e.a,e.c),None)
        elif e.kind in ('join','decline') and e.a in self.influence37 and not e.delta['veto']:
            n=self.influence37[e.a]
            e.refs[n]='influence'
            e.delta['authority']=self.log[n].delta['authority']
        elif e.kind=='ransom' and e.a in self.contracts37:
            pact=self.log[self.contracts37[e.a]]
            if pact.why=='ransom' and pact.delta['ward']==e.c:
                e.refs[self.gifts37[e.a]]='gold'

    def can_ask37(self,x):
        return (not x.beast and x.id not in self.offered and x.id not in self.promised
                and self.local(x,x.home) and self.adult(x) and not self.transformed(x)
                and x.id not in self.stone and not self.ban(x.id,'speech')
                and 'voice' not in self.scars.get(x.id,())
                and self.devil.id not in x.enemies and x.id not in self.devil.enemies)

    def truth37(self):
        # Улика нужна человеку, уже искавшему свидетелей. Для выбора дела
        # он не знает, ошибочен ли слух и кто на самом деле совершил убийство.
        for (i,j),n in list(self.mysteries37.items()):
            x=self.p[i]
            report=x.reports.get(('murder',j))
            if (not x.alive or i in self.offered or self.day-self.log[n].day>YEAR
                    or (report and self.log[report].why!='rumor') or (i,j) in self.excluded):
                del self.mysteries37[i,j]
                continue
            fact=link(self.log[n],'fact')
            if not self.can_ask37(x) or self.log[fact].delta.get('liability')!='murder':
                continue
            if x.values['justice']<65 and x.odd!='feud':
                continue
            if j in x.enemies or 'truth' in x.goods:
                continue
            urgency=48+x.values['justice']//3+x.values['family']//5+6*(x.odd=='feud')
            yield Need(x,'revelation',0,j,n,urgency,'no_witness',proof=report or fact)

    def obstacles37(self,x,y,ward,a,cause):
        """Рассматриваем доступную подмогу, известную цену выкупа и прошлые неудачи."""
        wish=a.key if a else 'save'
        if not self.can_ask37(x) or not y.alive or y.id==x.id or y.id in x.friends:
            return
        if ward and (x.id,ward) in self.excluded:
            return
        if wish=='save' and (not ward or not self.p[ward].alive or self.p[ward].prisoner!=y.id
                             or not self.knows_capture(x,self.p[ward])):
            return
        if wish=='avenge' and (not ward or self.p[ward].alive or y.prisoner):
            return
        if wish=='revolt' and (not self.ruler(y.id) or x.simple):
            return
        if wish=='hunt' and (not self.personal.get(y.id,{}).get(x.id)
                              and y.id not in x.enemies and not self.grievances.get(x.id,{}).get(y.id)):
            return
        refusal=next((n for n in reversed(a.history) if self.log[n].kind in ('decline','deny')),0) if a else 0
        failures=a.failures if a else 0
        own=self.strength(x)+sum(self.strength(z) for z in self.companions(x,y))
        danger=self.strength(y)
        family=x.values['family']
        if wish=='save':
            if not y.beast and not y.prisoner:
                cost=self.price(x,'ransom',y)
                notice=x.reports['cell',ward]
                place=self.log[notice].delta['place']
                days,path=self.itinerary(x,x.home,place,self.mode(x,'ransom'))
                if (path and not self.ban(x.id,'money') and x.id not in self.captain
                        and (not self.teams.get(x.id) or a and a.goal)):
                    shortage=cost+self.provisions(x,days)-x.money
                    if shortage>0 and not self.guarding(x) and not self.ban(x.id,'depart'):
                        yield Need(x,'ransom',y.id,ward,cause,74+family//4+min(15,failures*5),
                                   'shortfall',a,refusal,shortage)
                    elif not failures and not refusal:
                        return
            intensity=a.intensity if a else 55+family//3
        else:
            intensity=a.intensity
        if not failures and not refusal and own>=danger:
            return
        if wish=='revolt' and (refusal or (not self.companions(x,y) and x.values['authority']>=70)):
            yield Need(x,'influence',y.id,0,cause,intensity+min(15,5*failures),
                       'declined' if refusal else 'alone',a,refusal)
            return
        if (self.ban(x.id,'attack') or not self.itinerary(x,x.home,y.home,self.mode(x,wish))[1]
                or (wish=='avenge' and self.wants_court(x,y) and self.court_officer(x,y))):
            return
        reason='declined' if refusal else 'failed' if failures else 'outmatched'
        proof=refusal or (a.history[-1] if a and a.history else 0)
        yield Need(x,wish,y.id,ward,cause,intensity+min(18,failures*6),reason,a,proof)

    def options(self,x,g,near):
        # Полученные под выкуп деньги возвращают смысл переговорам.
        # Ранжируем среди доступных действий. Пленитель всё ещё вправе отказать.
        n=self.contracts37.get(x.id)
        for score,act,b,goal in super().options(x,g,near):
            if (n and act=='ransom' and self.log[n].why=='ransom'
                    and self.log[n].delta['ward']==goal.c and self.log[n].delta['target']==b):
                score+=x.values['family']//3+2*x.traits[1]
            yield score,act,b,goal

    def undertake(self,x,y,g,act,b,refs):
        n=self.contracts37.get(x.id)
        if (n and act=='ransom' and self.log[n].why=='ransom'
                and self.log[n].delta['ward']==g.c and self.log[n].delta['target']==b):
            refs=dict(refs)
            refs[self.gifts37[x.id]]='gold'
        return super().undertake(x,y,g,act,b,refs)

    def needs37(self):
        yield from self.truth37()
        for i,n in list(self.destitute37.items()):
            x=self.p[i]
            if not x.alive or i in self.offered or self.day-self.log[n].day>YEAR:
                del self.destitute37[i]
                continue
            if not self.can_ask37(x) or not x.food or x.food!=self.s[x.home].famine:
                continue
            missing=self.price(x,'buy')-x.money
            if missing>0 and not self.ban(i,'money'):
                yield Need(x,'wealth',0,0,x.food,70+x.values['family']//4,'denied',proof=n,coins=missing)
        for a in list(self.current.values()):
            if a.end or a.goal and (a.goal.end or a.goal.cancelled):
                continue
            x=self.p[a.owner]
            v=self.log[a.vow]
            if a.key in FORCE and v.b:
                yield from self.obstacles37(x,self.p[v.b],v.c,a,v.id)
            elif (a.key=='grain' and self.can_ask37(x) and x.food
                  and self.s[x.home].famine==x.food and x.money<self.price(x,'buy')
                  and not self.ban(x.id,'money')):
                yield Need(x,'wealth',0,0,v.id,a.intensity,'famine',a,x.food,self.price(x,'buy')-x.money)
        # Даже у простого жителя бывает срочное дело без великой клятвы.
        for i in sorted(self.captives):
            z=self.p[i]
            if not z.prisoner or not z.alive or z.beast:
                continue
            for j in self.kin(z):
                x=self.p[j]
                if j in self.current or x.beast or not self.knows_capture(x,z):
                    continue
                if not any(g.key=='save' and g.c==i and g.b==z.prisoner and not (g.end or g.cancelled)
                           for g in x.goals):
                    continue
                yield from self.obstacles37(x,self.p[z.prisoner],i,None,x.reports['cell',i])
        for need in self.personal37():
            if self.can_ask37(need[0]):
                r=Need(*need)
                if r.wish in ('cleanse','restore'):
                    r.proof=self.hardship37(r.x,r.cause)
                yield r

    def life_month(self):
        super().life_month()
        if not self.devil or not self._surgeon(self.devil):
            return
        for need in sorted(self.needs37(),key=lambda r:-r.urgency):
            if self.bargain37(need):
                break

    def tempt(self,x,a):
        v=self.log[a.vow]
        if v.b and not a.end and a.key in FORCE and not (a.goal and (a.goal.end or a.goal.cancelled)):
            for need in self.obstacles37(x,self.p[v.b],v.c,a,v.id):
                return self.bargain37(need)

    def bargain37(self,r):
        x,wish,t,j=r.x,r.wish,r.target,r.ward
        if not self.devil or not self._surgeon(self.devil) or not self.can_ask37(x):
            return
        if wish in ('ransom','wealth') and self.ban(x.id,'money'):
            return
        price=self.choose_price37(x,wish,t,j)
        if not price:
            return
        due=self.day+YEAR
        refs=because((r.cause,'cause'),(r.proof if r.proof!=r.cause else 0,'obstacle'))
        if r.arc and r.arc.key==wish:
            motive=r.arc.vow
        else:
            motive=self.record('plea',x.id,t,j,why=wish,refs=refs,obstacle=r.obstacle)
        terms=self.offer_price(x,t,j,wish,{motive:'vow'},price,due)
        urgency=r.urgency+3*x.traits[0]+x.traits[3]
        cost=self.price_cost(x,price)
        resistance=79+x.values['freedom']//5+cost
        a=r.arc or Life(x.id,wish,r.cause,motive,r.urgency)
        accept,choice=self.pact_choice31(x,a,price,urgency,resistance)
        refs={terms:'terms',motive:'vow'}
        if r.proof and r.proof!=motive:
            refs[r.proof]='obstacle'
        n=self.record('pact' if accept else 'refuse_pact',x.id,self.devil.id,
            why=wish,refs=refs,price=price,price_name=self.log[terms].delta['price_name'],
            person=self.log[terms].delta['person'],target=t,ward=j,due=due,urgency=urgency,
            resistance=resistance,obstacle=r.obstacle,bonus=8 if accept and wish in FORCE else 0,
            **choice)
        if r.arc:
            r.arc.history.append(n)
        self.offered.add(x.id)
        self.devil.wake=due
        if accept:
            self.promised[x.id]=price
            self.contracts37[x.id]=n
            self.schedule(YEAR,self.collect_sight,x,n)
            if wish in FORCE:
                self.pacts[x.id]=n
                effect=n
                if x.traits[3]>=6 or x.values['knowledge']>=65:
                    self.devil_lesson(x,n)
            elif wish in PERSONAL:
                effect=self.fulfil37(x,wish,t,j,r.cause,n)
            elif wish in ('ransom','wealth'):
                effect=self.record('devil_gold',x.id,t,j,why=wish,refs={n:'pact'},
                                   before=x.money,amount=r.coins)
                x.receive(r.coins,effect)
                self.log[effect].delta['after']=x.money
                self.wakeup(x)
            elif wish=='revelation':
                fact=link(self.log[r.cause],'fact')
                killer=self.log[fact].a
                effect=self.record('revelation',x.id,killer,j,why=wish,refs={n:'pact',fact:'fact'})
                self.hear(x,Message(fact,'witness',x.home,x.id,x.clan,killer,self.devil.id,effect))
            elif wish=='influence':
                effect=self.record('devil_voice',x.id,t,why=wish,refs={n:'pact'},authority=18,until=due)
                self.influence37[x.id]=effect
            elif self.stage>=39:
                effect=self.grant39(r,n)
            else:
                raise ValueError(wish)
            assert effect, (wish,n)
            self.gifts37[x.id]=effect
        return n

    def collect_sight(self,x,n):
        # Годовая сила заканчивается в момент расчёта. Для прочих чудес
        # используем тот же сбор долга, не выдавая силу или магию между делом.
        self.influence37.pop(x.id,None)
        self.contracts37.pop(x.id,None)
        self.pacts[x.id]=n
        super().collect_sight(x,n)
