"""Пятый круг. Увечья, проклятия, изгнание и цена решений.
Обработка последствий идёт после операций месяца. Так журнал хранит и причину,
и состоявшийся результат, а платёж не вмешивается в незавершённый расчёт.
"""
from collections import Counter
from copy import copy
from dataclasses import dataclass
from random import Random
from .gear import protection
from .guild_reader import coins
from engine.model import because

CONSEQUENCES={'maim','hex','cleanse','disgrace','exile','ruin','lien','garnish',
              'discharge','sell_estate','sell_charm'}
CRIMES={'turn','cheat','rob','broken_word'}
INJURY={'wound','survive','shelter'}
LOSSES=('hand','sight','magic')


@dataclass
class Lien:
    lender: int
    balance: int
    source: int
    last: int
    due: int


class ConsequenceMixin:
    def __init__(self,seed,**kwargs):
        self.fates=Random(971447+seed)
        self.scars={}
        self.hexes={}
        self.outcasts={}
        self.infamy=Counter()
        self.liens={}
        self._incidents=[]
        self._ruins={}
        self._surrendered=set()
        super().__init__(seed,**kwargs)

    def _mark(self,x,kind,y,source,**data):
        refs=data.pop('refs',{})
        refs[source]='cause'
        arc=self.current.get(x.id)
        if arc:
            n=self.step_of(arc,kind,y,refs=refs,**data)
        else:
            n=self.record(kind,x.id,y,why=self.log[source].kind,refs=refs,**data)
        # У спутника и лидера разные биографии. Цена помощи остаётся в обеих.
        leader=self.current.get(self.captain.get(x.id))
        if leader and leader is not arc:
            leader.history.append(n)
        return n

    record_kinds = INJURY | CRIMES | {'attack','peril','need','last_coin','delay',
                                        'no_trip','decline'}

    def after_record(self, e):
        n = e.id
        if (e.kind in INJURY or e.kind in CRIMES or
            e.kind=='attack' and e.delta.get('treason') or
            e.kind=='peril' and e.b and e.why in ('bite','sleep','stone') or
            e.kind=='need' and e.why=='ruin' or e.kind=='last_coin' or
            e.kind=='delay' and e.delta.get('reason')=='money' or
            e.kind=='no_trip' and e.delta.get('reason')=='supplies' or
            e.kind=='decline' and e.delta.get('blocked') and not e.delta.get('veto')):
            self._incidents.append(n)

    def _incidents_due(self):
        batch,self._incidents=self._incidents,[]
        for n in batch:
            e=self.log[n]
            x=self.p.get(e.b if e.kind=='peril' else e.a)
            if not x or x.beast or not x.alive:
                continue
            if e.kind in INJURY:
                if e.kind=='shelter' or self.fates.random()<.32:
                    self.maim(x,n)
            elif e.kind=='peril':
                if e.why!='sleep' or self.fates.random()<.25:
                    self.hex_person(x,n)
            elif e.kind in CRIMES or e.kind=='attack':
                if e.kind!='broken_word' or e.delta.get('deliberate'):
                    self.disgrace(x,e)
            else:
                self._shortage(x,e)

    def advance(self,until):
        super().advance(until)
        self._incidents_due()

    def life_month(self):
        self._incidents_due()
        for i,n in list(self.hexes.items()):
            x=self.p[i]
            if not x.alive:
                del self.hexes[i]
            elif self.day-self.log[n].day>=90:
                self.lift_hex(x)
        for i,n in list(self.outcasts.items()):
            x=self.p[i]
            if x.alive and x.home==self.log[n].delta['forbidden']:
                self._expel(x,n)
        for i,lien in list(self.liens.items()):
            self._collect_lien(self.p[i],lien)
        super().life_month()

    def maim(self,x,source,loss=None):
        if x.beast or not x.alive:
            return
        scars=self.scars.setdefault(x.id,{})
        if not loss:
            choices=[k for k in LOSSES if k not in scars and (k!='magic' or
                     x.career.trade=='magic' or self.damage_type(x)=='magic')]
            if not choices:
                return
            loss=self.fates.choice(choices)
        if loss in scars or loss not in LOSSES:
            return
        scars[loss]=self._mark(x,'maim',0,source,loss=loss)
        return scars[loss]

    def strength(self,x):
        scars=self.scars.get(x.id,())
        combatant=x
        if 'magic' in scars:
            # Умение остаётся в биографии, но применять его в бою уже нельзя.
            combatant=copy(x)
            combatant.skills=x.skills.copy()
            combatant.skills[1]=0
        value=super().strength(combatant)
        if 'hand' in scars:
            value*=.68
        if 'sight' in scars:
            value*=.55
        if x.id in self.hexes:
            value*=.72
        return max(.5,value)

    def damage_type(self,x):
        if 'magic' in self.scars.get(x.id,()):
            return 'physical'
        return super().damage_type(x)

    def strike(self,x,target,spare=False):
        hit=super().strike(x,target,spare)
        if 'magic' in self.scars.get(x.id,()) and hit['damage']=='magic':
            resist,block=protection(target,'physical')
            hit.update(damage='physical',resist=resist,block=block,
                       net=max(.25,hit['attack']*(1-resist)-block))
        return hit

    def eligible(self,x):
        if not super().eligible(x):
            return False
        scars=self.scars.get(x.id,())
        return 'sight' not in scars and not ('magic' in scars and x.career.trade=='magic')

    def job_pay(self,x):
        wage=super().job_pay(x)
        if 'hand' in self.scars.get(x.id,()):
            return max(1,wage*2//3)
        return wage

    def power_refs(self,x):
        refs=super().power_refs(x)
        refs.update((n,'injury') for n in self.scars.get(x.id,{}).values())
        if x.id in self.hexes:
            refs[self.hexes[x.id]]='affliction'
        return refs

    def hex_person(self,x,source):
        if x.beast or not x.alive or 'ward' in x.goods or x.id in self.hexes:
            return
        e=self.log[source]
        self.hexes[x.id]=self._mark(x,'hex',e.a,source,curse=e.why)
        return self.hexes[x.id]

    def lift_hex(self,x):
        if (x.id not in self.hexes or x.id in self.trips or x.prisoner or not x.alive):
            return
        source=self.hexes[x.id]
        if 'ward' in x.goods:
            self.hexes.pop(x.id)
            return self._mark(x,'cleanse',0,source,paid=0,refs=because((x.goods['ward'],'held')))
        price=self.d.JOB_PAY*3
        if self.budget(x)<price:
            return
        for i in self.targets(x.home):
            healer=self.p[i]
            if (i==x.id or healer.beast or x.id in healer.enemies or
                    healer.career.trade not in ('medicine','magic') or healer.career.rank<60 or not self.can_work(healer) or
                    'magic' in self.scars.get(i,()) or i in self.hexes):
                continue
            if hasattr(self,'defer_cure31') and self.defer_cure31(x,healer,source,price):
                return
            n=self._mark(x,'cleanse',i,source,paid=price,refs=because((healer.career.last,'practice')))
            self._move_cash(x,healer,n,price)
            del self.hexes[x.id]
            return n

    def disgrace(self,x,e):
        if x.beast or not x.alive or not e.b:
            return
        amount=12 if e.kind=='rob' else 25
        self.infamy[x.id]=min(75,self.infamy[x.id]+amount)
        n=self._mark(x,'disgrace',e.b,e.id,infamy=self.infamy[x.id],deed=e.kind)
        if e.kind not in ('broken_word','cheat'):
            self.change(x.id,e.b,-25,n)
        if self.infamy[x.id]<25 or x.id in self.outcasts or self.ruler(x.id):
            return n
        group=self.g[self.s[e.loc].group]
        if not group.ruler or group.ruler==x.id:
            return n
        ban=self._mark(x,'exile',group.ruler,n,forbidden=e.loc,
                       refs=because((group.office,'title')))
        self.outcasts[x.id]=ban
        if x.service==group.ruler:
            x.service=x.oath=0
        return n

    def _expel(self,x,n):
        # Приговор запрещает возвращение. Выпроводить человека можно лишь
        # там, где есть дорога. Плен, караул и поход удерживают на месте.
        if x.id in self.trips or x.prisoner or self.guarding(x) or x.id in self.captain:
            return
        moves=[]
        for dest in self.s[x.home].links:
            days,_=self.itinerary(x,x.home,dest,self.mode(x,'return'))
            if days:
                moves.append((days,dest))
        if moves:
            days,dest=min(moves)
            if self.provisions(x,days)<=x.money:
                self.depart(x,dest,'return',refs={n:'ban'})

    def depart(self,x,dest,act,b=0,g=None,refs=None):
        ban=self.outcasts.get(x.id)
        if ban and self.log[ban].delta['forbidden']==dest:
            return False
        return super().depart(x,dest,act,b,g,refs)

    def persuasion(self,x,y,act,p):
        return max(0,super().persuasion(x,y,act,p)-self.infamy[x.id]/150)

    def propose(self,x,z,a,danger,fee):
        yes,trust,loyalty,score,veto=super().propose(x,z,a,danger,fee)
        penalty=self.infamy[x.id]
        return yes and score-penalty>=64,trust-penalty,loyalty,score-penalty,veto

    def _move_cash(self,payer,payee,n,amount):
        assert payer.id!=payee.id and 0<amount<=payer.money
        before=payer.money,payee.money
        payer.spend(amount)
        payee.receive(amount,n)
        self.log[n].delta.update(payer=payer.id,payee=payee.id,before=before,
                                after=(payer.money,payee.money))

    def _partners(self,x):
        return [self.p[i] for i in self.targets(x.home) if i!=x.id and
                not self.p[i].beast and self.t-self.p[i].born>=64 and
                i not in x.enemies and x.id not in self.p[i].enemies]

    def _shortage(self,x,e):
        if x.id in self.trips or x.prisoner or self.t-x.born<60:
            return
        a=self.current.get(x.id)
        if a and (a.goal and (a.goal.end or a.goal.cancelled) or a.vow>e.id):
            return
        # Цена договора проверяется за вычетом собственных припасов лидера.
        if e.kind=='decline':
            needed=e.delta['fee']+e.delta['reserve']+self.price(x,'buy')
        else:
            needed=e.delta.get('cost',self.d.GRAIN_LOT)
        if x.money>=needed:
            return
        if a and a.intensity>=85 and self.surrender(x,a,e.id,needed-x.money):
            return
        if x.money>=self.d.LOAF*3 or x.id in self.liens or x.estate or self.ruler(x.id):
            return
        previous=self._ruins.get(x.id)
        if previous and self.day-self.log[previous].day<360:
            return
        ruin=self._mark(x,'ruin',0,e.id,balance=x.money)
        self._ruins[x.id]=ruin
        self.borrow_against_work(x,ruin)

    def surrender(self,x,a,source,short):
        """При высокой ставке герой добровольно продаёт участок либо обменивает
        оберег на вещь худшего качества с доплатой. Предметы не исчезают."""
        if (not x.alive or x.id in self.trips or x.prisoner or short<=0 or
                a.vow in self._surrendered or a.key=='rich' or a.intensity<85 or
                a.intensity+x.values['family']//5<x.values['wealth']):
            return
        partners=self._partners(x)
        if x.estate:
            price=self.price(x,'land')*2//3
            y=next((z for z in partners if not z.estate and self.budget(z)>=price),None)
            if y and price>=short:
                n=self._mark(x,'sell_estate',y.id,source,paid=price,plot=x.estate,
                             refs=because((x.estate,'origin')))
                if hasattr(self,'transfer_plot'):
                    self.transfer_plot(x,y,x.estate,n)
                else:
                    y.estate,x.estate=x.estate,0
                self._move_cash(y,x,n,price)
                self._surrendered.add(a.vow)
                return n
        slot='accessory'
        item=x.equipment[slot]
        if not item or item.quality<1 or item.lot:
            return
        for y in partners:
            other=y.equipment[slot]
            if not other or other.lot or other.quality>=item.quality:
                continue
            price=self.d.JOB_PAY*2*(item.quality-other.quality)
            if self.budget(y)<price or price<short:
                continue
            n=self._mark(x,'sell_charm',y.id,source,paid=price,item=item.name,
                         quality=item.quality,instead=other.name,received=other.quality,
                         refs=because((item.source,'origin')))
            x.equipment[slot],y.equipment[slot]=other,item
            self._move_cash(y,x,n,price)
            self._surrendered.add(a.vow)
            return n

    def borrow_against_work(self,x,source):
        if not x.alive or x.id in self.liens or x.id in self.trips or x.prisoner or x.debts:
            return
        advance=2*self.d.JOB_PAY
        lender=next((z for z in self._partners(x) if self.budget(z)>=advance*2 and
                     z.id not in self.liens and self.infamy[x.id]<50),None)
        if not lender:
            return
        owed=advance+advance//4
        n=self._mark(x,'lien',lender.id,source,paid=advance,owed=owed)
        self._move_cash(lender,x,n,advance)
        self.liens[x.id]=Lien(lender.id,owed,n,n,self.day+180)
        return n

    def budget(self,x):
        amount=super().budget(x)
        if x.id in self.liens:
            return max(0,amount-self.liens[x.id].balance)
        return amount

    def _collect_lien(self,x,lien):
        y=self.p[lien.lender]
        if not x.alive or not y.alive:
            n=self.record('discharge',x.id,y.id,why='death',
                          refs={lien.last:'origin',(x.death or y.death):'dead'},written_off=lien.balance)
            if x.id in self.current:
                self.current[x.id].history.append(n)
            del self.liens[x.id]
            return
        if self.day<lien.due or not self.can_help(y,x) or x.id in self.trips or x.prisoner or y.prisoner:
            return
        lien.due=self.day+180
        payment=min(lien.balance,max(0,x.money-self.d.LOAF*2)//2)
        if not payment:
            return
        lien.balance-=payment
        n=self._mark(x,'garnish',y.id,lien.last,paid=payment,balance=lien.balance)
        self._move_cash(x,y,n,payment)
        lien.last=n
        if not lien.balance:
            self._mark(x,'discharge',y.id,n,written_off=0)
            del self.liens[x.id]


def consequence_line(book,e):
    if e.kind not in CONSEQUENCES:
        return
    d,k,i,j=e.delta,e.kind,e.a,e.b
    N,v=book.name,book.v
    x=N(i)
    if k=='maim':
        loss={'hand':'кисть руки','sight':'зрение','magic':'способность колдовать'}[d['loss']]
        return 15,f'{x} {v("потерял",i)} {loss}'
    if k=='hex':
        return 11,f'Проклятие {N(j,"g")} ослабило {N(i,"a")}'
    if k=='cleanse':
        if e.why in ('dispel','memory'):
            return 12,f'{x} теперь без проклятия'
        if not j:
            return 12,f'Оберег снял проклятие с {N(i,"g")}'
        return 12,f'{N(j)} {v("снял",j)} проклятие с {N(i,"g")} за {coins(d["paid"])}'
    if k=='disgrace':
        return 7,f'После случившегося {N(i,"d")} стали меньше доверять'
    if k=='exile':
        return 13,f'{N(j)} {v("приговорил",j)} {N(i,"a")} к изгнанию'
    if k=='ruin':
        return 7,f'У {N(i,"g")} не осталось денег даже на три буханки хлеба'
    if k=='lien':
        return 11,f'{x} {v("занял",i)} у {N(j,"g")} {coins(d["paid"])} под будущий заработок'
    if k=='garnish':
        return 6,f'В счёт долга {x} {v("отдал",i)} {N(j,"d")} {coins(d["paid"])}'
    if k=='discharge':
        if d['written_off']:
            return 6,'Со смертью одной из сторон долг списали'
        return 8,f'{x} полностью {v("вернул",i)} долг'
    if k=='sell_estate':
        return 14,f'Ради мечты {x} {v("продал",i)} {N(j,"d")} землю за {coins(d["paid"])}'
    if k=='sell_charm':
        return 14,f'{x} {v("отдал",i)} {N(j,"d")} {d["item"]} за дешёвую замену и {coins(d["paid"])}'


def audit_consequences(w):
    """По журналу сверяем отсутствие двойных увечий, необъяснимых
    исцелений, денег из воздуха и повторного взыскания долга."""
    losses={}
    hexes={}
    balances={}
    for e in w.log[1:]:
        if e.kind in ('restore','devil_restore'):
            assert losses.pop((e.a,e.delta['loss'])) in e.refs
        if e.kind not in CONSEQUENCES:
            continue
        d=e.delta
        assert e.refs and all(0<j<e.id for j in e.refs)
        if d.get('paid'):
            assert d['before'][0]-d['after'][0]==d['paid']==d['after'][1]-d['before'][1]
            assert min(d['after'])>=0 and {e.a,e.b}=={d['payer'],d['payee']}
        if e.kind=='maim':
            pair=e.a,d['loss']
            assert pair not in losses
            losses[pair]=e.id
        elif e.kind=='hex':
            assert e.a not in hexes
            hexes[e.a]=e.id
        elif e.kind=='cleanse':
            assert hexes.pop(e.a) in e.refs
        elif e.kind=='sell_charm':
            assert d['quality']>d['received']
        elif e.kind=='lien':
            assert e.a not in balances and d['payer']==e.b
            balances[e.a]=d['owed']
        elif e.kind=='garnish':
            balances[e.a]-=d['paid']
            assert d['payer']==e.a and balances[e.a]==d['balance']>=0
        elif e.kind=='discharge':
            assert balances.pop(e.a)==d['written_off']
    assert losses=={(i,k):n for i,scars in w.scars.items() for k,n in scars.items()}
    assert balances=={k:v.balance for k,v in w.liens.items()}
    assert {i:n for i,n in hexes.items() if w.p[i].alive}=={
           i:n for i,n in w.hexes.items() if w.p[i].alive}
