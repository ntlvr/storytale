"""Кража может произойти и в мире без розыска. Потеря денег реальна."""
from engine.packages import System
from engine.runtime import Inventory


class Plugin(System):
    events = ("theft.take", "theft.trace")

    def __init__(self, world, config, key):
        super().__init__(world, config, key)
        if not config["traces"] or not 0 <= config["rate"] <= 1 or config["minimum"] <= 0:
            raise ValueError("Проверьте частоту, сумму и следы краж")
        self.traces = Inventory()
        self.today = []

    def month(self):
        self.today.clear()
        w, r, minimum = self.w, self.r, self.cfg["minimum"]
        for loc in w.s:
            if r.random() >= self.cfg["rate"]:
                continue
            local = [w.p[i] for i in w.targets(loc) if w.t-w.p[i].born >= 72]
            tempted = [x for x in local if x.odd != "honest" and
                       (x.money < minimum*3 or x.traits[2] >= 7)]
            if not tempted:
                continue
            x = r.choice(tempted)
            targets = [y for y in local if y != x and y.money >= 2*minimum
                       and (y.id not in x.friends or x.traits[1] < 4)]
            if not targets:
                continue
            y = r.choice(targets)
            amount = min(y.money//2, minimum*r.randint(1, 6))
            observers = [z.id for z in local if z not in (x,y)]
            witness = r.choice(observers) if observers and r.random() < .8 else 0
            funds = y.spend(amount)
            crime = w.record("theft.take", x.id, y.id, witness,
                             why="need" if x.money < 3*minimum else "greed",
                             refs={n:"funds" for n in funds if n}, amount=amount)
            x.receive(amount, crime)
            if witness:
                w.p[witness].known["theft", crime] = (x.id, crime)
            # Улика получает свой номер и источник. До обнаружения она лежит на месте.
            trace = None
            if r.random() < .85:
                kind = r.choice(self.cfg["traces"])
                n = w.record("theft.trace", x.id, why="contact", refs={crime:"origin"}, trace=kind)
                trace = self.traces.issue(kind, None, n)
            self.today.append((crime, trace))
