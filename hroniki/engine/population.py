"""Малый мир из данных пакета. Обитатели, места, знакомство и доход."""
from types import SimpleNamespace
from .model import Resident, Career
from .runtime import Simulation


class Community(Simulation):
    def populate(self):
        d, r = self.d, self.r
        self.s = {i: SimpleNamespace(people={}) for i in range(len(d.PLACES))}
        pools = [list(pool) for pool in d.NAMES]
        for pool in pools:
            r.shuffle(pool)
        for loc, site in self.s.items():
            for job, (trade, spec) in enumerate(d.JOBS.items()):
                if len(spec["skills"]) != len(d.SKILLS):
                    raise ValueError(f"Проверьте число навыков у профессии {trade}")
                for _ in range(spec["count"]):
                    i = len(self.p) + 1
                    female = bool(i % 2)
                    age = r.randint(20, 61)
                    x = Resident(i, -4*age, loc, job, tuple(r.randrange(10) for _ in range(4)),
                                 r.choice(d.QUIRKS), r.choice(d.DREAMS), r.choice(d.FEARS),
                                 female, 0, list(spec["skills"]), loc)
                    x.title = spec["titles"][female]
                    x.name = pools[female].pop() if pools[female] else f"№{i}"
                    x.career = Career(d.GROUP, trade, min(90, (age-18)*2))
                    x.salary = spec["income"]
                    x.receive(r.randint(1, 8) * x.salary)
                    self.p[i] = x
                    site.people[i] = 1
            for i in site.people:
                others = [j for j in site.people if j != i]
                if others:
                    j = r.choice(others)
                    self.p[i].friends[j] = self.p[j].friends[i] = 0
        return self

    def targets(self, loc):
        return [i for i in self.s[loc].people if self.p[i].alive and not self.p[i].prisoner]

    def month_start(self):
        for x in self.p.values():
            if x.alive:
                x.receive(x.salary)
                x.spend(min(x.money, self.d.EXPENSE))
                x.career.shifts += 1
                if x.career.shifts % 3 == 0:
                    x.career.rank = min(100, x.career.rank+1)


def build(seed, data):
    pop = data["population"]
    for key in data["without"]:
        pop["JOBS"].pop(key)
    return Community(seed, SimpleNamespace(**pop)).populate()


def names(w):
    return SimpleNamespace(names={i: x.name for i, x in w.p.items()})


def stories(w, names):
    return ()
