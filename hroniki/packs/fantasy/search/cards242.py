"""Круг 24.1б. История карточками: одно событие — одна карточка.

Зачем. В круге 24.1 PV получил пересказы одним абзацем и спросил, почему это не
карточки. Здесь та же найденная сцена выкладывается по событиям: чего герой
хотел, что случилось, что он сделал, чем кончилось и что было потом.

Поток данных: сцена из `arcs242.collect` или `links242.Wonders` -> `Cards.book(s)`
-> список {text, events}. Зовёт `round242.cards`. На отбор текст не влияет.

Для старых видов чудес середину пишет `pitch241.Pitch` (его фразы проверены в
круге 24.1), здесь добавлены начало и эпилог. Для зелья, души, сделки и лечения
по приказу — свои методы. Каждая фраза опирается на событие журнала из `events`;
мотив, которого в журнале нет, не пишем. Прямой речи нет (решение PV).
"""
import re

from .pitch241 import Pitch
from .read234 import LOSSES, cap, ref, years
from .phrases236 import CREATURES, TRADES
from ..telling.russian import form

# О чём мечтал герой: ключ желания `wish` или клятвы `vow` в журнале.
DREAMS = dict(family='создать семью', learn='выучиться ремеслу', rich='разбогатеть',
              serve='поступить на службу', glory='прославиться', rule='править',
              relic='найти волшебную вещь', master='стать мастером', explore='найти сокровище')
# Что потеря значит для человека. Смысл взят из поля effect в troubles_data.LOSSES.
LIVED = dict(shadow='Человека без тени боялись брать в отряд и в мужья',
             sight='Слепому теперь нужен был проводник', laugh='Друзья стали сторониться мрачного собеседника',
             sleep='Бессонные ночи отнимали силы', voice='Петь и говорить стало нечем',
             magic='Колдовать больше не получалось', fear='Вместе со страхом пропала и осторожность',
             craft='Ремесло пришлось осваивать заново')
FEMALE = dict(shadow='Женщину без тени боялись брать в отряд и в жёны',
              sight='Слепой теперь нужен был проводник')
IRREGULAR = {'пошёл': 'пошла', 'нашёл': 'нашла', 'пришёл': 'пришла', 'ушёл': 'ушла', 'погиб': 'погибла',
             'спас': 'спасла', 'смог': 'смогла', 'вышел': 'вышла', 'унёс': 'унесла', 'умер': 'умерла',
             'рассыпался': 'рассыпалась', 'поклялся': 'поклялась'}
CHILDREN = {1: 'родился ребёнок', 2: 'родилось двое детей', 3: 'родилось трое детей', 4: 'родилось четверо детей'}


class Cards(Pitch):
    def v(self, i, stem):
        if self.p[i].female and stem in IRREGULAR:
            return IRREGULAR[stem]
        return super().v(i, stem)

    # ---------- сборка ----------
    def book(self, s):
        """Вход: допущенная сцена. Выход: карточки по порядку с номерами событий."""
        self.used, self.named = set(), set()
        self.out = []
        self.h = s['hero']
        self.r, self.w, self.t, self.z = (self.L[s[k]] for k in ('root', 'witness', 'turn', 'finish'))
        ids = sorted({*s['proof'], *s['arc']['evidence']})
        self.events = [self.L[n] for n in ids]
        self.ties = set(s.get('ties', ()))
        self.actor = self.L[s['arc']['actor']]
        own = dict(drink=self.potion, soul_taken=self.soul, pact=self.pact)
        first = min(ids)
        people = set()
        if self.r.kind in own:
            self.dream(first)
            own[self.r.kind]()
        elif s['arc']['decision'] == 'лечит по приказу':
            self.dream(self.r.id)
            self.healer(s['arc'])
        else:
            # Готовые фразы круга 24.1. Счёт монет PV назвал бухгалтерией, убираем.
            lines = self.brief(s)['lines']
            people |= self.named
            self.named = set()
            self.dream(first)
            title = cap(self.job(self.h, 'n')+' '+self.n(self.h))
            for line in lines:
                # Ремесло уже названо в первой карточке. Новое (стал некромантом) остаётся.
                line = line.replace(title, self.n(self.h))
                line = re.sub(r' и заплатила? \d+ монет\w*, чтобы', ', чтобы', line)
                line = re.sub(r'(отняла?) у (\S+) \d+ монет\w*', r'\1 у \2 деньги', line)
                line = line.replace('с мертвецами первого войска', 'со своими мертвецами')
                self.say(line, *self.events)
        self.epilogue()
        people |= self.named
        names = [self.p[i].name for i in people if not self.p[i].beast]
        # Два разных человека с одним именем: читатель их не различит, и на полку
        # такую историю не берём (`arcs242.select`), допуск при этом не меняется.
        s['namesakes'] = len(names) != len(set(names))
        cards = [c for c in self.out if c['text']]
        if not 4 <= len(cards) <= 12:
            raise ValueError(f'карточек {len(cards)}')
        return cards

    def say(self, text, *facts):
        """Добавить карточку. facts — события, на которых держится фраза."""
        text = cap(' '.join(text.split())).rstrip('.')+'.'
        self.out.append(dict(text=text, events=sorted({e.id for e in facts if e})))

    # ---------- кто это ----------
    def intro(self, i, c='n', to=0, at=None, subj=0):
        """Имя с пояснением при первом упоминании: родство к to или ремесло.

        to — чья родня (по умолчанию герой), subj — подлежащее фразы. Если это
        разные люди, пишем чья: «убила сына Сирвина Галона», а не «убила сына».
        """
        to = to or self.h
        # Без явного момента судим по дню чуда: будущий муж ещё не муж.
        at = at or self.r.id
        if self.p[i].beast:
            return form(CREATURES.get(self.p[i].beast, 'зверь'), c)
        if i in self.named:
            return self.n(i, c)
        if i != to and self.kin(i, to, at):
            own = '' if subj == to else self.n(to, 'g')+' '
            return self.person(i, to, c, at)+' '+own+self.n(i, c)
        return self.job(i, c)+' '+self.n(i, c)

    def after(self, a, b, short='вскоре'):
        """«Через 3 года» между двумя событиями, меньше года — short."""
        n = (b.day-a.day)//360
        return 'через '+('год' if n == 1 else years(n)) if n else short

    def dream(self, before):
        """Первая карточка: кто герой и чего он хотел ДО чуда (события wish и vow)."""
        h = self.h
        want = next((e for e in reversed(self.L[1:before]) if e.a == h and e.kind in ('wish', 'vow')
                     and e.why in DREAMS), None)
        who = self.intro(h)
        mate = next((e for e in reversed(self.L[1:before]) if e.kind == 'marry' and h in (e.a, e.b)), None)
        if want and not (want.why == 'family' and mate):
            self.say(f'{who} {self.v(h, "мечтал")} {DREAMS[want.why]}', want)
        elif mate:
            j = mate.b if mate.a == h else mate.a
            self.say(f'{who} {self.sex(h, "жил", "жила")} с {self.person(j, h, "i", mate.id)} {self.n(j, "i")}', mate)
        else:
            self.say(f'{self.sex(h, "Жил на свете", "Жила на свете")} {who}')

    # ---------- приворотное зелье ----------
    def potion(self):
        n, v, sex = self.n, self.v, self.sex
        x, maker = self.r.a, self.r.b
        love, z = self.w, self.z
        y = love.b
        old = next((e for e in self.events if e.id < self.r.id and {e.a, e.b} == {x, y}), None)
        if old:
            self.quarrel(old)
        seller = self.intro(maker, 'g', subj=x)
        self.say(f'{self.after(old, self.r) if old else "однажды"} {n(x)} {v(x, "купил")} у {seller} приворотное зелье и {v(x, "выпил")}. '
                 f'Влюбиться предстояло в первого встречного', self.r)
        if y == maker:
            self.say(f'{sex(y, "Первым встречным оказался сам", "Первой встречной оказалась сама")} {n(y)}, и {n(x)} {v(x, "полюбил")} {sex(y, "его", "её")}', love)
        elif 'супруг продавца' in self.ties:
            self.say(f'{sex(y, "Первым встречным оказался", "Первой встречной оказалась")} {n(y)}, '
                     f'{sex(y, "муж", "жена")} {sex(maker, "того самого алхимика", "той самой алхимички")}. '
                     f'{n(x)} {v(x, "влюбился")} без памяти', love)
        elif old:
            what = (self.sex(y, 'которому', 'которой')+' '+self.sex(x, 'он когда-то отказал', 'она когда-то отказала')
                    if old.kind == 'deny' and old.b == x else
                    self.sex(y, 'который', 'которая')+' '+self.sex(x, 'ему', 'ей')+' когда-то '+v(y, 'отказал')
                    if old.kind == 'deny' else 'с кем '+self.sex(x, 'он враждовал', 'она враждовала'))
            self.say(f'{sex(y, "Первым встречным оказался", "Первой встречной оказалась")} {n(y)}, {sex(y, "тот самый", "та самая")}, {what}. '
                     f'{n(x)} {v(x, "полюбил")} {sex(y, "его", "её")}', love, old)
        else:
            self.say(f'{sex(y, "Первым встречным оказался", "Первой встречной оказалась")} {self.intro(y)}, и {n(x)} {v(x, "влюбился")}', love)
        other = next((e for e in self.events if e.kind == 'spellbound' and e.a == y), None)
        if other:
            third = 'в '+self.intro(other.b, 'a') if other.b != x else ''
            self.say(f'Но {n(y)} {sex(y, "сам", "сама")} когда-то {v(y, "выпил")} такое же зелье и с тех пор {v(y, "любил")} '
                     +third[2:], other)
        wedding = next((e for e in self.events if e.kind == 'marry' and {e.a, e.b} == {x, y}), None)
        # Возлюбленный был занят: ждать пришлось до смерти супруга, она есть в журнале.
        mate, start = love.delta.get('married'), love
        later = wedding or (z if z.kind == 'jilted' else None)
        if mate and mate in self.p and mate != x and not self.p[mate].beast:
            if mate != maker:
                self.say(f'{n(y)} {sex(y, "был женат", "была замужем")}', love)
            end = self.p[mate].death
            if later and end and love.id < end < later.id:
                who = n(mate) if mate in self.named else sex(mate, 'муж', 'жена')+' '+n(y, 'g')
                start = self.L[end]
                self.say(f'{self.after(love, start)} {who} {v(mate, "умер")}', start)
        src = self.L[z.delta['source']] if z.kind == 'harm_choice' else None
        early = src and wedding and src.id < wedding.id
        if early:
            self.burden(src, None)
        if wedding:
            gap = 'ещё ' + self.after(start, wedding) if start is not love and self.after(start, wedding) != 'вскоре' else self.after(start, wedding)
            asked = wedding.a
            self.say(f'{gap} {n(x)} и {n(y)} поженились' if asked == x else
                     f'{gap} {n(y)} {sex(y, "сам", "сама")} {v(y, "предложил")} {n(x, "d")} пожениться, и {n(x)} {v(x, "согласился")}', wedding)
        if z.kind == 'harm_choice':
            if not early:
                self.burden(src, wedding)
            self.trouble()
        elif z.kind == 'jilted':
            groom = z.b
            to, whom = sex(y, 'на', 'за'), self.intro(groom, 'a')
            self.say(f'{self.after(start, z)} {n(y)} {sex(y, "женился", "вышла замуж")}. Но не {to} {n(x, "a")}, а {to} {whom}', z)
            self.say(f'{n(x)} {v(x, "возненавидел")} {n(groom, "a")}', z)
        elif z.kind == 'runaway':
            self.say(f'{self.after(love, z)} дело дошло до свадьбы. Прямо из-под венца {n(y)} {v(y, "сбежал")} к {self.intro(z.c, "d")}', z)
        elif z.kind in ('kill', 'spare'):
            self.fight(z)

    def quarrel(self, e):
        """Старый счёт между двумя людьми одной карточкой."""
        n, v = self.n, self.v
        a, b = e.a, e.b
        # Герой уже назван в первой карточке, поэтому поясняем только второго.
        first, second = self.intro(a), self.intro(b, 'd')
        if e.kind == 'deny' and e.why == 'family':
            self.say(f'{first} {v(a, "предложил")} {second} пожениться и {v(a, "получил")} отказ', e)
        elif e.kind == 'deny':
            self.say(f'{first} {v(a, "попросился")} к {second} '+('на службу' if e.why == 'serve' else 'в ученики')
                     +f' и {v(a, "получил")} отказ', e)
        elif e.kind == 'rob':
            self.say(f'{first} {v(a, "ограбил")} {self.intro(b, "a")}', e)
        elif e.kind == 'capture':
            self.say(f'{first} {v(a, "взял")} в плен {self.intro(b, "a")}', e)
        elif e.kind == 'release':
            free = e.delta['free']
            self.say(f'{first} {v(a, "напал")} на {self.intro(b, "a")} и {v(a, "отбил")} у {self.sex(b, "него", "неё")} {self.intro(free, "a")}', e)
        else:
            self.say(f'{first} {v(a, "напал")} на {self.intro(b, "a")}'
                     +(' ради добычи' if e.why == 'raid' else ' из мести' if e.why == 'avenge' else ''), e)

    def burden(self, src, wedding):
        """Как беда пришла: проклятие или потеря. wedding — от чего считать время."""
        z, n, v, sex = self.z, self.n, self.v, self.sex
        a = z.a
        when = self.after(wedding, src) if wedding else 'тем временем' if src.id > self.w.id else 'к тому же'
        key = z.delta['trouble']
        if z.why == 'beast':
            death = self.via(src, 'cause', 'cause') if src.why == 'curse_pass' else None
            if death and death.kind == 'kill' and death.a == a:
                self.say(f'{when} {n(a)} {v(a, "убил")} оборотня, и проклятие перешло на {sex(a, "него", "неё")}', src, death)
            else:
                self.say(f'{when} на {n(a, "a")} легло проклятие: в полнолуние {sex(a, "он становился", "она становилась")} волком', src)
        elif key == 'memory':
            self.say(f'{when} {n(a)} {v(a, "потерял")} память об одном близком человеке', src)
        elif key == 'face':
            self.say(f'{when} {n(a)} {v(a, "потерял")} лицо', src)
        elif key in ('door', 'wax'):
            self.say(f'{when} на {n(a, "a")} легло проклятие: стоило {sex(a, "ему", "ей")} уехать из дома, и близкие {sex(a, "его", "её")} не узнавали', src)
        else:
            raise KeyError(key)

    def trouble(self):
        """Беда ударила по браку: a — на ком беда, b — кому досталось."""
        z, n, v, sex = self.z, self.n, self.v, self.sex
        a, b = z.a, z.b
        key = z.delta['trouble']
        if z.why == 'beast':
            self.say(f'В полнолуние {n(a)} {v(a, "набросился")} на {sex(b, "мужа", "жену")} {n(b, "a")}', z)
        elif key == 'memory':
            self.say(f'{sex(b, "Этим человеком оказался муж", "Этим человеком оказалась жена")} {n(b)}. {n(a)} больше {sex(b, "его", "её")} не {v(a, "помнил")}', z)
        elif key == 'face':
            self.say(f'{sex(b, "Муж", "Жена")} {n(b)} больше не {v(b, "узнавал")} {n(a, "a")}', z)
        else:
            self.say(f'{n(a)} {sex(a, "вернулся", "вернулась")} из дороги, и {sex(b, "муж", "жена")} {n(b)} {sex(a, "его", "её")} не {v(b, "узнал")}', z)

    def fight(self, z):
        """Драка двух главных лиц: кто пошёл, кто убил или пощадил."""
        n, v, sex = self.n, self.v, self.sex
        hit = self.via(z, 'blow', 'contest') if z.kind == 'kill' else self.via(z, 'result', 'contest')
        if not hit:
            raise KeyError('contest')
        a, b = hit.a, hit.b
        prior = self.t if self.t.id < hit.id else self.w
        why = dict(raid=' ради добычи', avenge=' из мести', hunt='', revolt=', чтобы занять трон', serve='').get(hit.why, '')
        if hit.why == 'avenge' and hit.c and hit.c in self.p and hit.c not in (a, b):
            # За кого мстят: событие-повод записано в motive.
            cause = next((e for e in reversed(self.by_victim(hit.c)) if e.id < hit.id and e.a == b), None)
            if cause:
                self.say(f'{self.after(prior, cause)} {n(b)} {v(b, "убил")} {self.intro(hit.c, "a", a, cause.id, b)}', cause)
                why = ', чтобы отомстить'
        elif hit.why == 'save' and hit.c and hit.c not in (a, b):
            why = f', чтобы освободить {self.intro(hit.c, "a", a, hit.id, a)}'
        # Влюблённый всё равно пошёл грабить: чувство его не удержало.
        lead = 'любовь не помешала: ' if self.r.kind == 'drink' and a == self.r.a and hit.why == 'raid' else ''
        self.say(f'{lead}{self.after(prior, hit)} {n(a)} {v(a, "напал")} на {n(b, "a")}{why}', hit)
        won, lost = z.a, z.b
        if z.kind == 'kill':
            self.say(f'{n(won)} {v(won, "убил")} {sex(lost, "того, ", "ту, ")}'
                     +(f'{sex(lost, "кто", "что")} когда-то {v(lost, "вернул")} {sex(won, "ему", "ей")} душу' if self.r.kind == 'soul_taken' and lost == self.w.a else
                       f'кого {sex(won, "сам", "сама")} {v(won, "вернул")} от дьявола' if self.r.kind == 'soul_taken' else
                       f'{sex(lost, "который", "которая")} {sex(won, "его", "её")} {v(lost, "любил")}' if won == self.r.b or won == self.w.b else
                       f'кого {v(won, "любил")}'), z)
        else:
            self.say(f'{n(won)} {v(won, "победил")}, но {v(won, "пощадил")} {n(lost, "a")}', z)

    def by_victim(self, i):
        return [e for e in self.L[1:] if e.kind == 'kill' and e.b == i]

    # ---------- похищенная душа ----------
    def soul(self):
        n, v, sex = self.n, self.v, self.sex
        back, z = self.w, self.z
        h, b = back.a, back.b
        old = next((e for e in self.events if e.id < self.r.id and h in (e.a, e.b) and b in (e.a, e.b, e.delta.get('free'))), None)
        debt = next((e for e in self.events if e.kind == 'soul_return' and e.a == b and e.id < back.id), None)
        if old and old != debt:
            self.quarrel(old)
        if debt:
            self.say(f'Когда-то дьявол украл душу {n(h, "g")}, и {self.intro(b)} {v(b, "вернул")} её', debt)
        self.say(f'{self.after(old, self.r) if old else "Однажды"} дьявол украл душу {self.intro(b, "g", h, self.r.id)}', self.r)
        scar = next((e for e in self.events if e.kind == 'maim' and e.a == h), None)
        if scar:
            self.say(f'{n(h)} {v(h, "спустился")} за ней к дьяволу. Вернуться удалось ни с чем, и {n(h)} {v(h, "потерял")} '
                     f'{LOSSES[scar.delta["loss"]].price}', scar)
        self.say(f'{self.after(scar or self.r, back)} {n(h)} '+('снова ' if scar else '')
                 +f'{v(h, "спустился")} к дьяволу и {v(h, "вернул")} {n(b, "d")} душу', back)
        if z == back:
            return
        if z.kind == 'soul_return':
            caught = self.via(z, 'origin')
            self.say(f'{self.after(back, caught)} дьявол украл душу {sex(h, "самого", "самой")} {n(h, "g")}', caught)
            self.say(f'{self.after(caught, z)} за ней спустился {n(b)}. Теперь уже он вернул душу {n(h, "d")}' if not self.p[b].female else
                     f'{self.after(caught, z)} за ней спустилась {n(b)}. Теперь уже она вернула душу {n(h, "d")}', z)
        elif z.kind == 'marry':
            self.say(f'{self.after(back, z)} {n(h)} и {n(b)} поженились', z)
        elif z.kind == 'release':
            free = z.delta['free']
            if free in (h, b):
                other = b if free == h else h
                cell = self.via(z, 'cell')
                if cell:
                    self.say(f'{self.after(back, cell)} {n(free)} {v(free, "попал")} в плен к {self.intro(z.b, "d")}', cell)
                self.say(f'{n(other)} {v(other, "пришёл")} на помощь и {v(other, "освободил")} {n(free, "a")}', z)
            else:
                cell = self.via(z, 'cell')
                self.say(f'{self.after(back, cell or z)} {n(z.b)} '+(v(z.b, 'взял')+' в плен ' if cell and cell.a == z.b else v(z.b, 'держал')+' в плену ')
                         +self.intro(free, 'a', z.a, z.id, z.b), cell or z)
                self.say(f'{n(z.a)} {v(z.a, "напал")} на {sex(z.b, "того, кто вернул", "ту, что вернула") if z.b == h else sex(z.b, "того, кому вернул", "ту, которой вернул")+sex(z.a, "", "а")} '
                         f'{sex(z.a, "ему", "ей") if z.b == h else ""} душу, и {v(z.a, "отбил")} {n(free, "a")}', z)
        else:
            self.fight(z)

    # ---------- сделка с дьяволом ----------
    def pact(self):
        n, v, sex = self.n, self.v, self.sex
        x = self.r.a
        vow = self.via(self.r, 'vow')
        foe, loved = vow.b, vow.c if vow.c in self.p and vow.c != x else 0
        cause = self.via(vow, 'cause')
        villain = self.intro(foe, 'n', x, vow.id)
        if vow.why == 'save' and loved:
            who = self.intro(loved, 'a', x, vow.id, foe)
            self.say(f'{villain} {v(foe, "взял") if not self.p[foe].beast else "взял"} в плен {who}', cause, vow)
            self.say(f'{n(x)} {v(x, "поклялся")} {sex(loved, "его", "её")} освободить', vow)
        elif vow.why == 'avenge' and loved:
            who = self.intro(loved, 'a', x, vow.id, foe)
            self.say(f'{villain} {v(foe, "убил") if not self.p[foe].beast else "убил"} {who}', cause, vow)
            self.say(f'{n(x)} {v(x, "поклялся")} отомстить', vow)
        elif vow.why == 'revolt':
            self.say(f'{n(x)} {v(x, "решил")} свергнуть правителя, {self.n(foe, "a")}', vow)
        else:
            self.say(f'{n(x)} {v(x, "поклялся")} одолеть {self.intro(foe, "a", x, vow.id, x)}', vow)
        price = self.r.delta['price_name']
        self.say(f'Своих сил не хватало, и {n(x)} {v(x, "заключил")} сделку с дьяволом. За силу {sex(x, "он пообещал", "она пообещала")} отдать {price}', self.r)
        win = self.w
        z = self.z
        if z.kind == 'kill' and z.b == x:
            self.say(f'Но и дьявольской силы не хватило. {cap(villain) if self.p[foe].beast else n(foe)} '
                     +(v(foe, 'убил') if not self.p[foe].beast else 'убил')+f' {n(x, "a")}', win, z)
            return
        result = next(e for e in self.events if win.id in e.refs and e.kind in ('kill', 'release', 'spare'))
        enemy = self.intro(foe, 'a')
        if result.kind == 'release':
            self.say(f'С этой силой {n(x)} {v(x, "одолел")} {enemy} и {v(x, "освободил")} {self.n(result.delta["free"], "a")}', win, result)
        elif result.kind == 'kill':
            self.say(f'С этой силой {n(x)} {v(x, "одолел")} и {v(x, "убил")} {enemy}', win, result)
        else:
            self.say(f'С этой силой {n(x)} {v(x, "одолел")} {enemy}, но {v(x, "пощадил")}', win, result)
        due = next((e for e in self.events if e.kind == 'pact_due'), None)
        loss = next((e for e in self.events if e.kind == 'maim'), None)
        if z.kind == 'harm_choice' and z.why == 'forget':
            self.say(f'{self.after(self.r, due)} дьявол пришёл за платой', due, loss)
            who = self.n(z.b) if z.b in self.named else (self.person(z.b, x, 'n', z.id)+' '+self.n(z.b) if self.kin(z.b, x, z.id) else self.intro(z.b))
            if z.delta['trouble'] == 'memory':
                tail = f'. Ради {sex(z.b, "него", "неё")} всё и было затеяно' if z.b == loved else ''
                a = self.n(z.b, 'a') if z.b in self.named or not self.kin(z.b, x, z.id) else self.person(z.b, x, 'a', z.id)+' '+self.n(z.b, 'a')
                self.say(f'{n(x)} {v(x, "забыл")} {a}{tail}', z)
            else:
                self.say(f'{who} больше не {v(z.b, "узнавал")} {n(x, "a")}', z)
            return
        self.say(f'{self.after(self.r, due)} дьявол пришёл за платой и забрал у {n(x, "g")} {price}', due, loss)
        if z.kind == 'harm_choice':
            if z.why == 'retrain' and z.delta.get('trade') in TRADES:
                self.say(f'Прежнее ремесло пришлось бросить. {n(x)} {v(x, "начал")} {TRADES[z.delta["trade"]]}', z)
            else:
                self.say(f'Прежнее ремесло {n(x, "d")} пришлось бросить', z)
        elif loss.delta['loss'] in LIVED:
            key = loss.delta['loss']
            self.say((FEMALE if self.p[x].female and key in FEMALE else LIVED)[key], loss)

    # ---------- лечение по приказу ----------
    def healer(self, arc):
        n, v, sex = self.n, self.v, self.sex
        h, owner = self.r.b, self.r.a
        death = self.via(self.r, 'dead')
        if death and death.kind == 'natural':
            self.say(f'{n(h)} {v(h, "умер")}'+{'age': ' от старости', 'plague': ' от чумы', 'hunger': ' от голода'}.get(death.why, ''), death)
        elif death and death.kind == 'kill':
            self.say(f'{n(h, "a")} {v(death.a, "убил")} {self.intro(death.a)}', death)
        gap = self.after(death, self.r) if death else 'однажды'
        self.say(f'{gap} {sex(owner, "некромант", "некромантка")} {n(owner)} {v(owner, "поднял")} {n(h, "a")} из могилы и {v(owner, "заставил")} работать', self.r)
        self.say(f'Началась чума. По приказу {n(owner, "g")} {sex(h, "мёртвый", "мёртвая")} {n(h)} {v(h, "сварил")} лекарство' if self.z.why == 'plague' else
                 f'По приказу {n(owner, "g")} {sex(h, "мёртвый", "мёртвая")} {n(h)} {v(h, "сварил")} лекарство', self.actor)
        kin = self.kin(self.z.a, h, self.z.id)
        if kin:
            self.say(f'Этим лекарством вылечили {self.person(self.z.a, h, "a", self.z.id)} {n(h, "g")}, {n(self.z.a, "a")}', self.z)
        count = arc.get('healed', 0)
        if count > 1:
            tail = count % 10
            people = 'человека' if tail in (2, 3, 4) and count % 100 not in (12, 13, 14) else 'человек'
            self.say(f'Всего {sex(h, "мёртвый лекарь спас", "мёртвая целительница спасла")} {count} {people}', self.z)

    # ---------- что было потом ----------
    def epilogue(self):
        """До двух карточек о том, что стало с главными людьми после развязки."""
        n, v, sex = self.n, self.v, self.sex
        z = self.z
        pair = [i for i in dict.fromkeys((self.h, z.a, z.b, self.w.b, self.r.a, self.r.b))
                if i in self.p and not self.p[i].beast and i in self.named]
        dead = {e.delta.get('dead') for e in self.events if e.kind == 'kill'} | {e.b for e in self.events if e.kind == 'kill'}
        alive = [i for i in pair if i not in dead and (not self.p[i].death or self.p[i].death > z.id)]
        room = 2
        # Беду сняли: завершает линию оборотня или забытого супруга.
        if z.kind == 'harm_choice' and z.delta['trouble'] in ('moon', 'door', 'wax'):
            cure = next((e for e in self.L[z.id:] if e.kind == 'cleanse' and z.delta['source'] in e.refs), None)
            if cure:
                self.say(f'{self.after(z, cure)} проклятие удалось снять', cure)
                room -= 1
        wedding = next((e for e in self.events if e.kind == 'marry'), None)
        if wedding:
            kids = [e for e in self.L[self.z.id+1:] if e.kind == 'born' and {e.a, e.b} == {wedding.a, wedding.b}]
            if kids and room:
                self.say('Потом у них '+CHILDREN.get(len(kids), f'родилось {len(kids)} детей'), *kids)
                room -= 1
        order = [i for i in alive if i == self.h]+[i for i in alive if i != self.h]
        for i in order[:1]:
            end = self.L[self.p[i].death] if self.p[i].death else None
            if not end or not room:
                continue
            if end.kind == 'natural':
                how = {'age': ' от старости', 'plague': ' от чумы', 'hunger': ' от голода'}.get(end.why, '')
                self.say(f'{self.after(z, end)} {n(i)} {v(i, "умер")}{how}', end)
            elif end.kind == 'kill':
                killer = end.a
                if killer in self.named and not self.p[killer].beast:
                    self.say(f'{self.after(z, end)} {n(i, "a")} {v(killer, "убил")} {n(killer)}', end)
                else:
                    # Убийца впервые назван здесь, поэтому сразу с ремеслом или роднёй.
                    self.say(f'{self.after(z, end)} {n(i, "a")} '+('убил ' if self.p[killer].beast else v(killer, 'убил')+' ')
                             +self.intro(killer, 'n', i, end.id), end)
