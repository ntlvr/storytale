"""Paid work belongs to the occupation held on the day of delivery.

Market stalls sell ordinary goods to the unnamed population, as for bread and
materials. A named customer pays out of their purse, never out of the market.
"""
from .skills import skilled
from collections import Counter
from dataclasses import replace
from random import Random

from engine.runtime import YEAR
from ..base.gear import Item, TOOLS
from ..data.arts import SPELLS

# What a customer actually buys. The keys are the occupations of this pack.
PRODUCT = dict(
    swine='откорм свиней', fisher='улов', miller='помол зерна', baker='выпечка хлеба',
    forester='заготовка леса', healer='лечение', groom='уход за лошадьми',
    smith='ковка инструментов', weaver='полотно', merchant='торговля товаром',
    singer='выступление', guard='охрана ворот', mage='защитные чары',
    potter='глиняная посуда', mason='каменная кладка', thief='кража', carpenter='плотницкая работа',
    shepherd='выпас скота', scribe='переписка грамот', cook='приготовление еды',
    miner='добыча руды', knight='охрана дорог', tailor='пошив одежды',
    hunter='дичь', alchemist='зелья', armorer='ковка доспехов',
    warrior='охрана обоза', herbalist='лекарственные травы', tracker='поиск следов',
    paladin='защита паломников', necromancer='погребальный обряд', barbarian='военный наём',
)
TOOLS26 = {**TOOLS, 'pottery':'гончарный круг', 'theft':'отмычка', 'necromancy':'ритуальный жезл'}
PERSONAL_TOOLS = dict(swine='кормушка', fisher='сеть', miller='жернов', baker='хлебная лопата',
    shepherd='посох пастуха', cook='котёл', herbalist='серп',
    carpenter='рубанок', tailor='иглы', alchemist='перегонный куб')
ARMED = {'guard','magic','necromancy','hunting'}
# Paid work on a public order requires this craft. An enchanted item can
# still help its owner at no charge, whatever their profession.
PUBLIC = {'forge':{'forging'}, 'repair':{'stone','timber'}, 'mine':{'mining'}}


class Work:
    def __init__(self, seed, **kw):
        self.work_rng = Random(f'work/{seed}')
        self._taxable = Counter()
        self._regular_year = {}
        self._local_sales = Counter()
        self._market_size = {}
        self.queue_rng = Random(f'orders/{seed}')
        super().__init__(seed, **kw)

    def shift_order(self):
        # A stable order by person ID gives the first households a lifelong monopoly.
        queue = list(self.p.values())
        self.queue_rng.shuffle(queue)
        return queue

    def shift_delay(self, x):
        return self.queue_rng.randrange(2,242)

    def can_work(self, x):
        if (x.beast or not x.alive or x.prisoner or self.t-x.born < 60
                or not self.present(x.id) or self.ruler(x.id)
                or self.profession(x) == 'novice'):
            return False
        if skilled(x,'sorcery') and 'magic' in self.scars.get(x.id,()):
            return False
        return not (x.id in self.afflicted and any(
            x.career.trade in d.trade for _,d in self.active_harms(x.id)))

    def paid_escort(self, x):
        return self.can_work(x) and (x.career.trade in ARMED or x.career.trade == 'scout')

    def propose(self, x, z, a, danger, fee):
        # Even a novice can volunteer to help a relative. Only a specialist
        # can be hired as the paid escort, or teach the same trade.
        if fee and not self.paid_escort(z):
            return False,0,0,0,True
        if a.key == 'master' and (not self.can_work(z) or z.job != x.job):
            return False,0,0,0,True
        return super().propose(x,z,a,danger,fee)

    def station(self, x):
        if self.can_work(x):
            return super().station(x)

    def job_pay(self, x):
        if not self.can_work(x):
            return 0
        return super().job_pay(x)

    def practice(self, x, place):
        # Tuition is practice too, but it is not paid work. The previous
        # stage records missed shifts for injuries and curses.
        if self.can_work(x):
            # A parcel with the former trade's tools may arrive after graduation.
            if x.equipment['tool'] and x.equipment['tool'].name != PERSONAL_TOOLS.get(
                    self.profession(x),TOOLS26[x.career.trade]):
                x.equipment['tool'] = self.new_item(x,'tool')
            return super().practice(x, place)

    def trade_year(self, x, g):
        """Only money already earned in the preceding year can be taxed."""
        return self._taxable.pop((self.day//YEAR-1,x.id),0)

    def _income(self, x, amount):
        self._taxable[self.day//YEAR,x.id] += amount

    def regular_shift(self, x, place, trip=None):
        if trip and hasattr(trip,'short_order'):
            vow,required = trip.short_order
            a = self.current.get(x.id)
            if a and a.vow == vow:
                return self._sale(x,place,a.key,trip.refs,adventure=a,needed=required)
            return
        year = self.day//YEAR
        if self._regular_year.get(x.id) == year:
            return
        n = self._sale(x,place,'year')
        if n:
            self._regular_year[x.id] = year
        return n

    def civil(self, x, y, g, act, b, refs):
        if act != 'work':
            return super().civil(x,y,g,act,b,refs)
        n = self._sale(x,x.home,g.key,refs)
        if n:
            self.begin(x,g,n)
            g.last = n

    def earn(self, x, a, required):
        self.subgoal(a,'supplies',needed=required)
        site = self.station(x)
        if site == x.home:
            return self._sale(x,x.home,a.key,adventure=a,needed=required)
        if site is not None and self.depart(x,site,'shift',refs={a.vow:'vow'}):
            self.trips[x.id].short_order = a.vow,required

    def _sale(self, x, place, reason, refs=None, adventure=None, needed=0):
        """Pay after a completed shift. Never pay for missing a shift."""
        c = x.career
        if place != x.home or place is None:
            return
        if x.id in self.afflicted and not self.ruler(x.id) and x.alive and not x.prisoner:
            for n,d in self.active_harms(x.id):
                if c.trade in d.trade:
                    self.action(x,n,'miss_work',trade=c.trade)
                    return
        if self.station(x) != place:
            return
        key = self.profession(x)
        victim = None
        if key == 'thief':
            if self.ban(x.id,'stealth') or self.ban(x.id,'rob'):
                return
            family = set(self.kin(x))
            victims = [self.p[i] for i in self.targets(place)
                       if i != x.id and i not in family and self.adult(self.p[i])
                       and self.p[i].money and i not in x.friends]
            if not victims:
                return
            victim = max(victims,key=lambda z:z.money)
        start = c.shifts
        self.practice(x,place)
        if c is not x.career or c.shifts == start or not self.can_work(x):
            return
        links = dict(refs or {})
        if c.last:
            links.setdefault(c.last,'practice')
        fee = self.job_pay(x)
        # Annual volume varies with local demand and specialisation. An
        # adventure or personal goal only allows one additional small order.
        batches = 1
        if reason == 'year':
            site = self.s[place]
            batches = min(10,3+len(site.people)//5+self.work_rng.randrange(3))
            if c.trade == 'food':
                batches += int(site.crop < len(site.people))
            if c.trade in ('guard','forging') and self.g[site.group].war:
                batches += 2
        if not victim:
            # The village cannot buy limitless batches from the same craft.
            # A small settlement and a crowd of competitors limit sales.
            lot = (self.day//YEAR,place,key)
            capacity = self._market_size.setdefault(lot,max(8,2*len(self.s[place].people)))
            batches = min(batches,max(0,capacity-self._local_sales[lot]))
            self._local_sales[lot] += batches
        data = dict(profession=key,activity=PRODUCT[key],trade=c.trade,rank=c.rank,
                    shifts=c.shifts,batches=batches,rate=fee)
        gain = batches*fee
        if victim:
            # A thief has no wages. A failed attempt makes an enemy.
            chance = (55+c.rank*.35)/100
            roll = self.work_rng.random()
            gain = min(victim.money,gain) if roll < chance else 0
            data.update(chance=chance,roll=roll,stolen=gain,payer_kind='purse',
                        before=(victim.money,x.money),after=(victim.money-gain,x.money+gain))
        else:
            data.update(payer_kind='market',capacity=capacity,sold=self._local_sales[lot])
        data.update(gain=gain,total=x.money+gain)
        b = victim.id if victim else 0
        if adventure:
            n = self.step_of(adventure,'hire',b,refs=links,needed=needed,**data)
        else:
            n = self.record('work',x.id,b,loc=place,why=reason,refs=links,**data)
        if victim:
            victim.spend(gain)
            if not gain:
                self.disgrace(x,self.log[n])
                victim.enemies[x.id] = n
        else:
            self._income(x,gain)
        x.receive(gain,n)
        return n

    def new_item(self, x, slot):
        if self.profession(x) == 'novice':
            return
        if slot == 'tool':
            name = PERSONAL_TOOLS.get(self.profession(x),TOOLS26[x.career.trade])
            return Item(name,1)
        if x.career.trade == 'necromancy' and slot in ('weapon','armor'):
            return Item('посох',1,'magic') if slot == 'weapon' else Item('мантия',1)
        return super().new_item(x,slot)

    def outfit(self, x):
        if x.beast or self.t-x.born < 60:
            return
        if self.profession(x) == 'novice':
            x.equipment['tool'] = None
            return
        # A former smith's hammer does not improve a new trade. A relic
        # already owned stays in the inventory when the job changes.
        trade = x.career.trade
        tool = x.equipment['tool']
        if not tool or tool.name != PERSONAL_TOOLS.get(self.profession(x),TOOLS26[trade]):
            x.equipment['tool'] = self.new_item(x,'tool')
        if not x.equipment['accessory']:
            x.equipment['accessory'] = self.new_item(x,'accessory')
        if trade in ARMED:
            for slot in ('weapon','armor'):
                if not x.equipment[slot]:
                    x.equipment[slot] = self.new_item(x,slot)

    def arm_reason(self, x):
        if self.profession(x) == 'novice':
            return None
        need = self.weapon_need(x)
        if need:
            return 'goal',need[3]
        if x.service and x.oath and self.p[x.service].alive:
            return 'service',x.oath
        if x.career.trade in ARMED and not self.ruler(x.id):
            return 'profession',x.career.last
        return None

    def commission(self, x, smith):
        if (self.profession(x) == 'novice' or smith.career.trade != 'forging'
                or not self.can_work(smith)):
            return
        limit = min(4,1+smith.career.rank//30)
        reason = self.arm_reason(x)
        if reason and not x.equipment['weapon']:
            return 'weapon',Item('меч',1,'physical')
        slots = ['weapon','armor'] if reason else []
        if self.can_work(x):
            slots.append('tool')
        options = [s for s in slots if x.equipment[s] and x.equipment[s].quality < limit]
        if options:
            slot = min(options,key=lambda s:x.equipment[s].quality)
            item = x.equipment[slot]
            return slot,replace(item,quality=item.quality+1)

    def local_needs(self, s, people):
        for need in super().local_needs(s,people):
            if need.job == 'forge':
                reason = self.arm_reason(self.p[need.target])
                if not reason:
                    continue
                need = replace(need,cause=reason[1])
            yield need

    def weapon_need(self, x):
        if self.profession(x) != 'novice':
            return super().weapon_need(x)

    def artisan_for(self, x, product):
        if self.can_work(x):
            return super().artisan_for(x,product)

    def _organ_expert(self, x):
        return self.can_work(x) and super()._organ_expert(x)

    def _surgeon(self, x):
        # Herbalists and alchemists can still prepare medicines.
        return self.profession(x) in ('healer','mage') and self._organ_expert(x)

    def execute_work(self, s, need, group, p, score, alternatives):
        if need.reward:
            if need.job == 'forge' and not self.arm_reason(self.p[need.target]):
                return False
            for part in group:
                owner = self.p[part.owner]
                if owner.beast:
                    continue
                if not self.can_work(owner):
                    return False
                if part.kind == 'grave':
                    if not self.can_bind(owner):
                        return False
                elif part.kind == 'dead':
                    if self.profession(owner) != 'necromancer':
                        return False
                elif part.kind == 'hand':
                    if owner.career.trade not in PUBLIC.get(need.job,()):
                        return False
                elif part.kind in SPELLS and part.cost and self.known_job(owner,'mage'):
                    continue
                elif owner.career.trade != 'magic':
                    return False
        return super().execute_work(s,need,group,p,score,alternatives)

    def settle_order(self, s, need, team, n):
        super().settle_order(s,need,team,n)
        for v in team:
            owner = self.p[v['owner']]
            if not owner.beast:
                v['profession'] = self.profession(owner)
                self._income(owner,v['paid'])
                # The price on the order is not the individual payout. Shares
                # are known only after settlement, not in the event callback.
                self.paid_shift(owner.id, v['paid'])

    record_kinds = {'outfit','magic_forge','join'}

    def after_record(self, e):
        if e.kind == 'join':
            if e.delta['fee']:
                escort = self.p[e.b]
                e.delta['profession'] = self.profession(escort)
                self._income(escort,e.delta['fee'])
            return
        buyer = self.p[e.b if e.kind == 'outfit' else e.c]
        if e.kind == 'outfit':
            smith = self.p[e.a]
            self._income(smith,e.delta['wage'])
            e.delta['maker'] = self.profession(smith)
        reason = (('tool',buyer.career.last) if e.delta.get('slot') == 'tool'
                  else self.arm_reason(buyer))
        if reason:
            e.delta.update(purpose=reason[0],client=self.profession(buyer))
            if reason[1]:
                e.refs[reason[1]] = 'need'


def _monitor(w,e):
    count = w._work_checks
    d = e.delta
    if e.kind in ('work','hire') and d['gain']:
        count['ruler_shifts'] += w.ruler(e.a)
        count['paid_child'] += w.t-w.p[e.a].born < 60
    if e.kind == 'magic_forge' or e.kind == 'outfit' and d['slot'] in ('weapon','armor'):
        x = w.p[e.c if e.kind == 'magic_forge' else e.b]
        cause = (x.career.trade in ARMED and not w.ruler(x.id) or
                 x.service and x.oath and w.p[x.service].alive or w.weapon_need(x))
        count['arms_without_need'] += not cause
    if e.kind in ('magic_forge','magic_work','magic_shift') and d['price']:
        for v in d['team']:
            x = w.p[v['owner']]
            if x.beast:
                continue
            count['magic_paid_roles'] += 1
            count['ruler_services'] += w.ruler(x.id)
            if v['kind'] == 'hand':
                eligible = x.career.trade in PUBLIC.get(e.why,())
            elif v['kind'] == 'dead':
                eligible = x.career.trade == 'necromancy'
            else:
                eligible = x.career.trade == 'magic'
            count['outside_specialty'] += not eligible


def watch_work(w):
    """Snapshot office, profession and need at the transaction, never at year 100."""
    w._work_checks = Counter()
    w._handlers = dict(w._handlers)
    for kind in ('work','hire','magic_forge','magic_work','magic_shift','outfit'):
        handlers = w._handlers.get(kind,())
        if _monitor not in handlers:
            w._handlers[kind] = (*handlers,_monitor)
    return w


def work_metrics(w):
    """All counters compare events. 'unearned' is the old automatic annual pool."""
    count = Counter(dict.fromkeys(('paid_shifts','without_product','thief_wages','thefts',
            'thief_stolen','theft_errors','unearned','smith_shifts','arms_orders',
            'orders_unexplained','paid_magic_orders','annual_shifts','annual_proceeds',
            'failed_thefts'),0))
    if hasattr(w,'_work_checks'):
        for key in ('ruler_shifts','paid_child','arms_without_need','magic_paid_roles',
                    'ruler_services','outside_specialty'):
            count[key] = w._work_checks[key]
    for e in w.log[1:]:
        d = e.delta
        if e.kind in ('work','hire'):
            amount = d['gain']
            thief = d.get('profession') == 'thief' if 'profession' in d else w.d.JOBS[w.p[e.a].job][0] == 'вор'
            count['paid_shifts'] += amount > 0
            count['without_product'] += amount > 0 and not d.get('activity')
            if e.why == 'year':
                count['annual_shifts'] += amount > 0
                count['annual_proceeds'] += amount
            if thief and amount and not d.get('stolen'):
                count['thief_wages'] += 1
            if thief and d.get('stolen') == 0:
                count['failed_thefts'] += 1
            if thief and d.get('stolen'):
                count['thefts'] += 1
                count['thief_stolen'] += amount
                count['theft_errors'] += not (e.b and e.b != e.a and amount == d['stolen'] ==
                    d['before'][0]-d['after'][0] == d['after'][1]-d['before'][1])
            if d.get('activity') == PRODUCT['smith'] and amount:
                count['smith_shifts'] += 1
        if e.kind == 'tax' and 'personal' not in d:
            count['unearned'] += d['gross']
        if e.kind == 'magic_forge' or e.kind == 'outfit' and d['slot'] in ('weapon','armor'):
            count['arms_orders'] += 1
            count['orders_unexplained'] += not (d.get('purpose') or
                                               {'oath','need'}.intersection(e.refs.values()))
        if e.kind in ('magic_work','magic_shift','magic_forge') and d['price']:
            count['paid_magic_orders'] += 1
    return dict(count)
