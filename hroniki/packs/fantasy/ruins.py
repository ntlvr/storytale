"""Экспедиции на общей карте. Следы пропавшего отряда доступны следующему."""
from dataclasses import dataclass, replace
from random import Random

from .guild_reader import coins
from engine.model import because
from .parties import capacity
from .travel import Trip, YEAR

ADVENTURES=set('map_found echo_map make_key read_runes lock_open descent buried search_party '
               'pulled_out trail_end guardian_wakes vault_open divide_gold heirloom relic_found '
               'empty_vault camp dig_out'.split())
PLACES=('храм','подземелье','развалины')
# Что умеет читать и решать персонаж, зависит от ремесла.
RIDDLES=(('Что без языка повторяет слова?','эхо','song'),
         ('Что растёт, когда отнимают землю?','яма','mining'),
         ('Что исчезает при свете?','тьма','magic'),
         ('Что хранит чужие слова без памяти?','письмо','letters'))
ARTIFACTS=('Янтарный глаз','Северный ветер','Осколок зари','Полуденный колокол','Сердце утёса',
           'Лунный рог','Камень грозы','Дар глубин','Песочные часы','Чёрный лотос',
           'Перо бури','Звёздный компас','Дубовый щит','Кубок памяти','Огненный венец')

RUINS=(9,15)       # сколько древних мест в мире


@dataclass
class Ruin:
    place: int
    kind: str
    treasure: int
    difficulty: int
    opened: int=0
    lock: int=0
    guardian: int=0
    trace: int=0
    buried: int=0


@dataclass
class Antique:
    name: str
    effect: str
    place: int
    owner: int=0
    last: int=0


class ExplorationMixin:
    def __init__(self,seed,**kwargs):
        self.exploring=Random(938171+seed)
        self.ruins={}
        self.antiques={}
        self.below={}
        self.routes_known={}
        super().__init__(seed,**kwargs)
        r=self.exploring
        # Отдельный клад на каждом месте. Награда не рождается при каждом посещении.
        # Сколько руин, что в них лежит и что оно умеет, у каждого мира своё.
        for name in r.sample(ARTIFACTS,r.randint(*RUINS)):
            place=r.choice([i for i in self.s if i not in self.ruins])
            self.ruins[place]=Ruin(place,r.choice(PLACES),r.randint(12,55)*self.d.JOB_PAY,r.randint(8,16))
            self.antiques[place]=Antique(name,r.choice(('lore','might','path')),place)
        self.original_gold=sum(site.treasure for site in self.ruins.values())

    def antique_power(self,i,effect):
        return any(t.owner==i and t.effect==effect for t in self.antiques.values())

    def strength(self,x):
        return super().strength(x)+3*self.antique_power(x.id,'might')

    def power_refs(self,x):
        refs=super().power_refs(x)
        refs.update({t.last:'antique' for t in self.antiques.values() if t.owner==x.id and t.effect=='might'})
        return refs

    def die(self,y,n,killer=None):
        # Одна реликвия может попасть к детям героя или остаться в месте его гибели.
        heir=next((i for i in (*y.children,*self.kin(y)) if self.p[i].alive),0)
        super().die(y,n,killer)
        self.below.pop(y.id,None)
        for origin,item in self.antiques.items():
            if item.owner!=y.id:
                continue
            extra={}
            place=y.home
            if hasattr(self,'accessible_heir'):
                place=self.log[n].loc
                item.owner=self.accessible_heir(y,n)
                extra=dict(claim=item.owner or heir,sealed=self.log[n].kind=='sealed_inside')
            else:
                item.owner=heir if heir and self.p[heir].alive else 0
            item.place=self.p[item.owner].home if item.owner else place
            item.last=self.record('heirloom',y.id,item.owner,why='explore',loc=place,
                refs={item.last:'antique',n:'dead'},ruin=origin,artifact=item.name,heir=item.owner,**extra)

    def _map_reader(self,place,rescue=0):
        # Карты находят жители соседних областей. Сигналы из-под завала
        # слышны только на месте. Сначала откликается близкий пропавшего.
        around=[place] if rescue else [*self.s[place].links,place]
        candidates=[]
        lost=self.log[rescue].a if rescue else 0
        for node in around:
            for i in self.targets(node):
                x=self.p[i]
                if (x.simple or i in self.current or i in self.captain or self.t-x.born<64
                        or self.ruler(i) or self.guarding(x) or (i,place,rescue) in self.routes_known):
                    continue
                affinity=100*(lost in self.kin(x) or lost in x.friends) if lost else 0
                interest=x.values['adventure']+x.values['knowledge']//3
                talent=x.career.rank//3 if x.career.trade in ('letters','magic','scout','mining') else 0
                candidates.append((interest+affinity+talent+self.exploring.randrange(20),i))
        if candidates:
            return self.p[max(candidates)[1]]

    def find_map(self,x,site,rescue=0):
        old=site.trace
        kind='search_party' if rescue else 'echo_map' if old else 'map_found'
        n=self.record(kind,x.id,self.log[rescue].a if rescue else 0,why='explore',
            refs=because((rescue or old,'rescue' if rescue else 'origin')),
            ruin=site.place,place=site.kind,artifact=self.antiques[site.place].name,
            rescue=rescue,difficulty=site.difficulty)
        self.routes_known[x.id,site.place,rescue]=n
        self.consider(x,'explore',n,67 if rescue else 48)

    def life_month(self):
        if self.day%360==180:
            for origin,item in self.antiques.items():
                if item.owner or not item.last:
                    continue
                if hasattr(self,'recover_antique'):
                    self.recover_antique(origin,item)
                    continue
                finder=next((self.p[i] for i in self.targets(item.place)
                             if self.p[i].career.trade in ('scout','mining') and self.p[i].career.rank>=40),None)
                if finder:
                    item.owner=finder.id
                    item.last=self.record('relic_found',finder.id,why='explore',refs={item.last:'antique'},
                                          ruin=origin,artifact=item.name)
        # Два сезона между новыми находками в начале века, далее реже.
        if self.day%(180 if self.day<720 else 720)==0:
            available=[s for s in self.ruins.values() if not s.opened and not s.buried]
            if available:
                site=self.exploring.choice(available)
                x=self._map_reader(site.place)
                if x:
                    self.find_map(x,site)
        for s in self.ruins.values():
            if s.buried and (self.day-self.log[s.buried].day)%90==60:
                x=self._map_reader(s.place,s.buried)
                if x:
                    self.find_map(x,s,s.buried)
        super().life_month()

    def decide(self,x):
        a=self.current.get(x.id)
        if a and a.key=='explore' and not x.prisoner and not x.food:
            self.wakeup(x)
            return
        return super().decide(x)

    def land(self,trip,reason=''):
        if trip.action!='explore':
            return super().land(trip,reason)
        # Конечный пункт служит лагерем. Участники остаются там до исхода.
        super().land(replace(trip,origin=trip.dest),reason)
        a=self.current.get(trip.actor)
        if a and a.key=='explore' and a.vow in trip.refs and not reason:
            self.step_of(a,'camp',refs={trip.last:'road'},ruin=trip.dest)

    def pursue(self,a):
        super().pursue(a)
        if a.key!='explore' or a.end or self.day%30:
            return
        x=self.p[a.owner]
        if x.id in self.trips or x.prisoner or not x.alive:
            return
        clue=self.log[a.cause].delta
        site=self.ruins[clue['ruin']]
        rescue=clue['rescue']
        age=self.day-self.log[a.vow].day
        if age>4*YEAR or self.guarding(x):
            return self.close(a,'withdrawn')
        if self.routes_known.get((x.id,site.place,rescue))!=a.cause:
            return self.close(a,'baffled')
        # Вербовка, цена пути и дорожные события общие с прочими отрядами.
        if a.plan not in ('dig','descend') and x.home!=site.place:
            days,path=self.itinerary(x,x.home,site.place,'foot')
            if not path:
                self.subgoal(a,'passage',place=site.place)
                return
            cost=self.provisions(x,days)+self.d.JOB_PAY
            if self.budget(x)<cost:
                self.earn(x,a,cost)
                return
        if a.plan not in ('dig','descend'):
            team=self.teams[x.id]
            limit=min(capacity(x),1+int(site.difficulty>=13))
            if len(team)<limit and (not team or self.strength(x)<site.difficulty):
                before=a.failures
                if self.recruit(x,a,site.difficulty) or a.failures>before:
                    return
            a.plan='dig' if rescue else 'descend'
        if x.home!=site.place:
            if self.depart(x,site.place,'explore',refs={a.vow:'vow',a.cause:'map'}):
                a.spent+=self.log[self.trips[x.id].start].delta['paid']
            elif x.money<self.d.JOB_PAY:
                self.earn(x,a,self.d.JOB_PAY)
            return
        party=[x]+[self.p[i] for i in self.teams.get(x.id,()) if self.can_help(self.p[i],x)
                   and self.p[i].alive and not self.p[i].prisoner and not self.guarding(self.p[i])]
        if rescue:
            return self._dig(a,site,party,rescue)
        if site.buried:
            return self._dig(a,site,party,site.buried)
        if site.opened:
            n=self.step_of(a,'empty_vault',self.log[site.opened].a,refs={site.opened:'result'},ruin=site.place)
            return self.close(a,'emptied',n)
        if not self._unlock(a,site,party):
            return
        self._descend(a,site,party)

    def _unlock(self,a,site,party):
        if site.lock:
            return True
        if site.kind=='храм':
            # Шифр на двери требует знания рун. Подсказки копятся при ошибках,
            # а однажды прочитанную надпись могут использовать и другие.
            question,answer,trade=RIDDLES[site.place%len(RIDDLES)]
            def lore(z):
                return (z.values['knowledge']//10+z.skills[1]+
                        (z.career.rank//5 if z.career.trade in ('letters','magic','song',trade) else 0)
                        +9*self.antique_power(z.id,'lore'))
            reader=max(party,key=lore)
            level=lore(reader)+a.failures*2
            ok=level>=site.difficulty
            proof=self.step_of(a,'read_runes',reader.id,ruin=site.place,level=level,
                               difficulty=site.difficulty,solved=ok,question=question,answer=answer if ok else '')
            if not ok:
                a.failures+=1
                site.trace=proof
                if a.failures>=3:
                    self.close(a,'baffled',proof)
                return False
        elif site.kind=='подземелье':
            smith=next((self.p[i] for i in self.targets(site.place) if i!=a.owner and
                        self.p[i].career.trade=='forging' and self.p[i].career.rank>=25 and self.can_work(self.p[i])),None)
            x=party[0]
            price=self.d.JOB_PAY*(1 if smith else 3)
            if self.budget(x)<price:
                self.earn(x,a,price)
                return False
            x.spend(price)
            a.spent+=price
            proof=self.step_of(a,'make_key',smith.id if smith else 0,ruin=site.place,cost=price)
            if smith:
                smith.receive(price,proof)
        else:
            return True
        site.lock=self.step_of(a,'lock_open',refs={proof:'key'},ruin=site.place)
        return True

    def _warden(self,a,site,source):
        # Подчиняется общим лимитам бестиария, включая отдых вида и занятые логова.
        if site.guardian or site.place in self.lairs:
            return
        for species in ('basilisk','spider','wood_spirit'):
            beast=self.settle(species,site.place,source)
            if beast:
                beast.skills[1]+=3
                site.guardian=beast.id
                wake=self.dangers[beast.id].last
                self.step_of(a,'guardian_wakes',beast.id,ruin=site.place,refs={wake:'origin'})
                return

    def _descend(self,a,site,party):
        x=party[0]
        if self.budget(x)<self.d.JOB_PAY:
            self.earn(x,a,self.d.JOB_PAY)
            return
        x.spend(self.d.JOB_PAY)
        a.spent+=self.d.JOB_PAY
        skill=max((z.career.rank//8 if z.career.trade in ('mining','scout','stone') else 0)
                  +5*self.antique_power(z.id,'path') for z in party)
        risk=max(8,min(75,site.difficulty*4-5*(len(party)-1)-2*skill))
        roll=self.exploring.randrange(100)
        n=self.step_of(a,'descent',refs=because((site.lock,'key')),many=[z.id for z in party],
                       ruin=site.place,skill=skill,cost=self.d.JOB_PAY,risk=risk,roll=roll)
        if site.kind=='храм' or self.exploring.random()<.5:
            self._warden(a,site,n)
        if roll<risk:
            return self._bury(a,site,party,n)
        self._take_vault(a,site,party,n)

    def _take_vault(self,a,site,party,source):
        assert not site.opened and site.treasure>0
        amount=site.treasure
        item=self.antiques[site.place]
        n=self.step_of(a,'vault_open',refs={source:'origin'},ruin=site.place,
                       artifact=item.name,amount=amount)
        site.opened=n
        site.treasure=0
        item.owner=a.owner
        item.last=n
        x=party[0]
        x.receive(amount,n)
        share=amount//len(party)
        for z in party[1:]:
            x.spend(share)
            m=self.step_of(a,'divide_gold',z.id,refs={n:'split'},vault=n,paid=share)
            z.receive(share,m)
            self.change(x.id,z.id,15,m)
            self.pledges[self.teams[x.id][z.id].join]='paid'
        self.close(a,'done',n)

    def _bury(self,a,site,party,source):
        trapped=[z.id for z in party]
        n=self.step_of(a,'buried',refs={source:'origin'},ruin=site.place,many=trapped)
        site.buried=site.trace=n
        duration=self.exploring.randint(180,450)
        for z in party:
            # Обычная занятость в пути исключает бой, работу и сделки на поверхности.
            j=self.record('depart',z.id,why='underground',refs={n:'origin'},dest=site.place,lot=0,
                          mode='foot',route=(site.place,site.place),estimate=duration,paid=0,subsidy=0)
            self.trips[z.id]=Trip(z.id,site.place,'underground',0,None,{},site.place,'foot',
                                  j,j,(site.place,site.place),self.day+duration)
            self.below[z.id]=n
        self.schedule(duration,self._emerge,n,0)

    def _dig(self,a,site,party,buried):
        if site.buried!=buried:
            n=self.step_of(a,'trail_end',refs={buried:'rescue'},ruin=site.place)
            return self.close(a,'vanished',n)
        if self.log[buried].day==self.day:
            return
        labour=sum(1+int(z.career.trade in ('mining','stone','timber')) for z in party)
        n=self.step_of(a,'dig_out',refs={buried:'rescue'},ruin=site.place,labour=labour)
        a.failures+=labour
        if a.failures>=site.difficulty//4:
            self._emerge(buried,n)

    def _emerge(self,buried,rescuer):
        old=self.log[buried]
        site=self.ruins[old.loc]
        if site.buried!=buried:
            return []
        site.buried=0
        escaped=[]
        for i in old.affected:
            if self.below.get(i)!=buried:
                continue
            self.below.pop(i)
            z=self.p[i]
            trip=self.trips.pop(i)
            self.record('arrive',i,why='underground',refs={trip.last:'road'},journey=trip.start,
                        dest=z.home,days=self.day-old.day,reason='')
            if (not rescuer and not self.means(z,'death') and self.exploring.random()<.4
                    and not (hasattr(self,'debt_guard') and self.debt_guard(z,buried))):
                m=self.record('natural',i,why='hunger',refs={buried:'cause'},dead=i)
                self.die(z,m)
            else:
                escaped.append(i)
                self.pickup(z)
                self.wakeup(z)
        a=self.current.get(old.a)
        if rescuer:
            saviour=self.current[self.log[rescuer].a]
            proof=self.step_of(saviour,'pulled_out' if escaped else 'trail_end',escaped[0] if escaped else 0,
                         refs={buried:'rescue',rescuer:'origin'},ruin=site.place,many=escaped)
            self.close(saviour,'done' if escaped else 'vanished',proof)
        if a and a.key=='explore' and a.vow in old.refs:
            x=self.p[a.owner]
            if x.alive:
                if not rescuer:
                    proof=self.step_of(a,'pulled_out',refs={buried:'origin'},many=escaped,ruin=site.place)
                self.close(a,'missing',proof)
            else:
                self.close(a,'dead',x.death)
        return escaped

    def follow(self,a):
        super().follow(a)
        if a.key=='explore':
            site=self.ruins[self.log[a.cause].delta['ruin']]
            item=self.antiques[site.place]
            e=self.log[a.after]
            e.delta.update(ruin=site.place,artifact=item.name,possessor=item.owner,
                           guardian=site.guardian if site.guardian in self.dangers else 0,
                           vault=site.opened,missing=site.buried)
            if item.last:
                e.refs.setdefault(item.last,'antique')
            rescue=self.log[a.cause]
            if rescue.kind=='search_party':
                person=self.p[rescue.b]
                e.delta.update(sought=person.id,safe=person.alive and person.id not in self.below,
                               victim_dead=person.death,victim_cell=person.prisoner)
                e.refs.update(because((person.death,'dead'),(person.capture,'cell')))



def adventure_intro(book):
    c,h,v=book.c,book.h,book.v
    title=book.r.role(book.hero,0)
    if c.kind=='search_party':
        return f'Услышав стук под землёй, {title} {h} {v("мечтал")} спасти {book.name(c.b,"a")}'
    reason='По следам пропавших' if c.kind=='echo_map' and book.w.log[next(iter(c.refs))].kind=='buried' else 'Получив карту,'
    place=c.delta['place']
    return f'{reason} {title} {h} {v("мечтал")} исследовать {place} и найти «{c.delta["artifact"]}»'


def adventure_line(book,e):
    h,v,N=book.h,book.v,book.name
    k,d,j=e.kind,e.delta,e.b
    if k=='camp':
        return 4,f'{h} {v("разбил")} лагерь в краю «{book.w.d.PLACES[e.loc]}»'
    if k=='make_key':
        if j:
            return 9,f'{N(j)} {v("выковал",j)} ключ от подземелья за {coins(d["cost"])}'
        return 8,f'{h} {v("купил")} ключ от подземелья за {coins(d["cost"])}'
    if k=='read_runes':
        if d['solved']:
            return 10,f'На двери храма — «{d["question"]}» {N(j)} {v("ответил",j)} «{d["answer"]}»'
        return 6,f'{N(j)} не {v("смог",j)} прочитать руны на двери'
    if k=='descent':
        return 7,f'{h} {v("отдал")} {coins(d["cost"])} за факелы и верёвки'
    if k=='guardian_wakes':
        return 12,f'{h} {v("разбудил")} древнего стража. На волю вырвался {N(j)}'
    if k=='buried':
        return 15,('Обвал отрезал путь наверх. Весь отряд пропал под землёй' if len(e.affected)>1
                   else f'Обвал отрезал путь наверх. {h} {v("пропал")} под землёй')
    if k=='dig_out':
        return 9,f'{N(e.a)} {v("начал",e.a)} разбирать завал'
    if k=='heirloom' and j:
        return 8,f'{N(j)} {v("унаследовал",j)} реликвию «{d["artifact"]}»'
    if k=='relic_found':
        return 8,f'{N(e.a)} {v("нашёл",e.a) if not book.w.p[e.a].female else "нашла"} потерянную реликвию «{d["artifact"]}»'
    return None


def adventure_outcome(book):
    h,v,N=book.h,book.v,book.name
    e=book.proof
    if e.kind=='vault_open':
        return f'{h} {v("достал")} из сокровищницы «{e.delta["artifact"]}» и {coins(e.delta["amount"])}'
    if e.kind=='pulled_out' and book.a.status=='missing':
        if e.b:
            return f'{N(e.a)} {v("вытащил",e.a)} {N(book.hero,"a")} из-под завала'
        return f'{h} {v("пробил")} выход наружу, оставив сокровища под землёй'
    if e.kind=='pulled_out' and e.b:
        return f'{h} {v("спас")} {N(e.b,"a")} из-под завала'
    if e.kind=='empty_vault':
        return f'{N(e.b)} {v("забрал",e.b)} сокровища раньше {N(book.hero,"g")}'
    if book.a.status=='baffled':
        return 'Двери храма так и остались закрыты'
    if book.a.status=='withdrawn':
        return f'{h} {v("оставил")} поиски'
    if book.a.status=='vanished':
        return 'Под обломками уже никого не было'
    if e.kind=='natural' and e.why=='hunger' and any(book.w.log[j].kind=='buried' for j in e.refs):
        return f'{h} {v("погиб")} от голода под завалом'
    return None


def adventure_after(book):
    d=book.tail.delta
    h,v,N=book.h,book.v,book.name
    if d.get('sought'):
        i=d['sought']
        when='Год спустя' if book.tail.day-book.w.log[book.a.end].day>=YEAR else 'К концу века'
        if d['victim_dead']:
            return f'{when} {N(i,"g")} уже не было в живых'
        if d['victim_cell']:
            return f'{when} {N(i)} в плену у {N(d["victim_cell"],"g")}'
        if d['safe']:
            return f'{when} {N(i)} на свободе'
        return f'{when} {N(i)} всё ещё под землёй'
    if book.proof.kind=='vault_open':
        if not d['alive']:
            if d['possessor'] and d['possessor']!=book.hero:
                return f'После смерти {N(book.hero,"g")} реликвия досталась {N(d["possessor"],"d")}'
            return None
        paid=[e for e in book.events if e.kind=='divide_gold' and e.a==book.hero]
        if paid:
            whom=N(paid[0].b,'d') if len(paid)==1 else 'спутникам'
            return f'Из клада {h} {v("отдал")} {whom} {coins(sum(e.delta["paid"] for e in paid))}'
        if d['guardian']:
            return f'Страж пережил экспедицию. На свободе остался {N(d["guardian"])}'
        if d['possessor']==book.hero:
            return f'У {N(book.hero,"g")} осталась реликвия «{d["artifact"]}»'
    if d['vault'] and d['vault']>book.a.end:
        who=book.w.log[d['vault']].a
        return f'Позже {N(who)} {v("забрал",who)} сокровища'
    if d['missing']:
        return 'Под завалом по-прежнему оставались люди'
    if not d['vault']:
        return f'Реликвия «{d["artifact"]}» осталась под землёй'
    return None


def audit_adventures(w):
    seen=set()
    paid={}
    gold=0
    assert len(w.antiques)==len({t.name for t in w.antiques.values()})
    for e in w.log[1:]:
        k=e.kind
        if k not in ADVENTURES:
            continue
        d=e.delta
        if k=='vault_open':
            site=d['ruin']
            assert site not in seen and e.loc==site
            assert w.ruins[site].opened==e.id and not w.ruins[site].treasure
            assert w.antiques[site].name==d['artifact']
            seen.add(site)
            gold+=d['amount']
            paid[e.id]=0
        elif k=='divide_gold':
            source=d['vault']
            assert source in e.refs and w.log[source].a==e.a
            paid[source]+=d['paid']
            assert 0<paid[source]<w.log[source].delta['amount']
        elif k=='guardian_wakes':
            assert w.p[e.b].beast and any(w.log[j].kind=='awaken' for j in e.refs)
        elif k=='search_party':
            assert w.log[d['rescue']].kind=='buried' and d['rescue'] in e.refs
        elif k=='descent':
            assert e.loc==d['ruin'] and e.a in e.affected
            if w.ruins[e.loc].kind!='развалины':
                assert any(w.log[j].kind=='lock_open' for j in e.refs)
    assert sum(s.treasure for s in w.ruins.values())+gold==w.original_gold
    for i,n in w.below.items():
        assert w.trips[i].action=='underground' and i in w.log[n].affected and w.p[i].alive
    for place,item in w.antiques.items():
        assert not item.owner or (w.p[item.owner].alive and place in seen)
        assert bool(item.last)==bool(w.ruins[place].opened)
