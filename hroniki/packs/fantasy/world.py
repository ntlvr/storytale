"""Сезонный мир. Вход — зерно и пакет. Результат — состояние, журнал и
история целей. Поиск запускается снаружи и не участвует в принятии решений.
"""
from collections import deque
from functools import lru_cache
from .entities import Person, Site, Group
from engine.runtime import Simulation
from engine.model import because
from .decisions import Choices
from .conflict import Conflict


@lru_cache(None)
def record_handlers(world_class):
    """Сначала обрабатывает базовый слой, затем расширения в порядке возврата super().
    Обработчик может синхронно создать вложенное событие до следующего обработчика.
    """
    handlers = {}
    for layer in reversed(world_class.__mro__):
        for kind in vars(layer).get("record_kinds", ()):
            handlers.setdefault(kind, []).append(vars(layer)["after_record"])
    return {kind: tuple(callbacks) for kind, callbacks in handlers.items()}


class World(Choices,Conflict,Simulation):
    person_type = Person
    field_calendar = False
    daily_log = False  # Архив первой сезонной пробы

    def __init__(self,seed,data):
        self._handlers = record_handlers(type(self))
        super().__init__(seed,data)
        self.captives,self.active = {},{}
        self.births = 0
        self.items,self.beasts = {},[]
        self.init_map()
        self.init_people()

    def init_map(self):
        # Пять соседних мест образуют округ с центром и кольцевой дорогой.
        for i,food in enumerate(self.d.SUPPLY):
            self.s[i]=Site(i,food,3 if i in self.d.GATES else 0,self.d.GATES.get(i),i//5)
        for i in range(len(self.d.LANDS)):
            self.g[i]=Group(i,0,5*i,[j for j in range(len(self.d.LANDS)) if j!=i])
        for a,b in self.d.EDGES + [(5*i+j,5*i+(j+1)%5) for i in self.g for j in range(5)]:
            self.s[a].links.append(b)
            self.s[b].links.append(a)

    def add(self,site,age,female,parents=(),beast=''):
        r,d=self.r,self.d
        job=r.randrange(len(d.JOBS))
        if getattr(self,'muster_job',None) is not None:
            job=self.muster_job
        if hasattr(self,'entry_job') and not beast:
            job=self.entry_job(job,age,parents)
        traits=tuple(r.randrange(10) for _ in range(4))
        x=self.person_type(len(self.p)+1,self.t-4*age,site,job,traits,r.choice(list(d.QUIRKS)),
                 r.choice(d.DREAMS),r.choice(d.FEARS),female,r.randint(1,9),
                 list(d.JOBS[job][2:]),self.s[site].group,parents,beast=beast)
        x.purse=[[x.money,0]]
        self.p[x.id]=x
        if not beast:
            self.s[site].people[x.id]=1
        for a in parents:
            self.p[a].children.append(x.id)
        return x

    def init_people(self):
        # Семьи двух поколений. У детей минимум 17 лет разницы с родителями.
        for i in range(self.d.POP//4):
            loc=i%len(self.s)
            dad=self.add(loc,self.r.randint(39,58),False)
            mom=self.add(loc,self.r.randint(39,52),True)
            dad.spouse,mom.spouse=mom.id,dad.id
            for sex in [False,True]:
                self.add(loc,self.r.randint(10,22),sex,(dad.id,mom.id))
        for x in self.p.values():
            if self.r.random()<.48:
                y=self.p[self.r.choice(list(self.s[x.home].people))]
                if y.id!=x.id:
                    y.friends[x.id]=x.friends[y.id]=0
        for g in self.g.values():
            g.ruler=next(iter(self.s[g.seat].people))
            self.p[g.ruler].skills[3]+=4
        for item in self.d.ITEMS:
            x=self.p[self.r.randint(1,len(self.p))]
            self.give(item,x,0)
        for key in self.d.BEASTS:
            x=self.add(self.r.choice(list(self.s)),0,False,beast=key)
            x.skills=[13,7,5,2]
            x.receive(18-x.money)
            x.wake=self.r.randint(6,26)
            self.beasts.append(x.id)

    def record(self,k,a,b=0,c=0,*,why,refs=None,loc=None,many=(),**delta):
        """Единственное место создания события. До записи ещё доступны прежние
        владелец, правитель и родство. Ссылки не достраиваются при чтении."""
        if loc is None and refs:
            for j, role in refs.items():
                if role in ('blow','result','contest'):
                    loc = self.log[j].loc
                    break
        n = super().record(k,a,b,c,why=why,refs=refs,loc=loc,many=many,**delta)
        for callback in self._handlers.get(k, ()):
            callback(self, self.log[n])
        return n

    def path(self,x,dest):
        """Кратчайшая допустимая дорога. Третий элемент шага не нужен:
        в очередь кладём только длину и открывшие путь разрушения."""
        if 'wing' in x.goods:
            return 1,[x.goods['wing']]
        q=deque([(x.home,0,[])])
        seen={x.home}
        while q:
            a,steps,links=q.popleft()
            if a==dest:
                return steps,links
            for b in self.s[a].links:
                if b in seen:
                    continue
                gate=next((self.s[i] for i in (a,b) if self.s[i].gate in ((a,b),(b,a))),None)
                more=links
                if gate and (x.beast or x.clan!=gate.group):
                    if gate.wall:
                        continue
                    more=links+[gate.breach]
                seen.add(b)
                q.append((b,steps+1,more))
        return 99,[]

    def give(self,item,x,n):
        prev=self.items.get(item)
        if prev:
            self.p[prev].goods.pop(item)
        self.items[item]=x.id
        x.goods[item]=n

    def wakeup(self,x):
        if x.alive and not x.beast and self.t-x.born>=4*13:
            self.active[x.id]=1

    def aim(self,x,k,b,c,n,val):
        """Начало цели фиксируется при возникновении, не при успехе.
        Бережём и проигравшие конкуренцию намерения для проверки сита."""
        if x.beast or not x.alive or x.id==b or self.t-x.born<4*9:
            return
        g=self.begin_goal(x,k,b,c,n,val)
        if not g:
            return
        self.wakeup(x)
        return g

    def move(self,x,loc,n):
        if not x.beast:
            self.s[x.home].people.pop(x.id)
            self.s[loc].people[x.id]=1
        x.home,x.moved=loc,n

    def captive(self,x,y,n):
        y.prisoner,y.capture=x.id,n
        self.captives[y.id]=n
        if getattr(self,'stage',0)<38 or y.id not in self.stone:
            self.aim(y,'escape',x.id,0,n,85)
        self.notify_capture(x,y,n)
        self.active.pop(y.id,None)

    def notify_capture(self,x,y,n):
        for i in self.kin(y):
            self.aim(self.p[i],'save',x.id,y.id,n,66)

    def release(self,y,n):
        self.captives.pop(y.id,None)
        y.prisoner=y.capture=0
        y.freed=n
        self.wakeup(y)

    def murder_news(self,y,killer,n):
        # Присутствующие знают правду, прочая родня получает пересказ.
        # В 27% пересказов путают убийцу с кем-то из местных жителей.
        for i in self.kin(y):
            z=self.p[i]
            if i==killer.id or self.t-z.born<36:
                continue
            who,source=killer.id,n
            if z.home!=self.log[n].loc or self.r.random()<.55:
                others=[j for j in self.s[self.log[n].loc].people if j not in (i,killer.id,y.id)]
                if others and 'truth' not in z.goods and self.r.random()<.27:
                    who=self.r.choice(others)
                source=self.record('news',i,who,y.id,why='notice',
                    refs=because((n,'report'),(z.goods.get('truth'),'check')),true=killer.id,belief=who)
            z.known[y.id]=(who,source)
            z.enemies[who]=source
            z.learn(2,'loss',loss=True)
            # Враждебность возникает у всех. Для кровной мести нужна
            # сильная обида. Остальные продолжают заниматься своими делами.
            if z.traits[3]+z.traits[0]+3*(z.odd=='feud')>=13 and z.odd!='mercy':
                self.aim(z,'avenge',who,y.id,source,37+5*z.traits[3])

    def die(self,y,n,killer=None):
        """Смерть сразу освобождает место, создаёт наследников и претензии.
        Происхождение наследства остаётся доступным и спустя поколения."""
        y.alive,y.death=False,n
        self.active.pop(y.id,None)
        self.captives.pop(y.id,None)
        self.s[y.home].people.pop(y.id,None)
        if y.spouse:
            self.p[y.spouse].spouse=0
        if killer and not y.beast:
            self.murder_news(y,killer,n)
        for i,cap in list(self.captives.items()):
            z=self.p[i]
            if z.prisoner==y.id:
                m=self.record('free',i,y.id,why='vacant',refs=because((n,'dead'),(cap,'cell')),free=i)
                self.release(z,m)
        kin=self.kin(y)
        heirs=[i for i in y.children if self.p[i].alive]
        if getattr(self,'stage',0)>=37:
            heirs,kin=self.heirs37(heirs),self.heirs37(kin)
        heir=next(iter(heirs or kin),0)
        self.leave_plots(y,heir,n)
        if heir and y.money>0:
            m=self.record('inherit',heir,y.id,why='estate',refs={n:'dead'},coins=y.money)
            self.p[heir].receive(y.money,m)
            y.spend(y.money)
        for item,old in list(y.goods.items()):
            if hasattr(self,'inherit_token'):
                self.inherit_token(y,n,item,old,killer)
                continue
            dest=(killer.id if killer and (item=='curse' or not heir or self.r.random()<.55)
                  else heir or (killer.id if killer else self.g[y.clan].ruler))
            if not dest or not self.p[dest].alive:
                dest=next(i for i in self.p if self.p[i].alive)
            m=self.record('pass',dest,y.id,why='estate',refs=because((n,'dead'),(old,'held')),item=item)
            self.give(item,self.p[dest],m)
        for group in self.g.values():
            if group.ruler==y.id:
                self.succeed(group,y,n,heirs)
        # Дети получают сведения о незавершённых делах, но свободны их игнорировать.
        for a in y.goals:
            if a.first and not a.end and not a.cancelled and a.key in ('avenge','save','hunt','recover') and self.p[a.b].alive:
                for i in heirs[:2]:
                    child=self.p[i]
                    if i in (a.b,a.c) or self.t-child.born<40 or a.c==y.id:
                        continue
                    self.notify_legacy(child,y,a,n)

    def notify_legacy(self,child,y,a,n):
        m=self.record('legacy',child.id,y.id,a.b,why=a.key,refs=because((n,'dead'),(a.first,'task')),
                      subject=a.c,parent_goal=a.start)
        self.aim(child,a.key,a.b,a.c,m,45+child.traits[1]*4)

    def succeed(self,group,y,n,heirs):
        ids=[i for i in heirs if not self.p[i].prisoner and not self.p[i].beast]
        if not ids:
            ids=[i for i,x in self.p.items() if x.alive and x.clan==group.id and not x.beast
                 and not x.prisoner and self.t-x.born>=64]
            ids.sort(key=lambda i:-self.p[i].skills[3])
        if not ids:
            group.ruler=0
            return
        z=self.p[ids[0]]
        m=self.seat(group,z,y,n,'inheritance')
        for i in ids[1:4]:
            self.aim(self.p[i],'claim',z.id,0,m,42+self.p[i].traits[2]*4)

    def seat(self,group,x,y,n,why):
        m=self.record('crown',x.id,y.id,why=why,refs=because((n,'vacant'),(group.office,'title')),
                      realm=group.id,office=x.id,loc=group.seat)
        group.ruler,group.office=x.id,m
        x.service=x.oath=0
        x.reign=m
        x.skills[3]+=1
        x.learn(3,'office',True)
        for i in self.s[group.seat].people:
            self.wakeup(self.p[i])
        return m

    def prevent_plague(self,x,plague):
        """Дополнительная защита пакета после проверки личного амулета."""
        return False

    def collect(self,g):
        g.treasury+=sum(min(len(s.people),s.crop) for s in self.s.values() if s.group==g.id)//15

    def present(self,i):
        return True

    def announce(self,group,other,n):
        if self.log[n].kind=='war':
            for x in self.p.values():
                if x.alive and x.clan in (other.id,group.id) and (x.service or self.r.random()<.13):
                    self.wakeup(x)

    def leave_plots(self,y,heir,n):
        if heir and y.estate:
            self.p[heir].estate=y.estate
            y.estate=0

    def household_income(self,x,age):
        if x.estate:
            x.receive(getattr(self.d,'RENT',1))
        if x.service and x.service==self.g[x.clan].ruler and self.g[x.clan].treasury>0:
            wage=min(self.g[x.clan].treasury,getattr(self.d,'SERVICE_PAY',1))
            self.g[x.clan].treasury-=wage
            x.receive(wage)
        if self.present(x.id) and not x.prisoner and age>=15 and not x.food and self.r.random()<.25:
            x.receive(1)

    def year(self):
        r=self.r
        for s in self.s.values():
            # Урожай колеблется вокруг местной нормы. Сильный провал — раз
            # примерно в 16 лет в каждом месте, эпидемия — раз в 50 лет.
            residents=list(s.people)
            ids=[i for i in residents if self.present(i)]
            s.crop=round(s.food*r.uniform(.78,1.35)*(.45 if r.random()<.0625 else 1))
            s.famine=0
            if hasattr(self,'settle_harvest'):
                self.settle_harvest(s,ids)
            elif len(ids)>s.crop and ids:
                hungry=r.sample(ids,min(len(ids)-s.crop,6))
                s.famine=self.record('hunger',0,loc=s.id,many=hungry,why='crop',short=len(ids)-s.crop)
                for i in hungry:
                    z=self.p[i]
                    if 'bread' not in z.goods:
                        z.spend(min(z.money,2))
                        z.food=s.famine
                        self.wakeup(z)
            plague=0
            if ids and r.random()<.02 and not (hasattr(self,'plague_guard') and self.plague_guard(s,ids)):
                plague=self.record('plague',0,loc=s.id,many=ids,why='illness',sick=len(ids))
            for i in residents:
                x=self.p[i]
                age=self.age_years(x) if hasattr(self,'age_years') else (self.t-x.born)//4
                if 'gold' in x.goods:
                    x.receive(2*getattr(self.d,'JOB_PAY',1),x.goods['gold'])
                if x.service and not self.p[x.service].alive:
                    x.service=x.oath=0
                self.household_income(x,age)
                # После 55 лет смертность растёт на 0,7 п.п. в год.
                reason=('plague' if plague and self.present(i) and 'ward' not in x.goods and r.random()<.18 else
                        'hunger' if x.food==s.famine and s.famine and not x.money and
                                    not hasattr(self,'settle_harvest') and r.random()<.04 else
                        'age' if r.random()<max(0,age-55)*.007 else '')
                if reason=='plague' and 'life' not in x.goods and self.prevent_plague(x,plague):
                    continue
                if reason=='age' and x.id in getattr(self,'undying',{}):
                    continue
                if reason and 'life' not in x.goods and hasattr(self,'remembered') and self.remembered(x,reason=reason):
                    continue
                if reason and 'life' not in x.goods:
                    refs=because((plague if reason=='plague' else s.famine if reason=='hunger' else 0,'affliction'))
                    n=self.record('natural',i,why=reason,refs=refs,dead=i)
                    self.die(x,n)
                    continue
                if (x.female and 17<=age<=41 and x.spouse and not x.prisoner and not self.p[x.spouse].prisoner
                        and self.present(i) and self.present(x.spouse) and not self.p[x.spouse].female):
                    # Мягкая обратная связь численности, без подмены вымерших людей.
                    pop=sum(len(p.people) for p in self.s.values())
                    if (r.random()<min(.33,.10*(self.d.POP/max(1,pop))**3)
                            and not (getattr(self,'stage',0)>=37 and self.barren37(x,self.p[x.spouse]))):
                        child=self.add(s.id,0,r.random()<.5,(x.id,x.spouse))
                        self.births+=1
                        self.record('born',i,x.spouse,child.id,why='family',child=child.id)
                if (not x.spouse and 17<=age<44 and (getattr(self,'stage',0)<38 or i not in self.stone)
                        and r.random()<.19 and not any(g.key=='family' and not (g.end or g.cancelled)
                                                      for g in x.goals)):
                    m=self.record('wish',i,why='family',goal='family')
                    self.aim(x,'family',0,0,m,55)
                if age==15 or (age>=15 and r.random()<.115):
                    self.wakeup(x)
                if x.food!=s.famine:
                    x.food=0
        for g in self.g.values():
            if not g.ruler:
                continue
            self.collect(g)
            if not self.field_calendar:
                self.war_council(g)

    def war_terms(self,g,other):
        land=max(self.s.values(),key=lambda s:s.food).id if g.id>=3 else other.seat
        return dict(loc=land)

    def war_council(self,g):
        if not g.ruler:
            return
        if g.war and self.t-self.log[g.war].t>=self.log[g.war].delta['term']:
            m=self.record('peace',g.ruler,self.g[g.enemy].ruler,why='truce',refs={g.war:'war'},realm=g.id)
            self.announce(g,self.g[g.enemy],m)
            g.enemy=g.war=0
        # Два последних объединения соперничают между собой. Остальные
        # чаще выбирают богатого соседа. На поход нужны деньги.
        if not g.war and g.treasury>=6 and self.r.random()<.18:
            rival=(7-g.id if g.id in (3,4) else max(g.rivals,key=lambda j:self.g[j].treasury))
            other=self.g[rival]
            if not other.ruler or other.war or other.ruler==g.ruler:
                return
            terms=self.war_terms(g,other)
            if terms is None:
                return
            g.treasury-=6
            m=self.record('war',g.ruler,other.ruler,why='land',
                          refs=because((g.office,'title'),(other.office,'title')),
                          term=self.r.randint(5,21),realm=g.id,**terms)
            g.war=other.war=m
            g.enemy,other.enemy=rival,g.id
            self.announce(g,other,m)

    def run(self):
        for self.t in range(self.d.YEARS*4):
            if self.t%4==0:
                self.year()
            for i in list(self.captives):
                if self.r.random()<.14:
                    self.wakeup(self.p[i])
            for i in self.beasts:
                x=self.p[i]
                if x.alive and self.t>=x.wake:
                    self.ravage(x)
            # Очередь фиксирована на сезон. Смерть и новые намерения действуют
            # немедленно, а свой следующий ход разбуженный получит со следующей очередью.
            todo=list(self.active)
            self.r.shuffle(todo)
            self.active={}
            for i in todo:
                x=self.p[i]
                if not x.alive:
                    continue
                if self.t<x.blocked:
                    self.wakeup(x)
                else:
                    self.decide(x)
        return self
