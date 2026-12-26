"""Магические органы. Одна добыча, один владелец, один необратимый выбор."""
from dataclasses import dataclass
from engine.model import because
from .guild_reader import coins
from .travel import YEAR


@dataclass(frozen=True)
class Gift:
    name: str             # винительный падеж
    reserve: int          # в единицах оплаты труда
    power: int
    effect: str


GIFTS={
    'hoard':Gift('сердце дракона',75,8,'драконью силу'),
    'troll':Gift('костный мозг тролля',14,0,'заживление ран'),
    'basilisk':Gift('глаз василиска',24,0,'разящий взгляд'),
    'spider':Gift('железу паука',10,0,'защиту от чумы'),
    'firebird':Gift('сердце жар-птицы',42,4,'силу и защиту от чумы'),
}
EVENTS=set('organ_taken organ_sale organ_pass organ_graft organ_price organ_brew organ_lost organ_heal'.split())


@dataclass
class Organ:
    id: int
    kind: str
    donor: int
    owner: int
    origin: int
    last: int
    used: int=0


class AnatomyMixin:
    def __init__(self,seed,**kw):
        self.organs={}
        self.grafts={}
        self._fresh={}
        self._troll_blood=set()
        self._physicians={}
        super().__init__(seed,**kw)

    def _organ_event(self,o,kind,x,y=0,*,why,refs=None,**kw):
        links={o.last:'origin'}
        links.update(refs or {})
        return self.record(kind,x,y,why=why,refs=links,organ=o.id,species=o.kind,**kw)

    def die(self,y,n,killer=None):
        super().die(y,n,killer)
        death=self.log[n]
        if not y.beast:
            self._troll_blood.discard(y.id)
            for o in list(self._fresh.values()):
                if o.owner!=y.id:
                    continue
                # Добыча слишком быстро портится для пересылки с наследством.
                heir=next((i for i in self.kin(y) if self.local(self.p[i],death.loc)
                           and self.t-self.p[i].born>=64),0)
                if heir:
                    o.last=self._organ_event(o,'organ_pass',y.id,heir,why='estate',
                                             refs={n:'dead'},loc=death.loc,paid=0)
                    o.owner=heir
                else:
                    self._discard(o,'death',n)
            return
        if (y.beast not in GIFTS or death.kind!='kill' or not killer or killer.beast
                or not killer.alive or death.a!=killer.id or death.b!=y.id):
            return
        number=len(self.organs)+1
        m=self.record('organ_taken',killer.id,y.id,why='harvest',loc=death.loc,
                      refs={n:'dead'},organ=number,species=y.beast)
        self.organs[number]=self._fresh[number]=Organ(number,y.beast,y.id,killer.id,m,m)

    def _discard(self,o,why,death=0):
        o.used=self._organ_event(o,'organ_lost',o.owner,why=why,
                                 refs=because((death,'dead')),lost=True,
                                 loc=self.log[death].loc if death else self.p[o.owner].home)
        self._fresh.pop(o.id)

    def _organ_intent(self,x,kind):
        # В историю попадают только способности, ради которых предпринят шаг.
        a=self.current.get(x.id)
        if (a and not a.end and a.key in ('hunt','avenge','save','revolt','epic')
                and (not a.goal or not (a.goal.end or a.goal.cancelled))
                and (GIFTS[kind].power or kind=='basilisk' and a.key!='epic')):
            return a

    def _graft(self,o,healer):
        x=self.p[o.owner]
        c=x.career
        if (o.used or x.id in self.grafts or not self.local(x,x.home)
                or not self.local(healer,x.home) or healer.id==x.id
                or not self._surgeon(healer) or c.rank<10):
            return
        a=self._organ_intent(x,o.kind)
        if self.stage>=28 and not self.consent(x,o,healer,a):
            return
        # Магия отнимает память о ремесле. Забытое можно заново выучить.
        cost=min(25,max(5,c.rank//3))
        refs=because((healer.career.last,'practice'),(a.vow if a else 0,'vow'))
        n=o.used=self._organ_event(o,'organ_graft',x.id,healer.id,why='power',
                                  refs=refs,rank=healer.career.rank,cost=cost)
        self._fresh.pop(o.id)
        self.grafts[x.id]=o.id
        if o.kind=='troll':
            self._troll_blood.add(x.id)
        if hasattr(self,'graft_price'):
            price=self.graft_price(x,n)
        else:
            price=self._organ_event(o,'organ_price',x.id,why='memory',
                           refs=because((n,'sacrifice'),(c.last,'practice')),
                           before=c.rank,after=c.rank-cost,loss=cost,trade=c.trade)
            c.rank-=cost
            c.last=price
        if a:
            a.history.extend([n,price])
        if hasattr(self,'graft_received'):
            self.graft_received(x,o.kind,n)
        return n

    def _brew(self,o):
        x=self.p[o.owner]
        if (o.used or not self.local(x,x.home) or not self._organ_expert(x)
                or self.wards.get(x.home,(0,))[0]>self.t):
            return
        # Уступает лекарству из рога единорога, но помогает сразу всему селу.
        until=self.t+12
        n=o.used=self._organ_event(o,'organ_brew',x.id,why='remedy',until=until,
                                  refs=because((x.career.last,'practice')),rank=x.career.rank)
        self._fresh.pop(o.id)
        self.wards[x.home]=(until,n)
        for i in self.targets(x.home):
            z=self.p[i]
            if self._recent_wound(z):
                self._organ_heal(o,z,'brew',z.hurt)
                z.hurt=0
        return n

    def _surgeon(self,x):
        return self._organ_expert(x)

    def _organ_expert(self,x):
        return (x.career.trade in ('medicine','magic') and x.career.rank>=50
                and 'magic' not in self.scars.get(x.id,()) and not x.beast
                and self.service_ready(x.id) and self._physicians.get(x.id)!=self.day)

    def _recent_wound(self,x):
        return x.hurt and self.t-self.log[x.hurt].t<8

    def _use_organ(self,o):
        """Местные торги. Хозяин вправе предпочесть свой замысел любому покупателю."""
        seller=self.p[o.owner]
        if o.used or not self.local(seller,seller.home):
            return
        loc=seller.home
        people=[self.p[i] for i in self.targets(loc) if self.t-self.p[i].born>=64
                and i not in seller.enemies and seller.id not in self.p[i].enemies]
        experts=sorted((x for x in people if self._organ_expert(x)),
                       key=lambda x:-x.career.rank)
        surgeons=(self.masters36() if self.stage>=36 else
                  self.surgeons35(experts) if self.stage>=35 else experts)
        if not experts and not surgeons and self.stage<36:
            return
        reserve=GIFTS[o.kind].reserve*self.d.JOB_PAY
        unprotected=self.wards.get(loc,(0,))[0]<=self.t
        wounded=any(self._recent_wound(z) for z in people)
        uses=[]
        for x in people:
            # Лекарь может приготовить зелье сам. Пересадку делает другой мастер.
            fare=0
            if self.stage>=36:
                healer,fare=self.find_master(x,o,surgeons,reserve)
            else:
                healer=next((h for h in surgeons if h!=x and self._surgeon(h) and h.id not in x.enemies
                             and x.id not in h.enemies),None)
            brew=(60+x.values['justice']//2+len(people)+50*wounded
                  if unprotected and x in experts else 0)
            graft=0
            if (healer and x.career.rank>=10 and x.id not in self.grafts
                    and (self.stage!=35 or self.candidate35(x,o,healer))):
                graft=(20+x.values['immortality']//2+x.values['adventure']//2
                       +30*bool(x.hero.rank)+45*bool(self._organ_intent(x,o.kind))
                       +35*bool(o.kind=='troll' and self._recent_wound(x))
                       -x.values['knowledge']//4)
            value=max(brew,graft)
            if value<75:
                continue
            if x.id==seller.id:
                limit=reserve*value//100
            else:
                limit=min(self.budget(x)-(fare if graft>brew else 0),reserve*value//95)
                if limit<reserve:
                    continue
            uses.append((limit,x.id,brew>=graft,healer))
        if self.stage>=37 and self.remote_offer37(o,reserve,uses,surgeons):
            return
        if not uses:
            return
        uses.sort(key=lambda p:-p[0])
        limit,buyer,brew,healer=uses[0]
        x=self.p[buyer]
        if self.stage>=35 and not brew and not self.consent(x,o,healer,self._organ_intent(x,o.kind)):
            return
        if buyer!=seller.id:
            second=uses[1][0] if len(uses)>1 else 0
            price=min(limit,max(reserve,second+1))
            n=self._organ_event(o,'organ_sale',seller.id,buyer,why='brew' if brew else 'graft',
                                 paid=price,limit=limit,ask=reserve,second=second)
            self._move_cash(x,seller,n,price)
            o.owner,o.last=buyer,n
        if brew:
            done=self._brew(o)
        elif self.stage>=36 and healer is not self.devil and healer.home!=x.home:
            self.visit_master(x,o,healer)
            return
        else:
            done=self._graft(o,healer)
        if done:
            self._physicians[x.id if brew else healer.id]=self.day

    def life_month(self):
        super().life_month()
        for o in list(self._fresh.values()):
            if self.day-self.log[o.origin].day>=YEAR:
                self._discard(o,'decay')
            else:
                self._use_organ(o)
        for i in sorted(self._troll_blood):
            x=self.p[i]
            if self._recent_wound(x):
                self._organ_heal(self.organs[self.grafts[i]],x,'regen',x.hurt)
                x.hurt=0

    def _organ_heal(self,o,x,why,cause):
        return self._organ_event(o,'organ_heal',x.id,o.owner,why=why,
                                 refs={o.used:'rescue',cause:'affliction'},saved=x.id)

    def prevent_plague(self,x,plague):
        o=self.organs.get(self.grafts.get(x.id))
        if o and o.kind in ('spider','firebird'):
            self._organ_heal(o,x,'plague',plague)
            return True
        until,source=self.wards.get(x.home,(0,0))
        if until>self.t and self.log[source].kind=='organ_brew':
            self._organ_heal(self.organs[self.log[source].delta['organ']],x,'shield',plague)
            return True
        return super().prevent_plague(x,plague)

    def strength(self,x):
        o=self.organs.get(self.grafts.get(x.id))
        return super().strength(x)+(GIFTS[o.kind].power if o else 0)

    def strike(self,x,target,spare=False):
        hit=super().strike(x,target,spare)
        o=self.organs.get(self.grafts.get(x.id))
        if o and o.kind=='basilisk' and not target.equipment['armor'] and 'sight' not in self.scars.get(x.id,()):
            hit['attack']+=6
            hit['net']=max(.25,hit['attack']*(1-hit['resist'])-hit['block'])
            hit['gaze']=o.used
        return hit

    def power_refs(self,x):
        refs=super().power_refs(x)
        o=self.organs.get(self.grafts.get(x.id))
        if o and GIFTS[o.kind].power:
            refs[o.used]='graft'
        return refs


def line(book,e):
    if e.kind not in EVENTS:
        return
    N,v=book.name,book.v
    k,i,j,o=e.kind,e.a,e.b,GIFTS[e.delta['species']]
    x=N(i)
    if k=='organ_taken':
        return 8,f'{x} {v("забрал",i)} как трофей {o.name}'
    if k=='organ_sale':
        return 9,f'{x} {v("продал",i)} {N(j,"d")} {o.name} за {coins(e.delta["paid"])}'
    if k=='organ_pass':
        if e.why in ('kin','debt'):
            return 8,f'{x} {v("отдал",i)} {N(j,"d")} {o.name} без платы'
        return 8,f'{N(j)} {v("унаследовал",j)} от {N(i,"g")} {o.name}'
    if k=='organ_graft':
        return 12,f'{N(j)} {v("пересадил",j)} {N(i,"d")} {o.name}'
    if k=='organ_price':
        return 11,f'{x} {v("забыл",i)} часть ремесла в обмен на {o.effect}'
    if k=='organ_brew':
        return 10,f'{x} {v("пустил",i)} {o.name} на снадобье от чумы для всего селения'
    if k=='organ_lost':
        if e.why=='death':
            return 7,f'После смерти {N(i,"g")} никто не забрал {o.name}'
        return 7,f'{x} {v("потерял",i)} {o.name}, трофей сгнил'
    if e.why=='regen':
        return 10,f'Костный мозг тролля помог {N(i,"d")} залечить раны'
    if e.why=='shield':
        return 11,f'Снадобье из трофея спасло {N(i,"a")} от чумы'
    if e.why=='plague':
        return 11,f'Чужой орган спас {N(i,"a")} от чумы'
    return 10,f'Снадобье, которое {v("приготовил",j)} {N(j)}, затянуло раны {N(i,"g")}'


def audit(w):
    if not hasattr(w,'organs'):
        return
    donors=set()
    owners={}
    last={}
    spent={}
    recipients={}
    prices=set()
    for e in w.log[1:]:
        if e.kind not in EVENTS:
            continue
        d=e.delta
        k,i,j,key=e.kind,e.a,e.b,d['organ']
        o=w.organs[key]
        assert d['species']==o.kind in GIFTS and e.refs and all(0<r<e.id for r in e.refs)
        if k=='organ_taken':
            death=w.log[w.p[j].death]
            assert death.id in e.refs and death.kind=='kill' and death.a==i and death.b==j
            assert j==o.donor and w.p[j].beast==o.kind and j not in donors
            assert o.origin==e.id and key not in owners
            donors.add(j)
            owners[key],last[key]=i,e.id
            continue
        assert last[key] in e.refs
        if k=='organ_price':
            graft=w.log[spent[key]]
            assert graft.id in e.refs and graft.kind=='organ_graft' and graft.a==i
            assert d['before']-d['after']==d['loss']==graft.delta['cost']>0 and d['after']>=0
            assert key not in prices
            prices.add(key)
            continue
        if k=='organ_heal':
            use=w.log[spent[key]]
            assert use.id in e.refs and use.a==j
            if e.why in ('brew','shield'):
                assert use.kind=='organ_brew' and use.loc==e.loc and e.t<use.delta['until']
            else:
                assert use.kind=='organ_graft' and i==j and recipients[i]==key
                assert o.kind in (('spider','firebird') if e.why=='plague' else ('troll',))
            continue
        assert key not in spent and owners[key]==i
        if k in ('organ_pass','organ_sale'):
            assert i!=j
            if k=='organ_sale':
                assert 0<d['ask']<=d['paid']<=d['limit']
                assert d['paid']==min(d['limit'],max(d['ask'],d['second']+1))
                assert d['payer']==j and d['payee']==i and min(d['after'])>=0
                assert d['before'][0]-d['after'][0]==d['paid']==d['after'][1]-d['before'][1]
            elif e.why=='custody':
                assert w.stage>=40
                change=w.log[next(n for n,r in e.refs.items() if r=='custody')]
                assert change.kind=='item_change' and change.delta['carrier']==o.origin
                assert change.delta['previous']==i and change.delta['owner']==j
                assert change.delta['paid']==d['paid']
            elif e.why in ('kin','debt'):
                assert w.stage>=37 and d['paid']==0
                request=w.log[next(n for n,role in e.refs.items() if role=='purpose')]
                assert request.kind=='seek_trophy' and request.a==j and request.b==i
                assert request.delta['gift']==e.why and request.delta['organ']==key
                assert e.why=='kin' or 'obligation' in e.refs.values()
            else:
                assert w.p[i].death in e.refs and d['paid']==0
            owners[key],last[key]=j,e.id
        else:
            if k=='organ_graft':
                assert i not in recipients and i!=j and d['rank']>=50
                recipients[i]=key
            elif k=='organ_brew':
                assert d['rank']>=50 and d['until']==e.t+12
            else:
                assert k=='organ_lost'
            spent[key]=e.id
    if w.stage>=35:
        assert not prices
        for i,key in list(recipients.items()):
            event=w.log[spent[key]]
            if event.delta['outcome']=='death':
                assert w.log[w.p[i].death].refs[event.id]=='graft'
                del recipients[i]
        assert recipients==w.grafts
    else:
        assert recipients==w.grafts and set(recipients.values())==prices
    assert set(owners)==set(w.organs) and set(w._fresh)==set(owners)-set(spent)
    for key,o in w.organs.items():
        assert (o.owner,o.last,o.used)==(owners[key],last[key],spent.get(key,0))
        assert o.used or w.p[o.owner].alive
