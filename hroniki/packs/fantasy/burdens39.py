"""Решения после совершившегося чуда. Здесь нет генератора случайных чисел."""
from engine.model import because
from engine.runtime import YEAR, SEASON
from .binding21 import SEALED
from .people27 import link
from .troubles import HARMS


# Польза от беды -> кому она нужна и насколько (очки той же шкалы, что в reasons39).
GAINS = dict(
    force=lambda w,x: x.values['adventure']//2+4*x.traits[0]+20*bool(x.enemies),
    truth=lambda w,x: 0 if 'voice' in w.scars.get(x.id,{}) else x.values['justice']//2+x.leadership//2+16*bool(x.service),
    guile=lambda w,x: x.values['wealth']//3+3*x.traits[2]+15*bool(x.plots),
    time=lambda w,x: x.values['immortality']//2+30*(x.fear=='death')+w.age_years(x)//3,
    food=lambda w,x: 55*bool(x.food)+x.values['family']//4,
    daring=lambda w,x: x.values['adventure']//2+5*x.traits[0],
    beasts=lambda w,x: x.career.rank if x.career.trade in ('hunting','horses') else 10*(x.odd=='beast'),
    company=lambda w,x: x.values['fame']//2+x.charm//2 if x.odd=='crowd' or x.charm>=60 else 0,
    rescue=lambda w,x: x.values['family'] if any(w.p[j].prisoner for j in w.kin(x)) else 0,
    frost=lambda w,x: x.career.rank if x.career.trade=='food' else 0,
    healing=lambda w,x: x.career.rank if x.career.trade=='medicine' else 0,
    veil=lambda w,x: 12*len(x.enemies)+15*bool(x.plots)+4*x.traits[2] if x.enemies or x.plots or x.traits[1]<=3 else 0,
    dread=lambda w,x: x.values['authority']//2+12*bool(x.enemies)+2*x.traits[3],
    solitude=lambda w,x: 60*(x.odd=='lone')+x.values['knowledge']//3*(x.career.trade in ('letters','magic')),
    road=lambda w,x: x.values['freedom']//2+20*(x.career.trade in ('trade','scout')),
    night=lambda w,x: x.values['wealth']//2+20*(x.career.trade in ('guard','letters','food')),
    calm=lambda w,x: 55 if x.career.trade in ('mining','forging','timber') else 0,
    alarm=lambda w,x: 55 if x.career.trade=='guard' or w.guarding(x) else 0)
# Кому из соседей такая польза пригодится за деньги (ответ hire в respond39).
HIRES = dict(
    force=lambda z: z.enemies or z.food, truth=lambda z: z.debts or z.plots, guile=lambda z: z.debts or z.plots,
    veil=lambda z: z.plots or z.enemies, dread=lambda z: z.enemies or z.debts, daring=lambda z: z.enemies,
    beasts=lambda z: z.career.trade in ('hunting','horses','food'), frost=lambda z: z.career.trade in ('food','trade'),
    healing=lambda z: z.hurt, night=lambda z: z.career.trade in ('guard','trade','food'),
    road=lambda z: z.career.trade=='trade', calm=lambda z: z.career.trade in ('mining','forging'),
    alarm=lambda z: z.service or z.enemies, company=lambda z: z.career.trade in ('food','song'))


class Burdens:
    def __init__(self,*a,**kw):
        self.pending39 = {}
        self.stance39 = {}
        self.veil39 = {}
        self.pursuit39 = {}
        self.refused39 = {}
        self.resettle39 = {}
        self.favours39 = {}
        self.care39 = {}
        self.clinic39 = set()
        self.consequence39 = {}
        self.shunned39 = {}
        super().__init__(*a,**kw)

    record_kinds = {'hex','maim','form_change','disfigured','soul_taken','attack','arrive','harm_choice','harm_effect'}

    def after_record(self,e):
        if e.kind in ('harm_choice','harm_effect'):
            n=e.delta.get('source')
            if (n and n not in self.consequence39 and self.log[n].kind=='hex'
                    and e.why in ('forget','beast','miss_work','reject','convert','discard','burn','withdraw')
                    and (e.why!='beast' or e.b) and self.stance39.get(n) in ('endure','use','hide')):
                self.consequence39[n]=e.id
                self.pending39[n]=e.a
            return
        if e.kind=='arrive':
            if e.why=='consult39':
                n=link(self.log[e.delta['journey']],'hex')
                x=self.p[e.a]
                self.treat39(x,n,x,e.id)
            return
        if e.kind=='attack':
            n=self.pursuit39.get((e.a,e.b))
            if n:
                e.refs[n]='grievance'
            for i in (e.a,e.b):
                n=self.hexes.get(i)
                if n and self.log[n].delta['trouble']=='moon' and self.stance39.get(n)=='use':
                    e.refs[n]='strength'
            return
        self.pending39[e.id]=e.b if e.kind=='soul_taken' else e.a

    def life_month(self):
        super().life_month()
        for n,i in list(self.pending39.items()):
            e,x=self.log[n],self.p[i]
            latest=self.consequence39.get(n,n)
            if (not x.alive or self.day-self.log[latest].day>YEAR or
                    e.kind=='hex' and self.hexes.get(i)!=n or
                    e.kind=='maim' and self.scars.get(i,{}).get(e.delta['loss'])!=n or
                    e.kind=='soul_taken' and self.souls.get(i)!=n):
                del self.pending39[n]
                continue
            if not self.local(x,x.home) or i in self.stone or i in self.beast_nights:
                continue
            del self.pending39[n]
            if e.kind=='soul_taken':
                self.soul39(x,n)
            elif e.kind=='form_change':
                # Человек больше не распоряжается деньгами и не ищет работу.
                self.respond39(x,n,'beast','changed')
            elif not x.beast and self.adult(x):
                self.choose39(x,e)

    def gain39(self,x,key):
        """Сколько пользы x видит в беде key: польза записана в данных (Harm.boon),
        а нужна ли она именно ему, решают GAINS. 0 — пользы нет."""
        rule=GAINS.get(HARMS[key].boon) if key in HARMS else None
        return max(0,rule(self,x)) if rule else 0

    def strength(self,x):
        base=super().strength(x)
        n=self.hexes.get(x.id)
        # Оставивший волчью силу сознательно зовёт её в бою. Ночная
        # форма уже сильнее обычной сама по себе.
        if (n and self.log[n].delta['trouble']=='moon' and not x.beast
                and self.stance39.get(n)=='use'):
            # В ConsequenceMixin сила любого проклятого уже умножена на .72.
            # Заменяем этот штраф волчьим преимуществом.
            return base*1.25/.72
        return base

    def regard(self,i,j):
        base=super().regard(i,j)
        n=self.hexes.get(j)
        if (n and self.stance39.get(n)=='use' and self.log[n].delta['trouble']=='honest'
                and 'voice' not in self.scars.get(j,{}) and not self.ban(j,'speech')
                and j not in self.p[i].enemies and self.together(self.p[i],self.p[j])):
            return base+4
        return base

    def options(self,x,g,near):
        hiding=self.veil39.get(x.id,0)>self.day
        for score,act,b,goal in super().options(x,g,near):
            if hiding and act in ('marry','serve','trade','study'):
                continue
            yield score,act,b,goal

    def choice_sources39(self,x,n):
        e=self.log[n]
        # Только непосредственный нападавший. Слух, врач или владелец
        # участка не становятся виновными из-за совпадения места.
        j=link(e,'cause')
        for _ in range(4):
            if not j:
                break
            z=self.log[j]
            if z.kind in ('peril','attack','fiend') and z.b==x.id and z.a!=x.id:
                return z.a,j
            j=link(z,'blow') or link(z,'cause') or link(z,'contest')
        return 0,0

    def route39(self,x):
        if (self.ruler(x.id) or self.guarding(x) or x.service or x.id in self.current
                or x.id in self.captain or self.ban(x.id,'depart') or x.id in self.teams
                or self.ban(x.id,'walk') or x.id in self.lessons):
            return 0
        for site in self.s[x.home].links:
            if site in self.lairs or self.s[site].famine or not self.targets(site):
                continue
            days,path=self.itinerary(x,x.home,site,self.mode(x,'refuge39'))
            if path and self.provisions(x,days)<=self.budget(x):
                return site
        return 0

    def settle39(self,x,trip,arrival):
        n=self.resettle39.pop(trip.start)
        m=self.record('move',x.id,why='refuge',refs={arrival:'arrival',n:'reason'},
                      dest=x.home,origin=trip.origin)
        self.move(x,x.home,m)
        self.wakeup(x)

    def pursue39(self,x,y,n):
        if (not y.alive or x.id==y.id or not y.beast or y.id not in self.dangers
                or self.ban(x.id,'attack') or self.ruler(x.id) or x.simple
                or any(g.key=='hunt' and g.b==y.id and not (g.end or g.cancelled) for g in x.goals)):
            return False
        g=self.aim(x,'hunt',y.id,0,n,65+x.values['justice']//3)
        if not g:
            return False
        self.pursuit39[x.id,y.id]=n
        x.enemies[y.id]=n
        self.consider(x,'hunt',n,32,g)
        self.wakeup(x)
        return True

    def choose39(self,x,e):
        i,n=x.id,e.id
        key=e.delta.get('trouble','disfigured')
        harm=HARMS.get(key)
        v=x.values
        work=bool(harm and x.career.trade in harm.trade)
        threat=key in ('moon','sleepwalk','grudge','liar','mirror','dread')
        visible=threat or key in ('silk','herd','shadow','face','disfigured','hand','leg','eye','sight')
        shame=(v['fame']+v['authority'])//3+15*(x.fear=='creature')
        culprit,proof=self.choice_sources39(x,n)
        gain=self.gain39(x,key)
        scores={'endure':36+x.traits[1]*2+v['wealth']//8}
        if e.kind=='hex' or work or key in ('hand','leg','sight','magic','voice'):
            scores['cure']=26+v['freedom']//3+26*work+12*threat+10*bool(x.food)
        event=self.consequence39.get(n)
        if event and 'cure' in scores:
            # Реально потерянная работа или вред близкому ценятся иначе,
            # чем предполагаемая опасность сразу после проклятия.
            lost=self.log[event]
            close=lost.b in self.kin(x)
            scores['cure']+=(v['family'] if close else v['freedom'])//4+10
            if close:
                gain-=v['family']//3
        if gain>0:
            scores['use']=gain
        if key in ('tithe','guest','ashes','silver') and self.budget(x)>=4*self.d.JOB_PAY:
            # Тратить будущие деньги заранее нельзя. Распоряжается
            # только своей наличностью и только в пользу знакомого.
            custodian=next((self.p[j] for j in self.kin(x) if self.adult(self.p[j])
                and self.local(self.p[j],x.home) and j not in self.stone and (i,j) not in self.excluded
                and not self.ban(j,'money') and j not in x.enemies),None)
            if custodian:
                scores['entrust']=v['wealth']//2+v['family']//3+2*x.traits[1]
        if visible and not (x.service or self.ruler(i) or i in self.current or self.guarding(x)):
            scores['hide']=shame+min(15,len(self.kin(x))*3)
            if (threat or x.enemies or key=='disfigured') and (site:=self.route39(x)):
                scores['leave']=v['freedom']//2+v['adventure']//3+12*bool(x.enemies)-12*bool(x.spouse)
        if (culprit and culprit in self.dangers and self.p[culprit].alive and
                not self.ban(i,'attack') and not x.simple and not self.ruler(i)):
            scores['revenge']=v['justice']//2+4*x.traits[0]+15*(x.odd=='feud')
        near=[self.p[j] for j in self.targets(x.home) if j!=i and self.adult(self.p[j]) and self.together(x,self.p[j])
              and not self.transformed(self.p[j])]
        # К кому пойти выговориться: самый дорогой из тех, кто рядом.
        friend=max((z for z in near if (z.id in self.kin(x) or z.id in x.friends) and z.id not in x.enemies),
                   key=lambda z:(self.regard(i,z.id),z.traits[1]),default=None)
        # Кого винить без доказательств: недруга, а ещё чужака и колдуна.
        blamed=max((z for z in near if z.id not in self.kin(x) and z.id not in x.friends),
                   key=lambda z:(z.id in x.enemies,z.career.trade in ('magic','necromancy'),-self.regard(i,z.id),-z.id),default=None)
        if friend:
            scores['solace']=22+v['family']//4+x.traits[1]+12*(x.fear=='alone')
        if near and 'voice' not in self.scars.get(i,{}) and not self.ban(i,'speech'):
            scores['boast']=8+v['fame']//3+2*x.traits[0]
        if blamed:
            scores['blame']=10+3*x.traits[3]+3*(9-x.intellect)
        if self.can_work(x) and not work:
            scores['labour']=18+v['wealth']//6+v['knowledge']//6
        decision=self.answer(x,'burden',scores)
        if self.stance39.get(n)==decision:
            return
        self.stance39[n]=decision
        m=self.record('burden_choice',i,friend.id if decision=='solace' else blamed.id if decision=='blame' else culprit,why=decision,
                      refs=because((n,'burden'),(proof,'incident'),(self.care39.get(n),'previous'),(event or self.journal_tail.get(n),'effect')),
                      trouble=key,values=scores,trade=x.career.trade,fear=x.fear)
        self.care39[n]=m
        if decision=='leave':
            if self.depart(x,site,'refuge39',refs={m:'reason'}):
                self.resettle39[self.trips[i].start]=m
            else:
                self.stance39[n]='endure'
        elif decision=='revenge':
            self.pursue39(x,self.p[culprit],m)
        elif decision=='hide':
            self.cover39(x,x,m)
        elif decision=='entrust':
            amount=self.budget(x)//2
            kept=self.record('safekeeping',i,custodian.id,why=key,refs={m:'choice'},amount=amount)
            self._move_cash(x,custodian,kept,amount)
            self.feel(custodian.id,i,'gratitude',50,kept)
        elif decision=='solace':
            # Выговорился близкому: оба стали друг другу дороже.
            self.feel(i,friend.id,'friendship',30,m)
            self.feel(friend.id,i,'friendship',20,m)
        elif decision=='boast':
            # Носит беду как медаль: смелым это нравится, злым нет.
            for z in sorted(near,key=lambda z:-z.values['fame'])[:3]:
                self.feel(z.id,i,'friendship' if z.traits[0]>=z.traits[3] else 'rivalry',20,m)
        elif decision=='blame':
            self.feel(i,blamed.id,'hatred',45,m)
            self.feel(blamed.id,i,'hatred',20,m)
        elif decision=='labour':
            # Ушёл в работу с головой: мастерство растёт как за два лишних года.
            x.career.rank=min(100,x.career.rank+4)
        elif decision=='cure' and e.kind=='maim' and work:
            self.adapt(x,n)
        if visible or work or gain or decision in ('cure','entrust'):
            self.respond39(x,m,key,decision)

    def cover39(self,x,z,n):
        until=self.day+2*SEASON
        self.veil39[x.id]=max(until,self.veil39.get(x.id,0))
        before=z.blocked
        z.blocked=max(before,self.t)+1
        return self.record('seclusion',z.id,x.id,why='hide' if x is z else 'shelter',
                           refs={n:'reason'},until=until,before=before,blocked=z.blocked)

    def respond39(self,x,n,key,choice):
        i=x.id
        kin=self.kin(x)
        near=[self.p[j] for j in self.targets(x.home) if j!=i and self.adult(self.p[j])
              and j not in self.stone and not self.transformed(self.p[j]) and (j,i) not in self.excluded]
        relatives=[z for z in near if z.id in kin or i in z.friends]
        neighbours=[z for z in near if z not in relatives]
        # Укрытие оставляет свидетелями только домашних.
        witnesses=[]
        if relatives:
            witnesses.append(max(relatives,key=lambda z:self.family_weight(z,i)))
        if neighbours and choice!='hide':
            witnesses.append(max(neighbours,key=lambda z:abs(self.regard(z.id,i))+z.traits[2]))
        for z in witnesses:
            j=z.id
            close=j in kin or i in z.friends
            trust=z.values['family']//2+3*z.traits[1]+12*(i in z.children)+self.regard(j,i)
            danger=key in ('beast','moon','sleepwalk','grudge','liar','mirror')
            fear=12*(z.fear=='creature')+30*danger+3*(9-z.traits[0])
            bids={'ignore':46}
            if close and not x.beast and j not in x.enemies and i not in z.enemies:
                if choice=='hide' and z.blocked<=self.t and not self.ruler(j):
                    bids['shelter']=trust
                elif self.budget(z)>=2*self.d.JOB_PAY and x.money<z.money and not self.ban(i,'money'):
                    bids['support']=trust
            if danger or key in ('shadow','face','disfigured'):
                bids['avoid']=fear
                if close and z.traits[1]<4 and self.veil39.get(i,0)>self.day:
                    bids['expose']=fear+z.values['justice']//2
            boon=HARMS[key].boon if key in HARMS else ''
            if (choice=='use' and boon in HIRES and HIRES[boon](z) and self.budget(z)>=self.d.JOB_PAY
                    and not x.beast and not x.prisoner and i not in z.enemies and x.blocked<=self.t
                    and not self.ban(i,'money') and not self.ruler(i) and not self.guarding(x)):
                bids['hire']=z.values['wealth']//2+z.traits[2]*4
            act=self.answer(z,'witness',bids)
            if act=='ignore':
                continue
            m=self.record('witness_choice',j,i,why=act,refs={n:'reason'},family=j in kin,
                          friend=i in z.friends,values=bids,trouble=key)
            if act=='shelter':
                self.cover39(x,z,m)
            elif act in ('avoid','expose'):
                if act=='expose':
                    self.veil39.pop(i,None)
                    self.feel(i,j,'hatred',60,m)
                self.feel(j,i,'hatred',40,m)
                z.friends.pop(i,None)
                self.shunned39[j,i]=m
            elif act in ('support','hire'):
                amount=self.d.JOB_PAY*(2 if act=='support' else 1)
                self._move_cash(z,x,m,amount)
                self.feel(i,j,'gratitude',40,m)
                if act=='hire':
                    x.blocked=max(x.blocked,self.t+1)
                    if key=='moon':
                        self.favours39[j]=(i,m,self.day+SEASON)
                    else:
                        self.feel(j,i,'gratitude',50,m)

    def allow_support(self,z,x,y,attack):
        m=self.shunned39.get((z.id,x.id))
        if m and self.day-self.log[m].day<YEAR and x.id not in z.friends:
            self.record('stand_apart',z.id,x.id,why='fear',refs={m:'fear',attack:'contest'})
            return False
        return super().allow_support(z,x,y,attack)

    def reinforce(self,left,right,attack,links):
        extra=super().reinforce(left,right,attack,links)
        x,y=right[0],left[0]
        service=self.favours39.get(x.id)
        if not service or service[2]<self.day or self.log[attack].why=='duel':
            return extra
        j,contract,_=service
        z=self.p[j]
        if (j not in {u.id for u in left+right} and self.adult(z) and self.local(z,x.home)
                and j not in self.stone and y.id not in z.friends and x.id not in z.enemies
                and not self.ban(j,'attack') and not self.ruler(j) and not self.guarding(z)
                and self.allow_support(z,x,y,attack)):
            n=self.record('aid',j,x.id,y.id,why='defend',refs={attack:'contest',contract:'contract'},side=x.id)
            links[n]='support'
            links.update(self.power_refs(z))
            right.append(z)
            extra.append((j,-1))
            self.favours39.pop(x.id)
        return extra

    def willing39(self,x,n):
        return (self.stance39.get(n) not in ('use','endure') and
                self.veil39.get(x.id,0)<=self.day and not x.beast
                and x.id not in self.stone and self.adult(x))

    def cleanse_region(self,i,n):
        # Общее заклинание по-прежнему требует подвига и местных наблюдений.
        return self.willing39(self.p[i],n) and super().cleanse_region(i,n)

    def local_needs(self,s,people):
        # Раньше любой заказ поселения на развеивание чар обходил волю
        # пациента и оплату. Индивидуальный заказ теперь идёт к мастеру.
        for need in super().local_needs(s,people):
            if need.job!='dispel' or need.target not in self.hexes:
                yield need

    def clinic39_trip(self,x,n,fee):
        if (n in self.clinic39 or self.budget(x)<fee or self.stance39.get(n)!='cure'
                or self.ruler(x.id) or x.service or x.id in self.current or x.id in self.captain
                or self.guarding(x) or self.ban(x.id,'walk') or self.ban(x.id,'depart')):
            return
        for site in self.s[x.home].links:
            master=next((self.p[i] for i in self.targets(site) if
                    self.p[i].career.trade in ('medicine','magic') and self.p[i].career.rank>=75
                    and i not in self.hexes and self.can_work(self.p[i])
                    and i not in x.enemies and x.id not in self.p[i].enemies),None)
            if not master:
                continue
            days,path=self.itinerary(x,x.home,site,self.mode(x,'consult39'))
            if not path or self.budget(x)<fee+2*self.provisions(x,days):
                continue
            self.clinic39.add(n)
            self.depart(x,site,'consult39',master.id,refs=because((n,'hex'),
                        (self.care39.get(n),'choice'),(master.career.last,'practice')))
            break

    def lift_hex(self,x):
        n=self.hexes.get(x.id)
        if n:
            return self.treat39(x,n,x)

    def treat39(self,x,n,payer,evidence=0):
        if (self.hexes.get(x.id)!=n or self.bound_hex(n) or not self.willing39(x,n)
                or not self.local(payer,x.home) or payer.beast or payer.id in self.stone
                or self.ban(payer.id,'money')):
            return
        key=self.log[n].delta['trouble']
        healer=max((self.p[j] for j in self.targets(x.home) if j not in (x.id,payer.id)
                   and self.p[j].career.trade in ('medicine','magic')
                   and self.p[j].career.rank>=75 and self.can_work(self.p[j])
                   and not self.p[j].beast and j not in self.hexes and j not in self.stone
                   and 'magic' not in self.scars.get(j,{}) and x.id not in self.p[j].enemies),
                   key=lambda z:z.career.rank,default=None)
        fee=max(self.d.JOB_PAY*8,payer.money//4)
        available=self.budget(payer)
        reason=('master' if not healer else 'cost' if available<fee else
                'reserve' if self.retain_cash31(payer,fee) and not x.food else '')
        refs=because((n,'hex'),(self.care39.get(n),'choice'),(evidence,'evidence'))
        if reason:
            if self.refused39.get((n,payer.id))!=reason:
                self.refused39[n,payer.id]=reason
                self.record('cure_obstacle',payer.id,x.id,why=reason,refs=refs,
                            price=fee,available=available,required=75)
            if reason=='master' and payer is x:
                self.clinic39_trip(x,n,fee)
            return
        if healer.career.last:
            refs[healer.career.last]='practice'
        if payer is not x:
            m=self.past_note('remembered_aid',payer.id,x.id,n,other=healer.id,
                             loc=x.home,proof=evidence,paid=fee)
            self._move_cash(payer,healer,m,fee)
            self.aided[x.id][payer.id]=m
            self.feel(x.id,payer.id,'gratitude',55,m)
            refs[m]='support'
        # Перенос возможен только на согласного, который сам ценит дар
        # выше вреда. Повторная продажа и размножение чар исключены.
        successor=None
        if (payer is x and self.log[n].why!='exchange' and key not in SEALED
                and self.log[link(self.log[n],'cause')].kind!='exchange'
                and x.values['wealth']>x.values['justice']):
            successor=next((z for j in self.targets(x.home) if j not in (x.id,healer.id)
                and j not in self.hexes and j not in self.stone and (z:=self.p[j])
                and self.adult(z) and not self.transformed(z) and not self.means(z,'curse')
                and self.gain39(z,key)>70+z.values['freedom']//6
                and z.id not in x.enemies and x.id not in z.enemies),None)
        if successor:
            m=self.record('exchange',x.id,successor.id,healer.id,why=key,
                          refs={**refs,n:'burden'},benefit=self.gain39(successor,key),
                          resistance=70+successor.values['freedom']//6)
            refs[m]='consent'
            fee-=fee//4  # перенаправить чары дешевле, чем уничтожить
        self.hexes.pop(x.id)
        proof=self._mark(x,'cleanse',healer.id,n,paid=fee if payer is x else 0,
                         refs=refs,rank=healer.career.rank,price=fee,sponsor=payer.id)
        if payer is x:
            self._move_cash(x,healer,proof,fee)
        if successor:
            self.hexes[successor.id]=self._mark(successor,'hex',x.id,m,curse='exchange')
        return proof
