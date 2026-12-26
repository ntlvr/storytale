from dataclasses import dataclass, field
from engine.model import Resident


@dataclass
class Person(Resident):
    service: int = 0
    oath: int = 0
    master: int = 0
    capture: int = 0
    beast: str = ''
    goods: dict = field(default_factory=dict)
    bulletin: int = 0                          # услышанный приказ своего двора
    wake: int = 0
    hurt: int = 0
    reign: int = 0
    food: int = 0
    school: int = 0
    freed: int = 0
    estate: int = 0
    equipment: dict = field(default_factory=lambda: dict.fromkeys(('weapon','armor','accessory','tool')))
    reserve_weapon: object = None


@dataclass
class Site:
    id: int
    food: int
    wall: int
    # Стена запирает конкретное ребро. Проверяется при вычислении пути.
    gate: tuple
    group: int
    links: list = field(default_factory=list)
    people: dict = field(default_factory=dict)
    breach: int = 0
    crop: int = 0
    famine: int = 0


@dataclass
class Group:
    id: int
    ruler: int
    seat: int
    rivals: list
    treasury: int = 25
    office: int = 0
    war: int = 0
    enemy: int = 0
    wage: int = 0
