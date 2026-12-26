"""Круг 11. Потребности поселения и источники возможностей встречаются на месте."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from random import Random
from .arts import GIFTS, NAMES, SPELLS, Offer, Need, options
from engine.model import because
from .gear import Item
from .travel import YEAR,SEASON

@dataclass
class Risen:
    body: int
    owner: int
    site: int
    source: int
    trade: str
    rank: int
    force: int
    job: str=''
    last: int=0
    shifts: int=0


class ArcanaMixin:
    def __init__(self,seed,**kw):
        self.arts=Random(seed+827327)
        self.risen={}
        self.burials=defaultdict(dict)
        self.leases={}
        self.last_alarm={}
        self.last_service={}
        self.guards={}
        self.chilled={}
        self.crop_causes=defaultdict(list)
        self.couriers={}
        self.spirits_by_site=defaultdict(list)
        super().__init__(seed,**kw)

    record_kinds = {'restless','fiend','gate_open','attack','breach','peril'}

    def after_record(self, e):
        n = e.id
        self.last_alarm[e.loc] = n

    def local(self,x,loc):
        return x.alive and x.home==loc and not x.prisoner and self.present(x.id)

    def die(self,y,n,killer=None):
        super().die(y,n,killer)
        if not y.beast and self.t-y.born>=72:
            self.burials[self.log[n].loc][y.id]=n
        for i,z in list(self.risen.items()):
            if z.owner==y.id:
                self.release_body(i,n,'owner')

    def release_body(self,i,cause,reason):
        z=self.risen.pop(i,None)
        if z:
            self.legion.pop(i,None)
            self.record('unbound',z.owner,i,why=reason,loc=z.site,
                        refs=because((z.source,'binding'),(cause,'cause')),shifts=z.shifts)

    def available_grave(self,i,loc):
        return (i in self.burials[loc] and i not in self.risen and i not in self.legion
                and i not in self.saved_souls and i not in self.souls
                and self.burials[loc][i] not in self.spent_graves and not self.p[i].alive)

    def can_bind(self,x):
        return (self.adult(x) and self.local(x,x.home) and 'magic' not in self.scars.get(x.id,())
                and (self.hero_path(x)=='necromancer' or x.id==self.lord)
                and self.budget(x)>=self.d.JOB_PAY
                and sum(z.owner==x.id for z in self.risen.values())<1+x.career.rank//50)

    def bodily(self,x):
        force=3+min(2,x.skills[0]//3)
        if 'hand' in self.scars.get(x.id,()):
            force=max(1,force-2)
        return {'force':force,x.career.trade:x.career.rank}

    def bind(self,x,i,cause=0,*,need=None):
        loc=x.home
        if not self.can_bind(x) or not self.available_grave(i,loc):
            return
        y=self.p[i]
        grave=self.burials[loc].pop(i)
        self.fallen.pop(i,None)
        self.spent_graves.add(grave)
        c=y.career
        cost=self.d.JOB_PAY
        x.spend(cost)
        force=self.bodily(y)['force']
        n=self.record('bind_body',x.id,i,why='service',loc=loc,trade=c.trade,rank=c.rank,
                      cost=cost,force=force,refs=because((grave,'dead'),(cause,'need'),(c.last,'practice')))
        self.risen[i]=Risen(i,x.id,loc,n,c.trade,c.rank,force)
        return n

    def life_month(self):
        super().life_month()
        # Освобождение души отменяет приказ даже между сезонами.
        for i in list(self.risen):
            if i in self.saved_souls:
                self.release_body(i,self.saved_souls[i],'soul')
        if self.day%SEASON==0:
            self.spirits_by_site.clear()
            for i in [*self.wild,*self.dangers,*(x.id for x in self.groves)]:
                x=self.p[i]
                if x.alive and x.beast in GIFTS:
                    self.spirits_by_site[x.home].append(x)
            for s in self.s.values():
                self.allocate(s)

    def service_ready(self,i):
        return self.leases.get(i,0)<=self.day

    def person_gifts(self,x):
        i=x.id
        def gift(kind,n=0,cost=0,name=''):
            return Offer(i,i,kind,GIFTS[kind],n,cost,name or NAMES.get(kind,''))
        for kind,n in x.goods.items():
            if kind in GIFTS:
                yield gift(kind,n,name=self.d.ITEMS[kind][0])
        if i in self.armed:
            yield gift('blade',self.goods[self.armed[i]].last)
        for slot in ('weapon','armor','accessory','tool'):
            gear=x.equipment[slot]
            if not gear or gear.lot or gear.quality<3:
                continue
            if gear.damage=='magic' or gear.quality>=5:
                kind={'weapon':'flame','armor':'runes','accessory':'spring','tool':'force'}[slot]
                yield gift(kind,gear.source,name=gear.name)
        if i in self.pacts:
            yield gift('pact',self.pacts[i])
        if i in self.ashes:
            yield gift('ghost',self.ashes[i])
        if i==self.hatchling:
            yield gift('dragon',self.egg_event)
        if x.home in self.protected and any(t.owner==i and t.last==self.protected[x.home]
                                              for t in self.antiques.values()):
            yield gift('blessing',self.protected[x.home])
        for t in self.antiques.values():
            if t.owner==i:
                yield gift(t.effect,t.last,name=t.name)
        if ('magic' in self.scars.get(i,()) or self.budget(x)<self.d.JOB_PAY
                or i in self.hexes or i in self.tin):
            return
        if self.stage>=26:
            yield from self.spell_offers(x,gift)
        elif (x.career.trade=='magic' and x.career.rank>=45) or self.hero_path(x)=='mage':
            # Школа стабильна для персонажа. Освоение второй и третьей через практику.
            for j in range(1+int(x.career.rank>=75)+int(x.career.rank>=95)):
                kind=SPELLS[(x.id+self.seed+j*5)%len(SPELLS)]
                yield gift(kind,x.career.last,self.d.JOB_PAY)

    def offers(self,loc,people,needs):
        if not needs:
            return []
        offers=[]
        job=self.d.JOB_PAY
        # Умения бывшей профессии сохраняются. Умерший не возвращается в
        # people, не платит налоги, не наследует заново и не получает жалованья.
        for z in self.risen.values():
            if (z.site==loc and self.service_ready(z.body) and z.body not in self.saved_souls
                    and self.local(self.p[z.owner],loc) and 'magic' not in self.scars.get(z.owner,())):
                offers.append(Offer(z.body,z.owner,'dead',{'force':z.force,z.trade:z.rank},z.source))
        for x in people:
            if not self.service_ready(x.id) or not self.adult(x):
                continue
            offers.extend(self.person_gifts(x))
        for x in self.spirits_by_site.get(loc,()):
            if not self.local(x,loc) or not self.service_ready(x.id):
                continue
            if x.beast in ('spirit','ember') and x.wake>self.t:
                continue
            if x.beast=='dryad' and x.wake>self.day:
                continue
            if x.beast=='frost':
                continue  # Враждебный великан не берёт заказы.
            n=self.dangers[x.id].last if x.id in self.dangers else 0
            offers.append(Offer(x.id,x.id,x.beast,GIFTS[x.beast],n,name=NAMES[x.beast]))
        # Источник холода — лёд на месте бедствия, пока его не растопили.
        if loc in self.ice:
            giant,n=self.ice[loc]
            if self.service_ready(giant):
                offers.append(Offer(giant,giant,'ice',{'cold':4},n,name='лёд великана'))
        # Контракт получает местный работник. Предлагать всех с одинаковым
        # навыком не нужно, вторая свободная пара рук остаётся доступной.
        labor=[x for x in people if self.adult(x) and not x.hurt and x.id not in self.current
               and not x.service and self.service_ready(x.id) and not self.ruler(x.id)
               and x.id not in self.captain and not x.food]
        if offers:
            for trade in ('forging','mining','stone','timber','medicine','magic','food','guard'):
                z=max((x for x in labor if x.career.trade==trade),key=lambda x:x.career.rank,default=None)
                if z:
                    offers.append(Offer(z.id,z.id,'hand',self.bodily(z),z.career.last,wage=job))
        return offers

    def local_needs(self,s,people):
        loc=s.id
        job=self.d.JOB_PAY
        g=self.g[s.group]
        def due(key,days=YEAR):
            return self.day-self.last_service.get((loc,key),-YEAR)>=days
        hungry=self.relief_queue(s.famine)
        if hungry and self.day-self.log[s.famine].day<120:
            yield Need('feed',105,hungry[0].id,s.famine)
        if s.famine and due('farm') and self.fertility[loc]<len(self.log[s.famine].affected):
            yield Need('farm',72+min(22,len(self.log[s.famine].affected)),cause=s.famine)
        if loc in self.ice:
            yield Need('thaw',99,cause=self.ice[loc][1])
        if self.stores[loc]>=10 and loc not in self.chilled and self.day%YEAR==270:
            yield Need('preserve',38,cause=self.last_harvest[loc])
        if s.gate and not s.wall:
            yield Need('repair',80,cause=s.breach,reward=job)
        if loc in self.d.STATIONS['mining'] and due('mine',SEASON*2):
            yield Need('mine',35+12*int(not self.iron),reward=job*2)
        injured=next((x for x in people if x.hurt and self.t-self.log[x.hurt].t<8),None)
        if injured:
            yield Need('mend',70,injured.id,injured.hurt)
        cursed=next((x for x in people if x.id in self.hexes),None)
        if cursed:
            yield Need('dispel',68,cursed.id,self.hexes[cursed.id])
        adults=[x for x in people if self.adult(x)]
        if not adults:
            return
        # Защитник нужен поручителю, а не абстрактному «миру».
        alarm=self.last_alarm.get(loc)
        danger=alarm if alarm and self.day-self.log[alarm].day<SEASON else 0
        if g.war and (s.gate or g.seat==loc or any(x.service for x in adults)):
            danger=g.war
        if danger and due('guard',SEASON*2):
            client=max(adults,key=lambda x:(x.id==g.ruler,bool(x.service),x.skills[0]))
            yield Need('guard',90 if g.war else 55,client.id,danger)
        if due('forge'):
            clients=[x for x in adults if x.equipment['weapon'] and x.equipment['weapon'].quality<3
                     and self.last_order.get(x.id,0)<=self.t and self.budget(x)>=self.price(x,'ordinary')]
            if clients:
                x=max(clients,key=lambda z:(bool(z.service),z.career.trade=='guard',z.money))
                yield Need('forge',60,x.id,x.oath,self.price(x,'ordinary'))
        for x in adults:
            a=self.current.get(x.id)
            if not a:
                continue
            if (a.key=='explore' and loc in self.ruins and self.ruins[loc].buried
                    and self.log[a.cause].delta.get('ruin')==loc and not self.guarding(x)
                    and self.log[self.ruins[loc].buried].day<self.day):
                yield Need('rescue',110,x.id,self.ruins[loc].buried)
                break
        if (self.day%YEAR==0 and self.stores[loc]>2 and not s.famine and any(
                t.famine and self.relief_queue(t.famine) for t in self.s.values())):
            yield Need('supply',42,cause=self.last_harvest[loc])

    def grave_offers(self,loc,people):
        bodies=[i for i in self.burials[loc] if self.available_grave(i,loc)]
        if not bodies:
            return
        for x in people:
            if self.service_ready(x.id) and self.can_bind(x):
                # Одинаковые по профессии тела различаются силой и сохранённым мастерством.
                for i in bodies:
                    yield Offer(i,x.id,'grave',self.bodily(self.p[i]),self.burials[loc][i],self.d.JOB_PAY)

    def allocate(self,s):
        loc=s.id
        people=[self.p[i] for i in self.targets(loc)]
        needs=list(self.local_needs(s,people))
        if not needs:
            return
        sources=self.offers(loc,people,needs)
        sources.extend(self.grave_offers(loc,people))
        if not sources:
            return
        base={'forge':{'heat':2}} if loc in self.d.STATIONS['forging'] else {}
        # На малых торгах прежний короткий перебор быстрее.
        if self.stage>=28 and len(sources)>=24:
            from .bids28 import market
            bids=market(self,needs,sources,base)
        else:
            plans=options(needs,sources,base)
            bids=[]
            families={}
            for need,group,p in plans:
                if any(o.kind=='grave' and any(other.worker==o.owner or
                        (other!=o and other.owner==o.owner) for other in group) for o in group):
                    continue
                if need.job=='forge' and any(o.owner==need.target for o in group):
                    continue
                if all(o.kind=='hand' for o in group):
                    continue  # обычные заказы уже есть в ремесленной экономике
                cost=sum(o.cost+o.wage for o in group)
                score=need.urgency-cost//2-5*(len(group)-1)
                for o in group:
                    x=self.p[o.owner]
                    if not x.beast:
                        if need.reward and x.money<self.d.YEAR_INCOME:
                            score+=18
                        if x.food and need.job in ('farm','feed'):
                            score+=16
                        if x.id not in families:
                            families[x.id]=set(self.kin(x))
                        if need.target and (need.target==x.id or need.target in families[x.id]):
                            score+=8
                        if need.job=='guard':
                            score+=x.traits[0]
                    score+=int(o.kind=='dead')*6
                score+=min(12,p.get(dict(farm='food',forge='forging',mine='mining',
                                          guard='guard',mend='medicine').get(need.job,'force'),0)//8)
                if self.stage>=12:
                    score+=self.memory_score(need,group)
                bids.append((score,need,group,p))
        # Общая очередь. Один исполнитель, один сезон, одно назначение.
        filled=set()
        index=None
        if self.stage>=28 and len(bids)>32:
            # Каждому человеку нужен только лучший вариант на каждую
            # работу. Запоминаем также позицию первой ставки ради ничьих.
            index={}
            for pos,(points,b,g,_) in enumerate(bids):
                for o in g:
                    jobs=index.setdefault(o.worker,{})
                    prev=jobs.get(b.job)
                    if not prev:
                        jobs[b.job]=(pos,max(points,0))
                    elif points>prev[1]:
                        jobs[b.job]=(prev[0],points)
        for score,need,group,p in sorted(bids,key=lambda b:-b[0]):
            if need.job in filled or not all(self.service_ready(o.worker) for o in group):
                continue
            if any(o.kind=='grave' and (not self.service_ready(o.owner) or not self.can_bind(self.p[o.owner])
                    or not self.available_grave(o.worker,loc)) for o in group):
                continue
            if any(o.cost>self.budget(self.p[o.owner]) for o in group if o.cost):
                continue
            if need.reward:
                payer=self.p[need.target] if need.job=='forge' else None
                if (self.budget(payer) if payer else self.g[s.group].treasury)<need.reward:
                    continue
            if need.job=='rescue' and not self.ruins[loc].buried:
                continue
            if need.job=='thaw' and loc not in self.ice:
                continue
            if need.job=='preserve' and any(o.kind=='ice' for o in group) and loc not in self.ice:
                continue
            alternatives={}
            if index:
                for _,job,points in sorted((pos,job,pts) for o in group
                        for job,(pos,pts) in index[o.worker].items() if job not in filled):
                    alternatives[job]=max(points,alternatives.get(job,0))
            else:
                for points,b,g,_ in bids:
                    if b.job not in filled and any(o.worker==a.worker for o in g for a in group):
                        alternatives[b.job]=max(points,alternatives.get(b.job,0))
            if self.execute_work(s,need,group,p,score,alternatives) is False:
                continue
            filled.add(need.job)
            # При разборе завала меняются состав отрядов и текущие цели.
            if need.job=='rescue':
                break

    def execute_work(self,s,need,group,p,score,alternatives):
        loc,job,target=s.id,need.job,need.target
        contributions=[]
        links=because((need.cause,'need'))
        for o in group:
            i=o.worker
            x=self.p[o.owner]
            kind=o.kind
            source=o.source
            if kind=='grave':
                source=self.bind(x,i,need.cause,need=need)
                assert source
                self.leases[x.id]=self.day+SEASON
                kind='dead'
            elif o.cost:
                x.spend(o.cost)
            self.leases[i]=self.day+(SEASON if kind in ('dead','hand') else YEAR)
            if kind=='dryad':
                x.wake=self.day+3*YEAR
            if kind in ('spirit','ember'):
                x.wake=self.t+12
            if source:
                links[source]='source'
            old=self.risen[i].job if kind=='dead' else ''
            if old:
                links[self.risen[i].last]='assignment'
            contributions.append(dict(worker=i,owner=o.owner,kind=kind,name=o.name,
                powers=o.powers,source=source,spent=o.cost,wage=o.wage,old=old))
        # Сначала исполнитель с сохранённым ремеслом, а не источник тепла.
        contributions.sort(key=lambda z:(z['kind']!='dead',-z['powers'].get('forging',0)))
        first=contributions[0]
        actors={v[k] for v in contributions for k in ('worker','owner')}
        affected=actors-{first['owner'],first['worker'],target}
        result={}
        if job=='farm':
            result['gain']=min(5,max(2,p.get('growth',0),p.get('force',0),p.get('food',0)//20))
        if job=='mine':
            result['fine']=len(self.iron)<5 and p.get('mining',0)>=70 and self.arts.random()<self.d.FINE_STEEL_RATE
        if job=='forge':
            prev=self.p[target].equipment['weapon']
            result.update(quality=min(4,prev.quality+1+int(p['forging']>=95)),old=prev.name)
        if job=='guard':
            result['bonus']=min(5,max(2,p.get('force',0),p.get('guard',0)//20,p.get('ward',0)))
        k='magic_shift' if any(v['old'] and v['old']!=job for v in contributions) else 'magic_work'
        if job=='forge':
            k='magic_forge'
        if job=='rescue':
            k='magic_rescue'
        n=self.record(k,first['owner'],first['worker'],target,loc=loc,why=job,refs=links,
                      many=sorted(affected),team=contributions,powers=p,score=score,
                      urgency=need.urgency,alternatives=alternatives,price=need.reward,**result)
        self.last_service[loc,job]=self.day
        for v in contributions:
            if v['kind']=='dead':
                z=self.risen[v['worker']]
                z.job,z.last,z.shifts=job,n,z.shifts+1
        if need.reward:
            self.settle_order(s,need,contributions,n)
        self.apply_work(s,need,n,result)
        # Фоновая работа видна в полной летописи. В короткую идут только
        # решения, затронувшие цель, и смена службы у поднятого.
        for i in sorted(actors|{target}):
            a=self.current.get(i)
            if not a or a.end:
                continue
            if (i==target and job in ('mend','forge','feed','dispel') or
                    a.key=='grain' and job in ('farm','preserve') or
                    i in actors and k=='magic_shift' and a.key=='epic'):
                for v in contributions:
                    if v['kind']=='dead' and a.vow<v['source'] and v['source'] not in a.history:
                        a.history.append(v['source'])
                a.history.append(n)
        return n

    def settle_order(self,s,need,team,n):
        if need.job=='forge':
            self.p[need.target].spend(need.reward)
        else:
            self.g[s.group].treasury-=need.reward
        pool=need.reward
        for v in team:
            pool-=v['wage']
        supplies=pool//2 if need.job=='forge' else 0
        pool-=supplies
        for j,v in enumerate(team):
            part=pool//(len(team)-j)
            pool-=part
            v['paid']=part+v['wage']
            self.p[v['owner']].receive(v['paid'],n)
        self.log[n].delta['supplies']=supplies

    def apply_work(self,s,need,n,d):
        loc,k=s.id,need.job
        y=self.p.get(need.target)
        if k=='farm':
            self.fertility[loc]+=d['gain']
            self.crop_causes[loc].append(n)
        elif k=='mine':
            # Купленная округом обычная руда идёт на местные орудия труда.
            self.tools[loc]+=1
            if d['fine']:
                artisan=max(self.log[n].delta['team'],key=lambda v:v['powers'].get('mining',0))
                ore=self.record('smelt',artisan['owner'],why='mining',loc=loc,refs={n:'work'},
                                rank=artisan['powers']['mining'],metal=1)
                self.iron.append(ore)
        elif k=='forge':
            y.equipment['weapon']=Item('меч',d['quality'],'physical',n)
            self.last_order[y.id]=self.t+40
        elif k=='repair':
            s.wall=3
            self.routes.clear()
        elif k=='feed':
            y.food=0
        elif k=='guard':
            self.guards[y.id]=n
        elif k=='thaw':
            self.thaw(loc,n)
        elif k=='preserve':
            self.chilled[loc]=n
        elif k=='mend':
            y.hurt=0
        elif k=='dispel':
            source=self.hexes.pop(y.id)
            self.record('cleanse',y.id,self.log[n].a,why='dispel',
                        refs={source:'cause',n:'work'},paid=0)
        elif k=='rescue':
            a=self.current[y.id]
            a.history.append(n)
            labour=max(1,self.ruins[loc].difficulty//4)
            dig=self.step_of(a,'dig_out',refs={n:'support',need.cause:'rescue'},ruin=loc,labour=labour)
            a.failures+=labour
            self._emerge(need.cause,dig)
        elif k=='supply':
            self.couriers[loc]=n

    def active_guard(self,x):
        n=self.guards.get(x.id)
        if not n:
            return
        e=self.log[n]
        if e.day+SEASON<=self.day or not self.local(x,e.loc):
            return
        for z in e.delta['team']:
            if z['kind']=='dead' and (z['worker'] not in self.risen or z['worker'] in self.saved_souls):
                return
            if not self.local(self.p[z['owner']],e.loc):
                return
        return e

    def strength(self,x):
        e=self.active_guard(x)
        return super().strength(x)+(e.delta['bonus'] if e else 0)

    def power_refs(self,x):
        refs=super().power_refs(x)
        e=self.active_guard(x)
        if e:
            refs[e.id]='escort'
        return refs

    def artisan_for(self,x,product):
        maker=super().artisan_for(x,product)
        if maker or not self.local(x,x.home) or 'magic' in self.scars.get(x.id,()):
            return maker
        trade,rank,_,_=self.d.RECIPES[product]
        stations=self.d.STATIONS.get(trade)
        if stations and x.home not in stations:
            return
        for z in self.risen.values():
            if (z.owner==x.id and z.site==x.home and z.rank>=rank and z.trade==trade
                    and self.service_ready(z.body) and z.body not in self.saved_souls):
                return self.p[z.body]

    def lease_crafter(self,maker,product,n):
        z=self.risen[maker.id]
        self.leases[z.body]=self.day+(self.busy[z.owner]-self.t)*SEASON
        self.log[n].delta.update(old=z.job,until=self.leases[z.body])
        if z.last:
            self.log[n].refs[z.last]='assignment'
        z.job,z.last,z.shifts='forge' if product=='blade' else product,n,z.shifts+1
