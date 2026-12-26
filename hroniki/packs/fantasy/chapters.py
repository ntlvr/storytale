"""Сборка мира фэнтези: из каких частей он состоит и в каком порядке.

Зачем модуль. Мир один. Его поведение разложено по классам-частям, каждая
отвечает за свою тему и дополняет соседей через super(). Раньше здесь лежали
сорок с лишним «этапов», и старые версии мира можно было запустить рядом с
новой. Теперь старые версии живут только в истории git, см. START.md.

Порядок важен. Часть, стоящая выше, спрашивает и поправляет ту, что ниже:
сначала село и вещи, потом решения людей, потом быт, в самом низу основа
(календарь, дороги, рынок, бой). Переставлять строки PARTS без нужды нельзя.

Кто зовёт: packs/fantasy/__init__.build -> world_type() -> класс World.
extensions() собирает словари событий для чтения журнала (guild_reader,
biography, wonders).
"""
from functools import lru_cache
from importlib import import_module

# (модуль, класс) сверху вниз. Последняя строка — основа, она сама тянет
# за собой цепочку SocialWorld -> Fellowship -> Expedition -> LifeWorld ->
# GuildWorld -> … -> engine.runtime.Simulation.
PARTS = (
    # Вещи, село и держава
    ('things43','Things43'), ('ways43','Ways43'), ('council43','Council43'), ('palace43','Palace43'),
    ('place42','Place42'),
    # Что люди знают о вещах и как их применяют
    ('lasting41','Lasting41'), ('wits41','Wits41'), ('guard41','Guard41'),
    ('purpose40','Purpose'), ('matter40','Matter'), ('effects40','Effects40'), ('balance40','Balance40'),
    ('means','Means'), ('answers','Answers'),
    # Проклятия, потери, суд
    ('burdens39','Burdens'), ('motives39','Motives39'), ('court39','Court'),
    ('motives38','Motives'), ('afflictions38','Afflictions'),
    # Желания, сделки с дьяволом, трофеи и мастера
    ('desires37','Desires'), ('toll37','Toll'), ('trophies37','Trophies'), ('wonders37','Wonders'),
    ('masters36','Masters'), ('grafts35','Grafts'), ('choices34','Choices'), ('prices34','Prices'),
    # Просьбы, разорение, природа зверей, угрозы
    ('requests33','Requests'), ('settlements33','Settlements'), ('ruin33','Devastation'),
    ('nature32','Natures'), ('affection32','Affection'), ('threats32','Threats'), ('coherence32','Coherence'),
    # Характер, дружба, слухи, обычаи
    ('condition31','Condition'), ('legacy31','Legacy'), ('character31','Character'), ('friends31','Friends'),
    ('rumours31','Rumours'), ('customs30','Customs'), ('beliefs30','Beliefs'), ('quirks30','Quirks'),
    ('creatures30','Creatures'), ('ties29','Ties'), ('magic28','Magic'), ('people27','People'),
    # Ремёсла, правители, войны
    ('vocations26','Vocations'), ('civic26','Civic'), ('custody26','Custody'), ('work26','Work'),
    ('front23','Front'), ('shadow23','Shadow'),
    # Как человек оценивает риск
    ('mind22','Reason'), ('courage21','Courage'), ('wild21','Wild'), ('binding21','Binding'),
    # Чудеса и подвиги
    ('troubles','TroubleMixin'), ('routes','RouteMemo'), ('forms','FormMixin'), ('anatomy','AnatomyMixin'),
    ('relics','RelicMixin'), ('laws','LawMixin'), ('past','PastMixin'), ('arcana','ArcanaMixin'),
    ('harvest','HarvestMixin'), ('legends','LegendMixin'), ('heroes','HeroMixin'), ('epics','EpicMixin'),
    ('folkways','Folkways'), ('miracles','MiracleMixin'), ('ruins','ExplorationMixin'),
    ('consequences','ConsequenceMixin'),
    ('bonds','SocialWorld'))


@lru_cache(None)
def world_type():
    """Класс мира. Зовут build (packs/fantasy/__init__) и проверки."""
    return type('World',tuple(getattr(import_module('.'+mod,__package__),cls) for mod,cls in PARTS),{})


@lru_cache(None)
def additions():
    from . import forms, anatomy, relics, laws
    return (("forms",forms,forms.FormMixin), ("anatomy",anatomy,anatomy.AnatomyMixin),
            ("relics",relics,relics.RelicMixin), ("laws",laws,laws.LawMixin))


@lru_cache(None)
def extensions():
    """Регистрация формулировок для событий, общих для разных целей."""
    events=set()
    lines=[]
    checks=[]
    from .bonds import SOCIAL,social_line,audit_social
    events.update(SOCIAL)
    lines.append(social_line)
    checks.append(audit_social)
    from .consequences import CONSEQUENCES,consequence_line,audit_consequences
    events.update(CONSEQUENCES)
    lines.append(consequence_line)
    checks.append(audit_consequences)
    from .ruins import ADVENTURES,adventure_line,audit_adventures
    events.update(ADVENTURES)
    lines.append(adventure_line)
    checks.append(audit_adventures)
    from .miracles import MAGIC,magic_line,audit_magic
    events.update(MAGIC)
    lines.append(magic_line)
    checks.append(audit_magic)
    from .tales import TALES,tale_line,audit_tales
    events.update(TALES)
    lines.append(tale_line)
    checks.append(audit_tales)
    from .harvest import HARVEST,harvest_line,audit_harvest
    from .heroes import HEROES,hero_line,audit_heroes
    from .legends import LEGENDS,legend_line,audit_legends
    from .epics import EPICS,epic_line,audit_epics
    events.update(HARVEST,HEROES,LEGENDS,EPICS)
    lines.extend([harvest_line,hero_line,legend_line,epic_line])
    checks.extend([audit_harvest,audit_heroes,audit_legends,audit_epics])
    from .arcane_words import EVENTS,arcane_line,audit_arts
    events.update(EVENTS)
    lines.append(arcane_line)
    checks.append(audit_arts)
    from .past_words import EVENTS,memory_line,audit_past
    events.update(EVENTS)
    lines.append(memory_line)
    checks.append(audit_past)
    for _,mod,_ in additions():
        if events.intersection(mod.EVENTS):
            raise ValueError(f"Повторное имя события {mod.__name__}")
        events.update(mod.EVENTS)
        lines.append(mod.line)
        checks.append(mod.audit)
    return events,lines,checks
