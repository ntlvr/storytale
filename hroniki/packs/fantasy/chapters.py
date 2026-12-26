"""Запуски по кругам воспроизводят одни и те же условия независимо от полки."""
from functools import lru_cache


@lru_cache(None)
def world_type(stage, disabled=()):
    if stage==1:
        from .lives import LifeWorld
        return LifeWorld
    if stage==2:
        from .parties import Expedition
        return Expedition
    if stage==3:
        from .loyalty import Fellowship
        return Fellowship
    if stage==4:
        from .bonds import SocialWorld
        return SocialWorld
    if stage==5:
        from .consequences import ConsequenceMixin
        class ScarWorld(ConsequenceMixin,world_type(4)):
            stage=5
        return ScarWorld
    if stage==6:
        from .ruins import ExplorationMixin
        class AdventureWorld(ExplorationMixin,world_type(5)):
            stage=6
        return AdventureWorld
    if stage==7:
        # Никакой доп. случайности. Изменяется только чтение журнала.
        class ChronicleWorld(world_type(6)):
            stage=7
        return ChronicleWorld
    if stage==8:
        from .miracles import MiracleMixin
        class WishWorld(MiracleMixin,world_type(7)):
            stage=8
        return WishWorld
    if stage==9:
        from .folkways import Folkways
        class TaleWorld(Folkways,world_type(8)):
            stage=9
        return TaleWorld
    if stage==10:
        from .harvest import HarvestMixin
        from .legends import LegendMixin
        from .heroes import HeroMixin
        from .epics import EpicMixin
        class HeroicWorld(HarvestMixin,LegendMixin,HeroMixin,EpicMixin,world_type(9)):
            stage=10
        return HeroicWorld
    if stage==11:
        from .arcana import ArcanaMixin
        class ArcaneWorld(ArcanaMixin,world_type(10)):
            stage=11
        return ArcaneWorld
    if stage==12:
        from .past import PastMixin
        class RememberingWorld(PastMixin,world_type(11)):
            stage=12
        return RememberingWorld
    if stage==13:
        from .routes import RouteMemo
        bases = [RouteMemo]
        for key, mod, cls in additions():
            if key not in disabled:
                bases.append(cls)
        return type("WondersWorld", (*bases, world_type(12)), {"stage":13})
    if stage==19:
        from .troubles import TroubleMixin
        return type("TroubledWorld", (TroubleMixin,world_type(13,disabled)), {"stage":19})
    if stage==21:
        from .courage21 import Courage
        from .wild21 import Wild
        from .binding21 import Binding
        return type("CourageWorld",(Courage,Wild,Binding,world_type(19,disabled)),{"stage":21})
    if stage==22:
        from .mind22 import Reason
        return type("ThinkingWorld",(Reason,world_type(21,disabled)),{"stage":22})
    if stage==23:
        from .shadow23 import Shadow
        from .front23 import Front
        return type("HostWorld",(Front,Shadow,world_type(22,disabled)),{"stage":23})
    if stage==26:
        from .vocations26 import Vocations
        from .civic26 import Civic
        from .custody26 import Custody
        from .work26 import Work
        return type("TradeWorld",(Vocations,Civic,Custody,Work,world_type(23,disabled)),{"stage":26})
    if stage==27:
        from .people27 import People
        return type("PeopleWorld",(People,world_type(26,disabled)),{"stage":27})
    if stage==28:
        from .magic28 import Magic
        return type("MagicWorld",(Magic,world_type(27,disabled)),{"stage":28})
    if stage==29:
        from .ties29 import Ties
        return type("TiedWorld",(Ties,world_type(28,disabled)),{"stage":29})
    if stage==30:
        from .creatures30 import Creatures
        from .quirks30 import Quirks
        from .beliefs30 import Beliefs
        from .customs30 import Customs
        return type("CustomWorld",(Customs,Beliefs,Quirks,Creatures,world_type(29,disabled)),{"stage":30})
    if stage==31:
        from .condition31 import Condition
        from .legacy31 import Legacy
        from .character31 import Character
        from .friends31 import Friends
        from .rumours31 import Rumours
        return type("LivingWorld",(Condition,Legacy,Character,Friends,Rumours,world_type(30,disabled)),{"stage":31})
    if stage==32:
        from .nature32 import Natures
        from .affection32 import Affection
        from .threats32 import Threats
        from .coherence32 import Coherence
        return type("WildWorld",(Natures,Affection,Threats,Coherence,world_type(31,disabled)),{"stage":32})
    if stage==33:
        from .requests33 import Requests
        from .settlements33 import Settlements
        from .ruin33 import Devastation
        return type("BorderWorld",(Requests,Settlements,Devastation,world_type(32,disabled)),{"stage":33})
    if stage==34:
        from .choices34 import Choices
        from .prices34 import Prices
        return type("FinalWorld",(Choices,Prices,world_type(33,disabled)),{"stage":34})
    if stage==35:
        from .grafts35 import Grafts
        return type("GraftWorld",(Grafts,world_type(34,disabled)),{"stage":35})
    if stage==36:
        from .masters36 import Masters
        return type("MasterWorld",(Masters,world_type(35,disabled)),{"stage":36})
    if stage==37:
        from .desires37 import Desires
        from .toll37 import Toll
        from .trophies37 import Trophies
        from .wonders37 import Wonders
        return type("DesireWorld",(Desires,Toll,Trophies,Wonders,world_type(36,disabled)),{"stage":37})
    if stage==38:
        from .motives38 import Motives
        from .afflictions38 import Afflictions
        return type("ContinuityWorld",(Motives,Afflictions,world_type(37,disabled)),{"stage":38})
    if stage==39:
        from .burdens39 import Burdens
        from .motives39 import Motives39
        from .court39 import Court
        return type("ChoiceWorld",(Burdens,Motives39,Court,world_type(38,disabled)),{"stage":39})
    if stage==40:
        from .balance40 import Balance40
        from .effects40 import Effects40
        from .matter40 import Matter
        from .purpose40 import Purpose
        return type("PropertyWorld",(Purpose,Matter,Effects40,Balance40,world_type(39,disabled)),{"stage":40})
    if stage==41:
        # Мир 41: вещь действует постоянно, ответ на кражу (lasting41),
        # вера и знание (wits41), настоящая защита (guard41).
        from .guard41 import Guard41
        from .wits41 import Wits41
        from .lasting41 import Lasting41
        return type("LogicWorld",(Lasting41,Wits41,Guard41,world_type(40,disabled)),{"stage":41})
    if stage==42:
        # Мир 42: чудо меняет жизнь места (руки, гости, хлеб, переезды, сход).
        from .place42 import Place42
        return type("PlaceWorld",(Place42,world_type(41,disabled)),{"stage":42})
    if stage==43:
        # Мир 43: дворец и общий амбар (palace43), сход, который решает
        # (council43), ответы на вредную вещь, гнев дьявола, войско (ways43).
        # Порядок слоёв: ways43 зовёт palace43 и council43, поэтому стоит первым.
        from .things43 import Things43
        from .ways43 import Ways43
        from .council43 import Council43
        from .palace43 import Palace43
        return type("PalaceWorld",(Things43,Ways43,Council43,Palace43,world_type(42,disabled)),{"stage":43})
    raise ValueError(stage)


@lru_cache(None)
def additions():
    from . import forms, anatomy, relics, laws
    return (("forms",forms,forms.FormMixin), ("anatomy",anatomy,anatomy.AnatomyMixin),
            ("relics",relics,relics.RelicMixin), ("laws",laws,laws.LawMixin))


@lru_cache(None)
def extensions(stage):
    """Регистрация формулировок для событий, общих для разных целей."""
    events=set()
    lines=[]
    checks=[]
    if stage>=4:
        from .bonds import SOCIAL,social_line,audit_social
        events.update(SOCIAL)
        lines.append(social_line)
        checks.append(audit_social)
    if stage>=5:
        from .consequences import CONSEQUENCES,consequence_line,audit_consequences
        events.update(CONSEQUENCES)
        lines.append(consequence_line)
        checks.append(audit_consequences)
    if stage>=6:
        from .ruins import ADVENTURES,adventure_line,audit_adventures
        events.update(ADVENTURES)
        lines.append(adventure_line)
        checks.append(audit_adventures)
    if stage>=8:
        from .miracles import MAGIC,magic_line,audit_magic
        events.update(MAGIC)
        lines.append(magic_line)
        checks.append(audit_magic)
    if stage>=9:
        from .tales import TALES,tale_line,audit_tales
        events.update(TALES)
        lines.append(tale_line)
        checks.append(audit_tales)
    if stage>=10:
        from .harvest import HARVEST,harvest_line,audit_harvest
        from .heroes import HEROES,hero_line,audit_heroes
        from .legends import LEGENDS,legend_line,audit_legends
        from .epics import EPICS,epic_line,audit_epics
        events.update(HARVEST,HEROES,LEGENDS,EPICS)
        lines.extend([harvest_line,hero_line,legend_line,epic_line])
        checks.extend([audit_harvest,audit_heroes,audit_legends,audit_epics])
    if stage>=11:
        from .arcane_words import EVENTS,arcane_line,audit_arts
        events.update(EVENTS)
        lines.append(arcane_line)
        checks.append(audit_arts)
    if stage>=12:
        from .past_words import EVENTS,memory_line,audit_past
        events.update(EVENTS)
        lines.append(memory_line)
        checks.append(audit_past)
    if stage>=13:
        for _,mod,_ in additions():
            if events.intersection(mod.EVENTS):
                raise ValueError(f"Повторное имя события {mod.__name__}")
            events.update(mod.EVENTS)
            lines.append(mod.line)
            checks.append(mod.audit)
    return events,lines,checks
