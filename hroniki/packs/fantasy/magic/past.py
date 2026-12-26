"""Память личности и свидетельства живых. Снимок делается до утраты связей."""
from ..people.skills import skilled
from collections import Counter,defaultdict
from dataclasses import replace
from ..data.arts import Need,Offer
from ..telling.arcane_words import WORK
from engine.model import because
from ..base.travel import SEASON,YEAR

# Цель даёт предпочтение работе, но выполнение смены не закрывает клятву.
INTERESTS={
    'grain':('farm','preserve','feed','supply'), 'save':('rescue','guard','mend'),
    'hunt':('guard','forge'), 'explore':('rescue','supply'), 'escape':('rescue',),
    'rich':('mine','forge'), 'revolt':('forge',), 'avenge':('forge','guard'),
    'epic':('rescue','dispel','thaw','guard','repair')}
TRADE_JOB=dict(forging='forge',medicine='mend',food='farm',mining='mine',guard='guard',
               timber='repair',stone='repair',magic='dispel',hunting='guard',trade='supply')
PERSONAL={'mend','feed','dispel','forge','guard','rescue'}


class PastMixin:
    def __init__(self,seed,**kw):
        self.familiars={}
        self.oath_memory={}
        self.departed={}
        self.imprints={}
        self.unfinished={}
        self.aided=defaultdict(dict)
        self.wronged=defaultdict(dict)
        self.recognized={}
        self.dread={}
        self.past_events=defaultdict(list)
        self.petitions={}
        self.devotion={}
        self.bond_points=Counter()
        self.last_company={}
        self.mourners=set()
        self.changes={}
        self.remembered_work=set()
        self.recall_by_vow=defaultdict(list)
        super().__init__(seed,**kw)
        for x in self.p.values():
            if not x.beast and any(self.evil(k) for k in x.goods):
                n=self.record('old_brand',x.id,why='curse')
                self.imprint(n,x.id,'brand')

    def snapshot(self,x,killer=0,death=0):
        i=x.id
        arc=self.current.get(i)
        vow=arc.vow if arc and not arc.end and not (arc.goal and arc.goal.end) else self.unfinished.get(i,0)
        family=list(dict.fromkeys(j for j in (*x.parents,*x.children,x.spouse,*self.kin(x)) if j))
        friends=list(x.friends)
        loved=self.loves.get(i,(0,))[0]
        if loved and loved not in friends:
            friends.append(loved)
        enemies=dict(x.enemies)
        enemies.update(self.wronged[i])
        if killer:
            enemies[killer]=death
        return dict(person=i,trade=x.career.trade,rank=x.career.rank,family=family,
                    spouse=x.spouse,children=list(x.children),friends=friends,grudges=enemies,
                    killer=killer,vow=vow,benefactors=dict(self.aided[i]),death=death)

    def close(self,a,status,proof=0):
        if status in ('changed','quit','dead','withdrawn','open','renounced'):
            self.unfinished[a.owner]=a.vow
        elif status=='done':
            self.unfinished.pop(a.owner,None)
        return super().close(a,status,proof)

    def die(self,y,n,killer=None):
        if not y.beast:
            self.departed[y.id]=self.snapshot(y,killer.id if killer else 0,n)
        super().die(y,n,killer)
        # Скелет вассала и тело для полевых работ не могут существовать одновременно.
        if n in self.spent_graves:
            self.burials[self.log[n].loc].pop(y.id,None)
        self.changes.pop(y.id,None)

    def imprint(self,n,i,form):
        if not i or self.p[i].beast:
            return
        p=self.departed.get(i) or self.snapshot(self.p[i])
        self.imprints[n]=p
        if p['vow']:
            self.recall_by_vow[p['vow']].append(n)
        e=self.log[n]
        e.delta.update(past=p,form=form)
        if form in ('stone','brand','hex'):
            self.changes.setdefault(i,{})[form]=n

    def give(self,item,x,n):
        previous=self.items.get(item)
        super().give(item,x,n)
        if n and self.evil(item):
            self.changes.get(previous,{}).pop('brand',None)
            self.imprint(n,x.id,'brand')

    record_kinds = {
        'bind_body','dead_rise','awaken','soul_return','hex','peril','revive','cleanse',
        'treat','aid','spare','pulled_out','release','ransom','share','protect','cure',
        'rob','wound','cheat','turn','attack'
    }

    def after_record(self, e):
        n = e.id
        k,i,j=e.kind,e.a,e.b
        if k in ('bind_body','dead_rise'):
            self.imprint(n,j,'risen' if k=='bind_body' else 'legion')
        elif k=='awaken' and e.why=='skeleton':
            self.imprint(n,j,'skeleton')
            self.oath_memory[i]=n
            self.spent_graves.add(self.p[j].death)
            self.fallen.pop(j,None)
        elif k=='soul_return' and e.delta.get('feat')=='underworld':
            self.imprint(n,j,'ghost')
        elif k=='hex':
            self.imprint(n,i,'hex')
        elif k=='peril' and e.why=='stone':
            self.imprint(n,j,'stone')
        elif k in ('revive','cleanse'):
            self.changes.get(i,{}).pop('stone' if k=='revive' else 'hex',None)
        if k in ('treat','aid','spare','pulled_out','release','ransom','share','protect'):
            target=e.delta.get('free') or j
            if i and target and target!=i:
                self.aided[target][i]=n
        elif k=='cure':
            for source,tag in e.refs.items():
                if tag=='remedy':
                    maker=self.log[source]
                    self.aided[i][maker.c or maker.a]=n
        elif k in ('rob','wound','cheat','turn','attack') and i and j and i!=j:
            self.wronged[j][i]=n

    def past_note(self,kind,i,j,source,*,other=0,loc=None,proof=0,**details):
        past=self.imprints[source]
        refs=because((source,'identity'),(proof,'evidence'),(past['vow'],'memory'))
        n=self.record(kind,i,j,other,loc=loc,refs=refs,why=self.log[source].delta['form'],
                      identity=source,person=past['person'],**details)
        self.past_events[source].append(n)
        return n

    def relation(self,p,j):
        i=p['person']
        if j==p['killer']:
            return 'killer',p['death']
        if j in p['grudges']:
            return 'enemy',p['grudges'][j]
        if i in self.wronged[j] or i in self.p[j].enemies:
            return 'enemy',self.wronged[j].get(i,self.p[j].enemies.get(i,0))
        if j in p['children']:
            return 'child',0
        if j in p['family']:
            return 'family',0
        if i in self.aided[j]:
            return 'grateful',self.aided[j][i]
        if j in p['benefactors']:
            return 'helper',p['benefactors'][j]
        if j in p['friends'] or i in self.p[j].friends:
            return 'friend',0
        return '',0

    def meet_past(self,source,j,loc):
        p=self.imprints[source]
        i=p['person']
        x=self.p[j]
        if i==j or x.beast or not self.local(x,loc):
            return 0
        tag,proof=self.relation(p,j)
        if not tag:
            return 0
        if (source,j) in self.recognized:
            return self.recognized[source,j]
        # Испуг проходит. Уже пережитая помощь может перевесить страх.
        hostile=tag in ('enemy','killer')
        scary=(x.traits[0]+x.traits[1]//3+int(i in self.aided[j])*4
               +int(tag=='grateful')*2+self.regard(j,i)//4<6)
        kind='old_enemy' if hostile else 'recoil' if scary else 'recognition'
        n=self.past_note(kind,i,j,source,loc=loc,proof=proof,relation=tag)
        self.recognized[source,j]=n
        if scary and not hostile:
            self.dread[source,j]=self.day+2*SEASON
        self.feel(j,i,'hatred' if hostile else 'friendship',15 if hostile else 4,n)
        return n

    def links_at(self,source,loc):
        p=self.imprints[source]
        i=p['person']
        known={p['killer'],*p['grudges'],*p['children'],*p['family'],*p['benefactors'],*p['friends']}
        for j in self.targets(loc):
            if j in known or i in self.p[j].enemies or i in self.p[j].friends:
                if j!=i and self.relation(p,j)[0]:
                    yield j
            elif i in self.wronged.get(j,()) or i in self.aided.get(j,()):
                if j!=i:
                    yield j

    def active_past(self,i):
        forms=self.changes.get(i)
        if not forms:
            return None
        return forms.get('stone') or forms.get('hex') or forms.get('brand')

    def memory_for(self,o):
        if o.kind=='grave':
            return 0,self.departed.get(o.worker)
        if o.kind=='ghost':
            source=o.source
        elif o.kind=='dead':
            source=self.risen[o.worker].source
        else:
            source=self.active_past(o.worker)
        return source,self.imprints.get(source)

    def dream_fit(self,p,need):
        if not p['vow']:
            return False
        e=self.log[p['vow']]
        if e.why=='master':
            return TRADE_JOB.get(p['trade'])==need.job
        if e.why=='family':
            return need.target and need.target==e.b
        if e.why=='save' and e.c:
            return need.target==e.c or need.job=='rescue' and e.c in self.log[need.cause].affected
        if e.why=='avenge' and e.b==need.target:
            return False
        return need.job in INTERESTS.get(e.why,())

    def memory_score(self,need,group):
        change=0
        for o in group:
            _,p=self.memory_for(o)
            if not p:
                continue
            if self.dream_fit(p,need):
                change+=32
            if need.target and need.target!=p['person']:
                tag,_=self.relation(p,need.target)
                change+=dict(child=54,family=32,friend=20,helper=28,grateful=15,
                             enemy=-14,killer=-18).get(tag,0)
        for o in group:
            key=self.creature_key(o)
            if key:
                talent,allies,last=self.familiars.get(key,('',{},0))
                change+=12*(talent==need.job)+25*(need.target in allies)
                if need.target in self.wronged[o.worker]:
                    change-=45
        return change

    def creature_key(self,o):
        if o.kind=='dragon':
            return ('dragon',o.source)
        if self.p[o.worker].beast and o.kind!='ice':
            return ('creature',o.worker)

    def local_needs(self,s,people):
        original=list(super().local_needs(s,people))
        yield from original
        # В очереди могут быть несколько раненых или клиентов. Теперь у
        # исполнителя есть возможность заметить другого человека.
        memories=[self.imprints[z.source] for z in self.risen.values() if z.site==s.id]
        memories.extend(self.imprints[n] for x in people if (n:=self.active_past(x.id)))
        memories.extend(self.imprints[self.ashes[x.id]] for x in people if x.id in self.ashes)
        if not memories:
            return
        for x in people:
            if not any(self.relation(p,x.id)[0] for p in memories if p['person']!=x.id):
                continue
            for task in original:
                if x.id==task.target:
                    continue
                if task.job=='mend' and x.hurt and self.t-self.log[x.hurt].t<8:
                    yield replace(task,target=x.id,cause=x.hurt)
                if task.job=='dispel' and x.id in self.hexes:
                    yield replace(task,target=x.id,cause=self.hexes[x.id])
                if task.job=='feed' and x.food and x.food==s.famine:
                    yield replace(task,target=x.id)
                if task.job=='guard' and self.adult(x):
                    yield replace(task,target=x.id)
                if task.job=='forge' and self.adult(x) and x.equipment['weapon'] and (
                    x.equipment['weapon'].quality<3 and self.last_order.get(x.id,0)<=self.t
                        and self.budget(x)>=self.price(x,'ordinary')):
                    yield replace(task,target=x.id,cause=x.oath,reward=self.price(x,'ordinary'))

    def offers(self,loc,people,needs):
        offers=super().offers(loc,people,needs)
        enhanced=[]
        for o in offers:
            source,p=self.memory_for(o)
            if p and o.kind=='ghost':
                # У духа есть знание ремесла. Для материальной работы по-прежнему нужны условия.
                o=replace(o,powers={**o.powers,p['trade']:p['rank']})
            enhanced.append(o)
        return enhanced

    def execute_work(self,s,need,group,p,score,alternatives):
        # Сперва настоящее поднятие. Отказ не возвращает цену ритуала.
        ready=[]
        for o in group:
            if o.kind=='grave':
                source=self.bind(self.p[o.owner],o.worker,need.cause,need=need)
                if not source:
                    return False
                self.leases[o.owner]=self.day+SEASON
                o=replace(o,kind='dead',source=source,cost=0)
            ready.append(o)
        contexts=[]
        for o in ready:
            key=self.creature_key(o)
            if key and need.target and need.target in self.wronged[o.worker]:
                injury=self.wronged[o.worker][need.target]
                if (key,injury) not in self.mourners:
                    self.mourners.add((key,injury))
                    self.record('beast_refusal',o.worker,need.target,loc=s.id,why=o.kind,
                                refs={injury:'injury'},job=need.job)
                return False
        for o in ready:
            source,past=self.memory_for(o)
            if not source or not past:
                continue
            i,j=past['person'],need.target
            tag=''
            if j and j!=i:
                tag,_=self.relation(past,j)
                encounter=self.meet_past(source,j,s.id)
                if self.dread.get((source,j),0)>self.day:
                    self.denial(source,j,encounter,'reject_aid',need,s.id)
                    return False
                if tag in ('enemy','killer'):
                    owner=self.p[o.owner]
                    resistance=2*self.p[i].traits[3]+self.p[i].traits[0]+5*(tag=='killer')
                    command=owner.traits[2]+owner.traits[3]+owner.career.rank//10
                    if o.kind!='dead' or (self.contest_service(o,need,source,encounter,resistance,command)
                                          if hasattr(self,'contest_service') else resistance>command):
                        self.denial(source,j,encounter,'defy_order',need,s.id)
                        return False
            contexts.append((o,source,past,tag))
        n=super().execute_work(s,need,tuple(ready),p,score,alternatives)
        e=self.log[n]
        e.delta['memory_score']=self.memory_score(need,ready)
        for o in ready:
            key=self.creature_key(o)
            if not key:
                continue
            talent,allies,last=self.familiars.get(key,('',{},0))
            if last:
                e.refs[last]='experience'
            if need.target:
                if need.target in allies:
                    self.record('beast_return',o.worker,need.target,why=o.kind,loc=s.id,
                                refs={n:'work',allies[need.target]:'old_help'},job=need.job)
                allies[need.target]=n
            self.familiars[key]=talent or need.job,allies,n
        for o,source,past,tag in contexts:
            i,j=past['person'],need.target
            if j and j!=i and need.job in PERSONAL:
                self.aided[j][i]=n
                self.feel(j,i,'gratitude',25,n)
            if tag in ('enemy','killer'):
                self.past_note('forced_service',i,j,source,other=o.owner,loc=s.id,
                               proof=n,relation=tag,job=need.job)
                self.feel(i,o.owner,'hatred',20,n)
            if past['vow'] and source not in self.remembered_work and self.dream_fit(past,need):
                self.remembered_work.add(source)
                self.past_note('old_vow',i,j,source,proof=n,loc=s.id,job=need.job)
            if tag in ('family','child','friend','helper','grateful'):
                self.past_note('old_help',i,j,source,proof=n,loc=s.id,job=need.job,relation=tag)
        return n

    def denial(self,source,j,encounter,kind,need,loc):
        key=source,j,need.job,kind
        if key not in self.mourners:
            self.mourners.add(key)
            self.past_note(kind,self.imprints[source]['person'],j,source,
                           loc=loc,proof=encounter,job=need.job)

    def share_time(self,z):
        x,y=self.p[z.owner],self.p[z.body]
        if not self.local(x,z.site) or self.day<self.last_company.get(z.body,-SEASON)+SEASON:
            return
        self.last_company[z.body]=self.day
        p=self.imprints[z.source]
        if (not z.shifts or x.id in p['family'] or x.id in p['grudges']
                or y.id in x.enemies or x.spouse or z.body in self.devotion
                or not self.unrelated(x,y) or not self.adult(x)):
            return
        # Односторонняя привязанность. Умерший не становится кандидатом на свадьбу.
        known=int(x.id in p['friends'] or x.id in p['benefactors'])
        cared=int(y.id in self.aided[x.id])
        self.bond_points[z.body]+=2+known*3+cared*4+int(x.traits[1]>=6)
        if (self.bond_points[z.body]>=18 and x.values['family']+x.traits[1]*5+
                25*known+20*cared+self.regard(x.id,y.id)>=92):
            n=self.past_note('deathless_love',x.id,y.id,z.source,loc=z.site,proof=z.last,
                             closeness=self.bond_points[z.body])
            self.devotion[z.body]=n
            self.feel(x.id,y.id,'love',75,n)

    def burial_request(self,z):
        owner=self.p[z.owner]
        if not self.local(owner,z.site) or not z.shifts and not (z.body in self.service34):
            return
        p=self.imprints[z.source]
        i=z.body
        visitors=[j for j in p['family'] if j!=z.owner and self.local(self.p[j],z.site)
                  and self.adult(self.p[j])]
        if not visitors:
            return
        j=max(visitors,key=lambda j:self.family_weight(self.p[j],i))
        kin=self.p[j]
        weight=kin.values['family']//2+kin.traits[1]*4+15*int(j in p['children'])
        fear=self.dread.get((z.source,j),0)>self.day
        if weight<45 and not fear:
            return
        love=self.devotion.get(i,0)
        earlier=self.petitions.get(i)
        if earlier:
            if earlier[1]==love or self.day-self.log[earlier[0]].day<YEAR:
                return
        elif self.day-self.log[z.source].day<2*YEAR and not fear:
            return
        self.meet_past(z.source,j,z.site)
        request=self.past_note('ask_rest',j,i,z.source,other=z.owner,loc=z.site,
                               proof=self.recognized.get((z.source,j),0),child=j in p['children'])
        # Свидетель может выступить только за реальную услугу. Учитываем
        # также прижизненные спасения, даже если изменился распорядитель.
        neighbors=[a for a in self.targets(z.site) if a not in (*visitors,z.owner) and
                   self.adult(self.p[a]) and i in self.aided[a] and
                   self.relation(p,a)[0] not in ('enemy','killer') and
                   self.dread.get((z.source,a),0)<=self.day]
        oppose=0
        if neighbors:
            speaker=max(neighbors,key=lambda a:self.aided[a][i])
            service=self.aided[speaker][i]
            oppose=self.past_note('village_plea',speaker,i,z.source,other=j,loc=z.site,proof=service,
                                   support=len(neighbors),trade=z.trade)
            self.log[oppose].refs[request]='petition'
            for a in neighbors:
                if a!=speaker:
                    self.log[oppose].affected.append(a)
        mercy=weight+owner.traits[1]*3+owner.values['justice']//3+20*int(fear)
        keep=40+owner.traits[2]*6+int(i in self.devotion)*100
        if neighbors:
            keep+=24+min(30,len(neighbors)*9)
            if z.trade=='medicine' and not any(self.p[a].career.trade=='medicine' and
                    self.p[a].career.rank>=55 for a in self.targets(z.site)):
                keep+=25
        if z.source in self.remembered_work:
            mercy+=12
        # Если привязанность удержала тело, хозяин тратит свои деньги на сохранение связи.
        price=self.d.JOB_PAY*2 if love else 0
        retain=keep>mercy and owner.money>=price
        if retain:
            owner.spend(price)
        verdict=self.past_note('keep_bound' if retain else 'rest_granted',z.owner,i,z.source,
                          other=j,loc=z.site,proof=request,mercy=mercy,keep=keep,
                          paid=price if retain else 0,love=love)
        if love:
            self.log[verdict].refs[love]='love'
        if oppose:
            self.log[verdict].refs[oppose]='opposition'
        self.petitions[i]=verdict,love
        self.feel(j,z.owner,'hatred' if retain else 'gratitude',60,verdict)
        if not retain:
            self.release_body(i,verdict,'rest')

    def visit_changed(self,i,source):
        x=self.p[i]
        form=self.log[source].delta['form']
        if not x.alive or not self.present(i) or (x.prisoner and form!='stone'):
            return
        for j in self.links_at(source,x.home):
            visitor=self.p[j]
            n=self.meet_past(source,j,x.home)
            if not n or self.dread.get((source,j),0)>self.day or not self.adult(visitor):
                continue
            kind=self.log[n].kind
            key=source,j,'visit'
            if key in self.mourners:
                continue
            if kind=='old_enemy':
                self.mourners.add(key)
                self.feel(j,i,'hatred',45,n)
                continue
            # Друзья оплачивают помощь из собственного кошелька, только
            # когда в этом месте есть настоящий знающий целитель.
            if form not in ('stone','hex') or self.regard(j,i)<2 and i not in self.aided[j]:
                continue
            if form=='hex' and hasattr(self,'bound_hex') and self.bound_hex(source):
                continue
            if form=='hex' and not self.can_lift(i,source):
                continue
            if form=='hex':
                if self.treat39(x,source,visitor,n):
                    self.mourners.add(key)
                    return
                continue
            healer=next((self.p[a] for a in self.targets(x.home) if a not in (i,j)
                and skilled(self.p[a],'heal') and self.p[a].career.rank>=60
                and a not in self.hexes and 'magic' not in self.scars.get(a,()) and self.can_work(self.p[a])),None)
            fee=self.d.JOB_PAY*(6 if form=='stone' else 3)
            if not healer or self.budget(visitor)<fee or self.guarding(visitor):
                continue
            self.mourners.add(key)
            m=self.past_note('remembered_aid',j,i,source,other=healer.id,
                             loc=x.home,proof=n,paid=fee)
            self._move_cash(visitor,healer,m,fee)
            self.aided[i][j]=m
            if form=='stone':
                self.release(x,m)
            else:
                self.hexes.pop(i,None)
                self.record('cleanse',i,healer.id,why='memory',paid=0,refs={source:'cause',m:'support'})
            self.feel(i,j,'gratitude',55,m)
            return

    def remember_opponent(self,i,x,y,attack):
        source=self.oath_memory.get(i)
        if not source:
            return False
        past=self.imprints[source]
        if self.relation(past,y.id)[0] in ('child','family','friend','helper'):
            self.past_note('stay_blade',past['person'],y.id,source,other=x.id,loc=x.home,proof=attack)
            return True
        return False

    def life_month(self):
        # К этому моменту человек может быть освобождён или уже мёртв.
        for i,forms in list(self.changes.items()):
            for form,n in list(forms.items()):
                if form=='hex' and self.hexes.get(i)!=n or form=='stone' and self.stone.get(i)!=n:
                    forms.pop(form,None)
                elif form!='brand' or any(self.evil(k) for k in self.p[i].goods):
                    self.visit_changed(i,n)
            if not forms:
                self.changes.pop(i,None)
        super().life_month()
        if self.day%SEASON:
            return
        for i,z in list(self.risen.items()):
            if not self.local(self.p[z.owner],z.site):
                continue
            for j in self.links_at(z.source,z.site):
                self.meet_past(z.source,j,z.site)
            self.share_time(z)
            self.burial_request(z)
        if self.lord and self.local(self.p[self.lord],self.p[self.lord].home):
            loc=self.p[self.lord].home
            for i,n in list(self.legion.items()):
                for j in self.links_at(n,loc):
                    self.meet_past(n,j,loc)
                    if j in self.imprints[n]['family'] and self.p[i].traits[1]>=6:
                        if hasattr(self,'contest_legion') and not self.contest_legion(i,j,n,loc):
                            continue
                        self.past_note('leave_legion',i,j,n,other=self.lord,loc=loc,
                                       proof=self.recognized[n,j])
                        self.legion.pop(i)
                        break
