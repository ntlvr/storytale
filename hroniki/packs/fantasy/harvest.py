"""Запасы, зимние обозы и выбор реакции на голод в десятом круге."""
from collections import Counter
from random import Random
from types import SimpleNamespace
from .travel import YEAR
from .guild_reader import coins

HARVEST=set('sow_spell dead_plough granary_theft seed_riot relief_cart winter_food pilgrim family_loaf soup'.split())


class HarvestMixin:
    def __init__(self,seed,**kw):
        self.fields=Random(seed+116183)
        self.stores=Counter()
        self.fertility=Counter()
        self.field_graves={}
        self.spent_graves=set()
        self.grain_vows=set()
        self.last_harvest={}
        self.short_years=Counter()
        self.plotting=set()
        super().__init__(seed,**kw)

    def consider(self,x,k,n,impact,g=None):
        if k=='grain':
            if (x.id in self.grain_vows or x.career.trade!='food' or x.simple or self.t-x.born<60
                    or self.log[n].kind not in ('hunger','bequest_vow')):
                return
        # Профессия растёт по-прежнему. Цель стать мастером требует личного повода.
        if k=='master' and self.log[n].kind=='practice':
            return
        if k=='master' and self.log[n].kind=='attachment' and (
                x.values['knowledge']<70 or x.career.rank<35):
            return
        super().consider(x,k,n,impact,g)
        if k=='grain' and x.id in self.current and self.current[x.id].key==k:
            self.grain_vows.add(x.id)
            x.impressions[k]=x.desires[k]=0

    def close(self,a,status,proof=0):
        super().close(a,status,proof)
        if a.key=='grain':
            x=self.p[a.owner]
            x.impressions['grain']=x.desires['grain']=0

    def die(self,y,n,killer=None):
        if not y.beast and self.stage==10:
            self.field_graves[self.log[n].loc]=(y.id,n)
        super().die(y,n,killer)

    def settle_harvest(self,s,ids):
        # Единица урожая — доля годового урожая на одного жителя.
        # Владельцу волшебной скатерти не требуется доля из общего амбара.
        need=[i for i in ids if 'bread' not in self.p[i].goods]
        fresh=s.crop
        stock=self.stores[s.id]
        chilled=self.chilled.pop(s.id,0) if self.stage>=11 else 0
        spoil=stock//(10 if chilled else 5)
        links={}
        if self.stage>=11:
            links={m:'cultivation' for m in self.crop_causes.pop(s.id,[])}
            if chilled:
                links[chilled]='storage'
        magic=self.fertility.pop(s.id,0)
        available=fresh+stock-spoil+magic
        # Посевной запас отделён от продовольственного и переживает неурожай.
        seed=int(stock>=2 and available<=len(need))
        s.crop=available-seed
        missing=max(0,len(need)-s.crop)
        reserve=min(self.initial_food[s.id],max(0,s.crop-len(need))+seed)
        self.stores[s.id]=reserve
        n=self.record('harvest_balance',0,loc=s.id,why='autumn',refs=links,fresh=fresh,
                      brought=stock,spoil=spoil,magic=magic,demand=len(need),
                      shortage=missing,reserve=reserve,seed=seed,consumed=min(len(need),s.crop))
        self.last_harvest[s.id]=n
        self.short_years[s.id]=self.short_years[s.id]+1 if missing else 0
        if not missing:
            return
        # В дефицит попадают прежде всего бедные. Считаем и седьмого, и восьмого.
        def priority(i):
            x=self.p[i]
            return min(x.money,5*self.d.JOB_PAY)+self.fields.randrange(2*self.d.JOB_PAY)
        hungry=sorted(need,key=priority)[:missing]
        s.famine=self.record('hunger',0,loc=s.id,why='crop',many=hungry,refs={n:'cause'},short=missing)
        for i in hungry:
            z=self.p[i]
            z.food=s.famine
            if getattr(self,'stage',0)>=38 and self.eat_turnip38(z):
                continue
            self.wakeup(z)
        # Есть сезон на покупку, помощь родных, просьбу к правителю и переезд.
        self.schedule(120,self.hunger_check,s.famine)

    def year(self):
        super().year()
        # Когда все поселения закончили жатву, видны и запасы, и нехватка.
        self.schedule(30,self.winter_market,True)

    def relief_queue(self,source):
        if not source:
            return []
        e=self.log[source]
        return sorted((self.p[i] for i in e.affected if self.p[i].alive and self.p[i].food==source
                       and self.p[i].home==e.loc and self.present(i) and not self.p[i].prisoner
                       and 'bread' not in self.p[i].goods),
                      key=lambda x:(self.t-x.born>=60,x.money,x.id))

    def hunger_check(self,source):
        for i in self.log[source].affected:
            x=self.p[i]
            if not x.alive or x.food!=source or 'bread' in x.goods or 'life' in x.goods:
                continue
            price=self.price(x,'buy')
            if self.present(i) and not x.prisoner:
                payer=x if x.money>=price else next((self.p[j] for j in sorted(self.kin(x)) if
                    self.p[j].alive and self.p[j].home==x.home and self.present(j)
                    and not self.p[j].prisoner and not self.p[j].food and self.budget(self.p[j])>=price),None)
                if payer:
                    payer.spend(price)
                    self.record('family_loaf',payer.id,i,why='relief',refs={source:'cause'},spent=price)
                    x.food=0
                    continue
            if self.fields.random()>=.04:
                continue
            if self.remembered(x,source,reason='hunger'):
                continue
            n=self.record('natural',i,why='hunger',refs={source:'affliction'},dead=i)
            self.die(x,n)

    def life_month(self):
        super().life_month()
        if self.day%YEAR==270:
            self.winter_market()

    def winter_market(self,emergency=False):
        # За сезон до следующего урожая отправляем только настоящий излишек.
        # Принимающая казна платит перевозчику после доставки.
        need={s.id:max(0,len(s.people)-s.food-self.stores[s.id]) for s in self.s.values()}
        if emergency:
            need={s.id:len(self.relief_queue(s.famine)) for s in self.s.values()}
        for dest,short in sorted(need.items(),key=lambda kv:-kv[1]):
            if not short:
                continue
            buyer=self.g[self.s[dest].group]
            options=[]
            for src,amt in self.stores.items():
                if src==dest or amt<=2 or need[src]:
                    continue
                site=self.s[src]
                carrier=next((self.p[i] for i in self.targets(src) if
                       self.p[i].career.trade=='trade' and self.adult(self.p[i]) and self.can_work(self.p[i])),None)
                wagon=SimpleNamespace(beast='',clan=site.group)
                days,path=self.itinerary(wagon,src,dest,'wagon')
                if days is not None and days<=75:
                    options.append((days,src,path,carrier))
            for days,src,path,merchant in sorted(options,key=lambda v:v[:2]):
                qty=min(short,self.stores[src]-2)
                fee=(days//10+qty)*self.d.LOAF
                if buyer.treasury<fee:
                    continue
                links={self.last_harvest[src]:'origin'}
                if self.stage>=11 and emergency and src in self.couriers:
                    dispatch=self.couriers.pop(src)
                    if self.log[dispatch].day+90>self.day:
                        links[dispatch]='haul'
                        days=max(1,(days+1)//2)
                buyer.treasury-=fee
                self.stores[src]-=qty
                n=self.record('relief_cart',merchant.id if merchant else 0,loc=src,why='trade',
                    refs=links,dest=dest,quantity=qty,days=days,route=path,fee=fee,
                    famine=self.s[dest].famine if emergency else 0)
                self.schedule(days,self.arrive_grain,n)
                short-=qty
                if not short:
                    break

    def arrive_grain(self,n):
        e=self.log[n]
        d=e.delta
        origin=self.g[self.s[e.loc].group]
        dest=d['dest']
        qty=d['quantity']
        self.stores[dest]+=qty
        # Это поставка по договору. Сам торговец не обязан ехать с обозом.
        seller=self.p.get(e.a)
        profit=d['fee']//2 if seller and seller.alive else 0
        m=self.record('winter_food',e.a,why='trade',loc=dest,refs={n:'origin'},
                      quantity=qty,profit=profit,treasury=d['fee']-profit)
        if profit:
            seller.receive(profit,m)
        origin.treasury+=d['fee']-profit
        for x in self.relief_queue(d['famine'])[:qty]:
            self.stores[dest]-=1
            x.food=0
            self.record('soup',x.id,why='relief',loc=dest,refs={m:'origin',d['famine']:'cause'},quantity=1)

    def respond_to_hunger(self,e):
        s=self.s[e.loc]
        # Местная новость. У одного бедствия может быть несколько разных ответов.
        local=[self.p[i] for i in self.targets(s.id) if self.adult(self.p[i])]
        self.fields.shuffle(local)
        done=set()
        for x in local:
            if x.id in self.current or x.id in self.captain:
                continue
            path=self.hero_path(x)
            trade=x.career.trade
            if self.stage==10 and path=='necromancer' and 'dead_plough' not in done:
                dead,grave=self.field_graves.get(s.id,(0,0))
                if grave and grave not in self.spent_graves and dead not in self.legion and dead not in self.saved_souls:
                    self.spent_graves.add(grave)
                    self.fertility[s.id]+=3
                    self.tale('dead_plough',x.id,dead,source=e.id,refs={grave:'dead'},yield_gain=3)
                    done.add('dead_plough')
            elif path=='paladin' and not x.simple and 'pilgrim' not in done:
                temple=next((r for r in self.ruins.values() if r.kind=='храм' and not r.opened and
                             not r.buried and (x.id,r.place,0) not in self.routes_known),None)
                if temple:
                    n=self.tale('pilgrim',x.id,source=e.id,ruin=temple.place)
                    self.find_map(x,temple)
                    self.log[n+1].refs[n]='origin'
                    done.add('pilgrim')
            elif trade in ('guard','hunting') and not x.simple and 'hero' not in done:
                if self.seek_epic(x,e.id):
                    done.add('hero')
            elif self.stage==10 and trade=='magic' and x.career.rank>=45 and 'sow_spell' not in done:
                if 'magic' not in self.scars.get(x.id,()) and self.budget(x)>=self.d.JOB_PAY:
                    x.spend(self.d.JOB_PAY)
                    self.fertility[s.id]+=4
                    self.tale('sow_spell',x.id,source=e.id,cost=self.d.JOB_PAY,yield_gain=4)
                    done.add('sow_spell')
            elif trade=='scout' and x.food==e.id and self.stores[s.id] and x.traits[2]>=5:
                self.stores[s.id]-=1
                x.food=0
                n=self.tale('granary_theft',x.id,source=e.id,quantity=1)
                self.infamy[x.id]=min(75,self.infamy[x.id]+15)
            elif (trade=='food' and not x.simple and 'grow' not in done and x.id not in self.grain_vows
                  and (self.short_years[s.id]>=2 or 3*len(e.affected)>=len(s.people))
                  and (x.id in e.affected or set(e.affected).intersection(self.kin(x)))):
                self.consider(x,'grain',e.id,45)
                if x.id in self.current:
                    done.add('grow')
            elif (not x.simple and x.food==e.id and x.values['authority']>70 and x.traits[3]>=6
                  and self.g[x.clan].ruler and not self.ruler(x.id) and x.id not in self.plotting):
                king=self.g[x.clan].ruler
                self.plotting.add(x.id)
                n=self.tale('seed_riot',x.id,king,source=e.id)
                g=self.aim(x,'revolt',king,0,n,85)
                if g:
                    self.consider(x,'revolt',n,60,g)


def harvest_line(book,e):
    if e.kind not in HARVEST:
        return
    name=book.name(e.a) if e.a else 'Обоз'
    verb=lambda word:book.v(word,e.a)
    if e.kind=='soup':
        return 5,f'{name} {verb("получил")} еду из обоза'
    if e.kind=='family_loaf':
        who='себя' if e.a==e.b else book.name(e.b,"g")
        return 5,f'{name} {verb("купил")} запас еды для {who} за {coins(e.delta["spent"])}'
    if e.kind=='sow_spell':
        return 10,f'{name} {verb("наложил")} чары плодородия на поля'
    if e.kind=='dead_plough':
        return 10,f'{name} {verb("поднял")} из могилы {book.name(e.b,"a")}, чтобы вспахать поле'
    if e.kind=='pilgrim':
        return 10,f'После неурожая {name} {verb("решил")} искать святыню в храме'
    if e.kind=='granary_theft':
        return 10,f'Спасаясь от голода, {name} {verb("украл")} посевное зерно'
    if e.kind=='seed_riot':
        return 10,f'За голод в деревне {name} {verb("обвинил")} правителя'
    if e.kind=='relief_cart':
        dest=book.w.d.PLACES[e.delta['dest']]
        return 8,(f'{name} {verb("отправил")} зерно в край «{dest}»' if e.a else f'Обоз повёз зерно в край «{dest}»')
    if e.kind=='winter_food':
        return 8,('Обоз доставил зерно в деревню' if not e.delta['profit'] else
                  f'Торговля зерном принесла {book.name(e.a,"d")} {coins(e.delta["profit"])}')


def audit_harvest(w):
    grain=[a.owner for a in w.arcs if a.key=='grain']
    assert len(grain)==len(set(grain))
    if w.stage>=26:
        assert all(w.d.TRADES[w.job_at(w.p[a.owner],a.vow)]=='food'
                   for a in w.arcs if a.key=='grain')
    else:
        assert all(w.p[i].career.trade=='food' for i in grain)
    stock=Counter()
    arrived=set()
    for e in w.log[1:]:
        d=e.delta
        if e.kind=='harvest_balance':
            assert stock[e.loc]==d['brought']
            assert d['fresh']+d['magic']+d['brought']-d['spoil']>=d['consumed']+d['reserve']
            assert d['demand']==d['consumed']+d['shortage']
            stock[e.loc]=d['reserve']
        if e.kind in ('granary','donate') and d.get('food'):
            stock[e.loc]+=d['food']
        if e.kind in ('relief_cart','granary_theft','soup'):
            stock[e.loc]-=d['quantity']
            assert stock[e.loc]>=0
        if e.kind=='winter_food':
            n=next(iter(e.refs))
            start=w.log[n]
            assert n not in arrived and start.kind=='relief_cart'
            assert start.delta['dest']==e.loc and start.delta['quantity']==d['quantity']
            assert start.day+start.delta['days']==e.day
            assert start.delta['fee']==d['treasury']+d['profit']
            stock[e.loc]+=d['quantity']
            arrived.add(n)
    assert stock==w.stores and len(arrived)==w.hits['relief_cart']
