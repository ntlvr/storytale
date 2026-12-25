"""Общая память симуляции. Никаких ссылок на поиск или на русские фразы.
Время — целые сезоны от 0. Везде передаём номера, даже при смене должности.
Ноль зарезервирован для природы / отсутствия лица или предшественника.
"""
from dataclasses import dataclass, field
from collections import Counter


@dataclass
class Event:
    id: int
    t: int
    loc: int
    kind: str
    a: int
    b: int
    c: int
    why: str
    refs: dict             # номер -> каким образом факт участвовал
    delta: dict            # именованные изменения и параметры данной операции
    affected: list         # кроме трёх ролей, например всё население


@dataclass
class Goal:
    owner: int
    key: str
    b: int                 # адресат или противник
    c: int                 # например тот, ради кого действует спасатель
    start: int
    level: int
    value: int
    first: int = 0         # первая попытка служит отметкой реального выбора
    end: int = 0
    final: int = 0
    lost: bool = False
    cancelled: bool = False
    last: int = 0          # неудача, из-за которой ищем иной способ
    tries: int = 0


@dataclass
class Resident:
    id: int
    born: int
    home: int
    job: int
    traits: tuple          # смелость, верность, жадность, мстительность, 0–9
    odd: str
    dream: str
    fear: str
    female: bool
    money: int
    skills: list
    clan: int
    parents: tuple = ()
    children: list = field(default_factory=list)
    spouse: int = 0
    friends: dict = field(default_factory=dict)  # человек -> событие дружбы
    enemies: dict = field(default_factory=dict)
    debts: dict = field(default_factory=dict)    # кредитор -> (сумма, выдача)
    prisoner: int = 0
    death: int = 0
    alive: bool = True
    goals: list = field(default_factory=list)
    known: dict = field(default_factory=dict)    # жертва -> (подозреваемый, источник)
    reports: dict = field(default_factory=dict)  # (тема, ID) -> принятая версия
    xp: list = field(default_factory=list)
    seen: Counter = field(default_factory=Counter)
    level: int = 1
    blocked: int = 0
    moved: int = 0

    purse: list = field(default_factory=list)

    def __post_init__(self):
        if not self.xp:
            self.xp=[0]*len(self.skills)

    def receive(self,amount,source=0):
        """Однородные поступления лежат в кошельке в порядке получения.
        Обычные мелкие доходы объединены, журнал хранит значимые передачи."""
        self.money+=amount
        if amount:
            self.purse.append([amount,source])

    def spend(self,amount):
        """Тратятся старые деньги. Возвращает долю каждого события,
        действительно попавшую в платёж. Ноль — старт или фоновый доход."""
        assert 0<=amount<=self.money
        self.money-=amount
        used=Counter()
        while amount:
            lot=self.purse[0]
            value=min(lot[0],amount)
            amount-=value
            lot[0]-=value
            used[lot[1]]+=value
            if not lot[0]:
                self.purse.pop(0)
        return dict(used)

    def learn(self, skill, action, hard=False, loss=False):
        """Порог 5. Новый опыт даёт 3, трудность и потеря ещё по 2.
        Делитель квадратичный: повтор обычно даёт 0, максимум 1.
        Важна пара навык/задача, а не личность очередного соперника.
        """
        times = self.seen[skill,action]
        self.seen[skill,action] += 1
        self.xp[skill] += (3 + 2*hard + 2*loss)//(times+1)**2
        while self.xp[skill] >= 5:
            self.level += 1
            self.xp[skill] -= 5
            self.skills[skill] += 1


def chance(a,b):
    """В обе стороны остаётся риск. При двух нулях никто не сильнее."""
    p = a*a/(a*a+b*b) if a or b else .5
    return min(.95,max(.002,p))


def because(*links):
    """В журнал не попадают пустые факты начального мира."""
    return {n: reason for n,reason in links if n}


@dataclass
class Career:
    folk: str
    trade: str
    rank: int
    last: int = 0
    shifts: int = 0


@dataclass
class Asset:
    id: int
    kind: str
    owner: int
    source: int
    last: int
    parent: int = 0
    used: int = 0
    equipped: bool = False
    receipt: int = 0


@dataclass
class Life:
    owner: int
    key: str
    cause: int
    vow: int
    intensity: int
    goal: object = None
    history: list = field(default_factory=list)
    spent: int = 0
    end: int = 0
    after: int = 0
    status: str = ''
    plan: str = ''
    failures: int = 0
