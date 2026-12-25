"""Розыск использует сведения свидетелей и вещественные доказательства."""
from dataclasses import dataclass, field
from engine.model import because
from engine.packages import System, Story


@dataclass
class Case:
    crime: int
    goal: object
    trace: object
    facts: list = field(default_factory=list)
    status: str = ""


class Plugin(System):
    requires = ("theft",)
    events = ("case.open", "case.silence", "case.statement", "case.found",
              "case.miss", "case.verdict", "case.return", "case.cost")

    def __init__(self, world, config, key):
        super().__init__(world, config, key)
        self.source = world.systems["theft"]
        self.cases = []
        self.skill = world.d.SKILLS.index(config["skill"]) if "skill" in config else None
        if not any(getattr(x, "career", None) and x.career.trade in config["trades"]
                   for x in world.p.values()):
            raise ValueError("В этом мире нет специалистов для розыска")
        if config["fee"] <= 0 or not config["trades"]:
            raise ValueError("Для расследования нужны специалисты и цена экспертизы")

    def month(self):
        w = self.w
        for n, trace in self.source.today:
            e = w.log[n]
            available = [w.p[i] for i in w.targets(e.loc) if i not in (e.a,e.b,e.c)
                         and w.t-w.p[i].born >= 72 and w.p[i].career.trade in self.cfg["trades"]]
            if not available:
                continue
            x = max(available, key=lambda z: z.career.rank + self.r.randrange(35))
            m = w.record("case.open", x.id, e.b, why="complaint", refs={n:"loss"})
            goal = w.begin_goal(x, "case.recover", e.b, 0, m, 70)
            case = Case(n, goal, trace, [m])
            self.cases.append(case)
            w.schedule(self.r.randint(2, 9), self.inquire, case)

    def inquire(self, case):
        w, r = self.w, self.r
        e = w.log[case.crime]
        x = w.p[case.goal.owner]
        local = w.targets(e.loc)
        able = x.id in local and x.alive
        if able and e.c in local:
            z = w.p[e.c]
            seen, origin = z.known["theft", e.id]
            protect = seen in w.kin(z) or seen in z.friends
            claim = seen
            if z.odd == "silent" or (protect and z.traits[1] >= 5 and z.odd != "honest"):
                claim = 0
            elif z.odd != "honest" and (protect or r.random() < .19):
                others = [i for i in local if i not in (x.id, e.b, seen, z.id)
                          and w.t-w.p[i].born >= 72]
                if others:
                    claim = r.choice(others)
            n = w.record("case.statement" if claim else "case.silence", z.id, x.id, claim,
                         why="loyalty" if protect else "witness",
                         refs={origin:"seen", case.goal.start:"inquiry"})
            case.facts.append(n)
            if claim:
                x.known["theft", e.id] = (claim, n)

        fee = self.cfg["fee"]
        if able and x.money >= fee and (("theft", e.id) not in x.known or r.random() < .68):
            funds = x.spend(fee)
            lot = case.trace
            attention = 0 if self.skill is None else (x.skills[self.skill] - 4) * .025
            success = lot and r.random() < min(.98, .42 + x.career.rank/180 + attention)
            if self.skill is not None:
                x.learn(self.skill, "examine", hard=bool(success))
            refs = {j:"funds" for j in funds if j}
            refs[case.goal.start] = "inquiry"
            if success:
                refs[lot.source] = "sample"
                maker = w.log[lot.source].a
                n = w.record("case.found", x.id, maker, why="examine", refs=refs,
                             trace=lot.kind, exhibit=lot.id, fee=fee)
                self.source.traces.transfer(lot, x, n)
                x.known["theft", e.id] = (maker, n)
            else:
                n = w.record("case.miss", x.id, why="examine", refs=refs, fee=fee)
            case.facts.append(n)
        w.schedule(3, self.decide, case)

    def decide(self, case):
        w = self.w
        e = w.log[case.crime]
        x, victim = w.p[case.goal.owner], w.p[e.b]
        local = w.targets(e.loc)
        # Устанавливаем подозреваемого только по доступным сыщику фактам.
        suspect, proof = x.known.get(("theft", e.id), (0,0))
        reason = "charge"
        if not suspect:
            reason = "unknown"
        elif x.id not in local or suspect not in local or victim.id not in local:
            reason = "absent"
            suspect = 0
        elif w.log[proof].kind == "case.statement" and x.traits[0] < 3:
            reason = "doubt"
            suspect = 0
        n = w.record("case.verdict", x.id, suspect, victim.id, loc=e.loc,
                     why=reason,
                     refs=because((case.goal.start,"inquiry"), (proof,"basis"),
                                  *((j,"review") for j in case.facts[1:] if j != proof)))
        case.facts.append(n)
        case.status = "open" if not suspect else "solved" if suspect == e.a else "wrong"
        w.finish(x, case.goal, n, lost=case.status != "solved")
        if suspect:
            payer = w.p[suspect]
            amount = min(payer.money, e.delta["amount"])
            funds = payer.spend(amount)
            refs = {j:"funds" for j in funds if j}
            refs[n] = "verdict"
            m = w.record("case.return", suspect, victim.id, why=case.status, refs=refs,
                         amount=amount, owing=e.delta["amount"]-amount)
            victim.receive(amount, m)
            payer.enemies[x.id] = m
            victim.known["theft", e.id] = (suspect, n)
        else:
            m = w.record("case.cost", victim.id, x.id, why="loss", loc=e.loc, refs={n:"verdict"})
        case.facts.append(m)

    def stories(self, names):
        from .case_words import cards
        for case in self.cases:
            if case.status:
                yield Story("investigation", case.goal.owner, case.status,
                            cards(self.w, case, names.names, self.source.cfg["unit"]))
