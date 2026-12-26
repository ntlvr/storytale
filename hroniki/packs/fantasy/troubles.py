"""Opt-in fantasy rules. Old journals use stage 13, including rounds 17 and 18."""
from collections import Counter,defaultdict
from random import Random
from engine.model import because
from engine.packages import manifest
from .troubles_data import CURSES,LOSSES,INJURIES

# ALL описывает каталог старых миров. Только именованные сделки добавляют потери.
ALL=CURSES|{k:LOSSES[k] for k in INJURIES}
HARMS=CURSES|LOSSES


def world(seed,years=100):
    from . import build
    w=build(seed,manifest('fantasy')|dict(stage=19,without=()))
    w.d.YEARS=years
    return w


def draw(keys,seed,n):
    # Stratified draws, so consecutive worlds cover the catalogue without
    # forcing the same pool in every game. No search or quality feedback.
    q,r=divmod(seed,3)
    keys=list(keys)
    Random(f'pool/{q}/{len(keys)}').shuffle(keys)
    return tuple((keys+keys)[r*(len(keys)//3):r*(len(keys)//3)+n])


class TroubleMixin:
    def __init__(self,seed,**kw):
        self.harm_r=Random(f'harm/{seed}')
        self.pool=draw(CURSES,seed,11)
        self.loss_pool=draw(INJURIES,seed,6)
        self.awarded=Counter()
        self.pending_harm=[]
        self.adapted={}
        self.excluded=set()
        self.afflicted=set()
        self.journal_tail={}
        self.requests=Counter()
        self.invitations=set()
        self.flock=defaultdict(set)
        self.beast_nights={}
        self.survey=[]
        self.promised={}
        self.last_change={}
        self.age_delta=Counter()
        self.perishable={}
        super().__init__(seed,**kw)

    def active_harms(self,i):
        if i in self.hexes:
            n=self.hexes[i]
            yield n,HARMS[self.log[n].delta['trouble']]
        for key,n in self.scars.get(i,{}).items():
            if n not in self.adapted:
                yield n,LOSSES[key]

    def ban(self,i,what):
        if i in self.afflicted:
            return next((n for n,d in self.active_harms(i) if what in d.forbid),0)
        return 0

    def source(self,x,cause):
        event=self.log[cause]
        return {'wound':'combat','survive':'combat','shelter':'combat','practice':'work',
                'make':'work','accident':'work','blight':'cold','pact_due':'pact','organ_graft':'graft'}.get(event.kind,'magic')

    def choose_loss(self,x,source):
        used=set(self.scars.get(x.id,()))
        if self.stage>=26 and self.profession(x)=='novice':
            used.add('craft')
        if 'sight' in used:
            used.add('eye')
        if x.id in self.promised:
            used.add(self.promised[x.id])
        avail=[k for k in self.loss_pool if k not in used]
        if not avail:
            return None
        # Source affinity is a preference. Counterpressure protects diversity
        # even in worlds with many more battles than bargains.
        return min(avail,key=lambda k:self.awarded[k]+(0 if source in LOSSES[k].sources else 3)
                   +self.harm_r.random()*2)

    def maim(self,x,source,loss=None):
        if x.beast or not x.alive:
            return
        origin=self.source(x,source)
        key=loss if origin=='pact' or (origin=='graft' and loss) else self.choose_loss(x,origin)
        if not key or key in self.scars.get(x.id,{}):
            return
        n=self._mark(x,'maim',0,source,loss=key,trouble=key,origin_type=origin)
        self.scars.setdefault(x.id,{})[key]=n
        self.afflicted.add(x.id)
        self.awarded[key]+=1
        self.pending_harm.append((x.id,n))
        return n

    def graft_price(self,x,n):
        price=self.maim(x,n)
        if not price:
            raise ValueError('No unpledged price for graft')
        self.log[n].delta.update(cost=None,price=self.log[price].delta['loss'])
        return price

    def tempt(self,x,a):
        price=self.choose_loss(x,'pact')
        if price is None:
            return
        n=super().tempt(x,a)
        self.log[n].delta.update(price=price,price_name=LOSSES[price].price)
        if self.log[n].kind=='pact':
            self.promised[x.id]=price
        return n

    def collect_sight(self,x,n):
        pact=self.pacts.pop(x.id)
        assert pact==n
        key=self.promised.pop(x.id)
        if x.alive:
            due=self._mark(x,'pact_due',self.devil.id,n,loss=key)
            self.maim(x,due,key)

    def hex_person(self,x,source):
        # Never curse a crowd just because a region was struck.
        if len(self.hexes)>=max(1,sum(len(s.people) for s in self.s.values())//12):
            return
        return super().hex_person(x,source)

    def _mark(self,x,kind,y,source,**data):
        if kind!='hex':
            return super()._mark(x,kind,y,source,**data)
        e=self.log[source]
        inherited=next((self.log[i].delta['trouble'] for i,t in e.refs.items() if t=='burden'
                        and 'trouble' in self.log[i].delta),None)
        if inherited:
            key=e.delta['trouble']=inherited
        elif getattr(self,'stage',0)>=38:
            key=self.curse38(x,e)
        else:
            key=self.curse_for(x) if self.stage>=28 else self.harm_r.choice(self.pool)
        n=super()._mark(x,kind,y,source,trouble=key,**data)
        self.afflicted.add(x.id)
        self.awarded[key]+=1
        self.pending_harm.append((x.id,n))
        return n

    def die(self,y,n,killer=None):
        source=self.hexes.get(y.id)
        if source and (HARMS[self.log[source].delta['trouble']].transfer!='killer'
                       or not killer or killer.id in self.hexes):
            self.hexes.pop(y.id,None)
        super().die(y,n,killer)
        self.hexes.pop(y.id,None)
        self.afflicted.discard(y.id)

    def action(self,x,n,op,target=0,cause=0,*,decision=True,**data):
        """A trigger alone is never counted as a choice. Call after a successful
        change or in place of a concrete vetoed action, never in scoring code."""
        key=self.log[n].delta['trouble']
        refs=because((cause,'cause'),(n,'burden'))
        trigger=self.record('harm_trigger',x.id,target,why=op,refs=refs,trouble=key)
        result=self.record('harm_choice' if decision else 'harm_effect',x.id,target,why=op,
                           refs=because((trigger,'response'),(n,'burden'),
                                        (self.journal_tail.get(n),'consequence')),
                           trouble=key,source=n,**data)
        self.journal_tail[n]=result
        self.last_change[x.id]=result
        return result

    def hold(self,x,n,why,cause=0):
        if x.blocked>self.t:
            return
        x.blocked=self.t+1
        self.wakeup(x)
        return self.action(x,n,why,cause=cause,until=x.blocked)

    def peers(self,x):
        return [self.p[j] for j in self.targets(x.home) if j!=x.id and not self.p[j].beast]

    def pulse(self,x,n,trigger,cause=0,other=0):
        definition=HARMS[self.log[n].delta['trouble']]
        for when,op,*args in definition.rules:
            if trigger==when:
                self.apply_rule(x,n,op,args[0] if args else None,cause,other)

    def apply_rule(self,x,n,op,arg,cause,other):
        i=x.id
        def act(reason=op,target=0,**data):
            return self.action(x,n,reason,target,cause,**data)
        if op=='buy':
            amount=self.d.JOB_PAY if arg not in ('beer','fodder','keg') else self.d.LOAF
            if self.budget(x)>=amount:
                x.spend(amount)
                purchase=act(item=arg,paid=amount)
                if getattr(self,'stage',0)>=38 and arg=='chain':
                    x.chain38=purchase
            else:
                self.hold(x,n,'delay',cause)
        elif op=='convert':
            if x.money:
                amount=x.money
                x.spend(amount)
                x.turnips=getattr(x,'turnips',0)+amount
                m=act(amount=amount,decision=False)
                if getattr(self,'stage',0)>=38:
                    x.turnip_source38=m
                if x.food and getattr(self,'stage',0)>=38:
                    self.eat_turnip38(x)
                elif x.food:
                    x.food=0
                    x.turnips-=1
                    self.action(x,n,'feed',cause=m)
                elif not any(g.key=='borrow' and not(g.end or g.cancelled) for g in x.goals):
                    if self.aim(x,'borrow',0,0,m,68):
                        self.wakeup(x)
                        self.action(x,n,'credit',cause=m)
        elif op=='burn' and x.money>=2:
            amount=x.money//2
            x.spend(amount)
            act(amount=amount,decision=False)
        elif op=='gift':
            peers=self.peers(x)
            if arg=='child':
                peers=[y for y in peers if self.t-y.born<72 and y.id not in self.kin(x)]
            elif arg=='kin':
                peers=[self.p[j] for j in self.kin(x) if self.local(self.p[j],x.home)]
            elif arg=='poor':
                peers=[y for y in peers if y.money<self.d.JOB_PAY]
            elif arg=='stranger':
                peers=[y for y in peers if y.id not in x.friends and y.id not in self.kin(x)]
            if peers and self.budget(x)>0:
                y=peers[0]
                amount=min(self.budget(x),max(1,x.money//{'child':10,'poor':2,'kin':2}.get(arg,100))) if arg!='stranger' else 1
                m=act(target=y.id,reason='gift',purpose=arg)
                self._move_cash(x,y,m,amount)
                self.feel(y.id,i,'gratitude',28,m)
            elif arg!='kin':
                self.hold(x,n,'delay',cause)
        elif op=='discard':
            item=x.equipment.get(arg)
            if item and not item.lot:
                x.equipment[arg]=None
                act(slot=arg,item=item.name)
        elif op=='unlearn':
            prev=x.career.rank
            if prev:
                x.career.rank=0
                x.career.last=act(before=prev,decision=False)
                self.retrain(x,n)
        elif op=='rest':
            self.hold(x,n,'rest',cause)
        elif op in ('confide','deceive','quarrel','forget'):
            family=self.kin(x)
            friends=[j for j in x.friends if self.p[j].alive]
            nearby=[z.id for z in self.peers(x) if self.adult(z)]
            group=list(dict.fromkeys(family+friends+nearby))
            if self.stage>=27 and op!='forget':
                group=[j for j in group if self.together(x,self.p[j])]
            if arg=='family':
                group=family
            if not group:
                self.hold(x,n,'delay',cause)
                return
            if arg not in ('all','family'):
                group=group[:1]
            if op=='forget':
                group=[j for j in group if (i,j) not in self.excluded]
                if not group:
                    return
            m=act(target=group[0],many=group)
            for j in group:
                if op=='forget':
                    self.excluded.add((i,j))
                    x.friends.pop(j,None)
                    self.p[j].friends.pop(i,None)
                    self.sentiments.pop((j,i),None)
                    self.sentiments.pop((i,j),None)
                    x.known.pop(j,None)
                    if self.loves.get(i,(0,))[0]==j:
                        self.loves.pop(i,None)
                elif op=='confide':
                    self.feel(j,i,'friendship',55,m)
                else:
                    self.feel(j,i,'hatred',75,m)
        elif op=='reject':
            loved=other or self.loves.get(i,(x.spouse,))[0]
            if loved and self.p[loved].alive:
                self.rejected.add((i,loved))
                self.feel(loved,i,'hatred',85,act(target=loved))
            else:
                self.hold(x,n,'withdraw',cause)
        elif op=='withdraw':
            goal=next((g for g in x.goals if not (g.end or g.cancelled) and g.key in
                       ('family','hunt','serve','revolt','raid','duel')),None)
            if goal:
                goal.cancelled=True
                act(goal=goal.key)
            else:
                self.hold(x,n,'withdraw',cause)
        elif op=='borrow':
            if not x.debts and i not in self.liens:
                lender=next((z for z in self.peers(x) if self.adult(z) and self.budget(z)>5),None)
                if lender:
                    m=act(target=lender.id,owed=5)
                    self._move_cash(lender,x,m,4)
                    x.debts[lender.id]=(5,m)
                    self.aim(x,'repay',lender.id,0,m,58)
                    self.wakeup(x)
        elif op=='request':
            people=self.peers(x)
            if not people:
                return
            z=people[0]
            if arg=='alms':
                pair=n,z.id
                self.requests[pair]+=1
                request=act('ask',z.id,decision=False,number=self.requests[pair])
                if self.requests[pair]%3==0:
                    if self.budget(x)>0:
                        m=self.action(x,n,'consent',z.id,request)
                        self._move_cash(x,z,m,1)
                    else:
                        self.hold(x,n,'rest',request)
            else:
                m=act(arg,z.id)
                self.feel(z.id,i,'friendship',12,m)
                if arg=='invite':
                    self.invitations.add((n,z.home))
                elif arg=='watch':
                    self.feel(i,z.id,'friendship',50,m)
        elif op=='wound':
            x.hurt=act(target=other,decision=False)
            self.hold(x,n,'rest',x.hurt)
        elif op=='rescue':
            for j in self.kin(x):
                y=self.p[j]
                if y.prisoner and self.knows_capture(x,y) and not any(
                    g.c==j and g.key=='save' and not g.end for g in x.goals):
                    if self.aim(x,'save',y.prisoner,j,y.capture,130):
                        act(target=j)
                        self.wakeup(x)
                    break
        elif op=='challenge':
            enemy=next((z for z in self.p.values() if z.beast and z.alive and z.home==x.home),None)
            if enemy and self.aim(x,'hunt',enemy.id,0,n,90):
                act(target=enemy.id)
                self.wakeup(x)
            else:
                self.hold(x,n,'seek',cause)
        elif op=='nightwalk':
            if x.fear=='ruin' and x.money:
                self.apply_rule(x,n,'gift','poor',cause,0)
            elif x.fear in ('death','cell'):
                self.apply_rule(x,n,'challenge',None,cause,0)
            elif x.fear=='hunger':
                self.hold(x,n,'fast',cause)
            else:
                self.apply_rule(x,n,'roam',None,cause,0)
        elif op=='roam':
            if self.present(i) and not x.prisoner and not self.guarding(x) and i not in self.captain:
                dest=self.harm_r.choice(list(self.s[x.home].links))
                if self.depart(x,dest,'return',refs={n:'burden'}):
                    act(dest=dest)
        elif op=='follow':
            for j in self.wild:
                z=self.p[j]
                if z.alive and z.beast=='herd' and self.present(j) and not z.prisoner:
                    if z.home==x.home:
                        self.flock[i].add(j)
                    elif j in self.flock[i] and self.present(i):
                        if self.depart(z,x.home,'roam',refs={n:'burden'}):
                            act(target=j)
        elif op=='beast':
            if self.present(i) and not x.prisoner:
                self.beast_nights[i]=(x.beast,x.skills[:],dict(x.known))
                x.beast='wolf'
                x.skills[0]+=8
                if getattr(self,'stage',0)>=38 and self.chain_holds38(x,n):
                    return
                z=next(iter(self.peers(x)),None)
                if z:
                    z.hurt=act(target=z.id)
                    self.wakeup(z)
                else:
                    act(decision=False)
        elif op=='amnesia' and i in self.beast_nights:
            x.beast,x.skills,x.known=self.beast_nights.pop(i)
            act(decision=False)
        elif op=='expire':
            self.schedule(arg,self.expire_goods,n,cause)


    def retrain(self,x,n):
        old=x.career.trade
        trade=next(t for t in ('trade','food','letters','guard') if t!=old and
                   not any(t in d.trade for _,d in self.active_harms(x.id)))
        m=self.action(x,n,'retrain',old=old,trade=trade)
        x.career.trade=trade
        x.career.rank=5
        x.career.last=m
        self.adapted[n]=m

    def adapt(self,x,n):
        if not x.alive or n in self.adapted or not self.present(x.id) or x.prisoner:
            return
        d=HARMS[self.log[n].delta['trouble']]
        if not d.adapt or self.day-self.log[n].day<180:
            return
        if x.career.rank<50:
            if x.career.trade in d.trade:
                self.retrain(x,n)
            return
        price=2*self.d.JOB_PAY
        if d.adapt=='new_trade':
            if x.career.trade in d.trade:
                self.retrain(x,n)
            return
        if self.budget(x)<price:
            return
        candidates=[z for z in self.peers(x) if self.adult(z) and z.id not in x.enemies
                    and (d.adapt=='helper' or z.career.trade in ('timber','forging'))]
        if not candidates:
            return
        z=max(candidates,key=lambda z:(z.career.trade==x.career.trade,z.career.rank))
        m=self.action(x,n,d.adapt,z.id)
        self._move_cash(x,z,m,price)
        self.adapted[n]=m
        self.feel(x.id,z.id,'gratitude',55,m)

    def practice(self,x,place):
        if x.id in self.afflicted:
            for n,d in self.active_harms(x.id):
                if x.career.trade in d.trade:
                    self.action(x,n,'miss_work',trade=x.career.trade)
                    return
        old=x.career.shifts
        super().practice(x,place)
        if x.career.shifts==old:
            return
        if x.career.trade in ('forging','food') and x.id in self.hexes:
            n=self.hexes[x.id]
            if any(r[0]=='craft' for r in HARMS[self.log[n].delta['trouble']].rules):
                m=self.record('work_lot',x.id,why=x.career.trade,refs={n:'burden'},loc=place)
                self.perishable[m]=x.id
                self.pulse(x,n,'craft',m)
        if x.career.trade in ('forging','timber','mining','food','medicine') and self.harm_r.random()<.006:
            accident=self.record('accident',x.id,why=x.career.trade,loc=place,
                                 refs=because((x.career.last,'practice')))
            self.maim(x,accident)

    def expire_goods(self,n,source):
        e=self.log[source]
        x=self.p[self.log[n].a]
        if e.why=='forge':
            for owner in self.p.values():
                if owner.beast:
                    continue
                weapon=owner.equipment.get('weapon')
                if weapon and weapon.source==source:
                    owner.equipment['weapon']=None
                    self.action(x,n,'crumble',owner.id,source,decision=False)
                    return
        elif e.kind=='make' and e.delta.get('result'):
            lot=self.goods.get(e.delta['result'])
            if not lot or lot.used:
                return
            owner=self.p.get(lot.owner)
            self.freight.pop(lot.id,None)
            self.vault.pop(lot.id,None)
            if owner and self.armed.get(owner.id)==lot.id:
                self.remove_blade(owner)
            lot.used=self.action(x,n,'crumble',lot.owner,source,decision=False)
            lot.equipped=False
        elif self.perishable.pop(source,None):
            event=self.action(x,n,'crumble',cause=source,decision=False)
            if x.alive and x.money:
                x.spend(1)
                self.action(x,n,'replace',cause=event,paid=1)

    record_kinds={'wound','blight','make','courtship','spellbound','alias','lie','false_news','attack','legend_told','legend_stolen','legend_reclaimed'}

    def after_record(self,e):
        x=self.p.get(e.a)
        if e.kind=='blight':
            candidates=[self.p[i] for i in self.targets(e.loc) if self.adult(self.p[i])]
            if candidates and self.harm_r.random()<.26:
                self.maim(self.harm_r.choice(candidates),e.id)
        if e.kind=='wound':
            for i,n in list(self.hexes.items()):
                if i!=e.a and self.local(self.p[i],e.loc):
                    self.pulse(self.p[i],n,'witness',e.id,e.a)
        if x and e.a in self.hexes:
            n=self.hexes[e.a]
            trigger={'make':'craft','courtship':'love','spellbound':'love','attack':'combat'}.get(e.kind)
            if trigger:
                self.pulse(x,n,trigger,e.id,e.b)
            if e.kind in ('alias','lie','false_news') or (e.kind.startswith('legend_') and e.delta.get('distorted')):
                self.age_lie(x,e.id)

    def activate_pending(self):
        batch,self.pending_harm=self.pending_harm,[]
        for i,n in batch:
            x=self.p[i]
            if x.alive and any(m==n for m,_ in self.active_harms(i)):
                if getattr(self,'stage',0)>=38 and i in self.stone:
                    self.pending_harm.append((i,n))
                    continue
                self.pulse(x,n,'start')
                if self.ban(i,'night'):
                    self.schedule((14-self.day%30)%30 or 30,self.full_moon,i,n)

    def full_moon(self,i,n):
        x=self.p[i]
        if x.alive and self.hexes.get(i)==n:
            self.pulse(x,n,'moon')
            self.schedule(1,self.pulse,x,n,'dawn')
            self.schedule(30,self.full_moon,i,n)

    def advance(self,until):
        super().advance(until)
        self.activate_pending()
        for i,n in list(self.hexes.items()):
            if self.p[i].alive and self.p[i].money and self.ban(i,'money'):
                self.pulse(self.p[i],n,'income')

    def life_month(self):
        self.activate_pending()
        for i in sorted(self.afflicted):
            x=self.p[i]
            if not x.alive:
                continue
            for n,d in list(self.active_harms(i)):
                self.pulse(x,n,'month')
                if self.day%90==0:
                    self.pulse(x,n,'season')
                    self.adapt(x,n)
                if self.day%360==270:
                    self.pulse(x,n,'winter')
        super().life_month()
        self.activate_pending()
        people=sum(x.alive and not x.beast for x in self.p.values())
        self.survey.append((self.day,len(self.hexes),people))

    def local_needs(self,s,people):
        for need in super().local_needs(s,people):
            if need.job=='dispel' and need.target in self.hexes:
                source=self.log[self.hexes[need.target]]
                if self.day-source.day<180:
                    continue
            yield need

    def lift_hex(self,x):
        n=self.hexes[x.id]
        if self.day-self.log[n].day>=360 and HARMS[self.log[n].delta['trouble']].remove=='dispel':
            return super().lift_hex(x)

    def age_lie(self,x,cause):
        if n:=self.ban(x.id,'aging'):
            self.age_delta[x.id]+=4
            self.action(x,n,'age',cause=cause,decision=False)

    def remembered(self,x,source=0,reason='age'):
        return self.debt_guard(x,source) or super().remembered(x,source,reason)

    def debt_guard(self,x,source):
        if x.id in self.hexes and (x.debts or x.id in self.liens):
            n=self.hexes[x.id]
            if ('mortal','reprieve') in HARMS[self.log[n].delta['trouble']].rules:
                return self.action(x,n,'reprieve',cause=source,decision=False)

    def kill_or_save(self,x,y,n,why):
        return self.debt_guard(y,n) or super().kill_or_save(x,y,n,why)

    def strength(self,x):
        value=super().strength(x)
        if x.id in self.afflicted:
            for _,d in self.active_harms(x.id):
                value*=d.force
            for key,modifier in [('hand',.68),('sight',.55)]:
                if self.scars.get(x.id,{}).get(key) in self.adapted:
                    value/=modifier
        return value

    def regard(self,i,j):
        value=super().regard(i,j)
        if j in self.afflicted:
            value+=sum(d.regard for _,d in self.active_harms(j))
        return value

    def allow_support(self,z,x,y,attack):
        if not super().allow_support(z,x,y,attack):
            return False
        if (x.id,z.id) in self.excluded or (z.id,x.id) in self.excluded:
            return False
        return not (self.ban(x.id,'friend') or self.ban(z.id,'company') or
                    (self.ban(x.id,'kin_help') and z.id in self.kin(x)))

    def propose(self,x,z,a,danger,fee):
        yes,trust,loyalty,score,veto=super().propose(x,z,a,danger,fee)
        if yes and (n:=self.ban(z.id,'company')):
            self.action(z,n,'company',x.id)
            return False,trust,loyalty,score,True
        return yes,trust,loyalty,score,veto

    def mode(self,x,action):
        mode=super().mode(x,action)
        if mode=='horse' and self.ban(x.id,'ride'):
            return 'foot'
        if mode=='foot' and self.ban(x.id,'walk'):
            return 'horse'
        return mode

    def depart(self,x,dest,act,b=0,g=None,refs=None):
        i=x.id
        if i in self.afflicted and self.present(i) and x.home!=dest and x.alive and not x.prisoner:
            if n:=self.ban(i,'depart'):
                self.action(x,n,'stay',dest=dest)
                return False
            if (n:=self.ban(i,'visit')) and (n,dest) not in self.invitations:
                host=next((j for j in self.targets(dest) if j in x.friends or j in self.kin(x)),0)
                if not host:
                    self.action(x,n,'stay',dest=dest)
                    return False
                self.invitations.add((n,dest))
                self.action(x,n,'invite',host)
        result=super().depart(x,dest,act,b,g,refs)
        if result and i in self.afflicted:
            trip=self.trips.get(i)
            if trip and (n:=self.ban(i,'ride') or self.ban(i,'walk')):
                old=super().mode(x,act)
                new=self.log[trip.start].delta['mode']
                if old!=new:
                    self.action(x,n,'route',cause=trip.start,mode=new)
        if result and i in self.hexes:
            self.pulse(x,self.hexes[i],'depart')
        return result

    def spread_song(self,speaker,listener,fact):
        if (n:=self.ban(speaker.id,'song')):
            self.action(speaker,n,'silent',listener.id)
            return
        if (n:=self.ban(listener.id,'hear')):
            self.action(listener,n,'deaf',speaker.id)
            return
        old=speaker.taboo
        if self.ban(speaker.id,'lie'):
            speaker.taboo='truth'
        try:
            return super().spread_song(speaker,listener,fact)
        finally:
            speaker.taboo=old

    def hear(self,x,m):
        if m.channel=='letter' and (n:=self.ban(x.id,'letter')):
            self.action(x,n,'unread',cause=m.fact)
            return
        return super().hear(x,m)

    def send(self,msg,delay=0,reason='notice'):
        if msg.speaker in self.hexes and msg.channel in ('letter','rumor'):
            fact=self.log[msg.fact]
            if fact.kind in ('kill','capture'):
                speaker=self.p[msg.speaker]
                if (n:=self.ban(speaker.id,'truth')) and msg.claim==fact.a:
                    other=next((i for i in self.targets(msg.node) if i not in (fact.a,fact.b,msg.recipient)),0)
                    if other:
                        msg.claim=other
                        self.action(speaker,n,'lie',other,fact.id)
                elif (n:=self.ban(speaker.id,'lie')) and msg.claim!=fact.a:
                    msg.claim=fact.a
                    self.action(speaker,n,'truth',fact.a,fact.id)
                if msg.claim!=fact.a:
                    self.age_lie(speaker,fact.id)
        if msg.speaker in self.hexes and self.ban(msg.speaker,'truth'):
            from .tidings import Tidings
            return Tidings.send(self,msg,delay,reason)
        return super().send(msg,delay,reason)

    def murder_news(self,y,killer,n):
        if not self.ban(killer.id,'lie'):
            return super().murder_news(y,killer,n)
        old=killer.taboo
        killer.taboo='truth'
        try:
            return super().murder_news(y,killer,n)
        finally:
            killer.taboo=old

    def civil(self,x,y,g,act,b,refs):
        if act=='marry':
            n=self.ban(x.id,'marry') or self.ban(y.id,'marry') or self.ban(x.id,'beloved') or self.ban(y.id,'beloved')
            if n:
                person=self.p[self.log[n].a]
                m=self.action(person,n,'reject',y.id if person==x else x.id,cause=g.start)
                return self.reject(x,y,g,m)
        return super().civil(x,y,g,act,b,refs)

    def trial(self,x,y,g,judge,news):
        if n:=self.ban(x.id,'trial'):
            self.action(x,n,'silent',judge.id,news)
            g.cancelled=True
            return
        return super().trial(x,y,g,judge,news)

    def fight(self,x,y,g,act,refs):
        reason={'rob':'stealth','betray':'lie','escape':'flight'}.get(act,'attack')
        if n:=self.ban(x.id,reason) or self.ban(x.id,'attack'):
            self.action(x,n,'refuse',y.id,g.start,attempt=act)
            g.cancelled=True
            return
        return super().fight(x,y,g,act,refs)

    def reward(self,x,y,g,act,n):
        if act!='avenge' or y.beast:
            return super().reward(x,y,g,act,n)
        i,j=x.id,y.id
        friends=x.friends.get(j) or y.friends.get(i)
        close=j in self.kin(x)
        debt=j in x.debts or i in y.debts
        mercy=(j in x.friends or i in y.friends)*6+close*9+debt*5+x.traits[1]+6*(x.odd=='mercy')
        scores={'kill':x.traits[3]*2+3-mercy,'spare':mercy,'payment':x.traits[2]+5+debt*5,
                'court':x.values['justice']//7+x.traits[1]//2}
        if not y.money:
            scores.pop('payment')
        if self.ban(i,'mercy'):
            scores.pop('spare')
        judge=self.court_officer(x,y) if hasattr(self,'court_officer') else self.g[x.clan].ruler
        if self.ban(i,'trial') or not judge or judge in (i,j):
            scores.pop('court')
        if self.stage>=27:
            self.mercy_scores(x,y,scores)
        if self.stage>=34:
            self.mercy_memory(x,y,scores,n)
        choice=max(scores,key=scores.get)
        m=self.record('judgement',i,j,g.c,why=choice,refs=because((n,'result'),(friends,'bond'),
            (g.start,'motive')),scores=scores,kin=close,debt=debt,former_friend=j in x.friends or i in y.friends)
        if choice=='kill':
            result=super().reward(x,y,g,act,n)
            if result:
                self.log[result].refs[m]='decision'
            return result
        if choice=='spare':
            end=self.record('spare',i,j,why=act,refs={m:'cause',n:'result'},spared=j)
            x.friends[j]=y.friends[i]=end
        else:
            amount=min(y.money,(3 if choice=='court' else 2)*self.d.JOB_PAY)
            if choice=='court':
                evidence=self.log[g.start]
                if evidence.kind=='legacy':
                    evidence=self.log[evidence.delta['parent_goal']]
                # Apply the same evidentiary rule as a voluntary petition.
                # A betrayal personally witnessed by the plaintiff also counts.
                proven=(evidence.kind=='news' and evidence.delta.get('belief')==j
                        and (evidence.why in ('witness','letter') or bool(evidence.delta.get('mirror'))))
                proven=proven or (evidence.kind=='turn' and (evidence.a,evidence.b)==(j,i))
                amount=amount if proven else 0
                end=self.record('verdict',i,j,judge,why='court',refs={m:'cause',evidence.id:'evidence'},paid=amount,proven=proven)
            else:
                end=self.record('compensation',i,j,why=act,refs={m:'cause'},paid=amount)
            if amount:
                self._move_cash(y,x,end,amount)
        if choice=='court' and not proven and hasattr(self,'court_officer'):
            return end
        x.enemies.pop(j,None)
        self.feel(i,j,'hatred',-50,end)
        return end


    def age_years(self,x):
        return max(0,(self.t-x.born+self.age_delta[x.id])//4)

    def month_start(self):
        if self.t and self.day%90==0:
            for i in self.hexes:
                if self.ban(i,'aging'):
                    self.age_delta[i]-=1
        super().month_start()

    def apply_work(self,s,need,n,d):
        super().apply_work(s,need,n,d)
        if need.job=='forge':
            for member in self.log[n].delta['team']:
                i=member['worker']
                if i in self.hexes and member['powers'].get('forging'):
                    self.pulse(self.p[i],self.hexes[i],'craft',n)

    def verse(self,kind,i,fact,*args,**kw):
        if kind in ('legend_told','legend_reclaimed','legend_stolen') and self.ban(i,'truth'):
            actual=self.song_origins[fact].delta['win'] if 'win' in kw else self.log[fact].kind=='kill'
            kw['win']=not actual
            kw['distorted']=True
        return super().verse(kind,i,fact,*args,**kw)

    def _graft(self,o,healer):
        x=self.p[o.owner]
        if len(set(self.scars.get(x.id,()))|{self.promised.get(x.id,'')})>=len(self.loss_pool)-1:
            return
        return super()._graft(o,healer)

