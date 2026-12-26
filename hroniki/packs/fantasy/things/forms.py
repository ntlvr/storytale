"""Тело меняется у существующего жителя. У него остаются родня, враги и цели."""
from dataclasses import dataclass
from engine.model import because
from engine.runtime import YEAR, SEASON
from ..telling.guild_reader import coins


@dataclass(frozen=True)
class Shape:
    title: str
    sign: str
    power: int
    appetite: str


SHAPES = {
    "hoard": Shape("драконом", "под кожей проступила золотая чешуя", 10, "gold"),
    "troll": Shape("троллем", "под кожей зашевелились камни", 5, "toll"),
    "basilisk": Shape("василиском", "в зеркале вместо глаз блестели два камня", 6, "gaze"),
    "spider": Shape("гигантским пауком", "из пальцев потянулась паутина", 4, "web"),
    "firebird": Shape("жар-птицей", "в волосах загорелись перья", 5, "fire"),
    "lich": Shape("личом", "перестало биться сердце", 4, "soul"),
}
EVENTS = set("form_sign form_change form_mercy form_take form_still form_burn form_life "
             "form_challenge form_end".split())


@dataclass
class Body:
    kind: str
    sign: int
    past: dict
    changed: int = 0
    last: int = 0
    next_day: int = 0
    spared: bool = False
    anchors: tuple = ()


class FormMixin:
    def __init__(self, seed, **kw):
        self.morphs = {}
        self.living_forms = {}
        super().__init__(seed, **kw)

    def graft_received(self, x, kind, n):
        if kind in SHAPES:
            self.first_sign(x, kind, n)

    def first_sign(self, x, kind, n):
        if x.beast or not x.alive or x.id in self.morphs:
            return
        if kind == "hoard" and (self.p[self.wyrm].alive or
                any(m.kind == kind for m in self.living_forms.values())):
            return
        past = self.snapshot(x)
        sign = self.record("form_sign", x.id, why=kind, refs={n:"trigger"},
                           trade=past["trade"], rank=past["rank"], vow=past["vow"])
        m = Body(kind, sign, past, last=sign, next_day=self.day + SEASON)
        self.morphs[x.id] = self.living_forms[x.id] = m

    def form_fact(self, m, kind, i, j=0, proof=0, **delta):
        refs = because((m.last,"previous"), (m.sign,"change"), (proof,"proof"))
        blow = delta.pop("refs_blow",0)
        if blow:
            refs[blow] = "blow"
        n = self.record(kind, i, j, why=m.kind, refs=refs, sign=m.sign, **delta)
        m.last = n
        return n

    def life_month(self):
        super().life_month()
        if self.day % SEASON:
            return
        # Носитель власти над мёртвыми сам переступает черту на шестом теле.
        if self.lord and len(self.legion) >= 6 and self.lord not in self.morphs:
            self.first_sign(self.p[self.lord], "lich", max(self.legion.values()))
        for i,m in list(self.living_forms.items()):
            x = self.p[i]
            if self.day < m.next_day or x.prisoner or not self.present(i):
                continue
            if not m.changed:
                if m.kind == "lich" and (self.lord != i or len(self.legion) < 6):
                    continue
                if m.kind == "lich":
                    # Жизнь связана с первым войском, новых якорей не будет.
                    m.anchors = tuple(self.legion)
                m.changed = self.form_fact(m, "form_change", i, anchors=m.anchors)
                arc = self.current.get(i)
                if arc:
                    arc.history.append(m.changed)
            if m.kind != "lich":
                self.instinct(x, m)
            m.next_day = self.day + 3*YEAR

    def instinct(self, x, m):
        people = [self.p[j] for j in self.targets(x.home) if j != x.id and self.t-self.p[j].born >= 64]
        # Снимок дня превращения неизменен, но родство и любовь возникают и позже.
        family = set(self.kin(x))
        loved, origin = self.loves.get(x.id, (0,0))
        def relationship(z):
            if z.id in x.children:
                return "child", 0
            if z.id == x.spouse:
                return "spouse", self.pledged.get(x.id,0)
            if z.id == loved:
                return "beloved", origin
            if z.id in family:
                return "family", 0
            return self.relation(m.past,z.id)

        close = ("child", "family", "spouse", "beloved", "helper", "friend")
        appetite = SHAPES[m.kind].appetite
        if appetite == "fire":
            if x.money and any(z.hurt and self.t-self.log[z.hurt].t < 8 for z in people):
                z = min((z for z in people if z.hurt and self.t-self.log[z.hurt].t < 8),
                        key=lambda z:(z.id not in m.past["family"] and z.id not in family and z.id!=loved, z.hurt))
                cost = min(x.money, 3*self.d.JOB_PAY)
                self.form_fact(m, "form_burn", x.id, z.id, z.hurt, cost=cost)
                x.spend(cost)
                z.hurt = 0
                z.friends[x.id] = x.friends[z.id] = m.last
            return
        # Узнав близкого, чудовище один раз отказывается от самой вылазки.
        if not m.spared:
            for z in people:
                relation, proof = relationship(z)
                if relation in close:
                    self.form_fact(m, "form_mercy", x.id, z.id, proof, relation=relation)
                    m.spared = True
                    return
        # Наиболее богатый или опасный человек может оказаться из прежней семьи.
        if appetite in ("gold", "toll"):
            people = sorted((z for z in people if z.money), key=lambda z:-z.money)
        else:
            people.sort(key=lambda z:(z.id not in m.past["grudges"], -self.strength(z)))
        for z in people:
            relation, proof = relationship(z)
            if relation in close:
                continue
            if appetite in ("gold", "toll"):
                cost = min(z.money, (8 if appetite=="gold" else 2)*self.d.JOB_PAY)
                n = self.form_fact(m, "form_take", x.id, z.id, stolen=cost)
                z.spend(cost)
                x.receive(cost,n)
                self.aim(z,"recover",x.id,0,n,65)
            else:
                if z.blocked > self.t:
                    continue
                z.blocked = self.t + (2 if appetite=="gaze" else 1)
                n = self.form_fact(m, "form_still", x.id, z.id, until=z.blocked)
            z.enemies[x.id] = n
            if not self.ruler(x.id) and z.traits[0]+z.traits[3] >= 9:
                g = self.aim(z, "hunt", x.id, 0, n, 65)
                if g:
                    challenge = self.form_fact(m, "form_challenge", z.id, x.id)
                    self.consider(z, "hunt", challenge, 38, g)
            return

    def strength(self, x):
        total = super().strength(x)
        m = self.living_forms.get(x.id)
        return total + SHAPES[m.kind].power if m and m.changed else total

    def power_refs(self, x):
        refs = super().power_refs(x)
        m = self.living_forms.get(x.id)
        if m and m.changed:
            refs[m.changed] = "body"
        return refs

    def remembered(self, x, source=0, reason="age"):
        m = self.living_forms.get(x.id)
        if (m and m.changed and m.kind=="lich" and x.id==self.lord and self.legion
                and not self.means(x,"death")):
            # Ни одно тело не даёт двух спасений. Родного лич оставляет напоследок.
            remaining = [j for j in m.anchors if j in self.legion]
            if not remaining:
                return super().remembered(x, source, reason)
            j = min(remaining, key=lambda i:i in m.past["family"])
            raised = self.legion.pop(j)
            return self.form_fact(m,"form_life",x.id,j,raised, cause=reason,
                                  refs_blow=source, saved=x.id, left=len(remaining)-1)
        return super().remembered(x, source, reason)

    def die(self, y, n, killer=None):
        m = self.living_forms.pop(y.id, None)
        super().die(y, n, killer)
        if m:
            self.form_fact(m, "form_end", y.id, killer.id if killer else 0, n,
                           changed=bool(m.changed))


def line(book, e):
    if e.kind not in EVENTS:
        return
    a,b,k,d = e.a,e.b,e.kind,e.delta
    N,V = book.name,book.v
    x = N(a)
    shape = SHAPES[e.why]
    if k == "form_sign":
        return 9, f"У {N(a,'g')} {shape.sign}"
    if k == "form_change":
        if e.why=="lich":
            pronoun = "неё" if book.w.p[a].female else "него"
            return 13, f"{x} {V('стал',a)} личом. Бойцы первого войска теперь умирали вместо {pronoun}"
        return 13, f"{x} {V('стал',a)} {shape.title}"
    if k == "form_mercy":
        female = book.w.p[b].female
        relation = dict(spouse="жену" if female else "мужа", beloved="любимую" if female else "любимого",
                        child="дочь" if female else "сына", family="родственницу" if female else "родича",
                        friend="подругу" if female else "друга", helper="благодетельницу" if female else "благодетеля")
        return 12, f"{x} {V('узнал',a)} {relation[d['relation']]} {N(b,'a')} и никого не {V('тронул',a)}"
    if k == "form_take":
        return 11, f"{x} {V('отобрал',a)} у {N(b,'g')} {coins(d['stolen'])}"
    if k == "form_still":
        return 12, f"{x} " + (f"{V('обратил',a)} {N(b,'a')} в камень на полгода" if e.why=="basilisk"
                               else f"{V('опутал',a)} {N(b,'a')} паутиной на три месяца")
    if k == "form_challenge":
        return 11, f"{x} {V('объявил',a)} охоту на {N(b,'a')}"
    if k == "form_burn":
        return 12, f"{x} {V('исцелил',a)} {N(b,'a')}, спалив {coins(d['cost'])}"
    if k == "form_life":
        return 13, f"Вместо {N(a,'g')} в прах {('рассыпалась' if book.w.p[b].female else 'рассыпался')} {N(b)} из мёртвого войска"
    if k == "form_end":
        if b:
            return 13, f"{N(b)} {V('убил',b)} {N(a,'a')}"
        proof = next(j for j,role in e.refs.items() if role=="proof")
        cause = book.w.log[proof]
        why = dict(age=" от старости", plague=" от чумы", hunger=" от голода").get(cause.why,"") if cause.kind=="natural" else ""
        return 12, f"{x} " + ("умерла" if book.w.p[a].female else "умер") + why


def audit(w):
    used = set()
    for i,m in getattr(w, "morphs", {}).items():
        assert m.past["person"] == i
        if i in getattr(w,"turned35",{}):
            assert w.p[i].beast==m.kind and m.changed==w.turned35[i]
        else:
            assert not w.p[i].beast
        assert w.p[i].alive == (i in w.living_forms)
        if m.changed:
            assert m.sign < m.changed <= m.last
            if m.kind == "hoard":
                assert 0 < w.p[getattr(w,"original_dragon35",w.wyrm)].death < m.sign
    for e in w.log[1:]:
        if e.kind == "form_life":
            assert e.b not in used and any(w.log[j].kind=="dead_rise" and w.log[j].b==e.b for j in e.refs)
            assert e.b in w.morphs[e.a].anchors
            used.add(e.b)
