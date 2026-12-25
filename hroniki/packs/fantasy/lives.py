"""Личные ценности, конкурирующие желания и проверяемые итоги длинных целей."""
from collections import Counter
from dataclasses import dataclass, field
from random import Random
from .guilds import GuildWorld
from engine.model import because

VALUES='wealth fame authority knowledge freedom family justice immortality adventure'.split()
DRIVE=dict(explore='adventure',hunt='adventure',master='knowledge',grain='family',avenge='justice',save='family',
           escape='freedom',rich='wealth',revolt='authority',relic='immortality',glory='fame',
           learn='knowledge',rule='authority',serve='fame',family='family',recover='justice')
VIOLENT=set('avenge rule hunt save escape raid recover revolt claim relic duel rob betray'.split())


from engine.model import Life


def level(n):
    return sum(n>=v for v in (30,60,80,95))


class LifeWorld(GuildWorld):
    stage=1

    def __init__(self,seed,**kw):
        self.minds=Random(182891+seed)
        self.deck=[]
        self.arcs=[]
        self.current={}
        self.pending=[]
        self.waiting={}
        self.recall=[]
        super().__init__(seed,**kw)

    def add(self,*args,**kwargs):
        x=super().add(*args,**kwargs)
        if x.beast:
            return x
        r=self.minds
        if not self.deck:
            self.deck=[0]*70+[1]*20+[2]*8+[3]*2
            r.shuffle(self.deck)
        x.ambition=self.deck.pop()
        x.simple=not x.ambition
        x.values={key:r.randrange(101) for key in VALUES}
        x.charm=r.randrange(61)
        x.leadership=r.randrange(41)
        x.desires=Counter()
        x.impressions=Counter()
        x.social=Counter()
        return x

    def train(self,x,skill,peer):
        x.social[skill,peer]+=1
        if x.social[skill,peer]<=2:
            setattr(x,skill,min(100,getattr(x,skill)+1))

    def persuasion(self,x,y,act,p):
        if p<=0 or x.id in y.enemies and y.traits[1]>7:
            return 0
        bonus=(x.charm-30)/250
        self.train(x,'charm',y.id)
        return min(.96,max(.02,p+bonus))

    def ruler(self,i):
        for group in self.g.values():
            if group.ruler==i:
                return True
        return False

    def allow_support(self,z,x,y,attack):
        return not (z.simple and ((self.log[attack].a==x.id and self.ruler(y.id)) or
                                 (self.log[attack].b==x.id and self.ruler(x.id))))

    def options(self,x,g,near):
        for score,act,b,goal in super().options(x,g,near):
            if x.simple and act in VIOLENT and self.ruler(b):
                continue
            value=x.values.get(DRIVE.get(g.key),50)
            yield score+(value-50)//6,act,b,goal

    def fight(self,x,y,g,act,refs):
        if getattr(x,'simple',False) and self.ruler(y.id):
            g.cancelled=True
            return
        return super().fight(x,y,g,act,refs)

    record_kinds = {'attack','turn','aid','practice','hunger','plague','peril','need','treat'}

    def after_record(self, e):
        n = e.id
        if e.kind=='attack' and self.ruler(e.b):
            assert not getattr(self.p[e.a],'simple',False)
        if e.kind in ('turn','aid') and e.delta['side']==self.log[next(
                j for j in e.refs if self.log[j].kind=='attack')].a:
            attack=next(self.log[j] for j in e.refs if self.log[j].kind=='attack')
            assert not (self.ruler(attack.b) and getattr(self.p[e.a],'simple',False))
        if e.kind in ('practice','hunger','plague','peril','need','treat'):
            self.recall.append((n,list(self.targets(e.loc)) if e.kind=='peril' else None))

    def aim(self,x,k,b,c,n,val):
        g=super().aim(x,k,b,c,n,val)
        if not g or k not in DRIVE:
            return g
        e=self.log[n]
        if e.kind=='wish':
            x.desires[k]=x.values[DRIVE[k]]//2
        elif k in ('hunt','avenge','save','escape','revolt') and e.kind in (
                'news','capture','peril','legacy','summons','deny','turn','kill','raid'):
            report=x.reports.get(('cell',c)) if k=='save' else None
            self.consider(x,k,report or n,32 if k!='revolt' else 20,g)
        return g

    def consider(self,x,k,n,impact,g=None):
        if not x.alive or x.beast or self.t-x.born<36 or k in DRIVE and k not in ('grain','master','explore') and not g:
            return
        val=x.values[DRIVE[k]]
        if k=='hunt':
            val=max(val,x.values['fame'],x.values['wealth']//2+x.traits[2]*4)
        x.impressions[k]+=1
        score=min(100,impact+val//3+10*x.ambition+min(16,4*x.impressions[k])
                  +x.desires[k]//9)
        score=min(score,(74,89,94,100)[x.ambition])
        x.desires[k]=max(x.desires[k],score)
        if score<80:
            return
        if self.t-x.born<52:
            self.waiting[x.id,k]=(x,k,n,impact,g)
            return
        old=self.current.get(x.id)
        if old:
            if old.key==k:
                old.intensity=max(old.intensity,score)
                return
            if score<old.intensity+9 or x.id in self.trips:
                return
            self.close(old,'changed',n)
        if g and (g.end or g.cancelled):
            return
        start=self.record('vow',x.id,g.b if g else 0,g.c if g else 0,why=k,
                          refs={n:'cause'},drive=DRIVE[k],value=val,intensity=score,
                          impressions=x.impressions[k],age=(self.t-x.born)//4,
                          coins=x.money,rank=x.career.rank)
        a=Life(x.id,k,n,start,score,g)
        self.arcs.append(a)
        self.current[x.id]=a
        if g:
            g.value+=score//2
            x.blocked=self.t
            self.wakeup(x)

    def remember(self):
        for key,(x,k,n,impact,g) in list(self.waiting.items()):
            if self.t-x.born>=52 or not x.alive:
                del self.waiting[key]
                if x.alive and (not g or self.valid(x,g)):
                    self.consider(x,k,n,impact,g)
        events,self.recall=self.recall,[]
        for n,witnesses in events:
            e=self.log[n]
            if e.kind=='practice' and e.delta['rank']<80:
                self.consider(self.p[e.a],'master',n,27)
            if e.kind=='hunger' and self.stage>=10:
                self.respond_to_hunger(e)
            elif e.kind=='hunger':
                for i in e.affected:
                    self.consider(self.p[i],'grain',n,28)
            if e.kind in ('plague','treat') and self.stage<10:
                for i in e.affected or [e.b]:
                    self.consider(self.p[i],'grain',n,14)
            if e.kind=='need' and e.why=='ruin':
                x=self.p[e.a]
                if x.alive and not x.estate:
                    g=next((g for g in x.goals if g.key=='rich' and not(g.end or g.cancelled)),None)
                    self.consider(x,'rich',n,30,g or self.aim(x,'rich',0,0,n,42))
            if e.kind=='peril':
                foe=self.p[e.a]
                if not foe.alive:
                    continue
                for i in witnesses:
                    x=self.p[i]
                    if x.beast or x.simple or x.id in self.current or self.t-x.born<36:
                        continue
                    if x.values['justice']+x.traits[0]*5<115:
                        continue
                    g=self.aim(x,'hunt',foe.id,0,n,52)
                    if g and (self.t-x.born<52 or x.id not in self.current):
                        g.value=30

    def step_of(self,a,kind,b=0,**data):
        refs=data.pop('refs',{})
        refs[a.vow]='vow'
        if a.history:
            # В старых срезах «предыдущее» могло затереть сам результат.
            if self.stage>=4:
                refs.setdefault(a.history[-1],'previous')
            else:
                refs[a.history[-1]]='previous'
        n=self.record(kind,a.owner,b,why=a.key,refs=refs,**data)
        a.history.append(n)
        return n

    def undertake(self,x,y,g,act,b,refs):
        a=self.current.get(x.id)
        if a and a.goal is g:
            refs[a.vow]='vow'
            n=self.step_of(a,'choice',b,action=act,wealth=x.money,attempt=g.tries+1)
            refs[n]='decision'
        return super().undertake(x,y,g,act,b,refs)

    def close(self,a,status,proof=0):
        x=self.p[a.owner]
        a.status=status
        a.end=self.step_of(a,'reckoning',refs=because((proof,'result')),status=status,
                           spent=a.spent,rank=x.career.rank,money=x.money)
        self.current.pop(a.owner,None)
        if a.goal and status in ('changed','quit'):
            a.goal.cancelled=True
        self.pending.append(a)

    def follow(self,a):
        x=self.p[a.owner]
        site=self.s[self.log[a.cause].loc]
        who=self.p[a.goal.c] if a.key=='save' else x
        target=self.p[a.goal.b] if a.goal and a.goal.b else None
        a.after=self.step_of(a,'aftermath',who.id,refs=because(
            (who.death,'dead'),(who.freed,'freedom'),(who.capture,'cell')),
            alive=who.alive,captive=who.prisoner,money=who.money,rank=who.career.rank,
            pupils=sum(p.master==x.id and p.alive for p in self.p.values()),
            children=sum(self.p[i].alive for i in x.children),crop=site.crop,
            hungry=site.famine,people=len(site.people),estate=who.estate,
            opponent=target.alive if target else None,ruler=self.ruler(x.id))

    def pursue(self,a):
        x=self.p[a.owner]
        g=a.goal
        age=self.day-self.log[a.vow].day
        if g and g.end:
            return self.close(a,'lost' if g.lost else 'done',g.end)
        if not x.alive:
            return self.close(a,'dead',x.death)
        if g:
            if g.b and not self.p[g.b].alive:
                return self.close(a,'gone',self.p[g.b].death)
            if a.key=='save' and not self.p[g.c].alive:
                return self.close(a,'victim',self.p[g.c].death)
            if a.key in ('save','escape'):
                z=self.p[g.c or x.id]
                if not z.prisoner:
                    return self.close(a,'free',z.freed)
            if g.cancelled:
                return self.close(a,'cancelled',g.last)
        if age>360*18 and a.intensity<95:
            return self.close(a,'quit')
        if x.id in self.trips or x.prisoner or self.t-x.born<60:
            return
        if a.key=='master' and x.career.rank==100:
            return self.close(a,'done',x.career.last)
        if age<30 or (age-30)%180>=30:
            return
        if a.key in ('master','grain'):
            price=self.d.GRAIN_LOT if a.key=='grain' else self.d.TUITION
            loc=self.log[a.cause].loc
            if a.key=='master':
                loc=x.home
            if x.money<price or x.home!=loc:
                self.step_of(a,'delay',reason='money' if x.money<price else 'away',cost=price)
                return
            if a.key=='master':
                old=x.career.rank
                self.practice(x,loc)
                if old==x.career.rank:
                    return
                x.spend(price)
                a.spent+=price
                self.step_of(a,'tuition',cost=price,rank=x.career.rank,total=a.spent)
            else:
                x.spend(price)
                a.spent+=price
                bins=self.stores if hasattr(self,'settle_harvest') else self.meals
                bins[loc]+=2
                n=self.step_of(a,'granary',cost=price,total=a.spent,food=2)
                if a.spent>=4*self.d.GRAIN_LOT and self.log[a.vow].t//4<self.t//4 and not self.s[loc].famine:
                    self.close(a,'done',n)

    def life_month(self):
        self.remember()
        for a in list(self.current.values()):
            self.pursue(a)
        for a in self.pending[:]:
            if self.day-self.log[a.end].day>=360:
                self.follow(a)
                self.pending.remove(a)

    def run(self):
        super().run()
        for a in list(self.current.values()):
            self.pursue(a)
            if not a.end:
                self.close(a,'open')
        for a in self.pending:
            self.follow(a)
        self.pending.clear()
        return self
