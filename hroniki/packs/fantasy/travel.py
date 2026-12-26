"""Календарь пробы с ремёслами. Номер сезона t остаётся для биографии.
Очередь считает дни только до ближайшего перехода или начала месяца.
"""
from dataclasses import dataclass
from heapq import heappop, heappush
from math import ceil
from engine.model import because

from engine.runtime import Simulation, MONTH, SEASON, YEAR, date
# Дни пешком по межобластным дорогам. Внутри округа кольцо занимает 5–9 дней на ребро.
ROADS={(4,5):12,(9,10):14,(14,15):16,(19,20):10,(0,24):13,(3,7):10,
       (8,13):15,(13,22):19,(16,24):17,(18,24):12,(11,23):20}
SPEED={'foot':1,'horse':.65,'march':1.25,'wagon':1.5,'flight':0}
LOCAL={'buy','land'}
STAY={'move','marry','serve'}


@dataclass
class Trip:
    actor: int
    dest: int
    action: str
    target: int
    goal: object
    refs: dict
    origin: int
    mode: str
    start: int
    last: int
    route: tuple
    pending: int = 0


class Travel:
    daily_log = True

    def init_calendar(self):
        self.trips={}
        self.freight={}

    record_kinds = {'wound'}

    def after_record(self, e):
        n = e.id
        self.blood[e.loc] = n

    def run(self):
        return Simulation.run(self)

    def month_start(self):
        first=self.day
        if first%YEAR==0:
            self.year()
        if first%SEASON==0:
            for i in list(self.captives):
                if self.r.random()<.14:
                    self.wakeup(self.p[i])
            self.beast_season()
        if hasattr(self,"life_month"):
            self.life_month()
        todo=list(self.active)
        self.r.shuffle(todo)
        self.active={}
        for i in todo:
            x=self.p[i]
            if not x.alive:
                continue
            if self.t<x.blocked or i in self.trips:
                self.wakeup(x)
            else:
                self.decide(x)

    def mode(self,x,action):
        if 'wing' in x.goods or x.beast in ('guardian','spirit','ember','hoard','firebird'):
            return 'flight'
        if action=='raid':
            return 'march'
        if not x.beast and (x.service or x.career.trade=='horses'):
            return 'horse'
        return 'foot'

    def gate(self,x,a,b):
        for i in (a,b):
            s=self.s[i]
            if s.gate in ((a,b),(b,a)) and (x.beast or x.clan!=s.group):
                return s

    def days(self,a,b,mode,day):
        if mode=='flight':
            return 1
        key=tuple(sorted((a,b)))
        normal=ROADS.get(key,5+(a+b)%5)
        winter=day//SEASON%4==3
        return ceil(normal*SPEED[mode]*(1.5 if winter else 1))

    def itinerary(self,x,src,dest,mode):
        """Цена ребра известна при отправлении. На каждом узле проверяем заставу."""
        if src==dest:
            return 0,(src,)
        if mode=='flight':
            return 1,(src,dest)
        todo=[(0,(src,))]
        best={src:0}
        while todo:
            cost,path=heappop(todo)
            a=path[-1]
            if a==dest:
                return cost,path
            if cost!=best[a]:
                continue
            for b in self.s[a].links:
                wall=self.gate(x,a,b)
                if wall and wall.wall:
                    continue
                total=cost+self.days(a,b,mode,self.day)
                if total<best.get(b,10**6):
                    best[b]=total
                    heappush(todo,(total,path+(b,)))
        return None,()

    def battlefield(self,x,y,g):
        site=self.s[y.home]
        if self.g[x.clan].war==g.start and site.group==self.g[x.clan].enemy:
            self.routes.clear()
            return site

    def present(self,i):
        return i not in self.trips

    def targets(self,loc):
        return [i for i in self.s[loc].people if i not in self.trips and not self.p[i].prisoner]

    def can_help(self,z,x):
        return z.id not in self.trips and z.home==x.home

    def guarding(self,x):
        # Тюремщик остаётся с пленниками до их освобождения.
        return any(self.p[i].prisoner==x.id for i in self.captives)

    def regular_shift(self,x,place,trip=None):
        self.practice(x,place)

    def shift(self,x):
        if not x.alive or x.prisoner or not self.present(x.id):
            return
        place=self.station(x)
        if place is None:
            return
        if place==x.home:
            self.regular_shift(x,place)
        else:
            self.depart(x,place,'shift')

    def options(self,x,g,near):
        # О людях в дороге и в плену известно до отправления. Изменение
        # положения уже после выхода всё равно проверяется в точке встречи.
        local=[z for z in near if z.id not in self.trips]
        for score,action,b,goal in super().options(x,g,local):
            if action not in LOCAL|{'move','work'}:
                target=self.p[b]
                dest=self.informed_destination(x,target,goal)
                if (goal.key not in ('save','avenge') or dest==x.home) and (b in self.trips or
                        (target.prisoner and action not in ('settle','escape','bribe'))):
                    continue
                if x.home!=dest:
                    days,_=self.itinerary(x,x.home,dest,self.mode(x,action))
                    if days is None:
                        continue
                    score-=days//6
            yield score,action,b,goal

    def undertake(self,x,y,g,act,b,refs):
        if act in LOCAL:
            dest=x.home
        elif act=='move':
            dest=b
        elif act=='work':
            dest=self.station(x)
        else:
            dest=self.informed_destination(x,y,g)
        if dest is None:
            return self.after_action(x,g)
        if dest==x.home:
            if self.obstacle(x,y,g,act,b):
                return self.after_action(x,g)
            return super().undertake(x,y,g,act,b,refs)
        if not self.depart(x,dest,act,b,g,refs):
            self.after_action(x,g)

    def obstacle(self,x,y,g,act,b):
        if not self.valid(x,g):
            if g.key=='save':
                return 'freed' if self.p[g.c].alive and not self.p[g.c].prisoner else 'changed'
            if g.b and not self.p[g.b].alive:
                return 'dead'
            return 'changed'
        if act in LOCAL or act=='work':
            return ''
        if act=='move':
            return 'famine' if self.s[b].crop<len(self.s[b].people) else ''
        if not y.alive:
            return 'dead'
        if y.id in self.trips or y.home!=x.home:
            return 'gone'
        if y.prisoner and act not in ('settle','escape','bribe'):
            return 'prison'
        if act=='marry' and (y.spouse or x.spouse):
            return 'married'
        if act=='ask' and self.g[x.clan].ruler!=b:
            return 'changed'
        if act=='borrow' and (y.money<4 or x.id in y.debts):
            return 'money'
        if act in ('trade','bribe','ransom') and x.money<self.price(x,act,y):
            return 'money'
        if act=='settle' and x.money<x.debts[b][0]:
            return 'money'
        return ''

    def depart(self,x,dest,act,b=0,g=None,refs=None):
        if x.id in self.trips or x.prisoner or not x.alive or x.home==dest:
            return False
        mode=self.mode(x,act)
        estimate,route=self.itinerary(x,x.home,dest,mode)
        reason=''
        if self.guarding(x):
            reason='guard'
        elif not route or (not x.beast and x.odd=='home' and len(route)>7):
            reason='closed'
        # Дорожный рацион на каждый расчётный день. Фураж оплачивает войско.
        group=self.g[x.clan]
        cost=self.provisions(x,estimate)
        subsidy=min(cost,group.treasury) if act=='raid' or x.service==group.ruler and x.service else 0
        if not reason and cost-subsidy>x.money:
            reason='supplies'
        if reason:
            if not x.beast:
                self.record('no_trip',x.id,why=act,refs=refs,dest=dest,reason=reason,cost=cost)
            return False
        group.treasury-=subsidy
        x.spend(cost-subsidy)
        n=self.record('depart',x.id,b if act not in ('move','craft') else 0,g.c if g else 0,why=act,refs=refs,
                      lot=b if act=='craft' else 0,
                      dest=dest,mode=mode,route=route,estimate=estimate,paid=cost-subsidy,subsidy=subsidy)
        trip=Trip(x.id,dest,act,b,g,dict(refs or {}),x.home,mode,n,n,route)
        self.trips[x.id]=trip
        self.next_leg(trip)
        return True

    def next_leg(self,trip):
        x=self.p[trip.actor]
        a,b=trip.route[:2]
        wall=self.gate(x,a,b) if trip.mode!='flight' else None
        if wall and wall.wall:
            _,trip.route=self.itinerary(x,a,trip.dest,trip.mode)
            if not trip.route:
                return self.land(trip,'closed')
            b=trip.route[1]
            wall=self.gate(x,a,b)
        if wall and wall.breach:
            trip.refs[wall.breach]='access'
        duration=self.days(a,b,trip.mode,self.day)+self.crossing(a,b,trip.mode,x)
        trip.pending=self.day+duration
        self.schedule(duration,self.step,trip)

    def step(self,trip):
        x=self.p[trip.actor]
        if self.trips.get(x.id) is not trip:
            return
        a,b=trip.route[:2]
        assert a==x.home and trip.pending==self.day
        trip.last=self.record('leg',x.id,why=trip.action,loc=b,refs={trip.last:'road'},
                              journey=trip.start,origin=a,days=self.day-self.log[trip.last].day)
        self.move(x,b,trip.last)
        trip.route=trip.route[1:]
        self.pickup(x)
        self.read_board(x)
        if trip.goal and trip.goal.cancelled and trip.goal.key in ('raid','save','avenge'):
            self.land(trip,'recalled')
        elif b==trip.dest:
            self.land(trip)
        else:
            self.next_leg(trip)

    def stop_travel(self,x,n):
        trip=self.trips.pop(x.id,None)
        if trip:
            self.record('miss',x.id,why=trip.action,refs={trip.last:'road',n:'dead'},
                        journey=trip.start,reason='death',dest=trip.dest)

    def land(self,trip,reason=''):
        x=self.p[trip.actor]
        self.trips.pop(x.id)
        g,act,b=trip.goal,trip.action,trip.target
        y=self.p.get(b)
        if not reason and g:
            reason=self.obstacle(x,y,g,act,b)
        if not reason and act=='pursuit' and (not y.alive or y.home!=x.home or b in self.trips):
            reason='gone'
        if not reason and act=='ravage' and not self.targets(x.home):
            reason='gone'
        refs={trip.last:'road'}
        if reason=='recalled':
            notice=x.bulletin if g.key=='raid' else x.reports.get(
                ('cell' if g.key=='save' else 'murder',g.c))
            if notice:
                refs[notice]='update'
        n=self.record('miss' if reason else 'arrive',x.id,why=act,refs=refs,
                      journey=trip.start,dest=trip.dest,days=self.day-self.log[trip.start].day,reason=reason)
        if x.beast:
            self.reach_den(x,act,reason)
        if reason:
            if g and not g.cancelled:
                self.after_action(x,g)
            elif g:
                self.wakeup(x)
        elif g:
            trip.refs[n]='arrival'
            super().undertake(x,y,g,act,b,trip.refs)
        elif act=='refuge39' and getattr(self,'stage',0)>=39:
            self.settle39(x,trip,n)
            return
        elif act=='shift':
            self.regular_shift(x,x.home,trip)
        elif act=='craft':
            self.fulfill_order(x,self.goods[b])
        elif act=='pursuit':
            guard=next((self.p[i] for i in self.wild if self.p[i].beast=='guardian' and
                        self.p[i].alive and i not in self.trips and self.p[i].home==x.home),None)
            self.hunt(x,y,guard)
        elif act=='ravage':
            super().raid_site(x,x.home,[n])
        if not x.alive or x.beast or x.prisoner or act=='return':
            return
        if not reason and act in STAY and g.end:
            return
        if x.home!=trip.origin and not self.guarding(x):
            self.depart(x,trip.origin,'return',refs={n:'visit'})

    def raid_site(self,x,loc,links):
        if x.home==loc:
            return super().raid_site(x,loc,links)
        self.depart(x,loc,'ravage',refs=because(*[(j,'access') for j in links]))

    def roam(self,x,dest):
        if x.alive and x.home!=dest and dest in self.s[x.home].links:
            return self.depart(x,dest,'roam')

    def start_hunt(self,x,y,guard):
        if x.home==y.home:
            return self.hunt(x,y,guard)
        self.depart(x,y.home,'pursuit',y.id)
