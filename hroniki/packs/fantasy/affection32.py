"""Мир 32. Забота опирается на умения существа и видимую нужду.

Сила жизни, урожай, охрана и тепло используют те же свойства и сроки,
что в работах поселения. Деньги возможны лишь как оплата конкретной услуги.
"""
from engine.model import because
from engine.runtime import SEASON, YEAR
from .arts import GIFTS, fits


class Affection:
    record_kinds={'attack'}

    def after_record(self,e):
        # Сторож, сам напавший на подопечного или ставший его целью,
        # не может одновременно прибавить ему силы в этом же бою.
        for i,j in ((e.a,e.b),(e.b,e.a)):
            n=self.guards.get(i)
            if n and self.log[n].kind=='beast_care' and self.log[n].a==j:
                del self.guards[i]

    def settle_harvest(self,s,ids):
        super().settle_harvest(s,ids)
        # У амбара уже видно, кому не хватило зерна. Соседство со
        # знакомым зверем даёт шанс на помощь до зимних торгов.
        if not s.famine or self.log[s.famine].day!=self.day:
            return
        for j in self.log[s.famine].affected:
            y=self.p[j]
            if getattr(self,'stage',0)>=38 and y.food!=s.famine:
                continue
            if not self.local(y,s.id) or self.transformed(y):
                continue
            for i in self.friends31.get(j,()):
                x,h=self.p[i],self.habits30[i]
                if (not self.together(x,y) or not self.service_ready(i) or self.guarding(x)
                    or self.friend_pause31.get(i,0)>self.day or x.beast in ('skeleton','frost')
                    or x.beast in ('dryad','devil') and x.wake>self.day
                    or x.beast in ('ember','spirit') and x.wake>self.t
                    or self.choose_favourite(x,h)!=j or x.traits[1]+h.people[j]<5):
                    continue
                memory=h.personal[j]
                if self.feed32(x,y,memory,self.nature32(x),GIFTS.get(x.beast,{})):
                    self.friend_pause31[i]=self.day+YEAR
                    self.given31.add(memory)
                    break

    def interest32(self,x,y):
        if x.beast=='devil':
            return self.pacts.get(y.id) or self.souls.get(y.id)
        return 0

    def care31(self,x,y,memory):
        # Дьявол бережёт должника, пока есть что взыскать.
        if x.beast=='devil' and not self.interest32(x,y):
            return False
        if y.prisoner:
            return self.rescue32(x,y,memory)
        if (not self.together(x,y) or self.transformed(y) or not self.service_ready(x.id)
            or x.beast=='dryad' and x.wake>self.day or x.beast in ('spirit','ember') and x.wake>self.t
            or self.guarding(x) or self.friend_pause31.get(x.id,0)>self.day):
            return False
        nature=self.nature32(x)
        powers=GIFTS.get(x.beast,{})
        if self._recent_wound(y):
            if fits('mend',powers) or x is self.fairy_ogre:
                # У огра та же перевязка, что в heroes. Увечья и давние
                # ранения от неё не исчезают.
                method='bandage' if x is self.fairy_ogre else 'life'
                n=self.note_care32(x,y,memory,method,y.hurt,healed=y.id)
                y.hurt=0
                return self.response32(x,y,n)
            if self.hire32(x,y,memory,nature):
                return True
        if y.food and self.feed32(x,y,memory,nature,powers):
            return True
        if memory in self.given31:
            return False
        return self.gift31(x,y,memory)

    def note_care32(self,x,y,memory,method,need,other=0,extra=(),**data):
        return self.record('beast_care',x.id,y.id,other,why=method,
            refs=because((memory,'memory'),(need,'need'),(self.interest32(x,y),'claim'),*extra),species=x.beast,**data)

    def hire32(self,x,y,memory,nature):
        # Найм требует речи, понимания цены и готовности расстаться
        # с частью собственного запаса. За должника никто не доплачивает.
        price=self.d.JOB_PAY
        if (not {'speech','coin'}<=nature.methods or nature.empathy<5
            or nature.empathy+x.traits[1]<nature.greed+nature.pride or x.money<price):
            return False
        for i in self.targets(x.home):
            z=self.p[i]
            if (i==y.id or not self.adult(z) or not self.together(x,z)
                or z.career.trade!='medicine' or z.career.rank<50 or not self.can_work(z)
                or not self.service_ready(i) or z.blocked>self.t or self.transformed(z)
                or self.guarding(z) or y.id in z.enemies or x.id in z.enemies
                or x.id in self.wronged[i]):
                continue
            n=self.note_care32(x,y,memory,'medicine',y.hurt,i,((z.career.last,'practice'),),
                               paid=price,healed=y.id,rank=z.career.rank)
            self._move_cash(x,z,n,price)
            y.hurt=0
            self.leases[i]=self.day+SEASON
            z.blocked=max(z.blocked,self.t+1)
            self.feel(y.id,i,'gratitude',25,n)
            return self.response32(x,y,n)
        return False

    def feed32(self,x,y,memory,nature,powers):
        loc=x.home
        if x.beast=='devil' and not self.interest32(x,y):
            return False
        if fits('feed',powers):
            n=self.note_care32(x,y,memory,'growth',y.food,fed=y.id)
        elif ({'coin','speech'}<=nature.methods and nature.empathy>=max(4,nature.greed)
              and x.money>=self.price(y,'buy')):
            price=self.price(y,'buy')
            n=self.note_care32(x,y,memory,'food',y.food,paid=price,fed=y.id)
            x.spend(price)
        elif (memory not in self.given31 and self.stores[loc]>0
              and nature.methods.intersection(('claw','force'))
              and nature.hunger+nature.possess>=nature.empathy+7):
            # Хищник понимает голод, но может не отличить общую еду
            # от последней доли на посев. Мешок действительно покидает
            # амбар. Вернув его, человек остаётся голоден.
            stock=self.stores[loc]
            harvest=self.last_harvest.get(loc,0)
            seed=bool(stock==1 and harvest and self.log[harvest].delta.get('seed'))
            self.stores[loc]-=1
            n=self.note_care32(x,y,memory,'granary',y.food,extra=((harvest,'harvest'),),
                               seed=seed,before=stock,after=stock-1)
            give_back=y.values['justice']+20*seed>65+4*y.traits[2]
            if give_back:
                self.stores[loc]+=1
            else:
                y.food=0
            decision=self.record('grain_choice',y.id,x.id,why='return' if give_back else 'eat',
                refs={n:'care'},stock=self.stores[loc],fed=0 if give_back else y.id)
            return self.response32(x,y,n,decision,give_back)
        else:
            return False
        y.food=0
        return self.response32(x,y,n)

    def gift31(self,x,y,memory):
        # Без просьбы подарок возможен только там, где он применим.
        # Сильная привязанность иногда подменяет реальную опасность.
        nature=self.nature32(x)
        powers=GIFTS.get(x.beast,{})
        if x.home in self.ice and ('fire' in nature.methods and
                (fits('thaw',powers) or x.beast=='hoard')):
            n=self.note_care32(x,y,memory,'thaw',self.ice[x.home][1])
            self.thaw(x.home,n)
            return self.response32(x,y,n)
        if self.active_guard(y) or not self.adult(y):
            return False
        # Требуется способность затруднить подход или реально защитить.
        # У пассивных видов сила жизни сама по себе защиты не даёт.
        method=next((key for key in ('web','stone','path','ice','force','claw','fire')
                     if key in nature.methods),None)
        if not method and fits('guard',powers):
            method='ward'
        if not method or method=='web' and self.lit(x.home):
            return False
        danger=next((n for i,n in y.enemies.items() if i!=x.id and self.together(y,self.p[i])),0)
        need=y.hurt if self._recent_wound(y) else danger
        excess=nature.possess-nature.empathy
        if not need and (excess<3 or nature.possess<6 or x.id in self.wronged[y.id]):
            return False
        if not need and (y.blocked>self.t or not self.service_ready(y.id)):
            return False
        bonus=max(1,min(5,int(self.strength(x)//4),max(2,powers.get('ward',0),powers.get('force',0))))
        team=[dict(kind=x.beast,owner=x.id,worker=x.id)]
        n=self.note_care32(x,y,memory,'guard',need,method_used=method,
                           bonus=bonus,team=team,until=self.day+SEASON)
        self.guards[y.id]=n
        crowd=0
        if excess>=3 and y.blocked<=self.t and self.service_ready(y.id):
            # Близко к любимцу не подпускают и работодателей. В этот
            # сезон нельзя взять заказ. Плена и вечной опеки нет.
            self.leases[y.id]=self.day+SEASON
            y.blocked=self.t+1
            crowd=self.record('beast_crowd',x.id,y.id,why=method,refs={n:'care'},
                              until=self.leases[y.id])
        # Кому дорога свобода, тот острее чувствует цену охраны.
        # Наличие врага рядом делает даже навязчивую помощь уместнее.
        resent=bool(crowd and y.values['freedom']+4*y.traits[0]>72+30*bool(need))
        return self.response32(x,y,n,crowd,resent)

    def response32(self,x,y,n,consequence=0,resent=False):
        # Убираем или даём именно доверие к будущей услуге. Старую
        # запись о знакомстве и память о прошлой обиде не переписываем.
        key=('creature',x.id)
        talent,allies,_=self.familiars.get(key,('',{},0))
        m=self.record('beast_response',y.id,x.id,why='resent' if resent else 'thanks',
            refs=because((n,'care'),(consequence,'consequence')))
        if resent:
            self.wronged[y.id][x.id]=m
            allies.pop(y.id,None)
        else:
            allies[y.id]=m
        self.familiars[key]=talent,allies,m
        self.leases[x.id]=self.day+SEASON
        if x.beast=='dryad':
            x.wake=self.day+3*YEAR
        if x.beast in ('spirit','ember'):
            x.wake=self.t+12
        return True
