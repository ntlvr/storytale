"""Вторая проба. Та же очередь жителей и тот же журнал, отдельная экономика.
Один сезон в году отведён на обычный труд, зверей и ярмарку. Поиск в принятии
решений не участвует. Редкий материал единичен и имеет историю владельцев.
"""
from ..people.skills import skilled
from ..creatures.kinds import has
from dataclasses import dataclass
from collections import Counter
from random import Random
from types import SimpleNamespace
from .world import World
from .economy import Market
from .travel import Travel
from ..creatures.bestiary import Bestiary, SPECIES
from .land import chart
from ..telling.tidings import Tidings
from .freight import Freight
from .gear import Equipment
from .revenue import Revenue
from engine.model import because, chance
from ..data import craft_data as data, arts
from functools import lru_cache
from engine.runtime import YEAR


@lru_cache(maxsize=2048)
def feasible(trade,rank,props,metal):
    # На ярмарке сотни покупателей оценивают одинаковое сырьё. Кэшируем
    # только физическую возможность, никогда не нужду, цену или владение.
    return tuple(arts.craftable(trade,rank,props,metal))


from engine.model import Asset, Career


class GuildWorld(Bestiary,Tidings,Travel,Freight,Equipment,Revenue,Market,World):
    def __init__(self,seed,pack=data):
        # Отдельный поток, чтобы соседние цены не зависели от порядка
        # вывода. Состояние одно, гибель, деньги и плен общие для обоих слоёв.
        self.init_calendar()
        self.init_post(seed)
        self.market=Random(70001+seed)
        self.mining=Random(81211+seed)
        self.wild=[]
        self.wards={}
        self.outbreaks={}
        self.craft_requests={}
        self.keys_sent={}      # узник -> его пленение, к которому ключ уже везут
        self.iron=[]
        self.meals=Counter()
        self.busy={}
        self.tools=Counter()
        self.routes={}
        self.jobs=Counter()
        self.armed={}
        self.armory=Random(221047+seed)
        self.estates=Random(575411+seed)
        self.last_order={}
        self.vault={}
        self.wealth=[]
        self.herd_serial=0
        d=SimpleNamespace(**{k:v for k,v in vars(pack).items() if k.isupper()})
        d.BEASTS=dict(d.BEASTS)
        d.DEN_KINDS={k:v['limit'] for k,v in SPECIES.items() if 'haunts' in v}
        chart(d,seed)
        super().__init__(seed,d)
        self.init_fortunes()
        self.initial_food=[s.food for s in self.s.values()]
        for key,count in self.d.WILD_COUNTS.items():
            for _ in range(count):
                self.spawn(key)
        self.init_bestiary(seed)

    def spawn(self,key):
        # Лесные жители отделены от очереди набегов. Им нельзя случайно
        # выдать службу, кредит или цель стать правителем.
        x=self.add(self.market.randrange(len(self.s)),0,key=='guardian',beast=key)
        self.d.BEASTS[key]=self.d.WILD[key]
        self.wild.append(x.id)
        x.wake=self.t+self.market.randrange(0,12)
        if key=='herd':
            self.herd_serial+=1
        return x

    def add(self,site,age,female,parents=(),beast=''):
        x=super().add(site,age,female,parents,beast)
        if not beast:
            folk=(self.p[self.market.choice(parents)].career.folk if parents
                  else self.market.choice(list(self.d.PEOPLES)))
            # Стартовая квалификация за годы до начала наблюдения ограничена
            # 60. Сотый уровень всегда достигается уже в журнале.
            x.career=Career(folk,self.d.TRADES[x.job],min(60,max(0,age-15)*2))
            x.endowment=self.estates.random()
            if age>=15 and not hasattr(self,'entry_job'):
                self.outfit(x)
        return x

    def distance(self,x,loc):
        # Дом и принадлежность входят в ключ. В начале каждого года сбрасываем
        # пути, так как гарнизоны могли потерять контроль над проходами.
        key=x.home,x.clan,bool(x.beast),bool(self.means(x,'flight')),loc
        if key not in self.routes:
            self.routes[key]=self.path(x,loc)[0]
        return self.routes[key]

    def station(self,x):
        stations=self.d.STATIONS.get(x.career.trade)
        if not stations:
            return x.home
        place=min(stations,key=lambda i:self.distance(x,i))
        return place if self.distance(x,place)<=4 else None

    def practice(self,x,place):
        """За полный год — 2–4 пункта, после 75 скорость падает.
        Последние пункты требуют сложной работы мастера. Заработок и бой
        никогда не вызывают learn для ремесла. Ученик учится в процессе труда.
        """
        c=x.career
        if not x.alive or x.prisoner or self.t-x.born<60 or place is None:
            return
        if c.trade in self.d.STATIONS and place not in self.d.STATIONS[c.trade]:
            return
        if not self.present(x.id) or self.distance(x,place)>4:
            return
        if hasattr(self,'resume'):
            self.resume(x)
        self.jobs[c.trade]+=1
        c.shifts+=1
        old=c.rank
        mentor=self.p.get(x.master)
        apprentice=(mentor and mentor.alive and not mentor.prisoner and not mentor.beast
                    and mentor.career.trade==c.trade and mentor.career.rank>old
                    and (not hasattr(self,'profession') or (mentor.job==x.job and
                         mentor.home==place and self.can_work(mentor))))
        gain=2+self.market.randrange(2)+int(c.trade in self.d.PEOPLES[c.folk][1])
        gain+=bool(apprentice)
        tool=x.equipment['tool']
        if tool and self.armory.random()<min(1,.08*tool.power):
            gain+=1
        c.rank=min(100,old+gain-int(old>=75))
        # Важные рубежи записываем, промежуточные смены сворачиваем.
        if any(old<n<=c.rank for n in (25,50,75,80,85,95,100)):
            c.last=self.record('practice',x.id,why=c.trade,loc=place,
                refs=because((c.last,'practice'),(x.school if apprentice else 0,'training')),
                rank=c.rank,shifts=c.shifts,trade=c.trade)
        if c.trade=='forging':
            # В годы без редких заказов всё равно нужны плуги и инструменты.
            # Они помогают хозяйствам в районе кузницы при следующем урожае.
            self.tools[place]+=1
        # Только удачная плавка опытного горняка годится для редкой ковки.
        if (c.trade=='mining' and c.rank>=70 and len(self.iron)<5
                and self.mining.random()<self.d.FINE_STEEL_RATE):
            # Склад только для качественного металла. Обычную руду используют
            # местные мастерские вне учёта редких вещей.
            ore=self.record('smelt',x.id,why='mining',loc=place,
                refs=because((c.last,'practice')),rank=c.rank,metal=1)
            self.iron.append(ore)
        if c.trade=='food' and c.rank>=25:
            self.meals[place]+=1+c.rank//75
        if c.trade in ('timber','stone') and c.rank>=50:
            site=self.s[place]
            if site.gate and not site.wall:
                self.record('repair',x.id,why=c.trade,refs=because((site.breach,'repair'),
                            (c.last,'practice')),wall=3)
                site.wall=3
                self.routes.clear()
        if c.trade=='medicine':
            for i in self.s[place].people:
                y=self.p[i]
                if self.present(i) and y.hurt and self.t-self.log[y.hurt].t<8 and c.rank>=50:
                    self.record('treat',x.id,i,why='medicine',
                        refs=because((y.hurt,'wound'),(c.last,'practice')),healed=i)
                    y.hurt=0
                    break

    def options(self,x,g,near):
        # Квалифицированный мирный работник реже бросает дело ради грабежа.
        for score,act,dst,goal in super().options(x,g,near):
            if act=='work':
                score+=x.career.rank//6
            if act=='rob' and not skilled(x,'arms'):
                score-=10
            yield score,act,dst,goal

    def civil(self,x,y,g,act,b,refs):
        if act!='work':
            return super().civil(x,y,g,act,b,refs)
        c=x.career
        place=self.station(x)
        if place is None:
            return
        self.practice(x,place)
        gain=self.job_pay(x)
        refs.update(because((c.last,'practice')))
        n=self.record('work',x.id,why=g.key,loc=place,refs=refs,gain=gain,
                      total=x.money+gain,trade=c.trade,rank=c.rank)
        x.receive(gain,n)
        self.begin(x,g,n)
        g.last=n

    def transfer(self,lot,y,n,shipping=False):
        if lot.used or not y.alive:
            raise ValueError('Невозможная передача')
        if lot.equipped:
            self.remove_blade(self.p[lot.owner])
        super().transfer(lot,y,n)
        lot.equipped=(lot.kind=='blade' and y.id not in self.armed and
                      not shipping and lot.id not in self.freight)
        if lot.equipped:
            self.equip_blade(y,lot,n)

    def kill_or_save(self,x,y,n,why):
        if (has(x,'gaze') and not y.beast and not self.means(y,'death')
                and not self.guarding(y)):
            return self.petrify(x,y,n)
        if has(y,'pure') and not self.eligible(x):
            return self.record('evade',y.id,x.id,why='guard',refs={n:'contest'},escaped=y.id)
        return super().kill_or_save(x,y,n,why)

    def die(self,y,n,killer=None):
        # Через обычный механизм мира проходит и гибель охотника, и гибель
        # мастера. Право на уже изготовленные вещи переходит к наследникам.
        kin=self.kin(y)
        kin=self.heirs(kin)
        super().die(y,n,killer)
        self.stop_travel(y,n)
        for lot in self.goods.values():
            if lot.used or lot.owner!=y.id:
                continue
            if self.log[n].kind=='sealed_inside' and lot.id not in self.freight:
                if lot.equipped:
                    self.remove_blade(y)
                lot.equipped=False
                lot.used=self.record('lost',y.id,why='sealed',refs={n:'dead',lot.last:'held'},lot=lot.id)
                continue
            dest=next((self.p[i] for i in kin if self.p[i].alive),None)
            if not dest:
                dest=killer if killer and killer.alive and not killer.beast else None
            if not dest and lot.kind=='blade':
                # Вымер род, победителя нет. Клинок остаётся в том же
                # месте. Бесхозные предметы тоже участвуют в насыщении.
                cargo=self.freight.pop(lot.id,None)
                location=cargo.node if cargo else self.log[n].loc
                m=self.record('cache',y.id,why='estate',loc=location,
                              refs={n:'dead',lot.last:'held'},lot=lot.id)
                if lot.equipped:
                    self.remove_blade(y)
                lot.owner,lot.last,lot.equipped=0,m,False
                self.vault[lot.id]=location
                continue
            if not dest:
                self.freight.pop(lot.id,None)
                lot.used=self.record('lost',y.id,why='estate',refs={n:'dead',lot.last:'held'},lot=lot.id)
                continue
            m=self.record('bequest',dest.id,y.id,why='estate',refs={n:'dead',lot.last:'held'},lot=lot.id)
            location=self.log[n].loc
            remote=location!=dest.home or dest.id in self.trips
            self.transfer(lot,dest,m,remote)
            if remote and lot.id not in self.freight:
                self.ship(dest,location,m,lot=lot)
        if killer and not killer.beast and y.beast in self.d.DROPS:
            kind=self.d.DROPS[y.beast]
            m=self.record('drop',killer.id,y.id,why='harvest',loc=y.home,
                          refs={n:'dead'},material=kind,lot=len(self.goods)+1)
            self.issue(kind,killer,m)

    def power_refs(self,x):
        refs=super().power_refs(x)
        for slot in ('weapon','armor','accessory'):
            item=x.equipment[slot]
            if item and item.source and not item.lot:
                refs[item.source]='kit'
        if x.id in self.armed:
            blade=self.goods[self.armed[x.id]]
            refs[blade.last]='blade'
            if blade.receipt:
                refs[blade.receipt]='delivery'
        if not x.beast and skilled(x,'fight') and x.career.last:
            refs[x.career.last]='practice'
        return refs

    record_kinds={'plague'}

    def after_record(self,e):
        # Эпидемию помнят, даже если в этот раз все выжили.
        self.outbreaks[e.loc]=e.id

    def prevent_plague(self,x,plague):
        ward=self.wards.get(x.home)
        if not ward or ward[0]<=self.t:
            return False
        self.record('cure',x.id,why='plague',refs={ward[1]:'remedy',plague:'affliction'},saved=x.id)
        return True

    def eligible(self,x):
        if x.beast or not x.alive or x.prisoner or self.t-x.born<60:
            return False
        return x.career.rank>=self.d.LICENSE.get(x.career.trade,101)

    def hunt(self,x,y,guard):
        if not self.eligible(x) or not y.alive or not has(y,'pure') or self.distance(x,y.home)>3:
            return
        # Старшая ступень открывает саму возможность догнать зверя.
        # Фея может отвести охотника по ложному следу, но не всегда.
        refs=because((x.career.last,'practice'))
        if guard:
            m=self.record('veil',guard.id,y.id,x.id,why='guard',loc=y.home,protected=y.id)
            refs[m]='veil'
        power=self.strength(x)+x.career.rank/10
        if x.id in self.armed:
            refs[self.goods[self.armed[x.id]].last]='blade'
        p=chance(power,38 if guard else 15)
        roll=self.market.random()
        n=self.record('pursuit',x.id,y.id,why='harvest',loc=y.home,refs=refs,
                      rank=x.career.rank,trade=x.career.trade,success=roll<p,roll=roll,probability=p)
        if roll<p:
            self.kill_or_save(x,y,n,'harvest')
        else:
            self.roam(y,self.market.choice(self.s[y.home].links))
        return n

    def wilderness(self,workers):
        r=self.market
        # Ограниченный прирост стада, не более семи животных одновременно.
        # Погибшая особь и её рог больше никогда не возникают повторно.
        living=[self.p[i] for i in self.wild if self.p[i].alive and i not in self.trips]
        herd=[x for x in living if has(x,'pure')]
        if self.t and self.t%12==0 and len(herd)<7 and len(herd)>=2:
            baby=self.spawn('herd')
            self.record('foal',baby.id,why='birth',herd=len(herd)+1)
        guards=[x for x in living if has(x,'heals')]
        for f in guards:
            if herd:
                target=min(herd,key=lambda y:self.distance(f,y.home))
                if self.distance(f,target.home)<=3:
                    self.roam(f,target.home)
        # Один след на сезонный сбор. Выбор охотника зависит от нужды,
        # отваги и жадности. Милосердный не идёт на промысел.
        hunters=[x for x in workers if self.eligible(x) and x.odd!='mercy']
        # Встречи зависят от плотности. Редкое животное труднее
        # обнаружить. Последнюю особь всё ещё можно убить.
        if herd and hunters and r.random()<.58*len(herd)/7:
            target=r.choice(herd)
            near=[x for x in hunters if self.distance(x,target.home)<=3]
            if near:
                hunter=max(near,key=lambda z:z.traits[0]+z.traits[2]+r.randrange(12)-z.money//5)
                guard=next((z for z in guards if z.home==target.home and z.id not in self.trips),None)
                self.start_hunt(hunter,target,guard)
        for x in living:
            if not x.alive or self.t<x.wake or x.id in self.trips:
                continue
            if has(x,'grants'):
                # Плата за свободу родственника — все сбережения. Отказ
                # зависит от приоритета родни перед богатством у самого плательщика.
                clients=[z for z in workers if z.id not in self.trips and z.money>=2
                         and (self.genie_client(z,x) if hasattr(self,'genie_client')
                              else self.distance(z,x.home)<=2)]
                r.shuffle(clients)
                for z in clients:
                    captive=next((self.p[i] for i in self.kin(z) if self.knows_capture(z,self.p[i])),None)
                    if captive:
                        accepts=z.traits[1]+3*(z.fear=='alone')>z.traits[2]+z.money//10
                        n=self.record('bargain',z.id,x.id,captive.id,why='save',
                            refs={captive.capture:'cell'},accepted=accepts,price=z.money,
                            free=captive.id if accepts else 0)
                        if accepts:
                            x.receive(z.money,n)
                            z.spend(z.money)
                            self.release(captive,n)
                        break
                x.wake=self.t+28
            if has(x,'reborn'):
                # После возрождения остаётся пепел. Подобрать его можно
                # только в том же месте, пока он не остыл.
                local=[z for z in workers if z.home==x.home and z.id not in self.trips]
                if local:
                    z=r.choice(local)
                    m=self.record('rebirth',x.id,z.id,why='renew',material='ash',lot=len(self.goods)+1)
                    self.issue('ash',z,m)
                x.wake=self.t+48
            if not has(x,'heals') and x.id not in self.trips:
                self.schedule(1+(x.id*71+self.t*13)%330,self.roam,x,r.choice(self.s[x.home].links))

    def weapon_need(self,x):
        if self.has_weapon_order(x):
            return
        realm=self.crown(x)
        if realm and realm.war:
            enemy=self.g[realm.enemy].ruler
            if enemy and enemy!=x.id:
                return 18+x.traits[0],'arm',enemy,realm.war
        targets=[g for g in x.goals if g.key in ('revolt','raid','rule','avenge',
            'hunt','save','recover','claim') and not g.end and not g.cancelled and self.p[g.b].alive
            and (g.key!='save' or self.knows_capture(x,self.p[g.c]))
            and (g.key not in ('rule','revolt','claim') or self.g[x.clan].ruler==g.b)
            and (g.key!='raid' or self.known_war(x)==g.start)]
        if targets:
            g=max(targets,key=lambda a:a.value)
            return 9+x.traits[0]+g.value//10,'arm',g.b,g.start

    def trained(self,c,product):
        job=arts.PROCESS.get(product,'shape')
        return (arts.capable(c.trade,c.rank,job)
                and (job!='shape' or product in arts.designs(c.trade)))

    def artisan_for(self,x,product):
        if self.trained(x.career,product):
            return x

    def production_site(self,x,product):
        maker=self.artisan_for(x,product)
        return self.station(x) if maker is x else x.home if maker else None

    def orders_for(self,x,lot,products):
        """Ярмарка и доставка спрашивают заново, кому нужна работа.
        Первые три особых результата исполняет старый склад. Личная вещь
        переходит заказчику и действует через обычные means и apply."""
        loc=x.home
        if arts.OUTPUT['temper'] in products:
            # Это предложение кузнеца. До ковки market.deliver проверяет
            # заказ и деньги, а в make передаёт победителя торгов.
            yield 7+x.traits[2]+5*bool(self.known_war(x)),arts.OUTPUT['temper'],0,self.known_war(x)
        if arts.OUTPUT['release'] in products:
            for i in self.kin(x):
                y=self.p[i]
                # Пока ключ в дороге, второй для той же темницы не нужен.
                if self.knows_capture(x,y) and self.keys_sent.get(i)!=y.capture:
                    yield (13+2*x.traits[1])*16,arts.OUTPUT['release'],i,y.capture
        epidemic=self.outbreaks.get(loc)
        # Срок памяти — прежний срок хранения лекарства, 12 лет.
        if (arts.OUTPUT['distill'] in products and epidemic and self.day-self.log[epidemic].day<12*YEAR
                and self.wards.get(loc,(0,))[0]<=self.t):
            # Страх слабеет с каждым годом. Через шесть лет запас от чумы
            # вдвое менее важен, и мастер охотнее берёт заказ живого соседа.
            left=12*YEAR-(self.day-self.log[epidemic].day)
            yield ((6+x.traits[1]+min(9,len(self.s[loc].people)//4))*15*left//(12*YEAR),
                   arts.OUTPUT['distill'],0,epidemic)
        # Заказчик платит обычную цену материала и две смены (как за
        # копию в things). Близкому мастер может помочь за свой счёт.
        for who,k,cause in self.craft_requests.get(loc,()):
            if k not in products:
                continue
            y=self.p[who]
            if not self.local(y,loc) or x.id in y.enemies or y.id in x.enemies:
                continue
            if not self.request_live(y,k,cause) or self.means_for_order(y,k):
                continue
            fee=self.order_fee(x,y,lot)
            if fee and (self.budget(y)<fee or self.ban(y.id,'money') or self.ban(x.id,'money')):
                continue
            yield fee or self.d.RARE_BASE[lot.kind]+x.traits[1]*self.d.JOB_PAY,k,who,cause

    def means_for_order(self,y,k):
        return any(k in t.props and not t.hidden and self.usable(t) for t in self.held.get(y.id,{}).values())

    def order_fee(self,x,y,lot):
        if x is y or (y.id in self.kin(x) and x.traits[1]>x.traits[2]):
            return 0
        return self.d.RARE_BASE[lot.kind]+2*self.d.JOB_PAY

    def request_live(self,y,k,cause):
        """После пути проверяем исходное событие, а не похожую новую беду."""
        e=self.log[cause]
        if e.kind=='hunger':
            return y.food==cause
        if e.kind=='vow':
            a=self.current.get(y.id)
            return a and a.vow==cause and not a.end and a.goal and not a.goal.end and not a.goal.cancelled
        if e.kind=='harvest_balance':
            return self.last_harvest.get(y.home)==cause and self.stores[y.home]>0 and y.home not in self.chilled
        if e.kind=='peril':
            return self.day-e.day<YEAR and self.p[e.a].alive
        return y.hurt==cause and self.t-e.t<8

    def gather_orders(self,workers):
        """Местные заказы на этой ярмарке. Восемь сезонов — срок раны
        (wits.need41). От чего защищаться, решает уже известная природа
        удара, а не вид существа. Клятва задаёт цель, не готовую вещь."""
        from ..things.shields import GUARDS
        from ..things.means import USES
        self.craft_requests={}
        for y in workers:
            rows=self.craft_requests.setdefault(y.home,[])
            harvest=self.last_harvest.get(y.home)
            if (harvest and self.log[harvest].delta['spoil'] and self.stores[y.home]
                    and y.values['wealth']>=75 and y.traits[2]>y.traits[1]):
                # Хозяин видел потерю запасов и хочет сохранить остаток.
                # Подходит любое свойство, которое позволяет выполнить
                # работу preserve из arts. Одно хранилище на поселение.
                rows.extend((y.id,k,harvest) for k in self.d.MATERIAL_CAPABILITIES
                            if arts.fits('preserve',arts.work_powers((k,),1)))
            if y.food and (not self.budget(y) or self.short_years[y.home]>1):
                rows.extend((y.id,k,y.food) for k,_ in USES['food'])
            if y.hurt and self.t-self.log[y.hurt].t<8:
                rows.append((y.id,'heal',y.hurt))
            n=self.news42[y.home].get('peril')
            if n and self.log[n].b==y.id:
                e=self.log[n]
                rows.extend((y.id,k,n) for k in GUARDS[self.blow41(e,self.p.get(e.a))])
            a=self.current.get(y.id)
            if a and a.goal and a.key in ('avenge','save','hunt') and a.goal.b in self.p:
                e=self.log[a.vow]
                foe=self.p[a.goal.b]
                rows.extend((y.id,k,a.vow) for k in GUARDS[self.blow41(e,foe)])
                rows.extend((y.id,k,a.vow) for k in self.d.MATERIAL_CAPABILITIES if self.works41(foe,k))

    def use_for(self,x,lot):
        """Ценность, результат, заказчик и причина. Материал не расходуется."""
        props=self.d.MATERIAL_PROPS.get(lot.kind)
        if not props:
            return self.weapon_need(x) if lot.parent else None
        if x.id in self.trips or self.busy.get(x.id,0)>self.t or not self.can_work(x):
            return
        c=x.career
        products=feasible(c.trade,c.rank,props,bool(self.iron))
        if self.risen and 'magic' not in self.scars.get(x.id,()):
            for z in self.risen.values():
                if z.owner==x.id and z.site==x.home and self.service_ready(z.body) and z.body not in self.saved_souls:
                    products+=feasible(z.trade,z.rank,props,bool(self.iron))
        if not products:
            return
        return max((u for u in self.orders_for(x,lot,products) if self.production_site(x,u[1]) is not None),
                   key=lambda u:u[0],default=None)

    def make(self,x,lot,use,customer=None):
        value,product,target,need=use
        if lot.used or lot.id in self.freight or lot.owner!=x.id:
            return
        if not need and arts.PROCESS.get(product)=='shape':
            return
        if need and self.log[need].kind=='seek_property':
            # Прямой заказ при встрече. За ценой и умением заново обращаемся
            # к тому же мастеру: одних слов о чужой вещи недостаточно.
            if (self.log[need].a!=target or self.log[need].delta.get('plan')!='copy'
                    or self.log[need].delta.get('property')!=product or self.maker(self.p[target],product)!=(x,lot)):
                return
        elif self.use_for(x,lot)!=use:
            return
        maker=self.artisan_for(x,product)
        c=maker.career
        place=self.production_site(x,product)
        job=arts.PROCESS.get(product,'shape')
        if customer:
            target,need=customer[2].id,customer[3][3]
        ore=self.iron.pop(0) if job=='temper' else 0
        refs=because((lot.last,'material'),(c.last,'practice'),(ore,'metal'),(need,'need'))
        if lot.receipt:
            refs[lot.receipt]='delivery'
        if maker is not x:
            refs[self.risen[maker.id].source]='binding'
        m=self.record('make',x.id,target,0 if maker is x else maker.id,why=product,loc=place,refs=refs,rank=c.rank,
                      lot=lot.id,product=product,metal=ore,process=job,
                      props=list(self.d.MATERIAL_PROPS[lot.kind]),property=product if job=='shape' else '',client=target,
                      result=len(self.goods)+1 if job=='temper' else 0)
        lot.used=m
        # Легендарный заказ занимает редкую оснастку надолго.
        # Мастер может продолжать обычную работу и продавать готовое.
        self.busy[x.id]=self.t+(4*self.d.FORGE_YEARS if job=='temper' else 4)
        if maker is not x:
            self.lease_crafter(maker,product,m)
        if job=='temper':
            sword=self.issue(product,x,m,lot.id)
        elif job=='distill':
            # Лекарство хранится 12 лет и защищает весь посёлок.
            self.wards[x.home]=(self.t+48,m)
            self.record('protect',x.id,why=product,refs={m:'remedy'},until=self.t+48,site=x.home)
        elif job=='release':
            y=self.p[target]
            self.keys_sent[y.id]=y.capture
            self.carry_key(x,y,m,y.capture,place,m)
        elif job=='shape':
            y=self.p[target]
            fee=self.order_fee(x,y,lot)
            if fee:
                self._move_cash(y,x,m,fee)
            source='order' if self.log[need].kind=='seek_property' else 'craft'
            t=self.wonder43(y,(product,),source,m,maker.id)
            # Сила личной вещи зависит от труда, а не от новой жеребьёвки.
            # От порога 60 до предела 100 — две ступени по 20.
            self.might43[t.origin]=self.log[t.origin].delta['might']=min(3,1+(c.rank-60)//20)
            self.log[m].delta.update(paid=fee,carrier=t.origin)
            if self.log[need].kind=='harvest_balance':
                self.chilled[y.home]=m
            elif y.food==need and self.means(y,'food'):
                self.record('item_relief',y.id,why='craft',refs={m:'food',y.food:'hunger'},fed=y.id)
                y.food=0
            elif need and y.hurt==need:
                self.apply(x,y,product,m,'direct',t)
        self.counts['made_'+product]+=1
        if job=='temper':
            return sword

    def carry_key(self,x,y,made,cell,node,last):
        """Ключ едет от мастерской до темницы с гонцом, как письмо
        (tidings.post_step): по тем же дорогам, заставам и срокам.
        x — мастер, y — узник, made — событие make, cell — пленение, ради
        которого ключ делали, node — где ключ сейчас, last — прошлый шаг.
        Зовут make и сама себя через schedule. Итог: unlock на месте
        темницы либо key_late, если узник уже свободен, мёртв или схвачен
        заново. Раньше замок открывался в день изготовления за любое
        число дней пути (Нора и Роберт, зерно 44720002)."""
        if not y.alive or y.capture!=cell:
            self.record('key_late',x.id,y.id,why='freed' if y.alive else 'dead',loc=node,
                        refs={made:'key',**({last:'road'} if last!=made else {})})
            return
        if node==y.home:
            n=self.record('unlock',x.id,y.id,y.prisoner,why='save',loc=node,
                          refs={**({last:'road'} if last!=made else {}),made:'key',cell:'cell'},free=y.id)
            self.release(y,n)
            return
        _,route=self.itinerary(x,node,y.home,'horse')
        if not route:
            # Дороги закрыты. Гонец пробует снова через 15 дней, как почта.
            self.schedule(15,self.carry_key,x,y,made,cell,node,last)
            return
        days=self.days(node,route[1],'horse',self.day)+self.crossing(node,route[1],'horse')
        self.schedule(days,self.key_step,x,y,made,cell,node,route[1],last,days)

    def key_step(self,x,y,made,cell,origin,node,last,days):
        """Один перегон гонца с ключом. Зовёт календарь из carry_key."""
        n=self.record('key_leg',x.id,y.id,why='save',loc=node,refs={last:'road'},origin=origin,days=days)
        self.carry_key(x,y,made,cell,node,n)

    def duel_effects(self):
        """Повторяем только расчёт уже сыгранного боя. Состав и жребий те
        же, по очереди исключаем бонус одного оружия. Событий не дописываем."""
        for e in self.log[1:]:
            if e.kind!='win':
                continue
            for m,reason in e.refs.items():
                if reason!='blade':
                    continue
                edge=self.log[m]
                user=edge.b if edge.kind=='sale' else edge.a
                side=user
                for j in e.refs:
                    ally=self.log[j]
                    if ally.kind in ('aid','turn') and ally.a==user:
                        side=ally.delta['side']
                assert side in (e.a,e.b)
                d=e.delta
                left=side==d['attacker']
                hit=next(h for h in d['hits'] if h['actor']==user)
                change=hit['net']-hit['spare']
                p=chance(d['left']-change*left,d['right']-change*(not left))
                if change>0 and (d['roll']<p)!=(d['roll']<d['probability']):
                    yield e.id,m,user,side,p

    def year(self):
        for s in self.s.values():
            loss=self.log[self.ice[s.id][1]].delta['loss'] if s.id in self.ice else 0
            normal=self.initial_food[s.id]+min(5,self.meals[s.id])+min(2,self.tools[s.id])
            s.food=max(1,normal-loss)
            if loss:
                giant,source=self.ice[s.id]
                self.record('blight',giant,why='ice',loc=s.id,refs={source:'ice'},
                            normal=normal,actual=s.food,loss=normal-s.food)
        self.meals.clear()
        self.tools.clear()
        self.routes.clear()
        super().year()
        workers=[]
        for x in self.shift_order():
            if x.beast or not x.alive or x.prisoner or self.t-x.born<60 or x.id in self.trips:
                continue
            self.outfit(x)
            workers.append(x)
            # Плен, тяжёлая рана и дальняя служба отнимают рабочее время.
            if x.hurt and self.t-self.log[x.hurt].t<4:
                continue
            if x.service and self.market.random()<.3:
                continue
            if x.career.trade in self.d.STATIONS:
                self.schedule(self.shift_delay(x),self.shift,x)
            else:
                self.regular_shift(x,x.home)
        self.wilderness(workers)
        workers=[x for x in workers if x.id not in self.trips]
        self.recover_blades(workers)
        self.gather_orders(workers)
        self.fair(workers)
        self.census()

    def recover_blades(self,workers):
        """Житель места находки может снова ввести бесхозный меч в оборот."""
        for oid,site in list(self.vault.items()):
            finders=[x for x in workers if x.alive and not x.prisoner and x.home==site
                     and x.id not in self.armed]
            if finders:
                x=self.market.choice(finders)
                lot=self.goods[oid]
                n=self.record('find',x.id,why='recovery',refs={lot.last:'cache'},lot=oid)
                self.transfer(lot,x,n)
                del self.vault[oid]
