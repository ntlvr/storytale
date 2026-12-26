"""Мир 43, первая часть: дворец и общий амбар державы.

Зачем модуль. В Мире 42 чудо меняло одно село и дальше не шло: сёла ничем не
связаны, налог берут деньгами, а правитель жил где придётся, иногда в чужой
стране (по замеру дома во дворце он бывал меньше чем в половине лет). Поэтому
просьбы о войске оставались без ответа, а беда правителя не касалась страны.

Два общих правила:
  дворец — настоящее место Realm.seat. Правитель с семьёй живёт там; пал город
           — двор переезжает в самое людное из своих сёл;
  амбар  — стоит у дворца. Каждое село сдаёт десятину, в голод двор шлёт хлеб
           обратно. На амбар действует всё, что действует на место дворца:
           холод, гниль, забвение, огонь, вор, жадность хозяина, захват.
О какой-то одной вещи или проклятии правил здесь нет: амбар читает то же
состояние места state42, что и поля в place42.radiate42.

Цикл данных за год (дни года):
  0   жатва → place42.settle_harvest → after_crop42 (десятина с каждого села);
  30  gather43 (доли приехали в амбар) → send43 (обозы голодным) → arrive43;
  каждый 30-й день сезона — store43 (порча запаса);
  120 sell43 (жадный правитель продаёт), 240 steal43 (вор);
  каждый месяц — reside43 (двор на месте, свергнутый уезжает).
Зовут отсюда: places/council.py (losses43 — кого винить за пустой амбар).
Связано: places/harvest.py (relief_queue, x.food), settlements33.break_site33 (огонь),
ruin33.council33 (теперь застаёт правителя дома).

Запас амбара отделён от местных запасов self.stores: их сходимость проверяет
harvest.audit_harvest. Сходимость амбара проверяет audit43 ниже.
"""
from collections import Counter, defaultdict
from types import SimpleNamespace
from engine.model import because
from engine.runtime import YEAR, SEASON
from .place import BREAD

TITHE = 10       # село отдаёт десятую часть урожая
BARN = 2         # амбар вмещает хлеба на половину жителей державы (people//BARN)
MEMORY = 2*YEAR  # столько помнят, отчего амбар опустел


class Palace43:
    def __init__(self,*a,**kw):
        self.barn43=Counter()            # держава -> меры зерна в амбаре
        self.sick43=Counter()            # держава -> сколько из них тронуто гнилью
        self.due43=defaultdict(dict)     # держава -> {село: доля}, до прихода обозов
        self.foul43=Counter()            # держава -> гнилых мер в этих долях
        self.waived43={}                 # село -> до какого дня освобождено от десятины
        self.losses43=defaultdict(list)  # держава -> [(день, как, сколько, событие, виновник)]
        self.home43={}                   # правитель -> где жил до престола
        self.poor43={}                   # держава -> когда последний раз писали о пустом амбаре
        self.leaving43={}                # свергнутый -> событие, из-за которого съезжает
        super().__init__(*a,**kw)

    # ---------- Дворец ----------
    def seat(self,group,x,y,n,why):
        """Престол перешёл к x. Дом нового правителя запоминаем, прежний
        освобождает дворец в reside43: посреди схватки никто не переезжает."""
        old=group.ruler
        self.home43.setdefault(x.id,x.domicile)
        m=super().seat(group,x,y,n,why)
        self.leaving43.pop(x.id,None)
        if old and old!=x.id and self.p[old].alive and not self.ruler(old):
            self.leaving43[old]=m
        return m

    def capital43(self,g):
        """Дворец потерян вместе с городом — двор уходит в самое людное своё
        село, а зерно остаётся тому, кто город взял."""
        lands=[s.id for s in self.s.values() if s.group==g.id and s.people]
        if self.s[g.seat].group==g.id or not lands:
            return
        old,winner=g.seat,self.g[self.s[g.seat].group]
        taken=self.barn43.pop(g.id,0)
        sick=self.sick43.pop(g.id,0)
        g.seat=max(lands,key=lambda b:(len(self.s[b].people),-b))
        n=self.record('palace_lost',g.ruler,winner.ruler,why='conquest',loc=old,
                      refs=because((g.office,'title')),realm=g.id,taker=winner.id,dest=g.seat,grain=taken)
        self.barn43[winner.id]+=taken
        self.sick43[winner.id]+=sick
        self.losses43[g.id].append((self.day,'war',taken,n,winner.ruler))

    def household43(self,x,loc):
        """Кто едет вместе с x: супруг и дети до совершеннолетия, если они
        сейчас рядом и сами никем не правят и не служат другому двору."""
        for j in (x.spouse,*x.children):
            y=self.p.get(j)
            if (y and y.alive and self.local(y,loc) and not self.ruler(j) and j not in self.trips
                    and y.service in (0,x.id) and j not in self.stone and (j==x.spouse or not self.adult(y))):
                yield y

    def relocate43(self,x,dest,why,n):
        """Переезд x с семьёй и его пленниками. n — причина."""
        loc=x.home
        house=list(self.household43(x,loc))
        cells=[self.p[i] for i in self.captives if self.p[i].prisoner==x.id and self.p[i].home==loc and i not in self.stone]
        m=self.record('move',x.id,why=why,refs=because((n,'cause')),dest=dest)
        self.move(x,dest,m)
        for y in house:
            k=self.record('move',y.id,x.id,why='family',refs={m:'kin'},dest=dest)
            self.move(y,dest,k)
        for y in cells:
            # Пленник едет в новую темницу, но домом она ему не становится,
            # поэтому запись не 'move' (civic26.new_domicile).
            k=self.record('convoy',y.id,x.id,why='cell',loc=dest,refs=because((m,'move'),(y.capture,'cell')),dest=dest)
            self.move(y,dest,k)
        return m

    def free43(self,x):
        """Может ли x сейчас переехать: дома, не в пути и не посреди дела."""
        return (self.local(x,x.home) and x.id not in self.trips and x.id not in self.stone
                and x.id not in self.teams and x.id not in self.captain and not self.pacting41)

    def reside43(self):
        """Раз в месяц: правитель живёт во дворце СВОЕЙ страны (PV). Держава у
        человека может быть не одна, тогда дворец там, где его первая корона."""
        for g in self.g.values():
            self.capital43(g)
            x=self.p.get(g.ruler)
            if not x or x.beast or self.crown(x) is not g or x.home==g.seat and x.domicile==g.seat:
                continue
            if self.free43(x) and x.home!=g.seat:
                self.home43.setdefault(x.id,x.domicile)
                self.relocate43(x,g.seat,'palace',g.office)
        for i,n in list(self.leaving43.items()):
            x=self.p[i]
            if not x.alive or self.ruler(i):
                del self.leaving43[i]
            elif self.free43(x):
                del self.leaving43[i]
                dest=self.home43.pop(i,x.home)
                if dest==x.home:
                    # Он и раньше жил в столице: из дворца уходит, из города нет.
                    continue
                if self.s[dest].people:
                    self.relocate43(x,dest,'deposed',n)

    # ---------- Десятина ----------
    def capacity43(self,g):
        return max(20,sum(len(s.people) for s in self.s.values() if s.group==g.id)//BARN)

    def rotten43(self,loc):
        """Событие гнили, которая сейчас стоит в месте loc, или 0."""
        n,until,_=self.state42.get((loc,'rot'),(0,0,0))
        return n if until>self.day else 0

    def after_crop42(self,s):
        """Доля берётся из нового урожая до дележа (place42.settle_harvest).
        Не хватает самим — милостивый правитель берёт только лишнее, жадный
        (traits[2]>=7) забирает десятину и в голодный год."""
        super().after_crop42(s)
        g=self.g[s.group]
        if not g.ruler or self.waived43.get(s.id,0)>self.day:
            return
        room=self.capacity43(g)-self.barn43[g.id]-sum(self.due43[g.id].values())
        share=min(s.crop//TITHE,max(0,room))
        spare=s.crop+self.stores[s.id]*4//5-len(s.people)   # пятая часть запаса сгниёт сама
        if self.p[g.ruler].traits[2]<7:
            share=min(share,max(0,spare))
        if share<=0:
            return
        s.crop-=share
        self.due43[g.id][s.id]=share
        if self.rotten43(s.id):
            # Зерно из гниющего села уже тронуто: примерно каждая третья мера.
            self.foul43[g.id]+=(share+2)//3

    def gather43(self):
        """Доли доехали до амбара. Одна запись на державу, доли в поле shares."""
        for realm,shares in list(self.due43.items()):
            del self.due43[realm]
            total=sum(shares.values())
            if not total:
                continue
            g=self.g[realm]
            foul=self.foul43.pop(realm,0)
            bad=max((n for loc in shares if (n:=self.rotten43(loc))),default=0) if foul else 0
            self.barn43[realm]+=total
            self.sick43[realm]+=foul
            self.record('tithe43',g.ruler,why='barn',loc=g.seat,refs=because((g.office,'title'),
                (self.last_harvest.get(max(shares,key=shares.get),0),'harvest'),(bad,'state')),
                realm=realm,shares=shares,total=total,foul=foul,stock=self.barn43[realm])

    # ---------- Что случается с запасом ----------
    def lose43(self,g,how,qty,n,who=0,sick=0):
        """Списать qty мер и запомнить причину: на неё сошлётся пустой амбар."""
        qty=min(qty,self.barn43[g.id])
        self.barn43[g.id]-=qty
        self.sick43[g.id]=max(0,min(self.barn43[g.id],self.sick43[g.id]-sick))
        self.losses43[g.id].append((self.day,how,qty,n,who))
        return qty

    def store43(self):
        """Раз в сезон. Гниль места трогает треть здорового зерна. Тронутое
        наполовину выбрасывают, а за сезон оно портит столько же соседнего:
        гниль идёт по куче, пока её не выбросят. Холод порчу
        останавливает (тот же смысл, что chilled в harvest.settle_harvest).
        Раз в год обычная убыль 5%."""
        for g in self.g.values():
            stock=self.barn43[g.id]
            if not stock:
                continue
            cold=self.state42.get((g.seat,'cold'),(0,0,0))[1]>self.day
            rot=self.rotten43(g.seat)
            sick=self.sick43[g.id]
            if cold:
                continue
            if rot:
                sick+=(stock-sick+2)//3
            if sick:
                thrown=(sick+1)//2
                left=stock-thrown
                before=sum(q for day,how,q,*_ in self.losses43[g.id] if how=='rot' and self.day-day<YEAR)
                last=next((n for day,how,_,n,_ in reversed(self.losses43[g.id]) if how=='rot'),0)
                n=self.record('barn_rot',g.ruler,why='rot',loc=g.seat,refs=because((rot or last,'state')),
                              realm=g.id,lost=thrown,stock=left,sick=min(left,sick))
                who=self.things40[self.state42[g.seat,'rot'][2]].owner if rot else 0
                self.sick43[g.id]=min(left,sick)
                self.lose43(g,'rot',thrown,n,who)
                if before+thrown>=8:
                    self.clean43(g,n)
            elif self.day%YEAR==30:
                self.lose43(g,'age',stock//20,0)

    def clean43(self,g,n):
        """Правитель видит, что хлеб гниёт. Догадливый (тот же расчёт ума, что
        в wits41.belief41) сжигает тронутое, а не ждёт. Источник рядом остался —
        всё начнётся снова."""
        x=self.p.get(g.ruler)
        if x and self.sick43[g.id] and self.guess41(x.id,'barn',self.day//YEAR)<.1+.07*x.intellect:
            sick=self.sick43[g.id]
            m=self.record('barn_burn',x.id,why='rot',loc=g.seat,refs={n:'cause'},realm=g.id,lost=sick,
                          stock=self.barn43[g.id]-sick)
            self.lose43(g,'rot',sick,m,sick=sick)

    def sell43(self):
        """Жадный правитель (traits[2]>=7) весной продаёт половину запаса за
        границу. Голод ещё не пришёл, и зерно кажется ему лишним."""
        for g in self.g.values():
            x=self.p.get(g.ruler)
            stock=self.barn43[g.id]
            if x and x.traits[2]>=7 and stock>=12 and self.guess41(x.id,'sale',self.day//YEAR)<.4:
                qty=stock//2
                money=qty*BREAD//2*self.d.LOAF
                n=self.record('barn_sale',x.id,why='greed',loc=g.seat,refs=because((g.office,'title')),
                              realm=g.id,lost=qty,money=money,stock=stock-qty)
                g.treasury+=money
                self.lose43(g,'sale',qty,n,x.id)

    def steal43(self):
        """Вор у амбара: голодный или жадный житель столицы. Сторожит самый
        бдительный из слуг правителя (правило поимки wits41.watchful41)."""
        for g in self.g.values():
            if self.barn43[g.id]<8 or not g.ruler:
                continue
            folk=self.adults42(g.seat)
            guards=[y for y in folk if y.service==g.ruler]
            thief=min((x for x in folk if not x.service and not self.ruler(x.id) and (x.food or x.traits[2]>=8)
                       and not self.ban(x.id,'stealth') and self.guess41(x.id,'barn',self.day//YEAR)<.12),
                      key=lambda x:x.id,default=None)
            if not thief:
                continue
            keeper=max(guards,key=lambda y:(y.traits[1]+y.traits[3],y.id),default=None)
            refs=because((thief.food,'hunger'),(g.office,'title'))
            if keeper and self.watchful41(thief,keeper):
                m=self.record('barn_theft',thief.id,keeper.id,why='caught',loc=g.seat,refs=refs,realm=g.id,lost=0)
                keeper.enemies.setdefault(thief.id,m)
                thief.enemies.setdefault(keeper.id,m)
                self.infamy[thief.id]=min(75,self.infamy[thief.id]+15)
                continue
            qty=max(2,self.barn43[g.id]//4)
            money=0 if thief.food else qty*BREAD//2*self.d.LOAF
            m=self.record('barn_theft',thief.id,why='hunger' if thief.food else 'greed',loc=g.seat,refs=refs,
                          realm=g.id,lost=qty,money=money,stock=self.barn43[g.id]-qty)
            thief.receive(money,m)
            thief.food=0
            self.lose43(g,'theft',qty,m,thief.id)

    def break_site33(self,loc,n,percent):
        """Огонь и руины (дракон, осада) берут из амбара ту же долю, что из домов."""
        result=super().break_site33(loc,n,percent)
        for g in self.g.values():
            if g.seat==loc and self.s[loc].group==g.id and (qty:=self.barn43[g.id]*percent//100):
                m=self.record('barn_fire',g.ruler,self.log[n].a,why='ruin',loc=loc,refs={n:'ruin'},realm=g.id,
                              lost=qty,stock=self.barn43[g.id]-qty)
                self.lose43(g,'fire',qty,m,self.log[n].a,sick=self.sick43[g.id]*percent//100)
        return result

    # ---------- Хлеб голодным ----------
    def send43(self):
        """Обозы в голодные сёла. Первыми те, где голодных больше; жадный
        правитель сначала кормит столицу. Забвение у дворца путает писцов:
        каждое второе село могут просто забыть. Застава или вражда
        на дороге (itinerary) обоз не пропустит."""
        for g in self.g.values():
            x=self.p.get(g.ruler)
            if not x:
                continue
            need={s.id:len(self.relief_queue(s.famine)) for s in self.s.values() if s.group==g.id and s.famine}
            need={loc:q for loc,q in need.items() if q}
            if not need:
                continue
            lost=self.state42.get((g.seat,'forget'),(0,0,0))
            unmet,asked=0,sum(need.values())
            for loc in sorted(need,key=lambda b:(x.traits[2]>=6 and b!=g.seat,-need[b],b)):
                famine=self.s[loc].famine
                if lost[1]>self.day and loc!=g.seat and self.guess41(loc,'clerk',self.day//YEAR)<.5:
                    self.record('cart_forgotten',x.id,why='forget',loc=loc,refs={lost[0]:'state',famine:'hunger'},realm=g.id)
                    unmet+=need[loc]
                    continue
                days,path=self.itinerary(SimpleNamespace(beast='',clan=g.id),g.seat,loc,'wagon')
                stock=self.barn43[g.id]
                qty=min(need[loc],stock)
                if days is None or not path or not qty:
                    unmet+=need[loc]
                    continue
                foul=round(qty*self.sick43[g.id]/stock)
                self.barn43[g.id]-=qty
                self.sick43[g.id]=min(self.barn43[g.id],self.sick43[g.id]-foul)
                rot=next((n for day,how,_,n,_ in reversed(self.losses43[g.id]) if how=='rot'),0) if foul else 0
                n=self.record('crown_cart',x.id,why='hunger',loc=g.seat,refs=because((famine,'hunger'),(g.office,'title'),(rot,'state')),
                              realm=g.id,dest=loc,quantity=qty,foul=foul,days=days,famine=famine,stock=self.barn43[g.id])
                unmet+=need[loc]-qty
                self.schedule(max(1,days),self.arrive43,n)
            if unmet:
                recent=[r for r in self.losses43[g.id] if self.day-r[0]<MEMORY and r[3] and r[2]]
                worst=max(recent,key=lambda r:r[2],default=None)
                if not worst and self.day-self.poor43.get(g.id,-9*YEAR)<4*YEAR:
                    continue            # просто маленький амбар: об этом уже сказано
                self.poor43[g.id]=self.day
                n=self.record('barn_empty',x.id,why=worst[1] if worst else 'small',loc=g.seat,
                              refs=because((worst[3] if worst else 0,'cause'),(g.office,'title')),
                              realm=g.id,unmet=unmet,asked=asked,places=sorted(need),stock=self.barn43[g.id])
                for loc in need:
                    self.news42[loc]['barn']=n

    def arrive43(self,n):
        """Обоз дошёл. Здоровое зерно кормит голодных, лишнее (кто-то уже
        выкрутился сам) возвращается. Гнилое выбрасывают, но следы его
        остаются на гумне: будущий урожай села немного хуже."""
        d=self.log[n].delta
        loc,good=d['dest'],d['quantity']-d['foul']
        queue=self.relief_queue(d['famine'])[:good]
        for y in queue:
            y.food=0
        if queue:
            m=self.record('crown_bread',self.log[n].a,why='relief',loc=loc,refs={n:'origin',d['famine']:'cause'},
                          many=[y.id for y in queue],quantity=len(queue))
            self.news42[loc]['fed']=m
        self.barn43[d['realm']]+=good-len(queue)
        if d['foul']:
            m=self.record('bad_grain',self.log[n].a,why='rot',loc=loc,refs={n:'origin'},quantity=d['foul'])
            self.spoilt42[loc].append((max(.7,1-.04*d['foul']),m))
            self.news42[loc]['foul']=m
        self.log[n].delta['returned']=good-len(queue)

    def starving42(self,x,s):
        """Кого накормил обоз, тот уже не жалуется на голод."""
        return super().starving42(x,s) and x.food==s.famine

    # ---------- Время ----------
    def life_month(self):
        super().life_month()
        self.reside43()
        day=self.day%YEAR
        if day==30:
            self.gather43()
            self.send43()
        if self.day%SEASON==30:
            self.store43()
        if day==120:
            self.sell43()
        elif day==240:
            self.steal43()


def audit43(w):
    """Сходимость амбаров: сколько зерна вошло и вышло по журналу. Зовёт test_world43."""
    stock=Counter()
    for e in w.log[1:]:
        d=e.delta
        if e.kind=='tithe43':
            stock[d['realm']]+=d['total']
        elif e.kind in ('barn_rot','barn_burn','barn_sale','barn_theft','barn_fire'):
            stock[d['realm']]-=d['lost']
        elif e.kind=='crown_cart':
            stock[d['realm']]+=d.get('returned',0)-d['quantity']
        elif e.kind=='palace_lost':
            stock[d['realm']]-=d['grain']
            stock[d['taker']]+=d['grain']
    # Обычная убыль событием не пишется, она лежит в losses43 с номером 0.
    for realm,rows in w.losses43.items():
        stock[realm]-=sum(q for _,how,q,_,_ in rows if how=='age')
    # Обоз ещё в пути к концу прогона своё зерно не вернул: returned нет, это верно.
    assert {k:v for k,v in stock.items() if v}=={k:v for k,v in w.barn43.items() if v},(stock,w.barn43)
