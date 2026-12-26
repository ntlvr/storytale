"""Угрозы растут от конкретных происшествий. Объявления и награды
привязаны к особи. После гибели её место может занять другая особь.
"""
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
from random import Random
from engine.model import because
from engine.runtime import SEASON

SPECIES=json.loads(Path(__file__).with_name('bestiary.json').read_text(encoding='utf8'))
DENS=('troll','wood_spirit','spider','basilisk')
BRIDGES=(3,8,17,21)
HEROES=('guard','hunting','magic')


@dataclass
class Threat:
    born: int
    origin: int
    last: int=0
    incidents: int=0
    level: int=1
    call: int=0
    next_call: int=0
    patron: int=-1
    reward: int=0
    fallen: int=0
    master: int=0
    edge: int=-1
    seasons: int=0
    season: int=-1


class Bestiary:
    def init_bestiary(self,seed):
        self.fauna=Random(457217+seed)
        self.dangers={}
        self.lairs={}
        self.ice={}
        self.ready=Counter()
        self.serials=Counter()
        self.payouts={}
        self.stone={}
        self.lights={}
        self.blood={}
        for i in self.beasts:
            self.awaken(self.p[i])
        for kind in (*DENS,'firebird'):
            self.settle(kind)

    def awaken(self,x,source=0,fallen=0,master=0):
        k=x.beast
        spec=SPECIES[k]
        self.serials[k]+=1
        x.epithet=spec['names'][(self.serials[k]-1)%len(spec['names'])]
        if fallen:
            x.former=fallen
        self.d.BEASTS.setdefault(k,(spec['title'],x.epithet))
        self.dangers[x.id]=Threat(self.day,x.home,fallen=fallen,master=master)
        x.odd='beast'
        if k not in ('hoard','frost'):
            power=spec['strength']*2
            x.skills=([3,power,2,1] if 'magic' in spec['props'] else [power,2,2,1])
            x.wake=self.t+self.fauna.randint(1,3)
            self.beasts.append(x.id)
        if k in ('troll','wood_spirit','spider'):
            self.lairs[x.home]=x.id
        n=self.record('awaken',x.id,fallen,master,why=k,refs=because((source,'origin')),
                      source=spec['source'],place=x.home)
        self.dangers[x.id].last=n
        return x

    def settle(self,kind,site=None,source=0,fallen=0,master=0):
        spec=SPECIES[kind]
        if self.t<self.ready[kind] or sum(self.p[i].beast==kind for i in self.dangers)>=spec['limit']:
            return
        if site is None:
            choices=[a for a in spec['sites'] if a not in self.lairs
                     and not any(self.p[i].home==a and self.p[i].beast==kind for i in self.dangers)]
            if not choices:
                return
            site=self.fauna.choice(choices)
        x=self.add(site,0,kind=='firebird',beast=kind)
        self.ready[kind]=self.t+spec['rest']
        return self.awaken(x,source,fallen,master)

    def beast_season(self):
        # Скелет возникает только из погибшего на службе. Упырю нужна кровь.
        for k in DENS:
            if self.t>=self.ready[k] and self.fauna.random()<.14:
                self.settle(k)
        self.blood={a:n for a,n in self.blood.items() if self.t-self.log[n].t<=2}
        if self.blood and self.fauna.random()<.32:
            loc=max(self.blood,key=self.blood.get)
            self.settle('ghoul',loc,self.blood[loc])
        for loc,(giant,n) in list(self.ice.items()):
            if giant not in self.dangers and self.t%4!=3:
                self.thaw(loc,self.p[giant].death)
        for i in list(self.dangers):
            x=self.p[i]
            if not x.alive or self.t<x.wake or not self.present(i):
                continue
            x.wake=self.t+SPECIES[x.beast]['period']
            if hasattr(self,'honour') and self.honour(x):
                continue
            getattr(self,'act_'+x.beast)(x,self.dangers[i])
        self.healing_visit()

    def danger(self,x,why,target=0,loc=None,source=0,**details):
        d=self.dangers[x.id]
        d.incidents+=1
        old=d.level
        if d.season!=self.t:
            d.season=self.t
            d.seasons+=1
        # Поток путников не может сделать паука непобедимым за день.
        growth=d.seasons//3
        if x.beast=='frost':
            growth=len(self.ice)//2
        elif x.beast=='basilisk':
            growth=sum(self.p[i].prisoner==x.id for i in self.stone)//2
        elif x.beast=='hoard':
            growth=x.money//(40*self.d.JOB_PAY)
        elif x.beast=='ghoul':
            growth=d.incidents//2
        d.level=min(5,1+growth)
        loc=x.home if loc is None else loc
        n=self.record('peril',x.id,target,why=why,loc=loc,
                      refs=because((d.last,'history'),(source,'trigger')),
                      level=d.level,previous=old,**details)
        d.last=n
        if self.t>=d.next_call and (d.incidents>=2 or why in ('stone','bite','freeze','tribute')):
            self.commission_hunt(x,loc,n)
        return n

    def commission_hunt(self,x,loc,n):
        d=self.dangers[x.id]
        group=self.g[self.s[loc].group]
        if not group.ruler or not self.p[group.ruler].alive or group.treasury<self.d.JOB_PAY*10:
            return
        people=[self.p[i] for i in self.targets(loc) if self.t-self.p[i].born>=64]
        candidates=[z for z in people if (z.career.trade in HEROES or z.service or z.traits[0]>=7)
                    and not any(g.key=='hunt' and g.b==x.id and not(g.end or g.cancelled) for g in z.goals)]
        if not candidates:
            return
        if not d.call:
            d.patron=group.id
            # Опасность оплачивает казна. Более опасный зверь требует отряда.
            d.reward=self.d.JOB_PAY*(10+3*SPECIES[x.beast]['strength']**2+10*d.level)
            d.call=self.record('bounty',group.ruler,x.id,why=x.beast,loc=loc,
                               refs={n:'peril'},reward=d.reward,realm=d.patron)
        def score(z):
            return self.strength(z)+z.traits[0]+5*(z.career.trade in HEROES)+self.fauna.randrange(12)
        hero=max(candidates,key=score)
        m=self.record('summons',hero.id,x.id,why=x.beast,loc=loc,
                      refs={d.call:'bounty',n:'peril'},reward=d.reward)
        self.aim(hero,'hunt',x.id,0,m,49+4*d.level+hero.traits[2])
        d.next_call=self.t+4

    def strength(self,x):
        base=super().strength(x)
        if x.id not in self.dangers:
            return base
        d=self.dangers[x.id]
        # Богатство дракона даёт убывающий прирост силы.
        if x.beast=='hoard':
            base+=min(9,x.money**.5/2)-x.money/7
        if x.beast=='skeleton' and self.p[d.master].alive:
            base+=4
        if self.lit(x.home) and 'fears_light' in SPECIES[x.beast]['props']:
            base*=.55
        return max(1,base+1.6*(d.level-1))

    def die(self,y,n,killer=None):
        # Сначала обычное наследование, освобождение узников и смена власти.
        super().die(y,n,killer)
        self.stone.pop(y.id,None)
        if not y.beast:
            if killer:
                self.blood[y.home]=n
                if (y.service and y.service!=killer.id and y.oath and y.traits[1]>=7 and self.p[y.service].alive
                        and self.fauna.random()<.4):
                    self.settle('skeleton',y.home,n,y.id,y.service)
            return
        d=self.dangers.pop(y.id,None)
        if not d:
            return
        if self.lairs.get(y.home)==y.id:
            del self.lairs[y.home]
        self.ready[y.beast]=self.t+SPECIES[y.beast]['rest']
        if not killer or killer.beast:
            return
        loot=y.money if y.beast in ('hoard','troll') else 0
        group=self.g.get(d.patron)
        paid=min(group.treasury,d.reward) if group else 0
        if paid or loot:
            m=self.record('prize',killer.id,y.id,why=y.beast,loc=y.home,
                    refs=because((n,'dead'),(d.call,'bounty')),gold=loot,reward=paid,realm=d.patron)
            if paid:
                group.treasury-=paid
            y.spend(loot)
            killer.receive(paid+loot,m)
            self.payouts[y.id]=m

    def act_hoard(self,x,d):
        # Ищет запах золота на переправах. После перелёта сбор дани
        # происходит в месте назначения, а не при выборе цели.
        def gold(a):
            return sum(self.p[i].money for i in self.targets(a))
        dest=max(BRIDGES,key=gold)
        if dest!=x.home:
            self.depart(x,dest,'tribute')
        else:
            self.tribute(x)

    def tribute(self,x):
        if getattr(self,'stage',0)>=32:
            return self.tribute32(x)
        ids=self.targets(x.home)
        if not ids:
            return
        y=max((self.p[i] for i in ids),key=lambda p:p.money)
        doubled=y.odd=='fame'
        price=min(y.money,self.d.JOB_PAY*(8+4*self.dangers[x.id].level)*(1+doubled))
        if price:
            n=self.danger(x,'tribute',y.id,amount=price,doubled=doubled)
            y.spend(price)
            x.receive(price,n)

    def act_frost(self,x,d):
        if self.t%4!=3:
            x.wake=self.t+3-self.t%4
            return
        edge={b for a in self.ice for b in self.s[a].links if b not in self.ice}
        if x.home not in self.ice:
            loc=x.home
        elif edge:
            loc=max(sorted(edge),key=lambda a:len(self.s[a].people))
        else:
            return
        if self.lit(loc):
            return
        n=self.danger(x,'freeze',loc=loc,loss=3+min(5,1+len(self.ice)//2))
        self.ice[loc]=(x.id,n)

    def thaw(self,loc,source):
        giant,n=self.ice.pop(loc)
        self.record('thaw',giant,why='warmth',loc=loc,refs={n:'ice',source:'cause'},restored=loc)

    def act_troll(self,x,d):
        # Засада действует при проходе путника. Если мост опустел, тролль
        # снимает заставу и пешком перебирается к другой переправе.
        if self.lairs.get(x.home)!=x.id or self.t-self.log[d.last].t>=8:
            choices=[a for a in BRIDGES if a!=x.home and a not in self.lairs]
            if choices and self.depart(x,self.fauna.choice(choices),'relocate'):
                if self.lairs.get(x.home)==x.id:
                    self.lairs.pop(x.home)

    def act_spider(self,x,d):
        if not self.lit(x.home):
            self.danger(x,'web')

    def act_wood_spirit(self,x,d):
        # Леший скрывает выход к наиболее людной соседней дороге.
        path=max(self.s[x.home].links,key=lambda a:len(self.s[a].people))
        d.edge=path
        self.danger(x,'hide',edge=path)

    def act_basilisk(self,x,d):
        ids=self.targets(x.home)
        if not ids:
            return
        residents=[self.p[i] for i in ids]
        mirror=next((y for y in residents if 'truth' in y.goods),None)
        if mirror:
            self.reflect(mirror,x,d.last)
            return
        singer=next((y for y in residents if y.career.trade=='song' and y.career.rank>=50
                     and (getattr(self,'stage',0)<32 or ('voice' not in self.scars.get(y.id,{})
                          and not self.ban(y.id,'song') and not self.transformed(y)))),None)
        if singer and not self.guarding(x):
            n=self.record('repel',singer.id,x.id,why='noise',refs={d.last:'peril'},rank=singer.career.rank)
            self.depart(x,self.fauna.choice(self.s[x.home].links),'roam',refs={n:'noise'})
            return
        victims=[p for p in residents if 'ward' not in p.goods and 'life' not in p.goods
                 and not self.guarding(p)]
        if victims:
            self.petrify(x,self.fauna.choice(victims),d.last)

    def petrify(self,x,y,source):
        if getattr(self,'stage',0)>=38:
            # danger сразу созывает охотников. Пострадавший уже не может
            # увидеть случившееся со стороны и вызваться убить василиска.
            y.prisoner=x.id
        n=self.danger(x,'stone',y.id,source=source,prisoner=y.id)
        self.stone[y.id]=n
        self.captive(x,y,n)
        return n

    def reflect(self,x,y,source):
        m=self.record('reflect',x.id,y.id,why='mirror',
                      refs=because((source,'peril'),(x.goods['truth'],'check')),item='truth')
        return self.kill_or_save(x,y,m,'mirror')

    def fight(self,x,y,g,act,refs):
        if y.beast=='basilisk' and 'truth' in x.goods:
            n=self.reflect(x,y,g.start)
            self.begin(x,g,n)
            self.finish(x,g,n)
            return
        super().fight(x,y,g,act,refs)

    def release(self,y,n):
        later=getattr(self,'stage',0)>=38 and y.id in self.stone
        if not later:
            stone=self.stone.pop(y.id,None)
        super().release(y,n)
        if later:
            stone=self.stone.pop(y.id)
        if stone:
            self.record('revive',y.id,why='stone',refs={stone:'curse',n:'release'},restored=y.id)
            if later:
                self.family_notice(y,n,0)

    def valid(self,x,g):
        if x.id in self.stone:
            return False
        return super().valid(x,g)

    def act_ghoul(self,x,d):
        if self.lit(x.home):
            return
        traces=[a for a in self.blood if not self.lit(a) and self.path(x,a)[0]<=4]
        if not traces:
            return
        site=max(traces,key=self.blood.get)
        if site!=x.home:
            self.depart(x,site,'scent',refs={self.blood[site]:'blood'})
        else:
            self.feed(x)

    def feed(self,x):
        if self.lit(x.home) or x.home not in self.blood:
            return
        ids=self.targets(x.home)
        if not ids:
            return
        y=max((self.p[i] for i in ids),key=lambda z:z.hurt)
        old=y.hurt
        n=self.danger(x,'bite',y.id,source=self.blood[x.home],wounded=old)
        if old and self.t-self.log[old].t<4:
            self.kill_or_save(x,y,n,'blood')
        else:
            y.hurt=n
        self.blood[x.home]=n

    def act_skeleton(self,x,d):
        master=self.p[d.master]
        if not master.alive:
            n=self.record('rest',x.id,master.id,why='oath',
                          refs={master.death:'dead',d.last:'history'},dead=x.id)
            self.die(x,n)
        elif master.home!=x.home:
            self.depart(x,master.home,'roam')

    def ally(self,x,y,attack,excluded):
        for i,d in self.dangers.items():
            if d.master==x.id and i not in (excluded,y.id) and self.can_help(self.p[i],x):
                if hasattr(self,'remember_opponent') and self.remember_opponent(i,x,y,attack):
                    continue
                oath=self.p[d.fallen].oath
                n=self.record('aid',i,x.id,y.id,why='oath',
                      refs=because((attack,'contest'),(oath,'bond'),(d.last,'history')),side=x.id)
                d.last=n
                d.incidents+=1
                return i,n
        return super().ally(x,y,attack,excluded)

    def act_firebird(self,x,d):
        danger=[self.p[i].home for i in self.dangers if self.p[i].beast in ('ghoul','spider')]
        # Золото привлекает птицу, в ледяных землях она ищет корм реже.
        # Одно перо греет местность год, второго там не требуется.
        def attraction(a):
            wealth=sum(self.p[i].money for i in self.targets(a))
            return (min(80,wealth**.5)+self.fauna.randrange(50)+
                    24*(a in danger)+18*(a in self.ice)-150*self.lit(a))
        dest=max(self.s,key=attraction)
        if dest!=x.home:
            self.depart(x,dest,'kindle')
        else:
            self.kindle(x)

    def lit(self,loc):
        return self.lights.get(loc,0)>self.t

    def kindle(self,x):
        self.lights[x.home]=self.t+4
        n=self.record('feather',x.id,why='light',until=self.t+4)
        if x.home in self.ice:
            self.thaw(x.home,n)
        self.dangers[x.id].last=n

    def healing_visit(self):
        if not self.stone:
            return
        for i in self.wild:
            z=self.p[i]
            if not z.alive or z.beast not in ('herd','guardian') or not self.present(i):
                continue
            if getattr(self,'stage',0)>=32 and (not self.service_ready(i) or z.prisoner):
                continue
            victim=next((self.p[j] for j in self.stone if self.p[j].home==z.home),None)
            if victim and self.fauna.random()<.22:
                n=self.record('dispel',i,victim.id,why=z.beast,refs={victim.capture:'cell'},free=victim.id)
                self.release(victim,n)
                if getattr(self,'stage',0)>=32:
                    self.leases[i]=self.day+SEASON
                if not self.stone:
                    break

    def days(self,a,b,mode,day):
        duration=super().days(a,b,mode,day)
        if mode=='flight':
            return duration
        # Холод заметен издали и учитывается при выборе маршрута.
        return duration+4*int(a in self.ice or b in self.ice)

    def crossing(self,a,b,mode,y=None):
        """Неожиданные препятствия раскрываются при выходе на дорогу."""
        if mode=='flight' or (y and y.beast) or a not in self.lairs:
            return 0
        x=self.p[self.lairs[a]]
        d=self.dangers[x.id]
        previous=self.log[d.last]
        # Договор меняет только препятствие. Заставы и законы остаются.
        if y and hasattr(self,'safe_route') and self.safe_route(x,y,b,d,previous):
            return 0
        if x.beast=='troll' and y:
            if y.service==self.g[y.clan].ruler and y.service:
                return 0
            if getattr(self,'stage',0)>=32:
                return self.toll32(x,y,b)
            toll=d.level
            if y.money>=toll:
                n=self.danger(x,'toll',y.id,amount=toll)
                y.spend(toll)
                x.receive(toll,n)
                return 0
            delay=5+toll
            self.danger(x,'detour',y.id,days=delay)
            return delay
        if x.beast=='spider' and not self.lit(a):
            if previous.kind=='awaken':
                return 0
            if y and (y.career.trade=='hunting' and y.career.rank>=50 or 'ward' in y.goods):
                return 0
            delay=2*d.level+2
            self.danger(x,'sleep',y.id if y else 0,days=delay,mode=mode)
            return delay
        if x.beast=='wood_spirit' and d.edge==b:
            if y and ('truth' in y.goods or y.career.trade in ('timber','scout')):
                return 0
            delay=4+3*d.level
            self.danger(x,'lost_path',y.id if y else 0,days=delay,mode=mode)
            return delay
        return 0

    def reach_den(self,x,act,reason):
        if act=='relocate':
            # Другой тролль мог прийти первым.
            if x.home not in self.lairs:
                self.lairs[x.home]=x.id
            else:
                x.wake=self.t+1
        elif not reason:
            if act=='tribute':
                self.tribute(x)
            elif act=='scent':
                self.feed(x)
            elif act=='kindle':
                self.kindle(x)
