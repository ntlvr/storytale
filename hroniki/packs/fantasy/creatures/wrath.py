"""Мир 43, третья часть: гнев дьявола и мёртвое войско.

1. Вещи и ответы на них вынесены в things/things.py.
2. ДЬЯВОЛ (PV 2026-12-26: «жесток и должен был сильнейшим образом покарать
   обидчика», дань в половину денег — только если тот сумел договориться).
   Он силён тем, что собрал, и люди перед ним робеют, кроме отдавших страх.
3. МЁРТВОЕ ВОЙСКО. Безымянные мертвецы уже были: shadow23.raise_host поднимает
   их из настоящих могил, до нескольких тысяч. Но на сёла они почти
   не действовали. Теперь от пятисот их боятся, они идёт походом, а правители
   выводят навстречу живых. Запасными жизнями лича остаются только именные (forms).
4. ПЛЕН БЕЗ СТРАХА и БРАК СО СВОЙСТВЕННИКАМИ: две ошибки старых правил.
"""
from collections import defaultdict
from engine.model import because
from engine.runtime import YEAR, SEASON

ARMY = 500                   # с этого числа мертвецы — войско, а не прислуга (PV)
# Сколько дьявол платит за отданное: годовых доходов ремесла (около 80 монет).
WORTH = dict(sight=8,hand=6,craft=6,face=5,eye=4,leg=5,voice=5,hearing=4,magic=8,
             child_years=8,lineage=6,memory=4,estrangement=4,shadow=3,sleep=3,laugh=2,smell=2,fear=3,gullible=2)


class Ways43:
    def __init__(self,*a,**kw):
        self.wed43=defaultdict(set)   # житель -> все, с кем состоял в браке
        self.dread43=set()            # видели кару дьявола и красть у него не станут
        self.crimes43=defaultdict(int)# обидчик -> сколько раз провинился перед дьяволом
        super().__init__(*a,**kw)
        for x in self.p.values():
            if x.spouse:
                self.wed43[x.id].add(x.spouse)

    record_kinds={'marry','devil_gold','win'}

    def after_record(self,e):
        if e.kind=='marry':
            self.wed43[e.a].add(e.b)
            self.wed43[e.b].add(e.a)
        elif e.kind=='devil_gold':
            # Обычная сделка: золото соразмерно отданному. r.coins (desires37)
            # считал, сколько не хватает до мечты, выходило 17 монет за руку.
            x=self.p[e.a]
            price=next((self.log[n].delta['price'] for n,t in e.refs.items() if t=='pact'),'')
            extra=WORTH.get(price,3)*80-e.delta['amount']
            if extra>0:
                x.receive(extra,e.id)
                e.delta['amount']+=extra
        elif self.devil and e.a==self.devil.id and e.delta.get('attacker')==e.b and e.b in self.p and not self.p[e.b].beast:
            # Напал на дьявола и проиграл. Кара придёт вместе с карой ворам.
            self.owed41.append((e.id,self.day+30))

    def deal41(self,x,h,t,plan,way):
        """Видевший кару дьявола красть у него не станет."""
        if h is self.devil and x.id in self.dread43:
            return ''
        return super().deal41(x,h,t,plan,way)

    # ---------- 2. Дьявол ----------
    def strength(self,x):
        """Дьявол силён собранным: 16 своих и по 1,5 за каждую чужую плату (не
        больше 15). Раньше у него было 3–4, хромой лесник был вдвое
        сильнее. Опытный воин даёт 12–20, дракон с золотом за 60."""
        value=super().strength(x)
        if x is self.devil:
            value+=16+min(15,1.5*sum(t.kind=='price' for t in self.held40.get(x.id,{}).values()))
        return value

    def cowed43(self,x):
        """Перед дьяволом робеет каждый, кто способен бояться."""
        return .6 if 'fear' not in self.scars.get(x.id,{}) else 1

    def sides(self,left,right):
        a,b,details=super().sides(left,right)
        if right[0] is self.devil:
            a*=self.cowed43(left[0])
        elif left[0] is self.devil:
            b*=self.cowed43(right[0])
        return a,b,details

    def perceive(self,x,y,act,own,support,foe,team,rumour):
        if y is self.devil and y:
            own,support=own*self.cowed43(x),support*self.cowed43(x)
        return super().perceive(x,y,act,own,support,foe,team,rumour)

    def source(self,x,n):
        """Отнятое в наказание дьявол оставляет себе, как плату (matter40)."""
        return 'pact' if self.log[n].kind=='devil_wrath' else super().source(x,n)

    def answer41(self):
        """Дьявол пришёл к обидчику: вору или тому, кто поднял на него руку.
        Сперва тот может попробовать договориться (parley43), и только тогда
        отделается половиной денег. Иначе кара, wrath43."""
        rest,queue=[],self.owed41
        self.owed41=[]
        for n,when in queue:
            e=self.log[n]
            x=self.p[e.a if e.kind=='item_change' else e.b]
            if not x.alive or not self.devil or not self.devil.alive or self.day-when>3*YEAR:
                continue
            if when>self.day or not self.local(x,x.home) or x.id in self.stone:
                rest.append((n,when))
                continue
            t=self.things40.get(e.delta.get('carrier',0))
            self.crimes43[x.id]+=1
            if self.parley43(x):
                paid=(x.money+1)//2
                m=self.record('devil_answer',self.devil.id,x.id,why='talked',loc=x.home,refs={n:'offence'},
                              paid=paid,charm=x.charm,wits=x.intellect)
                x.spend(paid)
                self.devil.receive(paid,m)
            else:
                m=self.wrath43(x,n)
            if t and not t.spent and t.owner==x.id and x.alive and self.usable40(t):
                self.handoff40(t,self.devil,self.record('devil_answer',self.devil.id,x.id,why='reclaim',loc=x.home,
                    refs={m:'offence',t.last:'custody'},carrier=t.origin))
        self.owed41.extend(rest)

    def parley43(self,x):
        """Удалось ли уговорить. Нужно всё сразу: голос, что предложить (от 100
        монет), язык и ум (сумма ума и десятой доли обаяния от 13) и
        то, что это первая вина. Второй раз дьявол не слушает."""
        return (self.crimes43[x.id]==1 and x.money>=100 and not self.ban(x.id,'speech')
                and 'voice' not in self.scars.get(x.id,{}) and x.intellect+x.charm/10>=13)

    def wrath43(self,x,n):
        """Кара бьёт в самое дорогое. Годные виды:
          soul  — забрать душу самого близкого (её потом можно спасать, epics);
          loss  — отнять то, чем человек живёт: ремесло, руку, глаза, лицо;
          years — состарить на двадцать лет;
          ruin  — забрать всё, что есть;
          death — за вторую вину.
        Соседи видят и запоминают: dread43."""
        v=x.values
        kin=next((self.p[j] for j in dict.fromkeys((*x.children,x.spouse,*x.parents,*self.kin(x))) if j in self.p
                  and self.p[j].alive and not self.p[j].beast and j not in self.souls and j not in self.saved_souls
                  and not self.means(self.p[j],'curse') and self.present(j)),None)
        scars=self.scars.get(x.id,{})
        need=dict(forging='hand',mining='hand',timber='hand',stone='hand',song='voice',letters='sight',hunting='sight',
                  scout='leg',guard='hand',magic='magic').get(x.career.trade,'face')
        loss=next((k for k in (need,'face','sight','hand','voice') if k not in scars and not (k=='sight' and 'eye' in scars)),None)
        age=self.age_years(x)
        bids={}
        if kin:
            bids['soul']=v['family']+3*x.traits[1]
        if loss:
            bids['loss']=40+x.career.rank//2
        if age<=55:
            bids['years']=v['immortality']+20*(x.fear=='death')
        if x.money>=300:
            # Одни деньги — слабая кара (PV), поэтому только для того,
            # кому они дороже всего прочего.
            bids['ruin']=v['wealth']+3*x.traits[2]-30
        how='death' if self.crimes43[x.id]>=2 or not bids else max(bids,key=bids.get)
        seen=[y.id for y in self.adults42(x.home) if y is not x]
        m=self.record('devil_wrath',self.devil.id,x.id,kin.id if how=='soul' else 0,why=how,loc=x.home,
                      refs={n:'offence'},offence=self.crimes43[x.id],loss=loss if how=='loss' else '',many=seen)
        self.dread43.update(seen)
        self.dread43.add(x.id)
        if how=='soul':
            self.souls[kin.id]=self.record('soul_taken',self.devil.id,kin.id,why='souls',loc=kin.home,refs={m:'origin'},captive=kin.id)
            self.feel(kin.id,x.id,'hatred',25,m)
        elif how=='loss':
            self.maim(x,m,loss)
        elif how=='years':
            x.born-=80                      # время мира идёт сезонами, 4 в году
            self.log[m].delta['age']=self.age_years(x)
        elif how=='ruin':
            self.log[m].delta['paid']=x.money
            self.devil.receive(x.money,m)
            x.spend(x.money)
        else:
            self.kill_or_save(self.devil,x,m,'wrath')
        return m

    # ---------- 3. Мёртвое войско ----------
    def army43(self):
        """Войско хозяина мертвецов, если его уже можно так назвать, или None."""
        u=self.undead.get(self.lord) if self.lord else None
        return u if u and u.size>=ARMY and self.p[self.lord].alive else None

    def march43(self):
        """Раз в год (120-й день, после raise_host в 90-й).
        1. Стоянка войска и дом хозяина в страхе: на место ложится то же
           состояние 'fear', что от страшной вещи, и люди уезжают (moves42).
        2. Властный, жадный или мстительный хозяин ведёт его на соседей.
           Навстречу правитель собирает живых обычным набором (shadow23.muster), бой
           обычный (battle23): павшие ложатся в могилы, и их тоже можно поднять.
        3. Взятое место платит хозяину и свободно лишь после его гибели
           (front23.lift_rule)."""
        u=self.army43()
        if not u:
            return
        x=self.p[self.lord]
        d=self.powers.get(x.id)
        here=x.home
        n=self.record('dead_camp',x.id,why='army',loc=here,refs={u.last:'army'},size=u.size,host=u.id,named=len(self.legion))
        self.news42[here]['peril']=n
        self.news42[here]['horde']=n
        if x.prisoner or not self.local(x,here) or not d or d.end or self.front_open or not d.origin:
            return
        # Воинственность 0..100 с небольшим; порог 60 проходит примерно каждый второй.
        drive=x.values['authority']//2+3*x.traits[2]+3*x.traits[3]
        if drive<60 or self.guess41(x.id,'march',self.day//YEAR)<.4:
            return
        near={b for a in (here,u.loc,*d.lands) for b in (a,*self.s[a].links)}
        goals=[p for i in near if (p:=self.provinces[i]).master!=x.id and p.people and self.g[p.realm].ruler not in (0,x.id)
               and p.loc!=self.g[p.realm].seat]
        if not goals:
            return
        p=max(goals,key=lambda p:(self.g[p.realm].ruler in x.enemies,p.money+p.people,-p.loc))
        g=self.g[p.realm]
        m=d.remember(self.record('dead_march',x.id,g.ruler,why='power',loc=p.loc,
                                 refs=because((n,'army'),(d.last,'power')),size=u.size,host=u.id))
        self.news42[p.loc]['peril']=m
        v=self.muster(g,m)
        if v and self.log[v.last].kind=='muster':
            self.upkeep_host(v)
        fight=self.battle23(u,v,p,m) if v and v.size else self.record('surrender',g.ruler,x.id,why='undefended',refs={m:'threat'},loc=p.loc)
        if not fight:
            return
        d.remember(fight)
        if self.log[fight].kind=='surrender' or self.log[fight].a==x.id:
            self.occupy23(d,p,fight)
            stock=self.stores[p.loc]
            self.log[p.last].delta['fear']=len(self.s[p.loc].people)
            self.log[m].delta['stores']=stock
        else:
            self.p[x.id].enemies.setdefault(g.ruler,fight)

    def life_month(self):
        super().life_month()
        day=self.day%YEAR
        if day==120:
            self.march43()

    # ---------- 4. Старые ошибки ----------
    def ban(self,i,what):
        """Без страха не бегут с поля боя, но из темницы выйти можно: побег
        требует смелости, а не страха. Рыцарь Ханс просидел так 16 лет."""
        if what=='flight' and self.p[i].prisoner:
            return 0
        return super().ban(i,what)

    def unrelated(self,x,y):
        """Свойственники по прямой линии не женятся: муж дочери, жена отца,
        дети супруга — и после смерти того, кто их связал."""
        return super().unrelated(x,y) and not self.inlaw43(x,y) and not self.inlaw43(y,x)

    def inlaw43(self,x,y):
        """y состоял в браке с ребёнком или родителем x."""
        wed=getattr(self,'wed43',{}).get(y.id,())
        return any(j in wed for j in (*x.children,*x.parents))
