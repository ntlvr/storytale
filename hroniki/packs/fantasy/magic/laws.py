"""Круг 13. Магия реагирует на поступки и меняет доступные действия."""
from engine.model import because
from ..data.arts import Offer
from ..telling.guild_reader import coins
from ..base.travel import SEASON, YEAR


EVENTS={'law_weight','law_drag','law_repay','law_grave',
        'law_bell','law_clang','law_confess','law_strike','law_wage',
        'law_heat','law_furnace'}


class LawMixin:
    def __init__(self,seed,**kw):
        self.law_weights={}       # должник -> список гирь, по одной на обещание
        self.law_bells={}         # самозванец -> проклятие
        self.law_ringing={}       # первая сорванная беседа
        self.law_strikes={}       # мертвец -> требование родне
        self.law_heat={}          # поселение -> неиспользованный жар
        super().__init__(seed,**kw)

    def law_note(self,k,i,j,source,*,other=0,loc=None,refs=None,**details):
        arc=self.current.get(i)
        vow=arc.vow if arc and not arc.end else 0
        links=because((source,'cause'),(vow,'vow'))
        links.update(refs or {})
        n=self.record(k,i,j,other,loc=loc,why=self.log[source].kind,refs=links,
                      origin_vow=vow,source=source,**details)
        if vow:
            arc.history.append(n)
        return n

    record_kinds = {'broken_word','legend_stolen','unbound','leg'}

    def after_record(self, e):
        n = e.id
        if e.kind=='leg':
            trip=self.trips.get(e.a)
            if trip and hasattr(trip,'days_without_weight'):
                e.delta['days_without_weight']=trip.days_without_weight
        elif e.kind=='broken_word' and self.p[e.a].alive:
            promise=e.delta['promise']
            m=self.law_note('law_weight',e.a,e.b,n,refs={promise:'promise'},
                            amount=self.log[promise].delta['amount'])
            self.law_weights.setdefault(e.a,[]).append(m)
        elif e.kind=='legend_stolen':
            self.law_bells[e.a]=self.law_note('law_bell',e.a,e.b,n,other=e.c,fact=e.delta['fact'])
        elif e.kind=='unbound':
            if e.b in self.law_strikes:
                e.refs[self.law_strikes.pop(e.b)]='strike'

    def mode(self,x,action):
        mode=super().mode(x,action)
        return 'foot' if x.id in self.law_weights and mode in ('flight','horse') else mode

    def crossing(self,a,b,mode,y=None):
        delay=super().crossing(a,b,mode,y)
        if y and y.id in self.law_weights:
            debts=self.law_weights[y.id]
            extra=2*len(debts)
            trip=self.trips.get(y.id)
            if trip:
                # Сохраняем время с учётом погоды, льда и других помех для аудита.
                trip.days_without_weight=self.days(a,b,mode,self.day)+delay
                if trip.last!=trip.start:
                    return delay
                m=self.law_note('law_drag',y.id,self.log[debts[0]].b,debts[0],loc=a,
                                refs={trip.start:'departure',**{n:'weight' for n in debts[1:]}},
                                days=extra,dest=trip.dest)
                trip.refs[m]='delay'
            delay+=extra
        return delay

    def repay_word(self,x,n):
        e=self.log[n]
        y=self.p[e.b]
        amount=e.delta['amount']
        if (self.day<e.day+SEASON or not self.local(x,x.home) or self.budget(x)<amount):
            return
        if y.alive:
            if not self.local(y,x.home):
                return
            m=self.law_note('law_repay',x.id,y.id,n,amount=amount)
            x.spend(amount)
            y.receive(amount,m)
            self.change(y.id,x.id,10,m)
        else:
            if not y.death or self.log[y.death].loc!=x.home:
                return
            self.law_note('law_grave',x.id,y.id,n,amount=amount,refs={y.death:'grave'})
            x.spend(amount)
        self.law_weights[x.id].remove(n)
        if not self.law_weights[x.id]:
            del self.law_weights[x.id]

    def ring_bell(self,x,y):
        n=self.law_bells[x.id]
        if x.id not in self.law_ringing:
            self.law_ringing[x.id]=self.law_note('law_clang',x.id,y.id,n)

    def persuasion(self,x,y,act,p):
        if x.id in self.law_bells:
            self.ring_bell(x,y)
            return 0
        return super().persuasion(x,y,act,p)

    def spread_song(self,speaker,listener,fact):
        if speaker.id in self.law_bells:
            if (speaker.id!=listener.id and fact in self.songs.get(speaker.id,{})
                    and self.local(speaker,listener.home) and self.local(listener,listener.home)):
                self.ring_bell(speaker,listener)
            return
        return super().spread_song(speaker,listener,fact)

    def confess_theft(self,x,n):
        e=self.log[n]
        y=self.p[e.b]
        if self.law_bells.get(x.id)!=n or self.day<e.day+SEASON or not self.local(x,x.home):
            return
        fact=e.delta['fact']
        memory=self.songs.get(y.id,{}).get(fact)
        remembers=y.alive and memory and memory.credit==x.id and memory.expires>self.day
        witnesses=[]
        if remembers:
            if not self.local(y,x.home):
                return
        else:
            # Утраченная или исправленная версия больше не позволяет признаться лично.
            witnesses=[i for i in self.targets(x.home) if i not in (x.id,y.id)
                       and self.adult(self.p[i])][:2]
            if len(witnesses)<2:
                return
        refs=because((memory.event if remembers else 0,'lie'),
                     (self.law_ringing.pop(x.id,0),'silence'),(y.death,'dead'))
        self.law_note('law_confess',x.id,y.id,n,other=e.c,refs=refs,
                      many=witnesses,fact=fact)
        if remembers:
            self.forget_version(y.id,fact)
        del self.law_bells[x.id]

    def service_ready(self,i):
        return i not in self.law_strikes and super().service_ready(i)

    def claim_wage(self,i):
        z=self.risen.get(i)
        if z and z.shifts and z.shifts%3==0:
            heir=next((j for j in self.kin(self.p[i]) if j!=z.owner and self.p[j].alive),0)
            if heir:
                self.law_strikes[i]=self.law_note('law_strike',z.owner,i,z.last,other=heir,
                    loc=z.site,refs={z.source:'binding'},shifts=z.shifts,amount=self.d.JOB_PAY,
                    due=self.leases[i]+SEASON)

    def pay_wage(self,i,n):
        e=self.log[n]
        x,y=self.p[e.a],self.p[e.c]
        amount=e.delta['amount']
        if not y.alive:
            del self.law_strikes[i]
            return
        if self.day>=e.delta['due'] and self.local(x,e.loc) and self.budget(x)>=amount:
            m=self.law_note('law_wage',x.id,i,n,other=y.id,amount=amount)
            x.spend(amount)
            y.receive(amount,m)
            del self.law_strikes[i]

    def lease_crafter(self,maker,product,n):
        super().lease_crafter(maker,product,n)
        self.claim_wage(maker.id)

    def offers(self,loc,people,needs):
        offers=super().offers(loc,people,needs)
        n=self.law_heat.get(loc)
        if n and any(t.job in ('thaw','forge','guard') for t in needs):
            # Переносить собранный жар может даже подмастерье без дара магии.
            carriers=[x for x in people if self.adult(x) and self.service_ready(x.id)
                      and self.local(x,loc) and not x.hurt and not x.food and not x.service
                      and x.id not in self.captain and not self.ruler(x.id)]
            for x in sorted(carriers,key=lambda x:x.money)[:2]:
                offers.append(Offer(x.id,x.id,'flame',{'heat':self.log[n].delta['heat']},n,
                                    name='жар из ледника'))
        return offers

    def execute_work(self,s,need,group,p,score,alternatives):
        stored=next((o.source for o in group if o.source and self.log[o.source].kind=='law_heat'),0)
        if stored and (self.law_heat.get(s.id)!=stored or sum(o.source==stored for o in group)>1):
            return False
        n=super().execute_work(s,need,group,p,score,alternatives)
        if not n:
            return n
        e=self.log[n]
        if stored:
            del self.law_heat[s.id]
            carrier=next(o.worker for o in group if o.source==stored)
            self.law_note('law_furnace',carrier,e.c,stored,loc=s.id,refs={n:'work'},job=need.job)
        if need.job=='preserve' and p.get('cold',0)>=2:
            self.law_heat[s.id]=self.law_note('law_heat',e.a,e.b,n,loc=s.id,
                                             heat=p['cold'],until=self.day+YEAR)
        for v in e.delta['team']:
            if v['kind']=='dead':
                self.claim_wage(v['worker'])
        return n

    def life_month(self):
        for i,weights in list(self.law_weights.items()):
            if self.p[i].alive:
                for n in list(weights):
                    self.repay_word(self.p[i],n)
            else:
                del self.law_weights[i]
        for i,n in list(self.law_bells.items()):
            if self.p[i].alive:
                self.confess_theft(self.p[i],n)
            else:
                del self.law_bells[i]
                self.law_ringing.pop(i,None)
        for i,n in list(self.law_strikes.items()):
            self.pay_wage(i,n)
        for loc,n in list(self.law_heat.items()):
            if self.log[n].delta['until']<=self.day:
                del self.law_heat[loc]
        super().life_month()


def line(book,e):
    if e.kind not in EVENTS:
        return
    i,j,k,d=e.a,e.b,e.kind,e.delta
    N,v=book.name,book.v
    if k=='law_weight':
        return 11,f'За нарушенное слово к ноге {N(i,"g")} приросла гиря'
    if k=='law_drag':
        days=d['days']
        unit='дня' if days%10 in (2,4) and days%100 not in (12,14) else 'дней'
        return 10,f'Из-за гири {N(i)} {v("потерял",i)} в дороге ещё {days} {unit}'
    if k=='law_repay':
        return 12,f'{N(i)} {v("отдал",i)} {N(j,"d")} {coins(d["amount"])}, и гиря рассыпалась'
    if k=='law_grave':
        return 12,f'{N(i)} {v("оставил",i)} долг на могиле {N(j,"g")}, и гиря исчезла'
    if k=='law_bell':
        return 11,f'За кражу чужой славы язык {N(i,"g")} превратился в колокол'
    if k=='law_clang':
        return 10,f'{N(i)} {v("открыл",i)} рот, но вместо слов раздался звон'
    if k=='law_confess':
        if e.affected:
            return 12,f'{N(i)} при людях {v("признал",i)} кражу чужой славы, и голос вернулся'
        return 12,f'{N(i)} {v("открыл",i)} {N(j,"d")} правду о краже славы, и голос вернулся'
    if k=='law_strike':
        return 11,f'После смерти {N(j)} {v("потребовал",j)} от {N(i,"g")} сверхурочные для родни и {v("бросил",j)} работу'
    if k=='law_wage':
        return 12,f'{N(i)} {v("заплатил",i)} {N(e.c,"d")} {coins(d["amount"])}, и забастовка закончилась'
    if k=='law_heat':
        return 9,f'{N(i)} {v("охладил",i)} зерно чарами, а жар из амбара {v("поймал",i)} в кувшин'
    if k=='law_furnace':
        use={'forge':'раздул горн','guard':'усилил охрану','thaw':'растопил лёд'}[d['job']]
        return 11,f'{N(i)} {v("откупорил",i)} кувшин, и жар из амбара {use}'


def audit(w):
    if not hasattr(w,'law_weights'):
        return
    settled=set()
    used=set()
    strikes={}
    drags={}
    for e in w.log[1:]:
        k,d=e.kind,e.delta
        if k=='leg' and d['journey'] in drags:
            journey=d['journey']
            drag=drags[journey]
            first=journey in e.refs
            assert e.a==drag.a
            assert d['days']-d['days_without_weight']==(drag.delta['days'] if first else 0)
        if k=='unbound':
            strikes.pop(e.b,None)
        elif (k=='make' and e.c) or k in ('magic_work','magic_shift','magic_forge','magic_rescue'):
            workers=[e.c] if k=='make' else [z['worker'] for z in d['team'] if z['kind']=='dead']
            for i in workers:
                strike=strikes.get(i)
                if strike:
                    death=w.p[strike.c].death
                    assert death and death<e.id
                    del strikes[i]
        if k not in EVENTS:
            continue
        source=d['source']
        assert 0<source<e.id and source in e.refs
        prior=w.log[source]
        if d['origin_vow']:
            assert d['origin_vow'] in e.refs
        if k=='law_weight':
            assert prior.kind=='broken_word' and (prior.a,prior.b)==(e.a,e.b)
            assert d['amount']==w.log[prior.delta['promise']].delta['amount']
        elif k=='law_drag':
            departure=w.log[next(j for j,t in e.refs.items() if t=='departure')]
            assert departure.kind=='depart' and departure.a==e.a and departure.day==e.day
            assert departure.id not in drags and d['dest']==departure.delta['dest']
            drags[departure.id]=e
            weights=[source]+[j for j,t in e.refs.items() if t=='weight']
            assert all(w.log[j].kind=='law_weight' and w.log[j].a==e.a and j not in settled for j in weights)
            assert d['days']==2*len(weights)
        elif k in ('law_repay','law_grave'):
            assert prior.kind=='law_weight' and (prior.a,prior.b)==(e.a,e.b)
            assert d['amount']==prior.delta['amount'] and source not in settled
            assert e.day>=prior.day+SEASON
            settled.add(source)
        elif k=='law_bell':
            assert prior.kind=='legend_stolen' and d['fact']==prior.delta['fact']
        elif k in ('law_clang','law_confess'):
            assert prior.kind=='law_bell' and prior.a==e.a and source not in settled
            if k=='law_confess':
                assert prior.b==e.b and d['fact']==prior.delta['fact']
                assert e.day>=prior.day+SEASON
                if e.affected:
                    assert len(set(e.affected))==2 and not {e.a,e.b}.intersection(e.affected)
                    assert all(not w.p[i].death or w.p[i].death>e.id for i in e.affected)
                else:
                    assert 'lie' in e.refs.values()
                settled.add(source)
        elif k=='law_strike':
            assert d['shifts']>0 and d['shifts']%3==0 and e.a!=e.c
            assert prior.c==e.b if prior.kind=='make' else any(
                z['worker']==e.b and z['owner']==e.a for z in prior.delta['team'])
            strikes[e.b]=e
        elif k=='law_wage':
            assert strikes.pop(e.b).id==source and e.c==prior.c and e.a==prior.a
            assert d['amount']==prior.delta['amount']==w.d.JOB_PAY
            assert e.day>=prior.delta['due']
        elif k=='law_heat':
            assert prior.why=='preserve' and prior.loc==e.loc
            assert prior.delta['powers']['cold']==d['heat']>=2
        elif k=='law_furnace':
            work=w.log[next(j for j,t in e.refs.items() if t=='work')]
            assert prior.kind=='law_heat' and source not in used and source in work.refs
            assert prior.loc==work.loc==e.loc and prior.delta['until']>work.day
            assert any(v['source']==source and v['worker']==e.a for v in work.delta['team'])
            assert d['job']==work.why and d['job'] in ('thaw','forge','guard')
            used.add(source)
    for i,n in w.law_strikes.items():
        assert i in w.risen and strikes[i].id==n and not w.service_ready(i)
    assert not set(w.law_heat.values()).intersection(used)
