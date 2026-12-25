"""Состояние одного мира. Правила и словарь подключаются снаружи."""
from collections import Counter
from random import Random
from heapq import heappop, heappush
from .model import Asset, Event, Goal

MONTH=30
SEASON=3*MONTH
YEAR=4*SEASON


def date(day):
    return f'{day%MONTH+1:02}.{day%YEAR//MONTH+1:02}.{day//YEAR+1:03}'


class Inventory:
    """Отдельный реестр для каждого оборота вещей, с собственными номерами."""
    def __init__(self):
        self.goods = {}
        self.counts = Counter()

    def transfer(self,lot,y,n):
        if lot.used or not y.alive:
            raise ValueError("Невозможная передача")
        lot.owner,lot.last=y.id,n
        lot.receipt=0

    def issue(self,kind,x,n,parent=0):
        lot=Asset(len(self.goods)+1,kind,x.id if x else 0,n,n,parent)
        self.goods[lot.id]=lot
        self.counts[kind]+=1
        return lot


class Simulation(Inventory):
    daily_log = True

    def __init__(self, seed, data):
        self.d, self.seed, self.r, self.t = data, seed, Random(seed), 0
        self.p, self.s, self.g = {}, {}, {}
        self.log, self.goals = [None], []
        super().__init__()
        self.hits = Counter()
        self.day = self.serial = 0
        self.queue = []
        self.systems = {}

    def run(self):
        for month in range(self.d.YEARS * 12):
            first = month * MONTH
            self.day, self.t = first, first // SEASON
            self.advance(first)
            self.month_start()
            for system in self.systems.values():
                system.month()
            self.advance(first + MONTH - 1)
        return self

    def month_start(self):
        pass

    def record(self, k, a, b=0, c=0, *, why, refs=None, loc=None, many=(), **delta):
        n = len(self.log)
        refs = dict(refs or {})
        if loc is None:
            loc = self.p[a or b].home
        if refs and (min(refs) <= 0 or max(refs) >= n):
            raise ValueError("Ссылка на отсутствующее событие")
        self.log.append(Event(n, self.t, loc, k, a, b, c, why, refs, delta, list(many)))
        if self.daily_log:
            self.log[n].day = self.day
        self.hits[k] += 1
        return n

    def begin_goal(self,x,k,b,c,n,val):
        for g in x.goals:
            if g.key==k and g.b==b and g.c==c and not (g.cancelled or g.end):
                return
        g=Goal(x.id,k,b,c,n,x.level,val)
        x.goals.append(g)
        self.goals.append(g)
        return g

    def finish(self,x,g,n,lost=False):
        if g and not g.end:
            g.end,g.final,g.lost=n,x.level,lost

    def kin(self,x):
        # Порядок важен при равных правах. set не управляет случайным выбором.
        p,me=self.p,x.id
        order=[x.spouse,*x.children,*x.parents]
        for j in x.parents:
            order.extend(p[j].children)
        return [i for i in dict.fromkeys(order) if i and i!=me and p[i].alive]

    def schedule(self,days,callback,*args):
        assert days>0
        self.serial+=1
        heappush(self.queue,(self.day+days,self.serial,callback,args))

    def advance(self,until):
        while self.queue and self.queue[0][0]<=until:
            self.day,_,callback,params=heappop(self.queue)
            self.t=self.day//SEASON
            callback(*params)
        self.day=until
        self.t=until//SEASON
