"""Восьмой круг. Договоры, исцеления и помощь леса."""
from random import Random
from .guild_reader import coins
from .travel import YEAR

MAGIC={'pact','refuse_pact','collect_sight','restore','refuse_wish','grove','summon'}
GIFTS={'hand':'кисть руки','sight':'зрение','magic':'дар волшебства'}


class MiracleMixin:
    def __init__(self,seed,**kw):
        self.pacts={}
        self.offered=set()
        self.wished=set()
        self.wonders=Random(seed+720493)
        super().__init__(seed,**kw)
        spirits=[self.p[i] for i in self.wild if self.p[i].beast=='spirit']
        for spirit,name in zip(spirits,self.d.SPIRIT_NAMES):
            spirit.epithet=name
        self.d.BEASTS.update(self.d.SUMMONS)
        self.devil=self.add(0,0,False,beast='devil') if 'devil' in self.d.SUMMONS else None
        self.groves=[]
        trees=self.d.TREE_NAMES if 'dryad' in self.d.SUMMONS else ()
        for site,name in zip(self.wonders.sample(list(self.s),len(trees)),trees):
            tree=self.add(site,0,True,beast='dryad')
            tree.epithet=name
            self.groves.append(tree)
        for x in ([self.devil] if self.devil else []) + self.groves:
            self.record('summon',x.id,why=x.beast,place=x.home)

    def strength(self,x):
        return super().strength(x)+(8 if x.id in self.pacts else 0)

    def power_refs(self,x):
        refs=super().power_refs(x)
        if x.id in self.pacts:
            refs[self.pacts[x.id]]='pact'
        return refs

    def life_month(self):
        super().life_month()
        if self.stage<37 and self.devil and self.devil.alive and self.day>=self.devil.wake:
            # Дьявол приходит по призыву. Чужой отказ не снимает цену с должника.
            possible=[a for a in self.current.values() if a.key in ('avenge','hunt','save','revolt')
                      and a.owner not in self.offered and (self.stage>=19 or 'sight' not in self.scars.get(a.owner,()))
                      and self.present(a.owner) and not self.p[a.owner].prisoner
                      and self.p[a.owner].alive and (a.failures or a.intensity>=65)]
            if possible:
                a=max(possible,key=lambda a:(a.failures,a.intensity))
                self.tempt(self.p[a.owner],a)
                self.devil.wake=self.day+YEAR
        if self.stage>=11:
            return  # Дриады участвуют в общем выборе работ.
        for tree in self.groves:
            if not tree.alive or self.day<tree.wake:
                continue
            site=self.s[tree.home]
            if not site.famine or self.meals[site.id]>=5:
                continue
            hungry=[self.p[i] for i in self.targets(site.id) if self.p[i].food==site.famine]
            if hungry:
                self.grove_help(tree,min(hungry,key=lambda x:x.money),site)

    def grove_help(self,tree,x,site):
        # Немедленная помощь одному жителю и семена к следующему урожаю.
        amount=min(3,5-self.meals[site.id])
        n=self._mark(x,'grove',tree.id,site.famine,food=amount)
        self.meals[site.id]+=amount
        x.food=0
        tree.wake=self.day+3*YEAR
        return n

    def tempt(self,x,a):
        self.offered.add(x.id)
        accept=a.intensity+8*a.failures+3*x.traits[0]+x.traits[3]>98+x.values['freedom']//5
        n=self.step_of(a,'pact' if accept else 'refuse_pact',self.devil.id,
                       due=self.day+YEAR,bonus=8 if accept else 0)
        if accept:
            self.pacts[x.id]=n
            self.schedule(YEAR,self.collect_sight,x,n)
        return n

    def collect_sight(self,x,n):
        assert self.pacts.pop(x.id)==n
        if not x.alive or 'sight' in self.scars.get(x.id,()):
            return
        debt=self._mark(x,'collect_sight',self.devil.id,n,loss='sight')
        self.maim(x,debt,'sight')

    def wilderness(self,workers):
        # Новые желания доступны лишь в год пробуждения джинна.
        for i in self.wild:
            spirit=self.p[i]
            if (spirit.beast!='spirit' or not spirit.alive or spirit.wake>self.t
                    or not self.present(i)):
                continue
            clients=[x for x in workers if self.scars.get(x.id) and x.id not in self.wished
                     and x.money>=self.d.JOB_PAY and self.present(x.id)
                     and (self.genie_client32(x,spirit) if hasattr(self,'genie_client32')
                          else self.distance(x,spirit.home)<=2)]
            if clients:
                self.restore(spirit,max(clients,key=lambda x:len(self.scars[x.id])))
                spirit.wake=self.t+12
        super().wilderness(workers)

    def restore(self,spirit,x):
        self.wished.add(x.id)
        loss=next((k for k in ('sight','hand','magic') if k in self.scars[x.id]),next(iter(self.scars[x.id])))
        source=self.scars[x.id][loss]
        accepts=x.values['wealth']+x.traits[2]*4<85+(loss=='sight')*20
        n=self._mark(x,'restore' if accepts else 'refuse_wish',spirit.id,source,
                     loss=loss,price=x.money,paid=x.money if accepts else 0)
        if accepts:
            self._move_cash(x,spirit,n,x.money)
            del self.scars[x.id][loss]
        return n


def magic_line(book,e):
    if e.kind not in MAGIC:
        return
    name=book.name(e.a)
    verb=lambda word:book.v(word,e.a)
    if e.kind=='pact':
        return 15,f'За год нечеловеческой силы {name} {verb("обещал")} дьяволу своё зрение'
    if e.kind=='refuse_pact':
        return 11,f'{name} не {verb("стал")} менять зрение на год дьявольской силы'
    if e.kind=='collect_sight':
        return 16,f'Год истёк. Дьявол пришёл за долгом к {book.name(e.a,"d")}'
    if e.kind=='grove':
        return 11,f'Дриада накормила {book.name(e.a,"a")} и дала семена для посева'
    if e.kind=='summon':
        return 8,('В мир явился дьявол' if e.why=='devil' else f'В лесу пробудилась дриада {name}')
    gift=GIFTS[e.delta['loss']]
    if e.kind=='refuse_wish':
        return 10,f'{name} не {verb("стал")} отдавать джинну все сбережения за {gift}'
    return 15,f'Джинн вернул {book.name(e.a,"d")} {gift} за все сбережения — {coins(e.delta["paid"])}'


def audit_magic(w):
    assert sum(x.beast=='devil' for x in w.p.values())==int('devil' in w.d.SUMMONS)
    for e in w.log[1:]:
        if e.kind=='restore':
            d=e.delta
            assert d['paid']==d['before'][0]==d['after'][1]-d['before'][1]>0
            assert not d['after'][0] and w.p[e.b].beast=='spirit'
        if e.kind=='collect_sight':
            assert any(w.log[n].kind=='pact' and w.log[n].a==e.a and
                       w.log[n].delta['due']==e.day for n in e.refs)
        if e.kind=='grove':
            assert 0<e.delta['food']<=3 and w.p[e.b].home==e.loc
