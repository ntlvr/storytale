"""Мир 31. Дружба с чудовищем и её цена для окружающих.

Основание для заботы — конкретная встреча. Зверь наблюдает уход на месте
и может ошибиться, догоняя человека. Возврат чужих денег решает получатель.
"""
from collections import defaultdict

from engine.model import because
from engine.runtime import SEASON, YEAR


class Friends:
    def __init__(self,*args,**kw):
        # Обратный указатель на знакомых нужен только для замеченных
        # отъездов и смертей. Кто любимец сейчас, решает сама память.
        self.friends31=defaultdict(dict)
        self.trails31={}
        self.given31=set()
        self.friend_pause31={}
        super().__init__(*args,**kw)

    record_kinds={'depart','arrive','miss','beast_habit','beast_kin'}

    def after_record(self,e):
        if e.kind in ('beast_habit','beast_kin'):
            self.friends31[e.b][e.a]=e.id
        elif e.kind=='depart':
            for i in self.friends31.get(e.a,()):
                x=self.p[i]
                if (self.local(x,e.loc) and i not in self.stone
                    and self.choose_favourite(x,self.habits30[i])==e.a):
                    self.trails31[i]=e.id
        elif e.why=='follow_friend' and e.delta.get('reason')!='death':
            trip=self.log[e.delta['journey']]
            x,y=self.p[e.a],self.p[trip.b]
            if x.beast in ('troll','wood_spirit','spider'):
                self.reach_den(x,'relocate',e.delta.get('reason',''))
            seen=self.together(x,y)
            self.record('beast_reunion' if seen else 'beast_miss',x.id,y.id,
                why='found' if seen else e.delta.get('reason') or 'gone',
                refs={trip.id:'journey',e.id:'arrival'},dest=trip.delta['dest'])

    def die(self,y,n,killer=None):
        # Родство, включая супругов, фиксируем до раздела имущества.
        # Даже верный зверь не узнаёт о смерти за тридевять земель.
        witnesses=[]
        for i in self.friends31.get(y.id,()):
            x=self.p[i]
            h=self.habits30[i]
            if (x is not killer and x.home==self.log[n].loc and self.together(x,y)
                and self.choose_favourite(x,h)==y.id):
                witnesses.append((x,h,self.kin(y)))
        super().die(y,n,killer)
        for x,h,kin in witnesses:
            if y.alive or not self.local(x,self.log[n].loc):
                continue
            culprit=(killer.id if killer and self.together(x,killer) else 0)
            if culprit:
                self.wronged[x.id][culprit]=n
            family=[j for j in kin if j!=culprit and j not in self.wronged[x.id]
                    and not self.p[j].beast and self.together(x,self.p[j])]
            heir=max(family,key=lambda j:h.people[j],default=0)
            grief=self.record('beast_remember',x.id,y.id,heir,why='loss',
                refs={n:'death',h.personal[y.id]:'memory'},killer=culprit)
            if heir and x.traits[1]+h.people[y.id]>=6:
                # Знакомство с родным даёт одну ступень доверия, но
                # не приписывает ему чужое мастерство или подарки.
                h.people[heir]+=1
                h.personal[heir]=self.record('beast_kin',x.id,heir,y.id,why='kin',
                    refs=because((grief,'loss'),(h.personal.get(heir),'previous')),
                    favourite=self.choose_favourite(x,h),visits=h.people[heir])
            else:
                self.choose_favourite(x,h)

    def life_month(self):
        super().life_month()
        for i,h in list(self.habits30.items()):
            x=self.p[i]
            if (not h.people or not self.local(x,x.home) or i in self.stone or not self.service_ready(i)
                or self.friend_pause31.get(i,0)>self.day or x.beast=='skeleton'
                or x.beast=='frost' and self.t%4!=3
                or x.beast in ('dryad','devil') and x.wake>self.day
                or x.beast in ('ember','spirit') and x.wake>self.t):
                continue
            j=self.choose_favourite(x,h)
            if not j or x.traits[1]+h.people[j]<5:
                continue
            y=self.p[j]
            memory=h.personal[j]
            if self.guarding(x) and not y.prisoner:
                continue
            if not self.present(j) or y.home!=x.home:
                if self.guarding(x):
                    continue
                self.follow31(x,y,memory)
                continue
            self.trails31.pop(i,None)
            if self.transformed(y):
                continue
            if self.care31(x,y,memory):
                self.leases[i]=self.day+SEASON
                self.friend_pause31[i]=self.day+YEAR
                self.given31.add(memory)

    def follow31(self,x,y,memory):
        # Направление берётся из замеченного отъезда, а не из текущего
        # адреса человека. Потеряв след, зверь не знает, где искать дальше.
        i=x.id
        trail=self.trails31.get(i)
        if (not trail or x.beast in ('dryad','devil') or
            i not in self.dangers and i not in self.wild):
            return
        e=self.log[trail]
        dest=e.delta['dest']
        if (e.a!=y.id or e.loc!=x.home or self.day-e.day>YEAR or
            x.traits[1]+self.habits30[i].people[y.id]<7):
            return
        den=self.lairs.get(x.home)==i
        if den and dest in self.lairs:
            return
        days,route=self.itinerary(x,x.home,dest,self.mode(x,'follow_friend'))
        if not route or self.heavy_rest(x):
            return
        self.trails31.pop(i)
        n=self.record('beast_follow',i,y.id,why='departure',dest=dest,
            refs={memory:'memory',trail:'trail'},days=days,species=x.beast)
        if self.depart(x,dest,'follow_friend',y.id,refs={n:'purpose'}):
            if den:
                del self.lairs[e.loc]
            self.friend_pause31[i]=self.day+YEAR
        else:
            self.record('beast_miss',i,y.id,why='blocked',refs={n:'purpose'},dest=dest)
