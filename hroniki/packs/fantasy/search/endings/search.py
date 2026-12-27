"""Поиск за весь век и отбор. Внешние точки входа search и shelf."""
from collections import Counter
from dataclasses import dataclass
from . import calibration
from .reader import Context, NAME

# Порядок фильтров нужен для воспроизводимого отчёта. Один конец идёт
# в одну строку воронки, даже если у него несколько версий предыстории.
FILTERS = ('нет причины', 'нет переворота', 'длина', 'имена', 'мотив',
           'цена', 'чудо', 'ясность', 'слабый конец', 'допущено')


@dataclass(frozen=True)
class Story:
    seed: int
    ids: tuple
    cards: tuple
    title: str
    choice: int
    turn: str
    pattern: str
    score: tuple
    counts: tuple
    edges: tuple
    focus: object
    accounts: tuple
    signature: tuple
    finale: tuple


def people(f):
    return {int(m[1]) for m in NAME.finditer(f.text)}


def situation(ctx, g, arc):
    """Можно ли понять намерение из самих оставленных фраз? В журнале
    есть действия с мотивом в другой записи, например «согласился».
    """
    i, ids = arc.choice, arc.ids
    a = g.facts[i]
    before = [g.facts[j] for j in ids if j < i]
    if not a.motive and not any(f.motive and f.actor == a.actor for f in before):
        return False
    if a.action in ('bargain','yield','bind','lie','refuse','flee','fight','bury'):
        if not before or not any(a.actor in people(f) for f in before):
            return False
    if a.action == 'bargain' and not any(f.actor == a.actor and f.motive for f in before):
        return False
    return True


def legible(ctx, g, arc, cards, names):
    ids = arc.ids
    a = g.facts[arc.choice]
    # Не выводим людей, которых нельзя различить, неизвестную жертву,
    # цепочки повторных сообщений, середину разговора без его начала.
    if len({ctx.names.get(i) for i in names}) != len(names):
        return False
    if any('кто-то' in line or '@' in line or line.count('.') > 2 for line in cards):
        return False
    if len(set(cards)) < len(cards) or a.actor not in names:
        return False
    if a.actor not in set.union(*(people(g.facts[j]) for j in ids[:2])):
        return False
    # Видимость цели, даже если она записана до начала выбранного пути.
    # Не выдаём согласие или вторичное опознание за завязку.
    first = ctx.log[ids[0]]
    if first.kind in ('pact','offer_price','recognition_choice','yield42','return_cost',
                      'harm_choice','unbound','ask_rest','bind_body','threat_reply'):
        return False
    if first.kind=='assembly':
        return False
    locked = set()
    for j in ids:
        e = ctx.log[j]
        if e.a in locked and g.facts[j].action:
            return False
        if e.kind=='capture' or e.kind=='peril' and e.why=='stone':
            locked.add(e.b)
        if e.kind in ('free','thaw','dispel'):
            locked.difference_update((e.a,e.b))
        if e.kind == 'threat_demand' and j!=ids[0] and 'passed_by' in e.refs.values():
            # Переход к очередному плательщику ещё не объясняет его выбор.
            return False
        if e.kind=='organ_graft':
            # Не перескакиваем от добычи одного к операции другого.
            if not any(ctx.log[p].kind=='graft_choice' and ctx.log[p].a==e.a for p in ids):
                return False
            if any(ctx.log[p].kind=='organ_taken' and ctx.log[p].a!=e.a for p in ids):
                if not any(ctx.log[p].kind in ('organ_pass','organ_sale') for p in ids):
                    return False
        if e.kind=='kill' and e.why in ('aid','shield') and j != ids[0]:
            if not any(e.b in people(g.facts[p]) for p in ids if p<j):
                return False
        if e.kind=='ask_raise' and not any(ctx.log[p].delta.get('dead')==e.c for p in ids if p<j):
            return False
        if e.kind=='unbound' and not any(ctx.log[p].kind=='bind_body' for p in ids):
            return False
        if e.kind=='ask_rest' and not any(ctx.log[p].kind=='bind_body' for p in ids):
            return False
        if e.kind == 'pact':
            if not any(ctx.log[k].kind == 'ask_desire' and ctx.log[k].a==e.a for k in ids if k < j):
                return False
            # Если дар записан отдельно, без него нельзя судить, сбылось
            # ли желание. Проверка защищает и от пропуска боковой ветки.
            if not g.facts[j].gains and not any(g.facts[k].gains and j in g.parents[k] for k in ids):
                return False
        if e.kind == 'assembly':
            # Сход может обвинить другого человека или другую вещь.
            for p in g.parents[j]:
                if p in ids and ctx.log[p].kind=='place_state' and (
                        ctx.log[p].a != e.b or ctx.log[p].delta['carrier'] != e.delta['carrier']):
                    return False
    return True


def grade(ctx, g, arc):
    """Сила ответа на завязку. Лишение случайного блага, обычный расчёт
    по названной цене и предсказуемое поражение уступают смене самой цели.
    Цифры обозначают порядок классов, не оценку читателя.
    """
    a, f = g.facts[arc.choice], g.facts[arc.ids[-1]]
    rank, severity = arc.strength
    # Важно, кто добился результата. Не приписываем его первому
    # бойцу, если распоряжался судьбой героя уже кто-то другой.
    choices = [g.facts[j] for j in arc.ids[1:-1] if j > arc.choice and g.facts[j].action]
    if any(p.ward and p.actor != a.actor and p.ward != a.ward for p in choices):
        return 0
    if set(a.desired).intersection(f.gains) and not any(x==a.actor for x,_ in f.losses):
        return 0
    if f.theme in ('binding','bite','release','injury') or a.action=='yield':
        return 0
    if any(p.theme=='ruin' for p in (g.facts[j] for j in arc.ids)):
        if any(key=='home' and (x==a.actor or ctx.close(arc.choice,a.actor,x)) for x,key in f.losses):
            return 5
        if a.actor not in people(f):
            return 0
    if 'purpose' in {what for _,what in f.losses}:
        return 5
    if arc.turn == 'repeat' and not any(
            g.facts[j].actor == a.actor and g.facts[j].losses for j in arc.ids[1:-1]):
        return 0
    if arc.turn in ('identity','repeat','swap','exchange','rescue'):
        return rank
    if severity < 2:
        return 0
    # Отказ от достигнутого по собственной воле ещё не отмена успеха.
    if arc.turn == 'undo' and not f.action:
        # Конец предсказан в обязательстве. Ищем, изменил ли кто-нибудь
        # решение после появления цены, или есть отказ, обида, предательство.
        middle = [g.facts[j] for j in arc.ids[:-1] if j > arc.choice]
        if not any(p.action and p.actor == a.actor or
                   any(x in (a.actor,a.ward) and key in ('trust','love','kin')
                       for x,key in p.losses) for p in middle):
            return 0
        if any(p.theme in ('fear','hatred') for p in middle):
            return 5
        return 3
    if a.ward and a.ward in people(f) and a.ward != a.actor:
        return 4 if f.theme != 'forget' else 2
    if arc.turn == 'cost' and any(x == a.actor for x,_ in f.losses):
        # Исполнение заранее названной цены само по себе слабый конец.
        if ctx.log[arc.ids[-1]].kind == 'maim' and ctx.log[arc.ids[-1]].delta.get('deal'):
            return 0
        if any(p.actor == a.actor for p in choices) and f.severity==3:
            return 5
        return 3
    if arc.turn == 'return' and (f.actor != a.target or a.ward):
        return 3
    return 0


def presentation(ctx, g, arc):
    """Разные виды героев. За историей села, семьи или вещи также должен
    стоять личный выбор. Носителя этого выбора сохраняем отдельно.
    """
    a = g.facts[arc.choice]
    events = [ctx.log[i] for i in arc.ids]
    codes = {e.kind for e in events}
    hero = a.actor
    name = ctx.names[hero]
    focus = ('person',hero)
    if ctx.h.get(focus,'beast',arc.choice-1):
        name = ctx.w.d.BEASTS.get(ctx.h.get(focus,'beast',arc.choice-1), ('Зверь',))[0].capitalize()
    # Группировка крупнее комбинации «поступок/исход». Иначе два
    # разных срока или разных дара обошли бы ограничение повторов.
    if 'place_state' in codes:
        e = next(e for e in events if e.kind=='place_state')
        change = next((p for p in events if p.kind=='item_change'),None)
        if change:
            from ...data.dictionary import ITEMS
            key = change.delta['key']
            title = ITEMS[key][0] if key in ITEMS else key
            return ('item',e.delta['carrier']), title.capitalize(), 'aura'
        return focus, f'Соседи и {name}', 'aura'
    if 'devastation' in codes:
        e = next(e for e in events if e.kind=='devastation')
        return ('place',e.loc), f'{name} и дань' if 'threat_demand' in codes else 'Село в беде', 'ruin'
    if 'bind_body' in codes:
        # Двор запрашиваем до смерти, когда семья ещё жила вместе.
        death = next((e for e in events if e.delta.get('dead')==a.ward),None)
        if death:
            house = ctx.h.get(focus,'house',death.id-1)
            if house and a.ward in ctx.h.get(('family',house),'members',death.id-1,()):
                focus = ('family',house)
        return focus, f'{name} у могилы', 'service'
    if 'pact' in codes:
        return focus, f'{name} и дьявол', 'deal'
    if 'organ_graft' in codes:
        return focus, f'{name} и чужой дар', 'graft'
    if a.ward and ctx.close(arc.choice, hero, a.ward):
        house = ctx.h.get(focus,'house',arc.choice-1)
        if house and a.ward in ctx.h.get(('family',house),'members',arc.choice-1,()):
            focus = ('family',house)
    if 'threat_demand' in codes:
        return focus, f'{name} и цена отказа', 'ruin'
    if 'vault_open' in codes:
        return focus, 'За дверью сокровищницы', 'vault'
    if 'peril' in codes:
        return focus, 'След чудовища', 'peril'
    return focus, f'{name} и клятва' if 'vow' in codes else name, a.action


def search(w, rates=None, start=None):
    """Запускается на уже прожитом мире. Возвращает прошедшие истории,
    отклонённые полные рассказы, воронку и аномалии. RNG мира не нужен.
    """
    rates = rates or calibration.read()
    ctx = Context(w, start)
    g = ctx.graph()
    funnel, passed, missed, gaps = Counter(), [], [], []
    for end, last in g.facts.items():
        if not (last.losses or last.gains or last.becomes or last.action):
            continue
        if not g.parents[end]:
            funnel[FILTERS[0]] += 1
            if last.action and not ctx.log[end].refs and not last.motive:
                n, hit, _ = rates.counts(g.situation(end),last.action,())
                # Диагностика редких решений с нулём или одним примером.
                if hit <= 1:
                    gaps.append((end,ctx.log[end].kind,hit,n))
            continue
        best, stage = None, 1
        for arc in g.explain(end):
            ids, i = arc.ids, arc.choice
            a = g.facts[i]
            stage = max(stage,2)
            if not 5 <= len(ids) <= 8:
                continue
            stage = max(stage,3)
            cards, names = ctx.tell(g,arc)
            if len(names) > 4:
                continue
            stage = max(stage,4)
            if not situation(ctx,g,arc):
                continue
            stage = max(stage,5)
            if not any(g.facts[j].losses for j in ids if j >= i):
                continue
            stage = max(stage,6)
            if not any(g.facts[j].rule and g.reaches([end], j, set(ids)) for j in ids):
                continue
            stage = max(stage,7)
            if not legible(ctx,g,arc,cards,names):
                continue
            quality = grade(ctx,g,arc)
            stage = max(stage, 9 if quality else 8)
            counts = rates.counts(g.situation(i),a.action,arc.outcome)
            focus, title, pattern = presentation(ctx,g,arc)
            strength = (quality, last.severity, rates.score(counts), -len(ids))
            # Личные счёты сверяем до выбора. Само наличие счёта не
            # позволяет добавить его в качестве мотива.
            accounts = tuple((x,y,rel) for x in sorted(names) for y in sorted(names)
                             if x!=y and (rel:=ctx.h.relation(x,y,i-1)))
            # Вторая защита от повторения. Смена имён и породы зверя
            # не делает последовательность решений новой. Похожий финал
            # возможен и у двух совершенно разных начал.
            signature = (pattern, arc.turn, a.action, a.motive,
                         tuple(g.facts[j].action for j in ids if g.facts[j].action),
                         g.facts[ids[-1]].theme)
            finale = tuple(g.facts[j].theme for j in ids[-2:])
            story = Story(w.seed,ids,tuple(cards),title,i,arc.turn,pattern,strength,
                          counts,arc.edges,focus,accounts,signature,finale)
            if best is None or story.score > best.score:
                best = story
        funnel[FILTERS[stage]] += 1
        if best:
            (passed if stage==9 else missed).append(best)
    return passed, missed, funnel, gaps


def shelf(pool):
    """Разрешение ничьих не зависит от порядка завершения процессов."""
    seen, turns, endings, structures = set(), Counter(), Counter(), set()
    found = []
    for story in sorted(pool,key=lambda s:(s.score,-s.seed,s.ids),reverse=True):
        if (story.seed in seen or turns[story.pattern] >= 2
                or endings[story.finale] >= 2 or story.signature in structures):
            continue
        seen.add(story.seed)
        structures.add(story.signature)
        endings[story.finale] += 1
        turns[story.pattern] += 1
        found.append(story)
        if len(found)==10:
            break
    return found
