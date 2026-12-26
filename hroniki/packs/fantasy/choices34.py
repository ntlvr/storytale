"""Последняя правка решений. Используем обычные цели, суд, набор и оценку риска."""
from engine.model import because
from engine.runtime import SEASON
from .people27 import link


class Choices:
    def __init__(self,*args,**kw):
        self.claims34={}
        self.preparing34=set()
        self.objections34={}
        self.cases34={}
        self.blocked34=set()
        super().__init__(*args,**kw)

    def stakes(self,x,act,y,ward,source):
        known=super().stakes(x,act,y,ward,source)
        if known or not y or act!='hunt':return known
        proof=self.personal.get(y.id,{}).get(x.id)
        if (proof and self.log[proof].kind!='peril' and x.traits[3]>=x.traits[1]
                and x.odd!='mercy' and (x.id,y.id) not in self.forgotten):
            return 'revenge'
        return ''

    def fresh_claim(self,x,y,proof,site,epic):
        pair=x.id,y.id
        if (pair in self.preparing34 or not self.local(y,site) or x.blocked>self.t or
                (x.id,y.id) in self.forgotten or x.id in self.stone):
            return False
        cause=self.log[proof]
        # Новый призыв, такой же побор или тот же слух не меняют риск.
        injury=(cause.kind,cause.why,cause.c) if cause.kind in ('peril','exaction') else cause.delta.get('fact',proof)
        team=self.companions(x,y)
        state=(site,injury,x.traits,tuple(z.id for z in team),self.qualified(x),
               int(self.strength(x)+sum(self.strength(z) for z in team)),
               int(self.strength(y)),self.training21[x.id],self.fought[x.id],
               bool(self.thing_for(x,'reflect')),self.budget(x)>=4*self.d.JOB_PAY)
        if self.claims34.get(pair)==state:
            return False
        self.claims34[pair]=state
        return True

    def prepare_claim(self,x,y,claim,n):
        if x.id in self.current or x.traits[3]*5+x.values['justice']<70:
            return
        # Опасность может быть записана в середине уплаты дани.
        # Тогда в кошельке ещё есть деньги, уже обещанные чудовищу.
        self.schedule(1,self.prepare_after_claim,x,y,claim,n)

    def prepare_after_claim(self,x,y,claim,n):
        if (not self.together(x,y) or x.id in self.current or x.id in self.captain
            or self.guarding(x) or self.ban(x.id,'attack') or x.blocked>self.t
            or (x.id,y.id) in self.forgotten or y.id in x.friends
            or y.beast and self.peace(y)):
            return
        pair=x.id,y.id
        self.preparing34.add(pair)
        try:
            g=self.aim(x,'hunt',y.id,0,claim,45+4*x.traits[3])
            if g:
                self.consider(x,'hunt',claim,32,g)
                self.reconsider(x,y,g,'hunt',n)
        finally:
            self.preparing34.discard(pair)

    record_kinds={'exaction','attack','verdict','news','forgive','join','decline'}

    def after_record(self,e):
        if e.kind=='exaction':
            x=self.p[e.a]
            if x.beast or not self.local(x,e.loc):
                return
            # Личный враг или хозяин пострадавшего участка может ответить
            # на побор, который видел сам. Сборщик заочно не обнаруживается.
            for i in self.targets(e.loc):
                y=self.p[i]
                if (i==x.id or not self.adult(y) or not self.together(y,x) or self.ruler(i)
                    or i in self.captain or self.guarding(y) or y.service==x.id
                    or x.id in y.friends or x.id in self.kin(y) or y.blocked>self.t):
                    continue
                hurt=self.personal[x.id].get(i)
                owns=any(self.log[t].loc==e.loc for t in y.plots)
                if not (hurt or owns) or y.values['justice']+5*y.traits[3]<=60+3*y.traits[1]:
                    continue
                self.personal[x.id].setdefault(i,e.id)
                if any(g.b==x.id and g.key in ('avenge','hunt') and not(g.cancelled or g.end) for g in y.goals):
                    continue
                if not self.fresh_claim(y,x,hurt or e.id,e.loc,False) or self.ban(i,'attack'):
                    continue
                n=self.weigh(y,x,'hunt',hurt or e.id)
                yes=self.log[n].delta['accept']
                m=self.record('first_claim',i,x.id,why='accept' if yes else 'decline',
                    refs=because((hurt or e.id,'personal'),(n,'risk'),(e.id if hurt else 0,'notice')))
                if yes:
                    self.aim(y,'hunt',x.id,0,m,45+4*y.traits[3])
                else:
                    self.prepare_claim(y,x,m,n)
            return
        if e.kind in ('join','decline'):
            proof=self.debt34(e.b,e.a)
            if proof and e.delta.get('volunteer') and e.delta.get('bond')=='debt' and e.a not in self.p[e.b].debts:
                e.refs[proof]='obligation'
                if e.kind=='join':
                    self.debts29[e.b].pop(e.a,None)
            return
        if e.kind=='news':
            case=e.delta['fact']
            murder=self.log[case]
            if murder.delta.get('liability')=='murder' and not self.p[murder.a].beast and not self.p[murder.b].beast:
                self.cases34[e.a,case]=e.id
        elif e.kind in ('attack','verdict','forgive') and self.cases34:
            if e.kind=='attack' and e.why!='avenge':
                return
            for key,report in list(self.cases34.items()):
                notice=self.log[report]
                if key[0]!=e.a or notice.b!=e.b:continue
                if e.kind=='attack' and e.c!=notice.c:continue
                if e.kind=='verdict' and link(e,'evidence')!=report and not any(
                        report in self.log[j].refs for j in e.refs):continue
                if e.kind=='forgive':self.obstruction34(e.a,key[1],'forgave',report,e.id)
                self.cases34.pop(key)

    def debt34(self,i,j):
        proof=self.debts29.get(i,{}).get(j,0)
        if not proof or (i,j) in self.forgotten or self.wronged.get(i,{}).get(j,0)>proof:
            return 0
        return proof

    def memory34(self,x,j):
        if not j or (x.id,j) in self.forgotten:return 0,0
        debt=self.debt34(x.id,j)
        injury=max(self.wronged.get(x.id,{}).get(j,0),self.grievances.get(x.id,{}).get(j,0))
        if injury>debt:return injury,-x.traits[3]
        if debt:return debt,x.traits[1]
        return 0,0

    def remembered34(self,x,j,action,proof,before,after,reason=0,**kw):
        return self.record('remembered_choice',x.id,j,why=action,
            refs=because((proof,'obligation'),(reason if reason!=proof else 0,'cause')),
            before=before,after=after,changed_by_past=before!=after,**kw)

    def options(self,x,g,near):
        for score,act,b,goal in super().options(x,g,near):
            yield score,act,b,goal
            if act=='borrow':
                # К должнику можно обратиться на тех же условиях, что
                # к богатейшему соседу. Его согласие проверяется отдельно.
                for z in near:
                    if (z.id!=b and z.money>=6 and x.id not in z.debts and self.adult(z)
                        and self.debt34(z.id,x.id) and x.id not in z.enemies):
                        yield score,act,z.id,goal

    def preferred34(self,x,opts):
        # Выбор адресата. Согласие второй стороны по-прежнему независимо.
        old=max(opts,key=lambda t:t[0])
        if not any(o[1] in ('marry','ask','borrow','avenge','save') for o in opts):return old
        adjusted=[]
        for score,act,b,g in opts:
            proof=0
            if act in ('marry','ask','borrow','avenge','save') and b:
                j=g.c if act=='save' else b
                proof,weight=self.memory34(x,j)
                if act in ('borrow','ask'):
                    owed=self.debt34(j,x.id)
                    if owed:proof,weight=owed,self.p[j].traits[1]
                if proof:
                    score+=weight*(-2 if act=='avenge' else 2)
            adjusted.append(((score,act,b,g),proof))
        best,proof=max(adjusted,key=lambda t:t[0][0])
        orig=(old[1],old[2]) if old[0]>=24 else None
        chosen=(best[1],best[2]) if best[0]>=24 else None
        if orig!=chosen or chosen and proof:
            affected=best
            if not proof:
                affected=old
                proof=next(p for o,p in adjusted if o[1:3]==old[1:3] and o[3] is old[3])
            g=affected[3]
            j=g.c if affected[1]=='save' else affected[2]
            key=x.id,g.start,j,affected[1]
            if proof and self.objections34.get(key)!=(proof,orig,chosen):
                self.objections34[key]=(proof,orig,chosen)
                self.remembered34(x,j,affected[1],proof,orig,chosen,g.start)
        return best

    def mercy_memory(self,x,y,scores,win):
        if 'spare' not in scores:return
        proof,weight=self.memory34(x,y.id)
        if not proof:return
        old=dict(scores)
        if weight>0:
            old['spare']-=6+x.traits[1]//2
        elif weight<0:
            scores['spare']+=weight
        self.remembered34(x,y.id,'spare',proof,max(old,key=old.get),max(scores,key=scores.get),win)

    def wants_court(self,x,y):
        _,weight=self.memory34(x,y.id)
        return bool(x.hero.oath or x.values['justice']+4*x.traits[1]+2*weight>=45+5*x.traits[3])

    def undertake(self,x,y,g,act,b,refs):
        # Подать жалобу можно и без готовности победить в бою.
        if act=='avenge' and g.c and y and not y.beast and self.together(x,y):
            report=x.reports.get(('murder',g.c))
            judge=self.court_officer(x,y)
            if report and self.log[report].b==b and judge and not self.ban(x.id,'trial'):
                proof,weight=self.memory34(x,b)
                justice=x.values['justice']+4*x.traits[1]-45-5*x.traits[3]
                court=self.wants_court(x,y)
                if proof:
                    self.remembered34(x,b,'court',proof,bool(x.hero.oath or justice>=0),bool(court),report)
                if court:
                    return self.trial(x,y,g,self.p[judge],report)
        return super().undertake(x,y,g,act,b,refs)

    def obstruction34(self,i,case,why,report=0,proof=0):
        key=i,case,why
        if key in self.blocked34:return
        self.blocked34.add(key)
        fact=self.log[case]
        self.record('justice_blocked',i,self.log[report].b if report else 0,fact.b,why=why,
            refs=because((case,'fact'),(report,'report'),(proof if proof not in (case,report) else 0,'obstacle')))

    def murder_news(self,y,killer,n):
        super().murder_news(y,killer,n)
        if self.log[n].delta.get('liability')!='murder' or y.beast or killer.beast:return
        for i in self.kin(y):
            if i==killer.id:continue
            z=self.p[i]
            if self.t-z.born<36:
                self.obstruction34(i,n,'child')
            elif not self.clues.get(n) and not z.reports.get(('murder',y.id)):
                self.obstruction34(i,n,'no_witness')

    def life_month(self):
        super().life_month()
        if self.day%SEASON:return
        for (i,case),notice in list(self.cases34.items()):
            e=self.log[notice]
            x,y=self.p[i],self.p[e.b]
            proof=0
            done=True
            if not x.alive:why,proof='bereaved_dead',x.death
            elif not y.alive:why,proof='suspect_dead',y.death
            elif not self.adult(x):why,done='child',False
            elif x.prisoner:why,proof,done='prisoner',x.capture,False
            elif (i,e.c) in self.forgotten:why='forgotten'
            elif x.reports.get(('murder',e.c))!=notice:why='superseded'
            else:
                g=next((g for g in reversed(x.goals) if g.key=='avenge' and g.b==y.id and g.c==e.c),None)
                if not g:why='no_goal'
                elif g.cancelled or g.end:
                    proof=g.last or g.end or g.first
                    why='withdrawn' if proof and self.log[proof].kind=='rethink' else 'goal_closed'
                elif self.day-e.day<SEASON:continue
                elif y.prisoner:why,done='suspect_captive',False
                elif i in self.captain:why,done='in_party',False
                elif x.blocked>self.t:why,done='busy',False
                elif (proof:=self.ban(i,'attack')):why,done='forbidden',False
                elif i in self.trips:continue
                elif x.home==e.delta['place'] and not self.together(x,y):why,done='gone',False
                elif not self.itinerary(x,x.home,e.delta['place'],'foot')[1]:why,done='road',False
                elif i in self.current and self.current[i].goal is not g:
                    why,proof,done='other_goal',self.current[i].vow,False
                elif i not in self.active and not g.first:why,done='not_started',False
                else:continue
            self.obstruction34(i,case,why,notice,proof)
            if done:self.cases34.pop((i,case),None)

    def resolve_limit(self,x,y,act,ward,limit,data):
        # Храбрость влияет на готовность рискнуть, не на силу удара.
        if 'fear' not in self.scars.get(x.id,{}):
            limit+=(5-x.traits[0])*.025
        if y and act in ('hunt','avenge','save','aid','join','duel','revolt'):
            personal=y.id in x.enemies or y.id in self.grievances.get(x.id,{})
            # Раздражительность сказывается и на готовности лезть в
            # чужую драку. Личное столкновение усиливает этот эффект.
            limit+=(5-x.traits[3])*(.05 if personal else .025)
        return super().resolve_limit(x,y,act,ward,limit,data)

    def former_choice(self,x,y,act,ward,team,estimate,strong,change):
        traits=x.traits
        old=list(traits)
        old[change['trait']]=change['before']
        x.traits=tuple(old)
        try:
            strong=self.stakes(x,act,y,ward,0) if act=='hunt' and strong in ('','revenge') else strong
            limit=.64-.027*old[0]+.1*(x.fear=='death')+.045*(x.fear=='cell')
            if y and y.beast and not team and not self.qualified(x):limit+=.1
            if 'fear' in self.scars.get(x.id,{}):limit=.08
            limit=self.resolve_limit(x,y,act,ward,limit,dict(alone31=not team))
            resolve=(old[0]+old[3 if strong=='revenge' else 1])/18
            return estimate>=limit or bool(strong and estimate>=max(.025,limit-.19-.36*resolve)) or (
                strong=='despair' and act=='escape' and x.prisoner and old[0]>=7)
        finally:
            x.traits=traits

    def reward(self,x,y,g,act,n):
        if (act=='save' and x.hero.oath and not y.beast and g.c and self.p[g.c].prisoner==y.id
            and (g.c in self.kin(x) or g.c in x.friends)):
            # У пленника остаётся право на освобождение при обоих решениях.
            spare=self.keep_oath(x,y,n,act)
            freed=super().reward(x,y,g,act,n)
            if not spare and y.alive:self.kill_or_save(x,y,n,act)
            return freed
        return super().reward(x,y,g,act,n)
