"""Круг 24.1б. Следы трёх чудес, которых не видел прежний поиск.

Зачем. `drama234.Index.proof` узнаёт, что чудо «сработало», только для части
чудес. Кража души, приворотное зелье и сделка с дьяволом давали ноль или почти
ноль сцен, хотя в журнале их тысячи. Здесь для каждого из трёх видов описано,
КАКАЯ ссылка журнала доказывает связь и ЧТО считается продолжением.

Поток данных:
  журнал мира (`round233.fetch`) -> `Wonders.cases()` -> `round242.judge`
  -> вместе со сценами `arcs242.collect` -> `arcs242.select` (полка)
  -> `cards242.Cards` (текст).

Правило доказательства — тот же самый предмет, а не соседство по времени:
  зелье   `drink`      -> `spellbound` со ссылкой cause на это зелье;
  душа    `soul_taken` -> `soul_return` со ссылкой origin на эту кражу;
  сделка  `pact`       -> `win` со ссылкой pact на эту сделку,
                          `pact_due` со ссылкой cause, затем `maim`.
Нет нужной ссылки — истории нет. Счётчик `self.stats` копит причины отказа,
их печатает отчёт круга.

Готовых сюжетов здесь нет: для пары людей собираются все их общие важные дела
до и после чуда, а история засчитывается, если чудо легло на уже существующую
связь (`ties`) или изменило её потом. Имён, номеров событий и зёрен в коде нет.
"""
from collections import Counter, defaultdict

from .drama234 import kind, reference
from ..data.troubles_data import LOSSES
from .wonder233 import Atlas

# Поступки между двумя людьми, после которых отношения уже другие.
# Знак: +1 добро, -1 зло. По смене знака видно, что чудо перевернуло отношения.
DEEDS = dict(attack=-1, capture=-1, rob=-1, kill=-1, deny=-1, jilted=-1,
             spare=1, release=1, marry=1, soul_return=1, cure=1)
# Сила развязки в баллах: те же 14/11/4, что `closure` в drama241.proposals.
CLOSURE = dict(kill=14, release=14, marry=11, spare=11, jilted=11, runaway=11,
               soul_return=14, harm_choice=11, crown=11, soul_taken=11, deathless_love=11)
# Прибавка сделки к силе бойца: `miracles.strength` добавляет ровно 8.
GIFT = 8


def chance(left, right):
    """Вероятность победы из `conflict.fight`: квадраты сил, проверено по полям журнала."""
    return left*left/(left*left+right*right) if left or right else 0


class Wonders:
    """Собирает истории трёх чудес из одного журнала. Мир не меняет.

    Вход: мир с полями log, p, seed (снимок из `round233.fetch`).
    Выход `cases()`: словари того же вида, что даёт `arcs242.collect`.
    """

    def __init__(self, w):
        self.w = w
        self.L = w.log
        self.a = Atlas(w)
        self.stats = Counter()
        self.by = defaultdict(list)       # человек -> его события по порядку
        self.kids = defaultdict(list)     # событие -> события, которые на него ссылаются
        for e in self.L[1:]:
            for i in {e.a, e.b, e.c}-{0}:
                self.by[i].append(e)
            for i in e.refs:
                self.kids[i].append(e)

    # ---------- общие помощники ----------
    def child(self, e, kind, tag):
        """Первое событие вида kind, которое ссылается на e с меткой tag."""
        return next((z for z in self.kids[e.id] if z.kind == kind and z.refs[e.id] == tag), None)

    def link(self, e, *tags):
        """Пройти по ссылкам с данными метками назад. None, если звена нет."""
        for tag in tags:
            n = reference(e, tag) if e else 0
            e = self.L[n] if n else None
        return e

    def human(self, i):
        return i in self.w.p and not self.w.p[i].beast

    def between(self, x, y, start=0, end=None):
        """Важные дела именно этой пары в промежутке (start, end), по порядку."""
        out = []
        for e in self.by[x]:
            if e.id <= start or (end and e.id >= end):
                continue
            if e.kind in DEEDS and {e.a, e.b} == {x, y} and not (
                    e.kind == 'deny' and e.why not in ('family', 'serve', 'learn')):
                out.append(e)
            # Освобождение записано на тюремщика, а пленник лежит в delta['free'].
            # Сам себя освободивший (побег) к паре отношения не имеет.
            elif e.kind == 'release' and {e.a, e.delta.get('free')} == {x, y}:
                out.append(e)
        return out

    @staticmethod
    def sign(e, x, y):
        """Добро или зло это дело для пары. Отбить пленника у y значит выступить против y."""
        if e.kind == 'release' and e.delta.get('free') not in (x, y):
            return -1
        return DEEDS[e.kind]

    def settle(self, e):
        """Нападение само по себе не развязка: вернуть то, чем оно кончилось."""
        if e.kind != 'attack':
            return e
        win = self.child(e, 'win', 'contest')
        if not win:
            return None
        return next((z for z in self.kids[win.id]
                     if z.kind in ('kill', 'spare', 'release') and {z.a, z.b} == {e.a, e.b}), None)

    def opening(self, h, root):
        """Вступление героя по прежнему правилу Atlas: взрослый, с делом или желанием."""
        return self.a.opening(h, root, [])

    def case(self, *, hero, root, witness, turn, finish, path, proof, ties, decision, actor,
             end, line_end, power, extra=0):
        """Привести находку к общему виду сцены. Баллы — те же слагаемые, что в drama241."""
        L = self.L
        start = self.opening(hero, root)
        if not start:
            self.stats[kind(root)+': нет вступления'] += 1
            return None
        close = any(self.a.relative(hero, j, finish.id) for j in (finish.a, finish.b) if j != hero)
        weight = dict(turn=max((v for _, v, _ in ties), default=0),
                      closure=CLOSURE.get(finish.kind, 4),
                      stake=8*int(close), decision=6, continuity=7*int(bool(ties)),
                      echo=9*int(len(ties) > 1), exact=5*int(finish.id != witness.id),
                      weak=0, surprise=0, familiar=0)
        ids = sorted({e.id for e in proof if e})
        reason = max(ties, key=lambda t: t[1])[0] if ties else 'effect'
        arc = dict(start=start['job'], opening=start['event'], source='сам', decision=decision,
                   actor=actor.id, end=end, irreversible=finish.id, evidence=ids, power=power.id,
                   origin=hero, initial_fact=root.id, permanent_change=end, terminal=finish.id)
        return dict(seed=self.w.seed, root=root.id, witness=witness.id, turn=turn.id,
                    finish=finish.id, hero=hero, opening=start, kind=kind(root), action='',
                    contrast=extra, reason=reason, setup=0, proof=ids, path=[e.id for e in path],
                    signature=(kind(root), reason, L[turn.id].kind, finish.kind),
                    weight=weight, score=round(sum(weight.values()), 3), focus=turn.id,
                    fallback=False, agency_switch=False, step=4, arc=arc, family=kind(root),
                    ties=[t[0] for t in ties], line=decision+' → '+line_end, variants=1,
                    branches=[dict(finish=finish.id, step=4, decision=actor.id)],
                    endings=[finish.id])

    # ---------- приворотное зелье ----------
    def potions(self):
        """Герой сам выпил зелье. Важно, в КОГО он влюбился и чем это кончилось."""
        L, a = self.L, self.a
        for drink in L[1:]:
            if drink.kind != 'drink':
                continue
            x, maker = drink.a, drink.b
            love = self.child(drink, 'spellbound', 'cause')
            if not love:
                self.stats['любовное зелье: никого не встретил'] += 1
                continue
            y = love.b
            ties = []
            before = self.between(x, y, end=drink.id)
            old = next((e for e in reversed(before) if e.kind in ('deny', 'attack', 'capture', 'rob')), None)
            if old:
                # Зелье бросило героя к тому, с кем он уже был в ссоре или кому отказал.
                ties.append(('старый счёт', 32, old))
            if y == maker:
                ties.append(('влюбился в продавца', 24, drink))
            elif a.relative(y, maker, love.id) == 'spouse':
                ties.append(('супруг продавца', 30, drink))
            other = next((e for e in reversed(self.by[y]) if e.id < love.id and e.kind == 'spellbound'
                          and e.a == y and e.b != x), None)
            if other and not any(e.kind == 'marry' and other.id < e.id < love.id for e in self.by[y]):
                # Возлюбленный сам под зельем и любит третьего.
                ties.append(('оба под зельем', 28, other))
            # Продолжения: брак, отказ у алтаря, свадьба с другим, драка, гибель.
            after = [e for e in self.between(x, y, start=love.id)]
            left = next((e for e in self.kids[love.id] if e.kind in ('runaway', 'jilted')
                         and x in (e.a, e.b)), None)
            wedding = next((e for e in after if e.kind == 'marry'), None)
            fights = [self.settle(e) for e in after if e.kind == 'attack']
            blood = next((e for e in [*(e for e in after if e.kind == 'kill'), *fights]
                          if e and e.kind in ('kill', 'spare')), None)
            beast = next((e for e in self.by[x] if wedding and e.id > wedding.id and
                          e.kind == 'harm_choice' and e.why in ('beast', 'forget') and
                          {e.a, e.b} == {x, y}), None)
            finish = blood or beast or wedding or left
            if not finish:
                self.stats['любовное зелье: любовь ничем не кончилась'] += 1
                continue
            if wedding and finish != wedding:
                ties.append(('брак обернулся бедой', 34, wedding))
            if finish.kind in ('kill', 'spare') and not wedding:
                ties.append(('любовь не остановила', 34, love))
            if not ties:
                self.stats['любовное зелье: обычная влюблённость'] += 1
                continue
            if finish.kind in ('jilted', 'runaway') and not old:
                # Просто отказали — это мелодрама, PV просил её не нести (оценки круга 22).
                self.stats['любовное зелье: только отказ'] += 1
                continue
            end = {'marry': 'в браке с тем, кого не выбирал', 'jilted': 'теряет любовь',
                   'runaway': 'теряет любовь', 'kill': 'гибель из-за любви',
                   'spare': 'щадит любовь', 'harm_choice': 'вредит любимому'}[finish.kind]
            if finish.kind == 'kill':
                end = 'погибает от любимого' if finish.b == x else 'убивает любимого'
            attack = self.link(finish, 'blow', 'contest') if finish.kind == 'kill' else None
            turn = max(ties, key=lambda t: t[1])[2]
            self.stats['любовное зелье: история'] += 1
            yield self.case(hero=x, root=drink, witness=love, turn=turn, finish=finish,
                            path=[drink, love, wedding, finish] if wedding else [drink, love, finish],
                            proof=[old, other if ('оба под зельем', 28, other) in ties else None,
                                   drink, love, wedding, attack, L[finish.delta['source']]
                                   if finish.kind == 'harm_choice' else None, finish],
                            ties=ties, decision='пьёт зелье', actor=drink, end=end,
                            line_end=end, power=love, extra=old.id if old else 0)

    # ---------- похищенная душа ----------
    def souls(self):
        """Герой спускается к дьяволу за чужой душой. Кому помог и чем ему ответили."""
        L, a = self.L, self.a
        for back in L[1:]:
            if back.kind != 'soul_return' or back.delta.get('feat') != 'souls':
                continue
            taken = self.link(back, 'origin')
            if not taken or taken.kind != 'soul_taken':
                self.stats['похищение души: нет ссылки на кражу'] += 1
                continue
            h, v = back.a, back.b
            if not self.human(h) or h == v:
                continue
            ties = []
            kin = a.relative(h, v, back.id)
            before = self.between(h, v, end=back.id)
            old = next((e for e in reversed(before) if self.sign(e, h, v) < 0), None)
            debt = next((e for e in reversed(before) if e.kind == 'soul_return' and e.a == v), None)
            if old:
                ties.append(('спас обидчика', 34, old))
            if debt:
                ties.append(('вернул тот же долг', 36, debt))
            # Прежние походы за душами: неудача с увечьем — настоящая цена упорства.
            tries = [e for e in self.by[h] if e.kind == 'epic_fail' and e.a == h and e.id < back.id
                     and e.delta.get('feat') == 'souls' and e.id > taken.id]
            scar = next((L[i] for e in tries for i, t in e.refs.items()
                         if t == 'result' and L[i].kind == 'maim'), None)
            if scar:
                ties.append(('не отступил после увечья', 26, scar))
            # Что было потом между спасителем и спасённым.
            after = [self.settle(e) if e.kind == 'attack' else e
                     for e in self.between(h, v, start=back.id)]
            answer = next((e for e in after if e and e.kind in
                           ('kill', 'spare', 'release', 'marry', 'soul_return')), None)
            # Дьявол пришёл и за спасителем; вернул его спасённый или кто-то другой.
            caught = next((e for e in self.by[h] if e.kind == 'soul_taken' and e.b == h
                           and e.id > back.id), None)
            finish = answer or back
            if answer:
                ties.append(('ответ спасённого', 37, back))
            if not ties and not kin:
                self.stats['похищение души: спас чужого, и всё'] += 1
                continue
            if finish == back and not (scar or old):
                # Спас родного без цены и последствий: приятно, но финала нет.
                self.stats['похищение души: спасение без цены'] += 1
                continue
            if finish == back:
                end = 'спасает обидчика' if old else 'возвращает душу близкому дорогой ценой'
                if not old and not kin:
                    self.stats['похищение души: цена за чужого'] += 1
                    continue
            else:
                end = {'marry': 'женится на спасённом', 'soul_return': 'спасён тем, кого спас',
                       'spare': 'щажен тем, кого спас' if finish.b == h else 'щадит спасённого',
                       'release': 'спасён тем, кого спас' if finish.delta.get('free') == h else
                                  'спасает снова' if self.sign(finish, h, v) > 0 else
                                  'спасённый идёт против спасителя' if finish.a == v else 'идёт против спасённого',
                       'kill': 'убивает спасённого' if finish.a == h else 'убит тем, кого спас'}[finish.kind]
            blow = self.link(finish, 'blow', 'contest') if finish.kind == 'kill' else None
            motive = self.link(finish, 'decision', 'motive') if finish.kind == 'kill' else None
            if finish.kind == 'soul_return' and not (caught and self.link(finish, 'origin') == caught):
                caught = self.link(finish, 'origin')
            turn = max(ties, key=lambda t: t[1])[2]
            self.stats['похищение души: история'] += 1
            yield self.case(hero=h, root=taken, witness=back, turn=turn, finish=finish,
                            path=[taken, back, finish] if answer else [taken, back],
                            proof=[old, debt, taken, *tries[:2], scar, back,
                                   caught if finish.kind == 'soul_return' else None,
                                   motive, blow, finish],
                            ties=ties, decision='идёт к дьяволу за душой', actor=back, end=end,
                            line_end=end, power=back, extra=old.id if old else 0)

    # ---------- сделка с дьяволом ----------
    def decisive(self, win, x):
        """Победил ли герой только благодаря дару.

        Берём ту же удачу (roll) и вычитаем прибавку сделки. Для боя с чудовищем
        сила умножалась на `wild.multiplier`, поэтому и прибавку умножаем на него.
        """
        d = win.delta
        if d.get('winner') != x or not 0 < d.get('roll', 0) < 1:
            return False
        extra = GIFT*(d.get('wild') or {}).get('multiplier', 1)
        if d['attacker'] == x:
            return d['roll'] >= chance(max(0, d['left']-extra), d['right'])
        return d['roll'] < chance(d['left'], max(0, d['right']-extra))

    def pacts(self):
        """Герой продал что-то своё за силу. Получил ли он желаемое и что отдал."""
        L, a = self.L, self.a
        for pact in L[1:]:
            if pact.kind != 'pact':
                continue
            x = pact.a
            vow = self.link(pact, 'vow')
            if not vow or vow.a != x:
                self.stats['сделка с дьяволом: цель не записана'] += 1
                continue
            # За кого он боролся: спасаемый или погибший близкий записан в клятве как c.
            loved = vow.c if self.human(vow.c) and vow.c != x else 0
            due = next((e for e in self.kids[pact.id] if e.kind == 'pact_due'), None)
            loss = self.child(due, 'maim', 'cause') if due else None
            forgot = next((e for e in self.kids[loss.id] if e.kind == 'harm_choice' and e.why == 'forget'),
                          None) if loss else None
            craft = next((e for e in self.by[x] if loss and e.id > loss.id and e.kind == 'harm_choice'
                          and e.why in ('retrain', 'unlearn') and e.delta.get('source') == loss.id), None)
            wins = [e for e in self.kids[pact.id] if e.kind == 'win' and e.refs[pact.id] == 'pact'
                    and x in (e.a, e.b)]
            got = result = None
            for win in wins:
                target = {vow.b}
                for z in self.kids[win.id]:
                    if z.kind in ('kill', 'release', 'spare') and (z.a in target or z.b in target):
                        got, result = win, z
                        break
                if result:
                    break
            if not result:
                self.stats['сделка с дьяволом: до цели не дошёл'] += 1
                continue
            ties = []
            if result.kind == 'kill' and result.b == x:
                # Дар не помог: погиб от того самого врага.
                ties.append(('дар не помог', 30, vow))
                finish, end = result, 'погибает, несмотря на дар'
                if not loved:
                    self.stats['сделка с дьяволом: гибель без личной причины'] += 1
                    continue
            else:
                if got.delta.get('winner') != x:
                    self.stats['сделка с дьяволом: проиграл и выжил'] += 1
                    continue
                if not self.decisive(got, x):
                    self.stats['сделка с дьяволом: победил бы и без дара'] += 1
                    continue
                if not loss:
                    self.stats['сделка с дьяволом: не дожил до расплаты'] += 1
                    continue
                finish, end = loss, 'победил и заплатил собой'
                if forgot and forgot.b:
                    finish, end = forgot, 'забывает близкого'
                    ties.append(('забыл близкого', 30, pact))
                    if forgot.b == loved:
                        ties.append(('забыл того, ради кого продался', 39, vow))
                elif craft:
                    finish, end = craft, 'теряет своё дело'
                    ties.append(('отдал своё дело', 28, pact))
                if loved:
                    ties.append(('ради близкого', 24, vow))
                if not ties:
                    self.stats['сделка с дьяволом: расплата ни с чем не связана'] += 1
                    continue
            turn = max(ties, key=lambda t: t[1])[2]
            cause = self.link(vow, 'cause')
            contest = self.link(got, 'contest')
            self.stats['сделка с дьяволом: история'] += 1
            yield self.case(hero=x, root=pact, witness=got, turn=turn, finish=finish,
                            path=[pact, got, result, finish],
                            proof=[cause, vow, pact, contest, got, result, due if loss else None,
                                   loss if finish != result else None, finish],
                            ties=ties, decision='продаёт себя за силу', actor=pact, end=end,
                            line_end=end, power=got)

    def cases(self):
        """Все истории трёх чудес. Зовёт `round242.judge`."""
        return [s for find in (self.potions, self.souls, self.pacts) for s in find() if s]
