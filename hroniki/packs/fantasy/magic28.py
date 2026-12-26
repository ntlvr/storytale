"""Мир 28. Условия сделки определяются до согласия. Обещание хранит
конкретного человека, даже если позже герой переменит цель. Возвращения
из мёртвых используют прежний учёт могил. Все числа — предложения PV.
"""
from collections import Counter
from random import Random
from engine.model import because
from engine.runtime import YEAR, SEASON
from .troubles_data import CURSES, LOSSES
from .people27 import link
from .tidings import Message


class Magic:
    def __init__(self,seed,**kw):
        self.rites=Random(f'rites/{seed}')
        self.forgotten={}
        self.relearned={}
        self.beliefs={}
        self.meetings=Counter()
        self.requests_dead=set()
        self.consents={}
        self.home_leave={}
        self.observations={}
        self.last_hex={}
        super().__init__(seed,**kw)

    def offer_price(self,x,target,ward,wish,refs,price,due):
        ask=self.record('ask_desire',x.id,target,ward,why=wish,refs=refs)
        return self.record('offer_price',self.devil.id,x.id,ward,why=price,
            refs={ask:'wish'},price_name=LOSSES[price].price,
            person=ward if price=='memory' else 0,due=due)

    def price_cost(self,x,price):
        return {'voice':12,'hand':16,'sight':20,'leg':14,'memory':10+x.values['family']//5,
                'sleep':14,'magic':20,'eye':12,'hearing':14,'craft':18,'fear':14,'shadow':16,
                'smell':12,'laugh':12}[price]

    def tempt(self,x,a):
        wish=self.log[a.vow]
        target,ward=wish.b,wish.c
        if a.goal and (a.goal.end or a.goal.cancelled):
            return
        # Цена относится именно к делу. Спасти незнакомца ценой памяти
        # о близком нельзя. В этом случае рискуют собственной подвижностью.
        close=ward and ward in (*x.parents,*x.children,x.spouse,*self.kin(x),*x.friends)
        rates={'save':('leg','hand'),'avenge':('hand','sight'),
               'hunt':('sight','leg'),'revolt':('voice','hand')}
        choices=list(rates[a.key])
        if close and a.key in ('save','avenge') and (x.id,ward) not in self.excluded:
            choices.insert(0,'memory')
        price=(self.price34(x,a,close) if self.stage>=34 else
               next((k for k in choices if k not in self.scars.get(x.id,{})),None))
        if not price:
            return
        self.offered.add(x.id)
        # Сила в течение года осталась прежней. Воля, предыдущие неудачи,
        # привязанность и названная потеря влияют только на согласие.
        name=LOSSES[price].price
        terms=self.offer_price(x,target,ward,a.key,{a.vow:'vow'},price,self.day+YEAR)
        urgency=a.intensity+8*a.failures+3*x.traits[0]+x.traits[3]
        cost=self.price_cost(x,price)
        resistance=79+x.values['freedom']//5+cost
        accept=urgency>resistance
        choice={}
        if self.stage>=31:
            accept,choice=self.pact_choice31(x,a,price,urgency,resistance)
        n=self.step_of(a,'pact' if accept else 'refuse_pact',self.devil.id,
            refs={terms:'terms'},due=self.day+YEAR,bonus=8 if accept else 0,
            price=price,price_name=name,person=ward if price=='memory' else 0,
            target=target,ward=ward,urgency=urgency,resistance=resistance,**choice)
        if accept:
            self.promised[x.id]=price
            self.pacts[x.id]=n
            self.schedule(YEAR,self.collect_sight,x,n)
            if x.traits[3]>=6 or x.values['knowledge']>=65:
                self.devil_lesson(x,n)
        return n

    def collect_sight(self,x,n):
        # В день оплаты забывают именно того, за кого заключили сделку.
        super().collect_sight(x,n)
        if x.alive:
            pact=self.log[n]
            loss=self.scars[x.id][pact.delta['price']]
            self.log[loss].delta.update(person=pact.delta['person'],deal=n)
            self.activate_pending()

    def resolve_limit(self,x,y,act,ward,limit,data):
        limit=super().resolve_limit(x,y,act,ward,limit,data)
        # Труднее повести восстание без голоса, преследовать без ноги,
        # вступать в схватку без руки. Обучившийся справляться освобождён.
        for key in ('voice','leg','hand','sight'):
            n=self.scars.get(x.id,{}).get(key)
            if (n and n not in self.adapted and self.log[n].delta.get('deal')
                and act==self.log[self.log[n].delta['deal']].why):
                data.update(price_source=n)
                return min(.99,limit+.10)
        return limit

    def apply_rule(self,x,n,op,arg,cause,other):
        if op!='forget':
            return super().apply_rule(x,n,op,arg,cause,other)
        event=self.log[n]
        i=x.id
        people=[event.delta['person']] if event.delta.get('person') else list(dict.fromkeys(
            [*self.kin(x),*x.friends,*x.parents,*x.children]))
        people=[j for j in people if j and j!=i and (i,j) not in self.excluded]
        if arg=='one':
            people=people[:1]
        self.forget_people(x,n,people,cause)

    def forget_people(self,x,n,people,cause):
        if not people:
            return
        i=x.id
        m=self.action(x,n,'forget',people[0],cause,many=people)
        for j in people:
            self.forgotten[i,j]=m
            self.meetings[i,j]=0
            self.beliefs.pop((i,j),None)
            self.excluded.add((i,j))
            x.friends.pop(j,None)
            x.known.pop(j,None)
            self.sentiments.pop((i,j),None)
            if self.loves.get(i,(0,))[0]==j:
                self.loves.pop(i,None)
            # Родство остаётся фактом для наследства и запрета браков.
            # Зато исчезает мотив продолжать спасение или месть за него.
            for g in x.goals:
                if g.c==j and g.key in ('save','avenge') and not g.end and not g.cancelled:
                    g.cancelled=True
                    self.record('lost_purpose',i,j,why=g.key,refs=because((m,'memory'),(g.start,'purpose')))

    def know_person(self,x,j):
        """Память о знакомом отличается от мнения о нём и от родства."""
        pair=x.id,j
        if pair in self.forgotten:
            n=self.beliefs.get(pair)
            return 'impostor' if n and self.log[n].why=='impostor' else 'forgotten'
        if pair in self.relearned:
            return 'again'
        if j in x.friends or j in self.kin(x) or j in x.enemies:
            return 'known'
        return 'unknown'

    def recognize(self,x,j,cause,mode):
        pair=x.id,j
        old=self.forgotten.get(pair)
        if not old:
            return True
        self.meetings[pair]+=1
        visits=self.meetings[pair]
        # Свидетель должен помнить обоих и находиться здесь. Без него
        # недоверие может породить ложное убеждение о самозванце.
        witness=next((i for i in self.kin(x) if i!=j and self.together(x,self.p[i])
                      and j in self.kin(self.p[i]) and (i,j) not in self.forgotten),0)
        trust=x.traits[1]+visits+2*(mode=='meeting')+5*bool(witness)
        why=('believe' if witness or trust>=11 else 'new' if trust>=8 and mode=='meeting'
             else 'ask' if trust>=5 else 'impostor')
        if mode=='restore':
            why='remember'
        n=self.record('recognition_choice',x.id,j,witness,why=why,refs=because(
            (old,'forgot'),(cause,'contact'),(self.beliefs.get(pair),'prior')),mode=mode,visits=visits)
        self.beliefs[pair]=n
        if why in ('ask','impostor'):
            if why=='impostor':
                self.feel(x.id,j,'hatred',15,n)
            return False
        del self.forgotten[pair]
        self.excluded.discard(pair)
        self.relearned[pair]=n
        self.feel(x.id,j,'friendship',45 if why!='new' else 20,n)
        return True

    def hear(self,x,m):
        if getattr(self,'stage',0)>=38 and x.id in self.stone:
            if m.channel!='witness':
                self.record('undelivered_news',m.speaker,x.id,why='stone',loc=x.home,
                            refs={m.last:'chain'},fact=m.fact)
            return
        if self.log[m.fact].kind=='seek_contact':
            self.recognize(x,m.speaker,m.last,'letter')
            return
        if m.channel=='letter' and not self.recognize(x,m.speaker,m.last,'letter'):
            return
        super().hear(x,m)

    def propose(self,x,z,a,danger,fee):
        if (z.id,x.id) in self.forgotten and self.together(x,z):
            if not self.recognize(z,x.id,a.vow,'request'):
                return False,0,0,0,True
        return super().propose(x,z,a,danger,fee)

    def seek_contact(self):
        for (i,j),n in list(self.forgotten.items()):
            x,y=self.p[i],self.p[j]
            if not x.alive or not self.local(y,y.home) or not self.adult(y):
                continue
            if self.together(x,y):
                self.recognize(x,j,n,'meeting')
            elif not self.ban(j,'letter') and (i in self.kin(y) or i in y.friends):
                m=self.record('seek_contact',j,i,why='letter',refs={n:'lost'})
                self.send(Message(m,'letter',y.home,i,x.clan,j,j),1)

    def restore(self,spirit,x):
        n=super().restore(spirit,x)
        if n and self.log[n].kind=='restore':
            source=link(self.log[n],'cause')
            for (i,j),m in list(self.forgotten.items()):
                if i==x.id and self.log[m].delta.get('source')==source:
                    self.recognize(x,j,n,'restore')
        return n

    def ask_dead(self):
        # Просьба возможна только при настоящей встрече у доступной могилы.
        # Тело остаётся мёртвым. Память не начинает новую биографию.
        for x in list(self.p.values()):
            if x.beast or not x.alive or self.profession(x)!='necromancer' or not self.can_bind(x):
                continue
            for i in list(self.burials[x.home]):
                if not self.available_grave(i,x.home):
                    continue
                past=self.departed.get(i)
                if not past:
                    continue
                y=self.p[i]
                j=next((k for k in past['family']+past['friends'] if k!=x.id
                    and (k,i) not in self.requests_dead and (k,i) not in self.forgotten
                    and self.together(x,self.p[k]) and self.adult(self.p[k])
                    and x.id not in self.p[k].enemies
                    and self.p[k].values['family']+3*self.p[k].traits[1]>=70),0)
                if not j:
                    continue
                self.requests_dead.add((j,i))
                requester=self.p[j]
                m=self.record('ask_raise',j,x.id,i,why='family' if j in past['family'] else 'friend',
                              refs={past['death']:'dead'})
                if j in x.enemies or x.values['knowledge']+x.traits[1]*4<45:
                    self.record('deny_raise',x.id,j,i,why='refusal',refs={m:'plea'})
                    continue
                n=self.bind(x,i,m)
                if not n:
                    continue
                if self.stage>=34:
                    self.cost34(requester,x,y,past,m,n)
                    break
                killer=past['killer']
                # Проситель получает ответ, хотя распоряжаться мертвецом
                # продолжает поднявший. Цена оплачивается действием.
                creditor=next((k for k in y.debts if k!=j and k in self.p
                               and self.together(requester,self.p[k])),0)
                if killer and killer!=j and self.p[killer].alive and requester.known.get(i,(0,))[0]==killer:
                    why='revenge'
                    other=killer
                elif creditor and self.budget(requester)>0:
                    why='arrears'
                    other=creditor
                elif j in past['grudges'] or (i,j) in self.forgotten:
                    why='stranger'
                    other=i
                elif past['vow'] and self.log[past['vow']].b not in (0,j):
                    why='unfinished'
                    other=self.log[past['vow']].b
                elif j in past['children'] and self.budget(requester)>=self.d.JOB_PAY:
                    # Поднятый родитель требует оплатить своё содержание.
                    why='upkeep'
                    other=x.id
                elif j in past['friends'] and j not in past['family']:
                    why='estranged'
                    other=i
                else:
                    why='service'
                    other=x.id
                price=self.record('return_cost',j,i,other,why=why,refs=because(
                    (m,'request'),(n,'binding'),(past['vow'],'past'),(past['death'],'death')))
                if why=='revenge':
                    self.aim(requester,'avenge',killer,i,price,78)
                    self.feel(j,killer,'hatred',55,price)
                elif why in ('arrears','upkeep'):
                    amount=self.d.JOB_PAY
                    if why=='arrears':
                        amount,proof=y.debts[other]
                        self.log[price].refs[proof]='debt'
                    paid=min(self.budget(requester),amount)
                    self.log[price].delta['paid']=paid
                    self._move_cash(requester,self.p[other],price,paid)
                elif why=='estranged':
                    requester.friends.pop(i,None)
                    self.feel(j,i,'friendship',-75,price)
                    self.release_body(i,price,'rest')
                elif why=='stranger':
                    self.feel(j,x.id,'hatred',70,price)
                    self.release_body(i,price,'rest')
                elif why=='unfinished':
                    # Проситель отдаёт время разбору оставленного дела.
                    requester.blocked=max(self.t+2,requester.blocked)
                    self.log[price].delta['until']=requester.blocked
                else:
                    self.feel(j,x.id,'hatred',50,price)
                break

    def life_month(self):
        if self.day%SEASON==0:
            self.study_hexes()
            self.ask_dead()
        if self.day%YEAR==0:
            self.seek_contact()
        super().life_month()

    def curse_for(self,x,pool=CURSES):
        # Ограничиваем только неприменимые чары, не каталог. В остальных
        # случаях предпочтение редким видам среди подходящих этому человеку.
        trade=x.career.trade
        combat=bool(x.hero.rank or x.enemies or x.service)
        family=bool(self.kin(x))
        funds=bool(self.budget(x))
        checks=dict(dust=trade=='forging' or self.profession(x)=='cook',cold=trade=='forging',
            hiccup=trade in ('song','scout'),debt=bool(x.debts or x.id in self.liens),
            grudge=bool(x.enemies),rust=bool(x.equipment.get('weapon') and combat),
            silk=bool(x.equipment.get('armor') and combat),bell=combat,
            widow=not x.spouse,dread=bool(x.spouse or x.id in self.loves),
            door=bool(family or x.friends),echo=bool(x.friends),wax=family,oath=family,
            ink=trade=='letters' or family,bare=self.mode(x,'hunt')=='horse',
            honest=bool(x.enemies or x.id in self.secrets),years=x.taboo!='truth',
            liar=x.taboo!='truth',herd=combat or trade in ('hunting','scout'),
            silver=funds,turnips=funds,guest=funds,ashes=funds,tithe=funds)
        valid=[key for key in pool if checks.get(key,True)]
        return min(valid,key=lambda k:self.awarded[k]+self.rites.random()*2)

    def hex_person(self,x,source):
        # Новые чары в одной деревне — не чаще раза за десятилетие.
        # Передача чар убийце живёт по отдельному старому правилу.
        if (x.beast or not self.adult(x) or self.day-self.last_hex.get(x.home,-10*YEAR)<10*YEAR
            or any(self.p[i].home==x.home for i in self.hexes)):
            return
        n=super().hex_person(x,source)
        if n:
            self.last_hex[x.home]=self.day
        return n

    def study_hexes(self):
        # Для частного лечения мастер должен разобраться в проявлениях.
        # Собирает записи по сезонам, передаёт следующему. Для обычных
        # чар нужно девять наблюдений (два годовых цикла и повтор), для запечатанных — двенадцать.
        for i,n in list(self.hexes.items()):
            x=self.p[i]
            if not self.local(x,x.home) or self.can_lift(i,n):
                continue
            z=next((self.p[j] for j in self.targets(x.home) if j!=i and
                self.p[j].career.trade in ('magic','medicine','letters') and
                self.can_work(self.p[j]) and i not in self.p[j].enemies),None)
            if not z:
                continue
            count,old=self.observations.get(n,(0,0))
            proof=self.record('observe_hex',z.id,i,why=self.log[n].delta['trouble'],
                refs=because((n,'hex'),(old,'notes'),(z.career.last,'training')),seasons=count+1)
            self.observations[n]=count+1,proof

    def can_lift(self,i,n):
        # Амулет даёт мастеру образец защиты для сравнения. Сильное
        # общее заклинание требует только одного местного свидетельства.
        notes=self.observations.get(n,(0,0))[0]
        need=12 if super().bound_hex(n) else 9
        if 'ward' in self.p[i].goods:
            need=3
        return (self.hexes.get(i)==n and self.local(self.p[i],self.p[i].home)
                and notes>=need)

    def cleanse_region(self,i,n):
        return (self.hexes.get(i)==n and self.local(self.p[i],self.p[i].home)
                and n in self.observations)

    record_kinds={'cleanse','form_change'}

    def after_record(self,e):
        if e.kind=='form_change':
            if e.a in self.lessons:
                self._interrupt(self.p[e.a],e.id)
        elif e.kind=='cleanse':
            proof=self.observations.get(link(e,'cause'))
            if proof:
                e.refs[proof[1]]='notes'

    def bound_hex(self,source):
        return super().bound_hex(source) or not self.can_lift(self.log[source].a,source)

    def consent(self,x,o,healer,a):
        # Процент — свойство пересадки, не желаемого исхода истории.
        # Если занято место дракона или тело уже меняется, риска нет.
        pair=x.id,o.id
        if pair in self.consents:
            return self.log[self.consents[pair]].delta['accept']
        risk=1 if o.kind=='hoard' else 30
        if x.id in self.morphs or o.kind=='hoard' and (self.p[self.wyrm].alive or
                any(m.kind=='hoard' for m in self.living_forms.values())):
            risk=0
        benefit=x.values['adventure']+4*x.traits[0]+25*bool(a)
        accept=benefit>=risk+x.values['family']//3
        choice={}
        if self.stage>=31:
            accept,choice=self.graft_choice31(x,healer,benefit,risk)
        self.consents[pair]=self.record('graft_choice',x.id,healer.id,why=o.kind,
            refs=because((o.last,'organ'),(a.vow if a else 0,'wish')),risk=risk,accept=accept,**choice)
        return accept

    def graft_received(self,x,kind,n):
        event=self.log[n]
        choice=self.consents[x.id,event.delta['organ']]
        event.refs[choice]='consent'
        risk=self.log[choice].delta['risk']
        roll=self.rites.randrange(100)
        event.delta.update(risk=risk,roll=roll)
        if roll<risk:
            super().graft_received(x,kind,n)

    def transformed(self,x):
        m=self.living_forms.get(x.id)
        return bool(m and m.changed and self.home_leave.get(x.id,0)<=self.day)

    def instinct(self,x,m):
        super().instinct(x,m)
        # Только при настоящем голоде дома и наличии близкого. Исключение
        # на сезон, затем опять логово. Старая профессия не исчезла.
        hunger=self.s[x.home].famine
        if hunger and x.traits[1]>=8 and self.day-self.log[hunger].day<SEASON:
            j=next((i for i in m.past['family'] if self.together(x,self.p[i])),0)
            if j:
                self.home_leave[x.id]=self.day+SEASON
                self.form_fact(m,'form_visit',x.id,j,hunger,until=self.day+SEASON)

    def _school_year(self,x):
        if not self.transformed(x):
            super()._school_year(x)

    def can_work(self,x):
        return not self.transformed(x) and super().can_work(x)

    def decide(self,x):
        if not self.transformed(x):
            return super().decide(x)

    def options(self,x,g,near):
        for option in super().options(x,g,near):
            _,act,b,_=option
            if act in ('marry','study','serve') and b in self.p and self.transformed(self.p[b]):
                continue
            yield option

    def apprentice(self,x,y,reason,cause=0):
        if not self.transformed(x):
            return super().apprentice(x,y,reason,cause)
