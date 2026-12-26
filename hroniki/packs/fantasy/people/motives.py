"""Желания используют прежнюю доступность дьявола, выбор и срок платежа."""
from .skills import skilled
from engine.model import because
from engine.runtime import YEAR
from .desires import Need, FORCE
from ..deeds.epics import Feat
from .reasons import link
from ..data.troubles_data import LOSSES


class Motives39:
    def __init__(self,*a,**kw):
        self.petitions39={}
        self.soul_asks39={}
        self.tithe39={}
        self.vanity39={}
        super().__init__(*a,**kw)

    record_kinds={'courtship','jilted','rival','disgrace','deny','epic_fail','vow',
                  'disfigured','work','marry','spellbound','hell_tithe'}

    def after_record(self,e):
        if e.kind=='hell_tithe':
            self.tithe39[link(e,'origin')]=e.id
            return
        i=e.a
        if not i or i not in self.p or self.p[i].beast:
            return
        x=self.p[i]
        v=x.values
        if e.kind=='work' and (x.odd!='gold' or v['wealth']<85):
            return
        if e.kind=='marry':
            for j in (i,e.b):
                self.petitions39.pop(j,None)
            return
        if i in self.offered or not self.adult(x):
            return
        aim,target,drive='',0,0
        if e.kind in ('courtship','spellbound') and e.delta.get('married'):
            aim,target,drive='desire',e.b,v['family']+x.charm//4
        elif e.kind=='jilted' and e.c:
            aim,target,drive='desire',e.c,v['family']+v['fame']//4
        elif e.kind=='rival' and e.b in self.p and self.p[e.b].money>x.money:
            aim,target,drive='envy',e.b,v['wealth']+x.traits[2]*3
        elif e.kind in ('disgrace','disfigured'):
            aim,drive='shame',v['fame']+v['authority']//4
        elif e.kind=='epic_fail' or (e.kind=='deny' and e.delta.get('request') in ('serve','study')):
            aim,drive='prove',v['fame']+v['knowledge']//4
        elif e.kind=='vow' and e.why=='epic' and not self.renown(x):
            aim,drive='glory',v['fame']+x.ambition*8
        elif e.kind=='work' and x.money<self.price(x,'land'):
            aim,drive='greed',v['wealth']+x.traits[2]*2
        if not aim or drive<98 or (i in self.petitions39 and self.petitions39[i][2]>=drive):
            return
        self.petitions39[i]=(aim,target,drive,e.id)

    def soul39(self,x,n):
        fiend=self.devil
        if not fiend or not fiend.alive:
            return
        gate=link(self.log[link(self.log[n],'origin')],'origin')
        site=self.log[n].loc
        family=[self.p[j] for j in self.kin(x) if self.local(self.p[j],site)
                and self.adult(self.p[j]) and (j,x.id) not in self.excluded]
        for z in [x,*sorted(family,key=lambda y:-self.family_weight(y,x.id))[:1]]:
            if not self.adult(z) or self.transformed(z) or z.id in self.stone:
                continue
            i=z.id
            mine=z is x
            v=z.values
            stake=v['freedom'] if mine else v['family']
            bids={'wait':42+2*z.traits[2]}
            if not mine and (z.spouse==x.id or x.id in z.friends) and v['family']<40:
                bids['forsake']=v['freedom']//2+3*(9-z.traits[1])+20*(z.fear=='death')
            if self.can_ask37(z):
                bids['bargain']=stake//2+v['immortality']//4+2*(9-z.traits[0])
            if self._ready_epic(z) and not self.ban(i,'depart'):
                for key,dest in (('souls',fiend.home),('seal',site)):
                    if key=='seal' and (self.portals.get(site)!=gate or z.traits[0]<5):
                        continue
                    if (i,key) in self.epic_attempts or any(a.key=='epic' and
                        self.epic_tasks[a.vow].kind==key and self.epic_tasks[a.vow].site==dest
                        for a in self.current.values()):
                        continue
                    if dest!=z.home and not self.itinerary(z,z.home,dest,'foot')[1]:
                        continue
                    bids[key]=(stake if key=='souls' else v['justice'])//2+4*z.traits[0]
            act=max(bids,key=bids.get)
            if act=='wait':
                continue
            m=self.record('soul_choice',i,x.id,fiend.id,why=act,refs={n:'loss'},
                          values=bids,personal=mine)
            if act=='forsake':
                z.friends.pop(x.id,None)
                self.excluded.add((i,x.id))
                self.feel(i,x.id,'hatred',50,m)
                if z.spouse==x.id:
                    z.spouse=x.spouse=0
                    self.record('separation',i,x.id,why='fear',
                                refs=because((m,'choice'),(self.pledged.get(i),'marriage')))
            elif act=='bargain':
                self.soul_asks39[i]=(x.id,n,m,stake)
            else:
                task=Feat('souls',fiend.home,fiend.id,n) if act=='souls' else Feat('seal',site,0,gate)
                self._pledge_epic(z,m,task)

    def personal37(self):
        for row in super().personal37():
            x,wish,target,ward,n,urgency,reason=row
            if wish=='cleanse' and not self.willing39(x,n):
                continue
            if wish=='return_dead':
                # При наличии местного знатока сначала можно попросить его.
                if (self.day-self.log[n].day<90 and (x.id,target) not in self.requests_dead
                        and any(self.profession(self.p[j])=='necromancer' and self.can_bind(self.p[j])
                                for j in self.targets(x.home))):
                    continue
            yield row

    def needs37(self):
        yield from super().needs37()
        rescue=any(a.key=='epic' and self.epic_tasks[a.vow].kind=='souls'
                   for a in self.current.values() if not a.end)
        for i,(j,n,m,stake) in list(self.soul_asks39.items()):
            z=self.p[i]
            if (not z.alive or self.souls.get(j)!=n or i in self.offered or not self.p[j].alive
                    or (i,j) in self.excluded):
                del self.soul_asks39[i]
            elif not rescue and self.can_ask37(z) and self.together(z,self.p[j]):
                # Сначала ждут помощи. Взыскание за второй год или разорение
                # меняют решение. Чужую душу без связи с пленником не выкупают.
                bill=self.tithe39.get(n)
                if bill and (self.day-self.log[n].day>=YEAR or self.p[j].money<self.d.JOB_PAY):
                    yield Need(z,'redeem',j,j,m,67+stake//3,'captured_soul',proof=bill)
        for i,(aim,j,drive,n) in list(self.petitions39.items()):
            x=self.p[i]
            if (not x.alive or i in self.offered or self.day-self.log[n].day>YEAR
                    or j and (not self.p[j].alive or self.p[j].beast or (i,j) in self.excluded)):
                del self.petitions39[i]
                continue
            if not self.can_ask37(x) or i in self.current and self.current[i].key in FORCE:
                continue
            # Одной мимолётной зависти мало. Дать обещание дьяволу
            # можно лишь когда обычная попытка уже не помогла.
            if aim=='greed' and not x.debts and not x.food:
                continue
            if aim=='prove' and self.log[n].kind=='deny' and not x.enemies:
                continue
            if aim=='glory' and self.log[n].kind=='vow' and not self.log[n].delta.get('impressions'):
                continue
            urgency=36+drive//2
            if aim in ('envy','greed'):
                missing=(self.p[j].money+1 if j else self.price(x,'land'))-x.money
                if missing>0 and not self.ban(i,'money'):
                    yield Need(x,'wealth',j,0,n,urgency,aim,coins=min(missing,12*self.d.JOB_PAY))
            elif aim=='desire':
                y=self.p[j]
                if (not x.spouse and y.spouse and self.together(x,y) and not y.beast
                        and self.unrelated(x,y) and self.loves.get(i,(0,))[0]==j
                        and self.loves.get(j,(0,))[0]!=i):
                    yield Need(x,'affection',j,j,n,urgency,aim)
            elif not self.renown(x) and any(j!=i and self.adult(self.p[j])
                    and j not in self.stone and (j,i) not in self.excluded for j in self.targets(x.home)):
                yield Need(x,'glory',0,0,n,urgency,aim)

    def grant39(self,r,n):
        x=r.x
        if r.wish=='redeem':
            soul=self.souls.pop(r.target)
            m=self.record('soul_return',x.id,r.target,why='redeem',
                          refs={soul:'origin',n:'pact'},feat='redeem')
            self.saved_souls[r.target]=m
            if not self.souls:
                self.breach=0
            return m
        if r.wish=='affection':
            # Чувство не отменяет действующий брак и не является согласием.
            return self.fall(self.p[r.target],x,'spellbound',n)
        if r.wish=='glory':
            listeners=[j for j in self.targets(x.home) if j!=x.id and self.adult(self.p[j])
                       and j not in self.stone and (j,x.id) not in self.excluded]
            m=self.record('borrowed_fame',x.id,self.devil.id,why=r.obstacle,
                          refs={n:'pact'},many=listeners,until=self.day+YEAR)
            self.vanity39[x.id]=(m,set(listeners))
            return m
        raise ValueError(r.wish)

    def regard(self,i,j):
        base=super().regard(i,j)
        v=self.vanity39.get(j)
        if v and i in v[1] and self.log[v[0]].delta['until']>self.day:
            base+=10
        return base

    def bargain37(self,r):
        # Личный вызов требует доступа к магии. Пленённая душа
        # уже связывает семью с дьяволом, остальные ищут посредника.
        if r.obstacle in ('greed','envy','shame','glory','prove','desire'):
            x=r.x
            caster=next((self.p[j] for j in self.targets(x.home) if
                         skilled(self.p[j],'sorcery') and self.can_work(self.p[j])
                         and j not in x.enemies and 'magic' not in self.scars.get(j,{})),None)
            if not caster:
                return
            r.proof=caster.career.last
        n=super().bargain37(r)
        if not n:
            return
        e=self.log[n]
        x=r.x
        if e.kind=='pact' and r.wish not in FORCE and e.delta['price']!='magic':
            # Встретить учителя можно при любой сделке. Занятие выбирается
            # по интересу и утрате, а не по числу некромантов в мире.
            motive=x.values['knowledge']//2+4*x.traits[3]+x.values['immortality']//4
            motive+=15*(r.wish in ('return_dead','redeem','revelation'))
            stay=42+x.career.rank//4+12*bool(x.order)+12*bool(x.service)
            if (motive>stay and not x.order and not x.service and self.can_work(x)
                    and self.profession(x) not in ('necromancer','novice')):
                if self.devil_lesson(x,n):
                    # Время наставника занято и после взыскания платы.
                    self.devil.wake+=YEAR
                    e.delta.update(study=motive,stay=stay,teacher_free=self.devil.wake)
        return n

    def price_cost(self,x,price):
        cost=super().price_cost(x,price)
        # Потерю средства заработка, сна и страха собственной смерти
        # оценивает сам проситель с учётом текущего занятия и страха.
        if price=='craft' or x.career.trade in LOSSES[price].trade:
            cost+=x.career.rank//6
        if price=='fear' and x.fear=='death':
            cost+=x.values['immortality']//7
        if price=='sleep' and (x.food or x.hurt or x.service):
            cost+=self.d.JOB_PAY
        if price=='shadow' and self.loves.get(x.id):
            cost+=x.values['family']//7
        return cost

    def choose_price37(self,x,wish,target,ward,organ=None):
        if organ:
            return super().choose_price37(x,wish,target,ward,organ)
        scars=self.scars.get(x.id,{})
        v=x.values
        stakes={}

        def bid(key,value):
            if key in scars or key==self.promised.get(x.id):
                return
            if key in ('eye','sight') and 'sight' in scars:
                return
            if key=='craft' and self.profession(x)=='novice':
                return
            stakes[key]=max(stakes.get(key,0),value)

        # За семейное желание можно лишиться продолжения рода, возможности
        # заботиться о родных, общей памяти или взаимности.
        if ward and ward!=x.id:
            if (x.id,ward) not in self.excluded:
                bid('memory',v['family']+2*x.traits[1])
            if (ward,x.id) not in self.excluded and (self.p[ward].alive or wish=='return_dead'):
                bid('estrangement',v['fame']+2*x.traits[1])
            if wish in ('return_dead','heal','affection','redeem') and x.spouse and (
                    not x.female or self.age_years(x)<=41) and not self.ban(x.id,'marry'):
                bid('lineage',v['family']+15-5*len(x.children))
        if wish in ('affection','glory','influence','revolt','revelation'):
            bid('voice',x.leadership+v['authority']//2)
            bid('gullible',v['knowledge']+x.traits[3]*3)
            if wish in ('affection','glory'):
                bid('shadow',v['fame']+2*len(x.friends))
                bid('laugh',x.charm+v['family']//2)
        if wish in ('hunt','save','avenge','revolt','revelation'):
            bid('hand',50+6*x.traits[0])
            bid('sight',45+v['justice']//2)
            if target and self.p[target].home!=x.home:
                bid('leg',45+v['adventure']//2)
        if wish in ('youth','redeem'):
            if self.person37(x,'child_years',0) and wish=='youth':
                bid('child_years',v['family']+25)
            bid('sleep',v['freedom']+8)
            if wish=='redeem' and ward!=x.id:
                bid('shadow',v['family'])
            if x.fear=='death':
                bid('fear',v['immortality']+5)
        if wish in ('restore','ransom','wealth','cleanse'):
            bid('craft',x.career.rank//2+v['knowledge']//2)
            for key in ('voice','hand','sight','smell','hearing','eye','magic'):
                if x.career.trade in LOSSES[key].trade:
                    bid(key,60+x.career.rank//3)
            if wish in ('wealth','ransom'):
                bid('gullible',v['wealth'])
            if wish=='cleanse':
                bid('shadow',v['freedom'])
        return max(stakes,key=stakes.get,default=None)
