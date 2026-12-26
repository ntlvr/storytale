"""Право собственности переходит на торгах. Пользоваться покупкой можно
только после доставки. Если получатель уехал, обоз идёт к новому адресу.
"""
from dataclasses import dataclass
from math import ceil
from .economy import auction


@dataclass
class Cargo:
    node: int
    owner: int
    source: int
    last: int
    lot: object = None
    upgrade: tuple = ()
    use: tuple = ()
    price: int = 0


class Freight:
    def has_weapon_order(self,x):
        return x.id in self.armed or any(c.lot and c.lot.kind=='blade' and c.lot.owner==x.id
                                        for c in self.freight.values())

    def ship(self,x,src,n,lot=None,upgrade=(),use=(),price=0):
        days,route=self.itinerary(x,src,x.home,'wagon')
        fee=min(max(0,price-1),ceil((days or 0)/30))
        m=self.record('dispatch',x.id,why='market' if price or upgrade else 'estate',
                      loc=src,refs={n:'order'},order=n,lot=lot.id if lot else 0,
                      route=route,dest=x.home,estimate=days,fee=fee)
        c=Cargo(src,x.id,n,m,lot,upgrade,use,price)
        key=lot.id if lot else -n
        assert key not in self.freight
        self.freight[key]=c
        self.forward(key,c)
        return fee

    def forward(self,key,c):
        if self.freight.get(key) is not c:
            return
        owner=c.lot.owner if c.lot else c.owner
        x=self.p[owner]
        if not x.alive:
            self.freight.pop(key)
            self.record('undelivered',owner,why='death',loc=c.node,refs={c.last:'order'},order=c.source)
            return
        if x.id in self.trips:
            # Участник на дороге недоступен. Ждём его следующего узла.
            self.schedule(max(1,self.trips[x.id].pending-self.day),self.forward,key,c)
            return
        if c.node!=x.home:
            _,path=self.itinerary(x,c.node,x.home,'wagon')
            if not path:
                self.schedule(30,self.forward,key,c)
                return
            b=path[1]
            delay=self.days(c.node,b,'wagon',self.day)+self.crossing(c.node,b,'wagon')
            self.schedule(delay,self.cargo_step,key,c,b,delay)
            return
        self.freight.pop(key)
        n=self.record('delivery',x.id,why='caravan',loc=c.node,refs={c.last:'road',c.source:'order'},
                      order=c.source,lot=c.lot.id if c.lot else 0,days=self.day-self.log[c.source].day)
        if c.upgrade:
            slot,item=c.upgrade
            old=x.equipment[slot]
            if old is None or old.quality<item.quality:
                x.equipment[slot]=item
            elif slot=='weapon' and old.lot and (not x.reserve_weapon or x.reserve_weapon.quality<item.quality):
                x.reserve_weapon=item
            return
        lot=c.lot
        lot.receipt=n
        if lot.kind=='blade':
            if x.id not in self.armed:
                lot.equipped=True
                self.equip_blade(x,lot,lot.last)
        elif x.id==c.owner and not x.prisoner and c.use:
            self.fulfill_order(x,lot,c.use)

    def cargo_step(self,key,c,b,delay):
        if self.freight.get(key) is not c:
            return
        c.last=self.record('freight_leg',c.lot.owner if c.lot else c.owner,
                           loc=b,why='caravan',refs={c.last:'road'},order=c.source,
                           origin=c.node,days=delay)
        c.node=b
        self.forward(key,c)

    def fulfill_order(self,x,lot,planned=None):
        # За дни пути спрос, наличие стали, состояние пленника и деньги
        # заказчика могли измениться. Сырьё остаётся у владельца до ярмарки.
        if lot.used or lot.owner!=x.id:
            return
        use=self.use_for(x,lot)
        if not use or (planned and use[1:3]!=planned[1:3]):
            return
        last=self.log[lot.last]
        raw=last.delta['price'] if last.kind=='sale' else self.material_floor(lot,x,1)
        clients=[]
        if use[1]=='blade':
            costs=self.blade_cost(raw,self.counts['blade'])
            if self.budget(x)<costs['steel']:
                return
            self.weapon_needs=[(p,need) for p in self.p.values()
                if p.alive and not p.beast and not p.prisoner and p.id not in self.trips
                and self.t-p.born>=60 and (need:=self.weapon_need(p))]
            clients=self.customers(x,last.a)
            if not auction(sum(costs.values()),clients):
                return
        self.deliver(x,lot,use,clients,raw)
