"""Stage 21. Coercion, resistance and consequences in the living world."""
from engine.model import because

# A collective feat can still lift these curses. Neither the patient nor
# another person nor the village treasury can buy a private cure.
SEALED=frozenset('moon grudge debt honest liar years widow'.split())


class Binding:
    def init_binding(self):
        self.binding_trials={}
        self.wolf_watch={}
        self.wolf_replies=set()
        self.changed_plans=set()

    def bound_hex(self,source):
        return self.log[source].delta.get('trouble') in SEALED

    def lift_hex(self,x):
        source=self.hexes.get(x.id)
        if source and not self.bound_hex(source):
            return super().lift_hex(x)

    def local_needs(self,s,people):
        for need in super().local_needs(s,people):
            if need.job=='dispel' and need.target in self.hexes and self.bound_hex(self.hexes[need.target]):
                continue
            yield need

    def execute_work(self,s,need,group,p,score,alternatives):
        if need.job=='dispel' and need.target in self.hexes and self.bound_hex(self.hexes[need.target]):
            return False
        return super().execute_work(s,need,group,p,score,alternatives)

    def contest_legion(self,i,j,source,loc):
        owner=self.p[self.log[source].a]
        x=self.p[i]
        family=self.p[j]
        if not self.adult(family) or j==owner.id:
            return False
        resistance=x.traits[0]+x.traits[1]+family.traits[1]
        command=owner.traits[2]+owner.traits[3]+owner.career.rank//10+len(self.legion)//3
        return self._break_spell(source,j,'legion',loc,self.recognized[source,j],resistance,command)

    def contest_service(self,offer,need,source,encounter,resistance,command):
        return self._break_spell(source,need.target,'service',self.risen[offer.worker].site,
                                 encounter,resistance,command)

    def _pledge(self,person,owner,recipient):
        # The sponsor has to be present and free to dispose of the price.
        if person.id in (owner.id,recipient) or person.beast or not self.adult(person):
            return None
        if self.guarding(person) or person.id in self.captain:
            return None
        if person.values['family']+person.traits[1]*5<82:
            return None
        for item in person.equipment.values():
            relic=getattr(self,'_worn',lambda _:None)(item)
            if relic and relic.owner==person.id and person.traits[1]>person.traits[2]:
                return 'relic',relic,10
        fee=(10+owner.traits[2])*self.d.JOB_PAY
        if (owner.traits[2]>=4 and self.budget(person)>=fee and
                self.budget(person)>=person.money//2 and not self.ban(person.id,'money')):
            return 'bargain',fee,owner.traits[2]
        if (person.traits[0]+person.traits[1]>=13 and
                not self.scars.get(person.id) and
                any(k!=self.promised.get(person.id) for k in self.loss_pool)):
            return 'sacrifice',None,8
        return None

    def _break_spell(self,source,j,reason,loc,encounter,resistance,command):
        # One confrontation per bond and witness. Waiting an extra season
        # mustn't convert a failed contest to a guaranteed success.
        key=source,j
        if key in self.binding_trials:
            return bool(self.binding_trials[key][2])
        past=self.imprints[source]
        i=past['person']
        owner=self.p[self.log[source].a]
        if not self.local(owner,loc):
            return False
        relatives=[j] if reason=='legion' else past['family']
        offers=[]
        for a in relatives:
            helper=self.p[a]
            if not self.local(helper,loc) or (a,i) in self.excluded:
                continue
            pledge=self._pledge(helper,owner,j if reason=='service' else 0)
            if pledge:
                offers.append((helper,pledge))
        attempt=self.record('bind_struggle',i,owner.id,j,loc=loc,why=reason,
                            refs=because((source,'identity'),(encounter,'evidence')),resistance=resistance)
        helper,offer=max(offers,key=lambda z:z[1][2],default=(None,None))
        force=resistance+(offer[2] if offer else 0)
        ward=command+self.harm_r.randrange(9)
        held=not offer or force<=ward
        reply=self.record('bind_counter',owner.id,i,j,why=reason,loc=loc,refs={attempt:'contest'},
                          command=command,ward=ward,force=force,held=held)
        price=0
        if not held:
            method,thing,_=offer
            refs={attempt:'contest',reply:'opposition'}
            if method=='relic':
                # Remove this individual item, including its will and ability
                # to pass to an heir. Historical notes stay in the journal.
                refs[thing.history[-1]]='kit'
                price=self.record('bind_price',helper.id,i,owner.id,loc=loc,why=method,refs=refs,
                                  gear=thing.item.name,title=thing.name,relic_id=thing.item.source)
                helper.equipment[thing.slot]=None
                del self.relics[thing.item.source]
            elif method=='bargain':
                price=self.record('bind_price',helper.id,i,owner.id,loc=loc,why=method,refs=refs,paid=thing)
                self._move_cash(helper,owner,price,thing)
            else:
                price=self.record('bind_price',helper.id,i,owner.id,loc=loc,why=method,refs=refs)
                loss=self.maim(helper,price)
                self.log[price].delta.update(loss=self.log[loss].delta['loss'])
            self.feel(helper.id,owner.id,'hatred',45,price)
        self.binding_trials[key]=(attempt,reply,price)
        return bool(price)

    def past_note(self,kind,i,j,source,**kw):
        n=super().past_note(kind,i,j,source,**kw)
        if kind in ('leave_legion','defy_order','forced_service'):
            trial=self.binding_trials.get((source,j))
            if trial:
                attempt,reply,price=trial
                self.log[n].refs.update(because((attempt,'contest'),(reply,'opposition'),(price,'price')))
        return n

    def die(self,y,n,killer=None):
        # On the master's death the core systems disband the army and
        # release servants. Link only the people who were still bound.
        bound={i:s for i,s in self.legion.items()} if y.id==self.lord else {}
        bound.update({i:z.source for i,z in self.risen.items() if z.owner==y.id})
        super().die(y,n,killer)
        for i,source in bound.items():
            trial=next((v for (s,j),v in self.binding_trials.items() if s==source and not v[2]),None)
            if trial and i not in self.risen and i not in self.legion:
                attempt,reply,_=trial
                self.record('bind_freed',i,y.id,self.log[attempt].c,why=self.log[attempt].why,
                            loc=self.log[source].loc,refs={source:'identity',attempt:'contest',
                                                           reply:'opposition',n:'dead'})

    def apply_rule(self,x,n,op,arg,cause,other):
        if op=='beast' and self.present(x.id) and not x.prisoner:
            watch=self.wolf_watch.pop(x.id,0)
            if watch:
                guard=self.p[self.log[watch].a]
                if self.local(guard,x.home) and not guard.beast and not self.guarding(guard):
                    self.beast_nights[x.id]=(x.beast,x.skills[:],dict(x.known))
                    x.beast='wolf'
                    x.skills[0]+=8
                    guard.blocked=max(guard.blocked,self.t+1)
                    self.wakeup(guard)
                    return self.action(x,n,'restrained',guard.id,watch)
            result=super().apply_rule(x,n,op,arg,cause,other)
            attack=self.journal_tail[n]
            event=self.log[attack]
            if event.b and event.why=='beast':
                self._wolf_answers(x,self.p[event.b],attack)
            return result
        if op=='withdraw':
            goals=[g for g in x.goals if not (g.end or g.cancelled)]
            result=super().apply_rule(x,n,op,arg,cause,other)
            for goal in goals:
                if goal.cancelled:
                    self._redirect(x,goal,self.journal_tail[n])
            return result
        return super().apply_rule(x,n,op,arg,cause,other)

    def _wolf_answers(self,wolf,victim,attack):
        for a in (victim.id,*self.kin(victim)):
            person=self.p[a]
            key=(wolf.id,victim.id,a)
            if (key in self.wolf_replies or not self.local(person,wolf.home) or
                    person.beast or not self.adult(person)):
                continue
            refs={attack:'cause'}
            if (person.traits[3]+person.traits[0]>=11 and person.odd!='mercy'
                    and not any(g.key=='avenge' and g.b==wolf.id and g.c==victim.id
                                and not(g.cancelled or g.end) for g in person.goals)):
                reply=self.record('wolf_answer',a,wolf.id,victim.id,why='avenge',refs=refs)
                person.enemies[wolf.id]=reply
                self.feel(a,wolf.id,'hatred',75,reply)
                self.aim(person,'avenge',wolf.id,victim.id,reply,82)
            elif wolf.id not in self.wolf_watch:
                reply=self.record('wolf_answer',a,wolf.id,victim.id,why='guard',refs=refs)
                self.wolf_watch[wolf.id]=reply
                self.feel(a,wolf.id,'hatred',32,reply)
            else:
                continue
            self.wolf_replies.add(key)
            person.friends.pop(wolf.id,None)
            wolf.friends.pop(a,None)
            self.wronged[a][wolf.id]=reply

    def _redirect(self,x,goal,proof):
        if not goal.cancelled or goal.end or not proof or not x.alive or x.beast:
            return
        e=self.log[proof]
        if e.kind!='harm_choice':
            return
        # A given burden can't create an endless loop of alternative goals.
        key=(x.id,e.delta['source'])
        if key in self.changed_plans:
            return
        active={g.key for g in x.goals if not (g.cancelled or g.end)}
        lord=self.g[x.clan].ruler
        possibilities=[('learn',0,'knowledge'),('rich',0,'wealth')]
        if lord and lord!=x.id and not x.service:
            possibilities.append(('serve',lord,'fame'))
        options=[(x.values[drive],k,b) for k,b,drive in possibilities
                 if k!=goal.key and k not in active and not (k=='rich' and self.ban(x.id,'money'))]
        if not options or self.t-x.born<36:
            return
        self.changed_plans.add(key)
        value,k,b=max(options)
        old=self.current.get(x.id)
        if old and old.goal is goal:
            self.close(old,'changed',proof)
        m=self.record('redirect',x.id,b,why=k,refs=because((goal.start,'abandoned'),(proof,'cause')),
                      former=goal.key)
        new=self.aim(x,k,b,0,m,65+value//5)
        if new:
            self.consider(x,k,m,43,new)

    def fight(self,x,y,g,act,refs):
        first=len(self.log)
        result=super().fight(x,y,g,act,refs)
        if g.cancelled and self.last_change.get(x.id,0)>=first:
            self._redirect(x,g,self.last_change[x.id])
        return result

    def civil(self,x,y,g,act,b,refs):
        first=len(self.log)
        result=super().civil(x,y,g,act,b,refs)
        if act=='marry' and g.cancelled:
            for who in (x,y):
                proof=self.last_change.get(who.id,0)
                if proof>=first and self.log[proof].why=='reject':
                    self._redirect(x,g,proof)
                    break
        return result

    def depart(self,x,dest,act,b=0,g=None,refs=None):
        first=len(self.log)
        result=super().depart(x,dest,act,b,g,refs)
        proof=self.last_change.get(x.id,0)
        if not result and g and not g.end and proof>=first and self.log[proof].why=='stay':
            g.cancelled=True
            self._redirect(x,g,proof)
        return result


def audit_binding(w):
    """Check the outcome against the paid price, actor and identity link."""
    goals={g.start for g in w.goals}
    paid_losses={r for e in w.log[1:] if e.kind=='maim'
                 for r,tag in e.refs.items() if tag=='cause' and w.log[r].kind=='bind_price'}
    for e in w.log[1:]:
        if e.kind in ('defy_order','leave_legion') and e.why in ('legion','risen'):
            source=e.delta['identity']
            struggle,counter,price=w.binding_trials[source,e.b]
            assert e.refs[price]=='price' and w.log[price].b==e.a
            assert struggle<counter<price<e.id
            assert w.log[struggle].b==w.log[source].a
            assert not w.log[counter].delta['held']
        elif e.kind=='bind_price':
            d=e.delta
            if e.why=='sacrifice':
                assert e.id in paid_losses
            elif e.why=='relic':
                assert d['relic_id'] not in w.relics and d['relic_id'] not in w.lost_gear
            else:
                assert e.why=='bargain'
                assert 0<d['paid']==d['before'][0]-d['after'][0]==d['after'][1]-d['before'][1]
        elif e.kind=='wolf_answer':
            bite=w.log[next(i for i,t in e.refs.items() if t=='cause')]
            assert (bite.why,bite.a,bite.b)==('beast',e.b,e.c)
            if e.why=='avenge':
                assert e.id in goals
        elif e.kind=='redirect':
            assert e.id in goals and e.delta['former']!=e.why
        elif e.kind in ('cleanse','remembered_aid') and e.delta.get('paid'):
            assert not any(w.log[r].kind=='hex' and w.bound_hex(r) for r in e.refs)
