"""Постройки живут от заселения до разорения и ремонта.
На обычном ходу нет цикла по дворам, дорога на работу не меняет дом.
"""
from dataclasses import dataclass,field,replace
from engine.runtime import YEAR,SEASON
from engine.model import because
from .civic26 import new_domicile


@dataclass
class House:
    site:int
    family:set=field(default_factory=set)
    broken:int=0


class Settlements:
    def __init__(self,*args,**kw):
        self.houses33={}
        self.room33={}
        self.repairs33={}
        self.called33={}
        self.shops33={}
        self.closed33={}
        self.displaced33={}
        self.haven33={}
        self.damage33={}
        super().__init__(*args,**kw)
        for s in self.s:
            for trade in ('forging','mining','magic','pottery','cloth','trade'):
                if s in self.d.STATIONS.get(trade,(s,)):
                    self.shops33[s,trade]=self.s[s].group
        # В стартовых семьях супруги назначены после создания обоих.
        for x in self.p.values():
            if not x.beast and x.spouse and x.id>x.spouse:
                self.house33(x,x.domicile,self.room33.get(x.spouse))

    def add(self,*args,**kw):
        x=super().add(*args,**kw)
        if not x.beast:
            parent=next((self.room33[j] for j in x.parents if j in self.room33
                        and self.p[j].domicile==x.domicile),0)
            self.house33(x,x.domicile,parent)
        return x

    def house33(self,x,site,house=0):
        old=self.room33.get(x.id)
        if old and (old==house or not house and self.houses33[old].site==site):
            return
        if old:
            self.houses33[old].family.discard(x.id)
            self.displaced33.pop(x.id,None)
            self.haven33.pop(x.id,None)
        if not house:
            house=len(self.houses33)+1
            self.houses33[house]=House(site,broken=self.damage33.get(site,0))
        h=self.houses33[house]
        assert h.site==site
        h.family.add(x.id)
        self.room33[x.id]=house
        if h.broken:
            self.displaced33[x.id]=h.broken

    def die(self,y,n,killer=None):
        super().die(y,n,killer)
        house=self.room33.pop(y.id,0)
        if house:
            self.houses33[house].family.discard(y.id)
            self.displaced33.pop(y.id,None)
            self.haven33.pop(y.id,None)

    record_kinds={'marry','move','serve','arrive','annex','conquer'}

    def after_record(self,e):
        if e.kind in ('annex','conquer'):
            site=e.delta.get('site',e.loc)
            for key in self.shops33:
                if key[0]==site:
                    self.shops33[key]=self.s[site].group
            return
        dest=new_domicile(self.log,e)
        if dest is None:
            return
        x=self.p[e.a]
        if e.kind=='marry':
            y=self.p[e.b]
            share=next((self.room33[i] for i in (e.b,e.a) if i in self.room33
                        and self.houses33[self.room33[i]].site==dest and i not in self.displaced33),0)
            self.house33(x,dest,share)
            self.house33(y,dest,self.room33[x.id])
            y.domicile=dest
        else:
            self.house33(x,dest)

    def station(self,x):
        loc=super().station(x)
        if loc is None or not self.closed33 or (loc,x.career.trade) not in self.closed33:
            return loc
        trade=x.career.trade
        open_sites=[site for site,k in self.shops33 if k==trade and (site,k) not in self.closed33
                    and self.distance(x,site)<=4]
        return min(open_sites,key=lambda site:self.distance(x,site),default=None)

    def teacher_ready(self,x,y):
        return (super().teacher_ready(x,y) and (x.home,y.career.trade) not in self.closed33)

    def local_needs(self,s,people):
        for need in super().local_needs(s,people):
            if (s.id,{'mine':'mining','forge':'forging'}.get(need.job)) not in self.closed33:
                yield need

    def production_site(self,x,product):
        loc=super().production_site(x,product)
        if loc is not None and (loc,self.d.RECIPES[product][0]) not in self.closed33:
            return loc

    def fulfill_order(self,x,lot,planned=None):
        if (x.home,x.career.trade) not in self.closed33:
            return super().fulfill_order(x,lot,planned)

    def shift(self,x):
        loss=self.closed33.get((x.home,x.career.trade))
        if loss and self.can_work(x):
            dest=self.station(x)
            self.record('shift_displaced',x.id,why='closed' if dest is None else 'detour',
                        refs={loss:'ruin'},dest=dest,trade=x.career.trade)
        return super().shift(x)

    def break_site33(self,loc,n,percent):
        # Без улиц и координат частичный удар затрагивает долю дворов.
        # Берём подряд, начиная со случайного двора поселения.
        heads=[i for i,h in self.houses33.items() if h.site==loc and h.family and not h.broken]
        shops=[k for k in self.shops33 if k[0]==loc and k not in self.closed33]
        def hit(items):
            if not items:
                return []
            start=self.siege_rng.randrange(len(items))
            return (items[start:]+items[:start])[:max(1,len(items)*percent//100)]
        if percent==100:
            self.damage33[loc]=n
        for i in hit(heads):
            h=self.houses33[i]
            members=sorted(h.family)
            h.broken=self.record('roof_lost',members[0],why=self.log[n].why,loc=loc,
                        refs={n:'ruin'},many=members,house=i)
            for j in members:
                self.displaced33[j]=h.broken
        for key in hit(shops):
            trade=key[1]
            self.closed33[key]=self.record('shop_lost',0,why=trade,loc=loc,refs={n:'ruin'},
                                            owner=self.shops33[key])
        if loc not in self.repairs33:
            self.repairs33[loc]=n
            self.schedule(SEASON,self.rebuild33,loc)

    def land(self,trip,reason=''):
        if trip.action!='rebuild':
            return super().land(trip,reason)
        super().land(replace(trip,origin=trip.dest),reason)
        if reason:
            return
        x=self.p[trip.actor]
        if self.local(x,trip.dest):
            self.rebuild33(trip.dest,x,trip.start)
            self.depart(x,trip.origin,'return',refs={trip.last:'journey'})

    def rebuild33(self,loc,guest=None,road=0):
        g=self.g[self.s[loc].group]
        fee=3*self.d.JOB_PAY
        if guest:
            fee+=self.log[road].delta['paid']
        # Сначала общее дело. Один строитель за сезон чинит одну постройку.
        plans=[(k,n) for k,n in self.closed33.items() if k[0]==loc]
        plans.extend((i,h.broken) for i,h in self.houses33.items() if h.site==loc and h.broken and h.family)
        count=len(plans)
        for i in ([guest.id] if guest else list(self.targets(loc))):
            if not plans or g.treasury<fee:
                break
            x=self.p[i]
            if (x.career.trade not in ('stone','timber') or not self.can_work(x)
                or not self.service_ready(i) or self.guarding(x) or x.blocked>self.t):
                continue
            key,loss=plans.pop(0)
            k='house' if isinstance(key,int) else key[1]
            n=self.record('rebuilt',i,why=k,loc=loc,refs=because((loss,'damage'),(road,'journey')),
                paid=fee,realm=g.id,house=key if k=='house' else 0)
            g.treasury-=fee
            x.receive(fee,n)
            self._income(x,fee)
            x.blocked=max(x.blocked,self.t+1)
            self.leases[i]=self.day+SEASON
            if k=='house':
                self.houses33[key].broken=0
                for j in self.houses33[key].family:
                    self.displaced33.pop(j,None)
                    self.haven33.pop(j,None)
            else:
                del self.closed33[key]
            self.damage33.pop(loc,None)
        if guest:
            return
        if plans:
            source=self.repairs33[loc]
            if count==len(plans) and self.day-self.log[source].day>=YEAR and g.treasury>=fee:
                # Один запрос в сезон. Если в ближайшем селе никого
                # нет, обходим по очереди все достижимые места владения.
                ruler=self.p.get(g.ruler)
                options=[]
                if ruler:
                    for site,s in self.s.items():
                        if site!=loc and s.group==g.id:
                            days,path=self.itinerary(ruler,loc,site,'foot')
                            if path:
                                options.append((days,site))
                if options:
                    turn=self.called33.get(loc,0)
                    days,site=sorted(options)[turn%len(options)]
                    self.called33[loc]=turn+1
                    self.schedule(days,self.builder33,site,loc,source,g.id,fee)
            self.schedule(SEASON,self.rebuild33,loc)
        else:
            self.repairs33.pop(loc,None)
            self.called33.pop(loc,None)

    def builder33(self,site,loc,source,realm,fee):
        if (self.repairs33.get(loc)!=source or self.s[loc].group!=realm
            or self.s[site].group!=realm):
            return
        for i in self.targets(site):
            x=self.p[i]
            if (x.career.trade not in ('stone','timber') or not self.can_work(x)
                or x.blocked>self.t or not self.service_ready(i) or self.guarding(x)
                or i in self.current or i in self.lessons):
                continue
            days,path=self.itinerary(x,site,loc,self.mode(x,'rebuild'))
            # Казна возмещает потраченные на дорогу деньги после ремонта.
            # На обратный путь мастер оставляет часть гонорара.
            if not path:
                continue
            cost=self.provisions(x,days)
            if cost>self.budget(x) or cost>=fee or self.g[realm].treasury<fee+cost:
                continue
            if self.depart(x,loc,'rebuild',refs={source:'damage'}):
                return

    def settle_harvest(self,s,ids):
        super().settle_harvest(s,ids)
        if not self.displaced33:
            return
        # Временный кров и собственный дом различаются. Вдали от дома
        # и за решёткой человек не платит за ночлег в родном селе.
        for j,loss in list(self.displaced33.items()):
            y=self.p[j]
            if y.domicile!=s.id or not self.local(y,s.id) or not self.adult(y) or self.transformed(y):
                continue
            proof=self.haven33.get(j)
            if proof and self.log[proof].day+YEAR>self.day:
                continue
            fee=min(self.budget(y),2*self.d.LOAF)
            if fee>0:
                y.spend(fee)
            n=self.record('shelter_cost',j,why='lodging' if fee else 'exposed',
                          refs={loss:'damage'},paid=max(0,fee))
            if fee<=0:
                y.blocked=max(y.blocked,self.t+1)
            self.haven33[j]=n
