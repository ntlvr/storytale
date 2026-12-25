"""Полная симуляция фэнтези. Номер круга нужен только этому пакету."""
from engine.packages import Story


def build(seed, data):
    from .chapters import world_type
    from types import SimpleNamespace
    from . import craft_data
    pack = SimpleNamespace(**{k:v for k,v in vars(craft_data).items() if k.isupper()})
    pack.WILD_COUNTS = {k:v for k,v in pack.WILD_COUNTS.items() if k not in data["without"]}
    pack.SUMMONS = {k:v for k,v in pack.SUMMONS.items() if k not in data["without"]}
    return world_type(data["stage"], data["without"])(seed, pack=pack)


def names(w):
    from .guild_reader import TradeReader
    return TradeReader(w)


def stories(w, names):
    from .fates import FateIndex
    index = FateIndex(names)
    for arc in w.arcs:
        book = index.read(arc)
        yield Story("fates", arc.owner, arc.status, book.cards)
    if w.stage >= 13:
        from .wonders import cases
        for row in cases(w, names):
            yield Story("wonders", row["hero"], "recorded", row["cards"])
