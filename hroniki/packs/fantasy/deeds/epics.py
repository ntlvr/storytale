"""Десятый круг. Открытые бедствия продолжают действовать и без героя."""
from ..creatures.kinds import has
from dataclasses import dataclass, field, replace
from collections import Counter
from random import Random
from ..base.lives import Life
from engine.model import Goal, because
from ..base.parties import capacity
from ..base.travel import YEAR
from ..data.arts import fits, potential
from .feats import TROUBLES, FEATS, CAUSES, WAYS

EPICS=set('dark_lord dead_rise restless gate_open soul_taken hell_tithe cursed_land epic_call epic_pay '
          'epic_win epic_fail epic_step epic_oath egg_found egg_feed egg_hatch procession refugees '
          'blood_demand fiend hell_break hold_pass ash_trial soul_return bridge_open sealed_inside dark_end epic_way'.split())
TRIES=3            # столько разных путей пробует упорный герой
SPIRIT=9           # отвага + честолюбие, с которых после провала пробуют снова


@dataclass
class Feat:
    kind: str
    site: int
    target: int
    source: int
    effort: int=0
    action: int=0
    companions: list=field(default_factory=list)
    way: str=''                                   # путь этой попытки (deeds/feats.py)
    failed: list=field(default_factory=list)      # что уже не вышло


class EpicMixin:
    def __init__(self,seed,**kw):
        self.saga=Random(491221+seed)
        self.epic_tasks={}
        self.epic_claims=Counter()
        self.epic_done={}
        self.epic_attempts=set()
        self.undying={}
        self.portals={}
        self.curses={}
        self.fallen={}
        self.legion={}
        self.souls={}
        self.saved_souls={}
        self.graves={}
        self.lord=0
        self.dark_origin=0
        self.next_lord=0
        self.egg_owner=self.hatchling=self.egg_event=0
        self.ashes={}
        self.bridges={}
        self.tribute_free=set()
        self.protected={}
        self.epic_queue=[]
        self.last_tithe=0
        self.breach=0
        self.demon_horde=Counter()
        super().__init__(seed,**kw)
        self.wyrm=next(i for i in self.beasts if has(self.p[i],'hoards'))
        self.nest=self.p[self.wyrm].home
        self.giant=next(i for i in self.beasts if has(self.p[i],'winter'))

    record_kinds = {'vault_open','pact','kill','peril','natural','heirloom','relic_found'}

    def after_record(self, e):
        n = e.id
        self.epic_queue.append(n)

    def strength(self,x):
        return (super().strength(x)+(min(len(self.legion),18) if x.id==self.lord else 0)
                +8*(x.id==self.hatchling)+3*(x.id in self.ashes))

    def power_refs(self,x):
        refs=super().power_refs(x)
        if x.id==self.lord and self.legion:
            refs[max(self.legion.values())]='army'
        if x.id==self.hatchling:
            refs[self.egg_event]='wyrm'
        if x.id in self.ashes:
            refs[self.ashes[x.id]]='spirit'
        return refs

    def die(self,y,n,killer=None):
        super().die(y,n,killer)
        if y.id==self.lord:
            self._end_darkness(n)
        if y.id==self.egg_owner:
            self.egg_event=self.record('egg_found',y.id,why='lost',refs={n:'dead',self.egg_event:'egg'},
                                         lost=True,place=y.home)
            self.egg_owner=0
            self.nest=y.home
        if y.id==self.hatchling:
            self.hatchling=0

    def _end_darkness(self,n):
        self.record('dark_end',self.lord,why='necromancer',refs={n:'cause',self.dark_origin:'origin'},
                    many=list(self.legion),released=len(self.legion))
        self.lord=self.dark_origin=0
        self.legion.clear()
        self.next_lord=self.day+12*YEAR

    def tribute(self,x):
        if x.home in self.tribute_free:
            return
        before=len(self.log)
        super().tribute(x)
        return

    def crossing(self,a,b,mode,y=None):
        if a in self.bridges and self.lairs.get(a) and has(self.p[self.lairs[a]],'toll'):
            return 0
        return super().crossing(a,b,mode,y)

    def _observe_epics(self):
        events,self.epic_queue=self.epic_queue,[]
        for j in events:
            e=self.log[j]
            if e.kind in ('natural','kill'):
                i=e.a if e.kind=='natural' else e.b
                if not self.p[i].beast:
                    self.graves[i]=j
                    if e.kind=='kill':
                        if j not in getattr(self,'spent_graves',()):
                            self.fallen[i]=j
            elif (e.kind=='vault_open' and self.devil
                  and (self.devil.alive)
                  and self.saga.randrange(3)!=0 and e.loc not in self.protected):
                self.portals[e.loc]=self.record('gate_open',e.a,why='seal',loc=e.loc,
                    refs={j:'origin'},ruin=e.loc,artifact=e.delta['artifact'])
            elif e.kind=='peril' and e.why=='tribute':
                self.last_tithe=j

    def _blight(self,loc,n):
        if loc in self.protected:
            return
        victims=[i for i in self.targets(loc) if i not in self.hexes]
        if not victims:
            return
        i=self.saga.choice(victims)
        m=self.record('cursed_land',i,why='cleanse',refs={n:'origin'},loc=loc,region=loc)
        if self.hex_person(self.p[i],m):
            self.curses[loc]=m

    def _epic_year(self):
        self.claim_command()
        if self.lord:
            x=self.p[self.lord]
            if x.alive and not x.prisoner and self.present(x.id):
                fallen=self.local_fallen(x)
                for i in fallen[:3]:
                    if (not self.can_bind_named(x)):
                        break
                    grave=self.fallen.pop(i)
                    if i in self.saved_souls or grave in getattr(self,'spent_graves',()):
                        continue
                    if i in self.souls:
                        continue
                    self.spent_graves.add(grave)
                    self.burials[self.log[grave].loc].pop(i,None)
                    self.legion[i]=self.record('dead_rise',x.id,i,why='necromancer',
                        refs={grave:'dead',self.dark_origin:'origin'},army=len(self.legion)+1)
                if self.legion:
                    loc=self.saga.choice([x.home,*self.s[x.home].links])
                    if loc not in self.protected:
                        victims=self.targets(loc)
                        if victims:
                            z=self.p[self.saga.choice(victims)]
                            if z.id!=self.lord:
                                stolen=min(z.money,len(self.legion))
                                n=self.record('restless',x.id,z.id,why='necromancer',loc=loc,
                                    refs={max(self.legion.values()):'origin'},stolen=stolen,army=len(self.legion))
                                z.spend(stolen)
                                x.receive(stolen,n)
                                self._blight(loc,n)
        for loc,n in self.portals.items():
            if loc in self.protected:
                continue
            self.demon_horde[loc]+=1
            targets=[i for i in self.targets(loc) if i not in self.souls and i not in self.saved_souls
                     and not self.means(self.p[i],'curse') and self.t-self.p[i].born>=64]
            if targets:
                i=self.saga.choice(targets)
                attack=self.record('fiend',self.devil.id,i,why='seal',loc=loc,refs={n:'origin'},
                                   count=self.demon_horde[loc])
                self.souls[i]=self.record('soul_taken',self.devil.id,i,why='souls',loc=loc,
                    refs={attack:'origin'},captive=i)
                self.hex_person(self.p[i],attack)
            self._blight(self.saga.choice([loc,*self.s[loc].links]),n)
        if len(self.souls)>=3:
            if not self.breach:
                self.breach=self.record('hell_break',self.devil.id,why='souls',many=list(self.souls),
                                        refs={j:'origin' for j in self.souls.values()},count=len(self.souls))
            self._blight(self.saga.choice(list(self.s)),self.breach)
        for i,n in self.souls.items():
            x=self.p[i]
            if x.alive and x.money:
                cost=min(x.money,self.d.JOB_PAY)
                j=self.record('hell_tithe',self.devil.id,i,why='souls',loc=x.home,refs={n:'origin'},paid=cost)
                x.spend(cost)
                self.devil.receive(cost,j)

    def life_month(self):
        self._observe_epics()
        if self.day%YEAR==90:
            self._epic_year()
        if self.day%180==90:
            candidates=[x for x in self.p.values() if self._ready_epic(x) and x.ambition>=1]
            if candidates:
                x=max(candidates,key=lambda x:x.ambition*12+x.values['adventure']+
                      getattr(getattr(x,'hero',None),'rank',0)*16+self.saga.randrange(80))
                self.seek_epic(x,0)
        return super().life_month()

    def _ready_epic(self,x):
        return (x.alive and not x.beast and not x.simple and not x.prisoner and self.present(x.id)
                and self.t-x.born>=60 and x.id not in self.current and x.id not in self.captain
                and x.id!=self.lord and not self.guarding(x) and not self.ruler(x.id))

    def _epic_choices(self,x):
        if self.lord and self.legion:
            yield 'necromancer',self.p[self.lord].home,self.lord,max(self.legion.values())
        for loc,n in self.portals.items():
            yield 'seal',loc,0,n
        for loc,(_,n) in self.ice.items():
            yield 'frost',loc,self.giant,n
        if self.last_tithe and self.p[self.wyrm].alive:
            loc=self.log[self.last_tithe].loc
            if loc not in self.tribute_free:
                yield 'tribute',loc,self.wyrm,self.last_tithe
        if self.souls:
            yield 'souls',self.devil.home,self.devil.id,max(self.souls.values())
        for loc,n in self.curses.items():
            yield 'cleanse',loc,0,n
        for loc,i in self.lairs.items():
            if loc not in self.bridges and has(self.p[i],'toll'):
                yield 'bridge',loc,i,self.dangers[i].last
        for loc,n in {**self.curses,**self.portals}.items():
            if len(self.targets(loc))>=3 and loc not in self.protected:
                yield 'evacuate',loc,0,n
        if not self.egg_owner and not self.hatchling and not self.epic_done.get('egg'):
            yield 'egg',self.nest,self.wyrm,self.egg_event or self.p[self.wyrm].death or self.dangers[self.wyrm].last
        if x.id not in self.undying:
            for loc,site in self.ruins.items():
                if site.opened and site.kind=='храм':
                    yield 'undying',loc,0,site.opened
        for i in (*x.parents,*x.children,*x.friends):
            if i in self.graves and i not in self.saved_souls:
                yield 'underworld',self.log[self.graves[i]].loc,i,self.graves[i]
        for origin,relic in self.antiques.items():
            if relic.owner==x.id:
                for loc,n in {**self.curses,**self.portals}.items():
                    if loc not in self.protected and loc!=x.home:
                        yield 'convoy',loc,origin,n

    def seek_epic(self,x,source):
        if not self._ready_epic(x):
            return False
        options=[]
        hunger=source and self.log[source].kind=='hunger'
        for key,site,target,n in self._epic_choices(x):
            if hunger and (not TROUBLES[key].feeds or site!=x.home and site not in self.s[x.home].links):
                continue
            if (x.id,key) in self.epic_attempts or any(
                    a.key=='epic' and self.epic_tasks[a.vow].kind==key and
                    self.epic_tasks[a.vow].site==site for a in self.current.values()):
                continue
            local=site==x.home or site in self.s[x.home].links
            trouble=TROUBLES[key]
            if any((x.traits[0] if k=='brave' else x.values[k])<least for k,least in trouble.needs):
                continue
            score=x.values[trouble.duty]+30*local+self.saga.randrange(40)+trouble.pull-self.epic_claims[key]*3
            if site!=x.home and not self.itinerary(x,x.home,site,'foot')[1]:
                continue
            options.append((score,key,site,target,n))
        if not options:
            return False
        _,key,site,target,n=max(options)
        return self._pledge_epic(x,source,Feat(key,site,target,n))

    def _pledge_epic(self,x,source,t):
        if t.kind=='necromancer':
            x,source=self.personal_turn(x,self.p[t.target],t.site,source,epic=True)
            if not x:
                return False
        key=t.kind
        relative=0 if key=='convoy' else t.target
        why=self.record('epic_call',x.id,relative,why=key,refs=because((t.source,'origin'),(source,'cause')),
                        feat=key,place=t.site)
        intensity=min(100,80+x.ambition*3+x.values[TROUBLES[key].duty]//10)
        vow=self.record('vow',x.id,relative,why='epic',refs={why:'cause'},drive=TROUBLES[key].duty,feat=key,
                        value=x.values[TROUBLES[key].duty],ruin=t.site,intensity=intensity,age=(self.t-x.born)//4,
                        coins=x.money,rank=x.career.rank,impressions=1)
        a=Life(x.id,'epic',why,vow,intensity)
        self.arcs.append(a)
        self.current[x.id]=self.life_index[vow]=a
        self.epic_tasks[vow]=t
        self.epic_attempts.add((x.id,key))
        self.epic_claims[key]+=1
        self.wakeup(x)
        return True

    def decide(self,x):
        a=self.current.get(x.id)
        if a and a.key=='epic' and not x.prisoner and not x.food:
            self.wakeup(x)
            return
        return super().decide(x)

    def land(self,trip,reason=''):
        if trip.action!='epic':
            return super().land(trip,reason)
        super().land(replace(trip,origin=trip.dest),reason)
        a=self.current.get(trip.actor)
        if a and a.key=='epic' and a.vow in trip.refs and not reason:
            self.step_of(a,'epic_step',refs={trip.last:'road'},feat=self.epic_tasks[a.vow].kind,place=trip.dest)

    def pursue(self,a):
        super().pursue(a)
        if a.end or a.key!='epic' or self.day%30:
            return
        t=self.epic_tasks[a.vow]
        x=self.p[a.owner]
        if x.prisoner or not self.present(x.id) or self.guarding(x):
            return
        if self.day-self.log[a.vow].day>6*YEAR:
            return self._epic_result(a,False,'time')
        if t.kind=='evacuate' and t.companions:
            if any(i in self.trips for i in t.companions):
                return
            count=sum(self.p[i].alive and self.p[i].home!=t.site for i in t.companions)
            return self._epic_result(a,bool(count),'evacuation',count=count)
        if not self._valid_epic(x,t):
            return self._epic_result(a,False,'late')
        if t.kind=='necromancer':
            t.site=self.p[t.target].home
        if x.home!=t.site:
            days,path=self.itinerary(x,x.home,t.site,'foot')
            if not path:
                self.subgoal(a,'passage',place=t.site)
                return
            if self.budget(x)<self.provisions(x,days):
                return self.earn(x,a,self.provisions(x,days))
        trouble=TROUBLES[t.kind]
        threat=trouble.hard
        if trouble.team and a.plan!='march':
            team=self.teams[x.id]
            if len(team)<min(capacity(x),2) and self.strength(x)+sum(
                    self.strength(self.p[i]) for i in team)<threat:
                before=a.failures
                if self.recruit(x,a,threat) or before<a.failures:
                    return
        a.plan='march'
        if x.home!=t.site:
            if self.depart(x,t.site,'epic',refs={a.vow:'vow',a.cause:'cause'}):
                a.spent+=self.log[self.trips[x.id].start].delta['paid']
            return
        if t.kind=='necromancer' and not self.present(t.target):
            return
        # Каждая попытка расходует деньги и время. Продолжительный подвиг можно
        # потерять при болезни, гибели, смене цели или победе другого отряда.
        price=self.d.JOB_PAY*trouble.price
        if self.budget(x)<price:
            return self.earn(x,a,price)
        x.spend(price)
        a.spent+=price
        t.effort+=1
        t.action=self.step_of(a,'epic_pay',feat=t.kind,cost=price,total=a.spent,effort=t.effort,
                              refs={t.source:'origin'})
        if t.kind=='egg':
            if not self.egg_owner:
                self.egg_owner=x.id
                self.egg_event=self.step_of(a,'egg_found',feat=t.kind,place=x.home)
            if t.effort<trouble.months:
                self.step_of(a,'egg_feed',feat=t.kind,month=t.effort)
                return
        if t.effort<trouble.months:
            return
        self._attempt_epic(x,a,t)

    def _valid_epic(self,x,t):
        k=t.kind
        if k=='necromancer':
            return self.lord==t.target and not self.p[t.target].prisoner
        if k=='frost':
            return t.site in self.ice
        if k=='tribute':
            return t.site not in self.tribute_free and self.p[t.target].alive
        if k=='seal':
            return self.portals.get(t.site)==t.source
        if k=='souls':
            return bool(self.souls)
        if k=='underworld':
            return t.target not in self.saved_souls
        if k=='egg':
            return not self.epic_done.get('egg') and self.egg_owner in (0,x.id)
        if k=='cleanse':
            return t.site in self.curses
        if k=='convoy':
            return self.antiques[t.target].owner==x.id and t.site not in self.protected
        if k=='bridge':
            return t.site not in self.bridges and self.p[t.target].alive and self.lairs.get(t.site)==t.target
        if k=='evacuate':
            return t.site in self.portals or t.site in self.curses
        return True

    # ---------- Каким путём ----------
    def party_of(self,x):
        return [self.p[i] for i in self.teams[x.id] if self.can_help(self.p[i],x)
                and self.p[i].alive and not self.p[i].prisoner]

    def culprit_of(self,x,t):
        """Кого надо убить, чтобы беда кончилась, если он сейчас здесь."""
        foe=self.p.get({'souls':self.devil.id if self.devil else 0,'frost':self.giant}.get(t.kind,t.target))
        if foe and foe.alive and not foe.prisoner and self.present(foe.id) and foe.id not in self.stone and (
                foe.home==x.home or foe.home in self.s[x.home].links):
            return foe

    def ways_of(self,x,t,team):
        """Какие пути к беде t открыты герою x сейчас и насколько верны.
        Выход: {путь: (шанс 0..1, доводы характера)}. Считается только то, что
        у отряда есть на деле: сила, вещи, чары, ум, ремесло."""
        trouble,out=TROUBLES[t.kind],{}
        brave,loyal,_,anger=x.traits
        power=self.strength(x)+sum(self.strength(z)*.5 for z in team)+self.professional_help(x,t.kind)
        if trouble.force:
            out['force']=.65+.03*(power-trouble.hard),8+3*brave
        foe=self.culprit_of(x,t) if trouble.slay else None
        if foe and not self.ban(x.id,'attack') and x.odd!='mercy':
            own,other=self.strength(x)+sum(self.strength(z) for z in team),self.strength(foe)
            out['slay']=own/(own+other),4+3*brave+2*anger+15*(foe.id in x.enemies)
        if trouble.cures:
            powers=potential([o for z in (x,*team) for o in self.person_gifts(z)])
            if any(all(powers.get(k,0)>=n for k,n in rule.items()) for rule in trouble.cures):
                out['cures']=.9,12+x.intellect
        if trouble.guile and not self.ban(x.id,'lie') and 'voice' not in self.scars.get(x.id,{}):
            wits=x.intellect+x.charm//10+min(4,x.skills[2])
            out['guile']=.5+.05*(wits-trouble.guile),4+2*x.intellect
        if trouble.gift and x.fear!='death':
            # Собой платят преданные; жизнь отдают труднее всего прочего.
            out['gift']=.8,2*loyal+x.values[trouble.duty]//8-(25 if trouble.gift=='life' else 8)
        if trouble.labour:
            # Своих умельцев нет — за работу возьмутся местные мастера.
            best=max((z.career.rank for z in (x,*team,*map(self.p.get,self.targets(x.home)))
                      if z.career.trade in trouble.labour),default=0)
            if best>=30:
                out['labour']=.3+.006*best,10+(9-anger)
        return {k:(max(.1,min(.94,p)),why) for k,(p,why) in out.items() if k not in t.failed}

    def _attempt_epic(self,x,a,t):
        """Одна попытка. Герой выбирает путь, взвешивает риск (courage21.weigh),
        и путь удаётся или нет. Зовёт pursue, когда приготовления окончены."""
        if t.kind=='evacuate':
            return self.lead_out(x,a,t)
        self.hero_prepare(x)
        team=self.party_of(x)
        ways=self.ways_of(x,t,team)
        if not ways:
            return self._epic_result(a,False,'blocked')
        # Верность пути стоит до 60 очков, характер до 45, нрав до 34.
        t.way=self.answer(x,'feat/'+t.kind,{k:round(60*p)+why for k,(p,why) in ways.items()})
        odds=ways[t.way][0]
        plan=self.step_of(a,'epic_way',feat=t.kind,way=t.way,odds=round(odds,2),
                          others=[k for k in ways if k!=t.way],refs={t.action:'decision'})
        if t.way=='slay':
            return self.slay_culprit(x,a,t,plan)
        risk=self.weigh(x,None,t.kind,a.vow,t.target if t.kind=='underworld' else 0,team,TROUBLES[t.kind].hard,odds)
        if not self.log[risk].delta['accept']:
            out=self.record('rethink',x.id,why='retreat',refs={risk:'risk'},method='retreat')
            return self._epic_result(a,False,'withdrawn',proof=out)
        chance=round(100*odds)
        roll=self.saga.randrange(100)
        ordeal=self.step_of(a,'ash_trial',feat=t.kind,way=t.way,roll=roll,chance=chance,success=roll<chance,
                            many=[z.id for z in team],refs={plan:'decision',risk:'risk'})
        self.lesson(x,'feat/'+t.kind,t.way,roll<chance)
        if roll<chance:
            return self.settle_feat(x,a,t,ordeal,risk)
        self.miss_feat(x,a,t,ordeal)

    def slay_culprit(self,x,a,t,plan):
        """Настоящий бой с виновником: у него свои союзники и своя сила."""
        foe=self.culprit_of(x,t)
        g=Goal(x.id,'hunt',foe.id,0,a.vow,x.level,100)
        self.fight(x,foe,g,'hunt',{a.vow:'vow',plan:'decision'})
        if a.end:
            return
        if foe.alive:
            return self.miss_feat(x,a,t,x.death or x.capture if x.prisoner or not x.alive else g.last or plan,hurt=False)
        if t.kind!='necromancer':         # войско мёртвых распадается само, см. die
            return self.settle_feat(x,a,t,foe.death,0)
        self._epic_result(a,True,'battle',proof=foe.death)

    def miss_feat(self,x,a,t,proof,hurt=True):
        """Не вышло. Силой платят увечьем, хитростью — враждой. Упорный пробует
        другой путь на следующий месяц, остальные отступают."""
        t.failed.append(t.way)
        scar=self.maim(x,proof) if hurt and t.way in ('force','cures') else 0
        foe=self.culprit_of(x,t)
        if t.way=='guile' and foe:
            self.wronged[foe.id][x.id]=proof
        if (x.alive and not x.prisoner and len(t.failed)<TRIES and x.traits[0]+x.ambition>=SPIRIT
                and self.ways_of(x,t,self.party_of(x))):
            return
        self._epic_result(a,False,'scar' if scar else 'battle' if t.way=='slay' else 'defeat',proof=scar or proof)

    def settle_feat(self,x,a,t,ordeal,risk):
        """Беда побеждена путём t.way. Что меняется в мире, зависит от беды, а
        чем заплачено — от пути."""
        key=t.kind
        n=self.step_of(a,'epic_oath',feat=key,way=t.way,refs=because((ordeal,'result'),(risk,'risk')),place=t.site)
        lost=self.pay_feat(x,a,t,n) if t.way=='gift' else ''
        self.log[n].delta['lost']=lost
        count=0
        if key=='necromancer':
            # Мёртвых отпустили на покой, а хозяин остался жив и бессилен.
            count=len(self.legion)
            for i in list(self.legion):
                self.release_body(i,n,'soul')
            if self.lord:
                self._end_darkness(n)
        elif key=='frost':
            for loc in list(self.ice):
                self.thaw(loc,n)
                self.lights[loc]=self.t+12
                count+=1
        elif key=='tribute':
            self.tribute_free.add(t.site)
            for i in list(self.captives):
                if self.p[i].prisoner==self.wyrm and self.p[i].home==t.site:
                    freed=self.record('free',i,self.wyrm,why='tribute',refs={n:'cause',self.p[i].capture:'cell'},free=i)
                    self.release(self.p[i],freed)
                    count+=1
        elif key=='seal':
            self.portals.pop(t.site)
            self.demon_horde.pop(t.site,None)
            if t.way=='gift':
                if self.debt_guard(x,n):
                    return self._epic_result(a,True,'debt',proof=n)
                m=self.step_of(a,'sealed_inside',dead=x.id,place=t.site)
                self.die(x,m)
                return self._epic_result(a,True,'life',proof=m)
        elif key=='souls':
            self.breach=0
            for i,j in list(self.souls.items()):
                self.saved_souls[i]=self.step_of(a,'soul_return',i,refs={j:'origin'},feat=key)
                self.souls.pop(i)
                count+=1
        elif key=='underworld':
            i=t.target
            m=self.step_of(a,'soul_return',i,refs={t.source:'dead'},feat=key)
            self.saved_souls[i]=self.ashes[x.id]=m
            self.release_body(i,m,'soul')
            self.souls.pop(i,None)
            self.legion.pop(i,None)
            self.fallen.pop(i,None)
        elif key=='undying':
            self.undying[x.id]=n
        elif key=='egg':
            self.egg_owner=0
            self.hatchling=x.id
            self.egg_event=self.step_of(a,'egg_hatch',refs={self.egg_event:'origin'},power=8)
        elif key=='cleanse':
            region={t.site,*self.s[t.site].links}
            for loc in region:
                self.curses.pop(loc,None)
            for i,j in list(self.hexes.items()):
                if self.p[i].home in region and self.p[i].alive:
                    if not self.cleanse_region(i,j):
                        continue
                    self.hexes.pop(i)
                    self._mark(self.p[i],'cleanse',x.id,j,paid=0,refs={n:'feat'})
                    count+=1
        elif key=='bridge':
            if t.way!='slay':
                self.bridges[t.site]=self.step_of(a,'bridge_open',way=t.way,place=t.site)
        elif key=='convoy':
            relic=self.antiques[t.target]
            priest=next((i for i in self.targets(t.site) if i!=x.id and self.t-self.p[i].born>=64),None)
            if not priest:
                return self._epic_result(a,False,'late')
            relic.last=self.step_of(a,'procession',priest,refs={relic.last:'antique'},artifact=relic.name)
            relic.owner=priest
            relic.place=t.site
            self.protected[t.site]=relic.last
        self._epic_result(a,True,'victory',count=count,proof=n)

    def pay_feat(self,x,a,t,n):
        """Герой отдаёт своё. Жизнь забирает сам исход (sealed_inside), здесь —
        утрата или проклятие. Выход: что именно отдал, словом для рассказа."""
        gift=TROUBLES[t.kind].gift
        if gift=='hex':
            self.hex_person(x,n)
            return 'hex' if x.id in self.hexes else ''
        if gift=='loss':
            key=self.price34(x,a,False)
            self.maim(x,n,key)
            return key if key in self.scars.get(x.id,{}) else ''
        return gift

    def lead_out(self,x,a,t):
        """Подвиг evacuate: герой уводит до шести простых жителей в соседний край
        и держит дорогу, пока они идут. Итог подводит pursue, когда все дошли."""
        dest=next((s for s in self.s[t.site].links if s not in self.curses and s not in self.portals),None)
        if dest is None:
            return self._epic_result(a,False,'blocked')
        for i in list(self.targets(x.home)):
            z=self.p[i]
            # Потрясение открыло человеку путь к клятве, но пока у него
            # нет своего дела, ему по-прежнему может понадобиться эвакуация.
            if ((z.beast) or not (z.simple or i in self.awakened_by) or i in self.captain or i in self.current or self.ruler(i)
                   or self.t-z.born<60 or self.guarding(z)):
                continue
            if self.depart(z,dest,'return',refs={t.action:'rescue'}):
                t.companions.append(i)
            if len(t.companions)>=6:
                break
        if t.companions:
            escort=self.step_of(a,'refugees',many=t.companions,place=dest)
            days=max(self.trips[i].pending-self.day for i in t.companions)
            price=min(x.money,days*self.d.LOAF)
            x.spend(price)
            a.spent+=price
            self.step_of(a,'hold_pass',refs={escort:'rescue'},days=days,paid=price,place=x.home)
            x.blocked=max(x.blocked,self.t+1)
            return
        return self._epic_result(a,False,'blocked')

    def _epic_result(self,a,won,reason,count=0,proof=0):
        t=self.epic_tasks[a.vow]
        b=t.target if t.kind!='convoy' else 0
        n=self.step_of(a,'epic_win' if won else 'epic_fail',b,feat=t.kind,way=t.way,place=t.site,count=count,
                       cost=a.spent,reason=reason,refs=because((proof,'result'),(t.source,'origin')))
        if won:
            self.epic_done[t.kind]=n
        self.close(a,'done' if won else 'lost',n)

    def close(self,a,status,proof=0):
        if a.key=='epic' and self.egg_owner==a.owner:
            self.egg_owner=0
            self.nest=self.p[a.owner].home
        return super().close(a,status,proof)

    def follow(self,a):
        super().follow(a)
        if a.key=='epic':
            t=self.epic_tasks[a.vow]
            tail=self.log[a.after]
            tail.delta.update(feat=t.kind,place=t.site,ice=len(self.ice),army=len(self.legion),
                rift=t.site in self.portals,souls=len(self.souls),cursed=t.site in self.curses,
                bridge=t.site in self.bridges,protected=t.site in self.protected,egg=self.hatchling==a.owner,
                refugees=sum(self.p[i].alive and self.p[i].home!=t.site for i in t.companions),
                exempt=t.site in self.tribute_free)


from ..telling.epic_words import epic_line, epic_intro, epic_outcome, epic_after, audit_epics
