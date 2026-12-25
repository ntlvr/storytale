"""Круг 24.3. Рассказ с объяснениями: откуда сила, зачем полез в бой, кто кого убил.

Наследник `tell243.Teller`: переписаны только главы, на которых PV споткнулся.
Все справки берутся из журнала через `chapters244.Life`, выдуманных мотивов нет.
Зовёт `round244.books`.
"""
from .chapters244 import FIGHTERS
from .chapters243 import GREAT
from .tell243 import Teller as Old

POOR = .35       # своя оценка шансов героя (risk.expected), ниже которой он шёл почти на верную смерть

PATHS = {   # путь и ступень -> чем герой стал. {o} он/она, {a} окончание, {ся} возвратное
    ('knight', 1): '{o} уже умел{a} сражаться', ('knight', 2): '{o} был{a} уже {опытным}',
    ('mage', 1): '{o} уже умел{a} колдовать', ('mage', 2): '{o} стал{a} {магом}',
    ('hunter', 1): '{o} уже умел{a} охотиться', ('hunter', 2): '{o} стал{a} {охотником}',
    ('barbarian', 1): '{o} уже драл{ся} как берсерк', ('barbarian', 2): 'в бою {e} боялись все',
    ('paladin', 1): '{o} уже умел{a} снимать проклятия', ('paladin', 2): '{o} стал{a} паладином',
    ('necromancer', 1): '{o} уже знал{a} тёмную магию', ('necromancer', 2): '{o} хорошо знал{a} тёмную магию',
}


class Teller(Old):
    NAMES = Old.NAMES | {'ограблен': 'robbed'}

    def tell(self, book):
        self.shown = 0                 # какую ступень умения читатель уже знает
        self.after = self.life.afterlife(book['hero']) if 'поднят из могилы' not in book['tags'] else None
        return super().tell(book)

    def skill(self, e):
        """«К тому времени он стал паладином». Один раз на ступень и только если важно."""
        h = self.h
        up = self.life.strength(h, e.id)
        if not up:
            return ''
        rank = min(up.delta['rank'], 2)
        if rank <= self.shown or rank == 1 and self.p[h].job in FIGHTERS or rank == 1 and self.job(h) in FIGHTERS:
            return ''
        self.shown = rank
        he = not self.p[h].female
        text = PATHS[up.why, rank].format(o='он' if he else 'она', a='' if he else 'а', e='его' if he else 'её', ся='ся' if he else 'ась',
                                          опытным='опытным воином' if he else 'опытной воительницей',
                                          магом='сильным магом' if he else 'сильной волшебницей',
                                          охотником='опытным охотником' if he else 'опытной охотницей')
        origin = self.L[up.delta['origin']]
        if rank == 1 and origin.kind == 'serve':
            return 'на службе '+text.replace('уже умел', 'научил'+('ся' if he else 'ась')+' ').replace('ся а ', 'ся ').replace('ась а ', 'ась ')
        if origin.kind == 'kill' and origin.b and self.p[origin.b].beast in GREAT and origin.id not in self.ids:
            # Самое громкое дело жизни не может выпасть из книги молча.
            return f'к тому времени {"он" if he else "она"} {self.v(h, "убил")} {self.who(origin.b, "a")}, и '+text
        return 'к тому времени '+text

    def learned(self, e, text):
        """Добавить к фразе справку о силе отдельным предложением."""
        note = self.skill(e)
        return text+('. '+note[0].upper()+note[1:] if note else '')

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
            if song:
                text = f'{H} {v(h, "услышал")} песню о чужом подвиге. '+text[0].upper()+text[1:]
            if any(c.d['feat'] == 'souls' for c in before) and feat == 'necromancer':
                text += f'. Дьявола {self.pro(h)} уже {v(h, "одолел")}'
            return self.learned(vow, text)
        yield first, start
        for e, text in steps[1:]:
            yield e, lambda t=text, x=e: self.dared(x, t())
        yield from self.last_word()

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
        if a == h:
            return {'avenge': f'{H} {v(h, "пошёл")} мстить '+self.who(b, 'd'), 'recover': f'{H} {v(h, "пошёл")} к {self.who(b, "d")} за своими деньгами',
                    'raid': f'{H} {v(h, "напал")} на {self.who(b, "a")}', 'hunt': f'{H} {v(h, "вышел")} против {self.who(b, "g")}',
                    'save': f'{H} {v(h, "пошёл")} к {self.who(b, "d")} выручать {self.who(c, "a", at=fight.id)}' if self.life_human(c) else '',
                    'revolt': f'{H} {v(h, "решил")} свергнуть {self.ruler(b)}'}.get(fight.why, '')
        if b == h:
            whom = self.n(h, 'a')
            return {'rob': f'{self.who(a)} {v(a, "решил")} ограбить {whom}', 'avenge': f'{self.who(a)} {v(a, "пришёл")} мстить {self.n(h, "d")}',
                    'recover': f'{self.who(a)} {v(a, "пришёл")} к {self.n(h, "d")} за своими деньгами',
                    'hunt': f'{self.who(a)} {v(a, "вышел")} на охоту за {self.n(h, "i")}'}.get(fight.why, f'{self.who(a)} {v(a, "напал")} на {whom}')
        return ''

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

    def t_robbed(self, d):
        h, H, v, foe = self.h, self.H, self.v, d['rob'].a

        def rob():
            again = 'снова ' if d['times'] > 1 else ''
            text = f'{self.who(foe)} {again}{v(foe, "ограбил")} {self.n(h, "a")}'+self.memo(foe)
            self.role(foe, f'когда-то {self.n(foe)} {v(foe, "ограбил")} {self.n(h, "a")}')
            return text
        yield d['rob'], rob
        yield d['win'] or d['go'], lambda: self.learned(d['go'], f'{H} {v(h, "пошёл")} за своими деньгами и '+(
            f'{v(h, "отбил")} их' if d['won'] else f'{v(h, "проиграл")}'))

    def t_slay(self, d):
        for e, text in super().t_slay(d):
            yield e, lambda t=text, x=e: self.learned(x, t())

    def t_revenge(self, d):
        steps = list(super().t_revenge(d))
        cause, why = steps[0]
        wound = self.life.scent(cause) if cause.kind == 'kill' else None
        if wound and self.p[wound.a].beast:
            wound = None                   # ранило само чудовище: сказать нечего

        def scent():
            # Чудовище пришло на кровь: видно, что это другой убийца и кто виноват.
            line = why()
            if not wound or not line.startswith(self.who(cause.a)) or line.count('. '):
                return line
            by = 'которую '+(f'{self.sex(self.h, "нанёс сам", "нанесла сама")} {self.H}' if wound.a == self.h else f'{self.sex(wound.a, "нанёс", "нанесла")} {self.who(wound.a)}')
            return f'запах крови из раны, {by}, привлёк упыря, и {line}' if self.p[cause.a].beast == 'ghoul' else line
        yield cause, scent
        for e, text in steps[1:]:
            yield e, lambda t=text, x=e: self.learned(x, t()) if x.kind == 'kill' and x.a == self.h else self.loose(x, t())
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
        yield from super().t_killed(d)
        yield from self.legion()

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
        later = any(c.key == 'месть' and c.d['foe'] == d['vow'].b for c in self.book[self.now+1:])
        for e, text in super().t_pact(d):
            # «Враг так и остался жив» — неправда, если через карточку герой ему отомстит.
            yield e, lambda t=text: t().split('. А ')[0] if later else t()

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
