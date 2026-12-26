"""Вторая проба. Та же очередь жителей и тот же журнал, отдельная экономика.
Один сезон в году отведён на обычный труд, зверей и ярмарку. Поиск в принятии
решений не участвует. Редкий материал единичен и имеет историю владельцев.
"""
from dataclasses import dataclass
from collections import Counter
from random import Random
from types import SimpleNamespace
from .world import World
from .economy import Market
from .travel import Travel
from .bestiary import Bestiary
from .tidings import Tidings
from .freight import Freight
from .gear import Equipment
from .revenue import Revenue
from engine.model import because, chance
from . import craft_data as data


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
        key=x.home,x.clan,bool(x.beast),'wing' in x.goods,loc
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
        if hasattr(self,'resume31'):
            self.resume31(x)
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
            if act=='rob' and x.career.trade not in ('guard','scout','hunting'):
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
        if (x.beast=='basilisk' and not y.beast and 'life' not in y.goods
                and 'ward' not in y.goods and not self.guarding(y)):
            return self.petrify(x,y,n)
        if y.beast=='herd' and not self.eligible(x):
            return self.record('evade',y.id,x.id,why='guard',refs={n:'contest'},escaped=y.id)
        return super().kill_or_save(x,y,n,why)

    def die(self,y,n,killer=None):
        # Через обычный механизм мира проходит и гибель охотника, и гибель
        # мастера. Право на уже изготовленные вещи переходит к наследникам.
        kin=self.kin(y)
        if getattr(self,'stage',0)>=37:
            kin=self.heirs37(kin)
        super().die(y,n,killer)
        self.stop_travel(y,n)
        for lot in self.goods.values():
            if lot.used or lot.owner!=y.id:
                continue
            if getattr(self,'stage',0)>=26 and self.log[n].kind=='sealed_inside' and lot.id not in self.freight:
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
            location=self.log[n].loc if getattr(self,'stage',0)>=26 else y.home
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
        if not x.beast and x.career.trade in ('guard','magic','hunting') and x.career.last:
            refs[x.career.last]='practice'
        return refs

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
        if not self.eligible(x) or not y.alive or y.beast!='herd' or self.distance(x,y.home)>3:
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
        herd=[x for x in living if x.beast=='herd']
        if self.t and self.t%12==0 and len(herd)<7 and len(herd)>=2:
            baby=self.spawn('herd')
            self.record('foal',baby.id,why='birth',herd=len(herd)+1)
        guards=[x for x in living if x.beast=='guardian']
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
            if x.beast=='spirit':
                # Плата за свободу родственника — все сбережения. Отказ
                # зависит от приоритета родни перед богатством у самого плательщика.
                clients=[z for z in workers if z.id not in self.trips and z.money>=2
                         and (self.genie_client32(z,x) if hasattr(self,'genie_client32')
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
            if x.beast=='ember':
                # После возрождения остаётся пепел. Подобрать его можно
                # только в том же месте, пока он не остыл.
                local=[z for z in workers if z.home==x.home and z.id not in self.trips]
                if local:
                    z=r.choice(local)
                    m=self.record('rebirth',x.id,z.id,why='renew',material='ash',lot=len(self.goods)+1)
                    self.issue('ash',z,m)
                x.wake=self.t+48
            if x.beast!='guardian' and x.id not in self.trips:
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

    def artisan_for(self,x,product):
        job,minimum,_,_=self.d.RECIPES[product]
        if x.career.trade==job and x.career.rank>=minimum:
            return x

    def production_site(self,x,product):
        maker=self.artisan_for(x,product)
        return self.station(x) if maker is x else x.home if maker else None

    def use_for(self,x,lot):
        """Ценность, назначение, адресат и основание потребности."""
        if lot.kind=='blade':
            return self.weapon_need(x)
        if x.id in self.trips or self.busy.get(x.id,0)>self.t:
            return
        for product,(job,minimum,metal,ingredients) in self.d.RECIPES.items():
            if lot.kind not in ingredients or not self.artisan_for(x,product):
                continue
            if (metal and not self.iron) or self.production_site(x,product) is None:
                continue
            if product=='blade':
                return 7+x.traits[2]+5*bool(self.known_war(x)),product,0,self.known_war(x)
            if product=='remedy' and self.wards.get(x.home,(0,))[0]<=self.t:
                return (6+x.traits[1]+min(9,len(self.s[x.home].people)//4))*15,product,0,0
            if product=='key':
                for i in self.kin(x):
                    y=self.p[i]
                    if self.knows_capture(x,y):
                        return (13+2*x.traits[1])*16,product,i,y.capture

    def make(self,x,lot,use):
        value,product,target,need=use
        if lot.used or lot.id in self.freight or lot.owner!=x.id or product not in self.d.RECIPES:
            return
        if self.use_for(x,lot)!=use:
            return
        maker=self.artisan_for(x,product)
        c=maker.career
        place=self.production_site(x,product)
        ore=self.iron.pop(0) if self.d.RECIPES[product][2] else 0
        refs=because((lot.last,'material'),(c.last,'practice'),(ore,'metal'),(need,'need'))
        if lot.receipt:
            refs[lot.receipt]='delivery'
        if maker is not x:
            refs[self.risen[maker.id].source]='binding'
        m=self.record('make',x.id,target,0 if maker is x else maker.id,why=product,loc=place,refs=refs,rank=c.rank,
                      lot=lot.id,product=product,metal=ore,
                      result=len(self.goods)+1 if product=='blade' else 0)
        lot.used=m
        # Легендарный заказ занимает редкую оснастку надолго.
        # Мастер может продолжать обычную работу и продавать готовое.
        self.busy[x.id]=self.t+(4*self.d.FORGE_YEARS if product=='blade' else 4)
        if maker is not x:
            self.lease_crafter(maker,product,m)
        if product=='blade':
            sword=self.issue(product,x,m,lot.id)
        elif product=='remedy':
            # Лекарство хранится 12 лет и защищает весь посёлок.
            self.wards[x.home]=(self.t+48,m)
            self.record('protect',x.id,why=product,refs={m:'remedy'},until=self.t+48,site=x.home)
        elif product=='key':
            y=self.p[target]
            release=self.record('unlock',x.id,target,y.prisoner,why='save',
                                refs={m:'key',y.capture:'cell'},free=target)
            self.release(y,release)
        self.counts['made_'+product]+=1
        if product=='blade':
            return sword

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

    def shift_order(self):
        return self.p.values()

    def shift_delay(self,x):
        return 2+(x.id*41+self.t*7)%240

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
