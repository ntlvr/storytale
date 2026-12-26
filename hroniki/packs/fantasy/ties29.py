"""Мир 29. Связываем уже известные свойства ремёсел, повадки, личные
счета и цены. Вход — живая опасность или просьба существа. Выход —
поступок с затратами и подтверждённый результат в обычной симуляции.
Здесь нет таблицы сюжетов и соответствий профессия — противник.
"""
from collections import defaultdict
from engine.model import because
from engine.runtime import YEAR,SEASON
from .bestiary import SPECIES
from .people27 import link

# Две склонности у вида. У конкретного существа выбор зависит от нрава
# и последнего удовлетворённого желания. Свойства ремесла независимы.
WANTS=dict(hoard=('meal','fame'),frost=('quiet','shelter'),troll=('company','meal'),
           spider=('nest','quiet'),wood_spirit=('quiet','music'),basilisk=('company','quiet'),
           ghoul=('meal','shelter'),skeleton=('fame','company'),firebird=('music','nest'),
           dryad=('nest','music'),guardian=('company','fame'),ember=('nest','shelter'),
           spirit=('fame','music'),herd=('quiet','meal'),ogre=('meal','company'),
           devil=('fame','company'),wolf=('meal','shelter'))
SKILLS=dict(food=('meal',),hunting=('meal','quiet'),song=('music','fame','company'),
            letters=('fame','company'),stone=('shelter','quiet'),cloth=('nest','quiet'),
            timber=('nest','shelter'),pottery=('nest',),guard=('quiet',),horses=('company',),
            scout=('quiet','shelter'),medicine=('company',),trade=('meal','company'),
            forging=('shelter',),mining=('shelter',))
# Подделка следа, приманка или чучело решают задачу ненадолго.
FAKE=dict(meal='bait',company='dummy',nest='dummy',shelter='dummy',quiet='track',fame='rumour',music='echo')


class Ties:
    def __init__(self,seed,**kw):
        self.desires={}
        self.grants={}
        self.incidents29={}
        self.visits29={}
        self.debts29=defaultdict(dict)
        self.teachers29={}
        self.reputation29={}
        super().__init__(seed,**kw)

    record_kinds={'peril','attack','graduation','family_loaf','spare','pulled_out','release',
                  'ransom','aid','hero_oath','treat','inherit','judgement','risk','kept_word','legend_told','legend_reclaimed','broken_word'}

    def after_record(self,e):
        i,j,k=e.a,e.b,e.kind
        if k in ('legend_told','legend_reclaimed'):
            # Песня может уйти из репертуара, слушатель всё ещё помнит,
            # кому приписывали поступок. Исправление меняет это мнение.
            hero=e.delta['credit']
            if hero!=j and not self.p[hero].beast:
                self.reputation29[j,hero]=e.id
            return
        if k=='broken_word':
            if e.delta['deliberate']:
                self.wronged[j][i]=e.id
            return
        if k=='peril':
            self.incidents29[i]=e.id
            return
        if k=='attack' and j in self.desires:
            self.wronged[j][i]=e.id
            grant=self.grants.get(j)
            if grant and self.log[grant].a==i:
                self.grants.pop(j)
                self.record('accord_broken',j,i,why='attack',refs={grant:'help',e.id:'betrayal'})
            return
        if k=='risk':
            if 'obligation' in e.delta:
                e.refs.setdefault(e.delta['obligation'],e.delta['influence'])
            return
        if k=='judgement':
            proof=self.debts29.get(i,{}).get(j)
            if self.stage>=34 and self.memory34(self.p[i],j)[1]<=0:proof=0
            if proof and 'spare' in e.delta['scores']:
                e.refs[proof]='obligation'
                if e.why=='spare':
                    del self.debts29[i][j]
            return
        if k=='graduation':
            self.teachers29[i,e.delta['key']]=e.id
            self.debts29[i].setdefault(j,e.id)
            return
        if k=='inherit':
            # Наследник получает и просьбу умершего позаботиться о том,
            # кому тот обязан. Денежного долга в кошельке это не создаёт.
            for helper,proof in list(self.debts29.pop(j,{}).items()):
                if helper!=i and self.p[helper].alive and helper not in self.debts29[i]:
                    self.debts29[i][helper]=self.record('old_obligation',i,helper,j,why='inherit',
                        refs={proof:'service',e.id:'estate'})
            return
        if k=='hero_oath' and e.why!='spare' or k=='attack':
            return
        j=e.delta.get('free') or j
        if self.stage>=34 and k=='aid' and (proof:=self.debt34(i,j)):
            # Возврат услуги не порождает встречного долга.
            e.delta['obligation']=proof
            e.refs[proof]='obligation'
            del self.debts29[i][j]
            return
        if i and j and i!=j and not self.p[i].beast and not self.p[j].beast:
            self.debts29[j].setdefault(i,e.id)

    def mercy_scores(self,x,y,scores):
        super().mercy_scores(x,y,scores)
        if 'spare' in scores and y.id in self.debts29.get(x.id,{}) and (
                self.stage<34 or self.memory34(x,y.id)[1]>0):
            # Долг весит примерно как дружба. Даже вместе они не всегда
            # пересилят мстительность. При пощаде долг считается оплаченным.
            scores['spare']+=6+x.traits[1]//2

    def resolve_limit(self,x,y,act,ward,limit,data):
        limit=super().resolve_limit(x,y,act,ward,limit,data)
        old=self.debts29.get(x.id,{}).get(ward)
        if ward and act in ('join','aid','save') and (x.id,ward) not in self.forgotten:
            # Услуга важнее пересказа. Память о прямой обиде влияет
            # в другую сторону. При конфликте важен последний поступок.
            injury=self.wronged.get(x.id,{}).get(ward,0)
            song=self.reputation29.get((x.id,ward))
            if injury>(old or 0):
                data.update(obligation=injury,influence='injury',prior_limit=limit)
                return min(.99,limit+.08)
            if old:
                data.update(obligation=old,influence='obligation',prior_limit=limit)
                return max(.025,limit-.08)
            if song:
                data.update(obligation=song,influence='reputation',prior_limit=limit)
                return max(.025,min(.99,limit+(-.04 if self.log[song].delta['win'] else .04)))
        return limit

    def hunger_check(self,source):
        # Долг даёт повод купить хлеб даже прежнему врагу. Не засчитываем
        # спасение от голода без оплаты. Еду получает только присутствующий.
        for x in self.relief_queue(source):
            price=self.price(x,'buy')
            if x.money>=price:
                continue
            for j in self.targets(x.home):
                old=self.debts29.get(j,{}).get(x.id)
                if not old:
                    continue
                y=self.p[j]
                if (not self.adult(y) or y.food or self.budget(y)<price or self.transformed(y)
                    or (j,x.id) in self.forgotten or not self.together(x,y)):
                    continue
                if y.values['justice']+5*y.traits[1]<40+5*y.traits[2]-self.regard(j,x.id):
                    continue
                y.spend(price)
                x.food=0
                self.debts29[j].pop(x.id)
                n=self.record('return_service',j,x.id,why='food',refs={old:'obligation',source:'hunger'},
                            paid=price,enemy=x.id in y.enemies)
                self.feel(x.id,j,'gratitude',45,n)
                break
        super().hunger_check(source)

    def desire(self,x):
        previous=self.desires.get(x.id)
        grant=self.grants.get(x.id)
        if previous and (not grant or self.log[grant].id<previous or self.peace(x)):
            return previous
        options=WANTS.get(x.beast,('company','quiet'))
        # Удовлетворённое существо может снова захотеть того же.
        # Только обман делает его подозрительным к следующему дарителю.
        first=bool(x.traits[2]+x.traits[0]>=9)
        wish=options[int(first)]
        if grant and self.log[grant].why=='trick':
            liar=self.log[grant].a
            found=self.record('see_through',x.id,liar,why=self.log[grant].delta['gift'],
                              refs={grant:'deception'})
            self.wronged[x.id][liar]=found
        if grant and self.log[grant].why!='trick' and x.traits[1]<5:
            wish=options[1-options.index(self.log[previous].why)] if self.log[previous].why in options else wish
        n=self.record('creature_wish',x.id,why=wish,refs=because((grant,'last_gift'),
            (self.incidents29.get(x.id),'peril')) ,species=x.beast)
        self.desires[x.id]=n
        return n

    def peace(self,x):
        n=self.grants.get(x.id)
        if n and self.log[n].delta['until']>self.day and self.log[n].loc==x.home:
            return n
        return 0

    def honour(self,x):
        n=self.peace(x)
        if not n or x.beast in ('skeleton','firebird','guardian','herd'):
            return False
        gift=self.log[n]
        if x.beast=='frost' and self.t%4!=3:
            return False
        self.record('keep_peace',x.id,gift.a,why=gift.delta['need'],refs={n:'accord'},
                    place=x.home,species=x.beast)
        return True

    def safe_route(self,x,y,dest,d,previous):
        n=self.peace(x)
        if not n or not self.present(x.id):
            return False
        if x.beast=='troll':
            if y.service and y.service==self.g[y.clan].ruler:
                return False
            saved=d.level if y.money>=d.level else 0
        elif x.beast=='spider':
            if (self.lit(x.home) or previous.kind=='awaken' or 'ward' in y.goods
                or y.career.trade=='hunting' and y.career.rank>=50):
                return False
            saved=0
        elif x.beast=='wood_spirit':
            if d.edge!=dest or 'truth' in y.goods or y.career.trade in ('timber','scout'):
                return False
            saved=0
        else:
            return False
        self.record('safe_road',y.id,x.id,why=x.beast,refs={n:'accord'},saved=saved,dest=dest)
        return True

    def can_ambush(self,beast):
        return not self.peace(beast) and super().can_ambush(beast)

    def collect_dues(self,d):
        if not self.peace(self.p[d.who]):
            super().collect_dues(d)

    def offers29(self,x,h,wish,peril):
        # Отдать припасы, потратить рабочую смену, рискнуть обманом или
        # предложить общество. Инициатива и согласие оцениваются отдельно.
        c=h.career
        i=h.id
        old=self.wronged[x.id].get(i)
        _,friends,_=self.familiars.get(('creature',x.id),('',{},0))
        trust=(20 if i in friends else 0)-(40 if old else 0)
        interest=h.values['justice']//3+3*h.traits[0]+trust
        if peril and (peril.b==i or peril.b in self.kin(h)):
            interest+=22
        if interest<35 or self.budget(h)<self.d.LOAF:
            return
        if wish in SKILLS.get(c.trade,()) and c.rank>=15 and (wish!='music' or not self.ban(i,'song')):
            yield interest+c.rank//3,'craft',wish,self.d.LOAF
        if (wish in ('company','quiet','fame') and h.traits[1]>=6 and not self.ban(i,'company')
            and 'voice' not in self.scars.get(i,{})):
            yield interest+h.traits[1]*2,'accord',wish,self.d.LOAF
        if wish=='meal' and self.budget(h)>=3*self.d.LOAF and not h.food:
            yield interest+h.traits[1],'gift',wish,3*self.d.LOAF
        if (peril and h.intellect>=7 and h.traits[2]>=6 and not self.ban(i,'lie')
            and h.taboo!='truth' and h.intellect>max(x.traits[1],x.traits[3]) and not old):
            yield interest+2*h.intellect,'trick',FAKE[wish],self.d.LOAF

    def negotiate(self,x,want):
        i=x.id
        wish=self.log[want].why
        event=self.incidents29.get(i,0)
        peril=self.log[event]
        if (not self.local(x,x.home) or self.peace(x) or self.day<self.visits29.get(i,0)
            or not self.service_ready(i)):
            return
        # Не приписываем решённую беду мирному знакомству и не лечим
        # вчерашнюю беду в совсем другом селении.
        if i in self.dangers and x.beast not in ('skeleton','firebird','guardian','herd') and (not peril or peril.loc!=x.home or self.day-peril.day>YEAR):
            return
        if self.grants.get(i,0)>event and peril:
            return
        self.visits29[i]=self.day+(YEAR if peril else 4*YEAR)
        bids=[]
        for j in self.targets(x.home):
            h=self.p[j]
            if (not self.can_work(h) or not self.service_ready(j) or h.food or h.blocked>self.t
                or self.guarding(h) or j in self.captain or not self.together(x,h)):
                continue
            for score,method,gift,price in self.offers29(x,h,wish,peril):
                bids.append((score,j,method,gift,price))
        if not bids:
            return
        score,j,method,gift,price=(self.local_bid(x,want,bids) if hasattr(self,'local_bid')
                                  else max(bids,key=lambda t:t[0]))
        h=self.p[j]
        past=self.wronged[i].get(j)
        key=('creature',i)
        talent,allies,last=self.familiars.get(key,('',{},0))
        ally=allies.get(j)
        craft=method=='craft'
        teacher=self.teachers29.get((j,self.profession(h))) if craft else 0
        # Еда и предметы требуют материалов. Разговор тоже занимает время.
        h.spend(price)
        self.leases[j]=self.day+SEASON
        h.blocked=max(h.blocked,self.t+1)
        offer=self.record('beast_offer',j,i,why=method,refs=because((want,'wish'),(event,'threat'),
            (h.career.last if craft else 0,'practice'),(teacher,'lesson'),(ally,'friend'),(past,'injury')),
            gift=gift,paid=price,trade=self.profession(h),skill=h.career.rank,need=wish)
        # Недоверие к прежнему обидчику, дружба, удаль и цена уступки.
        willing=score+10*bool(ally)-20*bool(past)
        demand=38+3*x.traits[3]+3*self.dangers[i].level if i in self.dangers else 40+2*x.traits[3]
        judgement=0
        if hasattr(self,'judge_offer'):
            willing,judgement=self.judge_offer(x,h,offer,willing,demand)
        if willing<demand:
            self.record('beast_refusal',i,j,why='offer',refs=because((offer,'offer'),
                        (judgement,'judgement')),job=wish,
                        value=willing,demand=demand)
            return
        # Обман действует два сезона, договор от года до трёх. Уже
        # совершённое нападение никто не отменяет.
        duration=2*SEASON if method=='trick' else YEAR*(1+int(bool(ally))+int(craft))
        n=self.record('accord',j,i,why=method,refs=because((offer,'offer'),(event,'threat'),(want,'wish'),
                      (judgement,'judgement')),
            gift=gift,need=wish,trade=self.profession(h),species=x.beast,until=self.day+duration,
            value=willing,demand=demand)
        self.grants[i]=n
        self.leases[i]=self.day+SEASON
        if method!='trick':
            allies[j]=n
            self.familiars[key]=talent,allies,n
            self.wronged[i].pop(j,None)
        if peril:
            # Освобождают только присутствующего собственного пленника.
            captive=next((self.p[a] for a in self.captives if self.p[a].prisoner==i
                          and self.p[a].home==x.home),None)
            if captive:
                m=self.record('pardon_captive',i,captive.id,j,why=wish,free=captive.id,
                    refs={n:'accord',captive.capture:'cell'})
                self.release(captive,m)
                self.debts29[captive.id][j]=m
            if x.home in self.ice and self.ice[x.home][0]==i:
                self.thaw(x.home,n)

    def beast_season(self):
        # Договариваются до новой вылазки. Мирный дух может стать
        # знакомым мастера и потом принять его заказ через обычные торги.
        for i in dict.fromkeys([*self.dangers,*self.wild,*(x.id for x in self.groves),
                                self.devil.id if self.devil else 0,
                                self.fairy_ogre.id if self.fairy_ogre else 0]):
            x=self.p.get(i)
            if x and x.alive and x.beast and self.present(i):
                want=self.desire(x)
                if x.beast in ('devil','dryad') and x.wake>self.day:
                    continue
                if x.beast in ('ember','spirit') and x.wake>self.t:
                    continue
                self.negotiate(x,want)
        super().beast_season()
