"""Effects are shared by natural sources, involuntary contact and intentional use."""
from ..creatures.kinds import has
from engine.runtime import SEASON
from engine.model import because
from .properties import P, WEAK, NATIVE, DRAW, HARM, SPECIES


class Effects40:
    def __init__(self,*a,**kw):
        self.status40={}
        self.affected40=set()
        self.frozen={}
        self.climate40={}
        self.unseen=set()
        self.work_stops=set()
        self.without40=set()
        super().__init__(*a,**kw)

    def active40(self,i,key):
        until,n=self.status40.get((i,key),(0,0))
        return n if self.day<until else 0

    def weather(self,site):
        # Метель только при сочетании существующего обледенения и зимы.
        return self.day//SEASON%4==3 and (site in self.ice or
                self.frozen.get(site,0)>self.day)

    def mode(self,x,action):
        old=super().mode(x,action)
        if old=='flight' or self.active40(x.id,'flight'):
            if self.teams.get(x.id) or self.weather(x.home) or self.active40(x.id,'sticky'):
                return 'foot'
            return 'flight'
        return old

    def path(self,x,dest):
        if x.home!=dest and self.mode(x,'move')=='flight':
            return 1,[self.active40(x.id,'flight') or self.means(x,'flight')]
        if self.weather(x.home) and self.means(x,'flight'):
            days,route=self.itinerary(x,x.home,dest,'foot')
            return (len(route)-1,[]) if route else (99,[])
        return super().path(x,dest)

    def days(self,a,b,mode,day):
        normal=super().days(a,b,mode,day)
        if mode!='flight' and (self.frozen.get(a,0)>day or self.frozen.get(b,0)>day):
            return normal+2
        return normal

    def depart(self,x,dest,act,b=0,g=None,refs=None):
        if self.active40(x.id,'sticky') or self.active40(x.id,'sleep'):
            return False
        if act=='pursuit' and b in self.trips and self.trips[b].mode=='flight' and self.mode(x,act)!='flight':
            return False
        n=self.active40(x.id,'flight')
        if n and self.mode(x,act)=='flight':
            refs={**(refs or {}),n:'lift'}
        ok=super().depart(x,dest,act,b,g,refs)
        if ok and (trip:=self.trips.get(x.id)) and trip.mode=='flight':
            self.status40.pop((x.id,'veil'),None)
            self.veil.pop(x.id,None)
            self.log[trip.start].delta['seen_from']=list(trip.route)
            self.log[trip.start].delta['witnesses']=[j for site in trip.route for j in self.targets(site)
                if j!=x.id and j not in self.stone and 'sight' not in self.scars.get(j,{})]
        return ok

    def passive(self,x,k):
        return k in NATIVE.get(x.beast,()) or self.active40(x.id,k)

    def weak(self,x,k):
        if k in WEAK.get(x.beast,()):
            return True
        traits=SPECIES.get(x.beast,{}).get('props',())
        if k=='sleep':
            return not x.beast or 'can_sleep' in traits
        if k=='light':
            return 'fears_light' in traits
        if k=='noise':
            return 'fears_noise' in traits
        if k=='gold':
            return 'seeks_gold' in traits or 'greedy' in traits or (
                not x.beast and x.values['wealth']>=75 and x.traits[2]>=5)
        if k=='blood':
            return bool(x.beast and ('thirsty' in traits or
                'keen_smell' in traits and self.nature32(x).hunger>0 or has(x,'drinks_scent')))
        if k=='lure':
            return 'courts_beauty' in traits or (not x.beast and x.traits[3]>=5) or (
                x.beast and 'sees' in traits and x.traits[2]>=5)
        if k=='poison':
            return not x.beast or 'alive' in traits
        return False

    def draw40(self,x,k):
        # От соседей идёт тот, кто может воспринять приманку и дойти.
        site=x.home
        for loc in (*self.s[site].links, site):
            pool=[i for i in self.beasts if self.p[i].home==loc]
            if k!='blood':
                pool.extend(self.targets(loc))
            for i in pool:
                y=self.p[i]
                if (y is x or not self.local(y,loc) or i in self.stone or self.guarding(y)
                        or i in self.teams or i in self.captain or self.ruler(i)
                        or not y.beast and (not self.adult(y) or y.service)
                        or y.beast and (i not in self.dangers or self.lairs.get(loc)==i)
                        or self.active40(i,'sleep') or self.active40(i,'sticky')
                        or self.active40(i,'lure') or not self.weak(y,k)):
                    continue
                if site!=loc:
                    days,path=self.itinerary(y,loc,site,self.mode(y,'follow_trace'))
                    if not path or self.provisions(y,days)>self.budget(y):
                        continue
                return y

    def event40(self,x,y,k,source,why,**kw):
        return self.record('property_effect',x.id,y.id,why=k,refs={source:'source'},
                           action=why,until=self.day+SEASON,**kw)

    def expose(self,x,y,k,source,how='contact',*,reflected=False):
        """True changes only. The same checks apply to an involuntary exposure."""
        if k in self.without40 or not x.alive or not y.alive or not source:
            return 0
        loc=x.home
        if y.home!=loc:
            return 0
        if k in DRAW:
            y=y if y is not x and self.weak(y,k) else self.draw40(x,k)
            if not y:
                return 0
        i,j=x.id,y.id
        if k in ('poison','sleep') and not self.weak(y,k):
            return 0
        if k in HARM and not reflected and x is not y:
            if shield:=self.active40(j,'mirror'):
                self.status40.pop((j,'mirror'))
                n=self.record('intercept',j,i,why='mirror',refs={shield:'defence',source:'attempt'},effect=k)
                self.expose(y,x,k,n,'reflect',reflected=True)
                return n
        # Контрсвойство исчерпывается. Противоположные температуры нейтрализуют друг друга.
        for stop in P[k].stops:
            if blocker:=self.active40(j,stop):
                self.status40.pop((j,stop))
                return self.record('intercept',j,i,why=stop,refs={blocker:'defence',source:'attempt'},effect=k)
        if k=='forget':
            if y.beast:
                return 0
            other=i if i!=j else next((u for u in (*y.enemies,*y.friends,*self.kin(y))
                                          if (j,u) not in self.forgotten and self.p[u].alive),0)
            if not other or (j,other) in self.forgotten:
                return 0
        if k=='nourish' and (y.beast or not y.food):
            return 0
        if k=='rot' and (self.frozen.get(loc,0)>self.day or
                          not (self.stores[loc] or self.s[loc].crop)):
            return 0
        if k=='force' and not (y.prisoner or x is not y and y.equipment.get('weapon') and not y.equipment['weapon'].lot or
                               self.active40(j,'sticky') or self.frozen.get(loc,0)>self.day):
            return 0
        if k in ('flight','ward','veil','mirror','sleep','sticky','fear') and self.active40(j,k):
            return 0
        n=self.event40(x,y,k,source,how)
        d=self.log[n].delta
        d['trouble']=k
        def set_state(key):
            self.affected40.add(j)
            self.status40[j,key]=self.day+SEASON,n
            if key in ('sleep','cold','poison'):
                self.work_stops.add(j)
        def clear(key):
            if old:=self.active40(j,key):
                self.log[n].refs.setdefault(old,'overcome')
            self.status40.pop((j,key),None)
        if k in DRAW:
            a=self.current.get(j)
            if a and not a.end:
                self.log[n].refs.setdefault(a.vow,'interrupted')
                d['interrupted']=a.vow
            set_state('lure')
            if y.home!=loc:
                self.depart(y,loc,'follow_trace',i,refs={n:'lure'})
            y.blocked=max(y.blocked,self.t+1)
            if y.beast:
                y.wake=max(y.wake,self.t+1)
            d['destination']=loc
        elif k=='cold':
            set_state('cold')
            self.frozen[loc]=self.day+SEASON
            self.chilled[loc]=n
            site=self.s[loc]
            loss=min(site.crop,1+site.crop//8)
            site.crop-=loss
            d.update(crop_lost=loss,grain=self.stores[loc])
            self.crop_causes[loc].append(n)
        elif k=='warm':
            clear('cold')
            clear('sleep')
            set_state('warm')
            self.frozen.pop(loc,None)
            if loc in self.ice:
                self.thaw(loc,n)
            if loc in self.chilled:
                self.chilled.pop(loc)
            elif self.stores[loc]:
                # Огонь для просушки предотвращает потерю последней меры.
                self.chilled[loc]=n
        elif k in ('light','noise','truth'):
            clear('veil')
            self.veil.pop(j,None)
            if k=='truth':
                set_state('truth')
                for a,b in tuple(self.forgotten):
                    if a==j and (b==i or i==j):
                        self.recognize(y,b,n,'restore')
                        d['remembered']=b
                        break
            elif k=='light':
                self.lights[loc]=max(self.lights.get(loc,0),self.t+1)
                set_state(k)
            else:
                clear('sleep')
                set_state(k)
            if k in ('noise','light'):
                for beast_id in self.dangers:
                    z=self.p[beast_id]
                    if self.local(z,loc) and self.weak(z,k):
                        self.affected40.add(z.id)
                        self.status40[z.id,'fear']=self.day+SEASON,n
                        z.wake=max(z.wake,self.t+1)
                        d.setdefault('repelled',[]).append(z.id)
            if self.weak(y,k):
                set_state('fear')
                y.wake=max(y.wake,self.t+1)
        elif k in ('force','sharp'):
            if k=='sharp':
                set_state('sharp')
            if k=='force':
                set_state('force')
            if y.prisoner:
                d['freed']=j
                self.release(y,n)
            elif self.active40(j,'sticky'):
                clear('sticky')
            elif k=='sharp' and self.active40(j,'ward'):
                clear('ward')
            elif x is not y and y.equipment.get('weapon') and not y.equipment['weapon'].lot:
                d['disarmed']=y.equipment['weapon'].name
                y.equipment['weapon']=None
            elif self.frozen.get(loc,0)>self.day:
                self.frozen.pop(loc,None)
            else:
                set_state('sticky' if k=='force' else 'poison')
                if k=='sharp':
                    y.hurt=n
        elif k=='rot':
            pool=self.stores if self.stores[loc] else None
            if pool is not None:
                pool[loc]-=1
            else:
                self.s[loc].crop-=1
                self.crop_causes[loc].append(n)
            set_state('rot')
            d.update(lost=1,store=pool is not None)
        elif k=='forget':
            d.update(trouble='memory',other=other)
            self.forget_people(y,n,[other],n)
            y.enemies.pop(other,None)
            for g in y.goals:
                if g.key=='avenge' and g.b==other and not (g.end or g.cancelled):
                    g.cancelled=True
        elif k=='nourish':
            # Общий путь для съеденной порции, помощи близкому и села.
            # Сохраняем номер недорода даже при передаче через несколько рук.
            self.log[n].refs.setdefault(y.food,'hunger')
            d['fed']=y.id
            y.food=0
        elif k=='heal':
            d['wound']=y.hurt
            y.hurt=0
            clear('poison')
            clear('sleep')
            set_state('heal')
        elif k=='poison':
            set_state('poison')
            y.hurt=n
        else:
            set_state(k)
            if k=='mirror' and self.weak(y,k):
                set_state('fear')
                y.wake=max(y.wake,self.t+1)
            if k=='ward':
                clear('sticky')
            if k in ('sleep','fear') and y.beast:
                y.wake=max(y.wake,self.t+1)
        return n

    def can_ambush(self,beast):
        return not (self.active40(beast.id,'sleep') or self.active40(beast.id,'fear')) and super().can_ambush(beast)

    def toll32(self,x,z,dest):
        if self.active40(x.id,'sleep') or self.active40(x.id,'fear') or self.active40(z.id,'veil'):
            return 0
        return super().toll32(x,z,dest)

    def can_work(self,x):
        if x.id in self.work_stops:
            if self.active40(x.id,'cold') or self.active40(x.id,'sleep') or self.active40(x.id,'poison'):
                return False
            self.work_stops.discard(x.id)
        return super().can_work(x)

    def ban(self,i,what):
        if i not in self.affected40:
            return super().ban(i,what) if i in self.afflicted else 0
        if what=='lie' and (n:=self.active40(i,'truth')):
            return n
        if what in ('attack','depart','walk') and (n:=self.active40(i,'sleep')):
            return n
        if what=='attack' and (n:=self.active40(i,'fear')):
            return n
        if what in ('depart','walk') and (n:=self.active40(i,'sticky')):
            return n
        return super().ban(i,what) if i in self.afflicted else 0

    def obstacle(self,x,y,g,act,b):
        if act in ('settle','avenge') and (x.id,b) in self.forgotten:
            return 'changed'
        return super().obstacle(x,y,g,act,b)

    def options(self,x,g,near):
        if x.id in self.affected40 and (self.active40(x.id,'sleep') or self.active40(x.id,'lure')):
            return
        for score,act,b,goal in super().options(x,g,near):
            if act in ('settle','avenge') and (x.id,b) in self.forgotten:
                continue
            yield score,act,b,goal

    def fight(self,x,y,g,act,refs):
        if (self.active40(x.id,'fear') or self.active40(x.id,'sleep')
                or act=='avenge' and (x.id,y.id) in self.forgotten):
            return
        if self.active40(y.id,'veil') and not self.lit(y.home):
            return
        return super().fight(x,y,g,act,refs)

    def saw_deed(self,witness,event,actor):
        if event.id in self.unseen:
            return False
        return super().saw_deed(witness,event,actor)

    def murder_news(self,y,killer,n):
        if killer and self.active40(killer.id,'veil') and not self.lit(self.log[n].loc):
            self.unseen.add(n)
            self.record('unseen',killer.id,y.id,why='veil',
                        refs={n:'deed',self.active40(killer.id,'veil'):'cover'})
            return
        return super().murder_news(y,killer,n)

    def trial(self,x,y,g,judge,news):
        if news in self.unseen or getattr(g,'start',0) in self.unseen:
            return
        return super().trial(x,y,g,judge,news)
