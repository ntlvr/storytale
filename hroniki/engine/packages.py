"""Подключение локальных пакетов. Новый сеттинг не требует регистрации в ядре."""
from dataclasses import dataclass
from importlib import import_module
import json
from pathlib import Path
from random import Random
import re

ROOT = Path(__file__).resolve().parents[1] / "packs"


def identifier(key):
    if not isinstance(key, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", key):
        raise ValueError(f"Недопустимое имя пакета или модуля {key!r}")
    return key


def catalog():
    return sorted(p.parent.name for p in ROOT.glob("*/pack.json"))


def manifest(key):
    path = ROOT / identifier(key) / "pack.json"
    if not path.is_file():
        raise ValueError(f"Неизвестный пакет {key!r}")
    data = json.loads(path.read_text(encoding="utf8"))
    if data["api"] != 1:
        raise ValueError(f"Несовместимая версия пакета {key}")
    return data


@dataclass
class Story:
    source: str
    hero: int
    status: str
    cards: list   # (id исходного события, текст)


class System:
    requires = ()
    events = ()

    def __init__(self, world, config, key):
        self.w, self.cfg = world, config
        self.r = Random(f"{world.seed}/{key}")

    def stories(self, names):
        return ()


@dataclass
class Session:
    key: str
    world: object
    adapter: object
    without: tuple

    def run(self):
        self.world.run()
        return self

    def stories(self):
        w = self.world
        names = self.adapter.names(w)
        yield from self.adapter.stories(w, names)
        for system in w.systems.values():
            yield from system.stories(names)


def create(key, seed=1, *, modules=None, years=None, without=()):
    data = manifest(key)
    if years is not None and (not isinstance(years, int) or years < 1):
        raise ValueError("Продолжительность должна быть положительным числом лет")
    unknown = set(without) - set(data.get("optional_entities", ())) - set(data.get("optional_rules", ()))
    if unknown:
        raise ValueError(f"Нельзя отключить в этом пакете {sorted(unknown)}")
    data["without"] = tuple(sorted(set(without)))
    requested = data["default_modules"] if modules is None else modules
    selected, events = {}, set()
    for name in requested:
        identifier(name)
        if name not in data["modules"] or name in selected:
            raise ValueError(f"Модуль {name} недоступен или указан дважды")
        try:
            cls = import_module("modules." + name).Plugin
        except ModuleNotFoundError as exc:
            if exc.name != "modules." + name:
                raise
            raise ValueError(f"Нет реализации модуля {name}") from exc
        missing = set(cls.requires) - selected.keys()
        if missing:
            raise ValueError(f"Перед {name} подключите {sorted(missing)}")
        if events.intersection(cls.events):
            raise ValueError(f"Конфликт типов событий в модуле {name}")
        selected[name] = cls
        events.update(cls.events)

    # Весь исполняемый код поставляется локально вместе с игрой.
    if (ROOT / key / "__init__.py").is_file():
        adapter = import_module("packs." + key)
    else:
        from . import population as adapter
    w = adapter.build(seed, data)
    if years is not None:
        w.d.YEARS = years
    for name, cls in selected.items():
        w.systems[name] = cls(w, data["modules"][name], name)
    return Session(key, w, adapter, data["without"])
