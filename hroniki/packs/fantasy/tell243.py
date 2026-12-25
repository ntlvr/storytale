"""Круг 24.2. Рассказ: выбранные главы жизни превращаются в карточки.

Поток данных: книга из `weave243.weave` -> `Teller.tell(book)` -> список
{text, events}. Зовёт `round243.judge`. Отбор глав текст не меняет: если фразы
нет, книга помечается пропуском `gap` и попадает в отчёт.

Как собирается. Каждая глава отдаёт карточки парой (событие, фраза). Карточки
всех глав ставятся по времени журнала, потом к ним добавляется «через N лет».
Имя человека поясняется один раз, а если он вернулся в другой главе, рассказчик
напоминает, кто это: на таком возвращении держится ирония (`memo`).

Правила текста из ТЗ PV: коротко, одно событие на карточку, без прямой речи, без
монет, бой одним-двумя словами, мотив только из журнала.
"""
from .anatomy import GIFTS
from .cards242 import Cards
from .chapters243 import GREAT
from .phrases236 import CREATURES
from .read234 import LOSSES, cap, years
from .russian import form

BEAST = {**CREATURES, 'frost': 'ледяной великан', 'skeleton': 'скелет'}
# Склонение двухсловных чудовищ: общий `form` склоняет только одно слово.
CASES = {'spider': dict(n='гигантский паук', g='гигантского паука', a='гигантского паука', d='гигантскому пауку', i='гигантским пауком'),
         'frost': dict(n='ледяной великан', g='ледяного великана', a='ледяного великана', d='ледяному великану', i='ледяным великаном'),
         'guardian': dict(n='фея', g='феи', a='фею', d='фее', i='феей')}
SHAPE = dict(hoard='драконом', troll='троллем', basilisk='василиском', spider='гигантским пауком', firebird='жар-птицей')
PAST = {'спас': 'спасла', 'пошёл': 'пошла', 'вошёл': 'вошла', 'нашёл': 'нашла', 'поклялся': 'поклялась', 'снёс': 'снесла', 'вынес': 'вынесла',
        'стерёг': 'стерегла', 'вывел': 'вывела', 'умер': 'умерла', 'погиб': 'погибла', 'смог': 'смогла', 'занял': 'заняла',
        'увёл': 'увела', 'отдал': 'отдала', 'пришёл': 'пришла', 'вырос': 'выросла', 'сам': 'сама', 'должен': 'должна'}

# Проклятия о конкретном человеке. Смысл — поле effect в troubles_data.CURSES, там
# сказано безлично («человек становится волком»), в карточке это звучит справкой.
# {o} он/она, {e} его/её, {d} ему/ей, {u} него/неё, {c} окончание прошедшего времени.
HEX = dict(
    moon='в каждое полнолуние {o} теперь становил{ся} волком, а наутро ничего не помнил{a}',
    hiccup='{o} икал{a} не переставая', beer='пить {o} теперь мог{la} только пиво',
    dust='всё, что {o} мастерил{a}, через год рассыпалось', honest='{o} больше не мог{la} соврать',
    liar='каждое {e} слово теперь было ложью', door='стоило {d} выйти за дверь, и знакомые {e} забывали',
    dread='каждый, кого {o} любил{a}, начинал {e} бояться', herd='за {i} повсюду ходили звери',
    threshold='без приглашения {o} не мог{la} войти в чужой дом', turnips='золото в {e} руках превращалось в репу',
    years='каждая ложь прибавляла {d} год', third='на третью просьбу {o} не мог{la} ответить отказом',
    sleepwalk='во сне {o} делал{a} то, чего боял{ся} наяву', mirror='чужие раны теперь открывались и на {p}',
    debt='пока за {i} был хоть один долг, {o} не мог{la} умереть', bare='ездить верхом {o} больше не мог{la}',
    rust='оружие рассыпалось у {u} в руках', silk='любые доспехи резали {d} кожу', cold='огонь в {e} доме всегда гас',
    silver='каждый сезон {o} отдавал{a} десятую часть денег чужому ребёнку', echo='в каждом {e} приветствии друзья слышали оскорбление',
    chain='{o} больше не мог{la} покинуть родное селение', wax='после каждой дороги родные принимали {e} за чужого человека',
    oath='{o} не мог{la} отказать в помощи никому из родных', ashes='каждую зиму половина {e} денег сгорала',
    bell='перед боем звон в ушах гнал {e} прочь', guest='каждый месяц {d} приходилось кормить первого встречного',
    ink='любые буквы расползались у {u} перед глазами', pilgrim='каждый сезон {e} тянуло бросить дом и уйти',
    grudge='{o} больше не мог{la} никого простить', tithe='{o} отдавал{a} полкошелька первому встречному бедняку',
    widow='каждое сватовство кончалось для {u} отказом')
LUCK = 40        # шанс испытания из журнала (ash_trial.chance, 15–94), ниже которого победу называем везением


class Teller(Cards):
    # Ключ главы -> метод t_*. Следующие круги дописывают сюда свои главы (`tell244`).
    NAMES = {
        'своя душа': 'soul', 'подвиг': 'quest', 'сделка': 'pact', 'месть': 'revenge', 'чудовище': 'slay',
        'дань дракону': 'tribute', 'плен': 'captive', 'выручил': 'rescue', 'проклятие': 'curse',
        'стал чудовищем': 'organ', 'великий некромант': 'lord', 'стал личом': 'lich',
        'поднял мертвеца': 'raise_', 'поднят из могилы': 'raised', 'зелье': 'potion', 'свадьба': 'wed',
        'трон': 'throne', 'свергнут': 'fallen', 'предал': 'betray', 'предан': 'betrayed',
        'открыл врата ада': 'gate', 'отказ': 'denied', 'убит': 'killed', 'отомстили за героя': 'avenged',
        'своя смерть': 'natural', 'камень': 'stone', 'украли славу': 'glory', 'увечье': 'hurt',
        'исцеление': 'heal', 'оловянная корона': 'tin', 'побег': 'run', 'запрет родителей': 'veto',
        'любовь ушла': 'lost', 'чума': 'plague', 'завал': 'ruin', 'сокровище': 'vault',
    }

    def v(self, i, stem):
        if i in self.p and self.p[i].beast:
            return PAST.get(stem, super().v(i, stem)) if self.p[i].beast in ('guardian', 'firebird') else stem
        if self.p[i].female and stem in PAST:
            return PAST[stem]
        return super().v(i, stem)

    def who(self, i, c='n', subj=0, at=None):
        """Участник в нужном падеже: чудовище, родня героя или ремесло с именем."""
        kind = self.p[i].beast
        if kind:
            return CASES[kind][c] if kind in CASES else form(BEAST.get(kind, 'зверь'), c)
        if i == self.h or i in self.named:
            return self.n(i, c)
        return self.intro(i, c, subj=subj or self.h, at=at)

    def pro(self, i, c='n'):
        return self.sex(i, *dict(n=('он', 'она'), a=('его', 'её'), g=('его', 'её'), d=('ему', 'ей'), u=('него', 'неё'), i=('ним', 'ней'))[c])

    def memo(self, i):
        """Напоминание о человеке из прежней главы. Говорится один раз."""
        old = self.roles.get(i)
        if not old or old[0] == self.now or self.cur.day-old[2] < 1080:
            return ''                       # меньше трёх лет: читатель и так помнит
        del self.roles[i]
        return f'. {old[1]}'

    def role(self, i, text):
        """Запомнить, чем человек важен. Первая роль главнее: с неё всё началось."""
        self.roles.setdefault(i, (self.now, cap(text), self.cur.day))

    def tell(self, book):
        """Вход: книга с главами. Выход: карточки с номерами событий."""
        self.h, self.used, self.named, self.roles, self.out = book['hero'], set(), set(), {}, []
        self.H, self.r = self.p[self.h].name, self.L[book['chapters'][0].a]
        self.z = self.L[book['chapters'][-1].z]
        steps = []
        self.keys = {c.key for c in book['chapters']} | {c.tag for c in book['chapters']}
        self.ids = set().union(*(c.ids for c in book['chapters']))
        self.book = book['chapters']
        self.crew = [c.cast for c in book['chapters']]
        for n, c in enumerate(book['chapters']):
            self.now = n
            name = self.NAMES[c.key]
            for e, text in getattr(self, 't_'+name)(c.d):
                steps.append((e.id, len(steps), n, e, text))
        steps.extend((at, len(steps)+i, n, e, text) for i, (at, n, e, text) in enumerate(self.asides(steps)))
        steps.sort(key=lambda s: s[:2])
        last = None
        for _, _, n, e, text in steps:
            self.now, self.prev, self.cur = n, last, e            # prev — событие прошлой карточки
            line = text() if callable(text) else text
            if not line:
                continue
            if last is None:
                j = self.h
                # В той же карточке имя не повторяем: «Жил на свете лекарь Баром. Он женился».
                if line.startswith(self.H+' '):
                    line = self.sex(j, 'Он', 'Она')+line[len(self.H):]
                line = f'{self.sex(j, "Жил на свете", "Жила на свете")} {self.job(j)} {self.H}. '+cap(line)
                self.named.add(j)
            else:
                gap = (e.day-last.day)//360
                if gap > 0:
                    line = 'через '+('год' if gap == 1 else years(gap))+(', ' if line.startswith('чтобы') else ' ')+line
            last = e if last is None or e.day > last.day else last
            self.say(line, e)
        names = [self.p[i].name for i in self.named if not self.p[i].beast]
        book['namesakes'] = len(names) != len(set(names))
        return self.out

    def asides(self, steps):
        """Карточки вне глав: [(место по номеру события, номер главы, событие, фраза)]. См. `tell244`."""
        return []

    def lose(self, scar):
        """Чего лишился: винительный падеж из таблицы потерь мира."""
        # «Потерял лицо» читатель понял бы как позор, а это волшебная потеря.
        return LOSSES[scar.delta['loss']].price+(
            f'. Даже родные перестали {self.pro(self.h, "a")} узнавать' if scar.kind == 'maim' and scar.delta['loss'] == 'face' else '')

    # ---------- ад, дьявол, подвиги ----------
    def t_soul(self, d):
        H, h, s = self.H, self.h, d['back'].a
        yield d['taken'], lambda: f'из врат ада вышел дьявол и украл у {self.n(h, "g")} душу'

        def back():
            where = 'за ней' if self.prev is d['taken'] else f'за душой {self.n(h, "g")}'
            text = f'{where} в ад {self.v(s, "спустился")} {self.who(s, at=d["back"].id)} и {self.v(s, "вернул")} её{" "+self.n(h, "d") if self.prev is d["taken"] else ""}'
            self.role(s, f'когда-то {self.n(s)} {self.v(s, "вернул")} {self.n(h, "d")} душу')
            return text
        yield d['back'], back

    def t_quest(self, d):
        feat, h, H, v, pro = d['feat'], self.h, self.H, self.v, self.pro
        vow, z, scar = d['vow'], d['z'], d['scar']
        lord = vow.b
        lost = lambda: self.lose(scar)
        goal = dict(
            necromancer=lambda: f'{self.sex(lord, "великий некромант", "великая некромантка")} {self.n(lord)} {v(lord, "собирал")} войско мертвецов, и {H} {v(h, "поклялся")} {pro(lord, "a")} остановить'+self.memo(lord),
            frost=lambda: f'ледяной великан заморозил поля, и {H} {v(h, "поклялся")} растопить лёд',
            tribute=lambda: f'дракон брал дань с родных мест {self.n(h, "g")}, и {H} {v(h, "поклялся")} это прекратить',
            seal=lambda: f'{H} {v(h, "поклялся")} запечатать врата ада',
            souls=lambda: f'{H} {v(h, "решил")} отнять у дьявола украденные души',
            undying=lambda: f'{H} {v(h, "узнал")}, что можно добыть вечную молодость, и {v(h, "загорелся")} этим',
            egg=lambda: f'{H} {v(h, "решил")} добыть драконье яйцо и вырастить дракона',
            cleanse=lambda: f'на соседние деревни легла порча, и {H} {v(h, "взялся")} её снять',
            bridge=lambda: f'тролль грабил всех на переправе, и {H} {v(h, "решил")} построить мост в обход',
            underworld=lambda: self.lament(d))[feat]
        yield vow, goal
        trial = next((x for x in self.L[vow.id:(z or scar or vow).id+1] if x.kind == 'ash_trial' and x.a == h
                      and vow.id in x.refs), None)
        mate = next((x.b for x in self.L[vow.id:(z or vow).id] if x.kind == 'join' and x.a == h and vow.id in x.refs
                     and self.life_human(x.b)), 0)
        if d['shut']:
            yield d['shut'], lambda: f'{H} {v(h, "вошёл")} во врата и {v(h, "закрыл")} их с той стороны. Обратно {pro(h)} уже не {v(h, "вышел")}'
            return
        if d['won']:
            count = z.delta['count']

            def done():
                if feat == 'souls':
                    names = [e.b for e in d['back'] if any(e.b in c for k, c in enumerate(self.crew) if k != self.now)]
                    who = f'. Среди них была и душа {self.who(names[0], "g")}' if names and count > 1 else ''
                    return f'{H} {v(h, "спустился")} в ад и {v(h, "вынес")} оттуда '+self.souls(count)+who
                if feat == 'necromancer':
                    self.role(lord, '')
                    return f'{H} {v(h, "победил")} {self.n(lord, "a")}. Войско мертвецов рассыпалось в прах'
                if feat == 'undying':
                    return f'{H} {v(h, "перестал")} стареть, но {v(h, "заплатил")} за это: {pro(h)} {v(h, "потерял")} '+(lost() if scar else 'покой')
                if feat == 'underworld':
                    i = vow.b
                    return (f'{H} {v(h, "спустился")} в царство мёртвых и {v(h, "вернул")} душу {self.n(i, "g")}'
                            + (f'. За это {pro(h)} {v(h, "отдал")} {lost()}' if scar else ''))
                return dict(
                    frost=f'{H} {v(h, "разжёг") if not self.p[h].female else "разожгла"} священный огонь, и лёд сошёл с полей',
                    tribute=f'{H} {v(h, "выстоял")} перед драконом. Больше тот дани здесь не брал',
                    seal=f'{H} {v(h, "вошёл")} во врата и {v(h, "запечатал")} их. Погибнуть там не дало проклятие: умереть с долгами {pro(h)} не {v(h, "мог")}',
                    egg=f'из яйца вылупился дракон. Он вырос и стал защищать {self.n(h, "a")}',
                    cleanse=f'{H} {v(h, "снял")} порчу со всей округи',
                    bridge=f'мост построили, и тролль остался без добычи')[feat]
            def lucky():
                text = done()
                # Как обычный человек справился с дьяволом: журнал знает шанс.
                if trial and trial.delta['chance'] <= LUCK and feat not in ('undying', 'egg'):
                    text += f'. Шансов почти не было, но {self.pro(h, "d")} повезло'
                elif mate and self.kin(mate, h, z.id):
                    text += f'. {self.pro(h, "d").capitalize()} {v(mate, "помогал")} {self.who(mate, at=z.id)}'
                return text
            yield (d['back'][0] if d['back'] else z), lucky
            if d['hexed'] and feat == 'souls':
                trouble = d['hexed'].delta['trouble']
                yield d['hexed'], lambda: f'дьявол в долгу не остался: на {self.n(h, "a")} легло проклятие, и {self.hexed(trouble)}'
            return
        fate = d['fate']
        if fate:
            def lost_fight():
                if fate.kind == 'kill':
                    return f'{H} {v(h, "вышел")} против {self.n(lord, "g")} и {v(h, "погиб")}'
                if fate.kind == 'capture':
                    return f'{H} {v(h, "вышел")} против {self.n(lord, "g")}, {v(h, "проиграл")} и {v(h, "попал")} в плен'
                return f'{H} {v(h, "вышел")} против {self.n(lord, "g")} и {v(h, "проиграл")}, но {v(h, "остался")} {self.sex(h, "жив", "жива")}'
            yield fate, lost_fight
        elif scar:
            place = dict(souls='в ад', underworld='в царство мёртвых', seal='во врата ада').get(feat)
            yield scar, lambda: ((f'{H} {v(h, "спустился")} {place}' if place != 'во врата ада' else f'{H} {v(h, "вошёл")} {place}')
                                 + f', но не {v(h, "справился")} и {v(h, "потерял")} {lost()}' if place else
                                 ('ничего не вышло' if self.prev is vow else dict(cleanse='снять порчу не вышло', bridge='мост построить не вышло',
                                  tribute='от дракона избавиться не вышло', frost='растопить лёд не вышло', undying='вечную молодость найти не вышло',
                                  egg='яйцо добыть не вышло', necromancer='победить не вышло')[feat])+f', а {H} {v(h, "потерял")} {lost()}')
        elif z and feat == 'necromancer':
            yield z, lambda: f'но у войска мертвецов {H} {v(h, "струсил")} и {v(h, "повернул")} назад'

    def lament(self, d):
        """Чью душу герой хочет вернуть. Смерть этого человека — источник клятвы."""
        i, h = d['vow'].b, self.h
        return f'{self.H} {self.v(h, "поклялся")} вернуть из царства мёртвых душу {self.who(i, "g", at=d["vow"].id)}'+self.memo(i)

    def souls(self, n):
        if n == 1:
            return 'одну душу'
        tail = n % 10
        return f'{n} '+('душу' if tail == 1 and n % 100 != 11 else 'души' if tail in (2, 3, 4) and n % 100 not in (12, 13, 14) else 'душ')

    def hexed(self, trouble):
        """Смысл проклятия словами таблицы мира."""
        he = not self.p[self.h].female
        return HEX[trouble].format(
            o='он' if he else 'она', e='его' if he else 'её', d='ему' if he else 'ей', u='него' if he else 'неё',
            i='ним' if he else 'ней', p='нём' if he else 'ней', a='' if he else 'а', ся='ся' if he else 'ась', la='' if he else 'ла')

    def t_pact(self, d):
        h, H, v, pro = self.h, self.H, self.v, self.pro
        vow, foe = d['vow'], d['vow'].b
        price = d['pact'].delta['price_name']

        def deal():
            if vow.why == 'save' and self.life_human(vow.c):
                aim = f'освободить {self.who(vow.c, "a", at=vow.id)} из плена'
            elif vow.why == 'avenge' and self.life_human(vow.c) and vow.c in self.life.died and self.life.died[vow.c].id < vow.id:
                aim = f'отомстить {self.who(foe, "d", at=vow.id)} за {self.who(vow.c, "a", at=vow.id)}'
            elif vow.why == 'revolt':
                aim = f'свергнуть {self.ruler(foe)}'
            elif vow.why == 'epic':
                aim = 'исполнить клятву'
            else:
                aim = f'одолеть {self.who(foe, "a", at=vow.id)}'
            return f'чтобы {aim}, {H} {v(h, "продал")} дьяволу {price}. Взамен тот дал {pro(h, "d")} силу'
        yield d['pact'], deal
        got = d['got']
        if got:
            def result():
                if got.kind == 'release':
                    return f'сила помогла: {H} {v(h, "отбил")} {self.who(got.delta["free"], "a")}'
                other = got.b if got.a == h else got.a
                return f'сила помогла: {H} {v(h, "одолел")} {self.who(other, "a")}' + (f' и {v(h, "убил")} {pro(other, "a") if not self.p[other].beast else "его"}' if got.kind == 'kill' else f', но {v(h, "пощадил")}')
            yield got, result
        forgot = d['forgot']
        if forgot:
            yield forgot, lambda: f'дьявол пришёл за платой, и {H} {v(h, "забыл")} {self.who(forgot.b, "a")}' if forgot.delta['trouble'] == 'memory' else f'дьявол забрал {price}, и {self.who(forgot.b)} больше не {v(forgot.b, "узнавал")} {self.n(h, "a")}'
        else:
            end = self.life.died.get(foe)
            alive = not got and vow.why in ('hunt', 'avenge', 'revolt') and foe and foe != h and (not end or end.id > d['loss'].id)
            yield d['loss'], lambda: f'дьявол пришёл за платой, и {H} {v(h, "потерял")} {self.lose(d["loss"])}' + (
                f'. А {self.who(foe)} так и {self.v(foe, "остался")} {"жив" if self.p[foe].beast or not self.p[foe].female else "жива"}' if alive else '')

    def life_human(self, i):
        return bool(i) and i in self.p and not self.p[i].beast and i != self.h

    # ---------- враги и чудовища ----------
    def t_revenge(self, d):
        h, H, v, pro = self.h, self.H, self.v, self.pro
        cause, fate, foe, hurt = d['cause'], d['fate'], d['foe'], d['hurt']
        great = self.p[foe].beast

        def why():
            whom = self.n(h, 'a') if hurt == h else self.who(hurt, 'a', subj=foe, at=d['tries'][0].id) if hurt else ''
            if cause.kind == 'kill':
                text = f'{self.who(foe)} {v(foe, "убил")} {whom}'+self.memo(foe)
            elif cause.kind == 'turn':
                text = f'{self.who(foe)} в бою {v(foe, "предал")} {self.n(h, "a")}'+self.memo(foe)
            else:
                text = f'{self.who(foe)} в полнолуние {v(foe, "стал")} волком и {v(foe, "набросился")} на {whom}'+self.memo(foe)
            return text
        yield cause, why

        def end():
            tries = ' со второй попытки' if len(d['tries']) == 2 else ''
            if fate.kind == 'kill' and fate.a == h:
                return f'{H} {v(h, "отомстил")}{tries}: {pro(h)} {v(h, "убил")} {self.who(foe, "a")}'
            if fate.kind == 'kill':
                return f'{H} {v(h, "пошёл")} мстить и {v(h, "погиб")} от руки {self.who(foe, "g")}' if not great else f'{H} {v(h, "пошёл")} мстить, но {self.who(foe)} {v(foe, "убил")} и {pro(h, "a")}'
            if fate.kind == 'spare' and fate.a == h:
                return f'{H} {v(h, "победил")} {self.who(foe, "a")}, но {v(h, "пощадил")}'
            if fate.kind == 'spare':
                return f'{H} {v(h, "пошёл")} мстить и {v(h, "проиграл")}. {cap(self.who(foe))} {v(foe, "пощадил")} {pro(h, "a")}'
            return f'{H} {v(h, "пошёл")} мстить, {v(h, "проиграл")} и {v(h, "попал")} в плен' if fate.b == h else f'{H} {v(h, "победил")} и {v(h, "взял")} {self.who(foe, "a")} в плен'
        yield fate, end

    def t_slay(self, d):
        e = d['kill']
        yield e, lambda: (f'{self.H} {self.v(self.h, "вышел")} {"против "+self.who(e.b, "g") if self.p[e.b].beast in GREAT else "на охоту"} и {self.v(self.h, "убил")} {"его" if self.p[e.b].beast in GREAT else self.who(e.b, "a")}' if e.why == 'hunt' else
                          f'{self.who(e.b)} {self.v(e.b, "напал")} из засады, но {self.H} {self.v(self.h, "убил")} {"его" if self.v(e.b, "напал") == "напал" else "её"}')

    def t_tribute(self, d):
        h, v = self.h, self.v
        yield d['cell'], lambda: f'дракон потребовал от деревни человека, и ему отдали {self.n(h, "a")}'

        def free():
            s = d['saver']
            if s == h:
                return f'{self.H} {v(h, "сбежал")}'
            how = f'{self.who(s)} {v(s, "победил")} дракона, и {self.H} {v(h, "вернулся")} домой' if d['free'].kind == 'free' else \
                f'{self.who(s)} {v(s, "вызволил")} {self.n(h, "a")} у дракона'
            self.role(s, f'когда-то {self.n(s)} {v(s, "вызволил")} {self.n(h, "a")} у дракона')
            return how+self.memo(s)
        yield d['free'], free

    def t_captive(self, d):
        h, v, foe, s = self.h, self.v, d['cell'].a, d['free'].a

        def cell():
            text = f'{self.who(foe)} {v(foe, "взял")} {self.n(h, "a")} в плен'+self.memo(foe)
            self.role(foe, f'когда-то {self.n(foe)} {v(foe, "держал")} {self.n(h, "a")} в плену')
            return text
        yield d['cell'], cell

        def free():
            verb = 'выкупил' if d['free'].kind == 'ransom' else 'отбил'
            text = f'{self.who(s)} {v(s, verb)} {self.n(h, "a")} из плена'+self.memo(s)
            self.role(s, f'когда-то {self.n(s)} {v(s, verb)} {self.n(h, "a")} из плена')
            return text
        yield d['free'], free

    def t_rescue(self, d):
        h, v, foe, s = self.h, self.v, d['cell'].a, d['who']

        def cell():
            return f'{self.who(foe)} {v(foe, "взял")} в плен {self.who(s, "a", subj=foe, at=d["free"].id)}'+self.memo(foe)
        yield d['cell'], cell

        def free():
            verb = 'выкупил' if d['free'].kind == 'ransom' else 'отбил'
            text = f'{self.H} {v(h, verb)} {self.n(s, "a")}'
            self.role(s, f'когда-то {self.H} {v(h, verb)} {self.n(s, "a")} из плена')
            return text+self.memo(s)
        yield d['free'], free

    # ---------- проклятия и превращения ----------
    def t_curse(self, d):
        h, H, v, pro = self.h, self.H, self.v, self.pro
        e, hit, slain, trouble = d['hex'], d['hit'], d['slain'], d['trouble']
        if slain:
            yield slain, lambda: f'проклятие {self.sex(slain.b, "убитого", "убитой")} перешло на {self.n(h, "a")}: {self.hexed(trouble)}' if self.prev is slain else f'{H} {v(h, "убил")} {self.who(slain.b, "a")}, а с {pro(slain.b, "i")} и чужое проклятие досталось {pro(h, "d")}: {self.hexed(trouble)}'
        else:
            stone = any(c.key == 'камень' and c.a < e.id < c.z for c in self.book)
            yield e, lambda: (f'пока {self.H} {v(h, "стоял")} камнем, на {pro(h, "u")} легло проклятие: ' if stone else
                              f'на {self.n(h, "a")} легло проклятие: ')+self.hexed(trouble)
        if hit:
            def blow():
                who = self.who(hit.b, 'a', at=hit.id)
                if hit.why == 'beast':
                    text = f'в полнолуние {H} {v(h, "набросился")} на {who}'
                elif hit.why == 'forget':
                    text = f'{H} {v(h, "вернулся")} из дороги, и {self.who(hit.b, at=hit.id)} не {v(hit.b, "узнал")} {pro(h, "a")}'
                else:
                    text = f'{H} {v(h, "оттолкнул")} {who}'
                return text+self.memo(hit.b)
            yield hit, blow
        if d['cure'] and (d['near'] or d['healer']):
            s = d['healer']
            if s and any(s in c for k, c in enumerate(self.crew) if k != self.now):
                yield d['cure'], lambda: f'проклятие {v(s, "снял")} {self.who(s)}'+self.memo(s)
            else:
                yield d['cure'], lambda: 'проклятие удалось снять'

    def t_organ(self, d):
        h, H, v, pro = self.h, self.H, self.v, self.pro
        kind = d['trouble']
        yield d['graft'], lambda: (f'ради силы {H} {v(h, "вживил")} себе {GIFTS[kind].name}')
        yield d['turn'], lambda: ('сила пришла, но ' if self.prev is d['graft'] else f'{H} {v(h, "получил")} силу, но ')+(
            f'{self.pro(h) if self.prev is d["graft"] else ""} {v(h, "сам")} {v(h, "стал")} {SHAPE[kind]}')

    def t_lord(self, d):
        h, H, v = self.h, self.H, self.v
        yield d['start'], lambda: f'{H} {v(h, "поднял")} из могилы {self.who(d["start"].b, "a")} и {v(h, "начал")} собирать войско мертвецов'
        foes = [e for e in d['foes'] if e.a != h]
        if len(foes) > 2:
            tail = len(foes) % 10
            word = 'герой' if tail == 1 and len(foes) % 100 != 11 else 'героя' if tail in (2, 3, 4) and len(foes) % 100 not in (12, 13, 14) else 'героев'
            yield foes[len(foes)//2], lambda: f'{len(foes)} {word} {"поклялся" if word == "герой" else "поклялись"} остановить {self.n(h, "a")}. Мертвецов становилось только больше'

    def t_lich(self, d):
        h, H, v, s = self.h, self.H, self.v, d['saved']
        yield d['lich'], lambda: f'{H} {v(h, "стал")} личом: смерть теперь забирала не {self.pro(h, "a")}, а мертвецов из войска'
        if s:
            yield s, lambda: f'смерть пришла за {self.n(h, "i")}, но вместо {self.pro(h, "u")} в прах {v(s.b, "рассыпался")} {self.who(s.b)}'

    def t_raise_(self, d):
        h, H, v, dead = self.h, self.H, self.v, d['bind'].b
        yield d['bind'], lambda: f'{H} {v(h, "поднял")} из могилы {self.who(dead, "a", at=d["bind"].id)} и {v(h, "заставил")} работать'+self.memo(dead)
        if d['love']:
            yield d['love'], lambda: f'{H} {v(h, "полюбил")} {self.sex(dead, "мертвеца", "мёртвую")} {self.n(dead, "a")}'
        if d['ask']:
            s = d['ask'].a

            def ask():
                kin = self.kin(s, dead, d['ask'].id)
                who = f'{kin} {self.n(dead, "g")} {self.n(s)}' if kin and s not in self.named else self.who(s)
                return f'{who} {v(s, "попросил")} отпустить {self.n(dead, "a")} обратно в могилу. '+(
                    f'{H} {v(h, "согласился")}' if d['rest'] else f'{H} {v(h, "отказал")}')
            yield d['ask'], ask

    def t_raised(self, d):
        h, e = self.h, d['bind']
        end = self.life.died.get(h)
        if end and end.id < e.id and end.id not in self.ids:
            # Смерть обязана прозвучать до того, как героя поднимут из могилы.
            yield end, lambda: f'{self.H} {self.v(h, "умер")}' + {'age': ' от старости', 'plague': ' от чумы', 'hunger': ' от голода'}.get(end.why, '') \
                if end.kind == 'natural' else f'{self.n(h, "a")} {self.v(end.a, "убил")} {self.who(end.a)}' if end.kind == 'kill' else ''

        def up():
            kin = self.who(e.a)
            into = 'забрал в войско мертвецов' if e.kind == 'dead_rise' else 'заставил работать на себя'
            verb, _, rest = into.partition(' ')
            return f'{kin} {self.v(e.a, "поднял")} {self.n(h, "a")} из могилы и {self.v(e.a, verb)} {rest}'+self.memo(e.a)
        yield e, up

    # ---------- люди ----------
    def t_potion(self, d):
        h, H, v, pro = self.h, self.H, self.v, self.pro
        y = d['love'].b

        def drink():
            same = y == d['drink'].b
            seller = f' у {self.sex(y, "алхимика", "алхимички")} {self.n(y, "g")}' if same else ''
            text = f'{H} {v(h, "купил")}{seller} приворотное зелье и {v(h, "влюбился")} в первого встречного. '
            return text+(f'Это {self.sex(y, "был сам продавец", "была сама продавщица")}' if same else
                         f'Это {self.sex(y, "был", "была")} {self.who(y)}')
        yield d['drink'], drink
        if d['wed']:
            yield d['wed'], lambda: f'{H} и {self.n(y)} поженились'
        else:
            g = d['lost'].b
            yield d['lost'], lambda: f'но {self.n(y)} {self.other(y, g)}'

    def t_wed(self, d):
        e = d['wed']
        y = e.b if e.a == self.h else e.a
        yield e, lambda: f'{self.H} {self.sex(self.h, "женился на", "вышла замуж за")} {self.spouse(y)}'+self.widow(y, e)+self.memo(y)

    def other(self, y, g):
        """Кого y выбрал вместо героя. Имени не называем: дальше этот человек не нужен."""
        woman = self.p[g].female
        return self.sex(y, 'женился на '+('другой' if woman else 'другом'), 'вышла замуж за '+('другую' if woman else 'другого'))

    def widow(self, y, e):
        """Читатель видел, что y уже в браке («любовь ушла»). Куда делся тот супруг?"""
        old = [i for pair, n in self.life.unions.items() if y in pair and n < e.id for i in pair-{y, self.h}]
        if 'любовь ушла' not in self.keys or not old:
            return ''
        if all(i in self.life.died and self.life.died[i].id < e.id for i in old):
            return f'. {self.pro(y).capitalize()} к тому времени {self.v(y, "овдовел")}'
        return f'. Прежний брак {self.pro(y, "g")} к тому времени распался'

    def spouse(self, y):
        """«Женился на X»: предложный падеж у имён совпадает с дательным не всегда."""
        if not self.p[self.h].female:
            return self.n(y, 'd') if self.p[y].female else self.n(y, 'g')[:-1]+'е'
        return self.intro(y, 'a', at=1) if y not in self.named else self.n(y, 'a')

    def t_throne(self, d):
        e = d['crown']
        yield e, lambda: f'{self.H} {self.v(self.h, "победил")} {self.ruler(e.b)} и {self.v(self.h, "занял")} его место'.replace('его место', self.pro(e.b, 'g')+' место')+self.memo(e.b)

    def ruler(self, i):
        """Имя правителя без ремесла: «правителя писаря Ораса» звучит нелепо."""
        self.named.add(i)
        return self.sex(i, 'правителя ', 'правительницу ')+self.n(i, 'a')

    def t_fallen(self, d):
        e = d['crown']
        yield e, lambda: f'{self.who(e.a)} {self.v(e.a, "сверг")} {self.n(self.h, "a")} и {self.v(e.a, "занял")} {self.pro(self.h, "g")} место'+self.memo(e.a)

    def t_betray(self, d):
        e = d['turn']
        yield e, lambda: f'посреди боя {self.H} {self.v(self.h, "предал")} {self.who(e.b, "a")} и {self.v(self.h, "перешёл") if not self.p[self.h].female else "перешла"} к {self.who(e.c, "d")}'

    def t_betrayed(self, d):
        e = d['turn']

        def text():
            line = f'посреди боя {self.who(e.a)} {self.v(e.a, "предал")} {self.n(self.h, "a")} ради выгоды'+self.memo(e.a)
            self.role(e.a, f'когда-то {self.n(e.a)} {self.v(e.a, "предал")} {self.n(self.h, "a")}')
            return line
        yield e, text

    def t_gate(self, d):
        h, H, v = self.h, self.H, self.v
        yield d['gate'], lambda: f'{H} {v(h, "вскрыл")} древнюю сокровищницу. Вместе с сокровищами там были врата ада, и они открылись'

    def t_denied(self, d):
        e, h, v = d['deny'], self.h, self.v

        def text():
            line = f'{self.H} {v(h, "попросился")} на службу к {self.who(e.b, "d")}, но {self.pro(h, "a")} не взяли'
            self.role(e.b, f'когда-то {self.n(e.b)} не {v(e.b, "взял")} {self.n(h, "a")} на службу')
            return line
        yield e, text

    # ---------- бытовые чудеса ----------
    def t_stone(self, d):
        yield d['curse'], lambda: f'василиск взглянул на {self.n(self.h, "a")} и обратил {self.pro(self.h, "a")} в камень'
        yield d['wake'], lambda: f'чары спали, и {self.H} {self.v(self.h, "ожил")}'

    def t_glory(self, d):
        e, h, t = d['lie'], self.h, d['thief']
        yield e, lambda: f'{self.who(t)} {self.v(t, "рассказал")} всем, что это {self.v(t, "сделал")} {self.pro(t)}. Слава {self.n(h, "g")} досталась {self.pro(t, "d")}' if e.a == t else f'{self.who(e.a)} {self.v(e.a, "перепутал")} и {self.v(e.a, "рассказал")} всем, что это сделал{self.sex(t, "", "а")} {self.who(t)}. Слава {self.n(h, "g")} досталась {self.pro(t, "d")}'
        if d['back']:
            yield d['back'], lambda: f'правда вышла наружу, и славу вернули {self.n(h, "d")}'

    def t_hurt(self, d):
        yield d['scar'], lambda: f'{self.H} {self.v(self.h, "покалечился")} на работе и {self.v(self.h, "потерял")} {self.lose(d["scar"])}'

    def t_heal(self, d):
        yield d['back'], lambda: f'{self.H} {self.v(self.h, "отдал")} джинну все сбережения, и тот вернул {self.pro(self.h, "d")} {self.lose(d["back"])}'

    def t_tin(self, d):
        yield d['crown'], lambda: f'{self.H} {self.v(self.h, "попросил")} у джинна корону. Джинн не обманул, только корона оказалась из олова'

    def t_run(self, d):
        e, h = d['run'], self.h
        yield e, lambda: (f'к {self.n(h, "d")} {self.v(e.b, "посватался")} {self.who(e.b)}, но {self.pro(h)} {self.v(h, "любил")} '
                          f'{self.who(e.c, "a")} и {self.v(h, "сбежал")} из дома')

    def t_veto(self, d):
        e, h = d['veto'], self.h
        yield e, lambda: f'{self.H} и {self.who(e.c)} собрались пожениться, но {self.who(e.a, at=e.id)} {self.v(e.a, "запретил")}'
        if d['wed']:
            yield d['wed'], lambda: f'{self.H} {self.v(h, "ослушался")}, и свадьбу сыграли'
        else:
            yield d['obey'], lambda: f'{self.H} {self.v(h, "послушался")}, и свадьбы не было'

    def t_lost(self, d):
        e, h = d['lost'], self.h
        yield e, lambda: f'{self.H} {self.v(h, "полюбил")} {self.who(e.c, "a")}, но {self.pro(e.c)} {self.other(e.c, e.b)}'

    def t_plague(self, d):
        s = d['healer']

        def cure():
            text = f'{self.H} {self.v(self.h, "заболел")} чумой. {self.pro(self.h, "a").capitalize()} {self.v(s, "спас")} {self.who(s)}: {self.pro(s)} {self.v(s, "сварил")} лекарство'
            self.role(s, f'когда-то {self.n(s)} {self.v(s, "спас")} {self.n(self.h, "a")} от чумы')
            return text+self.memo(s)
        yield d['cure'], cure

    def t_ruin(self, d):
        e, down = d['out'], d['down']
        yield down, lambda: f'в древних руинах {self.who(e.b, "a")} завалило камнями'
        yield e, lambda: f'{self.who(e.a, at=e.id)} {self.v(e.a, "откопал")} {self.n(e.b, "a")} живым' .replace('живым', self.sex(e.b, 'живым', 'живой'))+self.memo(e.a if e.a != self.h else e.b)

    def t_vault(self, d):
        yield d['vault'], lambda: f'в древних руинах {self.H} {self.v(self.h, "нашёл")} сокровище'

    # ---------- конец ----------
    def t_killed(self, d):
        e, h = d['kill'], self.h
        yield e, lambda: f'{self.n(h, "a")} {self.v(e.a, "убил")} {self.who(e.a, at=e.id)}'+(self.why(e) or self.memo(e.a))

    def why(self, e):
        """За что убили героя: по началу боя (`attack`). '' — причины в журнале нет.

        attack.why — цель нападавшего, attack.c — за кого он мстил или кого спасал.
        """
        win = self.life.ref(e, 'blow')
        fight = self.life.ref(self.L[win.id], 'contest') if win else None
        k = e.a
        if not fight or fight.kind != 'attack':
            return ' на войне' if e.why == 'campaign' else ''
        if fight.a == self.h:                      # герой напал сам и проиграл
            H, v, h, c = self.H, self.v, self.h, fight.c
            if fight.why == 'hunt' and any(x.kind == 'form_change' and x.a == k for x in self.L[1:e.id]):
                return f'. {H} {v(h, "пришёл")} убить {self.pro(k, "a")} как чудовище'
            if fight.why == 'save' and self.life_human(c):
                return f'. {H} {v(h, "хотел")} освободить из плена {self.who(c, "a", at=e.id)}'
            return {'raid': f'. {H} {v(h, "напал")} {self.sex(h, "первым", "первой")}',
                    'avenge': f'. {H} {v(h, "пришёл")} мстить'+(f' за {self.who(c, "a", at=e.id)}' if self.life_human(c) else ''), 'revolt': f'. {H} {v(h, "хотел")} занять {self.pro(k, "g")} место',
                    'escape': f'. {H} {v(h, "пытался")} сбежать из плена'}.get(fight.why, '')
        c = fight.c
        if fight.why == 'avenge' and self.life_human(c) and c != k:
            return f'. Это была месть за {self.who(c, "a", at=e.id)}'
        if fight.why == 'avenge':
            return '. Это была месть'
        if fight.why == 'save' and self.life_human(c):
            return f', спасая из плена {self.who(c, "a", at=e.id)}'
        if fight.why == 'hunt':
            shape = next((x for x in self.L[1:e.id] if x.kind == 'form_change' and x.a == self.h), None)
            if shape:
                return ': за '+self.pro(self.h, 'i')+' охотились как за чудовищем'
            return ''
        return {'raid': ' в набеге', 'rob': ' ради денег', 'revolt': ', чтобы занять '+self.pro(self.h, 'g')+' место',
                'escape': ' при побеге из плена'}.get(fight.why, '')

    def t_avenged(self, d):
        e = d['kill']
        yield e, lambda: f'за {self.n(self.h, "a")} {self.v(e.a, "отомстил")} {self.who(e.a, at=e.id)}: {self.pro(e.a)} {self.v(e.a, "убил")} {self.who(e.b, "a")}'

    def t_natural(self, d):
        e, h, H, v = d['end'], self.h, self.H, self.v
        how = {'age': ' от старости', 'plague': ' от чумы', 'hunger': ' от голода'}.get(e.why, '')
        if 'подвиг:undying' in self.keys:
            yield e, lambda: f'{H} {v(h, "умер")}{how}. Вечной молодости не вышло'
        elif 'великий некромант' in self.keys:
            yield e, lambda: f'{H} {v(h, "умер")}{how}. Победить {self.pro(h, "a")} так никто и не смог'
        else:
            yield e, lambda: f'{H} {v(h, "умер")}{how}'
