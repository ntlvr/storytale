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
    ('people.grief','Grief'), ('things.things','Things43'), ('creatures.wrath','Ways'), ('places.council','Council'), ('places.palace','Palace'),
    ('places.place','Place'),
    # Что люди знают о вещах и как их применяют
    ('things.lasting','Lasting41'), ('things.wits','Wits'), ('things.shields','Guard'),
    ('things.purpose','Purpose'), ('things.holding','Matter'), ('things.effects','Effects40'), ('base.costs','Balance'),
    ('things.means','Means'), ('people.answers','Answers'),
    # Проклятия, потери, суд
    ('magic.burdens','Burdens'), ('people.motives','Motives39'), ('places.court','Court'),
    ('people.ambition','Motives'), ('magic.afflictions','Afflictions'),
    # Желания, сделки с дьяволом, трофеи и мастера
    ('people.desires','Desires'), ('magic.toll','Toll'), ('things.trophies','Trophies'), ('magic.pleas','Wonders'),
    ('people.masters','Masters'), ('things.grafts','Grafts'), ('people.choices','Choices'), ('magic.prices','Prices'),
    # Просьбы, разорение, природа зверей, угрозы
    ('people.requests','Requests'), ('places.settlements','Settlements'), ('places.ruin','Devastation'),
    ('creatures.nature','Natures'), ('people.affection','Affection'), ('creatures.threats','Threats'), ('base.coherence','Coherence'),
    # Характер, дружба, слухи, обычаи
    ('people.condition','Condition'), ('people.legacy','Legacy'), ('people.character','Character'), ('people.friends','Friends'),
    ('people.rumours','Rumours'), ('people.customs','Customs'), ('people.beliefs','Beliefs'), ('people.quirks','Quirks'),
    ('creatures.tastes','Creatures'), ('people.ties','Ties'), ('magic.bargains','Magic'), ('people.reasons','People'),
    # Ремёсла, правители, войны
    ('people.vocations','Vocations'), ('places.civic','Civic'), ('things.custody','Custody'), ('people.work','Work'),
    ('places.front','Front'), ('creatures.shadow','Shadow'),
    # Как человек оценивает риск
    ('base.mind','Reason'), ('base.courage','Courage'), ('creatures.wild','Wild'), ('base.binding','Binding'),
    # Чудеса и подвиги
    ('magic.troubles','TroubleMixin'), ('base.routes','RouteMemo'), ('things.forms','FormMixin'), ('things.anatomy','AnatomyMixin'),
    ('things.relics','RelicMixin'), ('magic.laws','LawMixin'), ('magic.past','PastMixin'), ('magic.arcana','ArcanaMixin'),
    ('places.harvest','HarvestMixin'), ('deeds.legends','LegendMixin'), ('deeds.heroes','HeroMixin'), ('deeds.epics','EpicMixin'),
    ('deeds.folkways','Folkways'), ('magic.miracles','MiracleMixin'), ('deeds.ruins','ExplorationMixin'),
    ('deeds.consequences','ConsequenceMixin'),
    ('base.bonds','SocialWorld'))


@lru_cache(None)
def world_type():
    """Класс мира. Зовут build (packs/fantasy/__init__) и проверки."""
    return type('World',tuple(getattr(import_module('.'+mod,__package__),cls) for mod,cls in PARTS),{})


@lru_cache(None)
def additions():
    from .things import forms; from .things import anatomy; from .things import relics; from .magic import laws
    return (("forms",forms,forms.FormMixin), ("anatomy",anatomy,anatomy.AnatomyMixin),
            ("relics",relics,relics.RelicMixin), ("laws",laws,laws.LawMixin))


@lru_cache(None)
def extensions():
    """Регистрация формулировок для событий, общих для разных целей."""
    events=set()
    lines=[]
    checks=[]
    from .base.bonds import SOCIAL,social_line,audit_social
    events.update(SOCIAL)
    lines.append(social_line)
    checks.append(audit_social)
    from .deeds.consequences import CONSEQUENCES,consequence_line,audit_consequences
    events.update(CONSEQUENCES)
    lines.append(consequence_line)
    checks.append(audit_consequences)
    from .deeds.ruins import ADVENTURES,adventure_line,audit_adventures
    events.update(ADVENTURES)
    lines.append(adventure_line)
    checks.append(audit_adventures)
    from .magic.miracles import MAGIC,magic_line,audit_magic
    events.update(MAGIC)
    lines.append(magic_line)
    checks.append(audit_magic)
    from .telling.tales import TALES,tale_line,audit_tales
    events.update(TALES)
    lines.append(tale_line)
    checks.append(audit_tales)
    from .places.harvest import HARVEST,harvest_line,audit_harvest
    from .deeds.heroes import HEROES,hero_line,audit_heroes
    from .deeds.legends import LEGENDS,legend_line,audit_legends
    from .deeds.epics import EPICS,epic_line,audit_epics
    events.update(HARVEST,HEROES,LEGENDS,EPICS)
    lines.extend([harvest_line,hero_line,legend_line,epic_line])
    checks.extend([audit_harvest,audit_heroes,audit_legends,audit_epics])
    from .telling.arcane_words import EVENTS,arcane_line,audit_arts
    events.update(EVENTS)
    lines.append(arcane_line)
    checks.append(audit_arts)
    from .telling.past_words import EVENTS,memory_line,audit_past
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
