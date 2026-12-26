"""Мир 30. Как существо меняет вкусы и привязывается к людям.

Вход — подтверждённые подарки, разоблачения и нападения. В памяти
остаются номера поступков конкретных жителей. Она меняет следующие
просьбы, оценку предложений и решение прийти на помощь. Никаких новых
бросков на успех боя. Физическую силу защитника считает обычная схватка.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from engine.model import because
from engine.runtime import SEASON
from .people27 import link
from .ties29 import WANTS


@dataclass
class Habits:
    flavours: Counter = field(default_factory=Counter)
    people: Counter = field(default_factory=Counter)
    places: Counter = field(default_factory=Counter)
    # У каждого воспоминания собственное основание. Если друг подарил
    # вещь вдали от дома, это не повод приписать дар родной деревне.
    personal: dict = field(default_factory=dict)
    local: dict = field(default_factory=dict)
    tasted: dict = field(default_factory=dict)
    distrust: dict = field(default_factory=dict)
    favourite: int = 0
    visited: int = 0


class Creatures:
    def __init__(self,seed,**kw):
        self.habits30=defaultdict(Habits)
        super().__init__(seed,**kw)

    record_kinds={'accord','see_through','attack'}

    def after_record(self,e):
        if e.kind=='accord' and e.why!='trick':
            i,j=e.b,e.a
            x=self.p[i]
            h=self.habits30[i]
            gift=e.delta['gift']
            # Для мастера это две ступени за настоящее умение, для
            # остальных одна. Повторная встреча важнее дороговизны.
            h.flavours[gift]+=1+int(e.why=='craft')
            h.people[j]+=1
            h.places[e.loc]+=1
            h.distrust.pop(e.delta['trade'],None)
            self.choose_favourite(x,h)
            n=self.record('beast_habit',i,j,why=gift,loc=e.loc,
                refs=because((e.id,'gift'),(h.personal.get(j),'previous'),
                             (h.local.get(e.loc),'place')),
                species=x.beast,visits=h.people[j],favourite=h.favourite,
                attachment=h.places[e.loc],taste=h.flavours[gift])
            h.personal[j]=h.local[e.loc]=h.tasted[gift]=n
            return
        if e.kind=='see_through':
            i,j=e.a,e.b
            grant=self.log[link(e,'deception')]
            h=self.habits30[i]
            # Сохраняем ремесло обманщика в день обмана. К моменту
            # разоблачения он может сменить дело или вообще умереть.
            h.distrust[grant.delta['trade']]=e.id
        elif e.kind=='attack' and e.b in self.habits30:
            i,j=e.b,e.a
            h=self.habits30[i]
        else:
            return
        if j in h.people:
            del h.people[j]
            self.choose_favourite(self.p[i],h)

    def choose_favourite(self,x,h):
        # При равной привязанности остаётся первый знакомый. Смерть
        # не стирает старые записи, но мёртвого уже нельзя навестить.
        h.favourite=max((j for j in h.people if self.p[j].alive and
                         j not in self.wronged[x.id]),key=h.people.get,default=0)
        return h.favourite

    def desire(self,x):
        i=x.id
        previous=self.desires.get(i)
        grant=self.grants.get(i)
        if (not previous or not grant or grant<previous or self.peace(x)
                or self.log[grant].why=='trick' or i not in self.habits30):
            return super().desire(x)
        h=self.habits30[i]
        person=self.choose_favourite(x,h)
        options=WANTS.get(x.beast,('company','quiet'))
        # Старое правило оставляем мерой исходной склонности. У верного
        # существа привычка сильнее, у непостоянного возникает пресыщение.
        baseline=options[int(x.traits[2]+x.traits[0]>=9)]
        last=self.log[previous].why
        if x.traits[1]<5 and last in options:
            baseline=options[1-options.index(last)]
        taste=max(h.flavours,key=h.flavours.get)
        wish=baseline
        proof=h.tasted[taste]
        # Сама встреча может стать желанной даже у видов, изначально
        # равнодушных к компании. Требуются две настоящие встречи.
        if (person and h.people[person]>=2 and x.traits[1]>=6 and last!='company'
            and self.together(x,self.p[person])):
            wish='company'
            proof=h.personal[person]
        elif h.flavours[taste]+x.traits[1]>=5 and (taste!=last or x.traits[1]>=4):
            wish=taste
        # Считаем влияние, только если без этого опыта просьба была бы иной.
        changed=wish!=baseline
        n=self.record('creature_wish',i,why=wish,species=x.beast,
            refs=because((grant,'last_gift'),(self.incidents29.get(i),'peril'),
                         (proof if changed else 0,'memory')),
            habit=changed,baseline=baseline,favourite=person)
        self.desires[i]=n
        return n

    def judge_offer(self,x,human,offer,willing,demand):
        """Получаем прежнюю оценку и порог. Возвращаем итог и основание.
        Ремеслу прежнего обманщика верят меньше на вес дружбы (20, мир 29).
        Знакомому готовы уступить ещё до 12 пунктов сверх обычной дружбы.
        """
        h=self.habits30.get(x.id)
        if not h:
            return willing,0
        trade=self.log[offer].delta['trade']
        j=human.id
        old=h.distrust.get(trade)
        if old:
            reason,shift='mistrust',-20
        elif j==self.choose_favourite(x,h):
            reason,shift='trust',min(12,4*h.people[j])
            old=h.personal[j]
        else:
            return willing,0
        actual=willing+shift
        n=self.record('beast_judgement',x.id,j,why=reason,refs={offer:'offer',old:'memory'},
            trade=trade,before=willing,value=actual,demand=demand,
            changed=(actual>=demand)!=(willing>=demand))
        return actual,n

    def honour(self,x):
        if super().honour(x):
            return True
        # Приобретённая любовь к обществу заменяет очередную вылазку.
        # Один договор даёт повод для одного визита. Продления договора,
        # списания денег и автоматического обещания новой услуги нет.
        h=self.habits30.get(x.id)
        desire=self.desires.get(x.id)
        if (not h or not desire or h.visited==desire or self.log[desire].why!='company'
            or x.beast in ('skeleton','firebird','guardian','herd')
            or x.beast=='frost' and self.t%4!=3 or not self.service_ready(x.id)):
            return False
        j=self.choose_favourite(x,h)
        if (not j or not self.together(x,self.p[j]) or not self.service_ready(j)
            or x.traits[1]+h.people[j]<6 or self.guarding(x)
            or self.p[j].blocked>self.t or self.guarding(self.p[j])):
            return False
        self.record('beast_visit',x.id,j,why='company',
                    refs={h.personal[j]:'memory',desire:'wish'},species=x.beast)
        self.leases[x.id]=self.day+SEASON
        h.visited=desire
        return True

    def reinforce(self,left,right,attack,links):
        extra=super().reinforce(left,right,attack,links)
        foe,victim=left[0],right[0]
        event=self.log[attack]
        if (victim.beast or event.why=='duel' or event.loc!=victim.home or
            not self.local(victim,event.loc)):
            return extra
        here=event.loc
        # Страж должен видеть нападение. Выбор только среди существ,
        # способных сражаться, свободных и реально находящихся в селении.
        for i in self.dangers:
            h=self.habits30.get(i)
            if not h or here not in h.local:
                continue
            x=self.p[i]
            if (not self.local(x,here) or self.guarding(x) or not self.service_ready(i)
                or victim.id in self.wronged[i] or any(z.id==i for z in left+right)):
                continue
            friend=self.choose_favourite(x,h)
            if friend==foe.id:
                continue
            if friend==victim.id:
                why,proof='favourite',h.personal[friend]
            elif self.stage<32 and h.places[here]>=2:
                why,proof='place',h.local[here]
            else:
                continue
            # Один сильный мотив либо два средних по шкале от 0 до 9.
            # Долгая привязанность к месту может перевесить страх.
            resolve=x.traits[0]+x.traits[1]+min(h.places[here],4)+3*(why=='favourite')
            if (self.stage>=32 and not self.guard_motive32(x,victim,foe,h)) or (self.stage<32 and resolve<13):
                continue
            n=self.record('beast_guard',i,victim.id,foe.id,why=why,loc=here,
                refs={attack:'contest',proof:'memory'},species=x.beast,resolve=resolve)
            links[n]='support'
            links.update(self.power_refs(x))
            right.append(x)
            extra.append((i,-1))
            self.leases[i]=self.day+SEASON
            break
        return extra
