"""Мир 37. Ищут средство для дела, а не повод избавиться от трофея."""
from dataclasses import replace

from engine.model import because
from .anatomy import GIFTS
from ..people.reasons import link


class Trophies:
    def __init__(self,*args,**kwargs):
        self.trophy_attempts37=set()
        super().__init__(*args,**kwargs)

    def heirs37(self,ids):
        return [i for i in ids if self.p[i].alive and not self.p[i].beast]

    def become35(self,x,m):
        # Человеческое снаряжение остаётся там, где прошла пересадка.
        n=m.changed
        loc=self.log[n].loc
        if x.plots:
            family=self.heirs37([*x.children,*self.kin(x)])
            self.leave_plots(x,next(iter(family),0),n,reason='change')
        if x.id in self.armed:
            lot=self.goods[self.armed[x.id]]
            self.remove_blade(x)
            lot.equipped=False
            lot.last=self.record('cache',x.id,why='change',loc=loc,
                                 refs={n:'change',lot.last:'held'},lot=lot.id)
            lot.owner=0
            self.vault[lot.id]=loc
        for slot,item in x.equipment.items():
            r=self._worn(item)
            x.equipment[slot]=None
            if r:
                r.owner,r.place=0,loc
                self.lost_gear[item.source]=r
                self._relic_note(r,'relic_lost',x.id,0,'change',n)
        super().become35(x,m)

    def _organ_intent(self,x,kind):
        a=super()._organ_intent(x,kind)
        if not a:
            return
        foe=self.p.get(self.log[a.vow].b)
        if not foe or not foe.alive or foe.id==x.id:
            return
        if kind=='basilisk' and (foe.equipment['armor'] or 'sight' in self.scars.get(x.id,())):
            return
        if a.key=='save':
            ward=self.p.get(self.log[a.vow].c)
            if not ward or not ward.alive or (x.id,ward.id) in self.excluded:
                return
        # Поражение или превосходство противника объясняют поиск дополнительной силы.
        if a.failures or self.strength(x)<=self.strength(foe):
            return a

    def wound37(self,x):
        if not self._recent_wound(x):
            return 0
        # Регенерация полезна раненому. У кого есть лечение рядом,
        # нет причины ради этой раны искать запретного хирурга.
        if any(self.p[i].career.trade=='medicine' and self.can_work(self.p[i])
               and i not in x.enemies and x.id not in self.p[i].enemies
               for i in self.targets(x.home)):
            return 0
        return x.hurt

    def devil_price36(self,x,o):
        if (x.id in self.offered or self.ban(x.id,'speech') or 'voice' in self.scars.get(x.id,())
                or self.devil.id in x.enemies or x.id in self.devil.enemies):
            return
        a=self._organ_intent(x,o.kind)
        if a and (a.failures or a.intensity>=65):
            vow=self.log[a.vow]
            return self.choose_price37(x,a.key,vow.b,vow.c,organ=o.kind)
        if o.kind=='troll' and self.wound37(x):
            return self.choose_price37(x,'wound',0,0,organ=o.kind)

    def desperation37(self,x,a,injury):
        # Близость порчи трофея не повышает готовность платить.
        if a:
            return a.intensity+8*a.failures+3*x.traits[0]
        assert injury
        return x.values['immortality']+3*x.traits[0]+15*(x.fear=='death')

    def consent(self,x,o,healer,a):
        if healer is self.devil:
            return super().consent(x,o,healer,a)
        # После дороги за мастером первоначальная причина могла отпасть.
        key=x.id,o.id,healer.id
        old=self.consents.get(key)
        if old:
            before=self.log[old]
            vow=link(before,'wish')
            wound=link(before,'wound')
            if ((vow and (not a or a.vow!=vow)) or
                    (wound and (wound!=x.hurt or not self._recent_wound(x)))):
                self.consents.pop(key)
                return False
        ok=super().consent(x,o,healer,a)
        if self.consents[key]!=old and o.kind=='troll' and self._recent_wound(x):
            self.log[self.consents[key]].refs[x.hurt]='wound'
        return ok

    def _use_organ(self,o):
        # Владелец согласился дождаться покупателя. Его перемещения и смерть
        # остаются возможны, а просроченный орган по-прежнему пропадает.
        for t in self.trips.values():
            if t.action=='seek_trophy' and t.target==o.owner and o.last in t.refs:
                return
        super()._use_organ(o)

    def gift37(self,seller,x):
        if ((seller.id,x.id) in self.excluded or self.ban(seller.id,'kin_help')
                or seller.food or seller.id in self.stone or seller.prisoner):
            return '',0
        debt=self.debt34(seller.id,x.id)
        if debt and self.log[debt].kind in ('release','spare','ransom','pulled_out','hero_oath'):
            return 'debt',debt
        if x.id in self.kin(seller) and seller.values['family']>seller.values['wealth']:
            return 'kin',0
        return '',0

    def remote_offer37(self,o,reserve,uses,masters):
        seller=self.p[o.owner]
        if seller.beast:
            return False
        remaining=self.shelf_life(o)
        if o.kind=='troll':
            people=(x for x in self.p.values() if x.alive and not x.beast and self._recent_wound(x))
        elif GIFTS[o.kind].power or o.kind=='basilisk':
            people=(self.p[i] for i in self.current)
        else:
            return False
        bids=[]
        gifts=[]
        local=max((bid[0] for bid in uses),default=0)
        for x in people:
            if (x.id==seller.id or x.career.rank<10 or not self.patient35(x,o)
                    or x.id in seller.enemies or seller.id in x.enemies):
                continue
            a=self._organ_intent(x,o.kind)
            injury=self.wound37(x) if o.kind=='troll' else 0
            if not a and not injury:
                continue
            if (x.id,o.last,seller.home,a.vow if a else injury) in self.trophy_attempts37:
                continue
            value=(20+x.values['immortality']//2+x.values['adventure']//2
                   +30*bool(x.hero.rank)+45*bool(a)+35*bool(injury)-x.values['knowledge']//4)
            gift,debt=self.gift37(seller,x)
            if self._organ_intent(seller,o.kind) or o.kind=='troll' and self._recent_wound(seller):
                gift,debt='',0
            if not gift and (value<95 or x.home==seller.home or self.budget(x)<reserve):
                continue
            road=(0,0) if x.home==seller.home else self.road36(x,seller.home,remaining)
            if not road:
                continue
            days,fare=road
            # Учитываем и второй переход от продавца к мастеру.
            costs=[]
            for h in masters:
                if h==x or h.id in x.enemies or x.id in h.enemies:
                    continue
                reach,route=self.itinerary(x,seller.home,h.home,self.mode(x,'seek_master'))
                if route and days+reach<remaining:
                    costs.append(self.provisions(x,reach))
            if not costs and not (self.devil and self._surgeon(self.devil) and self.devil_price36(x,o)):
                continue
            limit=min(self.budget(x)-fare-min(costs,default=0),reserve*value//95)
            if gift and limit>=0:
                gifts.append((value,-days,x.id,a,injury,gift,debt))
            elif limit>=reserve and limit>local:
                bids.append((limit,-days,x.id,a,injury))
        if gifts:
            _,_,i,a,injury,gift,debt=max(gifts)
            limit=second=price=0
        elif bids:
            bids.sort(reverse=True)
            limit,_,i,a,injury=bids[0]
            second=max(local,bids[1][0] if len(bids)>1 else 0)
            price=max(reserve,second+1)
            gift,debt='',0
        else:
            return False
        x=self.p[i]
        proof=a.vow if a else injury
        why=a.key if a else 'wound'
        n=self.record('seek_trophy',i,seller.id,why=why,
            refs=because((proof,'vow' if a else 'wound'),(o.last,'organ'),(debt,'obligation')),
            organ=o.id,species=o.kind,gift=gift,
            dest=seller.home,ask=reserve,second=second,limit=limit,price=price)
        if x.home==seller.home:
            miss=self.collect_trophy37(x,seller,self.log[n],None)
            if not miss or o.owner==x.id:
                return True
            self.log[n].delta['trophy_miss']=miss
            self.trophy_attempts37.add((x.id,o.last,seller.home,proof))
            return True
        if self.depart(x,seller.home,'seek_trophy',seller.id,refs={n:'purpose',o.last:'organ'}):
            self.trophy_attempts37.add((x.id,o.last,seller.home,proof))
            return True
        return False

    def collect_trophy37(self,x,seller,request,arrival):
        d=request.delta
        o=self.organs[d['organ']]
        if o.used or o.owner!=seller.id or o.last!=link(request,'organ'):
            return 'lost'
        if self.shelf_life(o)<=0:
            self._discard(o,'decay')
            return 'decay'
        if not self.local(seller,x.home) or seller.beast:
            return 'gone'
        if x.id in seller.enemies or seller.id in x.enemies:
            return 'enemies'
        a=self._organ_intent(x,o.kind)
        if request.why=='wound':
            if not self._recent_wound(x) or x.hurt!=link(request,'wound'):
                return 'healed'
        elif not a or a.vow!=link(request,'vow'):
            return 'changed'
        if d['gift'] and self.gift37(seller,x)!=(d['gift'],link(request,'obligation')):
            return 'changed'
        if self.budget(x)<d['price']:
            return 'money'
        h,_=self.find_master(x,o,self.masters36(),d['price'])
        if not h:
            return 'unavailable'
        if not self.consent(x,o,h,a):
            return 'refused'
        refs=because((request.id,'purpose'),(arrival.id if arrival else 0,'arrival'),
                     (link(request,'obligation'),'obligation'))
        if d['gift']:
            n=self._organ_event(o,'organ_pass',seller.id,x.id,why=d['gift'],refs=refs,paid=0)
            if d['gift']=='debt':
                del self.debts29[seller.id][x.id]
        else:
            n=self._organ_event(o,'organ_sale',seller.id,x.id,why='graft',refs=refs,
                 paid=d['price'],limit=d['limit'],ask=d['ask'],second=d['second'])
            self._move_cash(x,seller,n,d['price'])
        o.owner,o.last=x.id,n
        if h is not self.devil and h.home!=x.home:
            if not self.visit_master(x,o,h):
                return 'road'
        else:
            self._graft(o,h)
        return ''

    def land(self,trip,reason=''):
        if trip.action=='seek_master':
            sale=self.log[link(self.log[trip.start],'organ')]
            request=link(sale,'purpose')
            if request and self.log[request].kind=='seek_trophy':
                trip=replace(trip,origin=self.log[request].loc)
        if trip.action!='seek_trophy' or reason:
            return super().land(trip,reason)
        first=len(self.log)
        super().land(replace(trip,origin=trip.dest))
        arrival=next(e for e in self.log[first:] if e.kind=='arrive' and e.delta['journey']==trip.start)
        x,seller=self.p[trip.actor],self.p[trip.target]
        request=self.log[link(self.log[trip.start],'purpose')]
        miss=self.collect_trophy37(x,seller,request,arrival)
        if miss:
            arrival.delta['trophy_miss']=miss
        if not x.beast and self.local(x,trip.dest):
            self.depart(x,trip.origin,'return',refs={arrival.id:'visit'})
