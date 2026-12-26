"""Гражданская жизнь. Место ночлега, постоянный двор и присяга могут различаться."""
from collections import Counter
from engine.model import because


def marriage_kin(people, x, y):
    """Живые и умершие. Все прямые предки, в боковых линиях до двоюродных."""
    def ancestors(person):
        parents = set(person.parents) - {0}
        near = parents | {i for p in parents for i in people[p].parents if i}
        all_ids = near.copy()
        todo = list(near - parents)
        while todo:
            for i in people[todo.pop()].parents:
                if i and i not in all_ids:
                    all_ids.add(i)
                    todo.append(i)
        return near, all_ids

    nx, ax = ancestors(x)
    ny, ay = ancestors(y)
    return x.id == y.id or x.id in ay or y.id in ax or bool(nx & ny)


def new_domicile(log, e):
    """В Travel.land после успешного выезда на службу человек остаётся при дворе.
    Присяга без такого выезда сама по себе означает только смену подданства.
    """
    if e.kind == 'move':
        return e.delta['dest']
    if e.kind == 'marry':
        return e.loc
    if e.kind == 'serve' and any(
            log[n].kind == 'arrive' and log[n].why == 'serve' and log[n].a == e.a
            and tag == 'arrival' for n, tag in e.refs.items()):
        return e.loc
    if e.kind == 'arrive' and e.why == 'return' and 'ban' in log[e.delta['journey']].refs.values():
        return e.loc


class Civic:
    def __init__(self, seed, **kw):
        self.vacant_plots = {}       # участок -> запись об отсутствии наследника
        super().__init__(seed, **kw)

    def add(self, *args, **kw):
        x = super().add(*args, **kw)
        x.domicile = x.home          # home служит текущей точкой и на каждом шаге пути
        x.plots = {}                 # покупка -> последний переход права
        return x

    def unrelated(self, x, y):
        return super().unrelated(x, y) and not marriage_kin(self.p, x, y)

    def seat(self, group, x, y, n, why):
        old = group.ruler
        result = super().seat(group, x, y, n, why)
        # Потеря одной короны не означает утрату всех остальных.
        if old and old != x.id:
            self.p[old].reign = max((g.office for g in self.g.values() if g.ruler == old), default=0)
            for subject in self.p.values():
                if subject.clan == group.id and subject.service == old:
                    subject.service = subject.oath = 0
        return result

    def change_subject(self, x, realm, n, why):
        if x.clan == realm:
            return
        old, oath = x.clan, x.oath
        x.clan = realm
        x.bulletin = 0
        if x.service and x.service != self.g[realm].ruler:
            x.service = x.oath = 0
        self.record('citizenship', x.id, self.g[realm].ruler, why=why,
                    loc=x.domicile, refs=because((n,'cause'), (oath,'former_oath')),
                    old=old, realm=realm)

    record_kinds = {'land', 'move', 'marry', 'serve', 'annex', 'conquer', 'arrive'}

    def after_record(self, e):
        if e.kind in ('annex','conquer'):
            place = e.delta.get('site', e.loc)
            realm = e.delta['realm']
            self.s[place].group = self.provinces[place].realm = realm
            self.routes.clear()
            # Уехавший на ярмарку остаётся подданным дома. Гость не присягает.
            for x in self.p.values():
                if x.alive and not x.beast and x.domicile == place:
                    self.change_subject(x, realm, e.id, 'annex')
            return
        x = self.p[e.a]
        if e.kind == 'land':
            x.plots[e.id] = e.id
            return
        dest = new_domicile(self.log,e)
        if e.kind == 'serve':
            realm = self.service_realm(x, e.b)
            if dest is not None:
                x.domicile = dest
            e.delta['realm'] = realm.id
            self.change_subject(x, realm.id, e.id, 'serve')
        elif dest is not None and dest != x.domicile:
            x.domicile = dest
            self.change_subject(x, self.s[dest].group, e.id, 'move')

    def service_realm(self, x, lord):
        # У одного правителя может быть два трона.
        for realm in (x.clan, self.s[x.domicile].group):
            if self.g[realm].ruler == lord:
                return self.g[realm]
        return self.crown(self.p[lord]) if lord else None

    def offer(self, x):
        super().offer(x)
        # Изгнаннику доступна служба у соседнего двора. Смена происходит
        # лишь в случае принятия присяги и не при отправке предложения.
        if (x.id not in self.outcasts or x.service or x.prisoner or
                not self.adult(x) or self.ruler(x.id)):
            return
        ban = self.outcasts[x.id]
        if any(g.key == 'serve' and g.start == ban for g in x.goals):
            return
        offers = [g for g in self.g.values() if g.ruler and g.id != x.clan and
                  g.ruler != self.log[ban].b and g.ruler not in x.enemies]
        if offers:
            realm = min(offers,key=lambda g:self.distance(x, self.p[g.ruler].home))
            self.aim(x,'serve',realm.ruler,0,ban,50)

    def can_judge(self, z, x, y):
        return (z.id not in (x.id,y.id) and self.adult(z) and z.home == x.home
                and not z.prisoner and self.present(z.id))

    def court_officer(self, x, y):
        realm = self.g[self.s[x.home].group]
        if realm.ruler and self.can_judge(self.p[realm.ruler],x,y):
            return realm.ruler
        # Тот же местный орден, что принимает обычные прошения.
        return next((i for i in self.targets(x.home) if self.p[i].order
                     and self.can_judge(self.p[i],x,y)),0)

    def trial(self, x, y, g, judge, news):
        if self.can_judge(judge,x,y):
            return super().trial(x,y,g,judge,news)

    def hearing(self, judge, x, y):
        if self.can_judge(judge,x,y):
            return super().hearing(judge,x,y)

    def finish(self, x, g, n, lost=False):
        if n and self.log[n].kind == 'verdict' and not self.log[n].delta['proven']:
            lost = True
        super().finish(x, g, n, lost)

    def transfer_plot(self, x, y, plot, event):
        del x.plots[plot]
        # Для прежних потребителей estate — один участок, который можно продать.
        x.estate = next(reversed(x.plots), 0)
        if y:
            y.plots[plot] = event
            y.estate = plot
        else:
            self.vacant_plots[plot] = event

    def leave_plots(self, x, heir, n, reason='dead'):
        for plot, title in list(x.plots.items()):
            m = self.record('plot_inherit' if heir else 'plot_vacant', heir, x.id,
                            why='estate', loc=self.log[plot].loc, plot=plot,
                            refs={n:reason,title:'title'})
            self.transfer_plot(x, self.p.get(heir), plot, m)

    def household_income(self, x, age):
        # Сезонные заработки оплачены в день работы. Ренту выдаёт земля.
        pass

    def residents(self, g):
        return [x for x in self.p.values()
                if x.alive and not x.beast and self.s[x.domicile].group == g.id]

    def collect(self, g):
        personal, plots = Counter(), Counter()
        gross = 0
        for x in self.residents(g):
            if x.prisoner or self.t-x.born < 60 or self.ruler(x.id):
                continue
            income = self.trade_year(x, g)
            gross += income
            due = income//4 + max(0, x.money-income-2*self.price(x,'land'))//50
            paid = min(self.budget(x),due)
            if paid:
                x.spend(paid)
                personal[x.id] = paid
        # Участок остаётся в своём селении после переезда или наследования.
        for x in self.p.values():
            if not x.alive or not x.plots:
                continue
            for plot, title in x.plots.items():
                loc = self.log[plot].loc
                if self.s[loc].group != g.id:
                    continue
                rent = self.d.RENT
                duty = rent//4
                m = self.record('plot_rent',x.id,g.ruler,why='estate',loc=loc,
                                refs=because((title,'title'),(g.office,'crown')),
                                realm=g.id,plot=plot,rent=rent,tax=duty,net=rent-duty)
                x.receive(rent-duty,m)
                plots[x.id] += duty
        payments = dict(personal + plots)
        before = g.treasury
        g.treasury += sum(payments.values())
        self.tax_log[g.id] = self.record('tax',g.ruler,why='levy',loc=g.seat,
            refs=because((g.office,'title')),realm=g.id,gross=gross,payments=payments,
            personal=dict(personal),plots=dict(plots),total=sum(payments.values()),
            before=before,after=g.treasury)
        # Жалованье только из действующей казны. Если престолов несколько,
        # оплата содержания идёт из одной казны, как и военный заказ.
        king = self.p[g.ruler]
        if self.crown(king) is g and g.treasury:
            amount = min(self.d.SERVICE_PAY,g.treasury)
            g.treasury -= amount
            m = self.record('crown_income',king.id,why='office',loc=g.seat,
                            refs=because((g.office,'title'),(self.tax_log[g.id],'treasury')),
                            realm=g.id,amount=amount,balance=g.treasury)
            king.receive(amount,m)


def civic_metrics(w):
    """Факты журнала для обеих версий. Платёж проверяем на дату налога.

    Владельца земли восстанавливаем по последнему завоеванию любой из двух
    карт. Место жительства меняется при переезде, свадьбе, присяге и высылке,
    но не при каждом переходе в пути. Ренту проверяем по месту покупки.
    """
    m = Counter(dict.fromkeys("""
        weddings kin_weddings plot_purchases lost_plots plot_inheritances
        heir_plot_erased verdicts captive_judges minor_judges unproven
        poaching_trials poaching_captive poaching_minor
        unproven_won unproven_vows_done stale_titles tax_payments tax_wrong_land
        plot_taxes plot_tax_wrong_land citizenship_annex citizenship_move
        citizenship_serve crown_stipends crown_paid
    """.split(), 0))
    p, log = w.p, w.log
    home = {i:x.home for i,x in p.items()}
    for e in reversed(log[1:]):
        if e.kind == 'leg':
            home[e.a] = e.delta['origin']
        elif e.kind == 'born':
            home[e.c] = e.loc
    borders, thrones, captive, purchased = {}, {}, set(), set()
    ended = {g.end:g for g in w.goals if g.end}
    for e in log[1:]:
        k, d = e.kind, e.delta
        if k == 'census':
            borders[e.loc] = d['realm']
        elif k in ('annex','conquer'):
            borders[d.get('site', e.loc)] = d['realm']
        elif k in ('move','serve','marry','arrive'):
            dest = new_domicile(log,e)
            if dest is not None:
                home[e.a] = dest
            if k == 'marry':
                m['weddings'] += 1
                m['kin_weddings'] += marriage_kin(p,p[e.a],p[e.b])
        elif k == 'tax':
            for i in d.get('personal',d['payments']):
                m['tax_payments'] += 1
                m['tax_wrong_land'] += borders[home[i]] != d['realm']
        elif k == 'plot_rent':
            m['plot_taxes'] += 1
            m['plot_tax_wrong_land'] += borders[log[d['plot']].loc] != d['realm']
        elif k == 'citizenship':
            m['citizenship_'+e.why] += 1
        elif k == 'crown_income':
            m['crown_stipends'] += 1
            m['crown_paid'] += d['amount']
        elif k == 'crown':
            thrones[d['realm']] = e.a
        elif k == 'win':
            for n, tag in e.refs.items():
                title = log[n]
                if tag == 'title' and title.kind == 'crown':
                    m['stale_titles'] += thrones.get(title.delta['realm']) != title.a
        elif k == 'land':
            purchased.add(e.id)
        elif k == 'plot_inherit':
            m['plot_inheritances'] += 1
        elif k in ('stone','capture'):
            captive.add(d['prisoner'])
        elif k == 'revive':
            captive.discard(e.a)
        elif k == 'poaching':
            m['poaching_trials'] += 1
            m['poaching_captive'] += e.b in captive
            m['poaching_minor'] += e.t-p[e.b].born < 72
        elif k == 'verdict':
            m['verdicts'] += 1
            m['captive_judges'] += e.c in captive
            m['minor_judges'] += e.t-p[e.c].born < 72
            if not d['proven']:
                m['unproven'] += 1
                if e.id in ended and not ended[e.id].lost:
                    m['unproven_won'] += 1
        elif k == 'reckoning' and d['status'] == 'done':
            m['unproven_vows_done'] += any(role == 'result' and log[n].kind == 'verdict'
                                            and not log[n].delta['proven'] for n,role in e.refs.items())
        if d.get('free'):
            captive.discard(d['free'])
    if hasattr(w,'vacant_plots'):
        held = [plot for x in p.values() for plot in x.plots] + list(w.vacant_plots)
        assert len(set(held)) == len(held)
        assert all(x.estate == next(reversed(x.plots), 0) for x in p.values())
    else:
        # Старые журналы не писали передачу земли без монет. Восстанавливаем
        # первого наследника на дату смерти по тому же порядку родства.
        held = [x.estate for x in p.values() if x.estate]
        _old_estates(w,m)
    m['plot_purchases'] = len(purchased)
    m['lost_plots'] = len(purchased.difference(held))
    return dict(m)


def _old_estates(w, metrics):
    owners, spouses = {}, {}
    deaths = {x.death:x for x in w.p.values() if x.death}
    for i,x in w.p.items():
        if i <= w.initial_named and x.parents:
            a,b = x.parents
            spouses[a],spouses[b] = b,a
    for e in w.log[1:]:
        if e.kind == 'marry':
            spouses[e.a],spouses[e.b] = e.b,e.a
        elif e.kind == 'land':
            owners[e.a] = e.id
        elif e.kind == 'sell_estate':
            owners[e.b] = owners.pop(e.a)
        if e.id not in deaths:
            continue
        x = deaths[e.id]
        spouse = spouses.pop(x.id,0)
        spouses.pop(spouse,None)
        if x.id not in owners:
            continue
        order = [*x.children,spouse,*x.parents]
        for parent in x.parents:
            order.extend(w.p[parent].children)
        heir = next((i for i in order if i and i != x.id and
                     (not w.p[i].death or w.p[i].death > e.id)),0)
        if heir:
            metrics['plot_inheritances'] += 1
            metrics['heir_plot_erased'] += heir in owners
            owners[heir] = owners.pop(x.id)
    assert owners == {i:x.estate for i,x in w.p.items() if x.estate}
