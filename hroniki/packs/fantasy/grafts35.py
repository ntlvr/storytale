"""Трофей даёт дар. Цена сделки с дьяволом и риск операции независимы."""
from engine.model import because
from engine.runtime import YEAR
from .forms import SHAPES
from .heroes import Hero
from .vocations26 import Craft

OUTCOMES = ('gift', 'partial', 'full', 'death')
MIN_RANK = {'mage': 80, 'healer': 90}
DISFIGUREMENT = 12


def chances(rank):
    # Каждые четыре ступени мастерства уменьшают риск осложнений.
    step = min(5, max(0, (rank-80)//4))
    return (60+2*step, 25-step, 12-step+step//5, 3-step//5)


def resolve(weights, roll):
    if not 0 <= roll < 100:
        raise ValueError(roll)
    for result, width in zip(OUTCOMES, weights, strict=True):
        if roll < width:
            return result
        roll -= width
    raise ValueError(weights)


class Grafts:
    def __init__(self, *args, **kwargs):
        self.partial35 = {}
        self.turned35 = {}
        super().__init__(*args, **kwargs)
        self.original_dragon35 = self.wyrm

    def _surgeon(self, x):
        if x is self.devil:
            return (x.alive and self.day >= x.wake and self.service_ready(x.id)
                    and not x.prisoner and self.present(x.id)
                    and self._physicians.get(x.id) != self.day)
        rank = MIN_RANK.get(self.profession(x))
        return (rank is not None and x.career.rank >= rank
                and not self._recent_wound(x) and x.blocked <= self.t and super()._surgeon(x))

    def surgeons35(self, experts):
        # Приглашают лучшего доступного мастера. Дьявол приходит по призыву.
        available = [x for x in experts if self._surgeon(x)]
        if self.devil and self._surgeon(self.devil):
            available.append(self.devil)
        return available

    def patient35(self, x, organ):
        if organ.kind == 'hoard' and self.p[self.wyrm].alive:
            return False
        if (x.beast or not self.adult(x) or x.id in self.grafts or x.id in self.morphs
                or not self.local(x, x.home) or not self.service_ready(x.id)
                or x.id in self.stone or self.guarding(x)
                or x.id in self.promised or self.commanding23(x.id)):
            return False
        return True

    def candidate35(self, x, organ, surgeon):
        if x.id == surgeon.id or not self.patient35(x, organ):
            return False
        if surgeon is self.devil:
            # Без смеха нельзя расплатиться второй раз. Обещанное уже занято.
            return ('laugh' not in self.scars.get(x.id, {})
                    and not self.ban(x.id, 'speech') and 'voice' not in self.scars.get(x.id, {}))
        return self.local(surgeon, x.home)

    def consent(self, x, o, healer, a):
        key = x.id, o.id, healer.id
        devil = healer is self.devil
        rank = 100 if devil else healer.career.rank
        weights = chances(rank)
        old = self.consents.get(key)
        if old and self.log[old].delta['rank'] == rank:
            return self.log[old].delta['accept']
        risk = 100-weights[0]
        benefit = x.values['adventure'] + 4*x.traits[0] + 25*bool(a)
        if devil:
            benefit -= 15 + x.values['family']//5
        accept, extra = self.graft_choice31(x, healer, benefit, risk)
        self.consents[key] = self.record('graft_choice', x.id, healer.id, why=o.kind,
            refs=because((o.last, 'organ'), (a.vow if a else 0, 'wish')),
            rank=rank, surgeon='devil' if devil else self.profession(healer),
            risk=risk, chances=dict(zip(OUTCOMES, weights)), price='laugh' if devil else '',
            accept=accept, **extra)
        return accept

    def _graft(self, o, healer, *, arrival=0):
        x = self.p[o.owner]
        if (o.used or self._fresh.get(o.id) is not o or x.beast or x.career.rank < 10
                or not self._surgeon(healer) or not self.candidate35(x, o, healer)):
            return
        a = self._organ_intent(x, o.kind)
        if not self.consent(x, o, healer, a):
            return
        choice = self.consents[x.id, o.id, healer.id]
        terms = self.log[choice].delta
        roll = self.rites.randrange(100)
        outcome = resolve(chances(terms['rank']), roll)
        devil = healer is self.devil
        n = o.used = self._organ_event(o, 'organ_graft', x.id, healer.id, why='power',
            refs=because((0 if devil else healer.career.last, 'practice'),
                         (choice, 'consent'), (a.vow if a else 0, 'vow'), (arrival, 'arrival')),
            rank=terms['rank'], surgeon=terms['surgeon'], price=terms['price'],
            risk=terms['risk'], roll=roll, outcome=outcome, cost=None)
        self._fresh.pop(o.id)
        self._physicians[healer.id] = self.day
        if a:
            a.history.append(n)
        if devil:
            healer.wake = self.day + YEAR
            price = self.maim(x, n, terms['price'])
            if self.stage >= 36:
                self.offered.add(x.id)
                self.log[price].delta.update(person=terms['person'])
            if a:
                a.history.append(price)
        if outcome == 'death':
            end = self.record('natural', x.id, why='graft', refs={n:'graft'}, dead=x.id)
            self.die(x, end)
            return n
        self.grafts[x.id] = o.id
        if o.kind == 'troll':
            self._troll_blood.add(x.id)
        if outcome == 'partial':
            self.partial35[x.id] = self.record('disfigured', x.id, why=o.kind,
                refs={n:'graft'}, sign=SHAPES[o.kind].sign, regard=-DISFIGUREMENT)
        elif outcome == 'full':
            self.first_sign(x, o.kind, n)
            m = self.living_forms[x.id]
            m.changed = self.form_fact(m, 'form_change', x.id, anchors=(), wild=True)
            self.become35(x, m)
        return n

    def regard(self, i, j):
        base = super().regard(i, j)
        return base - DISFIGUREMENT if j in self.partial35 and i != j else base

    def can_judge(self, z, x, y):
        return (not z.beast and not self.transformed(z)
                and super().can_judge(z, x, y))

    def may_cast(self, x):
        return not x.beast and super().may_cast(x)

    def liability(self, e):
        if e.b in self.turned35:
            return 'monster'
        return super().liability(e)

    def instinct(self, x, m):
        # Превращённый живёт по календарю своего вида, без второй вылазки.
        if x.id not in self.turned35:
            super().instinct(x, m)

    def become35(self, x, m):
        i, n = x.id, m.changed
        self.turned35[i] = n
        if i in self.current:
            self.close(self.current[i], 'changed', n)
        if i in self.captain:
            self.leave(self.p[self.captain[i]], i, 'change', n)
        for member in list(self.teams.get(i, ())):
            self.leave(x, member, 'change', n)
        for g in x.goals:
            if not g.end:
                g.cancelled = True
        for student, lesson in list(self.lessons.items()):
            if lesson.tutor == i:
                self._interrupt(self.p[student], n)
        for j, body in list(self.risen.items()):
            if body.owner == i:
                self.release_body(j, n, 'career')
        self.active.pop(i, None)
        self.s[x.home].people.pop(i)
        house = self.room33.pop(i, 0)
        if house:
            self.houses33[house].family.discard(i)
        self.displaced33.pop(i, None)
        self.haven33.pop(i, None)
        if x.spouse:
            self.p[x.spouse].spouse = 0
            x.spouse = 0
        x.service = x.oath = x.order = x.reign = 0
        x.career = Craft(x.career.folk, None, '', 0, entry=n)
        x.hero = Hero()
        x.dream, x.beast = '', m.kind
        for z in self.p.values():
            if z.service == i:
                z.service = z.oath = 0
        for group in self.g.values():
            if group.ruler == i:
                self.succeed(group, x, n, [k for k in x.children
                    if self.p[k].alive and not self.p[k].beast])
        if m.kind == 'hoard':
            self.beasts.append(i)
            self.wyrm, self.nest = i, x.home
            x.skills = [13, 7, 5, 2]
            x.wake = self.t + 1
        occupied = self.lairs.get(x.home)
        self.awaken(x, source=n)
        if occupied and self.lairs.get(x.home) == i:
            self.lairs[x.home] = occupied
            if m.kind == 'spider':
                dest = next((a for a in self.s[x.home].links if a not in self.lairs), None)
                if dest is not None:
                    self.depart(x, dest, 'relocate', refs={n:'change'})
