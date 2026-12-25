"""Вторая полка. Единица наблюдения — конкретная вещь, тело или заклятие."""
from collections import defaultdict
from itertools import groupby
from .biography import Book
from .chapters import additions, extensions

TITLES = {"anatomy":"Магическая анатомия", "forms":"Превращение",
          "relics":"Вещи с историей", "laws":"Законы магии"}
FOCUS = {"organ_graft":"Пересадка", "organ_brew":"Снадобье из органа", "form_change":"Новый облик",
         "form_mercy":"Узнал своего", "form_life":"Цена бессмертия лича",
         "form_challenge":"Охота на бывшего человека", "relic_awake":"Пробуждение вещи",
         "relic_will":"Воля вещи", "relic_pass":"Реликвия в наследство",
         "law_weight":"Гиря за обман", "law_bell":"Язык-колокол",
         "law_strike":"Забастовка мёртвых", "law_furnace":"Жар в кувшине"}
EVENTS = {kind:key for key,mod,_ in additions() for kind in mod.EVENTS}


class Witness:
    name = Book.name
    v = Book.v

    def __init__(self, reader, hero):
        self.w, self.r, self.hero = reader.w, reader, hero
        self.named = {}
        self.h = self.name(hero)

    def describe(self, e):
        if e.kind == "kill":
            return f"{self.name(e.a)} {self.v('убил',e.a)} {self.name(e.b,'a')}"
        if e.kind == "dead_rise":
            return f"{self.name(e.a)} {self.v('поднял',e.a)} из могил уже {e.delta['army']} бойцов"
        for render in extensions(self.w.stage)[1]:
            pair = render(self, e)
            if pair:
                return pair[1]
        raise ValueError(e.kind)


def cases(w, reader):
    # Разные экземпляры с одинаковым названием никогда не склеиваются.
    groups = defaultdict(list)
    roots = {}
    for e in w.log[1:]:
        d = e.delta
        category = EVENTS.get(e.kind)
        if category == "relics":
            root = d["relic_id"]
        elif category == "anatomy":
            root = w.organs[d["organ"]].origin
        elif category == "forms":
            sign = d.get("sign",e.id)
            trigger = next(iter(w.log[sign].refs))
            root = roots.get(trigger,sign)
        elif category == "laws":
            root = roots.get(d["source"],e.id)
        elif e.kind=="unbound" and "strike" in e.refs.values():
            root = roots[next(n for n,label in e.refs.items() if label=="strike")]
        else:
            continue
        roots[e.id] = root
        groups[root].append(e.id)

    rows = []
    for root, numbers in groups.items():
        first = w.log[root]
        opening = [i for i in first.refs if w.log[i].kind in
                   {"kill","legend_stolen","broken_word","bind_body","dead_rise"}]
        if first.kind=="law_heat":
            opening.append(first.delta["source"])
        hero = next((w.log[j].a for j in numbers if w.log[j].kind=="organ_graft"), first.a)
        if not hero:
            continue
        view = Witness(reader,hero)
        lines, seen, tags = [], set(), []
        # Длинное странствие реликвии сворачиваем только между двумя поступками.
        transfers = {"relic_pass", "relic_found_gear", "relic_lost"}
        visible, journeys = [], set()
        for moving, group in groupby(sorted(set(opening + numbers)),lambda j:w.log[j].kind in transfers):
            journey = list(group)
            if moving and len(journey)>3:
                visible.append(journey[-1])
                journeys.add(journey[-1])
            else:
                visible.extend(journey)
        for j in visible:
            e = w.log[j]
            if e.kind in EVENTS:
                tags.append(TITLES[EVENTS[e.kind]])
            if e.kind in FOCUS:
                tags.append(FOCUS[e.kind])
            if e.kind=="form_change":
                from .forms import SHAPES
                tags.append("Стал " + SHAPES[e.why].title)
            # Повторяющиеся поборы, спасения лича и задержки есть в полной биографии.
            if e.kind in ("form_take","form_challenge","form_still","form_life","law_drag"):
                if e.kind in seen:
                    continue
                seen.add(e.kind)
            if j in journeys:
                title = "«"+e.delta["title"]+"»"
                tail = ("осталась без хозяина" if e.kind=="relic_lost" else
                        f"досталась {view.name(e.a,'d')}")
                text = f"Реликвия {title} переходила из рук в руки и {tail}"
            else:
                text = view.describe(e)
            text = text[:1].upper()+text[1:].rstrip(".")+"."
            if lines and lines[-1][1] == text:
                continue
            assert len(text.split())<=15, (e.kind,text)
            lines.append([j,text])
        if len(lines)<3:
            continue
        rows.append(dict(wonder=True, number=len(rows)+1, source=root, hero=hero,
                         names=view.named, cards=lines, tags=list(dict.fromkeys(tags)),
                         dates=[w.log[j].day for j,_ in lines], year=w.log[lines[0][0]].day//360+1))
    return rows
