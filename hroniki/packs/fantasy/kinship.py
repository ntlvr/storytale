"""Девятый круг. Брак — решение обеих сторон. Память о чувствах хранит ID."""
from engine.model import because


class Kinship:
    def __init__(self,*args,**kw):
        self.loves={}
        self.suitors={}
        self.draughts={}
        self.pledged={}
        self.pregnant=set()
        self.rejected=set()
        self.unwed={}
        super().__init__(*args,**kw)

    def adult(self,x):
        return not x.beast and x.alive and self.t-x.born>=72

    def unrelated(self,x,y):
        return (x.id!=y.id and y.id not in self.kin(x) and x.id not in self.kin(y)
                and not set(x.parents).intersection(y.parents))

    def court_month(self):
        # Зелье даёт реальный местный алхимик. Первый встречный определяется
        # порядком появления в поселении, без поиска выгодной пары.
        if self.day%180==0:
            for s in self.s.values():
                local=[self.p[i] for i in self.targets(s.id) if self.adult(self.p[i])]
                maker=next((p for p in local if self.d.JOBS[p.job][0]=='алхимик' and p.career.rank>=50 and self.can_work(p)),None)
                if maker and self.fables.random()<.11:
                    clients=[x for x in local if not x.spouse and x.id!=maker.id and x.id not in self.loves
                             and x.id not in self.draughts and x.money>=self.d.JOB_PAY]
                    if clients:
                        x=self.fables.choice(clients)
                        n=self.tale('drink',x.id,maker.id,paid=self.d.JOB_PAY)
                        self._move_cash(x,maker,n,self.d.JOB_PAY)
                        self.draughts[x.id]=n
        for i,n in list(self.draughts.items()):
            x=self.p[i]
            if not x.alive:
                del self.draughts[i]
            elif self.present(i) and not x.prisoner:
                for j in self.targets(x.home):
                    if self.meet(x,self.p[j]):
                        break

    def meet(self,x,y):
        if x.id not in self.draughts or not self.adult(y) or not self.unrelated(x,y):
            return False
        n=self.draughts.pop(x.id)
        self.fall(x,y,'spellbound',n)
        return True

    def fall(self,x,y,kind,source=0):
        previous=self.loves.get(x.id)
        if previous and previous[0]==y.id:
            return previous[1]
        if previous:
            self.suitors.get(previous[0],{}).pop(x.id,None)
        money=(kind=='courtship' and x.traits[2]>=6 and y.money>max(2*x.money,3*self.d.JOB_PAY))
        n=self.tale(kind,x.id,y.id,source=source,married=y.spouse,fortune=y.money,calculation=money)
        self.loves[x.id]=(y.id,n)
        self.feel(x.id,y.id,'love',100 if kind=='spellbound' else 62,n)
        rivals=self.suitors.setdefault(y.id,{})
        for i,old in rivals.items():
            if self.p[i].alive and not self.p[i].spouse and i!=x.id:
                rivalry=self.tale('rival',x.id,i,y.id,source=n,refs={old:'origin'})
                for a,b in ((i,x.id),(x.id,i)):
                    self.feel(a,b,'rivalry',75,rivalry)
                    self.feel(a,b,'hatred',38,rivalry)
                break
        rivals[x.id]=n
        if not x.spouse:
            # Обычное желание завести семью становится намерением быть с конкретным человеком.
            g=next((g for g in x.goals if g.key=='family' and not(g.end or g.cancelled)),None)
            if g and g.b and g.b!=y.id:
                g.cancelled=True
                g=None
            if not g:
                g=self.aim(x,'family',y.id,0,n,70)
            if g:
                g.b=y.id
                g.value=max(g.value,95)
                if x.id not in self.current and (kind=='spellbound' or money or len(rivals)>1 or
                                                x.values['family']>=85):
                    self.consider(x,'family',n,80 if kind=='spellbound' else 40,g)
                self.wakeup(x)
        return n

    def options(self,x,g,near):
        if g.key!='family':
            yield from super().options(x,g,near)
            return
        if not self.adult(x) or x.spouse:
            return
        candidates=[y for y in near if (not g.b or y.id==g.b) and not y.spouse and self.adult(y) and self.present(y.id)
                    and (x.id,y.id) not in self.rejected and (y.id,x.id) not in self.rejected
                    and (y.female!=x.female or self.loves.get(x.id,(0,))[0]==y.id)
                    and self.unrelated(x,y)]
        for y in candidates:
            wealth=min(45,y.money//max(1,self.d.JOB_PAY))*x.traits[2]//9
            score=self.regard(x.id,y.id)+wealth+y.charm//4-self.distance(x,y.home)*5
            if self.loves.get(x.id,(0,))[0]==y.id:
                score+=120
            yield g.value+score,'marry',y.id,g

    def reject(self,x,y,g,n):
        self.rejected.add((x.id,y.id))
        self.suitors.get(y.id,{}).pop(x.id,None)
        if self.loves.get(x.id,(0,))[0]==y.id:
            del self.loves[x.id]
        self.begin(x,g,n)
        g.last=n
        g.cancelled=True
        self.feel(x.id,y.id,'love',-25,n)

    def civil(self,x,y,g,act,b,refs):
        if act!='marry':
            return super().civil(x,y,g,act,b,refs)
        if not self.adult(x) or not self.adult(y) or x.spouse or y.spouse or not self.unrelated(x,y):
            g.cancelled=True
            return
        if self.loves.get(x.id,(0,))[0]!=y.id:
            self.fall(x,y,'courtship',g.start)
        origin=self.loves[x.id][1]
        refs[origin]='origin'
        parent=next((self.p[i] for child,mate in ((x,y),(y,x)) for i in child.parents
                     if self.p[i].alive and self.p[i].home==child.home and self.present(i)
                     and (mate.id in self.p[i].enemies or
                          self.p[i].traits[2]>=7 and self.p[i].money>mate.money*2)),None)
        if parent:
            veto=self.tale('parent_veto',parent.id,x.id,y.id,source=origin)
            refs[veto]='cause'
            if min(x.values['freedom'],y.values['freedom'])<40:
                stop=self.tale('obey',x.id,y.id,parent.id,source=veto)
                return self.reject(x,y,g,stop)
        other,old=self.loves.get(y.id,(0,0))
        if (other and other!=x.id and self.p[other].alive and not self.p[other].spouse
                and self.regard(y.id,other)>self.regard(y.id,x.id)):
            escape=self.tale('runaway',y.id,x.id,other,source=origin,refs={old:'cause'})
            self.reject(x,y,g,escape)
            # Отказ касается оставленного у алтаря. Беглецы могут попробовать снова.
            self.rejected.discard((y.id,other))
            self.rejected.discard((other,y.id))
            self.aim(y,'family',other,0,escape,110)
            self.wakeup(y)
            return
        bargain=self.log[origin].delta['calculation']
        if bargain:
            deal=self.tale('marriage_offer',x.id,y.id,source=origin,fortune=y.money)
            refs[deal]='cause'
        started=len(self.log)
        super().civil(x,y,g,act,b,refs)
        if x.spouse!=y.id:
            if g.cancelled:
                self.rejected.add((x.id,y.id))
                self.suitors.get(y.id,{}).pop(x.id,None)
            return
        wedding=next(e for e in self.log[started:] if e.kind=='marry')
        self.pledged[x.id]=self.pledged[y.id]=wedding.id
        if bargain:
            self.tale('calculated',x.id,y.id,source=wedding.id)
            self.feel(y.id,x.id,'hatred',25,wedding.id)
        if parent:
            self.tale('defy',x.id,y.id,parent.id,source=wedding.id,refs={veto:'cause'})
            self.feel(parent.id,x.id,'hatred',60,wedding.id)
        for i,n in self.suitors.get(y.id,{}).items():
            rival=self.p[i]
            if i!=x.id and rival.alive and not rival.spouse:
                envy=self.tale('jilted',i,x.id,y.id,source=wedding.id,refs={n:'origin'})
                self.feel(i,x.id,'hatred',75,envy)

    def unwed_year(self):
        # Младенец получает двух настоящих родителей и обычное право наследования.
        for i,(j,n) in list(self.loves.items()):
            x,y=self.p[i],self.p[j]
            if not (x.alive and y.alive and x.female!=y.female and x.home==y.home
                    and not x.spouse and not y.spouse and self.present(i) and self.present(j)
                    and not x.prisoner and not y.prisoner and i not in y.enemies
                    and self.day-self.log[n].day>=270 and self.regard(i,j)>0
                    and self.regard(j,i)>=0 and self.log[n].kind!='spellbound'):
                continue
            mother,father=(x,y) if x.female else (y,x)
            if mother.id in self.pregnant or self.t-mother.born>=168 or self.fables.random()>=.19:
                continue
            self.pregnant.add(mother.id)
            child=self.add(mother.home,0,self.fables.random()<.5,(mother.id,father.id))
            self.births+=1
            birth=self.record('born',mother.id,father.id,child.id,why='family',child=child.id,refs={n:'origin'})
            self.unwed[child.id]=self.tale('unwed_heir',child.id,mother.id,father.id,source=birth)

    def pursue(self,a):
        if a.key=='family':
            x,y=self.p[a.owner],self.p[a.goal.b]
            if not x.alive:
                return self.close(a,'dead',x.death)
            if x.spouse==y.id:
                return self.close(a,'done',self.pledged[x.id])
            if y.spouse or x.spouse:
                return self.close(a,'lost',self.pledged.get(y.id) or self.pledged.get(x.id) or a.cause)
            if not y.alive:
                return self.close(a,'gone',y.death)
            if a.goal.cancelled:
                return self.close(a,'cancelled',a.goal.last)
            if self.day-self.log[a.vow].day>720:
                return self.close(a,'quit')
            self.wakeup(x)
        return super().pursue(a)

    def follow(self,a):
        super().follow(a)
        if a.key=='family':
            x,y=self.p[a.owner],self.p[a.goal.b]
            t=self.log[a.after]
            t.delta.update(together=x.alive and y.alive and x.spouse==y.id,
                 partner_alive=y.alive,partner=y.spouse if y.alive else 0,
                 shared=len(set(x.children)&set(y.children)))
            t.refs.update(because((y.death,'dead'),(self.pledged.get(y.id),'family')))
