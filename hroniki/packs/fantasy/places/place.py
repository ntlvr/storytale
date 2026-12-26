"""Мир 42. Чудо меняет жизнь МЕСТА, а люди отвечают на изменившееся место.

Зачем модуль. В Мире 41 приманка звала одного гостя за сезон, гость уходил, и
след гас: урожай зависел только от земли и кубика, хлеб почти не менялся в
цене, никто не переезжал к достатку. Чуду нечего было сдвинуть. Здесь место
получает общие рычаги, и чудо лишь трогает их первым.

В правилах НЕТ ни гуся, ни трактирщика, ни готового сюжета. Есть только:
  руки      — урожай зависит от того, сколько людей осталось в поле (hands42);
  гости     — на притягивающее идут люди, о ком дошёл слух, и тратят (crowd42);
  выбор дела — житель идёт туда, где выгоднее: в поле или к гостям (works42);
  хлеб      — цена растёт от нехватки, кто не пашет, покупает (price, bread42);
  переезд   — семья сравнивает жизнь здесь и там, где бывала молва (moves42);
  сход      — недовольные ищут виноватого и действуют сообща (assembly42).
Каждый рычаг меняет вход другого, отсюда обратная связь: много гостей → мало
рук → дорогой хлеб → снова выгодно пахать, или голод → сход → чудо убрали.

Цикл данных за год (день года: жатва 0, осень 0-89, … лето 270-359):
  раз в сезон (30-й день): radiate42, spread42, crowd42, payday42;
  день 0  — world.year → settle_harvest (руки и холод уменьшают урожай);
  день 30 — bread42; день 60 — moves42; день 90 — assembly42;
  день 150 — show42 (прятать или показывать); день 180 — works42 (посевная).
Связанные файлы: matter40 (вещи и владельцы), effects40 (холод, забвение),
lasting41 (зов зверей и одиночек), harvest (амбар), work26 (_income → налог →
казна → войны), shadow23.campaign_site (куда идёт войско).

Случайность. Все решения берутся из guess41 (контрольная сумма seed, жителя и
года), общие генераторы не тратятся: это нужно для сравнения «мир с чудом и
без него», см. bench42.py.
"""
from collections import Counter, defaultdict
from engine.model import because
from engine.runtime import YEAR, SEASON
from ..things.properties import DRAW

# Как сезон действия свойства в открытую сказывается на МЕСТЕ:
# (множитель будущего урожая, прибавка к привлекательности жизни).
# Цифры подобраны так, чтобы год холода отнимал около половины урожая
# (.85**4=.52), а забвение и гниль — около трети.
CLIMATE42 = dict(cold=(.85,-3), rot=(.9,-2), forget=(.9,-2), fear=(1,-4), warm=(1,1), heal=(1,2))
VISIT = 15          # монет тратит гость за приход; годовой доход ремесла около 80
FIELD_PAY = 80      # во столько житель ценит год в поле при обычной цене хлеба
BREAD = 14          # обычная цена годового запаса (economy.price, 'buy')
# Сундук прячет от глаз: приманка, блеск, зеркало за крышкой молчат. Но холод,
# гниль, забвение, страх, тепло и целебная сила идут сквозь доски. Поэтому
# спрятанная вещь может годами портить село, и никто не знает отчего.
THROUGH = {'cold','rot','forget','fear','warm','heal'}
FELT = 270          # дней беда должна длиться, прежде чем о ней заговорит сход
PER_HAND = .5       # столько работников нужно на единицу нормы урожая s.food


class Place42:
    def __init__(self,*a,**kw):
        self.heard42=defaultdict(dict)    # вещь -> {место: событие слуха}
        self.seen42={}                    # (вещь, житель) -> день, когда ходил
        self.till42=Counter()             # место -> деньги гостей за сезон
        self.arrived42=defaultdict(list)  # место -> события прихода за сезон
        self.guests42=defaultdict(Counter)# год -> место -> сколько пришло
        self.takings42=defaultdict(Counter)# год -> место -> сколько потратили
        self.hosts42=defaultdict(set)     # место -> кто живёт с гостей, а не с поля
        self.state42={}                   # (место, свойство) -> (событие, до какого дня, вещь)
        self.spoilt42=defaultdict(list)   # место -> множители к будущему урожаю
        self.news42=defaultdict(dict)     # место -> {что случилось: событие}, для причин
        self.left42=defaultdict(list)     # место -> [(день, куда, событие)] уехавшие
        self.cleared42=defaultdict(set)   # место -> кого винили зря
        self.guarded42=set()              # (место, житель): выгнать не дал правитель
        self.assembled42={}               # место -> день последнего схода
        self.later42=[]                   # поездки, отложенные до конца разговора с дьяволом
        self.takes42=defaultdict(list)    # вещь -> события перехода из рук в руки
        super().__init__(*a,**kw)

    record_kinds={'arrive','peril','item_change'}

    def after_record(self,e):
        if e.kind=='arrive' and e.why=='visit42':
            self.pay42(e)
        elif e.kind=='item_change':
            self.takes42[e.delta['carrier']].append(e.id)
        elif e.kind=='peril' and e.a in self.p and self.p[e.a].beast:
            self.news42[e.loc]['peril']=e.id

    def life_month(self):
        super().life_month()
        waiting,self.later42=self.later42,[]
        for i,dest,act,b,refs in waiting:
            x=self.p[i]
            if self.local(x,x.home) and x.home!=dest and not self.guarding(x) and i not in self.stone:
                self.depart(x,dest,act,b,refs=refs)
        day=self.day%YEAR
        if self.day%SEASON==30:
            self.payday42()
            self.radiate42()
            self.crowd42()
        if day==150:
            self.show42()
        step={30:self.bread42,60:self.moves42,90:self.assembly42,180:self.works42}.get(day)
        if step:
            for s in self.s.values():
                step(s)

    def depart(self,x,dest,act,b=0,g=None,refs=None):
        """Уйти посреди сделки с дьяволом нельзя: он ещё исполняет желание у
        могилы (wonders37.second_life37). В Мире 41 так падал прогон, когда
        человек тут же нёс близкому выкраденную плату (purpose40.return40)."""
        if self.pacting41:
            self.later42.append((x.id,dest,act,b,refs))
            return False
        return super().depart(x,dest,act,b,g,refs)

    # ---------- Кто здесь живёт ----------
    def adults42(self,loc):
        """Взрослые, чей дом здесь, и сейчас они дома."""
        return [x for i in self.targets(loc) if self.adult(x:=self.p[i])
                and x.domicile==loc and self.local(x,loc) and i not in self.stone]

    def open42(self,t,through=False):
        """Действует ли вещь на место: цела, на виду, владелец дома. Выход:
        владелец или None. through=True — для свойств из THROUGH, им сундук
        не помеха."""
        if t.spent or t.hidden and not through or t.kind in ('purse','beast','price') or not self.usable40(t):
            return None
        x=self.p[t.owner]
        return x if not x.beast and self.local(x,x.home) else None

    def roll42(self,i,what):
        """Число 0..1 для жителя, повода и сезона (см. шапку, «Случайность»)."""
        return self.guess41(i,what,self.day//SEASON)

    # ---------- Холод, забвение и прочее на всё селение ----------
    def radiate42(self):
        for t in list(self.things40.values()):
            x=self.open42(t,True) if THROUGH.intersection(t.props) else None
            if not x:
                continue
            for k in t.props:
                if k not in CLIMATE42 or k in self.without40:
                    continue
                loc=x.home
                n,until,_=self.state42.get((loc,k),(0,0,0))
                if until<=self.day:
                    n=self.record('place_state',x.id,why=k,loc=loc,refs={t.last:'custody'},carrier=t.origin)
                self.state42[loc,k]=n,self.day+SEASON+1,t.origin
                self.news42[loc][k]=n
                if CLIMATE42[k][0]<1:
                    self.spoilt42[loc].append((CLIMATE42[k][0],n))
                if k=='cold':
                    self.frozen40[loc]=self.day+SEASON   # дороги длиннее (effects40.days)
                    self.chilled[loc]=n                  # но запас портится вдвое меньше
                elif k=='warm':
                    self.frozen40.pop(loc,None)
                elif k=='forget':
                    self.fade42(x,loc,n)

    def climate42(self,k,loc):
        """(множитель урожая за сезон, прибавка к жизни) от свойства k в селе
        loc. В Мире 43 зависит ещё и от силы вещи (things43.climate42)."""
        return CLIMATE42.get(k,(1,0))

    def fade42(self,x,loc,n):
        """Каждый восьмой взрослый за сезон что-то теряет: знакомого, долг и
        немного ремесла. Кредитор при этом свой счёт помнит."""
        folk=sorted(self.adults42(loc),key=lambda y:self.roll42(y.id,'fade'))
        for y in folk[:1+len(folk)//8]:
            if y is x:
                continue
            m=self.expose40(x,y,'forget',n,'place') or n
            owed=next(iter(y.debts),0)
            if owed:
                y.debts.pop(owed)
                self.record('debt_forgotten',y.id,owed,why='forget',loc=loc,refs={m:'cause'})
                self.feel(owed,y.id,'hatred',30,m)
            y.career.rank=max(1,y.career.rank-3)

    # ---------- Слух и гости ----------
    def spread42(self,t,loc):
        """Слух идёт на один переход за сезон: от места вещи всегда, дальше —
        только через места, откуда кто-то уже ходил смотреть."""
        heard=self.heard42[t.origin]
        heard.setdefault(loc,t.last)
        walked={self.p[i].domicile for c,i in self.seen42 if c==t.origin}
        for a in [b for b in heard if b==loc or b in walked]:
            for b in self.s[a].links:
                if b not in heard and self.targets(b):
                    heard[b]=self.record('rumor42',t.owner,why='lure',loc=b,refs={heard[a]:'news'},carrier=t.origin,site=loc)
        return heard

    def crowd42(self):
        for t in list(self.things40.values()):
            k=next((k for k in t.props if k in ('lure','gold') and k not in self.without40),None)
            x=self.open42(t) if k else None
            if not x:
                continue
            loc=x.home
            for a,news in list(self.spread42(t,loc).items()):
                if a==loc:
                    continue
                for y in self.adults42(a):
                    i=y.id
                    if (i in self.current or i in self.trips or y.service or self.ruler(i) or self.guarding(y)
                            or i in self.teams or i in self.captain or y.blocked>self.t):
                        continue
                    # Падкий идёт в первый раз с шансом 40%, прочие 12%.
                    # Кто уже видел, возвращается втрое реже.
                    p=(.4 if self.weak40(y,k) else .12)/(3 if (t.origin,i) in self.seen42 else 1)
                    if self.roll42(i,t.origin)<p and self.budget(y)>=2*VISIT:
                        if self.depart(y,loc,'visit42',x.id,refs={news:'news'}):
                            self.seen42[t.origin,i]=self.day

    def show42(self):
        """Раз в год владелец спрятанной приманки решает, не открыть ли её.

        Зачем. Первый круг замеров: в шести мирах из восьми завистник забирал
        вещь и прятал её на десятки лет, и вся цепь гасла в сундуке.
        Правило: открывает жадный (traits[2]>=5), торговец или тот, кто живёт с
        гостей, если за последние два года из-за приманки не было беды.
        Краденое на глазах у обворованного не покажешь, поэтому вор сначала
        уезжает туда, где того нет, и открывает уже там."""
        for t in list(self.things40.values()):
            if not t.hidden or t.spent or not DRAW.intersection(t.props) or not self.usable40(t):
                continue
            x=self.p[t.owner]
            if x.beast or not self.adult(x) or not self.local(x,x.home) or x.id in self.stone:
                continue
            if x.traits[2]<5 and x.career.trade!='trade':
                continue
            fear=self.news42[x.home].get('peril')
            if fear and self.log[fear].b==x.id and self.day-self.log[fear].day<2*YEAR and x.traits[0]<7:
                continue
            how=next((self.log[n] for n in reversed(self.takes42.get(t.origin,())) if self.log[n].delta['owner']==x.id),None)
            robbed=self.p[how.delta['previous']] if how and how.why in ('steal','seize') else None
            if robbed and robbed.alive and robbed.home==x.home:
                road=[b for b in self.s[x.home].links if self.s[b].people]
                if not road or not self.travel41(x) or x.odd=='home' or x.id in self.current:
                    continue
                dest=max(road,key=lambda b:(len(self.s[b].people),-b))
                n=self.record('move',x.id,robbed.id,why='loot',refs={how.id:'loot'},dest=dest)
                self.left42[x.home].append((self.day,dest,n))
                self.move(x,dest,n)
            else:
                n=t.last
            t.hidden=False
            t.last=self.record('show_thing',x.id,why='guests',refs=because((t.last,'custody'),(n,'move')),carrier=t.origin)

    def pay42(self,e):
        """Гость дошёл (travel.land). Обратно его ведёт обычное правило."""
        x=self.p[e.a]
        year=self.day//YEAR
        paid=max(0,min(VISIT,self.budget(x)))
        x.spend(paid)
        e.delta['spent']=paid
        self.till42[e.loc]+=paid
        self.guests42[year][e.loc]+=1
        self.takings42[year][e.loc]+=paid
        self.arrived42[e.loc].append(e.id)

    def payday42(self):
        """Деньги гостей делят те, кто ими занят, и владелец приманки. Пока
        никто гостями не занялся, выручка достаётся торговцам и владельцу."""
        for loc,total in list(self.till42.items()):
            del self.till42[loc]
            came=self.arrived42.pop(loc,[])
            folk={x.id:x for x in self.adults42(loc)}
            owners={t.owner for t in self.things40.values() if t.owner in folk and self.open42(t) and DRAW.intersection(t.props)}
            share=(self.hosts42[loc]&set(folk) or {i for i,x in folk.items() if x.career.trade=='trade'})|owners
            if not share or not total:
                continue
            part=total//len(share)
            n=self.record('crowd_income',min(owners,default=0) or min(share),why='guests',loc=loc,
                          refs=because((came[-1],'visit'),(self.news42[loc].get('turn',0),'work')),
                          guests=len(came),total=total,many=sorted(share),part=part)
            self.news42[loc]['crowd']=n
            for i in share:
                folk[i].receive(part,n)
                self._income(folk[i],part)

    # ---------- Поле или гости ----------
    def works42(self,s):
        """Весной жители выбирают дело. Доход от гостей делится на всех, кто
        ими занят, поэтому поток сам останавливается, когда поле выгоднее."""
        loc,year=s.id,self.day//YEAR
        folk={x.id:x for x in self.adults42(loc) if not x.service and not self.ruler(x.id)}
        old=self.hosts42[loc]&set(folk)
        money=self.takings42[year][loc]+self.takings42[year-1][loc]/2
        field=FIELD_PAY*self.bread_price42(loc)/BREAD
        new=set(old)
        # Первыми к лёгким деньгам уходят жадные (traits[2]), они же держатся.
        order=sorted(folk,key=lambda i:(-folk[i].traits[2],i))
        for i in order:
            if i not in new and money/(len(new)+1)>field:
                new.add(i)
        for i in reversed(order):
            if i in new and money/len(new)<.7*field:
                new.discard(i)
        if len(new^old)>=2 or bool(new)!=bool(old):
            n=self.record('work_turn',min(new^old),why='guests' if len(new)>len(old) else 'field',loc=loc,
                refs=because((self.news42[loc].get('crowd',0),'income'),(self.news42[loc].get('dear',0),'bread')),
                hosts=len(new),before=len(old),adults=len(folk),many=sorted(new^old))
            self.news42[loc]['turn']=n
            self.hosts42[loc]=new

    # ---------- Урожай ----------
    def settle_harvest(self,s,ids):
        """Работников нужно PER_HAND на единицу нормы земли. Корень: последние
        руки прибавляют меньше первых. Границы: сорняк вырастет и сам (.35),
        а лишние люди земли не прибавят (1.15)."""
        loc=s.id
        away=self.hosts42[loc]
        hands=sum(self.can_work(x) for x in self.adults42(loc) if x.id not in away)
        f=max(.35,min(1.15,(hands/max(1,PER_HAND*self.initial_food[loc]))**.5))
        causes={}
        for k,n in self.spoilt42.pop(loc,[]):
            f*=k
            causes[n]=1
        if away and (turn:=self.news42[loc].get('turn')):
            causes[turn]=1
        s.crop=round(s.crop*max(.2,f))
        self.after_crop42(s)
        self.crop_causes[loc].extend(n for n in causes if n not in self.crop_causes[loc])
        super().settle_harvest(s,ids)
        self.log[self.last_harvest[loc]].delta.update(hands=hands,hosts=len(away),yield_factor=round(f,2))

    def after_crop42(self,s):
        """Место для следующих миров: урожай уже собран, но ещё не поделён.
        В Мире 42 ничего не делает, в Мире 43 отсюда берут долю в общий амбар
        (palace43.after_crop42)."""

    # ---------- Хлеб ----------
    def bread_price42(self,loc):
        """Монет за годовой запас: 14 при равновесии, +2 за каждого, кому не
        хватает, гость ест за десятую часть жителя. Пределы 8..60."""
        s=self.s[loc]
        eaters=len(s.people)+self.guests42[self.day//YEAR][loc]/10
        return int(max(8,min(60,BREAD+2*(eaters-s.crop-self.stores[loc]))))*self.d.LOAF

    def price(self,x,kind,y=None):
        if kind=='buy' and hasattr(self,'state42'):
            return self.bread_price42(x.home)
        return super().price(x,kind,y)

    def bread42(self,s):
        """Кто живёт с гостей, хлеб не сеял и покупает его у пахарей."""
        loc=s.id
        cost=self.bread_price42(loc)
        folk=self.adults42(loc)
        buyers=[x for x in folk if x.id in self.hosts42[loc] and not self.means(x,'food')]
        sellers=[x for x in folk if x.id not in self.hosts42[loc]]
        if cost>=BREAD+10:
            self.news42[loc]['dear']=self.record('dear_bread',0,why='shortage',loc=loc,
                refs=because((self.last_harvest.get(loc,0),'harvest')),price=cost)
        else:
            self.news42[loc].pop('dear',None)
        if buyers and sellers:
            total=0
            for x in buyers:
                paid=max(0,min(cost,x.money))
                x.spend(paid)
                total+=paid
            part=total//len(sellers)
            n=self.record('bread_trade',sellers[0].id,why='food',loc=loc,
                refs=because((self.last_harvest.get(loc,0),'harvest')),price=cost,total=total,buyers=len(buyers),part=part)
            for x in sellers:
                x.receive(part,n)

    # ---------- Переезд ----------
    def living42(self,loc):
        """Насколько хорошо живётся в месте, примерно -15..30.
        Сытость (0..12), деньги гостей на душу, погода чуда, страх."""
        s=self.s[loc]
        n=max(1,len(s.people))
        year=self.day//YEAR
        # Дорогой хлеб съедает выгоду: при цене 60 это -9, при дешёвом +1.
        score=min(12,10*(s.crop+self.stores[loc])/n)-(self.bread_price42(loc)-BREAD)/5+min(15,(self.takings42[year][loc]+self.takings42[year-1][loc])/n/3)
        score+=sum(self.climate42(k,loc)[1] for (a,k),(_,until,_) in self.state42.items() if a==loc and until>self.day)
        fear=self.news42[loc].get('peril')
        return score-(3 if fear and self.day-self.log[fear].day<YEAR else 0)

    def moves42(self,s):
        loc=s.id
        here=self.living42(loc)
        known={b:0 for b in s.links}
        for t,heard in self.heard42.items():
            if loc in heard and (x:=self.open42(self.things40[t])):
                known[x.home]=heard[loc]
        good=max(known,key=lambda b:(self.living42(b),-b))
        gain=self.living42(good)-here
        moved=set()
        for x in self.adults42(loc):
            i=x.id
            if (i in moved or x.service or self.ruler(i) or i in self.trips or self.guarding(x) or i in self.current
                    or i in self.teams or i in self.captain or self.active40(i,'sticky') or self.active40(i,'sleep')):
                continue
            # Держат верность дому, родня, земля; гонит голод. Каждый год
            # всерьёз о переезде думает лишь каждый четвёртый.
            hold=4+x.traits[1]+20*(x.odd=='home')+3*bool(x.plots)-6*bool(x.food)
            if gain<=hold or self.roll42(i,'move')>.25:
                continue
            refs=because((known[good],'news'),(x.food,'hunger'),
                *[(n,'state') for (a,k),(n,until,_) in self.state42.items() if a==loc and until>self.day and self.climate42(k,loc)[1]<0],
                (self.news42[good].get('crowd',0),'income'))
            n=self.record('move',i,why='livelihood',refs=refs,dest=good,gain=round(gain,1))
            self.move(x,good,n)
            x.food=0
            moved.add(i)
            self.left42[loc].append((self.day,good,n))
            for j in (x.spouse,*x.children):
                y=self.p.get(j)
                if (y and y.alive and self.local(y,loc) and not y.service and not self.ruler(j) and j not in self.trips
                        and j not in moved and (j==x.spouse or not self.adult(y))):
                    m=self.record('move',j,i,why='family',refs={n:'kin'},dest=good)
                    self.move(y,good,m)
                    y.food=0
                    moved.add(j)

    def campaign_site(self,other):
        """Войско идёт туда, где есть что взять: к людям и деньгам, в том числе
        к деньгам гостей."""
        year=self.day//YEAR
        return max((p for p in self.recruiting_lands(other) if p.loc!=other.seat),
                   key=lambda q:q.money+q.people+self.takings42[year][q.loc]+self.takings42[year-1][q.loc],default=None)

    # ---------- Сход ----------
    def grief42(self,x,loc):
        """Чем x доволен и недоволен. Выход: (сальдо вреда, главная беда, событие)."""
        bad={}
        news=self.news42[loc]
        recent=lambda n,days=YEAR+SEASON:n and self.day-self.log[n].day<days
        if self.starving42(x,self.s[loc]):
            bad['hunger']=4,self.s[loc].famine
        if news.get('dear') and x.id in self.hosts42[loc]:
            bad['dear']=2,news['dear']
        if recent(news.get('peril')) and (self.log[news['peril']].b==x.id or self.log[news['peril']].b in self.kin(x)):
            bad['peril']=4,news['peril']
        for (a,k),(n,until,_) in self.state42.items():
            if a==loc and until>self.day and self.climate42(k,loc)[1]<0 and self.day-self.log[n].day>=FELT:
                bad[k]=3,n
        if self.lost42(x,loc):
            bad={}                          # забыл, на что жаловался
        gone=[n for day,_,n in self.left42[loc] if self.day-day<3*YEAR]
        if len(gone)>=self.exodus42(loc) and not self.lost42(x,loc):
            bad['empty']=3,gone[-1]
        joy=0
        if x.id in self.hosts42[loc]:
            joy+=5
        elif news.get('dear') and not bad.get('hunger'):
            joy+=2                          # дорогой хлеб кормит пахаря
        elif x.career.trade=='food' and self.chilled.get(loc) and self.stores[loc]>=len(self.s[loc].people)/5:
            joy+=3                          # холод бережёт запас, а запас его товар
        if any(t.owner==x.id for t in self.held40.get(x.id,{}).values() if self.open42(t)):
            joy+=2
        if not bad:
            return -joy,'',0
        k=max(bad,key=lambda q:bad[q][0])
        return sum(v for v,_ in bad.values())-joy,k,bad[k][1]

    def exodus42(self,loc):
        """Со скольких уехавших за три года село считает, что пустеет."""
        return 4

    def starving42(self,x,s):
        """Голодал ли x этой осенью. Мир 43 уточняет: накормленный не в счёт."""
        return bool(s.famine and x.id in self.log[s.famine].affected)

    def insight42(self,x,loc,k,true):
        """С каким шансом x сам догадается, что беда k идёт от вещи true."""
        return (.25+.07*x.intellect)/(3 if true.hidden else 1)

    def lost42(self,x,loc):
        """В селе, где стоит забвение, жалобу помнит только каждый второй,
        поэтому такая беда держится дольше прочих."""
        return self.state42.get((loc,'forget'),(0,0,0))[1]>self.day and self.roll42(x.id,'lost')<.5

    def culprit42(self,loc,k):
        """Настоящая вещь-причина беды k или None. Для голода и дороговизны это
        приманка, если с гостей живёт хотя бы трое, либо холод и забвение."""
        def draw(place):
            return next((t for t in self.things40.values() if DRAW.intersection(t.props)
                         and (x:=self.open42(t)) and x.home==place),None)
        if k=='empty':
            where=Counter(b for day,b,_ in self.left42[loc] if self.day-day<3*YEAR).most_common(1)
            return draw(where[0][0]) if where else None
        if (loc,k) in self.state42:
            return self.things40[self.state42[loc,k][2]]
        if k in ('hunger','dear'):
            for bad in ('cold','rot','forget'):
                if self.state42.get((loc,bad),(0,0,0))[1]>self.day:
                    return self.things40[self.state42[loc,bad][2]]
            return draw(loc) if len(self.hosts42[loc])>=3 else None
        return draw(loc)

    def blame42(self,x,loc,k,true):
        """Кого винит x. Понять причину помогает ум (как wits41.belief41: ум 1 —
        32%, ум 10 — 95%). Не понял — винит того, кого и так не любит, а если
        такого нет, правителя. Кого уже зря наказали, больше не винят."""
        # Спрятанную вещь никто не видел: догадаться втрое труднее.
        if true and (loc,true.owner) in self.guarded42:
            return 'ruler',self.g[self.s[loc].group].ruler
        if true and self.guess41(x.id,'why',true.origin)<self.insight42(x,loc,k,true):
            return 'thing',true.origin
        foe=next((j for j in x.enemies if j in self.p and self.p[j].alive and not self.p[j].beast
                  and self.adult(self.p[j]) and self.local(self.p[j],loc) and j not in self.cleared42[loc]),0)
        if foe:
            return 'person',foe
        return 'ruler',self.g[self.s[loc].group].ruler

    def assembly42(self,s):
        """Недовольных одним и тем же не меньше четверти взрослых и не меньше
        трёх — собирается сход. Чаще раза в два года не собираются."""
        loc=s.id
        if self.day-self.assembled42.get(loc,-9*YEAR)<2*YEAR:
            return
        folk=self.adults42(loc)
        cries,sides,pleased=Counter(),defaultdict(list),[]
        for x in folk:
            pain,k,n=self.grief42(x,loc)
            if pain>0:
                cries[k,n]+=1
                sides[self.blame42(x,loc,k,self.culprit42(loc,k))].append(x)
            elif pain<0:
                pleased.append(x)
        if not sides:
            return
        (kind,who),angry=max(sides.items(),key=lambda v:(len(v[1]),v[0]))
        if len(angry)<max(3,len(folk)/4) or not who:
            return
        self.assembled42[loc]=self.day
        (k,n),_=cries.most_common(1)[0]
        lead=max(angry,key=lambda x:(x.leadership,x.id))
        t=self.things40[who] if kind=='thing' else None
        target=self.p[t.owner if t else who]
        m=self.record('assembly',lead.id,target.id,why=k,loc=loc,refs=because((n,'grievance'),(t.last if t else 0,'custody')),
                      blamed=kind,carrier=who if t else 0,angry=len(angry),pleased=len(pleased),adults=len(folk),many=[x.id for x in angry])
        if t:
            self.confront42(loc,lead,angry,pleased,target,t,m)
        elif kind=='person':
            self.cleared42[loc].add(who)
            self.banish42(lead,target,k,m)
        else:
            # Старое правило бунта: цель сместить правителя (harvest.seed_riot).
            if not self.ruler(lead.id) and self.g[lead.clan].ruler==who and lead.id not in self.plotting:
                self.plotting.add(lead.id)
                g=self.aim(lead,'revolt',who,0,m,85)
                if g:
                    self.consider(lead,'revolt',m,60,g)

    def confront42(self,loc,lead,angry,pleased,h,t,m):
        """Сход против вещи t у h. Вещь в другом селе — идут за ней."""
        if h.home!=loc:
            goer=max((x for x in angry if self.travel41(x) and x.id not in self.current),
                     key=lambda x:(self.strength(x),x.id),default=None)
            if goer:
                self.depart(goer,h.home,'fetch42',h.id,refs={m:'verdict'})
                if goer.id in self.trips:
                    self.trips[goer.id].thing42=t.origin
            return
        # Уступить просят добром. Держат жадность и доход, толкают страх и верность.
        greedy=h.traits[2]+h.traits[0]+3*(h.id in self.hosts42[loc])
        if greedy<h.traits[1]+6:
            n=self.record('yield42',h.id,lead.id,why='demand',loc=loc,refs={m:'verdict'},carrier=t.origin)
            self.dispose42(lead,h,t,n)
            return
        force=lambda side:sum(self.strength(x) for x in side)
        guard=[x for x in pleased if x is not h]+[h]
        won=force(angry)>force(guard)
        n=self.record('brawl42',lead.id,h.id,why='won' if won else 'lost',loc=loc,refs={m:'verdict'},
                      carrier=t.origin,angry=len(angry),guard=len(guard),many=[x.id for x in guard])
        # Злоба остаётся между вожаками сторон, а раны — у вожака слабой.
        weak=h if won else lead
        weak.hurt=self.record('wound',weak.id,(lead if won else h).id,why='brawl',loc=loc,refs={n:'result'},injured=weak.id)
        for a in angry[:4]:
            for b in guard[:4]:
                a.enemies.setdefault(b.id,n)
                b.enemies.setdefault(a.id,n)
        if won:
            self.dispose42(lead,h,t,n)

    def dispose42(self,lead,h,t,n):
        """Что делать с отнятым. Жадный вожак берёт себе, иначе ломают; чего
        сломать нельзя (проклятие на человеке) — выгоняют вместе с хозяином."""
        if t.kind in ('item','price','portion','grain','organ','gear','wonder'):
            if lead.traits[2]>lead.traits[1]+2 and self.change40(t,h,lead,'seize',n):
                return
            if self.consume40(h,t,'destroy',n):
                return
        if t.kind=='body' and t.number in self.risen:
            # Поднятого мертвеца толпа возвращает в землю.
            self.release_body(t.number,n,'crowd')
            return
        self.banish42(lead,h,'carrier',n)

    def banish42(self,lead,h,why,n):
        """Выгнать h из села. Кто служит правителю или правит сам, под защитой:
        тогда в следующий раз винить будут уже правителя (guarded42)."""
        if h.service or self.ruler(h.id):
            self.guarded42.add((h.home,h.id))
            self.record('banish42',lead.id,h.id,why='protected',loc=h.home,refs={n:'verdict'})
            return
        m=self.record('banish42',lead.id,h.id,why=why,loc=h.home,refs={n:'verdict'})
        h.enemies.setdefault(lead.id,m)
        self.expel42(h,m)

    def expel42(self,x,m):
        """Изгнанный меняет ДОМ, а не едет в гости. В Мире 41 (lasting41.flush40)
        он через неделю возвращался, и село выгоняло его каждые два года."""
        road=[b for b in self.s[x.home].links if self.s[b].people]
        if not road or not self.local(x,x.home) or not self.travel41(x):
            return
        dest=min(road,key=lambda b:(len(self.s[b].people),b))
        k=self.record('move',x.id,why='exile',refs={m:'exile'},dest=dest)
        self.move(x,dest,k)

    def flush40(self):
        """Проигравший в распре (lasting41.settle41) тоже переселяется насовсем."""
        exiles,self.exiles41=self.exiles41,[]
        super().flush40()
        for i,_,m in exiles+self.exiles41:
            if self.p[i].alive:
                self.expel42(self.p[i],m)
        self.exiles41=[]

    def land(self,trip,reason=''):
        """Посланец схода дошёл до чужой вещи: крадёт её для своего села.
        Попасться можно по тому же правилу, что и любому вору (watchful41)."""
        super().land(trip,reason)
        if trip.action!='fetch42' or reason:
            return
        x=self.p[trip.actor]
        t=self.things40.get(getattr(trip,'thing42',0))
        n=len(self.log)-1
        if not t or not x.alive or t.spent or not self.open42(t):
            return
        h=self.p[t.owner]
        if self.log[trip.last].loc!=h.home or t.kind not in ('item','price','portion','grain','organ'):
            return
        # travel.land уже отправил посланца назад, но день тот же: он ещё здесь.
        back=self.trips.pop(x.id,None)
        if self.watchful41(x,h):
            m=self.record('caught_taking',x.id,h.id,why='village',refs={n:'attempt'},carrier=t.origin)
            h.enemies[x.id]=m
        else:
            self.change40(t,h,x,'steal',n)
        if back:
            self.trips[x.id]=back
