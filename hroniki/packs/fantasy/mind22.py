"""Limited foresight. Plans consume existing actions and resources, one turn at a time."""
from collections import Counter, defaultdict
from random import Random
from engine.model import because,chance
from .lives import VIOLENT
from .parties import capacity


def horizon(iq):
    return 1+(iq-1)//3


def forecast(iq,cash,wage,moves,force,enemy,threshold,urgency,remaining=4):
    """Enumerate feasible prefixes. A forecast does not execute its own tail.
    Each offer is (name, expense, change in strength, terminal utility)."""
    plans=[]
    def extend(path,coins,power,spent):
        if len(path)>=min(horizon(iq),remaining):
            return
        for mode,cost,gain,utility in moves:
            if mode in path or cost>coins:
                continue
            seq=path+(mode,)
            p=chance(power+gain,enemy)
            penalty=(spent+cost)/max(1,wage)*.04+len(seq)*(.035+.035*urgency)
            if utility or p>=threshold:
                plans.append((round((utility or p)-penalty,4),seq,round(p,4)))
            elif gain:
                extend(seq,coins-cost,power+gain,spent+cost)
        if wage and any(cost>coins and mode not in path for mode,cost,_,_ in moves):
            extend(path+('work',),coins+wage,power,spent)
    extend((),cash,force,0)
    return sorted(plans,key=lambda r:(-r[0],len(r[1]),r[1]))


class Reason:
    def __init__(self,seed,**kw):
        self.intellect_rng=Random(f'intellect/{seed}')
        self.previous_plan={}
        self.deliberations={}
        super().__init__(seed,**kw)

    def add(self,*args,**kw):
        x=super().add(*args,**kw)
        if not x.beast:
            x.intellect=self.intellect_rng.randint(1,10)
        return x

    def uncertainty(self,x,rumour):
        return super().uncertainty(x,rumour)*(1.65-.145*x.intellect)+.08*rumour

    def perceive(self,x,y,act,own,support,foe,team,rumour):
        iq=x.intellect
        basis='task'
        if y:
            if x.home==y.home and self.present(y.id):
                basis='sight'
                # A skilled observer takes visible armour into account.
                weight=(iq-1)/10
                own*=1-weight*(1-self.strike(x,y)['net']/max(.25,self.strength(x)))
                foe*=1-weight*(1-self.strike(y,x)['net']/max(.25,self.strength(y)))
            else:
                basis='rumour' if rumour else 'estimate'
                # No knowledge of distant wounds, arms, treasure or reinforcements.
                foe=22 if y.beast else 17 if act in ('rule','claim','revolt','raid') else 12
                if rumour and iq>=7:
                    foe*=1.15
        return own,support,foe,dict(intellect=iq,basis=basis)

    def options(self,x,g,near):
        # Compare concrete alternatives offered by the existing world. Keep the
        # original emotional utility and never read the other person's thoughts.
        opts=list(super().options(x,g,near))
        if not opts:
            return
        iq=x.intellect
        if len(opts)==1 and g.key not in ('rich','repay','learn','serve','save','family'):
            yield opts[0]
            return
        first=max(opts,key=lambda opt:opt[0])
        scope=[first]+[o for o in opts if o is not first][:iq//2]
        adjusted=[]
        for score,act,b,goal in scope:
            y=self.p.get(b)
            delta=0
            if act=='work':
                pay=self.job_pay(x)
                if self.station(x) is None:
                    continue
                delta=pay/self.d.JOB_PAY*12-3*(self.station(x)!=x.home)
            elif act in ('rob','betray') and y:
                threat=self.strength(y) if y.home==x.home else 12
                delta=-38*(1-chance(self.strength(x),threat))-8*(b in x.friends)
            elif act in ('marry','ask','borrow','serve','study','trade','bribe','ransom') and y:
                delta=7*(b in x.friends)-26*(b in x.enemies)-4*(x.home!=y.home)
                if act in ('trade','bribe','ransom'):
                    delta+=9-10*(self.budget(x)<self.price(x,act,y))
            elif act=='buy':
                delta=18 if x.money>=self.price(x,'buy') else -40
            utility=round(score+delta*(iq-1)/9,2)
            adjusted.append((utility,act,b,goal))
        if adjusted:
            best=max(adjusted,key=lambda o:o[0])
            if len(opts)>1:
                self.deliberations[x.id,g.start]=(self.day,first[1:3],best[1:3],[(a,b,s) for s,a,b,_ in adjusted])
            yield from adjusted

    def undertake(self,x,y,g,act,b,refs):
        choice=self.deliberations.pop((x.id,g.start),None)
        if choice and choice[0]==self.day and choice[2]==(act,b) and (
                choice[1]!=choice[2] or g.key in ('rich','repay','survive')):
            refs[self.record('consider',x.id,b,why=g.key,refs=because((g.start,'motive')),
                 intellect=x.intellect,alternatives=choice[3],initial=choice[1],chosen=act,
                 changed=choice[1]!=(act,b),income=self.job_pay(x),money=x.money)]='reason'
        return super().undertake(x,y,g,act,b,refs)

    def reconsider(self,x,y,g,act,n):
        key=x.id,g.start
        risk=self.log[n].delta
        previous=self.previous_plan.get(key)
        fee=self.d.JOB_PAY
        cash=self.budget(x)
        wage=0
        offers=[]
        buy={'relic':'trade','save':'ransom','escape':'bribe'}.get(act)
        if buy and not y.beast and self.backoff[key]<4:
            offers.append((buy,self.price(x,buy,y),0,.93-.2*(y.id in x.enemies)))
        if not x.prisoner and self.backoff[key]<4:
            locals_=[self.p[i] for i in self.targets(x.home) if i not in (x.id,y.id)
                     and not self.p[i].beast and self.t-self.p[i].born>=64]
            skill=self.battle_skill(x)
            weapon=x.equipment['weapon']
            adventure=self.current.get(x.id)
            if self.station(x)==x.home and self.backoff[key]<3:
                wage=self.job_pay(x)
            if (act not in ('duel','rob') and adventure and adventure.goal is g and y.id==g.b
                    and len(self.teams[x.id])<capacity(x) and locals_):
                offers.append(('recruit',0,max(self.strength(z) for z in locals_),0))
            if y.beast and act=='hunt' and self.backoff[key]<4 and any(
                    self.qualified(z) and self.paid_escort(z) and self.strength(z)>self.strength(x) and
                    z.id not in self.captain and not self.guarding(z) for z in locals_):
                offers.append(('hire',4*fee,0,.81))
            if self.training21[x.id]<4 and any(z.skills[skill]>x.skills[skill] and self.qualified(z) and self.paid_escort(z) for z in locals_):
                offers.append(('train',fee,1+(.14*self.strength(x) if y.beast else 0),0))
            if weapon and self.backoff[key]<4 and any(z.career.trade=='forging' and self.can_work(z) and
                    weapon.quality<min(4,1+z.career.rank//30) for z in locals_):
                offers.append(('arm',2*fee,1.5,0))
        force=risk['own']+risk['support']
        limit=risk['threshold']-(.2 if risk['stake'] else 0)
        paths=forecast(x.intellect,cash,wage,offers,force,risk['enemy'],limit,bool(risk['stake']),4-self.backoff[key])
        moves=paths[0][1] if paths and paths[0][0]>0 else ('withdraw',)
        old=self.log[previous].delta['steps'][1:] if previous else ()
        plan=self.record('forecast',x.id,y.id,why=act,refs=because((n,'risk'),(previous,'previous_plan')),
                         intellect=x.intellect,wealth=cash,income=wage,offers=offers,
                         steps=moves,alternatives=len(paths),predicted=paths[0][2] if paths else None,
                         revised=bool(previous and tuple(old)!=moves),goal=g.start)
        self.previous_plan[key]=plan
        return super().reconsider(x,y,g,act,n,moves[0],plan)


def cognition(w):
    bands=defaultdict(Counter)
    for x in w.p.values():
        if hasattr(x,'intellect'):
            bands[(x.intellect-1)//3 if x.intellect<7 else 2]['people']+=1
    for e in w.log[1:]:
        d=e.delta
        if e.kind not in ('risk','forecast','consider','win'):
            continue
        if e.kind=='win':
            a=next((w.log[i] for i,t in e.refs.items() if t=='contest'),None)
            if not a or a.kind!='attack':
                continue
            r=next((w.log[i] for i,t in a.refs.items() if t=='risk'),None)
            if not r:
                continue
            d=r.delta
        b=bands[min(2,(d['intellect']-1)//3)]
        if e.kind=='forecast':
            b['plans']+=1
            b['multiple']+=len(d['steps'])>1
            b['revised']+=d['revised']
            b['work']+=d['steps'][0]=='work'
        if e.kind=='consider':
            b['consider']+=1
            b['changed']+=d['changed']
            b['earn']+=d['changed'] and d['chosen']=='work'
        if e.kind=='win':
            b['fights']+=1
            b['error']+=abs(d['expected']-e.delta['probability'])
    return dict(bands)


def examples(w):
    """Keep links to actions actually performed, not just to predicted steps."""
    first={}
    log=w.log
    for e in log[1:]:
        if e.kind=='work':
            source=next((log[i] for i,kind in e.refs.items() if kind=='reason'),None)
            if source and source.kind=='consider' and source.delta['changed'] and source.delta['initial'][0]=='rob':
                first.setdefault('wage',dict(resident=e.a,iq=source.delta['intellect'],decision=source.id,
                                 result=e.id,gain=e.delta['gain']))
        elif e.kind=='rethink':
            plan=next((log[i] for i,t in e.refs.items() if t=='forecast'),None)
            if not plan or len(plan.delta['steps'])<2 or plan.delta['steps'][0]!=e.why:
                continue
            first.setdefault('steps',dict(resident=e.a,iq=plan.delta['intellect'],decision=plan.id,
                steps=plan.delta['steps'],result=e.id))
        elif e.kind=='attack':
            risk=next((log[i] for i,t in e.refs.items() if t=='risk'),None)
            if not risk:
                continue
            prep=next((log[i] for i,t in risk.refs.items() if t=='preparation'),None)
            if not prep or prep.kind!='rethink' or prep.why not in ('train','arm','recruit'):
                continue
            refused=next((log[i] for i,t in prep.refs.items() if t=='risk'),None)
            if refused and refused.b==e.b and refused.a==e.a and not refused.delta['accept']:
                first.setdefault('retry',dict(resident=e.a,iq=risk.delta['intellect'],
                     decision=refused.id,before=refused.delta['expected'],action=prep.why,prep=prep.id,
                     after=risk.delta['expected'],again=risk.id,result=e.id))
    return first

