"""Личная просьба возникает из нужды человека. Согласие действует один раз."""
from dataclasses import replace
from engine.model import because
from engine.runtime import YEAR,SEASON
from .arts import GIFTS,fits
from .people27 import link


class Requests:
    def __init__(self,*args,**kw):
        self.asked33={}
        self.sent33={}
        self.visits33=set()
        self.contact33=0
        super().__init__(*args,**kw)

    def acquaintance33(self,x,y,road=False):
        h=self.habits30.get(x.id)
        if (not h or not h.people.get(y.id) or not h.personal.get(y.id)
            or not y.alive or y.beast or y.prisoner or y.id in self.stone
            or not self.local(x,y.home) or x.id in self.stone
            or not road and not self.present(y.id) or self.transformed(y)
            or (y.id,x.id) in self.forgotten or (x.id,y.id) in self.forgotten
            or y.id in self.wronged[x.id] or x.id in self.wronged[y.id]
            or 'voice' in self.scars.get(y.id,{}) or self.ban(x.id,'hear')):
            return 0
        return h.personal[y.id]

    def request33(self,x,y,what,need,target=0,price=0,road=False):
        memory=self.acquaintance33(x,y,road)
        if not memory or not need:
            return 0
        key=(x.id,y.id,what)
        previous=self.asked33.get(key)
        if previous:
            past=self.log[previous]
            if (link(past,'need')==need or self.day-past.day<SEASON):
                return 0
        h=self.habits30[x.id]
        nature=self.nature32(x)
        # На память о нескольких встречах можно рассчитывать дольше.
        trust=min(12,3*h.people[y.id])+x.traits[1]+nature.empathy
        trust+=3*(self.choose_favourite(x,h)==y.id)
        if what=='passage':
            cost=nature.greed+min(5,price)+nature.territory//2
        elif what=='mercy':
            cost=nature.greed+nature.pride
        elif what=='punish':
            z=self.p[target]
            cost=15+max(0,60-self.pressure32(x,z))//3-nature.cruelty
        else:
            cost=5+nature.greed//2
        n=self.record('friend_request',y.id,x.id,target,why=what,loc=y.home,
            refs=because((memory,'memory'),(need,'need'),(previous,'earlier'),(self.contact33,'arrival')),price=price)
        self.asked33[key]=n
        refused=(trust<cost or not self.service_ready(x.id)
                 or what=='punish' and (self.peace(x) or target in h.people or self.guarding(x)))
        detail={}
        if self.stage>=34 and what=='punish':
            # Угроза пойманному вору и нападение на вооружённого противника
            # требуют разного риска. Договор и более близкая дружба сохраняют силу.
            evidence=self.log[need]
            warning=evidence.kind in ('work','hire')
            if warning:
                cost=nature.pride+max(0,40-self.pressure32(x,z))//4
            elif evidence.kind in ('news','capture','turn','rob','attack','win'):
                trust+=min(6,h.people[y.id]+nature.pride//2)
            conflict=h.people.get(target,0)>=h.people[y.id]
            reason=('busy' if not self.service_ready(x.id) or self.guarding(x) else
                    'peace' if self.peace(x) and not warning else 'loyalty' if conflict else
                    'risk' if trust<cost else '')
            refused=bool(reason)
            detail=dict(reason=reason,warning=warning)
        m=self.record('friend_answer',x.id,y.id,target,why='refuse' if refused else 'accept',**detail,
            refs=because((n,'request'),(self.peace(x),'peace')),service=what,trust=trust,cost=cost)
        return 0 if refused else m

    def safe_route(self,x,y,dest,d,previous):
        if super().safe_route(x,y,dest,d,previous):
            return True
        trip=self.trips.get(y.id)
        if not trip or not self.acquaintance33(x,y,road=True):
            return False
        price=days=0
        if x.beast=='troll':
            if y.service and y.service==self.g[y.clan].ruler:
                return False
            price=d.level
        elif x.beast=='wood_spirit' and d.edge==dest:
            if 'truth' in y.goods or y.career.trade in ('timber','scout'):
                return False
            days=4+3*d.level
        elif x.beast=='spider' and not self.lit(x.home) and previous.kind!='awaken':
            if 'ward' in y.goods or y.career.trade=='hunting' and y.career.rank>=50:
                return False
            days=2*d.level+2
        else:
            return False
        # Этот человек уже пришёл именно на эту переправу. Просьба
        # освобождает от препятствия лишь на текущем шаге его пути.
        reply=self.request33(x,y,'passage',trip.last,price=price,road=True)
        if not reply:
            return False
        proof=self.record('friend_pass',y.id,x.id,why=trip.action,
            refs={reply:'answer',trip.last:'road'},dest=dest,price=price,days=days)
        trip.refs[proof]='access'
        return True

    def spare_friend32(self,x,z):
        if x.beast=='troll':
            # Решение уже принято на переправе. Второй льготы нет.
            return 0
        return super().spare_friend32(x,z)

    def offence33(self,y,j,proof):
        if not proof or not j or j==y.id:
            return False
        e=self.log[proof]
        if self.day-e.day>6*YEAR or (y.id,j) in self.forgotten:
            return False
        if e.kind=='news':
            victim=self.log[e.delta['fact']]
            return (e.a==y.id and e.b==j and victim.kind=='kill' and e.why!='rumor'
                    and y.reports.get(('murder',victim.b))==proof
                    and victim.delta.get('liability')=='murder')
        if e.kind in ('work','hire'):
            # О пойманном за руку воре жертва знает. Успешная кража
            # остаётся тайной, даже если автор видит виновника в журнале.
            return (e.a==j and e.b==y.id and e.delta.get('profession')=='thief'
                    and e.delta.get('stolen')==0 and y.enemies.get(j)==proof)
        if e.kind=='win':
            attack=self.log[link(e,'contest')]
            return bool(attack and attack.a==j and attack.b==y.id and
                        attack.why not in ('duel','escape','save','raid'))
        return e.kind in ('rob','capture','turn','attack','broken_word') and e.a==j and e.b==y.id

    def redress33(self,x,y,only=0):
        if (x.beast not in ('hoard','troll','ogre','frost') or not self.adult(y)
            or y.odd=='mercy' or y.hero.oath or y.traits[3]+y.values['justice']//12<9):
            return False
        wrongs={**y.enemies,**self.grievances.get(y.id,{}),**self.wronged.get(y.id,{})}
        for j,proof in sorted(wrongs.items(),key=lambda pair:-pair[1]):
            if only and proof!=only:
                continue
            if (j==x.id or j not in self.p or not self.offence33(y,j,proof)
                or (y.id,proof) in self.sent33):
                continue
            z=self.p[j]
            if not z.alive or z.beast or not self.adult(z) or j in y.friends:
                continue
            # Заочно известна только точка происшествия. Зверь может
            # прилететь туда и никого не найти.
            local=self.together(y,z)
            if self.transformed(z) and (not local or 'sight' in self.scars.get(y.id,{})):
                continue
            e=self.log[proof]
            dest=y.home if local else self.log[e.delta['fact']].loc if e.kind=='news' else e.loc
            if not local and (dest==x.home or x.beast!='hoard' or self.guarding(x)):
                continue
            m=self.request33(x,y,'punish',proof,j)
            if not m:
                continue
            self.sent33[y.id,proof]=m
            if local:
                self.punish33(x,z,m)
            elif not self.depart(x,dest,'punish',j,refs={m:'answer'}):
                self.record('friend_miss',x.id,j,why='blocked',refs={m:'answer'})
            return True
        return False

    def punish33(self,x,z,m,arrival=0):
        y=self.p[self.log[m].b]
        h=self.habits30[x.id]
        links=because((m,'answer'),(arrival,'arrival'))
        warning=self.log[m].delta.get('warning')
        if (not self.together(x,z) or self.peace(x) and not warning or (arrival and self.transformed(z))
            or (z.id in h.people if self.stage<34 else h.people.get(z.id,0)>=h.people.get(y.id,0))
            or y.id in self.wronged[x.id]):
            self.record('friend_miss',x.id,z.id,why='changed',refs=links)
            return
        need=link(self.log[link(self.log[m],'request')],'need')
        if self.log[need].kind in ('work','hire'):
            # За неудачную кражу сначала пытается отвадить вора.
            # Если тот испугался, он лишается ближайшей смены.
            power=self.pressure32(x,z)
            fear=power>=28+5*z.traits[0]
            n=self.record('friend_warning',x.id,z.id,y.id,why='retreat' if fear else 'defy',
                          refs=links,pressure=power)
            if fear:
                z.blocked=max(z.blocked,self.t+1)
                self.wronged[z.id][x.id]=n
                return
            if self.peace(x):
                self.record('friend_miss',x.id,z.id,why='peace',refs={**links,n:'defiance',self.peace(x):'peace'})
                return
            links[n]='defiance'
        nature=self.nature32(x)
        method='fire' if 'fire' in nature.methods and nature.cruelty>=7 else 'force'
        order=self.record('punishment',x.id,z.id,y.id,why=method,refs=links)
        self.assault32(x,z,order,method)

    def seek33(self,y):
        if (not self.adult(y) or not self.local(y,y.home) or y.id in self.current
            or y.id in self.lessons or y.hero.oath or self.guarding(y) or self.transformed(y)
            or y.blocked>self.t or y.odd=='mercy' or 'voice' in self.scars.get(y.id,{})
            or y.traits[3]+y.values['justice']//12<9):
            return
        for j,proof in {**y.enemies,**self.grievances.get(y.id,{})}.items():
            if ((y.id,proof) in self.sent33 or not self.offence33(y,j,proof)
                or j in y.friends or not self.p[j].alive or self.p[j].beast or not self.adult(self.p[j])):
                continue
            for i,memory in self.friends31[y.id].items():
                x=self.p[i]
                h=self.habits30[i]
                place=self.log[memory].loc
                if (i==j or not x.alive or x.beast not in ('hoard','ogre','troll','frost')
                    or not h.people.get(y.id) or (y.id,i) in self.forgotten or place==y.home
                    or (memory,proof) in self.visits33 or i in self.wronged[y.id]
                    or y.id in self.wronged[i] or self.distance(y,place)>4):
                    continue
                self.visits33.add((memory,proof))
                n=self.record('seek_friend',y.id,i,j,why='punish',dest=place,
                              refs={proof:'need',memory:'memory'})
                self.depart(y,place,'seek_friend',i,refs={n:'purpose'})
                return

    def land(self,trip,reason=''):
        if trip.action=='seek_friend':
            first=len(self.log)
            super().land(replace(trip,origin=trip.dest),reason)
            if reason:
                return
            y,x=self.p[trip.actor],self.p[trip.target]
            arrival=next(e for e in self.log[first:] if e.kind=='arrive' and e.delta['journey']==trip.start)
            request=self.log[next(n for n,t in trip.refs.items() if t=='purpose')]
            need=link(request,'need')
            self.contact33=arrival.id
            try:
                if (not self.acquaintance33(x,y) or x.beast=='frost' and self.t%4!=3
                    or not self.redress33(x,y,need)):
                    last=self.asked33.get((x.id,y.id,'punish'))
                    if not last or link(self.log[last],'arrival')!=arrival.id:
                        self.record('friend_miss',y.id,x.id,why='unavailable',refs={arrival.id:'arrival'})
                else:
                    self.leases[x.id]=self.day+SEASON
                    self.friend_pause31[x.id]=self.day+YEAR
            finally:
                self.contact33=0
            if self.local(y,trip.dest) and not self.guarding(y):
                self.depart(y,trip.origin,'return',refs={arrival.id:'visit'})
            return
        if trip.action!='punish':
            return super().land(trip,reason)
        first=len(self.log)
        super().land(trip,reason)
        arrival=next(e for e in self.log[first:] if e.kind in ('arrive','miss')
                     and e.delta.get('journey')==trip.start)
        if not reason:
            self.punish33(self.p[trip.actor],self.p[trip.target],
                          next(n for n,t in trip.refs.items() if t=='answer'),arrival.id)

    def gift31(self,x,y,memory):
        # Произвольной опеки по факту знакомства больше нет.
        nature=self.nature32(x)
        frozen=self.ice.get(y.home)
        if frozen and 'fire' in nature.methods and (x.beast=='hoard' or fits('thaw',GIFTS.get(x.beast,{}))):
            what,need='thaw',frozen[1]
        else:
            if self.active_guard(y) or not self.adult(y) or x.beast in ('troll','hoard','ghoul','spider','basilisk'):
                return False
            need=next((n for i,n in y.enemies.items() if i!=x.id and n and
                       self.together(y,self.p[i]) and self.offence33(y,i,n)),0)
            if not need or not (nature.methods.intersection(('force','path','ice','claw','fire'))
                                or fits('guard',GIFTS.get(x.beast,{}))):
                return False
            what='guard'
        m=self.request33(x,y,what,need)
        if not m:
            return False
        self.aid_request33=m
        try:
            return super().gift31(x,y,memory)
        finally:
            self.aid_request33=0

    def note_care32(self,x,y,memory,method,need,other=0,extra=(),**data):
        m=getattr(self,'aid_request33',0)
        return super().note_care32(x,y,memory,method,need,other,
                    (*extra,(m,'answer')) if m else extra,**data)

    def shelter33(self,x,y):
        loss=self.displaced33.get(y.id)
        if not loss or x.home!=y.domicile or not self.adult(y):
            return False
        if self.haven33.get(y.id) and self.log[self.haven33[y.id]].day+YEAR>self.day:
            return False
        # Паутина, крона и логово дают временный кров. Ремонт остаётся
        # за строителем. Помощь нужна всем живущим под одной крышей.
        method=next((k for k in ('web','growth','force','path') if k in self.nature32(x).methods),None)
        if not method or method=='web' and self.lit(y.home):
            return False
        m=self.request33(x,y,'shelter',loss)
        if not m:
            return False
        family=[i for i in sorted(self.houses33[self.room33[y.id]].family)
                if self.local(self.p[i],y.home)]
        n=self.record('friend_shelter',x.id,y.id,why=method,many=family,
                      refs={m:'answer',loss:'damage'},until=self.day+YEAR)
        self.haven33.update(dict.fromkeys(family,n))
        return True

    def ask_healing33(self,x,y):
        if (not y.hurt or not self._recent_wound(y)
            or not (fits('mend',GIFTS.get(x.beast,{})) or x is self.fairy_ogre)):
            return False
        reply=self.request33(x,y,'heal',y.hurt)
        if not reply:
            return False
        self.aid_request33=reply
        try:
            return super().care31(x,y,self.habits30[x.id].personal[y.id])
        finally:
            self.aid_request33=0

    def care31(self,x,y,memory):
        if (not y.prisoner and self.together(x,y) and not self.transformed(y)
            and self.service_ready(x.id) and self.acquaintance33(x,y)
            and (self.shelter33(x,y) or self.redress33(x,y))):
            return True
        return super().care31(x,y,memory)

    def life_month(self):
        super().life_month()
        if self.day%SEASON:
            return
        for j in list(self.friends31):
            if self.grievances.get(j) or self.p[j].enemies:
                self.seek33(self.p[j])
        # Просить вправе и тот, кто не стал единственным любимцем зверя.
        for i,h in list(self.habits30.items()):
            x=self.p[i]
            if (x.beast in ('skeleton','devil') or not self.local(x,x.home) or self.guarding(x)
                or x.beast=='dryad' and x.wake>self.day or x.beast in ('spirit','ember') and x.wake>self.t
                or x.beast=='frost' and self.t%4!=3 or not self.service_ready(i)
                or self.friend_pause31.get(i,0)>self.day):
                continue
            for j in list(h.people):
                y=self.p[j]
                if not (y.hurt or j in self.displaced33 or y.enemies or self.grievances.get(j)):
                    continue
                if self.acquaintance33(x,y) and (self.ask_healing33(x,y)
                    or self.shelter33(x,y) or self.redress33(x,y)):
                    self.leases[i]=self.day+SEASON
                    self.friend_pause31[i]=self.day+YEAR
                    break
