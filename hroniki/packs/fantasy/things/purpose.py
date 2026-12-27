"""An actor needs evidence, access, a reason and a feasible way of getting the source."""
from ..creatures.kinds import has
from collections import defaultdict
from engine.model import because
from engine.runtime import YEAR, SEASON
from .properties import WANTS, SELF, DRAW, HARM, P


class Purpose:
    def __init__(self,*a,**kw):
        self.wanted={}
        self.distress=[]    # номер беды, пока вызывающий код ещё назначает food/hurt
        self.asked40=set()
        self.watched=set()
        self.defended=set()
        super().__init__(*a,**kw)

    def want40(self,x,goal,target,origin,thing=None):
        if (not x or not self.adult(x) or x.id==target or x.id in self.stone or
            target and (target not in self.p or not self.p[target].alive)):
            return
        if thing:
            self.knows[x.id][thing.origin]=origin
        weight=x.values[dict(revenge='justice',love='family',glory='fame',
                         greed='wealth',envy='wealth',fear='freedom',need='freedom',debt='justice')[goal]]
        if goal=='need':
            # Собственное здоровье и хлеб важнее прихоти (ценности 0..100).
            weight+=100
        elif goal in ('debt','love'):
            weight+=4*x.traits[1]  # как вклад храбрости ниже, шкала нрава 0..9
        if goal=='fear':
            weight+=4*(9-x.traits[0])
        if goal=='revenge':
            weight+=4*x.traits[3]
        old=self.wanted.get(x.id)
        if not old or weight>=old[0] or thing and thing.kind=='price':
            self.wanted[x.id]=weight,goal,target,origin,thing.origin if thing else 0

    def help_at_hand(self,y,n,need):
        """Свидетели одной конкретной беды. Зовут flush и prevent_plague.
        Не раздаём повод всему селу и не ждём год у пустого прилавка:
        нужна вещь на виду. Желающие помогают только при личной встрече.
        Услуга в долг имеет отдельное доказательство в decide41."""
        if not y.alive or y.beast or not self.local(y,y.home) or y.id in self.stone:
            return
        from .means import USES
        keys={k for k,_ in USES[need]}-self.without40
        holders=[self.p[i] for i in self.targets(y.home) if self.held.get(i)
                 and any(keys.intersection(t.props) and self.shown(t) and t.ready<=self.day
                         and self.usable(t) for t in self.held[i].values())]
        if not holders:
            return
        close=set(self.kin(y)) | set(y.friends)
        candidates=[]
        for i in self.targets(y.home):
            x=self.p[i]
            if (not self.adult(x) or i in self.stone or i in y.enemies or y.id in x.enemies
                    or (i,y.id) in self.forgotten or self.active40(i,'sleep') or x.blocked>self.t):
                continue
            if x is y:
                goal,drive='need',x.values['freedom']
            elif self.debt34(i,y.id):
                goal,drive='debt',x.values['justice']+4*x.traits[1]
            elif i in close and x.values['family']+4*x.traits[1]>x.values['wealth']:
                goal,drive='love',x.values['family']+4*x.traits[1]
            else:
                continue
            candidates.append((drive,i,goal))
        # Каждый имеет одну попытку при встрече, а при успехе нужда исчезает.
        for drive,i,goal in sorted(candidates,reverse=True):
            x=self.p[i]
            target=0 if i==y.id else y.id
            choice=self.choose41(x,goal,target,n,0)
            if choice and choice['plan']=='mend':
                if need=='food' and goal=='love' and not x.food and not self.ban(i,'money'):
                    # Не платить за реликвию дороже сезонного запаса и
                    # не рисковать кражей, когда хватает на обычную еду.
                    # Собственной скатертью и подарком можно помочь сразу.
                    t=choice['t']
                    access=self.deal(x,self.p[t.owner],t,choice['plan'],choice['way'])
                    price=self.price(y,'buy')
                    if (self.budget(x)>=price and (access=='steal' or
                            access=='sell' and price<self.d.JOB_PAY*(1+len(t.props)))):
                        self.buy_for(x,y,n,price)
                        return True
                if self.follow_plan(x,goal,target,n,drive,choice):
                    return True

    def distress_calls(self):
        """Симуляция сначала пишет запись, а потом назначает голод и раны.
        Поэтому в конце шага повторно проверяем, кого ещё надо спасать."""
        calls,self.distress=self.distress,[]
        for n in calls:
            e=self.log[n]
            if e.kind=='hunger':
                for i in e.affected:
                    y=self.p[i]
                    # budget уже ВЫЧЕЛ хлеб на себя. Для покупки себе
                    # сравниваем кошелёк с ценой, как в hunger_check.
                    if y.food==n and y.money<self.price(y,'buy') and not self.means(y,'food'):
                        self.help_at_hand(y,n,'food')
            elif e.kind in ('wound','place_harm'):
                y=self.p[e.a]
                if y.hurt==n:
                    self.help_at_hand(y,n,'wound')
            elif e.kind=='peril':
                # Для славы нужна публичная опасность и охота рискнуть.
                # Зритель ищет уязвимость самого нападающего, а не соседа.
                foe=self.p[e.a]
                if not foe.alive or not foe.beast or not self.local(foe,e.loc):
                    continue
                for x in self.adults42(e.loc):
                    if x.id==e.b or x.id in self.wanted or not self.saw_deed(x,e,foe.id):
                        continue
                    if foe.id in x.enemies and x.traits[3]>x.traits[1]:
                        self.want40(x,'revenge',foe.id,n)
                    elif (x.values['fame']>=75 and x.traits[0]>=6 and x.values['fame']>x.values['freedom']
                          and (self.held.get(x.id) or self.knows.get(x.id))):
                        self.want40(x,'glory',foe.id,n)

    def prevent_plague(self,x,plague):
        # Болезнь в base.world решается сразу, ещё до следующего месяца.
        # Сначала штатная защита, затем видимая вещь, пока не наступила смерть.
        return super().prevent_plague(x,plague) or self.help_at_hand(x,plague,'plague')

    def notice(self,x,t,n):
        e=self.log[n]
        if t.hidden or t.kind=='price' and x.beast or self.active40(x.id,'veil'):
            return
        stamp=(x.id,t.origin,self.day//SEASON)
        if t.kind in ('beast','body','hex','graft','purse','gear') and e.kind!='property_effect':
            return
        if stamp in self.watched:
            return
        known=[]
        for j in self.targets(x.home):
            if j==x.id or j in self.stone or (j,t.origin) in self.asked40:
                continue
            y=self.p[j]
            if not self.adult(y) or not self.saw_deed(y,e,x.id):
                continue
            if j in self.wanted:
                self.knows[j][t.origin]=n
            if e.kind!='property_effect':
                continue
            if e.why in HARM or e.delta.get('crop_lost',0):
                # При чужом приступе виден пострадавший. Если вещь пока
                # навредила только своему хозяину, это не нападение на
                # свидетеля. Последствия для всего села разбирает uneasy43.
                shared=e.why=='rot' or e.delta.get('crop_lost',0)
                if not shared and e.b not in (j,*self.kin(y),*y.friends):
                    continue
                if e.b!=x.id and y.traits[3]>y.traits[0] and (e.b==j or x.id in y.enemies):
                    reason='revenge'
                    drive=y.values['justice']+4*y.traits[3]
                else:
                    reason='fear'
                    drive=y.values['freedom']+4*(9-y.traits[0])
            elif ('gold' in t.props and self.weak(y,'gold') and not self.means(y,'income')
                    and t.kind in ('item','wonder')):
                # Известный источник заработка нужен и тому, кто уже
                # богаче хозяина. Жадность здесь та же, что в effects.weak.
                reason='greed'
                drive=y.values['wealth']+4*y.traits[2]
            elif (x.money-y.money>=self.d.JOB_PAY and x.id not in y.friends
                    and x.id not in self.kin(y) and y.traits[2]>y.traits[1]
                    and t.kind in ('item','wonder','gear')):
                # Одной монеты разницы недостаточно. Видна хотя бы
                # смена заработка, чужое добро ценнее верности.
                reason='envy'
                drive=y.values['wealth']+4*y.traits[2]
            else:
                continue
            if drive>90 and (j,t.origin) not in self.asked40:
                known.append((drive,j,reason))
        if known:
            self.watched.add(stamp)
            drive,j,reason=max(known)
            m=self.record('observe_property',j,x.id,why=reason,refs={n:'evidence'},
                          carrier=t.origin,observed=e.why,drive=drive)
            witness=self.p[j]
            self.want40(witness,reason,x.id,m,t)
            if 'voice' not in self.scars.get(j,{}):
                for u in witness.friends:
                    if (u in self.wanted and u!=x.id and self.together(witness,self.p[u])
                            and not self.ban(u,'hear') and (u,j) not in self.forgotten):
                        report=self.record('heard_property',j,u,x.id,why=e.why,
                                   refs={m:'witness'},carrier=t.origin)
                        self.knows[u][t.origin]=report
                        break

    def choose40(self,x,goal,target,origin,wanted):
        known=self.knows[x.id]
        rows=[]
        # При своей вещи достаточно собственного опыта. Чужую необходимо
        # увидеть при передаче или в действии, либо узнать от очевидца.
        for key in dict.fromkeys([*self.held.get(x.id,{}),*known]):
            t=self.things40[key]
            own=t.owner==x.id
            if (t.ready>self.day or not self.usable(t) or (x.id,key) in self.asked40
                    or t.hidden and not own):
                continue
            proof=known.get(key,t.last)
            if not own and wanted and wanted!=key:
                continue
            holder=self.p[t.owner]
            if not own:
                if t.kind in ('hex','beast','body','graft','purse'):
                    continue
                if holder.beast:
                    if not self.devil_access(x,holder,proof):
                        continue
                elif not self.together(x,holder) or self.log[proof].id<t.last:
                    continue
            for k in t.props:
                if k in self.without40:
                    continue
                recover=t.kind=='price' and self.log[key].a in (x.id,target) and goal=='love'
                if k not in WANTS[goal] and not recover:
                    continue
                if k in HARM and goal=='love':
                    continue
                if goal=='fear' and k in DRAW:
                    continue
                z=self.p.get(target)
                if k in HARM|{'sharp','force'} and not recover:
                    if not z or not self.together(x,z):
                        continue
                    if goal!='love' and k in ('force','sharp') and (z.prisoner or self.active40(z.id,'sticky')):
                        continue
                    if goal=='love' and not z.prisoner and not self.active40(z.id,'sticky'):
                        continue
                    if k in ('sleep','poison') and not self.weak(z,k):
                        continue
                score=3*own+6*(wanted==key)+12*recover
                if z:
                    score+=8*int(bool(self.weak(z,k)))
                if k=='heal' and (x.hurt or z and z.hurt):
                    score+=8
                if k=='flight' and z and z.home!=x.home:
                    score+=6
                if k=='veil' and x.enemies:
                    score+=4
                if k in ('gold','lure') and goal in ('greed','envy','glory'):
                    score+=x.traits[2]
                if k in HARM:
                    score+=x.traits[3]
                rows.append((score,key,k,proof))
        if rows:
            _,key,k,proof=max(rows)
            return self.things40[key],k,proof

    def obtain40(self,x,t,goal,n):
        h=self.p[t.owner]
        if h is x:
            return n
        if not h.beast:
            if (x.id in h.friends or x.id in self.kin(h)) and h.values['family']>h.values['wealth']:
                return self.change40(t,h,x,'give',n)
            price=self.d.JOB_PAY*(1+len(t.props))
            if (self.budget(x)>=price and x.id not in h.enemies and h.values['wealth']>=h.values['freedom']
                    and x.traits[1]>=x.traits[2] and not self.ban(x.id,'money')):
                return self.change40(t,h,x,'sell',n,price)
        if (x.traits[2]+x.traits[0]<8 and goal not in ('love','revenge','fear')
                or self.ban(x.id,'stealth') or self.ban(x.id,'rob') or self.ruler(x.id)):
            return 0
        concealed=self.active40(x.id,'veil')
        if not concealed and x.intellect+x.traits[0]<h.traits[1]+h.traits[3]+int(bool(h.beast))*3:
            m=self.record('caught_taking',x.id,h.id,why=goal,refs={n:'attempt'},carrier=t.origin)
            x.blocked=max(x.blocked,self.t+1)
            if not h.beast:
                h.enemies[x.id]=m
            return 0
        return self.change40(t,h,x,'steal',n)

    def resolve40(self,i):
        if i not in self.wanted:
            return
        weight,goal,target,source,preferred=self.wanted[i]
        x=self.p[i]
        z=self.p.get(target)
        if (self.day-self.log[source].day>YEAR or not self.adult(x)
                or z and not z.alive or (i,target) in self.forgotten):
            del self.wanted[i]
            return
        if (not self.local(x,x.home) or i in self.stone or self.active40(i,'sleep')
            or x.blocked>self.t and not preferred):
            return
        result=self.choose40(x,goal,target,source,preferred)
        if not result:
            return
        t,k,proof=result
        del self.wanted[i]
        self.asked40.add((i,t.origin))
        m=self.record('seek_property',i,t.owner,target,why=goal,
            refs=because((source,'motive'),(proof,'evidence'),(t.last,'custody')),
            property=k,carrier=t.origin,witness=proof,reason=source,drive=weight,kind40=t.kind)
        n=self.obtain40(x,t,goal,m)
        if not n or t.owner!=i or not self.usable(t):
            return
        if t.kind=='price' and self.log[t.origin].a in (target,i) and goal=='love':
            self.return40(x,t,n)
            return
        if goal=='fear' and self.log[source].kind=='observe_property' and (k in HARM or k=='cold'):
            if t.kind in ('portion','grain','organ','price','item'):
                self.consume(x,t,'destroy' if x.values['justice']>=x.values['wealth'] and t.kind!='item' else 'hide',n)
                return
        if goal=='envy' and x.traits[2]>x.traits[1] and t.kind in ('item','price','organ','grain'):
            if self.consume(x,t,'hide',n):
                return
        if t.kind in ('grain','organ') and x.values['family']>x.values['freedom'] and self.kin(x):
            if self.consume(x,t,'split',n):
                parts=[u for u in self.held[i].values() if u.kind=='portion' and
                       self.log[u.origin].delta.get('parent')==t.origin]
                friend=next((self.p[j] for j in self.kin(x) if self.adult(self.p[j]) and
                            self.together(x,self.p[j]) and j not in x.enemies),None)
                if friend:
                    self.change40(parts[0],x,friend,'give',parts[0].origin)
                t=parts[-1]
                n=t.origin
        if t.kind=='organ' and i not in self.grafts:
            o=self._fresh[t.number]
            for j in self.targets(x.home):
                healer=self.p[j]
                if j!=i and self._surgeon(healer) and self.can_work(healer):
                    if graft:=self._graft(o,healer):
                        self.log[graft].refs.setdefault(m,'purpose')
                        return
                    break
        if t.kind in ('portion','grain') and k in SELF and not HARM.intersection(t.props):
            self.consume(x,t,'eat',n)
            return
        target_person=x
        if k in HARM or k in ('force','sharp') or goal=='love' and k in ('heal','nourish','warm','ward','truth'):
            if z and self.together(x,z):
                target_person=z
            elif k in HARM:
                return
        how=('wear' if t.kind in ('item','price') and k in SELF else
             'direct' if target_person is not x else 'display' if k in DRAW else 'use')
        # Время, занятое самим применением, и истощение конкретного источника.
        t.ready=self.day+SEASON
        x.blocked=max(self.t,x.blocked)+1
        use=self.record('property_use',i,target_person.id,why=how,refs=because((m,'purpose'),(n,'access')),
                        carrier=t.origin,property=k,kind40=t.kind,until=t.ready,blocked=x.blocked)
        effect=self.apply(x,target_person,k,use,how,t)
        if not effect:
            self.record('spent_effort',i,target_person.id,why=k,refs={use:'attempt'},blocked=x.blocked)
        elif target_person is not x and not target_person.beast and goal=='love':
            self.feel(target_person.id,i,'gratitude',45,effect)
        if t.kind in ('portion','grain'):
            self.spend40(t,use)

    def return40(self,x,t,n):
        y=self.p[self.log[t.origin].a]
        if y is not x and not self.together(x,y):
            if y.alive and not self.guarding(x) and not x.service and not self.ruler(x.id):
                self.depart(x,y.home,'return_price',y.id,refs={n:'recovery'})
            return
        if t.key in ('child_years','lineage','craft','estrangement') or not self.usable(t):
            return
        if y is not x:
            n=self.change40(t,x,y,'give',n)
            if not n:
                return
        p=self.record('reclaim',y.id,x.id,why=t.key,refs={n:'access',t.origin:'loss'},
                      carrier=t.origin)
        self.spend40(t,p)
        del self.scars[y.id][t.key]
        if t.key=='memory':
            j=self.log[t.origin].delta.get('person')
            if j:
                self.recognize(y,j,p,'restore')
        self.wakeup(y)

    def resist(self,x,y,source):
        # Случайная встреча с угрозой. Воспользоваться можно только тем,
        # что уже здесь. Нет порога профессии или особой пары видов.
        if (not source or (x.id,y.id,source) in self.defended or x.beast or not self.adult(x) or x.id in self.stone
                or self.active40(x.id,'sleep') or x.blocked>self.t or x.id in self.trips and self.trips[x.id].mode=='flight'
                or self.active40(y.id,'sleep') or self.active40(y.id,'fear')):
            return False
        for t in self.held.get(x.id,{}).values():
            if t.hidden or self.day<t.ready or not self.usable(t) or t.kind=='purse' and not x.money:
                continue
            for k in t.props:
                if k in self.without40 or k not in ('sleep','light','noise','mirror','sticky','gold','lure') or not self.weak(y,k):
                    continue
                self.defended.add((x.id,y.id,source))
                m=self.record('seek_property',x.id,x.id,y.id,why='fear',
                    refs=because((source,'motive'),(t.last,'custody')),witness=t.last,reason=source,
                    property=k,carrier=t.origin,kind40=t.kind,drive=x.values['freedom'])
                t.ready=self.day+SEASON
                x.blocked=max(self.t,x.blocked)+1
                n=self.record('property_use',x.id,y.id,why='defend',refs={m:'purpose'},
                              carrier=t.origin,property=k,kind40=t.kind,until=t.ready,blocked=x.blocked)
                effect=self.apply(x,y,k,n,'defend',t)
                if effect and self.log[effect].kind=='property_effect':
                    return bool(self.active40(y.id,'sleep') or self.active40(y.id,'fear')
                                or self.active40(y.id,'lure') or self.active40(y.id,'sticky'))
                return False
        return False

    def ambush(self,beast,x,activity,source):
        if self.resist(x,beast,source):
            return
        return super().ambush(beast,x,activity,source)

    def land(self,trip,reason=''):
        if trip.action=='return_price' and not reason:
            x=self.p[trip.actor]
            y=self.p[trip.target]
            if y.alive and x.home==y.home and self.local(y,x.home):
                self.trips.pop(x.id,None)
                n=self.record('arrive',x.id,y.id,why='return_price',refs={trip.last:'road'},
                              journey=trip.start,dest=x.home,days=self.day-self.log[trip.start].day,reason='')
                for t in list(self.held.get(x.id,{}).values()):
                    if t.kind=='price' and self.log[t.origin].a==y.id:
                        self.return40(x,t,n)
                if x.home!=trip.origin:
                    self.depart(x,trip.origin,'return',refs={n:'visit'})
                return
        super().land(trip,reason)

    def genie_client(self,x,genie):
        return has(genie,'bargains') and super().genie_client(x,genie)

    def negotiate(self,x,want):
        if has(x,'bargains'):
            return super().negotiate(x,want)

    def hire(self,x,y,memory,nature):
        if has(x,'bargains'):
            return super().hire(x,y,memory,nature)
        return False

    def honour(self,x):
        for k in ('sleep','fear','lure'):
            if self.active40(x.id,k):
                return True
        if x.id in self.dangers and self.local(x,x.home):
            n=self.dangers[x.id].last
            danger=self.log[n] if n else None
            if (danger and danger.kind=='peril' and danger.loc==x.home and
                    self.day-danger.day<=YEAR and danger.why not in ('light','gift')):
                for i in self.targets(x.home):
                    if self.held.get(i) and self.resist(self.p[i],x,n):
                        return True
        return super().honour(x)
