"""Круг 24.3. Рассказ с объяснениями: откуда сила, зачем полез в бой, кто кого убил.

Наследник `tell243.Teller`: переписаны только главы, на которых PV споткнулся.
Все справки берутся из журнала через `chapters244.Life`, выдуманных мотивов нет.
Зовёт `round244.books`.
"""
from .chapters244 import FIGHTERS
from .tell243 import Teller as Old, cap

# Чей облик принимает герой, родительный падеж («в облике…»).
SHAPES = dict(hoard='дракона', troll='тролля', basilisk='василиска', spider='гигантского паука', firebird='жар-птицы')

# Подвиги вне книги, после которых герой вырос: глагол и чем кончилось.
EPICS = dict(cleanse=('снял', 'порчу с соседних деревень'), evacuate=('увёл', 'людей из-под удара'), bridge=('построил', 'мост в обход тролля'),
             tribute=('избавил', 'родные места от дани дракону'), frost=('спас', 'поля ото льда'), underworld=('вернулся', 'из царства мёртвых'),
             souls=('вынес', 'души из ада'), necromancer=('победил', 'великого некроманта'))

SLIM = .25       # вероятность победы из журнала (win.probability), ниже которой она почти чудо
POOR = .35       # своя оценка шансов героя (risk.expected), ниже которой он шёл почти на верную смерть

# Путь и ступень -> чем герой стал, для мужчины и для женщины.
PATHS = {
    ('knight', 1): ('научился сражаться', 'научилась сражаться'), ('knight', 2): ('стал опытным воином', 'стала опытной воительницей'),
    ('mage', 1): ('научился колдовать', 'научилась колдовать'), ('mage', 2): ('стал сильным магом', 'стала сильной волшебницей'),
    ('hunter', 1): ('научился охотиться', 'научилась охотиться'), ('hunter', 2): ('стал опытным охотником', 'стала опытной охотницей'),
    ('barbarian', 1): ('научился драться', 'научилась драться'), ('barbarian', 2): ('стал грозой всей округи', 'стала грозой всей округи'),
    ('paladin', 1): ('научился снимать проклятия', 'научилась снимать проклятия'), ('paladin', 2): ('стал паладином', 'стала паладином'),
    ('necromancer', 1): ('научился тёмной магии', 'научилась тёмной магии'), ('necromancer', 2): ('стал сильным чернокнижником', 'стала сильной чернокнижницей'),
}
# Главы, которым нужно умение: перед первой из них читатель должен узнать, откуда оно.
FIGHTS = {'подвиг', 'сделка', 'месть', 'чудовище', 'ограблен', 'выручил', 'трон', 'мстили герою', 'великий некромант'}


# Потери, вред которых сам не виден (PV: «потеряла чувство страха, разве это плохо?»).
# Смысл — поле effect в troubles_data.LOSSES и порог риска в courage21 (без страха он .08 вместо
# примерно .5, то есть человек лезет почти в любой бой). {o} он/она, {e} его/её, {l} лез/лезла.
HARM = dict(fear='Теперь {o} {l} в любую драку, даже безнадёжную', shadow='Теперь {e} боялись и не брали в отряд',
            laugh='Друзья стали {e} сторониться')


class Teller(Old):
    NAMES = Old.NAMES | {'ограблен': 'robbed', 'мстили герою': 'hunted'}

    def tell(self, book):
        self.harmed = set()
        self.after = self.life.afterlife(book['hero']) if 'поднят из могилы' not in book['tags'] else None
        return super().tell(book)

    def lose(self, scar):
        """Потеря и, если вред неочевиден, чем она плоха. Второй раз за книгу не объясняем."""
        text, kind = super().lose(scar), scar.delta['loss']
        if scar.kind == 'restore' or kind not in HARM or kind in self.harmed:
            return text
        self.harmed.add(kind)
        return text+'. '+HARM[kind].format(o=self.pro(self.h), e=self.pro(self.h, 'a'), l=self.sex(self.h, 'лез', 'лезла'))

    def lament(self, d):
        """Чью душу герой возвращает. Мир зовёт в этот поход только ради родителей, детей и
        друзей (`epics._epic_choices`), поэтому не родня — значит, друг, и читатель должен это знать."""
        text, i = super().lament(d), d['vow'].b
        if not self.life_human(i) or self.kin(i, self.h, d['vow'].id):
            return text
        head, soul, tail = text.partition(' душу ')
        name = self.n(i, 'g')
        return head+soul+self.sex(i, 'друга ', 'подруги ')+name+tail.partition(name)[2]

    # ---------- рост героя ----------
    def asides(self, steps):
        """Рост героя отдельными карточками: выучился и стал мастером, каждая со своим поводом.

        PV: «жил-был конюх, и сразу он уже был воином, странно читается». Поэтому не
        приписка «к тому времени», а событие hero_promotion на своём месте во времени.
        Берём не больше двух ступеней и только те, что были до последнего боя книги.
        """
        # Главы уже разобраны, но ни одна карточка не сказана: имена, задетые при разборе,
        # читателю ещё не представлены (иначе «Рагнар поверил слуху», а кто он, непонятно).
        self.named.clear()
        h, fights = self.h, [c.z for c in self.book if c.key in FIGHTS]
        if not fights:
            return
        ups = [e for e in self.life.of[h] if e.kind == 'hero_promotion' and e.a == h and e.id < max(fights)]
        first = next((e for e in ups if e.delta['rank'] == 1), None)
        best = next((e for e in ups if e.delta['rank'] >= 2), None)
        if first and (self.p[h].job in FIGHTERS or best and best.id < min(c.a for c in self.book)):
            first = None                       # воину не удивляются, а до начала книги хватит одной карточки
        if first and best and first.delta['origin'] == best.delta['origin']:
            first = None                       # две ступени за один поступок — одна карточка
        homes = set()
        for e in (best, first):
            if e:
                n = max((k for k, c in enumerate(self.book) if c.a <= e.id), default=0)
                # Вырос посреди главы, которую читатель и так видит: скажем после неё.
                home = next((c for c in self.book if c.ids & ({e.delta['origin']} | {x.id for x in self.life.kids[e.delta['origin']] if x.kind == 'kill'})
                             or c.a <= e.id <= c.z and any(x in c.ids for x in e.refs)), None)
                if home and home.z in homes:   # «после этого… после этого…»: хватит старшей ступени
                    continue
                homes |= {home.z} if home else set()
                if not home and self.p[h].job in FIGHTERS and not self.occasion(e):
                    continue                   # «воительница стала опытной воительницей» без повода ничего не говорит
                yield home.z if home else e.id, n, e, lambda e=e, home=home: self.grown(e, home)

    def occasion(self, e):
        """Есть ли у роста повод, который умеет назвать `grown` (вид события delta.origin)."""
        o = self.L[e.delta['origin']]
        other = o.b if o.a == self.h else o.a
        return o.kind in ('study', 'practice', 'cleanse', 'epic_win', 'ransom', 'release') or \
            o.kind in ('serve', 'aid', 'win') and self.life_human(other) or o.kind == 'kill'

    def grown(self, e, home=None):
        """Фраза о росте: повод (событие delta.origin) и чем герой стал."""
        h, H, v = self.h, self.H, self.v
        now = PATHS[e.why, min(e.delta['rank'], 2)][self.p[h].female]
        o = self.L[e.delta['origin']]
        if home and o.kind == 'vault_open':    # научился не после клада, а пока до него добирался
            return f'по дороге к сокровищам {H} {now}'
        if home:                               # повод читатель только что видел
            return f'после этого {H} {now}'
        other = o.b if o.a == h else o.a
        near = self.life_human(other)
        why = ''
        if o.kind == 'serve' and near:
            why = f'{H} {v(h, "поступил")} на службу к {self.who(other, "d", at=o.id)}'
        elif o.kind == 'study':
            why = f'{H} {v(h, "учился")} {"у "+self.who(other, "g", at=o.id) if near else "несколько лет"}'
        elif o.kind == 'practice':
            why = f'{H} много {v(h, "тренировался")}'
        elif o.kind == 'aid' and near:
            why = f'{H} {v(h, "вступился")} в бою за {self.who(o.b, "a", at=o.id)}'
        elif o.kind == 'win' and near:
            fight = self.life.ref(o, 'contest')
            news = self.life.ref(fight, 'motive') if fight and fight.why == 'avenge' and fight.a == other else None
            dead = self.L[news.delta['fact']] if news and 'fact' in news.delta else None
            slain = next((x for x in self.life.kids[o.id] if x.kind == 'kill' and x.a == h and x.b == other), None)
            if dead and dead.kind == 'kill' and dead.a != h:
                # Мстили по ложному слуху (news.belief — герой, news.true — другой).
                mercy = any(x.kind == 'spare' and x.a == h and x.b == other and x.id < o.id for x in self.life.of[h])
                back = mercy and any(c.tag == 'подвиг:underworld' and c.d['vow'].b == other for c in self.book)
                # Пощада сделала их друзьями: без этого непонятно, зачем герой потом идёт за душой врага.
                old = f'{H} {v(h, "пощадил")} в бою {self.who(other, "a", at=o.id)}, и они подружились. ' if back else ''
                self.named |= {other} if back else set()
                line = old+f'{self.who(other, at=o.id)} {v(other, "поверил")} слуху, будто {H} {v(h, "убил")} {self.who(dead.b, "a", subj=other, at=o.id)}, и {v(other, "пришёл")} мстить. {H} {v(h, "отбился")}'
                return line+(f' и {v(h, "убил")} {self.pro(other, "a")}' if slain else '')+f'. Так {self.pro(h)} {now}'
            why = (f'{self.who(other, at=o.id)} {v(other, "напал")} на {self.n(h, "a")}, но {H} {v(h, "отбился")}' if fight and fight.a != h else
                   f'{H} {v(h, "победил")} в бою {self.who(other, "a", at=o.id)}')
        elif o.kind == 'release' and o.delta.get('free') == h:
            why = f'{H} {v(h, "сбежал")} из плена'
        elif o.kind in ('ransom', 'release') and self.life_human(o.delta.get('free')):
            why = f'{H} {v(h, "выручил")} из плена {self.who(o.delta["free"], "a", at=o.id)}'
        elif o.kind == 'cleanse':
            who = o.a if o.a != h else o.b
            why = f'{H} {v(h, "снял")} проклятие'+(f' с {self.who(who, "g", at=o.id)}' if self.life_human(who) else '')
        elif o.kind == 'kill' and other:
            why = f'{H} {v(h, "убил")} {self.who(other, "a", at=o.id)}'
        elif o.kind == 'epic_win':
            why = EPICS.get(o.delta['feat'], '') and f'{H} {v(h, EPICS[o.delta["feat"]][0])} {EPICS[o.delta["feat"]][1]}'
        return (why+' и ' if why else H+' ')+now

    # ---------- подвиги ----------
    def t_quest(self, d):
        vow, feat = d['vow'], d['feat']
        steps = list(super().t_quest(d))
        first, goal = steps[0]
        call = self.life.ref(vow, 'cause')
        origin = self.life.ref(call, 'origin') if call else None
        song = self.life.song(vow)
        before = [c for c in self.book[:self.now] if c.key == 'подвиг' and c.d.get('won')]

        def start():
            h, H, v = self.h, self.H, self.v
            text = goal()
            lost = origin.b if origin and origin.kind in ('soul_taken', 'dead_rise') else 0
            if feat == 'souls' and self.life_human(lost) and self.kin(lost, h, vow.id):
                text = f'дьявол украл душу {self.who(lost, "g", at=vow.id)}, и {H} {v(h, "поклялся")} её вернуть'
            elif feat == 'souls' and 'своя душа' in self.keys:
                text = f'{H} {v(h, "решил")} отнять у дьявола и чужие души'
            elif feat == 'seal' and 'открыл врата ада' in self.keys:
                text = f'{H} {v(h, "поклялся")} запечатать врата ада, которые {self.sex(h, "сам открыл", "сама открыла")}'
            if feat == 'underworld' and vow.b in self.life.died and self.life.died[vow.b].kind == 'kill' and self.life.died[vow.b].a == h:
                text = text.split('. ')[0]+f', {self.sex(vow.b, "которого", "которую")} {self.sex(h, "сам", "сама")} {v(h, "убил")}'
            if song:
                text = f'{H} {v(h, "услышал")} песню о чужом подвиге. '+text[0].upper()+text[1:]
            if any(c.d['feat'] == 'souls' for c in before) and feat == 'necromancer':
                text += f'. Дьявола {self.pro(h)} уже {v(h, "одолел")}'
            return text
        yield first, start
        for e, text in steps[1:]:
            yield e, lambda t=text, x=e: self.dared(x, self.missed(d, t()))
        yield from self.last_word()

    def missed(self, d, line):
        """Неудача названа по делу, а не общим «ничего не вышло»."""
        fail = dict(cleanse='порча не поддалась', tribute='дракон не отступил', bridge='мост построить не удалось', egg='яйцо добыть не удалось',
                    undying='молодость добыть не удалось', necromancer='одолеть '+self.n(d['vow'].b, 'a')+' не удалось' if d['feat'] == 'necromancer' else '',
                    frost='лёд не растаял').get(d['feat'])
        for bare in ('ничего не вышло', 'победить не вышло'):
            if fail and line.startswith(bare):
                return fail+line[len(bare):]
        return line

    def dared(self, e, line):
        """Герой сам оценил шансы (risk) и всё равно вышел на бой — читатель должен это знать."""
        odds, out = self.life.odds(e), f'{self.H} {self.v(self.h, "вышел")} против'
        if odds is not None and odds < POOR and line.startswith(out):
            line = f'{self.H} {self.v(self.h, "понимал")}, что шансов мало, но '+line[len(self.H)+1:].replace(' и проиграл', ', проиграл')
        return self.loose(e, line)

    def loose(self, e, line):
        """Проиграл и попал в плен — сказать, как вышел: дальше герой снова на свободе."""
        if 'в плен' not in line or line.count('.') or self.now == len(self.book)-1:
            return line
        cell = e if e.kind == 'capture' else next((x for x in self.life.kids[e.id] if x.kind == 'capture' and x.b == self.h), None)
        out = self.life.freed(cell) if cell else None
        if not out or out.id > self.z.id:
            return line
        h, a = self.h, out.a
        if out.kind == 'win' or a == h:
            return line+f', но потом {self.v(h, "сбежал")}'
        if out.kind == 'free' or not self.life_human(a):
            return line+f', но потом {self.v(h, "вышел")} на свободу'
        return line+f'. Потом {self.pro(h, "a")} {self.v(a, "выкупил" if out.kind == "ransom" else "отбил")} {self.who(a)}'

    # ---------- бои ----------
    def context(self, fight, spare=0):
        """Из-за чего бой. spare — кого не называть (назовёт сама фраза)."""
        h, H, v = self.h, self.H, self.v
        a, b, c = fight.a, fight.b, fight.c
        # Фразы ленивые: `who` представляет человека только один раз, вызывать её зря нельзя.
        whom = self.n(h, 'a')
        mine = {'avenge': lambda: f'{H} {v(h, "пошёл")} мстить '+self.who(b, 'd'),
                'recover': lambda: f'{H} {v(h, "пошёл")} к {self.who(b, "d")} за своими деньгами',
                'raid': lambda: f'{H} {v(h, "напал")} на {self.who(b, "a")}', 'hunt': lambda: f'{H} {v(h, "вышел")} против {self.who(b, "g")}',
                'save': lambda: f'{H} {v(h, "пошёл")} к {self.who(b, "d")} выручать {self.who(c, "a", at=fight.id)}' if self.life_human(c) else '',
                'revolt': lambda: f'{H} {v(h, "решил")} свергнуть {self.ruler(b)}'}
        theirs = {'rob': lambda: f'{self.who(a)} {v(a, "решил")} ограбить {whom}',
                  'avenge': lambda: f'{self.who(a)} {v(a, "пришёл")} мстить {self.n(h, "d")}'+(f' за {self.who(c, "a", subj=a, at=fight.id)}' if self.life_human(c) else ''),
                  'recover': lambda: f'{self.who(a)} {v(a, "пришёл")} к {self.n(h, "d")} за своими деньгами',
                  'hunt': lambda: f'{self.who(a)} {v(a, "вышел")} на охоту за {self.n(h, "i")}'}
        if a == h:
            return mine.get(fight.why, lambda: '')()
        return theirs.get(fight.why, lambda: f'{self.who(a)} {v(a, "напал")} на {whom}')() if b == h else ''

    def t_betrayed(self, d):
        e = d['turn']
        fight = self.life.fight(e)

        def text():
            why = self.context(fight) if fight else ''
            line = (why+', и посреди боя ' if why else 'посреди боя ')+f'{self.who(e.a)} {self.v(e.a, "предал")} {self.n(self.h, "a") if not why else self.pro(self.h, "a")} ради выгоды'+self.memo(e.a)
            self.role(e.a, f'когда-то {self.n(e.a)} {self.v(e.a, "предал")} {self.n(self.h, "a")}')
            return line
        yield e, text

    def t_throne(self, d):
        """Трон: со скольких попыток и кому достался потом (Ника: сын вернул его через год)."""
        e, h, H, v = d['crown'], self.h, self.H, self.v
        lost, heir = self.life.reign(e)
        steps = list(super().t_throne(d))
        if lost and lost.id > self.r.id:
            yield lost, lambda: f'{H} {v(h, "поднял")} мятеж против {self.who(e.b, "g")} и {v(h, "проиграл")}'
        yield steps[0]
        if heir and self.now == len(self.book)-1:
            yield heir, lambda: f'{H} {v(h, "умер")}, и трон {"вернулся к" if heir.a == e.b else "достался"} {self.who(heir.a, "d")}'

    def t_hunted(self, d):
        """Герою приходили мстить: кто, за кого и правда ли это."""
        h, H, v, foe, dead = self.h, self.H, self.v, d['foe'], d['dead']

        def rumour():
            who, whom = self.who(foe), self.who(dead.b, 'a', subj=foe, at=d['raids'][0].id)
            if d['lie']:
                return f'{who} {v(foe, "поверил")} слуху, будто {H} {v(h, "убил")} {whom}, и {v(foe, "пришёл")} мстить. Это была неправда'
            return f'{who} {v(foe, "пришёл")} мстить {self.n(h, "d")} за {whom}'
        yield d['raids'][0], rumour
        for k, (win, fate) in enumerate(zip(d['wins'], d['fates'])):
            if k and k < len(d['wins'])-1:
                continue                       # средние нападения ничего не меняют
            # Пощада в этом мире делает врагов друзьями (`conflict`, событие spare). Говорим об
            # этом, если дальше герой идёт за душой этого человека: иначе непонятно зачем.
            friend = fate and fate.kind == 'spare' and any(c.tag == 'подвиг:underworld' and c.d['vow'].b == foe for c in self.book)
            made = any(x and x.kind == 'spare' for x in d['fates'][:k]) and any(c.tag == 'подвиг:underworld' and c.d['vow'].b == foe for c in self.book)
            again = (f'{self.n(foe)} всё равно {v(foe, "вернулся")} мстить, и ' if made else f'{self.n(foe)} {v(foe, "вернулся")}, и ') if k else ''
            end = {'kill': 'убил', 'spare': 'пощадил', 'capture': ''}.get(fate.kind if fate else '', '')
            if friend:
                yield fate, lambda again=again: again+f'{H} {v(h, "победил")}, {v(h, "пощадил")} {self.pro(foe, "a")}, и они подружились'
                continue
            yield fate or win, lambda again=again, end=end: again+f'{H} {v(h, "победил")}'+(f' и {v(h, end)} {self.pro(foe, "a")}' if end else '')

    def t_robbed(self, d):
        h, H, v, foe = self.h, self.H, self.v, d['rob'].a

        def rob():
            again = 'снова ' if d['times'] > 1 else ''
            text = f'{self.who(foe)} {again}{v(foe, "ограбил")} {self.n(h, "a")}'+self.memo(foe)
            self.role(foe, f'когда-то {self.n(foe)} {v(foe, "ограбил")} {self.n(h, "a")}')
            return text
        yield d['rob'], rob
        yield d['win'] or d['go'], lambda: (f'{H} {v(h, "пошёл")} за своими деньгами и '+(
            f'{v(h, "отбил")} их' if d['won'] else f'{v(h, "проиграл")}'))

    def slim(self, e, text):
        """Победа почти без шансов (win.probability ниже SLIM): читатель должен удивиться вместе с героем."""
        win = self.life.ref(e, 'blow')
        if win and win.kind == 'win' and win.a == self.h and win.delta.get('probability', 1) < SLIM:
            return text+'. Шансов почти не было'
        return text

    def t_slay(self, d):
        for e, text in super().t_slay(d):
            yield e, lambda t=text, x=e: self.slim(x, t())

    def t_revenge(self, d):
        steps = list(super().t_revenge(d))
        cause, why = steps[0]
        wound = self.life.scent(cause) if cause.kind == 'kill' else None
        if wound and self.p[wound[0]].beast:
            wound = None                   # ранило само чудовище: сказать нечего

        def scent():
            # Чудовище пришло на кровь: видно, что это другой убийца и кто виноват.
            line = why()
            fight = self.life.fight(cause) if cause.kind == 'kill' else None
            if fight and fight.why == 'save' and fight.c == self.h and fight.a == cause.b and self.life_human(cause.b):
                # Близкий погиб, пока вызволял самого героя: без этого месть теряет причину.
                foe, dead = cause.a, cause.b
                self.named.discard(foe)
                self.named.discard(dead)
                return f'{self.who(foe)} {self.v(foe, "взял")} в плен {self.n(self.h, "a")}. {cap(self.who(dead))} {self.v(dead, "пришёл")} на выручку и {self.v(dead, "погиб")}'
            if not wound or not line.startswith(self.who(cause.a)) or line.count('. '):
                return line
            by = 'которую '+(f'{self.sex(self.h, "нанёс сам", "нанесла сама")} {self.H}' if wound[0] == self.h else f'{self.sex(wound[0], "нанёс", "нанесла")} {self.who(wound[0])}')
            return f'запах крови из раны, {by}, привлёк упыря, и {line}' if self.p[cause.a].beast == 'ghoul' else line
        yield cause, scent
        for e, text in steps[1:]:
            yield e, lambda t=text, x=e: self.slim(x, t()) if x.kind == 'kill' and x.a == self.h else self.loose(x, t())
        yield from self.last_word()

    def t_curse(self, d):
        """Кто остался жив после нападения волка и за что убили носителя проклятия."""
        hit, slain = d['hit'], d['slain']
        for e, text in super().t_curse(d):
            if e is hit and hit.why == 'beast':
                def alive(t=text):
                    line = t()
                    end = self.life.died.get(hit.b)
                    ok = not end or end.id > hit.id
                    head, dot, tail = line.partition('. ')
                    return head+(f', но {self.sex(hit.b, "тот выжил", "та выжила")}' if ok else '')+dot+tail
                yield e, alive
            elif e is slain:
                fight = self.life.fight(slain)
                c = fight.c if fight and fight.a == self.h and fight.why == 'avenge' else 0

                def paid(t=text):
                    line = t()
                    if self.life_human(c) and line.startswith(self.H):
                        line = line.replace(', а с', f', мстя за {self.who(c, "a", at=slain.id)}, а с', 1)
                    return line
                yield e, paid
            else:
                yield e, text

    # ---------- конец ----------
    def why(self, e):
        fight = self.life.fight(e)
        if fight and fight.why == 'recover' and fight.a == self.h:
            return f'. {self.H} {self.v(self.h, "пришёл")} за украденными деньгами'
        if fight and fight.why == 'rob' and fight.a == e.a:
            return ' ради денег'
        if fight and fight.why == 'ambush':
            return ' из засады'
        if fight and fight.why == 'raid' and fight.a == self.h:
            return '. '+self.war(fight)
        return super().why(e)

    def war(self, fight):
        """Набег на войне: герой пошёл по приказу (risk.cause == 'orders'), а не со зла."""
        h, foe, war = self.h, fight.b, self.life.ref(fight, 'motive')
        if not war or war.kind != 'war':
            return f'{self.H} {self.v(h, "напал")} {self.sex(h, "первым", "первой")}'
        if war.a == foe:
            return f'{self.n(foe)} {self.v(foe, "начал")} войну, и {self.H} {self.v(h, "пошёл")} против {self.pro(foe, "u")}'
        return f'шла война, и {self.n(h, "d")} приказали напасть на {self.pro(foe, "u")}'

    def t_killed(self, d):
        e, h = d['kill'], self.h
        wound = self.life.scent(e)
        if wound and self.life_human(wound[0]):
            # Чудовище только добило: сначала назвать того, кто ранил.
            by, fact = wound
            hit = self.life.ref(fact, 'result') or self.life.ref(fact, 'blow') or fact
            fight = self.life.fight(hit)

            def hurt():
                line = self.context(fight) if fight else ''
                return f'{line} и {self.v(by, "ранил")} {self.pro(h, "a")}' if line and fight.a == by else \
                    f'{line}, но {self.who(by)} {self.v(by, "ранил")} {self.pro(h, "a")}' if line else f'{self.who(by)} {self.v(by, "ранил")} {self.n(h, "a")}'
            yield fact, hurt
            yield e, lambda: f'на запах крови {self.v(e.a, "пришёл")} {self.who(e.a)} и {self.v(e.a, "добил")} {self.n(h, "a")}'
        else:
            fight = self.life.fight(e)
            if fight and fight.a == h and fight.why == 'hunt' and self.p[e.a].beast:
                # Герой сам пошёл на чудовище. «Его убил паук» скрывало, что это была охота.
                same = any(c.key == 'чудовище' and self.p[x].beast == self.p[e.a].beast for c in self.book[:self.now] for x in c.cast if x in self.p)
                yield e, lambda: f'{self.H} {self.v(h, "вышел")} на охоту ещё раз, но {self.who(e.a)} {self.v(e.a, "убил")} {self.pro(h, "a")}' if same else \
                    f'{self.H} {self.v(h, "вышел")} на охоту, но {self.who(e.a)} {self.v(e.a, "убил")} {self.pro(h, "a")}'
            else:
                yield from super().t_killed(d)
        yield from self.legion()

    def t_rescue(self, d):
        """Герой отбил близкого. Если победил в чужом облике (ссылка `body` у победы), карточка это говорит."""
        shape = next((c.d['trouble'] for c in self.book[:self.now] if c.key == 'стал чудовищем'), None)
        win = self.life.ref(d['free'], 'result')
        for e, text in super().t_rescue(d):
            if e is d['free'] and e.kind == 'release' and shape and win and 'body' in win.refs.values():
                yield e, lambda t=text: (f'{self.H} {self.v(self.h, "вышел")} на бой в облике {SHAPES[shape]} и '
                                         + t()[len(self.H)+1:])
            else:
                yield e, text

    def t_natural(self, d):
        yield from super().t_natural(d)
        if 'великий некромант' in self.keys:
            yield from self.legion()

    def last_word(self):
        """Герой погиб прямо в этой главе, и она последняя: договорить, что стало с телом."""
        end = self.life.died.get(self.h)
        if self.now == len(self.book)-1 and end and end.id in self.book[-1].ids:
            yield from self.legion()

    def t_pact(self, d):
        later = any(c.key == 'месть' and c.d['foe'] == d['vow'].b and c.z > d['pact'].id for c in self.book)
        foe = d['vow'].b
        grief = next((c for c in self.book if c.key == 'месть' and c.d['foe'] == foe and c.d['cause'].id < d['vow'].id), None)
        for e, text in super().t_pact(d):
            def line(t=text, x=e):
                out = t()
                if x is d['pact'] and grief and d['vow'].why == 'revolt':
                    # Власть тут ни при чём: герой уже мстил этому правителю.
                    out = out.replace(f'свергнуть {self.ruler(foe)}', f'одолеть {self.n(foe, "a")}')
                # «Враг так и остался жив» — неправда, если через карточку герой ему отомстит.
                return out.split('. А ')[0] if later else out
            yield e, line

    def legion(self):
        """Послесловие: мёртвого героя забрали в войско мертвецов."""
        e, h = self.after, self.h
        if e:
            def raised():
                a = e.a
                lord = self.who(a) if a in self.named else self.sex(a, 'великий некромант ', 'великая некромантка ')+self.n(a)
                # Близкого из этой же книги мог поднять тот же некромант.
                pair = next((x.b for x in self.life.by['dead_rise'] if x.a == a and x.b != h and x.b in self.named
                             and abs(x.day-e.day) < 360), 0)
                both = f'{self.n(h, "a")} и {self.n(pair, "a")}' if pair else self.n(h, 'a')
                return f'{lord} {self.v(a, "поднял")} {both} из {"могил" if pair else "могилы"} и {self.v(a, "забрал")} в войско мертвецов'+self.memo(a)
            yield e, raised
