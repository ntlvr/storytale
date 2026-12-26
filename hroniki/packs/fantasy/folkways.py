"""Девятый круг. Личные правила, орден, судебные решения и тайны."""
from random import Random
from engine.model import because
from .kinship import Kinship
from .tidings import Message
from .lives import VIOLENT
from .travel import YEAR


class Folkways(Kinship):
    def __init__(self,seed,**kw):
        self.fables=Random(782303+seed)
        self.pretenders=set()
        self.tin={}
        self.sleep_delays=set()
        self.bloopers=set()
        self.secrets={}
        self.shrines={0,2,4}
        super().__init__(seed,**kw)

    def add(self,*args,**kwargs):
        x=super().add(*args,**kwargs)
        if not x.beast:
            r=self.fables.randrange(100)
            x.taboo=('alone' if r<12 else 'truth' if r<21 else 'heir' if r<25 else '')
            x.faith='horn' if (x.clan in self.shrines)==(self.fables.random()<.8) else 'market'
            x.order=x.faith=='horn' and x.traits[1]>=5
        return x

    def tale(self,kind,i,j=0,k=0,*,source=0,refs=None,**data):
        links=dict(refs or {})
        if source:
            links[source]='cause'
        people=(i,j,k,*data.get('many',()))
        arcs=[self.current[p] for p in dict.fromkeys(people) if p in self.current]
        if kind in ('courtship','marriage_offer','calculated','obey','rival','jilted','parent_veto','defy','runaway'):
            arcs=[a for a in arcs if a.key=='family']
        if kind=='plague_ward':
            arcs=[a for a in arcs if a.key=='grain']
        for a in arcs:
            links.setdefault(a.vow,'vow')
        n=self.record(kind,i,j,k,why=kind,refs=links,origin=source,**data)
        for a in arcs:
            a.history.append(n)
        return n

    def options(self,x,g,near):
        # В старых мирах сама корона отвращала от любых переговоров.
        if getattr(self,'stage',0)>=38:
            yield from super().options(x,g,near)
            return
        for score,act,b,goal in super().options(x,g,near):
            if (x.id in self.tin or self.ruler(x.id)) and act in ('study','ransom','trade','bribe','ask'):
                # В короне переговоры кажутся пустой тратой времени.
                score-=42
            yield score,act,b,goal

    def send(self,msg,delay=0,reason='notice'):
        speaker=self.p.get(msg.speaker)
        fact=self.log[msg.fact]
        if (speaker and getattr(speaker,'taboo','')=='truth' and msg.channel=='rumor'
                and fact.kind=='kill' and msg.claim!=fact.a):
            # Свидетель не станет называть невиновного даже по просьбе убийцы.
            self.tale('testify',speaker.id,fact.a,fact.b,source=fact.id)
            msg.claim=fact.a
        return super().send(msg,delay,reason)

    def life_month(self):
        super().life_month()
        self.court_month()
        if self.day%YEAR:
            return
        self.unwed_year()
        for x in list(self.p.values()):
            if not self.adult(x) or x.prisoner or not self.present(x.id):
                continue
            if (x.taboo=='heir' and x.id not in self.pretenders and not self.ruler(x.id)
                    and self.fables.random()<.12):
                self.claim_birthright(x)
            if getattr(self,'stage',0)<38 and (self.ruler(x.id) or x.id in self.tin):
                self.fool_purchase(x)

    def claim_birthright(self,x):
        king=self.g[x.clan].ruler
        if not king or king==x.id or king in x.parents:
            return
        self.pretenders.add(x.id)
        n=self.tale('birthright',x.id,king)
        if x.simple:
            # Мнение простого жителя о престолонаследии само по себе не поднимает бунт.
            self.wakeup(x)
            return n
        g=self.aim(x,'revolt',king,0,n,95)
        if g:
            self.consider(x,'revolt',n,80,g)
        return n

    def wilderness(self,workers):
        # Притязание на престол не выражает согласия отдать джинну все деньги.
        # Остаются обычные сделки при увечье и пленении близкого.
        if getattr(self,'stage',0)>=38:
            return super().wilderness(workers)
        for i in self.wild:
            genie=self.p[i]
            if genie.beast!='spirit' or not genie.alive or genie.wake>self.t or not self.present(i):
                continue
            client=next((x for x in workers if x.id in self.pretenders and self.present(x.id)
                         and x.id not in self.tin and not self.ruler(x.id) and x.money>=self.d.JOB_PAY
                         and (self.genie_client32(x,genie) if hasattr(self,'genie_client32')
                              else self.distance(x,genie.home)<=2)),None)
            if client and self.fables.random()<.42:
                self.literal_wish(client,genie)
                genie.wake=self.t+12
        super().wilderness(workers)

    def literal_wish(self,x,genie):
        if getattr(self,'stage',0)>=38:
            return
        price=x.money
        wish=self.tale('wish_crown',x.id,genie.id,paid=price)
        self._move_cash(x,genie,wish,price)
        self.tin[x.id]=self.tale('tin_crown',x.id,genie.id,source=wish)
        return self.tin[x.id]

    def fool_purchase(self,x):
        if getattr(self,'stage',0)>=38 or x.id in self.bloopers or x.money<3*self.d.JOB_PAY:
            return
        seller=next((self.p[i] for i in self.targets(x.home) if i!=x.id and self.adult(self.p[i])),None)
        if seller:
            self.bloopers.add(x.id)
            price=3*self.d.JOB_PAY
            n=self.tale('turnip',x.id,seller.id,source=self.tin.get(x.id) or x.reign,paid=price)
            self._move_cash(x,seller,n,price)

    def undertake(self,x,y,g,act,b,refs):
        if (act in VIOLENT and act!='escape' and x.taboo=='alone' and y and x.home!=y.home
                and not self.teams.get(x.id) and not x.prisoner):
            key=(x.id,g.start)
            if key not in self.sleep_delays:
                self.sleep_delays.add(key)
                n=self.tale('dark',x.id,b,source=g.start)
                self.log[n].delta['destination']=y.home
                a=self.current.get(x.id)
                if a and a.goal is g and g.b and g.b==b:
                    z=self.recruit(x,a,self.strength(y))
                    if z:
                        self.tale('night_guard',x.id,z.id,source=n)
                        self.wakeup(x)
                        return
                g.last=n
                self.wakeup(x)
                x.blocked=self.t+1
                return
            if not self.teams.get(x.id):
                # Лучше отказаться от похода, чем ночевать в одиночку.
                g.cancelled=True
                g.last=self.tale('stay_home',x.id,b,source=g.last or g.start)
                return
        return super().undertake(x,y,g,act,b,refs)

    def sacred_herd(self,site):
        return next((self.p[i] for i in self.wild if self.p[i].beast=='herd'
                     and self.p[i].alive and self.p[i].home==site and self.present(i)),None)

    def plague_guard(self,s,ids):
        unicorn=self.sacred_herd(s.id)
        if not unicorn:
            return False
        self.tale('plague_ward',unicorn.id,loc=s.id,many=ids,saved=len(ids))
        return True

    def hunt(self,x,y,guard):
        if not self.eligible(x) or not y.alive or y.beast!='herd' or x.home!=y.home or not self.present(y.id):
            return
        if x.faith=='horn':
            return self.tale('sacred',x.id,y.id)
        judge=next((self.p[i] for i in self.targets(y.home) if self.p[i].order and self.adult(self.p[i])),None)
        if self.s[y.home].group in self.shrines and judge:
            return self.hearing(judge,x,y)
        return super().hunt(x,y,guard)

    def hearing(self,judge,x,y):
        n=self.tale('order_stop',judge.id,x.id,y.id)
        fine=min(x.money,4*self.d.JOB_PAY)
        verdict=self.tale('poaching',x.id,judge.id,y.id,source=n,paid=fine)
        if fine:
            self._move_cash(x,judge,verdict,fine)
        self.feel(x.id,judge.id,'hatred',35,verdict)
        return verdict

    def fight(self,x,y,g,act,refs):
        if (act=='avenge' and g.c and g.c!=x.id and not y.beast and
            self.s[x.home].group in self.shrines and (x.order or x.values['justice']>=60)):
            report=x.known.get(g.c)
            if report and report[0]==y.id:
                judge=next((self.p[i] for i in self.targets(x.home) if i not in (x.id,y.id)
                      and self.p[i].order and self.adult(self.p[i])),None)
                if judge:
                    return self.trial(x,y,g,judge,report[1])
        return super().fight(x,y,g,act,refs)

    def trial(self,x,y,g,judge,news):
        e=self.log[news]
        n=self.tale('petition',x.id,y.id,judge.id,source=news)
        # Суд опирается на показания и письма. Слуха для приговора мало.
        proven=e.kind=='news' and (e.why in ('letter','witness') or bool(e.delta.get('mirror')))
        amount=min(y.money,8*self.d.JOB_PAY) if proven else 0
        verdict=self.tale('verdict',x.id,y.id,judge.id,source=n,paid=amount,proven=proven)
        if amount:
            self._move_cash(y,x,verdict,amount)
        self.begin(x,g,n)
        self.finish(x,g,verdict,lost=not proven)
        if proven:
            x.enemies.pop(y.id,None)
            self.feel(x.id,y.id,'hatred',-50,verdict)
        return verdict

    def die(self,y,n,killer=None):
        old=self.hexes.get(y.id)
        super().die(y,n,killer)
        if old and killer and killer.alive and not killer.beast:
            # Не превращаем проклятие в новый бросок на получение проклятия.
            self.hexes.pop(y.id,None)
            transfer=self.tale('curse_pass',killer.id,y.id,source=n,refs={old:'burden'})
            if killer.id not in self.hexes:
                self.hexes[killer.id]=self._mark(killer,'hex',y.id,transfer,curse='blood')
        if y.id in self.secrets:
            self.secrets.pop(y.id)
        for i in y.children:
            if i in self.unwed and self.p[i].alive:
                inherited=next((j for j in range(n+1,len(self.log)) if self.log[j].kind in ('inherit','crown')
                                and self.log[j].a==i and self.log[j].b==y.id),0)
                if inherited:
                    self.tale('recognized',i,y.id,source=self.unwed[i],refs={inherited:'held'})

    def murder_news(self,y,killer,n):
        if killer.beast:
            return super().murder_news(y,killer,n)
        loc=self.log[n].loc
        family=[i for i in self.kin(y) if i!=killer.id and self.t-self.p[i].born>=36]
        if not family:
            return
        witnesses=[self.p[i] for i in self.targets(loc) if i!=killer.id and i not in family and self.adult(self.p[i])]
        if killer.taboo=='truth':
            proof=self.tale('confess',killer.id,y.id,source=n)
            self.reveal(killer,y,n,family,killer,proof)
            return
        if (len(witnesses)<2 or killer.traits[2]<5 or self.fables.random()>=.40 or
                any(self.p[i].home==loc and self.present(i) for i in family)):
            return super().murder_news(y,killer,n)
        witness,alias=self.fables.sample(witnesses,2)
        mask=self.tale('alias',killer.id,alias.id,y.id,source=n)
        self.secrets[killer.id]=mask
        for i in family:
            self.send(Message(n,'rumor',loc,i,self.p[i].clan,alias.id,killer.id,suspect=(alias.id,killer.id)))
        if witness.taboo=='truth':
            proof=self.tale('testify',witness.id,killer.id,y.id,source=mask)
            self.reveal(killer,y,n,family,witness,proof)
            return
        price=5*self.d.JOB_PAY
        demand=self.tale('blackmail',witness.id,killer.id,y.id,source=mask,price=price)
        if killer.money>=price and killer.traits[2]<9:
            payment=self.tale('silence',killer.id,witness.id,y.id,source=demand,paid=price)
            self._move_cash(killer,witness,payment,price)
        else:
            proof=self.tale('expose',witness.id,killer.id,y.id,source=demand)
            self.reveal(killer,y,n,family,witness,proof)

    def reveal(self,killer,y,n,family,witness,proof):
        self.secrets.pop(killer.id,None)
        for i in family:
            msg=Message(n,'letter',self.log[n].loc,i,self.p[i].clan,killer.id,witness.id)
            start=len(self.log)
            self.send(msg,delay=10)
            self.log[start].refs[proof]='origin'
