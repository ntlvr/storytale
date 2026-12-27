"""Мир 43, четвёртая часть: разные вещи, 21 свойство для села, разные ответы.

Зачем модуль. PV 2026-12-26: «А почему сундук везде встречается? Он захардкожен
что ли? Почему только конкретно сундук и холод?» Проверка показала, что да:
  - в каждом мире лежали одни и те же восемь реликвий с одними и теми же
    свойствами, и селу вредила ровно одна из них (клеймо: холод и гниль);
  - из 21 свойства на село действовали шесть (place42.CLIMATE);
  - испуганный мог только забрать вещь, а забрав — только спрятать.
Здесь исправлены все три места.

1. ВЕЩИ. aura меняет реликвиям второе свойство, а клейму — оба. Кроме них в
   мире есть диковины (kind='wonder'): семь старых к началу века и новые по ходу
   дела — из добычи, из рук мастера, с места убийства, от дьявола, из земли.
   У вещи есть сила 1..3 (might43): слабый жар греет, сильный жжёт поля.
2. СЕЛО. PLACE говорит, что каждое свойство делает с урожаем и жизнью при
   каждой силе, deeds43 — что оно делает с людьми. Готовых сюжетов нет: люди
   дальше отвечают прежними правилами (переезд, сход, кража, просьба, поход).
3. ОТВЕТЫ. ways_out перечисляет, что человек может сделать с вредной вещью.
   Выбор зависит от характера, ума, ремесла и отношений.

Цикл данных: life_month → 30-й день сезона radiate → state42 (место,
свойство) → living/grief/settle_harvest (place42), store (palace43).
Раз в год: 150-й день again43 (хозяин понял), 180-й uneasy43 (соседи поняли),
210-й births43 (мастер, находка, выкопанное).
Повторы считает base/repeats.py: ни одно свойство и ни один ответ не должны
забирать больше примерно четверти.

Случайность: всё через guess41 (контрольная сумма), общие генераторы не тратятся.
"""
from ..people.skills import skilled
from collections import Counter, defaultdict
from engine.model import because
from engine.runtime import YEAR, SEASON
from .properties import P, NATIVE, DRAW
from ..data.arts import MAKES as METHODS, designs

MAKES={trade:" ".join(designs(trade)) for trade in METHODS}
from ..places.place import THROUGH

# Свойство -> для силы 1, 2, 3: (множитель урожая за сезон, прибавка к жизни).
# Множитель перемножается четыре раза в год: .9 за сезон — это .66 за год.
# Прибавка ниже нуля дольше девяти месяцев (place42.FELT) — повод для схода.
PLACE = dict(
    cold=((.98,1),(.87,-3),(.78,-5)),     # слабый только бережёт запас
    warm=((1.03,2),(.93,-2),(.8,-5)),     # греет → сушит → засуха и пожары
    light=((1.02,1),(1,-1),(.92,-4)),     # видно вора → ночи нет совсем
    noise=((1,0),(.96,-3),(.9,-5)),       # не дают спать
    sleep=((1,2),(.92,-2),(.8,-4)),       # покой → поле не пахано
    poison=((1,0),(.98,-3),(.92,-5)),
    force=((1.04,1),(1.04,-1),(1.02,-4)), # пашут за двоих, дерутся тоже
    flight=((1,1),(.98,-1),(.92,-4)),     # ветер уносит семена и людей
    blood=((1,0),(1,-3),(.97,-5)),
    gold=((1,2),(1,1),(.96,-2)),
    mirror=((1,1),(1,-1),(.97,-3)),
    lure=((1,1),(1,1),(.96,-2)),
    fear=((1,-1),(1,-4),(.96,-6)),
    veil=((1,1),(.98,-1),(.95,-4)),       # село не найти: ни сборщику, ни обозу
    truth=((1,1),(1,-2),(1,-4)),          # воров видно, но видно и всё остальное
    forget=((.98,-1),(.91,-2),(.84,-4)),
    ward=((1,2),(1,1),(.95,-3)),          # никто не войдёт и не ударит → заперты
    heal=((1,2),(1,3),(1,3)),             # лечит людей, урожай не умножает
    nourish=((1,1),(1,2),(1,2)),          # еда сразу на столе, не в поле
    rot=((1.02,-1),(.9,-3),(.8,-5)),      # слабая гниль — навоз
    sharp=((1.03,1),(1.01,-2),(.97,-4)),
    sticky=((1,0),(.96,-2),(.9,-4)))
# Что проходит сквозь доски сундука. К списку place42 добавлено то, что слышно
# и чем дышат. Остальное (свет, блеск, зеркало, сила…) крышка держит честно.
THROUGH43 = THROUGH|{'noise','poison','sleep','blood'}
# Как выглядит диковина. Нужно только читателю, на правила не влияет.
FORMS = dict(cold='ведро гребень подкова',warm='уголёк котёл рукавица',light='фонарь свеча бусина',
    noise='колокол трещотка барабан',sleep='подушка колыбель гребень',poison='кубок шпилька склянка',
    force='пояс молот перчатка',flight='сапоги перо зонт',blood='клык нож платок',gold='монета петух напёрсток',
    mirror='зеркало блюдо пряжка',lure='дудка кукла ожерелье',fear='маска пугало рог',veil='плащ шапка туман в бутылке',
    truth='весы книга очки',forget='чаша песочные часы ластик',ward='замок оберег порог',heal='мазь пластырь бинт',nourish='скатерть котелок хлебница',
    rot='сундучок яблоко веник',sharp='серп игла ножницы',sticky='клубок смола паутинка')
FORMS['veil']='плащ шапка вуаль'
FORMS['forget']='чаша часы флейта'
OLD = 7          # диковин к началу века
FREE = {'warn','leave','bear','evict','copy'}   # ответы, для которых чужую вещь брать не надо
BREAKABLE = ('portion','grain','organ','price','item','wonder')
LOOSE = ('item','wonder')           # можно закопать, подарить, подкинуть и увезти


class Things43:
    through=THROUGH43

    def __init__(self,*a,**kw):
        self.might43={}               # вещь -> сила 1..3
        self.buried43={}              # вещь -> место, где закопана
        self.copied=Counter()       # вещь -> сколько копий с неё заказали
        self.surplus_day={}         # село -> когда в нём последний раз пропал излишек
        self.nosy={}                # (житель, вещь) -> уже решал, что с ней делать
        super().__init__(*a,**kw)
        folk=[x for x in self.p.values() if x.alive and not x.beast and self.adult(x)]
        deck=sorted(P,key=lambda k:self.guess41(0,'deck',k))
        for i in range(OLD):
            # Из перемешанной колоды берём по два: в одном мире свойства не
            # повторяются, а в разных мирах набор разный.
            x=min(folk,key=lambda x:self.guess41(x.id,'heirloom',i))
            props=deck[2*i:2*i+2] if self.guess41(0,'pair',i)<.6 else deck[2*i:2*i+1]
            self.wonder43(x,props,'old',0)

    # ---------- 1. Вещи ----------
    def aura(self,key):
        """Свойства реликвии key из каталога fantasy.ITEMS (зовёт matter)."""
        return self.d.ITEMS[key][2]

    def power43(self,t):
        """Сила вещи 1..3. Слабых половина, средних треть, сильных шестая
        часть. Чары на человеке всегда средние, пересаженный орган слабый."""
        if t.origin not in self.might43:
            q=self.guess41(0,'might',t.origin)
            if t.kind=='item':
                self.might43[t.origin]=self.d.ITEMS[t.key][3]
                return self.might43[t.origin]
            self.might43[t.origin]=(2 if t.kind=='hex' else 1 if t.kind=='graft'
                                    else 1 if q<.45 else 2 if q<.8 else 3)
        return self.might43[t.origin]

    def wonder43(self,x,props,why,source,b=0):
        """Создать диковину у x. why: old, trophy, craft, grudge, pact, find, order.
        source — событие, из-за которого она появилась. Выход: Thing."""
        props=tuple(dict.fromkeys(props))
        # Съедобная диковина узнаваема и при втором свойстве.
        forms=FORMS['nourish' if 'nourish' in props else props[0]].split()
        form=forms[int(self.guess41(x.id,'form',len(self.log))*len(forms))]
        n=self.record('wonder43',x.id,b,why=why,loc=x.home,refs=because((source,'origin')),form=form,props=list(props))
        t=self.register(x,n,'wonder',form,props)
        self.log[n].delta['might']=self.power43(t)
        return t

    record_kinds={'kill','pact','ruin_leave'}

    def after_record(self,e):
        if e.kind=='kill':
            x,y=self.p.get(e.a),self.p.get(e.b)
            if not x or not y or x.beast or not x.alive or x is y:
                return
            if y.beast and self.guess41(x.id,'trophy',e.id)<.12 and NATIVE.get(y.beast):
                # Что было силой чудовища, осталось в его клыке или чешуе.
                own=NATIVE[y.beast]
                self.fresh.append((x.id,(own[int(self.guess41(0,'part',e.id)*len(own))],),'trophy',e.id,y.id))
            elif not y.beast and e.why!='campaign' and self.guess41(x.id,'grudge',e.id)<.12:
                # Вещь, при которой убили, помнит убийство.
                bad=[k for k in P if PLACE[k][1][1]<0]
                self.fresh.append((x.id,(bad[int(self.guess41(0,'grudge',e.id)*len(bad))],),'grudge',e.id,y.id))
        elif e.kind=='pact' and self.devil and self.guess41(e.a,'gift',e.id)<.12:
            # Подарок дьявола: одно свойство к добру, другое к худу.
            keys=sorted(P,key=lambda k:self.guess41(e.a,'gift/'+k,e.id))
            good=next(k for k in keys if PLACE[k][0][1]>0)
            bad=next(k for k in keys if PLACE[k][1][1]<0 and k!=good)
            self.fresh.append((e.a,(good,bad),'pact',e.id,self.devil.id))

    @property
    def fresh(self):
        """Очередь рождений: создавать вещь посреди чужого события нельзя,
        оно ещё не дописано. Разбирается в начале месяца (life_month)."""
        return self.__dict__.setdefault('_fresh43',[])

    def births43(self):
        """Раз в год (210-й день): находки и раскопки."""
        year=self.day//YEAR
        # Ремесло теперь требует сырья и заказчика на ярмарке. Случайно
        # родить ту же вещь бесплатно во время этой проверки уже нельзя.
        for s in self.s.values():
            folk=self.adults42(s.id)
            if folk and self.guess41(s.id,'find',year)<.0025:
                # Земля помнит прежние века: пахарь или путник натыкается на вещь.
                keys=sorted(P,key=lambda k:self.guess41(s.id,'find/'+k,year))
                self.wonder43(min(folk,key=lambda x:self.guess41(x.id,'finder',year)),keys[:1+(self.guess41(s.id,'two',year)<.4)],'find',0)
        for key,loc in list(self.buried43.items()):
            t=self.things40[key]
            folk=[y for y in self.adults42(loc) if y.id!=t.owner]
            if t.spent:
                del self.buried43[key]
            elif folk and self.guess41(key,'dug',year)<.04:
                # Четыре шанса из ста в год: закопанное лежит в среднем лет 25.
                y=min(folk,key=lambda x:self.guess41(x.id,'digger',year))
                del self.buried43[key]
                old=t.owner
                n=self.record('dug_up',y.id,old,why='dug',loc=loc,refs={t.last:'custody'},carrier=key,previous=old,owner=y.id)
                if t.kind=='item':
                    self.give(t.key,y,n)
                else:
                    self.handoff(t,y,n)

    def usable(self,t):
        return t.origin not in self.buried43 and super().usable(t)

    def handoff(self,t,z,n):
        self.buried43.pop(t.origin,None)      # клад нашли наследники
        super().handoff(t,z,n)

    def die(self,y,n,killer=None):
        """Диковина умершего: убийце-человеку, иначе родне, иначе соседу.
        Закопанная остаётся в земле, о ней никто не знает."""
        super().die(y,n,killer)
        if y.beast:
            return
        loc=self.log[n].loc
        for t in list(self.held.get(y.id,{}).values()):
            if t.kind!='wonder' or t.spent or t.origin in self.buried43:
                continue
            if t.kind=='wonder' and killer and not killer.beast and killer.alive and killer.traits[2]>=5:
                heir=killer
            else:
                heir=next((self.p[j] for j in self.kin(y) if j!=y.id and self.p[j].alive and not self.p[j].beast
                           and self.adult(self.p[j])),None)
            how='inherit'
            if not heir:
                near=[x for x in self.adults42(loc) if x is not y]
                heir=min(near,key=lambda x:self.guess41(x.id,'heir',t.origin),default=None)
            if not heir or not self.change40(t,y,heir,how,n):
                self.spend40(t,n)

    def strength(self,x):
        """Диковина в руках помогает в драке: сила и остриё по 2 за ступень
        (реликвия силы даёт 6, conflict.strength), яд, страх и огонь по 1.
        Холод, гниль и липкое мешают самому хозяину.
        Действует любая такая вещь: смотрим на свойство, а не на имя."""
        return (super().strength(x)+max(2*self.bears(x,'force','sharp'),self.bears(x,'poison','fear','warm'))
                -self.bears(x,'cold','rot','sticky'))

    def bears(self,x,*keys):
        """Общий вопрос «есть ли у x вещь с таким свойством» — по свойству, а
        не по имени. Выход: сила лучшей диковины 1..3 или 0. Спрятанная,
        закопанная и потраченная не считаются. Нужда словами — means.thing_for."""
        return max((self.power43(t) for t in self.held.get(x.id,{}).values()
                    if t.kind in LOOSE and not t.hidden and self.usable(t) and set(keys)&set(t.props)),default=0)

    # ---------- 2. Село ----------
    def climate42(self,k,loc):
        """Действие свойства k в селе loc при силе той вещи, что его даёт."""
        key=self.state42.get((loc,k),(0,0,0))[2]
        t=self.things40.get(key)
        return PLACE[k][self.power43(t)-1 if t else 1]

    def source43(self,t,k):
        """Кто приносит свойство k в село или None. Смотрит на вид вещи: оружие
        и припасы действуют только на владельца; одного мёртвого работника
        село терпит, страх начинается с пяти."""
        if t.kind=='body':
            if k!='fear' or sum(self.risen[j].owner==t.owner for j in self.risen)<5:
                return None
        elif t.kind not in ('item','wonder','hex','graft'):
            return None
        return self.open42(t,k in self.through)

    def radiate(self):
        """Раз в сезон. Заменяет place42.radiate: там было шесть свойств.
        Две вещи с одним свойством не складываются, действует сильная."""
        best={}
        for t in list(self.things40.values()):
            if t.spent or t.origin in self.buried43:
                continue
            for k in t.props:
                if k in self.without40:
                    continue
                x=self.source43(t,k)
                if x:
                    rank=self.power43(t),-t.origin
                    if (x.home,k) not in best or rank>best[x.home,k][0]:
                        best[x.home,k]=rank,t,x
        for (loc,k),(_,t,x) in best.items():
            n,until,old=self.state42.get((loc,k),(0,0,0))
            if until<=self.day or old!=t.origin:
                n=self.record('place_state',x.id,why=k,loc=loc,refs={t.last:'custody'},carrier=t.origin,might=self.power43(t))
            self.state42[loc,k]=n,self.day+SEASON+1,t.origin
            self.news42[loc][k]=n
            factor=PLACE[k][self.power43(t)-1][0]
            if factor!=1:
                self.spoilt[loc].append((factor,n))
            self.deeds43(x,loc,k,n,self.power43(t))

    def deeds43(self,x,loc,k,n,m):
        """Что свойство делает с людьми села за сезон. x — владелец, n —
        событие состояния, m — сила. Польза и вред стоят рядом: защита не
        пускает зверя, но и не выпускает, туман прячет и от вора, и вора."""
        folk=self.adults42(loc)
        pick=sorted(folk,key=lambda y:self.roll(y.id,'deed/'+k))
        some=pick[:max(1,len(pick)*m//8)] if pick else []
        def lay(state,who):
            """Наложить на жителей обычное состояние effects40 на сезон."""
            for y in who:
                if not self.active40(y.id,state):
                    self.status40[y.id,state]=self.day+SEASON,n
                    self.affected40.add(y.id)
        # Кто ещё не оправился, дома сидит: одного и того же не ранят подряд.
        whole=[y for y in pick if not y.hurt or self.day-self.log[y.hurt].day>3*YEAR]
        def harm(y,why,b=0):
            y.hurt=self.record('place_harm',y.id,b,why=why,loc=loc,refs={n:'state'},injured=y.id)
        luck=self.guess41(loc,'deed/'+k,self.day//SEASON)
        if k=='cold':
            self.chilled[loc]=n                      # запас портится вдвое меньше
            if m>1:
                self.frozen[loc]=self.day+SEASON   # дорога дольше (effects40.days)
        elif k=='warm':
            self.frozen.pop(loc,None)
            if m>1 and luck<.08*m and self.stores[loc]>1:
                self.blaze43(loc,n)
        elif k in ('light','noise'):
            self.expose(x,x,k,n,'place')           # зверь пугается, вор на виду
        elif k=='sleep' and m>1:
            who=[y for y in some if y is not x]
            for y in who:
                self.status40[y.id,'sleep']=self.day+SEASON,n
                self.affected40.add(y.id)
                self.work_stops.add(y.id)
            if who and m>2:
                self.record('place_sleep',who[0].id,why='sleep',loc=loc,refs={n:'state'},many=[y.id for y in who])
        elif k=='poison' and m>1 and whole and luck<.3*m:
            harm(whole[0],'poison')
        elif k=='sharp' and m>1 and whole and luck<.2*m:
            harm(whole[0],'sharp')
        elif k=='force' and m>1:
            pair=next(((a,self.p[j]) for a in whole for j in a.enemies if j in self.p and self.p[j] in whole),None)
            if pair and luck<.4*m:
                a,b=sorted(pair,key=lambda y:-self.strength(y))
                harm(b,'force',a.id)
        elif k=='flight' and m>1 and luck<.12*m:
            y=next((y for y in pick if y is not x and self.free43(y) and not y.service and not self.ruler(y.id)),None)
            road=sorted({b for a in self.s[loc].links for b in self.s[a].links if self.s[b].people}-{loc})
            if y and road:
                # Унесло дальше соседнего села, домой пешком не вернёшься.
                dest=road[int(self.guess41(y.id,'wind',self.day)*len(road))]
                self.left[loc].append((self.day,dest,self.relocate(y,dest,'flight',n)))
        elif k=='forget':
            self.fade42(x,loc,n)
        elif k in ('ward','mirror'):
            lay(k,folk if k=='ward' else some)       # один удар по каждому отскочит
        elif k=='veil':
            lay('veil',folk if m>1 else some)        # суд не увидит виновного
        elif k=='sticky':
            lay('sticky',some)
        elif k=='nourish':
            # Радиус раздачи — одна порция на ступень силы (как единица
            # годовой потребности в harvest). Сперва кормим беднейших,
            # в том числе детей. Порча на получателе останавливает еду.
            t=self.things40[self.log[n].delta['carrier']]
            if t.ready>self.day:
                return
            queue=sorted((self.p[i] for i in self.targets(loc) if self.p[i].food
                          and self.local(self.p[i],loc) and i not in self.stone),
                         key=lambda z:(z.money,z.id))
            for y in queue[:m]:
                self.apply(x,y,k,n,'place',t)
            # Недоеденные припасы портятся рядом с запасом села.
            # Одна лишняя порция ещё помещается на столе. За каждую
            # следующую теряется не более одной меры, холод сберегает её.
            excess=m-len(queue)-1
            # Портится раз в год. Когда терялось каждый сезон, восемь миров
            # лишились 2737 мер, а роздано с общего стола было 519 порций:
            # вещь, которая кормит, забирала у села впятеро больше.
            if (excess>0 and loc not in self.chilled and self.stores[loc]
                    and self.day-self.surplus_day.get(loc,-YEAR)>=YEAR):
                self.surplus_day[loc]=self.day
                loss=min(excess,self.stores[loc])
                self.stores[loc]-=loss
                self.record('food_spoiled',x.id,why=k,loc=loc,refs={n:'state'},lost=loss)
            if queue:
                t.ready=self.day+SEASON
        elif k=='heal':
            for y in folk:
                y.hurt=0
        elif k=='truth':
            self.reveal43(x,loc,n)

    def blaze43(self,loc,n):
        """Сушь и искра: сгорает треть местного запаса. Во дворце горит амбар."""
        lost=max(1,self.stores[loc]//3)
        self.stores[loc]-=lost
        m=self.record('blaze43',0,why='warm',loc=loc,refs={n:'state'},lost=lost)
        self.news42[loc]['blaze']=m
        g=self.g[self.s[loc].group]
        if g.seat==loc and (part:=self.barn[g.id]//3):
            k=self.record('barn_fire',g.ruler,self.log[n].a,why='heat',loc=loc,refs={m:'fire'},realm=g.id,lost=part,
                          stock=self.barn[g.id]-part)
            self.lose43(g,'fire',part,k,self.log[n].a)

    def reveal43(self,x,loc,n):
        """При правде спрятанное видно. Обворованный узнаёт, у кого его вещь."""
        for y in self.adults42(loc):
            for t in list(self.held.get(y.id,{}).values()):
                if not t.hidden or t.kind not in ('item','wonder','gear') or not self.usable(t):
                    continue
                t.hidden=False
                took=next((self.log[q] for q in reversed(self.takes.get(t.origin,())) if self.log[q].delta['owner']==y.id),None)
                victim=took.delta['previous'] if took and took.why in ('steal','seize') else 0
                t.last=self.record('revealed',y.id,victim,why='truth',loc=loc,refs=because((t.last,'custody'),(n,'state')),carrier=t.origin)
                if victim and self.p[victim].alive and self.p[victim] is not y:
                    self.p[victim].enemies[y.id]=t.last
                    self.want40(self.p[victim],'revenge',y.id,t.last,t)
                return

    def exodus(self,loc):
        """Сколько уехавших за три года — уже беда. В Мире 42 хватало четырёх,
        и это был повод каждого третьего схода. Теперь четверть села."""
        return max(6,len(self.s[loc].people)//4)

    def moves(self,s):
        """За сильный оберег не войти и не выйти."""
        if self.shut(s.id):
            return
        super().moves(s)

    def shut(self,loc):
        n,until,key=self.state42.get((loc,'ward'),(0,0,0))
        return until>self.day and key in self.things40 and self.power43(self.things40[key])==3

    def after_crop(self,s):
        """Сборщик десятины не найдёт село в тумане и не войдёт за оберег."""
        fog=self.state42.get((s.id,'veil'),(0,0,0))
        if s.id!=self.g[s.group].seat and (self.shut(s.id) or fog[1]>self.day and self.climate42('veil',s.id)[1]<0):
            return
        super().after_crop(s)

    def watchful(self,x,h):
        """При свете, шуме и правде вора видно; липкое держит его за руку."""
        return super().watchful(x,h) or any(self.state42.get((h.home,k),(0,0,0))[1]>self.day
                                             for k in ('light','noise','truth','sticky')) and not self.active40(x.id,'veil')

    # ---------- 3. Ответы ----------
    def knows_chest(self,x,t):
        """Удержит ли сундук эту вещь, по мнению x. Кто знает правду —
        отвечает верно, кто нет — верит в крышку (ум 1 — знает 32%, 10 — 95%)."""
        leaks=[k for k in t.props if k in self.through and PLACE[k][self.power43(t)-1][1]<0]
        return not leaks or self.guess41(x.id,'chest',leaks[0])>=.25+.07*x.intellect

    def mage43(self,x):
        """Чародей здесь или в соседнем селе, которому можно отдать вещь."""
        return next((y for loc in (x.home,*self.s[x.home].links) for y in self.adults42(loc)
                     if y is not x and y.career.trade=='magic' and y.id not in x.enemies),None)

    def breaks(self,x,t):
        """По силам ли x сломать вещь. Слабую сломает любой, сильную (сила 2–3)
        только мастер камня, металла или чар: 25 мастерства на единицу
        силы. Поэтому реликвии живут долго и переходят из рук в руки."""
        might=self.power43(t)
        return t.kind in BREAKABLE and (might==1 or skilled(x,'unmake') and x.career.rank>=25*might)

    def ways_out(self,x,t):
        """Что x сделал бы с вредной вещью в руках: строки (ответ, вес).
        Характер даёт 0..3, случай 0..4 — поэтому одинаковые люди в разных
        историях поступают по-разному, но трус храбрецом не становится."""
        brave,loyal,greedy,cruel=x.traits
        wits=x.intellect
        chance=lambda what:4*self.guess41(x.id,what,t.origin)
        if self.breaks(x,t):
            yield 'destroy',1.5+brave/3+chance('destroy')
        if t.kind not in LOOSE:
            if t.kind=='gear' and self.knows_chest(x,t):
                yield 'hide',3+chance('hide')
            return
        if self.knows_chest(x,t):
            yield 'hide',2+(9-brave)/4+chance('hide')
        yield 'bury',1.5+(9-brave)/6+loyal/6+chance('bury')
        if not self.travel41(x) or x.id in self.current:
            return
        yield 'peddle',1+greedy/2.5+chance('peddle')
        foe=self.foe43(x)
        if foe:
            yield 'plant',1.5+cruel/3+chance('plant')
        king=self.p.get(self.g[self.s[x.home].group].ruler)
        if king and king is not x and not king.beast and x.id not in king.enemies and king.id not in x.enemies:
            yield 'crown',1.5+loyal/3+chance('crown')
        if self.mage43(x):
            yield 'mage',1.5+wits/3.5+chance('mage')
        if skilled(x,'tame') and x.career.rank>=40 and wits>=5 and self.power43(t)>1:
            yield 'tame',2+wits/3+chance('tame')

    def foe43(self,x):
        """Живой враг-человек, до чьего дома можно дойти."""
        return next((self.p[j] for j in x.enemies if j in self.p and self.p[j].alive and not self.p[j].beast
                     and self.adult(self.p[j]) and self.local(self.p[j],self.p[j].home)),None)

    def plans(self,x,goal,z,e,t):
        """Повод «вредная вещь у соседа» (observe_property и страх). Прежний
        ответ был один — забрать и спрятать. Теперь: всё из ways_out после
        того, как вещь добыта, либо предупредить село, уехать или терпеть."""
        if goal!='fear' or e.kind!='observe_property':
            for row in super().plans(x,goal,z,e,t):
                yield row
                if row[0]=='take' and goal=='envy':
                    # Зависть не обязана кончаться кражей: можно заказать себе
                    # такую же у мастера или проглотить обиду.
                    chance=lambda what:6*self.guess41(x.id,'envy/'+what,t.origin)
                    # Копию с копии не снимают, и с одной вещи — не больше
                    # одной: иначе за век мастера наплодят их тысячи (проверено).
                    if (t.kind in LOOSE and self.log[t.origin].why!='order' and self.copied[t.origin]<1
                            and self.maker(x,row[1])):
                        yield 'copy',row[1],'thing',True,1+x.intellect/3+chance('copy')
                    yield 'bear',row[1],'thing',True,1.5+x.traits[1]/3+chance('bear')
            return
        if t.origin!=e.delta['carrier'] or t.owner==x.id:
            return
        k=e.delta['observed']
        brave,loyal,greedy,cruel=x.traits
        chance=lambda what:4*self.guess41(x.id,what,t.origin)
        if t.kind in ('item','price','portion','grain','organ','gear','wonder'):
            for way,score in self.ways_out(x,t):
                yield way,k,'thing',True,score
        if (x.home,t.origin) not in self.told and not self.ban(x.id,'speech') and 'voice' not in self.scars.get(x.id,{}):
            yield 'warn',k,'thing',True,1+loyal/3+chance('warn')
        if self.climate42(k,x.home)[1]<0 and self.travel41(x) and x.odd!='home' and not x.plots and x.id not in self.current:
            yield 'leave',k,'thing',True,1+(9-brave)/3+chance('leave')
        yield 'evict',k,'thing',True,.3+(brave+cruel)/6+chance('evict')
        yield 'bear',k,'thing',True,(9-brave)/6+loyal/6+chance('bear')

    def reach(self,x,t,goal,z,e):
        """Предупредить о проклятом или уехать от него можно, хотя самих чар в
        руки не взять: для них раньше у страха не было ни одного ответа."""
        way=super().reach(x,t,goal,z,e)
        if not way and goal=='fear' and e.kind=='observe_property' and t.origin==e.delta['carrier'] and t.owner!=x.id:
            return 'ask' if self.together(x,self.p[t.owner]) else ''
        return way

    def deal(self,x,h,t,plan,way):
        return 'own' if plan in FREE else super().deal(x,h,t,plan,way)

    def obtain41(self,x,t,goal,m,c):
        if c['plan'] not in FREE:
            return super().obtain41(x,t,goal,m,c)
        loc=x.home
        if c['plan']=='warn':
            # Теперь на сходе о вещи догадаются быстрее (council43.insight42).
            n=self.record('warning43',x.id,t.owner,why=c['k'],loc=loc,refs={m:'purpose'},carrier=t.origin)
            self.told.add((loc,t.origin))
            self.feel(t.owner,x.id,'hatred',20,n)
        elif c['plan']=='leave':
            road=[b for b in self.s[loc].links if self.s[b].people and b not in self.banned[x.id]]
            if road:
                dest=max(road,key=lambda b:(self.living(b),-b))
                self.left[loc].append((self.day,dest,self.relocate(x,dest,'dread',m)))
        elif c['plan']=='bear':
            self.log[m].delta['declined']=True
            self.cool[x.id,t.origin]=self.day+15*YEAR   # смирился, больше об этой вещи не думает
        elif c['plan']=='copy':
            offer=self.maker(x,c['k'])
            if offer:
                y,lot=offer
                self.make(y,lot,(self.order_fee(y,x,lot),c['k'],x.id,m))
                if lot.used:
                    self.copied[t.origin]+=1
        elif c['plan']=='evict':
            self.evict43(x,self.p[t.owner],t,m)
        return 0

    def maker(self,x,k):
        """Местный исполнитель и свободная партия. Нельзя делать копию
        из самой вещи, из груза в пути или из уже проданного сырья."""
        from ..base.guilds import feasible
        if self.ban(x.id,'money'):
            return
        for lot in self.goods.values():
            if (not lot.owner or lot.used or lot.id in self.freight
                    or k not in self.d.MATERIAL_PROPS.get(lot.kind,())):
                continue
            y=self.p[lot.owner]
            if (not self.together(x,y) or not self.can_work(y) or self.busy.get(y.id,0)>self.t
                    or y.id in x.enemies or x.id in y.enemies or self.ban(y.id,'money')
                    or self.budget(x)<self.order_fee(y,x,lot)):
                continue
            c=y.career
            if (k in feasible(c.trade,c.rank,self.d.MATERIAL_PROPS[lot.kind],False)
                    and self.production_site(y,k)==x.home):
                return y,lot

    def evict43(self,x,h,t,m):
        """Потребовать, чтобы хозяин вещи уехал вместе с ней. Верный и робкий
        уступает, гордый остаётся, и тогда между ними вражда. Так соседи
        говорят и с проклятым, у которого отнять нечего."""
        if self.shelter43(h) or not self.free43(h) or h.traits[0]+h.traits[2]>=h.traits[1]+5:
            n=self.record('evict43',x.id,h.id,why='refused',refs=because((m,'purpose'),(t.last,'custody')),carrier=t.origin)
            x.enemies.setdefault(h.id,n)
            h.enemies.setdefault(x.id,n)
            return
        n=self.record('evict43',x.id,h.id,why='yielded',refs=because((m,'purpose'),(t.last,'custody')),carrier=t.origin)
        road=[b for b in self.s[h.home].links if self.s[b].people and b not in self.banned[h.id]]
        if road:
            loc=h.home
            dest=min(road,key=lambda b:(len(self.s[b].people),b))
            self.left[loc].append((self.day,dest,self.relocate(h,dest,'evicted',n)))

    def perform41(self,x,z,t,goal,m,n,c):
        plan=c['plan']
        if plan=='take' and t.kind in LOOSE:
            return self.spoils43(x,z,t,n)
        if plan in ('destroy','hide','bury','peddle','crown','mage','tame') or plan=='plant' and goal=='fear' and c['topic']=='thing':
            return self.act43(x,t,plan,n)
        return super().perform41(x,z,t,goal,m,n,c)

    def spoils43(self,x,z,t,n):
        """Что завистник делает с добытым чужим добром. Раньше жадный всегда
        прятал. Теперь: прячет, если боится прежнего хозяина и тот рядом;
        продаёт на стороне; дарит любимому; носит открыто; ломает назло."""
        brave,loyal,greedy,cruel=x.traits
        chance=lambda what:4*self.guess41(x.id,'spoils/'+what,t.origin)
        bids=dict(wear=2+brave/3+chance('wear'))
        if z and z.alive and z.home==x.home and self.log[n].why=='steal':
            bids['hide']=1.5+(9-brave)/3+chance('hide')
            if t.kind=='wonder':
                if self.breaks(x,t):
                    bids['destroy']=.5+cruel/3+chance('destroy')
        if self.travel41(x) and x.id not in self.current:
            bids['peddle']=1+greedy/3+chance('peddle')
        dear=self.p.get(x.spouse)
        if dear and self.together(x,dear):
            bids['present']=1+loyal/3+chance('present')
        what=max(bids,key=bids.get)
        if what=='present':
            self.change40(t,x,dear,'give',n)
        elif what!='wear':
            self.act43(x,t,what,n)

    def dispose(self,lead,h,t,n):
        """Что делает с отнятым вожак схода или правитель. В Мире 42 вещь
        всегда ломали, и любая сильная беда кончалась за год. Теперь решает
        характер того, кому она попала в руки: сломать, закопать, продать на
        стороне, отнести чародею или во дворец, подкинуть врагу. Беда уходит из
        села, но не всегда из мира."""
        if t.kind in LOOSE and lead is not h:
            got=self.change40(t,h,lead,'seize',n) if self.together(lead,h) else 0
            if got:
                way=max(self.ways_out(lead,t),key=lambda v:v[1],default=('',0))[0]
                if not way or not self.act43(lead,t,way,got):
                    self.act43(lead,t,'destroy' if self.breaks(lead,t) else 'bury',got)
                return
        super().dispose(lead,h,t,n)

    def act43(self,x,t,way,n):
        """Исполнить ответ way. n — событие, давшее вещь или понимание.
        Выход: событие (или True, если x отправился в путь), 0 — не вышло."""
        if way in ('hide','destroy'):
            m=self.consume(x,t,way,n)
            if m and way=='hide' and any(k in self.through for k in t.props):
                self.log[m].delta['belief']='chest'   # думал, что крышка удержит
            return m
        if way=='bury':
            self.detach40(t)
            t.hidden=True
            m=t.last=self.record('bury43',x.id,why='bury',refs=because((t.last,'custody'),(n,'motive')),carrier=t.origin)
            self.buried43[t.origin]=x.home
            return m
        if way=='tame':
            self.might43[t.origin]=1
            return self.record('tame43',x.id,why=x.career.trade,refs=because((n,'motive'),(t.last,'custody')),carrier=t.origin)
        if way=='peddle':
            road=[b for b in self.s[x.home].links if self.s[b].people]
            dest=max(road,key=lambda b:(sum(self.budget(y) for y in self.adults42(b)),-b),default=x.home)
            return self.carry(x,t,way,dest,0,n)
        y={'plant':self.foe43(x),'crown':self.p.get(self.g[self.s[x.home].group].ruler),'mage':self.mage43(x)}[way]
        if not y:
            return 0
        if self.together(x,y):
            return self.change40(t,x,y,'plant' if way=='plant' else 'give',n)
        return self.carry(x,t,way,y.home,y.id,n)

    def carry(self,x,t,way,dest,b,n):
        """Унести вещь в другое село. Ноша запоминается в поездке, дальше land."""
        if dest==x.home or not self.travel41(x):
            return 0
        if self.depart(x,dest,'carry',b,refs={n:'purpose'}) and x.id in self.trips:
            trip=self.trips[x.id]
            trip.thing43,trip.way43,trip.to=t.origin,way,b
            return True
        return 0

    def land(self,trip,reason=''):
        """Дошёл с ношей: продать тому, кто больше ценит, либо отдать кому нёс.
        Адресата нет дома — просто оставляет первому встречному."""
        super().land(trip,reason)
        if trip.action!='carry' or reason:
            return
        x=self.p[trip.actor]
        t=self.things40.get(getattr(trip,'thing43',0))
        if not t or not x.alive or t.spent or t.owner!=x.id or not self.usable(t):
            return
        n=len(self.log)-1
        way=trip.way43
        back=self.trips.pop(x.id,None)      # см. place42.land: он ещё здесь
        folk=[y for y in self.adults42(x.home) if y is not x and x.id not in y.enemies
              and not (t.kind=='gear' and y.equipment.get('weapon'))]
        if way=='peddle':
            price=self.d.JOB_PAY*(1+len(t.props))
            y=max((y for y in folk if self.budget(y)>=price),key=lambda y:(y.traits[2],y.id),default=None)
            how='sell'
        else:
            price,y,how=0,self.p.get(trip.to),'plant' if way=='plant' else 'give'
            if not y or not y.alive or not self.together(x,y):
                y=min(folk,key=lambda y:self.guess41(y.id,'passer',t.origin),default=None)
        if y:
            t.hidden=False
            self.change40(t,x,y,how,n,price)
        if back:
            self.trips[x.id]=back

    # ---------- Понимание ----------
    def bane(self,t,loc):
        """Чем вещь t вредит селу loc прямо сейчас: (свойство, событие) или None."""
        rows=[(self.climate42(k,loc)[1],k,n) for k in t.props
              for n,until,key in (self.state42.get((loc,k),(0,0,0)),) if key==t.origin and until>self.day]
        bad=min(rows,default=(0,'',0))
        return (bad[1],bad[2]) if bad[0]<0 else None

    def again43(self):
        """Раз в год хозяин вредной вещи (спрятанной или нет) может связать её
        с бедой вокруг. Глупый — через десятки лет, умный — за два-три года.
        Кому беда выгодна или кто жаден до самой вещи, оставляет её."""
        for t in list(self.things40.values()):
            if t.spent or t.kind not in LOOSE or not self.usable(t):
                continue
            x=self.p[t.owner]
            if x.beast or not self.adult(x) or not self.local(x,x.home) or x.id in self.stone:
                continue
            bad=self.bane(t,x.home)
            if not bad or self.day-self.log[bad[1]].day<2*YEAR:
                continue
            if self.guess41(x.id,'again',self.day//YEAR)<.02+.03*x.intellect:
                if (x.id,t.origin) in self.nosy:
                    continue                    # уже понял и решил оставить
                self.nosy[x.id,t.origin]=self.day
                keeps=x.traits[2]+x.traits[3]-x.traits[1]>=9
                way='keep' if keeps else max(self.ways_out(x,t),key=lambda v:v[1],default=('keep',0))[0]
                m=self.record('insight43',x.id,why=bad[0],refs=because((bad[1],'state'),(t.last,'custody')),carrier=t.origin,plan=way)
                if way!='keep':
                    self.act43(x,t,way,m)

    def uneasy43(self):
        """Раз в год: беда в селе длится, и сосед догадался, от чьей вещи. Это
        повод страха, дальше обычный путь want40 → resolve40 → plans.
        Раньше соседи пугались только холода, гнили и ещё пяти свойств."""
        for (loc,k),(n,until,key) in list(self.state42.items()):
            t=self.things40.get(key)
            if until<=self.day or not t or t.spent or self.climate42(k,loc)[1]>=0 or self.day-self.log[n].day<YEAR//2:
                continue
            h=self.p[t.owner]
            if not h.alive or h.home!=loc:
                continue
            for y in sorted(self.adults42(loc),key=lambda y:self.roll(y.id,'uneasy')):
                if y is h or (y.id,key) in self.nosy or y.id in self.wanted or y.id in self.kin(h):
                    continue
                # Одна и та же аура даёт работу одним и вредит другим.
                # Жалуется тот, кому действительно плохо и кто помнит беду.
                if self.grief(y,loc)[0]<=0 or self.lost42(y,loc):
                    continue
                self.nosy[y.id,key]=self.day
                if self.guess41(y.id,'why',key)<self.insight42(y,loc,k,t):
                    m=self.record('observe_property',y.id,h.id,why='fear',refs={n:'evidence'},carrier=key,observed=k,
                                  drive=y.values['freedom']+4*(9-y.traits[0]))
                    self.knows[y.id][key]=m
                    self.want40(y,'fear',h.id,m,t)
                break

    def life_month(self):
        queue,self.__dict__['_fresh43']=self.fresh,[]
        for i,props,why,n,b in queue:
            if self.p[i].alive and self.present(i):
                self.wonder43(self.p[i],props,why,n,b)
        super().life_month()
        day=self.day%YEAR
        if day==150:
            self.again43()
        elif day==180:
            self.uneasy43()
        elif day==210:
            self.births43()
