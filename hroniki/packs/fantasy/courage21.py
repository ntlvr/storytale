"""Stage 21. A resident may refuse a proposed method without giving up the goal."""
from collections import Counter
from dataclasses import replace
from random import Random
from engine.model import because,chance
from engine.packages import manifest
from .lives import VIOLENT
from .parties import capacity
from .epics import DIFFICULTY


def world(seed,years=100,stage=21):
    from . import build
    w=build(seed,manifest('fantasy')|dict(stage=stage,without=()))
    w.d.YEARS=years
    return w


def related(x,i,p):
    return i and i!=x.id and (i==x.spouse or i in x.children or i in x.parents
                 or i in p and bool(set(x.parents)&set(p[i].parents)-{0}))


class Courage:
    def __init__(self,seed,**kw):
        self.caution=Random(f'caution/{seed}')
        self.training21=Counter()
        self.fought=Counter()
        self.backoff=Counter()
        self.prepared={}
        self.init_wild()
        self.init_binding()
        super().__init__(seed,**kw)
        self.ready_wild()

    record_kinds={'win'}
    def after_record(self,e):
        for i in {e.a,e.b}:
            self.fought[i]+=1

    def companions(self,x,y=None):
        return [self.p[i] for i,m in self.teams.get(x.id,{}).items()
                if self.p[i].alive and not self.p[i].prisoner and m.morale>=20
                and (not y or i!=y.id and not (self.p[i].simple and self.ruler(y.id)))
                and self.can_help(self.p[i],x)]

    def stakes(self,x,act,y,ward,source):
        if act=='save' and ward and self.p[ward].prisoner:
            return 'love' if x.spouse==ward else 'rescue'
        if act=='avenge' and (related(x,ward,self.p) or ward in self.p and self.p[ward].spouse==x.id):
            return 'revenge'
        if act=='escape' and x.prisoner:
            return 'despair'
        if act=='raid' and x.service and self.g[x.clan].war:
            return 'orders'
        if act in ('aid','join') and ward:
            if related(x,ward,self.p):
                return 'love' if x.spouse==ward else 'family'
            if ward in x.debts or x.service==ward:
                return 'duty'
        if act=='underworld' and related(x,ward,self.p):
            return 'love'
        if act in ('evacuate','seal','souls','tribute','cleanse','frost','convoy','bridge') and source:
            return 'rescue'
        if act=='hunt' and source and self.log[source].kind=='vow' and self.log[source].delta.get('feat')=='necromancer':
            return 'rescue'
        if act=='rob' and x.food and self.budget(x)<self.d.JOB_PAY:
            return 'despair'
        return ''

    def uncertainty(self,x,rumour):
        return (.27+.28*rumour)/(1+.22*self.fought[x.id]+.3*self.training21[x.id])

    def perceive(self,x,y,act,own,support,foe,team,rumour):
        return own,support,foe,{}

    def weigh(self,x,y,act,source,ward=0,team=None,threat=None,base=None,refs=None):
        """No rolls from the actual contest. Self-confidence, local information
        and relevant experience bias the actor's estimate in different directions."""
        team=self.companions(x,y) if team is None else team
        if act=='duel':
            team=[]
        motive=self.log[source] if source else None
        rumour=bool(motive and motive.why=='rumor')
        strong=self.stakes(x,act,y,ward,source)
        brave=x.traits[0]
        pride=x.odd in ('fame','rebel') or brave>=8
        error=self.uncertainty(x,rumour)
        # Estimate from visible equipment and companions. Enemy reinforcements
        # aren't known until they actually intervene.
        own=self.strength(x)
        support=sum(self.strength(z) for z in team)
        foe=threat if threat is not None else self.strength(y)
        if y and y.beast:
            l,r=self.estimate_wild(x,y,team)
            own,support,foe=own*l,support*l,foe*r
        if act in ('revolt','rule','claim'):
            foe+=self.garrison(self.g[x.clan])
        if act=='raid':
            foe+=self.s[y.home].wall
        own,support,foe,noticed=self.perceive(x,y,act,own,support,foe,team,rumour)
        bias=self.caution.uniform(-error,error)+(.13 if pride else 0)
        estimate=chance((own+support)*(1+bias),foe) if base is None else base+bias*.4
        if y and y.beast=='basilisk' and 'truth' in x.goods:
            estimate=.98
        estimate=max(.002,min(.99,estimate))
        hazard='creature' if y and y.beast else 'death' if x.fear=='death' else 'cell' if x.fear=='cell' else 'defeat'
        limit=.64-.027*brave+.1*(x.fear=='death')+.045*(x.fear=='cell')
        if y and y.beast and not team and not self.qualified(x):
            limit+=.1
        if 'fear' in self.scars.get(x.id,{}):
            limit=.08
        if self.stage>=27:
            # Подтверждённая услуга может перевесить осторожность.
            if self.stage>=31:
                noticed['alone31']=not team
            limit=self.resolve_limit(x,y,act,ward,limit,noticed)
        afraid=estimate<limit
        resolve=(brave+x.traits[3 if strong=='revenge' else 1])/18
        take=not afraid or bool(strong and estimate>=max(.025,limit-.19-.36*resolve))
        if strong=='despair' and act=='escape' and x.prisoner and brave>=7:
            take=True
        why=strong or ('companions' if support else 'strength')
        if not take:
            why='survival'
        links=dict(refs or {})
        if self.stage>=31:
            self.check_condition(noticed,estimate,strong,resolve,take)
        if 'quirk_limit' in noticed:
            # Сравниваем тот же замысел и ту же оценку сил до округления.
            self.check_quirk(noticed,estimate,strong,resolve,take)
        if self.stage>=29 and 'obligation' in noticed:
            prior=noticed['prior_limit']
            without=estimate>=prior or bool(strong and estimate>=max(.025,prior-.19-.36*resolve))
            noticed['changed_by_past']=take!=without
            noticed['helped_by_debt']=take and not without and noticed['influence']=='obligation'
        if self.stage>=27 and x.id in self.turns:
            # Контроль с прежней чертой при той же оценке сил. Не делаем
            # второй бросок. Выделяем только влияние порога и решимости.
            n=self.turns[x.id]
            data=self.log[n].delta
            diff=data['after']-data['before']
            old_brave=brave-diff if data['trait']==0 else brave
            anger=diff if data['trait']==3 else 0
            old_limit=limit+(.027*(brave-old_brave) if 'fear' not in self.scars.get(x.id,{}) else 0)
            old_limit+=.025*anger*(act=='avenge')
            old_resolve=resolve-(brave-old_brave+anger*(strong=='revenge'))/18
            before=estimate>=old_limit or bool(strong and estimate>=max(.025,old_limit-.19-.36*old_resolve))
            if strong=='despair' and act=='escape' and x.prisoner and old_brave>=7:
                before=True
            if self.stage>=34:
                before=self.former_choice(x,y,act,ward,team,estimate,strong,data)
            if before!=take:
                noticed.update(character_source=n,would_accept=before)
                links.setdefault(n,'character')
        if source:
            links.setdefault(source,'motive')
        for z in team:
            member=self.teams.get(x.id,{}).get(z.id)
            if member:
                links[member.join]='company'
        return self.record('risk',x.id,y.id if y else 0,ward,why=act,refs=links,
                     own=round(own,2),support=round(support,2),enemy=round(foe,2),
                     expected=round(estimate,5),threshold=round(limit,4),accept=take,
                     fear=hazard,afraid=afraid,cause=why,stake=strong,rumour=rumour,
                     proud=pride,experience=self.fought[x.id],uncertainty=round(error,4),
                     team=[z.id for z in team],trade=x.career.trade,**noticed)

    def reconsider(self,x,y,g,act,n,prefer='',plan=0):
        """Take a real step or abandon this goal. No free re-roll of the same attack."""
        key=x.id,g.start
        self.backoff[key]+=1
        repeat=self.backoff[key]
        if plan and prefer!='work':
            repeat=1  # Forecast already limits the total number of steps.
        a=self.current.get(x.id)
        fee=self.d.JOB_PAY
        def mark(method,b=0,proof=0,**data):
            m=self.record('rethink',x.id,b or y.id,g.c,why=method,
                  refs=because((n,'risk'),(proof,'result'),(plan,'forecast')),method=method,attempt=act,target=y.id,**data)
            self.prepared[key]=m
            g.last=m
            return m
        def wait():
            x.blocked=max(x.blocked,self.t+1)
            self.wakeup(x)
        buy={'relic':'trade','save':'ransom','escape':'bribe'}.get(act)
        if prefer=='work' and not x.prisoner and repeat<=3 and self.station(x)==x.home:
            m=mark('work')
            return super().undertake(x,None,g,'work',0,because((m,'preparation'),(g.start,'motive')))
        if prefer in ('',buy) and buy and not y.beast and repeat<=2 and self.budget(x)>=self.price(x,buy,y):
            m=mark(buy)
            return super().undertake(x,y,g,buy,y.id,because((m,'preparation'),(g.start,'motive')))
        if not x.prisoner and repeat<=3 and prefer!='withdraw':
            if (prefer in ('','recruit') and act not in ('duel','rob') and a and a.goal is g and
                    len(self.teams[x.id])<capacity(x) and y.id==g.b):
                z=self.recruit(x,a,self.strength(y))
                if z:
                    mark('recruit',z.id,self.teams[x.id][z.id].join)
                    return wait()
            locals_=[self.p[i] for i in self.targets(x.home)
                     if i not in (x.id,y.id) and not self.p[i].beast and self.t-self.p[i].born>=64]
            free=self.budget(x)
            if prefer in ('','hire') and y.beast and free>=4*fee and repeat<=2 and act=='hunt':
                hunters=[z for z in locals_ if self.qualified(z) and self.paid_escort(z) and self.strength(z)>self.strength(x)
                         and z.id not in self.captain and not self.guarding(z)]
                for z in sorted(hunters,key=self.strength,reverse=True)[:3]:
                    if any(not t.end and not t.cancelled and t.b==y.id and t.key=='hunt' for t in z.goals):
                        continue
                    if self.stage>=34:
                        if (not self.together(x,z) or z.id in self.current or y.id in z.friends
                                or x.id in z.enemies or self.ban(z.id,'attack') or z.blocked>self.t):
                            continue
                        consent=self.weigh(z,y,'hunt',g.start)
                        if not self.log[consent].delta['accept']:
                            continue
                    m=mark('hire',z.id,paid=4*fee)
                    if self.stage>=34:
                        self.log[m].refs[consent]='consent'
                    self._move_cash(x,z,m,4*fee)
                    self.aim(z,'hunt',y.id,0,m,78)
                    g.cancelled=True
                    return
            weapon=x.equipment['weapon']
            smith=next((z for z in locals_ if z.career.trade=='forging' and self.can_work(z) and weapon
                         and weapon.quality<min(4,1+z.career.rank//30)),None)
            if prefer in ('','arm') and free>=fee*2 and smith and repeat<=2:
                m=mark('arm',smith.id,paid=fee*2,weapon=weapon.name,quality=weapon.quality+1)
                self._move_cash(x,smith,m,fee*2)
                x.equipment['weapon']=replace(weapon,source=m,quality=weapon.quality+1)
                return wait()
            skill=self.battle_skill(x)
            tutor=max((z for z in locals_ if z.skills[skill]>x.skills[skill] and self.qualified(z) and self.paid_escort(z)),
                      key=lambda z:z.skills[skill],default=None)
            if prefer in ('','train') and tutor and free>=fee and self.training21[x.id]<4:
                m=mark('train',tutor.id,paid=fee,skill=skill,level=x.skills[skill]+1)
                self._move_cash(x,tutor,m,fee)
                x.skills[skill]+=1
                x.school=m
                self.training21[x.id]+=1
                return wait()
        lord=self.g[x.clan].ruler
        if y.beast and act in ('hunt','avenge','save') and lord and lord!=x.id and y.id in self.dangers:
            m=mark('petition',lord)
            if self.dangers[y.id].next_call<=self.t:
                self.commission_hunt(y,y.home,m)
        else:
            m=mark('shame' if act in ('duel','revolt','rule','hunt') else 'retreat')
        g.cancelled=True
        if a and a.goal is g and not a.end:
            self.close(a,'quit',m)
        if act=='rob' and not x.prisoner:
            self.aim(x,'rich',0,0,m,42)
        if x.alive:
            self.wakeup(x)

    def check_method(self,x,y,g,act,refs):
        prev=self.prepared.get((x.id,g.start))
        if prev:
            refs[prev]='preparation'
        n=self.weigh(x,y,act,g.start,g.c,refs=refs)
        if not self.log[n].delta['accept']:
            self.reconsider(x,y,g,act,n)
            return False
        refs[n]='risk'
        return True

    def undertake(self,x,y,g,act,b,refs):
        if act in VIOLENT and not self.check_method(x,y,g,act,refs):
            return
        return super().undertake(x,y,g,act,b,refs)

    def fight(self,x,y,g,act,refs):
        # Recheck after travelling, losing or recruiting companions and for
        # fights initiated directly by another subsystem.
        prior=next((self.log[i] for i,t in refs.items() if t=='risk'),None)
        if not prior or prior.day!=self.day or prior.b!=y.id:
            if prior:
                refs[prior.id]='departure_risk'
            if not self.check_method(x,y,g,act,refs):
                return
        return super().fight(x,y,g,act,refs)


    def propose(self,x,z,a,danger,fee):
        accepted,trust,loyalty,score,veto=super().propose(x,z,a,danger,fee)
        if accepted and danger:
            enemy=self.p.get(a.goal.b) if a.goal and a.goal.b else None
            n=self.weigh(z,enemy,'join',a.vow,x.id,[x,*self.companions(x,enemy)],danger)
            if not self.log[n].delta['accept']:
                self.record('rethink',z.id,x.id,why='decline',refs={n:'risk'},method='decline')
                return False,trust,loyalty,score,True
        return accepted,trust,loyalty,score,veto

    def allow_support(self,z,x,y,attack):
        if not hasattr(z,'simple'):
            # A wild creature has no citizenship, loyalty or human obligations.
            return False
        if not super().allow_support(z,x,y,attack):
            return False
        if z.beast:
            return True
        n=self.weigh(z,y,'aid',attack,x.id,[x])
        if self.log[n].delta['accept']:
            return True
        self.record('rethink',z.id,x.id,why='stand_aside',refs={n:'risk'},method='stand_aside')
        return False

    def _attempt_epic(self,x,a,t):
        if t.kind=='necromancer':
            return super()._attempt_epic(x,a,t)
        party=self.companions(x)
        power=self.strength(x)+sum(self.strength(z)*.5 for z in party)
        power+=self.professional_help(x,t.kind) if self.stage>=26 else max(x.career.rank//12,x.values['knowledge']//14)
        base=min(.94,max(.15,.65+.03*(power-DIFFICULTY[t.kind])))
        n=self.weigh(x,None,t.kind,a.vow,t.target if t.kind=='underworld' else 0,
                     party,DIFFICULTY[t.kind],base)
        if not self.log[n].delta['accept']:
            exit_id=self.record('rethink',x.id,why='retreat',refs={n:'risk'},method='retreat')
            return self._epic_result(a,False,'withdrawn',proof=exit_id)
        start=len(self.log)
        result=super()._attempt_epic(x,a,t)
        for e in self.log[start:]:
            if e.kind in ('ash_trial','refugees','epic_oath') and e.a==x.id:
                e.refs[n]='risk'
        return result

    def _descend(self,a,site,party):
        x=party[0]
        if self.budget(x)<self.d.JOB_PAY:
            return super()._descend(a,site,party)
        n=self.weigh(x,None,'explore',a.vow,team=party[1:],threat=site.difficulty,
                     base=.98-site.difficulty*.04+.05*(len(party)-1)+.02*max(
                         (z.career.rank//8 if z.career.trade in ('mining','scout','stone') else 0)
                         +5*self.antique_power(z.id,'path') for z in party))
        if not self.log[n].delta['accept']:
            return self.close(a,'withdrawn',self.record('rethink',x.id,why='retreat',
                                  refs={n:'risk'},method='retreat'))
        start=len(self.log)
        result=super()._descend(a,site,party)
        for e in self.log[start:]:
            if e.kind=='descent':
                e.refs[n]='risk'
        return result

