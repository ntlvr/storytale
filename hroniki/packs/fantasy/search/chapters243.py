"""Круг 24.2. Жизнь героя, разложенная на главы.

Зачем. PV о десятке 24.1б: «они все одинаковые». Книга строилась по цепочке
одного чуда, остальная жизнь выбрасывалась. Мельничиха Бенета в книге просто
сходила к дьяволу, а в журнале до этого сама лишалась души, продала дьяволу сон
и ослепла у врат ада. Теперь журнал сначала режется на главы, а книгу собирает
из связанных глав одной жизни `search/weave243.py`.

Поток данных: журнал мира -> `Life(w).chapters(h)` -> список `Chapter`
-> `weave243.weave` (выбор глав) -> `tell243.Teller` (карточки).

Глава — законченное событие жизни: подвиг, месть, плен, проклятие, сделка.
Она хранит номера событий журнала (`ids`), людей (`cast`) и данные для текста
(`d`). Сюжетов здесь нет: какие главы сойдутся в одной книге, решает журнал.
"""
from collections import defaultdict
from dataclasses import dataclass, field

# Кого PV называет боссами: дракон, ледяной великан.
GREAT = ('hoard', 'frost')
# Подвиги, о которых есть что рассказать. Спасательный конвой и обоз со
# святыней пропускаем: это «военная сводка», забракованная PV в 23.1–23.2.
FEATS = ('necromancer', 'frost', 'tribute', 'seal', 'souls', 'undying', 'underworld', 'egg', 'cleanse', 'bridge')
# Ссылки, которые говорят о силе и снаряжении, а не о причине события.
NOISE = {'training', 'kit', 'practice', 'support', 'affliction', 'risk', 'chain', 'title', 'access', 'hostile',
         'army', 'body', 'wyrm', 'spirit', 'heard', 'arrival', 'departure_risk', 'trade', 'war', 'previous'}


@dataclass
class Chapter:
    key: str                      # вид главы, по нему же считается разнообразие
    a: int                        # первое событие
    z: int                        # последнее событие
    ids: set                      # все события главы
    cast: set                     # названные участники кроме героя
    epic: bool = False            # боссы, ад, подвиги; False — бытовая глава
    mass: float = 1               # вес главы самой по себе
    end: str = ''                 # чем может закончить книгу; '' — финалом не бывает
    d: dict = field(default_factory=dict)

    @property
    def tag(self):
        """Вид с уточнением: подвиги и проклятия различаются по содержанию."""
        return self.key+(':'+self.d['feat'] if 'feat' in self.d else ':'+self.d['trouble'] if 'trouble' in self.d else '')


class Life:
    """Индексы журнала и сборка глав. Мир не меняется."""

    def __init__(self, w):
        self.w, self.L, self.p = w, w.log, w.p
        self.of = defaultdict(list)          # житель -> его события
        self.kids = defaultdict(list)        # событие -> кто на него ссылается
        self.by = defaultdict(list)          # вид события -> события
        self.unions = {}                     # пара -> первая свадьба
        for e in self.L[1:]:
            for i in {e.a, e.b, e.c}-{0}:
                self.of[i].append(e)
            for r in e.refs:
                self.kids[r].append(e)
            self.by[e.kind].append(e)
            if e.kind == 'marry':
                self.unions.setdefault(frozenset((e.a, e.b)), e.id)
        self.died = {}
        for e in self.by['natural']+self.by['sealed_inside']:
            self.died.setdefault(e.a, e)
        for e in self.by['kill']:
            self.died.setdefault(e.b, e)

    # ---------- связи ----------
    def human(self, i):
        return bool(i) and i in self.p and not self.p[i].beast

    def ref(self, e, tag):
        n = next((r for r, t in e.refs.items() if t == tag), 0) if e else 0
        return self.L[n] if n else None

    def kid(self, e, kind, **want):
        """Первое следствие события e нужного вида."""
        return next((x for x in self.kids[e.id] if x.kind == kind
                     and all(getattr(x, k) == v for k, v in want.items())), None) if e else None

    def kin(self, i, j, at):
        """Родня по крови или браку на момент события at."""
        if not self.human(i) or not self.human(j) or i == j:
            return False
        x, y = self.p[i].parents or (), self.p[j].parents or ()
        return j in x or i in y or bool(set(x) & set(y)) or 0 < self.unions.get(frozenset((i, j)), 0) <= at

    def roots(self, ids, depth=5):
        """Предки событий ids по смысловым ссылкам: из чего глава выросла."""
        seen, front = set(ids), set(ids)
        for _ in range(depth):
            front = {r for n in front for r, t in self.L[n].refs.items() if t not in NOISE}-seen
            seen |= front
        return seen

    # ---------- главы ----------
    def chapters(self, h):
        """Все главы жизни h по времени. Вход: номер жителя."""
        self.h = h
        end = self.died.get(h)
        self.last = end.id if end else len(self.L)
        self.mine = self.of[h]
        out = []
        for part in (self.soul, self.quests, self.pacts, self.revenge, self.beasts, self.tribute, self.captivity,
                     self.rescue, self.curses, self.organs, self.lord, self.raised, self.potions, self.weddings,
                     self.thrones, self.betrayals, self.treasure, self.denied, self.death,
                     self.stone, self.glory, self.djinn, self.hearts, self.plague, self.ruins):
            out.extend(part())
        out.sort(key=lambda c: (c.a, c.z))
        return out

    def ch(self, key, events, cast=(), **kw):
        ids = {e.id for e in events if e}
        cast = {i for i in cast if i and i in self.p and i != self.h and self.p[i].beast not in ('devil', 'spirit')}
        return Chapter(key, min(ids), max(ids), ids, cast, **kw)

    def soul(self):
        """Дьявол украл душу героя, кто-то спустился за ней."""
        for e in self.mine:
            if e.kind != 'soul_taken' or e.b != self.h:
                continue
            back = self.kid(e, 'soul_return', b=self.h)
            if back and self.human(back.a) and back.id < self.last and back.a != self.h:
                yield self.ch('своя душа', [e, back], [back.a], epic=True, mass=3, d=dict(taken=e, back=back))

    def quests(self):
        """Подвиги: клятва, испытание, цена, исход."""
        for vow in self.mine:
            if vow.kind != 'vow' or vow.why != 'epic' or vow.a != self.h or vow.delta.get('feat') not in FEATS:
                continue
            feat = vow.delta['feat']
            z = next((x for x in self.kids[vow.id] if x.kind in ('epic_win', 'epic_fail')), None)
            mine = [x for x in self.kids[vow.id] if x.a == self.h or x.b == self.h]
            scar = next((x for x in mine if x.kind == 'maim'), None)
            trial = next((x for x in mine if x.kind == 'ash_trial'), None)
            fight = next((x for x in mine if x.kind == 'attack' and x.a == self.h), None)
            win = self.kid(fight, 'win')
            fate = next((x for x in self.kids[win.id] if x.kind in ('kill', 'capture', 'spare', 'wound')), None) if win else None
            back = [x for x in mine if x.kind == 'soul_return']
            hexed = next((x for x in mine if x.kind == 'hex'), None)
            shut = next((x for x in mine if x.kind == 'sealed_inside'), None)
            flee = next((x for x in mine if x.kind == 'rethink'), None)
            if not z and self.last == len(self.L):
                continue
            won = bool(z and z.kind == 'epic_win')
            if not won and not (scar or fate or (feat == 'necromancer' and flee and z)):
                # Ничего не случилось: бросил или опоздал. Рассказывать нечего,
                # кроме случая, когда смерть застала героя в пути к цели.
                if z or feat not in ('undying', 'underworld', 'souls', 'egg'):
                    continue
            lord = vow.b if feat == 'necromancer' else 0
            dead = back[0].b if feat == 'underworld' and back else vow.b if feat == 'underworld' else 0
            died = bool(shut or (fate and fate.kind == 'kill' and fate.b == self.h))
            end = ('гибнет на подвиге' if died else 'подвиг' if won else 'цена подвига' if scar else
                   'поражение' if fate else '')
            yield self.ch('подвиг', [vow, z, scar, trial, win, fate, hexed, shut, *back], [lord, dead], epic=True,
                          mass=4 if won or died else 2.5 if scar or fate else 1, end=end,
                          d=dict(feat=feat, vow=vow, z=z, won=won, scar=scar, fight=fight, win=win, fate=fate,
                                 back=back, hexed=hexed, shut=shut, flee=flee))

    def pacts(self):
        """Сделка с дьяволом ради конкретной цели и расплата через год."""
        for e in self.mine:
            if e.kind != 'pact' or e.a != self.h:
                continue
            vow = self.ref(e, 'vow')
            if not vow or vow.a != self.h or vow.why not in ('avenge', 'save', 'hunt', 'revolt', 'epic'):
                continue
            due = self.kid(e, 'pact_due')
            loss = self.kid(due, 'maim')
            win = next((x for x in self.kids[e.id] if x.kind == 'win' and x.delta.get('winner') == self.h), None)
            got = next((x for x in self.kids[win.id] if x.kind in ('kill', 'release', 'spare')), None) if win else None
            # Победа над кем-то другим на том же пути обещанного не исполняет.
            if got and got.kind != 'release' and vow.b not in (got.a, got.b):
                got = None
            forgot = next((x for x in self.kids[loss.id] if x.kind == 'harm_choice' and x.why == 'forget'
                           and self.human(x.b)), None) if loss else None
            if not loss:
                continue
            goal = vow.b if vow.b in self.p else 0
            yield self.ch('сделка', [vow, e, win, got, due, loss, forgot], [goal, vow.c, forgot.b if forgot else 0],
                          epic=True, mass=3, end='расплата',
                          d=dict(vow=vow, pact=e, win=win, got=got, due=due, loss=loss, forgot=forgot))

    def deed(self, motive):
        """За что мстят: событие, о котором герой узнал."""
        fact = self.L[motive.delta['fact']] if 'fact' in motive.delta else motive
        return fact if fact.kind in ('kill', 'turn') or (fact.kind == 'harm_choice' and fact.why == 'beast') else None

    def revenge(self):
        """Месть: повод и последняя схватка. Прошлые неудачи считаются числом."""
        groups = defaultdict(list)
        for e in self.mine:
            if e.kind == 'attack' and e.why == 'avenge' and e.a == self.h:
                motive = self.ref(e, 'motive')
                if motive:
                    groups[motive.id].append(e)
        for n, tries in groups.items():
            cause = self.deed(self.L[n])
            win = self.kid(tries[-1], 'win')
            if not cause or not win:
                continue
            foe = tries[-1].b
            hurt = cause.b if cause.kind in ('kill', 'harm_choice') else 0
            # Исход именно этих двоих: в том же бою мог погибнуть и чужой помощник.
            fate = next((x for x in self.kids[win.id] if x.kind in ('kill', 'spare', 'capture') and {x.a, x.b} == {self.h, foe}), None)
            if not fate or cause.a != foe or (hurt != self.h and not self.kin(self.h, hurt, tries[0].id)):
                continue
            end = ('месть' if fate.kind == 'kill' and fate.a == self.h else
                   'гибнет от врага' if fate.kind == 'kill' else 'пощада' if fate.kind == 'spare' else '')
            yield self.ch('месть', [cause, *tries, win, fate], [foe, hurt], mass=2, end=end,
                          epic=self.p[foe].beast in GREAT, d=dict(cause=cause, tries=tries, win=win, fate=fate, foe=foe, hurt=hurt))

    def beasts(self):
        """Герой сам убил чудовище не из мести."""
        for e in self.mine:
            if e.kind == 'kill' and e.a == self.h and self.p[e.b].beast and e.why in ('hunt', 'ambush'):
                great = self.p[e.b].beast in GREAT
                yield self.ch('чудовище', [e], [e.b], epic=great, mass=5 if great else .3,
                              end='победа над чудовищем' if great else '', d=dict(kill=e, trouble=self.p[e.b].beast))

    def tribute(self):
        """Дракон потребовал человека, и отдали героя."""
        for e in self.mine:
            if e.kind != 'capture' or e.why != 'tribute' or e.b != self.h:
                continue
            free = next((x for x in self.mine if x.id > e.id and x.kind in ('free', 'release', 'ransom')
                         and x.delta.get('free') == self.h), None)
            if free:
                hero = 0
                if free.kind == 'free':
                    dead = self.ref(free, 'dead')
                    hero = dead.a if dead and dead.kind == 'kill' else 0
                    oath = self.ref(free, 'cause')
                    hero = oath.a if oath and oath.kind == 'epic_oath' else hero
                else:
                    hero = free.a
                if self.human(hero) or hero == self.h:
                    yield self.ch('дань дракону', [e, free], [hero], epic=True, mass=4, d=dict(cell=e, free=free, saver=hero))

    def captivity(self):
        """Героя взяли в плен, кто-то его вытащил."""
        for e in self.mine:
            if e.kind != 'capture' or e.b != self.h or e.why == 'tribute' or not self.human(e.a):
                continue
            free = next((x for x in self.kids[e.id] if x.kind in ('release', 'ransom') and x.delta.get('free') == self.h
                         and x.a != self.h), None)
            if free:
                yield self.ch('плен', [e, free], [e.a, free.a], mass=1.5, d=dict(cell=e, free=free))

    def rescue(self):
        """Герой вытащил близкого из плена."""
        for e in self.mine:
            free = e.delta.get('free')
            if e.kind in ('release', 'ransom') and e.a == self.h and self.human(free) and free != self.h:
                cell = self.ref(e, 'cell')
                if cell:
                    great = self.p[cell.a].beast in GREAT
                    yield self.ch('выручил', [cell, e], [cell.a, free], epic=great, mass=3 if great else 1.5,
                                  end='спасение' if self.kin(self.h, free, e.id) else '', d=dict(cell=cell, free=e, who=free))

    def curses(self):
        """Проклятие и то, что оно натворило: напал на близкого, родные не узнали."""
        for e in self.mine:
            if e.kind != 'hex' or e.a != self.h:
                continue
            hits = [x for x in self.mine if x.id > e.id and x.kind == 'harm_choice' and x.a == self.h
                    and x.delta.get('source') == e.id and x.why in ('beast', 'forget', 'reject') and self.human(x.b)]
            near = [x for x in hits if self.kin(self.h, x.b, x.id)]
            hit = (near or hits or [None])[0]
            cure = self.kid(e, 'cleanse', a=self.h)
            source = self.ref(e, 'cause')
            slain = None
            if e.why == 'curse_pass' and source:
                slain = self.ref(source, 'cause')
                slain = slain if slain and slain.kind == 'kill' and slain.a == self.h else None
            healer = cure.b if cure and self.human(cure.b) else 0
            if not (hit or slain or healer):
                continue                            # наложили и сняли: рассказать нечего
            if e.why == 'epic' and not hit:
                continue                            # об этом проклятии скажет сам подвиг
            yield self.ch('проклятие', [e, hit, cure], [hit.b if hit else 0, healer, slain.b if slain else 0],
                          mass=3 if near else .2, end='удар по близкому' if near else '',
                          d=dict(trouble=e.delta['trouble'], hex=e, hit=hit, near=bool(near), cure=cure, slain=slain, healer=healer))

    def organs(self):
        """Пересадил себе орган чудовища и сам стал чудовищем."""
        for e in self.mine:
            if e.kind != 'organ_graft' or e.a != self.h:
                continue
            turn = next((x for x in self.mine if x.id > e.id and x.kind == 'form_change'
                         and x.why == e.delta['species'] and x.a == self.h), None)
            loss = next((x for x in self.mine if x.id > e.id and x.kind == 'maim' and x.why == 'organ_graft'), None)
            if turn:
                yield self.ch('стал чудовищем', [e, loss, turn], [e.b], epic=True, mass=4,
                              d=dict(graft=e, turn=turn, trouble=e.delta['species']))

    def lord(self):
        """Герой сам великий некромант."""
        start = next((e for e in self.mine if e.kind == 'dark_lord' and e.a == self.h), None)
        if not start:
            return
        rise = [e for e in self.mine if e.kind == 'dead_rise' and e.a == self.h]
        if len(rise) < 5:
            return
        lich = next((e for e in self.mine if e.kind == 'form_change' and e.why == 'lich'), None)
        foes = [e for e in self.mine if e.kind == 'vow' and e.why == 'epic' and e.b == self.h]
        saved = next((e for e in self.mine if e.kind == 'form_life' and e.a == self.h), None)
        yield self.ch('великий некромант', [start, *rise[:1]], [start.b], epic=True, mass=5,
                      d=dict(start=start, rise=rise, foes=foes))
        if lich:
            yield self.ch('стал личом', [lich, saved], [saved.b if saved else 0], epic=True, mass=4, d=dict(lich=lich, saved=saved))

    def raised(self):
        """Герой поднял мертвеца, и кто-то пришёл за ним. Или подняли самого героя."""
        for e in self.mine:
            if e.kind == 'bind_body' and e.a == self.h and self.human(e.b):
                love = self.kid(e, 'deathless_love')
                ask = self.kid(e, 'ask_rest')
                rest = self.kid(e, 'rest_granted')
                near = self.kin(self.h, e.b, e.id)
                if love or ask or near:
                    yield self.ch('поднял мертвеца', [e, love, ask, rest], [e.b, ask.a if ask else 0], mass=4 if love or near else 2.5,
                                  end='отпустил мертвеца' if rest else 'не отпустил мертвеца' if ask else '',
                                  d=dict(bind=e, love=love, ask=ask, rest=rest))
            if e.kind in ('bind_body', 'dead_rise') and e.b == self.h and e.id > self.last:
                yield self.ch('поднят из могилы', [e], [e.a], epic=e.kind == 'dead_rise', mass=1, end='слуга после смерти', d=dict(bind=e))

    def potions(self):
        """Приворотное зелье: кого полюбил и чем это кончилось."""
        for e in self.mine:
            love = self.kid(e, 'spellbound', a=self.h) if e.kind == 'drink' and e.a == self.h else None
            if not love or not self.human(love.b):
                continue
            wed = next((x for x in self.mine if x.id > love.id and x.kind == 'marry' and {x.a, x.b} == {self.h, love.b}), None)
            lost = next((x for x in self.mine if x.id > love.id and x.kind == 'jilted' and x.a == self.h and x.c == love.b), None)
            if wed or lost:
                yield self.ch('зелье', [e, love, wed or lost], [love.b, lost.b if lost and not wed else 0], mass=3.5,
                              d=dict(drink=e, love=love, wed=wed, lost=None if wed else lost))

    def weddings(self):
        for e in self.mine:
            if e.kind == 'marry':
                yield self.ch('свадьба', [e], [e.b if e.a == self.h else e.a], mass=.5, end='свадьба', d=dict(wed=e))

    def thrones(self):
        """Герой взял власть силой или потерял её."""
        for e in self.mine:
            if e.kind == 'crown' and e.why == 'victory':
                up = e.a == self.h
                yield self.ch('трон' if up else 'свергнут', [e], [e.b if up else e.a], epic=True, mass=3.5,
                              end='трон' if up else 'свергнут', d=dict(crown=e))

    def betrayals(self):
        """Герой предал того, кому помогал, или предали его."""
        for e in self.mine:
            if e.kind == 'turn' and self.human(e.b) and self.human(e.c) and self.h in (e.a, e.b):
                own = e.a == self.h
                yield self.ch('предал' if own else 'предан', [e], [e.b if own else e.a, e.c], mass=2, d=dict(turn=e))

    def treasure(self):
        """Вскрыл сокровищницу, а из неё открылись врата ада."""
        for e in self.mine:
            if e.kind == 'gate_open' and e.a == self.h:
                yield self.ch('открыл врата ада', [self.ref(e, 'origin'), e], epic=True, mass=4, d=dict(gate=e))

    def denied(self):
        """Не взяли на службу. Само по себе пустяк, но так начинаются мятежи."""
        for e in self.mine:
            if e.kind == 'deny' and e.why == 'serve' and e.a == self.h and self.human(e.b):
                yield self.ch('отказ', [e], [e.b], mass=.5, d=dict(deny=e))

    # ---------- бытовые чудеса и семейные дела ----------
    def stone(self):
        """Василиск обратил в камень, через годы чары спали (revive/stone)."""
        for e in self.mine:
            if e.kind != 'revive' or e.a != self.h:
                continue
            curse = self.ref(e, 'curse')
            gone = (e.day-curse.day)//360 if curse else 0
            if gone >= 3:                           # меньше трёх лет — просто неприятность
                yield self.ch('камень', [curse, e], mass=4, end='ожил', d=dict(curse=curse, wake=e, gone=gone))

    def glory(self):
        """Подвиг героя молва приписала другому (legend_stolen), иногда правда вернулась."""
        for e in self.mine:
            fact = e.delta.get('fact')
            if e.kind != 'legend_stolen' or e.c != self.h or not fact:
                continue
            thief = e.delta.get('credit')
            if not self.human(thief) or thief == self.h:
                continue
            back = next((x for x in self.mine if x.id > e.id and x.kind == 'legend_reclaimed' and x.c == self.h
                         and x.delta.get('fact') == fact), None)
            yield self.ch('украли славу', [e, back], [thief], mass=2.5, end='славу вернули' if back else 'слава досталась другому',
                          d=dict(lie=e, back=back, thief=thief, fact=self.L[fact]))

    def djinn(self):
        """Просьбы к джинну: вернуть утраченное или сделать правителем."""
        for e in self.mine:
            if e.kind == 'maim' and e.why == 'accident' and e.a == self.h:
                yield self.ch('увечье', [e], mass=1, d=dict(scar=e))
            if e.kind == 'restore' and e.a == self.h and self.ref(e, 'cause'):
                yield self.ch('исцеление', [e], mass=2, end='исцеление',
                              d=dict(back=e, fact=self.ref(e, 'cause')))
            if e.kind == 'tin_crown' and e.a == self.h:
                yield self.ch('оловянная корона', [self.ref(e, 'cause'), e], mass=4, end='оловянная корона', d=dict(crown=e))

    def hearts(self):
        """Побег от жениха, запрет родителей, любимый человек ушёл к другому."""
        for e in self.mine:
            if e.kind == 'runaway' and e.a == self.h:
                yield self.ch('побег', [e], [e.b, e.c], mass=2.5, d=dict(run=e))
            if e.kind == 'parent_veto' and e.b == self.h:
                wed = next((x for x in self.kids[e.id] if x.kind == 'marry' and self.h in (x.a, x.b)), None)
                obey = self.kid(e, 'obey', a=self.h)
                if wed or obey:
                    yield self.ch('запрет родителей', [e, wed or obey], [e.a, e.c], mass=2.5, d=dict(veto=e, wed=wed, obey=obey))
            if e.kind == 'jilted' and e.a == self.h:
                yield self.ch('любовь ушла', [e], [e.b, e.c], mass=2, d=dict(lost=e))

    def plague(self):
        """Чума и лекарство, которое сварил кто-то из знакомых."""
        for e in self.mine:
            pill = self.ref(e, 'remedy') if e.kind == 'cure' and e.why == 'plague' and e.a == self.h else None
            if pill and self.human(pill.a) and pill.a != self.h:
                yield self.ch('чума', [e], [pill.a], mass=2, d=dict(cure=e, healer=pill.a))

    def ruins(self):
        """Завал в древних руинах: кто кого откопал. И находка сокровища."""
        for e in self.mine:
            if e.kind == 'pulled_out' and self.human(e.b) and self.human(e.a):
                down = self.ref(e, 'rescue')
                if down:
                    yield self.ch('завал', [down, e], [e.a, e.b], mass=3, end='спасение' if e.a == self.h else '', d=dict(down=down, out=e))
            if e.kind == 'vault_open' and e.a == self.h and not any(x.kind == 'gate_open' for x in self.kids[e.id]):
                yield self.ch('сокровище', [e], mass=.5, end='сокровище', d=dict(vault=e))

    def death(self):
        """Смерть героя и месть за него."""
        e = self.died.get(self.h)
        if not e or e.kind == 'sealed_inside':
            return
        if e.kind == 'kill':
            yield self.ch('убит', [e], [e.a], epic=self.p[e.a].beast in GREAT, mass=2, end='убит', d=dict(kill=e))
            pay = next((x for x in self.by['kill'] if x.id > e.id and x.b == e.a and self.human(x.a)
                        and self.kin(self.h, x.a, e.id)), None)
            if pay:
                yield self.ch('отомстили за героя', [pay], [pay.a, pay.b], mass=2, end='отомстили за героя', d=dict(kill=pay))
        else:
            yield self.ch('своя смерть', [e], mass=.5, end='своя смерть', d=dict(end=e))
