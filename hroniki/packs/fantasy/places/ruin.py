"""Разорение и ответ владений. Всем войскам нужны люди, дорога и припасы."""
from collections import defaultdict
from random import Random
from engine.model import because
from engine.runtime import YEAR,SEASON
from ..people.reasons import link
from ..creatures.shadow import odds


class Devastation:
    def __init__(self,seed,**kw):
        self.siege_rng=Random(f'ruin/{seed}')
        self.rage33=defaultdict(list)
        self.alarms33=defaultdict(dict)
        self.marches33={}
        super().__init__(seed,**kw)

    record_kinds={'win','occupation','accord_broken'}

    def after_record(self,e):
        x=self.p[e.a]
        if e.kind=='occupation':
            # В походе у разрушения есть орудие — войско на захваченной земле.
            self.schedule(1,self.outburst33,x,e.id,'conquest')
            return
        if x.id not in self.dangers:
            return
        if e.kind=='accord_broken':
            self.rage33[x.id].append(e.id)
            return
        attack=self.log[link(e,'contest')]
        if not attack or attack.kind!='attack':
            return
        if e.why=='enforce':
            motive=self.log[link(attack,'motive')]
            reason='refusal' if motive and motive.kind=='threat_carried' else 'reprisal'
        elif attack.b==x.id and attack.why in ('hunt','avenge','save','relic'):
            reason='hunted'
        else:
            return
        self.schedule(1,self.outburst33,x,e.id,reason)

    def source33(self,x,loc):
        power=self.powers.get(x.id)
        host=power.army if power else None
        if host and host.loc==loc and host.size and power.campaign and not power.end:
            return 'siege',host.size
        if not self.local(x,loc) or x.id in self.stone:
            return '',0
        if x.id not in self.dangers:
            return '',0
        methods=self.nature32(x).methods
        # Двор можно спалить или раздавить. Одного укуса или заклятия
        # взгляда недостаточно, чтобы разрушить село.
        if 'fire' in methods:
            method='fire'
        elif 'ice' in methods and self.t%4==3:
            method='frost'
        elif 'force' in methods and self.strength(x)>=15:
            method='smash'
        else:
            return '',0
        return method,int(self.strength(x))

    def outburst33(self,x,proof,why):
        inc=self.log[proof]
        loc=inc.loc
        method,power=self.source33(x,loc)
        if not method or not x.alive or x.prisoner or (x.beast and self.peace(x)):
            return
        trail=self.rage33[x.id]
        trail[:]=[n for n in trail if self.day-self.log[n].day<=4*YEAR and self.log[n].loc==loc]
        previous=trail[-3:]
        trail.append(proof)
        # Близкий в зоне удара, стена и свет
        # меняют цену эскалации. Гнев накапливается только за местные события.
        nature=self.nature32(x) if x.beast else None
        h=self.habits30.get(x.id)
        friend=self.choose_favourite(x,h) if h else 0
        near=friend and self.together(x,self.p[friend])
        temper=x.traits[3]+(nature.cruelty if nature else x.traits[2])
        score=temper+4*len(previous)+{'refusal':5,'conquest':3,'hunted':2,'reprisal':0}[why]
        score-=int(bool(near))*(x.traits[1]+3)
        p,s=self.provinces[loc],self.s[loc]
        if method=='frost' and self.lit(loc):
            return
        # Разлёт огня даёт ущерб и без намерения сровнять место с землёй.
        spill=inc.delta.get('method')=='fire'
        capacity=max(1,p.capacity//300)
        force=(power//4 if method=='siege' else power*(2 if method in ('fire','frost') else 1))
        maximum=min(100,force*2//capacity)
        percent=min(maximum,max(0,(score-15)*17))
        if spill:
            percent=max(percent,min(20,maximum))
        percent=max(0,percent-s.wall*5)
        if percent<10:
            percent=0
        decision=self.record('fury',x.id,friend if near else 0,why=why,loc=loc,
            refs=because((proof,'incident'),*((n,'earlier') for n in previous),
                         (h.personal[friend] if near else 0,'bond')),
            score=score,power=power,percent=percent,method=method,wall=s.wall)
        if percent:
            self.ravage33(x,decision,method,percent)
            trail.clear()

    def ravage33(self,x,decision,method,percent):
        loc=self.log[decision].loc
        p,s=self.provinces[loc],self.s[loc]
        # Число фоновых дворов — оценка, четыре жителя на двор.
        roofs=(p.capacity+3)//4
        before=roofs*(100-min(p.ruins,100))//100
        p.ruins=min(100,p.ruins+percent)
        after=roofs*(100-p.ruins)//100
        losses=min(p.people,p.people*percent//500)
        food=p.grain*percent//100
        stock=self.stores[loc]*percent//100
        money=p.money*percent//100
        p.grain-=food
        self.stores[loc]-=stock
        p.money-=money
        p.people-=losses
        p.graves+=losses
        self.flows['died']+=losses
        p.loyalty=max(5,p.loyalty-percent//3)
        wall=s.wall
        s.wall=max(0,wall-(percent+32)//33)
        n=self.record('devastation',x.id,why=method,loc=loc,
            refs=because((decision,'choice'),(p.last,'land')),loss=losses,percent=percent,
            living=p.people,stock=stock,grain=food,money=money,before=before,after=after,
            wall=wall,remaining=s.wall,realm=p.realm)
        p.last=n
        if wall and not s.wall:
            s.breach=n
            self.routes.clear()
        self.break_site33(loc,n,100 if after==0 else percent)
        # Неименные беженцы действительно переезжают. Именные жители
        # теряют дом даже в отъезде, но ранения получают лишь на месте.
        self.migrate(p,p.people*percent//180,n,'flight')
        for i in list(self.targets(loc)):
            y=self.p[i]
            if (i==x.id or i not in self.displaced33 or y.domicile!=loc or self.active_guard(y)
                or self.means(y,'ruin') or not self.local(y,loc) or self.siege_rng.randrange(200)>=percent):
                continue
            y.hurt=self.record('wound',i,x.id,why=method,loc=loc,refs={n:'ruin'},injured=i)
            self.wakeup(y)
        if percent>=30 or losses>=30 or not after:
            self.report33(x.id,p.realm,n,loc)

    def report33(self,i,realm,source,start):
        g=self.g[realm]
        ruler=self.p.get(g.ruler)
        if not ruler or i==ruler.id:
            return
        days,path=self.itinerary(ruler,start,g.seat,'foot')
        if not path:
            return
        n=self.record('distress',0,i,why='ruin',loc=start,refs={source:'disaster'},
                      realm=realm,route=path,days=max(1,days))
        self.schedule(max(1,days),self.council33,i,realm,n,False)

    def council33(self,i,realm,notice,ally,waited=0):
        x=self.p[i]
        e=self.log[notice]
        loc=e.loc
        g=self.g[realm]
        ruler=self.p.get(g.ruler)
        if not ruler or not self.local(ruler,g.seat) or ruler.id==i:
            if waited<SEASON and ruler and ruler.id!=i:
                self.schedule(30,self.council33,i,realm,notice,ally,waited+30)
                return
            self.record('relief_unheard',0,i,why='absent',loc=g.seat,refs={notice:'message'},realm=realm)
            return
        if not x.alive or x.prisoner:
            self.record('relief_cancel',ruler.id,i,why='over',loc=g.seat,refs={notice:'message'})
            return
        reports=self.alarms33[i]
        if not ally:
            reports[realm]=notice
        available=sum(p.people for p in self.recruiting_lands(g))
        old=self.field_hosts.get(realm)
        busy=realm in self.marches33 or bool(old and old.size)
        stake=available//(14 if g.war else 7)
        size=min(stake,g.treasury//2)
        days,path=self.itinerary(ruler,g.seat,loc,'march')
        why=('busy' if busy else 'closed' if not path else 'short' if size<140
             else 'refuse' if ally and (g.war or ruler.traits[0]+ruler.traits[1]<7) else 'march')
        n=self.record('relief_council',ruler.id,i,why=why,loc=g.seat,
            refs=because((notice,'message'),(g.war,'border'),(g.office,'title')),
            realm=realm,target=loc,available=available,levy=size,ally=ally,waited=waited)
        if not ally and any(r!=realm for r in reports):
            self.call_allies33(i,realm,n,loc)
        if why!='march':
            return
        u=self.muster(g,n,size)
        if not u or not u.size:
            return
        # Походный отряд отделён от пограничного войска. Те же
        # мобилизованные не могут воевать в двух местах одновременно.
        self.field_hosts.pop(realm,None)
        self.upkeep_host(u)
        if not u.size:
            return
        cost=min(g.treasury,u.size)
        g.treasury-=cost
        order=self.record('relief_march',ruler.id,i,why='ally' if ally else 'defend',loc=g.seat,
            refs={n:'decision',u.last:'host'},host=u.id,size=u.size,days=max(1,days),
            route=path,paid=cost,target=loc,realm=realm)
        self.marches33[realm]=order
        u.remember(order)
        self.schedule(max(1,days),self.arrive33,u,i,loc,order,ally)

    def call_allies33(self,i,realm,n,loc):
        g=self.g[realm]
        for k,other in self.g.items():
            if (k==realm or k in self.marches33 or not other.ruler or other.ruler==i
                or g.war and g.enemy==k):
                continue
            days,path=self.itinerary(self.p[g.ruler],g.seat,other.seat,'foot')
            if not path:
                continue
            m=self.record('relief_appeal',g.ruler,i,other.ruler,loc=loc,why='common',
                          refs={n:'warning'},route=path,days=max(1,days))
            self.schedule(max(1,days),self.council33,i,k,m,True)

    def battle23(self,a,b,p,source,**kw):
        # У обычного боя предел ущерба 90%. Бой на пепелище
        # не должен отстроить десятую часть села.
        before=p.ruins
        result=super().battle23(a,b,p,source,**kw)
        p.ruins=max(before,p.ruins)
        return result

    def arrive33(self,u,i,loc,n,ally):
        self.marches33.pop(u.realm,None)
        x=self.p[i]
        u.loc=loc
        p=self.provinces[loc]
        g=self.g[u.realm]
        method,power=self.source33(x,loc)
        if (not x.alive or x.prisoner or not method or not self.p[u.owner].alive
            or g.ruler!=u.owner or x.beast and self.peace(x)):
            lost=self.record('relief_miss',u.owner,i,why='changed',loc=loc,refs={n:'march'})
            self.dismiss(u,'relief',lost)
            return
        if method=='siege':
            leader=self.powers[i]
            result=self.battle23(u,leader.army,p,n)
            if result:
                fight=self.log[result]
                leader.remember(result)
                front=self.front_open
                if front and front.who==i:
                    front.steps.append(result)
                    front.loss+=sum(loss for loss,j in zip(fight.delta['losses'],fight.delta['hosts'])
                                    if not self.armies[j].dead)
                    front.sides.add(u.owner)
                if fight.a==u.owner and p.master==i and loc in leader.lands:
                    p.master=0
                    p.loyalty=min(100,p.loyalty+35)
                    p.last=p.memory=self.record('liberation',i,why='release',loc=loc,
                        refs={leader.lands.pop(loc):'occupation',result:'cause'},subjects=p.people)
                    if front and front.who==i and loc in front.taken:
                        front.taken.remove(loc)
                        front.defeats+=1
                elif fight.a==i and not ally:
                    self.call_allies33(i,u.realm,result,loc)
            self.dismiss(u,'relief',result or n)
            return
        strength=round(self.campaign_side(u,(),0),2)
        enemy=power*(18 if method=='fire' else 12)
        probability=odds(strength,enemy)
        roll=self.siege_rng.random()
        victory=roll<probability
        loss=min(u.size,max(1,round(u.size*(.06 if victory else .4)*(1.5-probability))))
        m=self.record('relief_battle',u.owner,i,why='win' if victory else 'defeat',loc=loc,
            refs={n:'march',p.last:'land'},host=u.id,size=u.size,loss=loss,
            power=strength,enemy=enemy,probability=probability,roll=roll)
        p.last=m
        self.damage(u,loss,p)
        u.remember(m)
        if victory:
            self.kill_or_save(self.p[u.owner],x,m,'campaign')
        elif not ally:
            self.call_allies33(i,u.realm,m,loc)
        self.dismiss(u,'relief',m)
