"""За пересадкой едут сами. Поездка не бронирует хирурга."""
from dataclasses import replace
from engine.model import because
from engine.runtime import SEASON, YEAR
from .anatomy import GIFTS
from .grafts35 import OUTCOMES, chances
from .people27 import link


class Masters:
    def masters36(self):
        return [h for h in self.p.values() if not h.beast and self.local(h,h.home)
                and self._surgeon(h) and self.can_work(h)
                and (h.home,h.career.trade) not in self.closed33]

    def shelf_life(self,o):
        return self.log[o.origin].day + YEAR - self.day

    def road36(self,x,dest,remaining):
        if (x.id in self.captain or self.teams.get(x.id) or self.ban(x.id,'depart')
                or (x.id in self.outcasts and self.log[self.outcasts[x.id]].delta['forbidden']==dest)):
            return
        if (ban:=self.ban(x.id,'visit')) and (ban,dest) not in self.invitations:
            if not any(i in x.friends or i in self.kin(x) for i in self.targets(dest)):
                return
        mode=self.mode(x,'seek_master')
        days,route=self.itinerary(x,x.home,dest,mode)
        if not route or (x.odd=='home' and len(route)>7):
            return
        # Препятствия и пошлины обнаружатся на дороге, не при выборе пути.
        if days<remaining:
            return days,self.provisions(x,days)

    def find_master(self,x,o,masters,reserve):
        remaining=self.shelf_life(o)
        if remaining<=0 or x.career.rank<10 or not self.patient35(x,o):
            return None,0
        money=self.budget(x)-(reserve if x.id!=o.owner else 0)
        if money<0:
            return None,0
        # Сначала свой город. При равной длине пути важнее умение.
        choices=[]
        for h in masters:
            if h.id==x.id or h.id in x.enemies or x.id in h.enemies:
                continue
            days=fare=0
            if h.home!=x.home:
                road=self.road36(x,h.home,remaining)
                if road is None or road[1]>money:
                    continue
                days,fare=road
            choices.append((days,-h.career.rank,h.id,fare))
        if choices:
            _,_,i,fare=min(choices)
            return self.p[i],fare
        if self.devil and self._surgeon(self.devil) and self.devil_price36(x,o):
            return self.devil,0
        return None,0

    def devil_price36(self,x,o):
        if (x.id in self.offered or self.ban(x.id,'speech') or 'voice' in self.scars.get(x.id,())
                or self.devil.id in x.enemies or x.id in self.devil.enemies):
            return
        a=self._organ_intent(x,o.kind)
        # Та же срочность, что у обычной сделки. Пока есть время, можно ждать.
        if not ((a and (a.failures or a.intensity>=65)) or
                (o.kind=='troll' and self._recent_wound(x)) or self.shelf_life(o)<=SEASON):
            return
        ward=self.log[a.vow].c if a else 0
        close=ward and ward in (*x.parents,*x.children,x.spouse,*self.kin(x),*x.friends)
        return self.price34(x,a,close,organ=o.kind)

    def candidate35(self,x,organ,surgeon):
        if self.shelf_life(organ)<=0:
            return False
        if surgeon is self.devil:
            return self.find_master(x,organ,self.masters36(),0)[0] is surgeon
        return (super().candidate35(x,organ,surgeon) and self.can_work(surgeon)
                and (surgeon.home,surgeon.career.trade) not in self.closed33
                and surgeon.id not in x.enemies and x.id not in surgeon.enemies)

    def consent(self,x,o,healer,a):
        if healer is not self.devil:
            return super().consent(x,o,healer,a)
        key=x.id,o.id,healer.id
        # Торги и сама операция происходят в одном действии.
        old=self.consents.get(key)
        if old and self.log[old].day==self.day:
            return self.log[old].delta['accept']
        price=self.devil_price36(x,o)
        if not price:
            return False
        vow=self.log[a.vow] if a else None
        injury=x.hurt if o.kind=='troll' and self._recent_wound(x) else 0
        refs=because((o.last,'organ'),(a.vow if a else 0,'vow'),(injury,'wound'))
        terms=self.offer_price(x,vow.b if a else 0,vow.c if a else 0,
                               a.key if a else 'wound' if self.stage>=37 else o.kind,refs,price,self.day)
        ask=self.log[link(self.log[terms],'wish')]
        ask.delta.update(effect=GIFTS[o.kind].effect,trade=x.career.trade,
                         remaining=self.shelf_life(o),urgency='vow' if a and
                         (a.failures or a.intensity>=65) else 'wound' if injury else 'decay')
        weights=chances(100)
        risk=100-weights[0]
        cost=self.price_cost(x,price)
        benefit=x.values['adventure']+4*x.traits[0]+25*bool(a)-cost
        if self.stage>=37:
            benefit=self.desperation37(x,a,injury)-cost
        accept,extra=self.graft_choice31(x,healer,benefit,risk)
        self.consents[key]=self.record('graft_choice',x.id,healer.id,why=o.kind,
            refs=because((o.last,'organ'),(a.vow if a else 0,'wish'),(terms,'terms')),
            rank=100,surgeon='devil',risk=risk,chances=dict(zip(OUTCOMES,weights)),
            price=price,person=self.log[terms].delta['person'],price_cost=cost,
            accept=accept,**extra)
        if not accept:
            self.offered.add(x.id)
            healer.wake=self.day+YEAR
        return accept

    def visit_master(self,x,o,h):
        decision=self.consents[x.id,o.id,h.id]
        return self.depart(x,h.home,'seek_master',h.id,refs={o.last:'organ',decision:'consent'})

    def land(self,trip,reason=''):
        if trip.action!='seek_master' or reason:
            return super().land(trip,reason)
        first=len(self.log)
        super().land(replace(trip,origin=trip.dest))
        arrival=next(e for e in self.log[first:] if e.kind=='arrive' and e.delta['journey']==trip.start)
        x,h=self.p[trip.actor],self.p[trip.target]
        o=self.organs[self.log[link(self.log[trip.start],'organ')].delta['organ']]
        if o.used or o.owner!=x.id:
            miss='lost'
        elif self.shelf_life(o)<=0:
            self._discard(o,'decay')
            miss='decay'
        elif not self.local(h,trip.dest):
            miss='gone'
        elif not self._surgeon(h) or not self.candidate35(x,o,h):
            miss='unavailable'
        else:
            miss='' if self._graft(o,h,arrival=arrival.id) else 'refused'
        if miss:
            arrival.delta['graft_miss']=miss
        if not x.beast and self.local(x,trip.dest):
            self.depart(x,trip.origin,'return',refs={arrival.id:'visit'})
