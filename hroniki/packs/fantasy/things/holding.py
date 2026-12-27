"""One custodian. Native items and organs keep their existing identity."""
from collections import defaultdict
from dataclasses import dataclass
from engine.runtime import YEAR, SEASON
from engine.model import because
from .properties import AURA, PRICE, FLESH, ENDOW, NATIVE, HARM, OTHER


@dataclass
class Thing:
    origin: int
    owner: int
    kind: str
    key: str
    props: tuple
    last: int
    number: int=0
    hidden: bool=False
    spent: int=0
    ready: int=0
    expires: int=0


class Matter:
    def __init__(self,*a,**kw):
        self.things40={}
        self.held=defaultdict(dict)
        self.goods40={}
        self.contacts=[]
        self.knows=defaultdict(dict)
        self.emissions=[]
        self.fees={}
        self.uses=defaultdict(set)
        super().__init__(*a,**kw)
        for key,owner in tuple(self.items.items()):
            if key in AURA and key not in self.goods40:
                m=self.record('held',owner,why=key,item=key)
                self.goods40[key]=self.register(self.p[owner],m,'item',key,self.aura(key))

    def aura(self,key):
        """Свойства стартовой реликвии. В Мире 43 они разные в каждом мире
        (things43.aura), в прежних берутся из таблицы."""
        return AURA[key]

    def register(self,x,n,kind,key,props,number=0,expires=0):
        if n in self.things40:
            return self.things40[n]
        thing=Thing(n,x.id,kind,key,tuple(props),n,number,expires=expires)
        self.things40[n]=thing
        self.held[x.id][n]=thing
        self.contacts.append((thing,n))
        return thing

    def usable(self,t):
        if t.spent or (t.expires and self.day>=t.expires):
            return False
        if t.kind=='purse':
            return self.p[t.owner].money>0
        if t.kind=='gear':
            gear=self.p[t.owner].equipment.get('weapon')
            return gear and gear.source==t.origin and not gear.lot
        if t.kind=='organ':
            o=self._fresh.get(t.number)
            return o is not None and o.owner==t.owner and not o.used
        if t.kind=='item':
            return self.items.get(t.key)==t.owner
        if t.kind=='hex':
            return self.hexes.get(t.owner)==t.origin
        if t.kind=='body':
            return t.number in self.risen and self.risen[t.number].owner==t.owner
        if t.kind=='price':
            return self.scars.get(self.log[t.origin].a,{}).get(t.key)==t.origin
        return self.p[t.owner].alive

    def give(self,item,x,n):
        super().give(item,x,n)
        if not n or item not in AURA:
            return
        if item not in self.goods40:
            self.goods40[item]=self.register(x,n,'item',item,self.aura(item))
        else:
            self.handoff(self.goods40[item],x,n)

    def handoff(self,t,z,n):
        old=t.owner
        self.held[old].pop(t.origin,None)
        self.detach40(t)
        t.owner=z.id
        t.hidden=False
        t.last=n
        self.held[z.id][t.origin]=t
        self.contacts.append((t,n))

    def detach40(self,t):
        old=t.owner
        for k in t.props:
            m=self.active40(old,k)
            if m and self.log[m].delta.get('carrier')==t.origin and k in ('flight','mirror','veil','ward'):
                self.status40.pop((old,k),None)

    def move(self,x,loc,n):
        previous=x.home
        super().move(x,loc,n)
        if previous!=loc:
            for t in self.held.get(x.id,{}).values():
                if (t.kind in ('item','price','grain','portion','organ','wonder')
                        and any(k in ('cold','warm','light','noise','blood') for k in t.props)):
                    self.contacts.append((t,n))

    def die(self,y,n,killer=None):
        super().die(y,n,killer)
        for t in list(self.held.get(y.id,{}).values()):
            if t.kind not in ('price','portion','grain') or t.spent or t.expires and self.day>=t.expires:
                continue
            heir=next((self.p[j] for j in self.kin(y) if j!=y.id and self.adult(self.p[j])
                       and self.local(self.p[j],self.log[n].loc)),None)
            if heir:
                self.change40(t,y,heir,'inherit',n)
            else:
                self.spend40(t,n)

    def spend40(self,t,n):
        if t.spent:
            raise ValueError('Spent twice',t.origin)
        self.detach40(t)
        t.spent=n
        self.held[t.owner].pop(t.origin,None)
        if t.kind=='organ' and (o:=self._fresh.get(t.number)):
            self._discard(o,'use')
            self.log[o.used].refs.setdefault(n,'use')
        if t.kind=='gear':
            self.p[t.owner].equipment['weapon']=None
        if t.kind=='item':
            self.p[t.owner].goods.pop(t.key,None)
            self.items.pop(t.key,None)
            self.goods40.pop(t.key,None)

    def change40(self,t,old,new,method,cause,amount=0):
        if old.id!=t.owner or old is new or t.spent or not new.alive or new.beast:
            return 0
        if old is self.devil and old.alive and not self.devil_access(new,old,cause):
            return 0
        if method!='inherit' and (not self.usable(t) or
            not self.together(old,new) and not self.devil_access(new,old,cause)):
            return 0
        if t.kind not in ('item','price','portion','grain','organ','gear','wonder'):
            return 0
        if t.kind=='gear' and new.equipment.get('weapon'):
            return 0
        if method=='sell' and (amount<=0 or self.budget(new)<amount or old.beast
                              or self.ban(new.id,'money') or self.ban(old.id,'money')):
            return 0
        if old.beast and method not in ('steal','inherit'):
            return 0
        a,b=(new,old) if method=='steal' else (old,new)
        m=self.record('item_change',a.id,b.id,why=method,loc=new.home,
                      refs=because((t.last,'custody'),(cause,'motive')),
                      carrier=t.origin,kind40=t.kind,key=t.key,previous=old.id,owner=new.id,paid=amount)
        if method=='sell':
            self._move_cash(new,old,m,amount)
        if method=='steal' and not self.active40(a.id,'veil') and not old.beast:
            old.enemies[new.id]=m
            self.feel(old.id,new.id,'hatred',60,m)
            self.want40(old,'revenge',new.id,m)
        if t.kind=='item':
            self.give(t.key,new,m)
        else:
            if t.kind=='gear':
                new.equipment['weapon']=old.equipment['weapon']
                old.equipment['weapon']=None
            if t.kind=='organ':
                o=self._fresh[t.number]
                o.last=self._organ_event(o,'organ_pass',old.id,new.id,why='custody',
                                          refs={m:'custody'},paid=amount)
                o.owner=new.id
            self.handoff(t,new,m)
        return m

    def consume(self,x,t,how,cause):
        if t.owner!=x.id or not self.usable(t):
            return 0
        if how=='hide':
            if t.hidden or t.kind in ('hex','body','graft'):
                return 0
            t.hidden=True
        elif how=='split':
            if t.kind not in ('organ','grain'):
                return 0
        elif how=='eat':
            if t.kind not in ('portion','grain','organ'):
                return 0
        elif how=='destroy':
            if t.kind not in ('portion','grain','organ','price','item','wonder'):
                return 0
        else:
            return 0
        n=self.record('item_use',x.id,why=how,refs=because((t.last,'custody'),(cause,'motive')),
                      carrier=t.origin,kind40=t.kind,key=t.key)
        previous=t.last
        t.last=n
        if how=='hide':
            # Спрятали от чужих глаз. Уже назначенный контакт с новым
            # владельцем остаётся в очереди с актуальной записью владения.
            for idx,(pending,event) in enumerate(self.contacts):
                if pending is t and event==previous:
                    self.contacts[idx]=(t,n)
                    break
        else:
            self.spend40(t,n)
        if how=='split':
            for part in (1,2):
                m=self.record('portion',x.id,why=t.key,refs={n:'division'},parent=t.origin,part=part)
                self.register(x,m,'portion',t.key,t.props,expires=t.expires or self.day+SEASON)
        elif how=='eat':
            for k in t.props:
                self.apply(x,x,k,n,'eat',t)
        return n

    def devil_access(self,x,old,proof):
        if old is not self.devil or not old.alive:
            return False
        e=self.log[proof]
        if e.kind=='seek_property':
            e=self.log[e.delta['witness']]
        return (e.kind in ('pact','refuse_pact','pact_due','offer_price')
                and x.id in (e.a,e.b) and old.id in (e.a,e.b)
                and self.day==e.day)

    record_kinds={'hunger','place_harm','wound','hex','maim','bind_body','organ_taken','organ_sale','organ_pass','organ_graft',
                  'awaken','magic_work','magic_shift','magic_forge','magic_rescue','pact','refuse_pact',
                  'pact_due','divide_gold','devil_gold','peril','vow','rival','courtship','spellbound','form_change'}

    def after_record(self,e):
        k,n,i=e.kind,e.id,e.a
        if k in ('hunger','place_harm','wound','peril'):
            self.distress.append(n)
        x=self.p.get(i)
        if not x:
            return
        if k in ('divide_gold','devil_gold'):
            self.register(x,n,'purse',k,OTHER[k],expires=self.day+SEASON)
        elif k=='hex':
            key=e.delta['trouble']
            if key in ENDOW:
                self.register(x,n,'hex',key,ENDOW[key])
        elif k=='maim' and self.devil:
            key=e.delta['loss']
            if key in PRICE and (e.delta.get('origin_type')=='pact' or
                    any(self.log[r].kind=='organ_graft' and self.log[r].b==self.devil.id for r in e.refs)):
                t=self.register(self.devil,n,'price',key,PRICE[key])
                self.fees[n]=t
        elif k=='organ_taken':
            key=e.delta['species']
            self.register(x,n,'organ',key,FLESH[key],e.delta['organ'],self.day+YEAR)
        elif k in ('organ_sale','organ_pass'):
            if e.why!='custody':
                t=self.things40.get(self.organs[e.delta['organ']].origin)
                if t:
                    self.handoff(t,self.p[e.b],n)
        elif k=='organ_graft' and e.delta['outcome'] in ('partial','gift'):
            key=e.delta['species']
            self.register(x,n,'graft',key,FLESH[key],e.delta['organ'])
        elif k=='bind_body':
            self.register(x,n,'body','dead',OTHER['dead'],e.b)
        elif k=='form_change':
            x.simple=False
        elif k=='awaken':
            if x.beast in NATIVE:
                self.register(x,n,'beast',x.beast,NATIVE[x.beast])
        elif k=='magic_forge' and e.c:
            self.register(self.p[e.c],n,'gear','sword',OTHER['sword'])
        elif k.startswith('magic_'):
            if e.why=='preserve' and any(u['powers'].get('cold',0) for u in e.delta['team']):
                self.emissions.append((i,n))
        elif k in ('pact','refuse_pact','pact_due'):
            self.encounter40(x,e)
        elif k=='vow':
            goal={'hunt':'glory','avenge':'revenge','save':'love','escape':'fear',
                  'rich':'greed','grain':'greed','family':'love','revolt':'glory'}.get(e.why)
            if goal:
                self.want40(x,goal,e.c if e.why=='save' else e.b,n)
        elif k=='peril' and e.b in self.p and x.beast and e.why in (
                'sleep','stone','bite','ambush','tribute','toll','frost','detour'):
            self.want40(self.p[e.b],'fear',i,n)
        elif k=='rival':
            self.want40(x,'envy',e.b,n)
        elif k in ('courtship','spellbound') and e.delta.get('married'):
            self.want40(x,'love',e.b,n)

    def encounter40(self,x,e):
        # Увидеть чужую плату можно при личной встрече с дьяволом.
        if not self.devil or x is self.devil or not self.adult(x) or not self.devil.alive:
            return
        for t in reversed(self.held.get(self.devil.id,{}).values()):
            if not self.usable(t) or t.hidden or self.log[t.origin].a==x.id:
                continue
            if t.kind!='price':
                continue
            victim=self.log[t.origin].a
            if (victim in self.kin(x) or victim in x.friends) and self.p[victim].alive:
                self.want40(x,'love',victim,e.id,t)
            elif x.traits[2]>=6 and x.values['wealth']>=65:
                self.want40(x,'greed',self.devil.id,e.id,t)
            else:
                continue
            self.resolve40(x.id)
            break

    def contact40(self,t,n):
        moved=self.log[n].kind=='leg'
        if not self.usable(t) or (moved and self.log[n].a!=t.owner) or (not moved and t.last!=n):
            return
        x=self.p[t.owner]
        if not self.local(x,x.home):
            if x.alive and x.id in self.trips:
                self.contacts.append((t,n))
            return
        if moved:
            if self.log[n].loc!=x.home or self.day-self.log[n].day>SEASON:
                return
            here=t.origin,x.home
            if self.climate40.get(here,0)>self.day:
                return
            self.climate40[here]=self.day+SEASON
        self.knows[x.id][t.origin]=n
        for k in t.props:
            if moved and k not in ('cold','warm','light','noise','blood'):
                continue
            # Материал действует сам. Направленные яды и оружие требуют
            # контакта с телом, закрытый сосуд не ранит всех вокруг.
            if k in ('cold','warm','light','noise','gold','blood','lure','flight','ward','mirror','veil',
                     'truth','rot') or (t.kind in ('hex','graft') and k in HARM):
                self.apply(x,x,k,n,'contact',t)
        if not t.hidden and t.kind not in ('price','beast','body','hex','graft','purse','gear'):
            self.notice(x,t,n)

    def apply(self,x,y,k,n,how,t=None):
        m=self.expose(x,y,k,n,how)
        if m:
            e=self.log[m]
            e.delta.update(carrier=t.origin if t else n,material=t.kind if t else 'place')
            if e.kind=='property_effect':
                self.uses[k].add((e.delta['material'],t.key if t else 'ice',e.delta['carrier']))
                if t and not t.hidden and not t.spent:
                    self.notice(x,t,m)
                if e.b!=x.id and k in HARM and e.b in self.p:
                    self.want40(self.p[e.b],'revenge',x.id,m)
        return m

    def life_month(self):
        self.flush()
        super().life_month()
        self.flush()

    def flush(self):
        todo,self.contacts=self.contacts,[]
        for t,n in todo:
            self.contact40(t,n)
        events,self.emissions=self.emissions,[]
        for i,n in events:
            x=self.p[i]
            loc=self.log[n].loc
            if x.alive and self.local(x,loc):
                self.apply(x,x,'cold',n,'storage')
                if self.stores[loc] and not x.beast and x.values['wealth']>x.values['family']:
                    self.stores[loc]-=1
                    m=self.record('portion',i,why='grain',refs={n:'storage'},taken=1)
                    self.register(x,m,'grain','grain',OTHER['grain'],expires=self.day+SEASON)
        self.distress_calls()
        for i in list(self.wanted):
            self.resolve40(i)
