"""GigaGogol: ядро генератора историй (алгоритм PV: старт + концовка -> недостающие этапы).

ЗАЧЕМ. Собирает книгу из 12 карточек (12 шагов мономифа, мягко). У слабого автора ячеек меньше: см. Pack.volume(). Порядок сборки:
  1) СТАРТ (карточка 1) и КОНЦОВКА (12);  2) КУЛЬМИНАЦИЯ (8), которая их соединяет;
  3) событие между стартом и кульминацией (5) и между кульминацией и концовкой (10);
  4) дальше так же делятся оставшиеся промежутки, пока не заполнены 12 ячеек.

ЖАНРА ЗДЕСЬ НЕТ. Имена категорий, объекты, события, фразы и вопросы игроку лежат в packs/<жанр>/.
Это проверяет check.py (функция core_is_clean) и второй, тестовый пакет.

ЦИКЛ ДАННЫХ: Pack(папка) -> available(выбор) -> build(...) -> tell(book) -> строки -> style.py spoil() портит их по навыку Стиль.
  Shelf.ask() даёт игроку варианты, Shelf.write() собирает книгу и помнит прошлые, чтобы не повторяться.
Запуск: python3 engine.py [пакет] [seed] [сколько книг] [Сюжет] [Стиль] [Креативность]
"""
import itertools
import json
import math
import random
import re
import sys
from pathlib import Path

from style import misspell, murmur, spoil

STEPS = 12          # ячеек в полной книге (решение PV: строгий потолок 12)
CLIMAX = 8          # ячейка кульминации
DEBT = 'долг:'      # факт-обязательство: кто-то обязан его закрыть (поле «снимает»)
REF = r'<(\w\.[^>]+)>'   # ссылка на фразу объекта в шаблоне, что внутри: Pack.phrase()
GUN = 'ружьё:'      # чеховское ружьё: кто-то позже обязан им воспользоваться (поле «надо»)
ASK = 'вопрос:'     # вопрос читателя: любой факт может его открыть, но в книге обязан быть факт ANSWER с тем же именем
KINDS = 9        # по скольким последним книгам Shelf.kind() считает доли: с новой книгой выходит десять
BAN = math.inf   # объекту книга запрещена совсем: ни с каким откатом такой не берём (Shelf.only, assemble())
FAR = 50         # штраф объекту «не того рода»: больше любого износа (4 за книгу); assemble() сначала собирает книгу совсем без таких
ANSWER = 'ответ:'   # ...где угодно, раньше или позже. Какие вопросы бывают, ядро не знает: их называет пакет. См. unanswered()
MARK = '~'          # метка в начале фразы (что она значит, решает пакет); предел на книгу — «предел_меток» в [пакет]
TRACE = 0xE000       # невидимые метки имён (render() ставит, vary() снимает): номер падежа, у полного имени ещё + число падежей
ACTOR = r'@(\w+)\s?'  # @имя в тексте = в карточке действует ещё один персонаж; предел на книгу — «предел_лиц» в [пакет]
CASES = ' рдвтп'    # буква падежа после буквы объекта; пробел = именительный
FIRST = '{*}'       # сюда встаёт «зачин»: чем начать карточку, полка выбирает по кругу из «зачины» в [пакет], см. tell()
GENDERS = 'мжс'     # порядок форм в {X:он|она|оно}
AGAIN = 16          # сколько раз Shelf.write() пересобирает слишком похожую книгу
STALE = 5           # ...и сколько таких проб подряд без улучшения терпит: дальше обычно только время
ASKED = 1           # сколько заходов из TRIES тратим на проверку одного ответа игрока, см. Shelf.fits()
EFFORT = 60         # сколько проб перебора можно потратить на варианты одного вопроса: ENOUGH ответов уже есть — на тугие больше не тратимся
ENOUGH = 3          # ...и сколько ответов считаем достаточным, см. Shelf.options()
PATIENCE = 250      # сколько проб можно потратить на пересборку похожей книги, когда одна уже готова, см. Shelf.write()
QUICK = 5           # сколько заходов из TRIES даём сборке «только с объектами нужного рода», см. assemble()
PAIRS = 4           # вопросы скольких последних книг Shelf.next_question() старается не повторять
MEMORY = 8          # сколько книг «отдыхают» события и объекты, если пакет не задал «отдых»
TRIES = (30, 30, 40, 40, 60, 80)   # сколько проб в каждом заходе перебора; обычно хватает двух десятков (длиннее — только ждать дольше). Не вышло —
                    # новый заход с новым жребием: неудачный первый выбор дешевле бросить, чем перебирать под ним всё


def split_order(steps):
    """Порядок заполнения ячеек: края, кульминация, потом середины промежутков. steps = какие ячейки есть в книге.
    Полная книга -> [1,12,8,5,10,..]; короткая делится так же, просто промежутки кончаются раньше."""
    last, mid = len(steps) - 1, steps.index(CLIMAX)
    order, gaps = [0, last, mid], [(0, mid), (mid, last)]
    while gaps:
        nxt = []
        for a, b in gaps:
            if b - a > 1:
                m = (a + b + 1) // 2
                order.append(m)
                nxt += [(a, m), (m, b)]
        gaps = nxt
    return [steps[i] for i in order]


class Pack:
    """Пакет жанра. Вход: папка с pack.txt. Выход: objects[категория][id], events, letters, questions."""

    def __init__(self, folder):
        self.folder = Path(folder)
        sections = self._read(self.folder / 'pack.txt')
        self.conf = next(f for c, _, f in sections if c == 'пакет')
        for name in self.conf.get('файлы', '').split():
            sections += (self._read_json if name.endswith('.json') else self._read)(self.folder / name)
        ear = self.conf.get('слух')                      # словарь ошибок для низкого Стиля: пары «слово=как слышится» (style.py)
        self.sounds = dict(p.split('=') for p in (self.folder / ear).read_text(encoding='utf-8').split()) if ear else {}
        self.letters, self.questions, self.events, self.objects = {}, {}, {}, {}
        special = {'буква': self.letters, 'вопрос': self.questions, 'событие': self.events, 'пакет': {}, 'объём': {}}
        for cat, ident, fields in sections:
            table = special[cat] if cat in special else self.objects.setdefault(cat, {})
            if ident in table:
                raise ValueError(f'дважды описан [{cat} {ident}]')
            table[ident] = fields
        self.volumes = sorted(special['объём'].items(), key=lambda v: int(v[1]['от'])) or [('', {'от': '0'})]
        self.first, self.last = self.conf['первый'], self.conf['последний']
        for table in self.objects.values():              # «основа: категория id» — общие поля нескольких объектов
            for ident, o in table.items():
                if 'основа' in o:
                    c, base = o['основа'].split()
                    table[ident] = {**self.objects[c][base], **o}
        for rule in filter(None, self.conf.get('общие_поля', '').split(',')):   # «A поле B»: объект A берёт недостающие поля у B[A.поле]
            a, key, b = rule.split()                     # поле «id» = объект B с тем же id, что у A
            for ident, o in self.objects[a].items():
                extra = self.objects[b].get(ident if key == 'id' else o.get(key), {})
                bans = ' '.join(filter(None, (extra.get('кроме'), o.get('кроме'))))   # запреты складываются
                self.objects[a][ident] = {**extra, **o, **({'кроме': bans} if bans else {})}
        self.spent = 0                                   # сколько проб перебора сделано за всё время, см. EFFORT и PATIENCE
        self.pools = {}                                  # события, отобранные под объём и навыки, см. available()
        # сцепка: какие факты опорой не считаются и какие освобождают от неё, см. support(); здесь множествами, для ready()
        self.outside, self.dull, self.dull_cats = (set(self.conf.get(k, '').split()) for k in ('извне', 'не_опора', 'не_опора_категории'))
        self.templates = [x for ident, f in self.events.items() for x in self._expand(ident, f)]

    def skill(self, name, skills=None):
        """Уровень навыка автора: из skills или по умолчанию из «навыки: имя уровень …» в [пакет]."""
        words = self.conf.get('навыки', '').split()
        return (skills or {}).get(name, int(dict(zip(words[::2], words[1::2])).get(name, 100)))

    def volume(self, skill=100):
        """Навык Сюжет 0..100 -> (id объёма, список ячеек книги). Границы и ячейки лежат в секциях [объём] пакета."""
        ident, conf = [v for v in self.volumes if int(v[1]['от']) <= skill][-1]
        return ident, [int(n) for n in conf['шаги'].split()] if 'шаги' in conf else list(range(1, STEPS + 1))

    @staticmethod
    def _read(path):
        """Файл -> [(категория, id, поля)]. Формат: [категория id], дальше «ключ: значение»."""
        out = []
        for n, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
            line = line.strip()
            if not line or line[0] == '#':
                continue
            if line[0] == '[':
                cat, ident = line.strip('[]').split()
                out.append((cat, ident, {}))
            else:
                key, sep, val = line.partition(':')
                if not sep or key in out[-1][2]:
                    raise ValueError(f'{path.name}:{n}: плохая строка «{line}»')
                out[-1][2][key] = val.strip()
        return out

    def _read_json(self, path):
        """Файл объектов прежнего формата (v3.1–v4.2: {"items": [...]}) -> те же секции, что у _read().
        names {n,g,d,a,i,p} -> имя, gender m|f|n -> род, props со значением true -> «свойства» одним списком,
        props с числом или строкой -> отдельные поля, прочие строки и числа -> поля под своими именами.
        Какая категория у типа, говорит «типы_json» в [пакет], например «it=<категория>»; остальные типы пропускаем."""
        kinds, out = dict(k.split('=') for k in self.conf.get('типы_json', '').split()), []
        for o in json.loads(path.read_text(encoding='utf-8'))['items']:
            cat = kinds.get(o.get('type') or o['id'].partition('_')[0])
            if not cat:
                continue
            props = o.get('props', {})
            f = {k: str(v) for k, v in [*o.items(), *props.items()] if isinstance(v, (str, int, float)) and not isinstance(v, bool)}
            f['имя'] = '|'.join(o['names'][c] for c in 'ngdaip')
            f.setdefault('полное', f['имя'])
            f['род'] = GENDERS['mfn'.index(o.get('gender', 'm'))]
            f['свойства'] = ' '.join(k if v is True else f'{k}={v}' for k, v in props.items() if v is True or type(v) is int)
            out.append((cat, o['id'], f))
        return out

    def _expand(self, ident, f):
        """Событие-шаблон -> экземпляры на каждый подходящий набор объектов («каждый: категория Буква»)."""
        pairs = [p.split() for p in f.get('каждый', '').split(',') if p.strip()]
        for combo in itertools.product(*(self.objects[c] for c, _ in pairs)):
            bind = {letter: obj for (_, letter), obj in zip(pairs, combo)}
            if any(bind.get(k) == v for k, v in (x.split('=') for x in f.get('кроме', '').split())):
                continue
            if 'где' in f:                              # «A в B.поле»: id из A перечислен в поле объекта B
                a, _, ref = f['где'].split()
                b, field = ref.split('.', 1)             # буквы B ещё нет в событии -> проверит available()
                if b in bind and bind[a] not in (self.field(b, field, bind) or '').split():
                    continue
            asks = [self._ask(a, bind) for a in f.get('просит', '').split()]
            if any(not v & set(self.field(l, k, bind).split() if self.field(l, k, bind) else ()) for l, k, v in asks if l in bind):
                continue                                 # буква из «каждый» тоже может просить поле
            need, give, take, ban = (self._facts(f.get(k, ''), bind) for k in ('надо', 'даёт', 'снимает', 'нельзя'))
            lazy = [w for w in f.get('даёт', '').split() if w[0] == '<' and w[1] not in bind]
            for (cat, _), obj in zip(pairs, combo):     # ограничения самих объектов
                ban |= set(self.objects[cat][obj].get('кроме', '').split())
                if cat != self.conf.get('слой', '').partition(' ')[0]:    # условие слоя относится ко всей книге, см. wanted в assemble()
                    need |= set(self.objects[cat][obj].get('только', '').split())
            cats = {}
            for fact in need | give:
                c, _, v = fact.partition(':')
                if c in self.objects:
                    cats[c] = v
            for step in map(int, f['шаги'].split()):
                yield dict(id=ident, step=step, need=need, give=give, take=take, ban=ban,
                           bind=bind, cats=cats, text=f['текст'], raw=f, volumes=f.get('объём', '').split(), kind=f.get('вид') and 'вид:' + f['вид'],
                           late=f.get('где'), lazy=lazy,
                           origin=self._facts(f.get('откуда', ''), bind),
                           asks=[a for a in asks if a[0] not in bind],
                           idle=set(self.conf.get('служебные', '').split()),
                           dear=float(f.get('штраф', 0)))

    @staticmethod
    def _ask(line, bind):
        """«Ж.поле=а|б» -> (буква, поле, {а, б}). Событие просит, чтобы в поле объекта было хоть одно из значений,
        и не называет его id; значение может быть буквой из «каждый»."""
        left, _, value = line.partition('=')
        letter, _, field = left.partition('.')
        return letter, field, {bind.get(v, v) for v in value.split('|')}

    def suits(self, letter, ident, asks, facts=frozenset(), texts=()):
        """Годится ли объект на роль буквы: есть всё, что просят события, нет запрета («кроме») и есть нужные фразы."""
        o = self.objects[self.letters[letter]['категория']][ident]
        return (all(v & set(o.get(f, '').split()) for l, f, v in asks if l == letter) and not facts & set(o.get('кроме', '').split())
                and set(o.get('только', '').split()) <= facts
                and all(p in o for t in texts for l, p in re.findall(r'<(\w)\.([^>|?]+)[^>]*>', t) if l == letter))

    def _facts(self, line, bind):
        out = set()
        for w in line.split():
            if w[0] == '<':
                letter, field = w.strip('<>').split('.', 1)
                if letter not in bind:                   # объект ещё не выбран -> факт добавит grant()
                    continue
                out |= set((self.field(letter, field, bind) or '').split())
            else:
                a, sep, b = w.partition(':')
                out.add(a + sep + bind.get(b, b))
        return out

    def phrase(self, ref, ids, form=''):
        """Содержимое ссылки <…> -> фраза-шаблон или None. Зовут available() (есть ли у объекта фраза) и render().
        «Г.поле» = поле объекта; «…|1» = только первая фраза; «…|Б.список» = вариант «поле.<слово>» под слово из списка объекта Б,
        иначе общий; «своё?запасное» = нет первого -> берём второе (ссылка на поле или просто готовый текст).
        form = подача («кратко», «сжато»…): сначала ищем «<form>.<поле>» у всех частей ссылки, и только потом обычные поля.
        Поэтому общая короткая фраза побеждает собственную обычную."""
        if form and (got := self._phrase(ref, ids, form + '.')) is not None:
            return got
        return self._phrase(ref, ids, '')

    def _phrase(self, ref, ids, prefix):
        """Один проход phrase(): поля только с этим началом имени («» = обычные; готовый текст после «?» годится лишь в обычном проходе)."""
        for part in ref.split('?'):
            m = re.match(r'(\w)\.([^|]+)\|?(.*)$', part)
            if not m or m[1] not in self.letters:
                if prefix:
                    continue
                return part
            letter, path, how = m.groups()
            if letter not in ids:
                continue
            if how[1:2] == '.' and how[0] in ids:
                words = (self.field(how[0], how[2:], ids) or '').split()
                path = next((f'{path}.{w}' for w in words if self.field(letter, f'{prefix}{path}.{w}', ids)), path)
            got = self.field(letter, prefix + path, ids)
            if got is not None:
                return re.split(r'(?<=[.!?])\s', got)[0] if how == '1' else got
        return None

    def unfold(self, text, ids, form=''):
        """Текст события со всеми вложенными фразами, но ещё с ячейками {X}: фраза объекта сама может ссылаться на фразу.
        Вход: текст, {буква: id} и подача (form_of()): без неё проверялись бы не те фразы, что пойдут в печать. -> строка или None, если какой-то фразы у выбранных объектов нет. Зовёт available(): без этой проверки
        книга собиралась бы, а падала уже в render()."""
        for _ in range(4):                               # глубина та же, что в render()
            refs = [r for r in re.findall(REF, text) if r[0] in ids]
            if not refs:
                break
            parts = {r: self.phrase(r, ids, form) for r in refs}
            if None in parts.values():
                return None
            text = re.sub(REF, lambda m: parts.get(m[1], m[0]), text)
        return text

    def beside(self, x, words):
        """Кто рядом в момент события. «рядом: факт_события категория факт…» в [пакет]: событие с этим фактом, чей текст (words) называет объект категории,
        нельзя брать после перечисленных фактов: объект в книге есть, но сейчас он в другом месте. -> событие с добавленными запретами. Зовёт available()."""
        for rule in filter(None, self.conf.get('рядом', '').split(',')):
            fact, cat, *apart = rule.split()
            if fact in x['give'] and any(self.letters.get(l, {}).get('категория') == cat for l in re.findall(r'\{(\w)[^}]*\}', words)):
                x = {**x, 'ban': x['ban'] | set(apart)}
        return x

    def grant(self, x, ids):
        """Факты «даёт: <Б.поле>», которые зависят от объекта, выбранного после разворота события (персонаж, подобранный предмет).
        ids = {буква: id}. Зовут available() и cast_items(). -> экземпляр события с этими фактами."""
        got = self._facts(' '.join(w for w in x['lazy'] if w[1] in ids), ids)
        return {**x, 'give': x['give'] | got} if got else x

    def reveal(self, cat, ident):
        """Подпись сразу после выбора: «кто, какой». Поле с названием варианта задаёт пакет («вариант» в [пакет])."""
        extra = self.objects[cat][ident].get(self.conf.get('вариант'))
        return self.label(cat, ident) + (f', {extra}' if extra else '')

    def field(self, letter, path, ids):
        """Поле объекта, на который сейчас указывает буква. Части пути, равные буквам, заменяются на id.
        «поверх: Б» у буквы = сначала ищем поле у объекта буквы Б (слой), и только потом у самого объекта."""
        parts = [ids.get(p, p) for p in path.split('.')]
        top = self.letters[letter].get('поверх')
        if top in ids and (got := self.field(top, path, ids)) is not None:
            return got
        return self.objects[self.letters[letter]['категория']][ids[letter]].get('.'.join(parts))

    def clash(self, hero, facts):
        """Штраф за объекты, чей «тон» главный объект книги (hero, id из первого вопроса) «избегает». facts = «категория:id»."""
        shun = self.objects[self.first].get(hero, {}).get('избегает')
        tones = [self.objects[c].get(i, {}).get('тон') for c, _, i in (f.partition(':') for f in facts) if c in self.objects]
        return float(self.conf.get('штраф_за_тон', 0)) if shun and shun in tones else 0

    def chance(self, o, spark):
        """Вес выпадения объекта по его «редкость» (1..5) при навыке Креативность spark 0..100.
        В [пакет] два ряда весов: «редкость_0» для навыка 0 и «редкость_100» для 100, между ними по прямой. Нет рядов — 1.
        Поле «вес» у объекта умножает вес редкости при любом навыке: 3 = втрое охотнее, 0.5 = вдвое реже."""
        if 'редкость_0' not in self.conf:
            return 1.0
        low, high = (float(self.conf[k].split()[int(o.get('редкость', 1)) - 1]) for k in ('редкость_0', 'редкость_100'))
        return (low + (high - low) * spark / 100) * float(o.get('вес', 1))

    def whim(self, cat, ident, spark, roll):
        """Жребий roll 0..1 с учётом редкости для категорий из «по_редкости»: чем реже объект при этой Креативности, тем больше (хуже) число, до 9.
        Прочие категории -> 0. Зовут luck() в assemble() и Shelf.options()."""
        if cat not in self.conf.get('по_редкости', '').split():
            return 0
        return min(9, -math.log(1 - roll) * 20 / max(self.chance(self.objects[cat].get(ident, {}), spark), 1))

    def layer(self, chosen, spark, rnd, uses, volume):
        """Слой главного объекта: то, что ядро подбирает само сразу после выбора («слой: категория поле_владельца» в [пакет]).
        -> [выбор с добавленным слоем], в порядке, в каком пробовать. uses = {id: сколько раз уже был}: сначала те,
        что были реже; внутри круга решают редкость и жребий; с нулевым весом — в самом конце."""
        cat, owner = self.conf.get('слой', ' ').split(' ')
        if not cat or cat in chosen or self.first not in chosen:
            return [chosen]
        rank = []
        for ident, o in self.objects[cat].items():
            if chosen[self.first] in o[owner].split() and volume in o.get('объём', volume).split() + [''] * (not volume):
                w = self.chance(o, spark)
                rank.append((w <= 0, uses.get(ident, 0), rnd.expovariate(w or 1), ident))
        return [{**chosen, cat: r[-1]} for r in sorted(rank)] or [chosen]

    def settle(self, chosen):
        """Игрок выбрал слой сам (вопрос про категорию из «слой»): объект слоя принадлежит, может быть, другому варианту того же
        первого объекта (той же «основы»). Меняем первый на владельца. {категория: id} -> такой же словарь, порядок сохранён.
        Зовут Shelf.options(), next_question() и write()."""
        cat, owner = self.conf.get('слой', ' ').split(' ')
        if cat not in chosen or self.first not in chosen:
            return dict(chosen)
        owners, heroes = self.objects[cat][chosen[cat]][owner].split(), self.objects[self.first]
        if chosen[self.first] in owners:
            return dict(chosen)
        base = heroes[chosen[self.first]].get('основа')
        same = [h for h in owners if base and h in heroes and heroes[h].get('основа') == base]
        return {**chosen, self.first: same[0]} if same else None    # None = этот объект слоя первому не принадлежит

    def then(self, cat):
        """О чём можно спросить после вопроса cat: его «дальше» без того, что во фразе-синопсисе («фраза» в [пакет]) стоит раньше.
        Пакет без «фраза» порядка не задаёт, тогда годятся все его переходы. Так игрок рассказывает историю подряд: кто, какой он, что случилось, кто против, что в пути, где всё решится, чем кончится.
        -> список категорий. Зовут Shelf.next_question() и check.py."""
        order = self.conf.get('фраза', '').split()
        place = lambda c: order.index(c) if c in order else len(order)
        return [n for n in self.questions[cat].get('дальше', '').split() if n in self.questions and (not order or place(n) > place(cat))]

    def label(self, cat, ident):
        """Как объект называется в вопросе игроку. Выпавший вариант (характер) показывает reveal()."""
        o = self.objects[cat][ident]
        return o.get('ярлык') or o.get('полное', o.get('имя', ident)).split('|')[0]


def trait(pack, key, ids):
    """Что от книги попадает в «не_повторять». key = «категория» (сам объект) или «категория.поле» (значение его поля: так
    отдыхает не только сам объект, но и всё, что в этом поле с ним совпадает). ids = {категория: id}. -> слово или None, если ещё неизвестно.
    Зовут Shelf.seen() (прошлые книги) и assemble() (та, что собирается)."""
    cat, _, field = key.partition('.')
    ident = ids.get(cat)
    return pack.objects[cat].get(ident, {}).get(field) if field and ident else ident


def tag(x):
    """Метка одного экземпляра события и его объектов: по ней Shelf.write() просит не брать ту же карточку снова, см. score()."""
    return '=' + ' '.join([x['id'], *map(str, x['bind'].values())])


def allowed(pack, fields, skills):
    """Поле «навык: имя от-до» у события или объекта: бывает только при таком уровне навыка автора.
    skills = {имя: 0..100}; чего в нём нет, берётся из «навыки» в [пакет]. Какие это навыки, знает только пакет."""
    if 'навык' not in fields:
        return True
    name, _, span = fields['навык'].partition(' ')
    low, high = map(int, span.split('-'))
    return low <= pack.skill(name, skills) <= high


def eager(pack, raw, skills):
    """Поле события «охотно: имя от-до число»: при таком уровне навыка автора событие берут охотнее на столько (вычитается из «штраф»).
    В отличие от «навык» это не запрет: если без события книга не сходится или у объекта своя особая фраза, пройдёт и другое.
    -> число (0, если поля нет или уровень не тот). Зовёт available()."""
    span, _, much = raw.get('охотно', '').rpartition(' ')
    return float(much) if span and allowed(pack, {'навык': span}, skills) else 0


def available(pack, fixed, plot=100, skills=None):
    """Кандидаты на каждую ячейку при уже выбранных объектах fixed={категория: id} и навыке Сюжет plot.
    Поле события «объём» = в книгах какого объёма оно бывает (нет поля = в любых).
    Отбрасывает то, что спорит с выбором, и то, для чего у объекта нет нужной фразы."""
    by_cat = {v['категория']: k for k, v in pack.letters.items() if 'категория' in v}
    ids0 = {by_cat[c]: v for c, v in fixed.items()}
    volume, steps = pack.volume(plot)
    dom = {s: [] for s in steps}
    key = volume, *sorted((skills or {}).items())        # что подходит объёму и навыкам, от выбора игрока не зависит: считаем один раз на пакет
    if key not in pack.pools:
        pack.pools[key] = [x for x in pack.templates if x['step'] in dom and (not x['volumes'] or volume in x['volumes']) and allowed(pack, x['raw'], skills)
                           and all(allowed(pack, pack.objects[c].get(v, {}), skills) for c, v in x['cats'].items())]
    for x in pack.pools[key]:
        if not x['asks'] and any(fixed.get(c, v) != v for c, v in x['cats'].items()):
            continue
        for l in {a[0] for a in x['asks']}:              # подбираемый объект уже выбрал игрок: ставим его id сразу
            if l in ids0:
                o = pack.objects[pack.letters[l]['категория']][ids0[l]]
                only, never = set(o.get(f'только.{volume}', o.get('только', '')).split()), set(o.get('кроме', '').split())
                x = settle(x, pack.letters[l]['категория'], l, ids0[l]) if pack.suits(l, ids0[l], x['asks'], x['give'] | x['need'] | only, [x['text']]) else None
                x = x and {**x, 'need': x['need'] | only, 'ban': x['ban'] | never}
                break
        if x is None:
            continue
        if any(fixed.get(c, v) != v for c, v in x['cats'].items()):
            continue
        ids = {**ids0, **x['bind']}
        x = pack.grant(x, ids)
        if x['late']:                                    # «где: A в B.поле», где B — уже выбранный объект
            a, _, ref = x['late'].split()
            b, path = ref.split('.', 1)
            if b in ids0 and ids[a] not in (pack.field(b, path, ids) or '').split():
                continue
        got = [pack.phrase(r, ids) for r in re.findall(REF, x['text']) if r[0] in ids]    # буквы ещё нет -> проверять рано
        words = None if None in got else pack.unfold(x['text'], ids, form_of(pack, fixed))
        if words is not None:
            asked_for = {l for l, _, _ in x['asks']}     # эти объекты подберёт cast_items()
            roles = {pack.letters[l].get('категория') for l in re.findall(r'\{(\w)[^}]*\}', words) if l in pack.letters and l not in ids and l not in asked_for}
            x = pack.beside({**x, 'roles': roles - {None}}, words)
            full = ' '.join([x['text']] + got)
            opens = re.sub(ACTOR, '', re.sub(REF, lambda m: pack.phrase(m[1], ids) or '' if m[1][0] in ids else '', x['text'])).strip().lower()
            dom[x['step']].append(ready(pack, {**x, 'dear': x['dear'] - eager(pack, x['raw'], skills), 'opens': opens, 'marks': int(MARK in full), 'actors': set(re.findall(ACTOR, full))}))
    return dom


def ready(pack, x):
    """Готовит карточку к перебору: то, что propagate() спрашивал бы у неё десятки тысяч раз, считаем один раз и кладём рядом.
    Вход: экземпляр события, у которого «need» и «give» до конца сборки уже не меняются. Выход: он же с полями
    new = факты, которых без него не было; once = те из них, что второй раз давать нельзя; debts, guns = долги и ружья; asked = {вопрос: нужный ответ};
    free, hold = на что карточка опирается в сцепке (см. support(), смысл тот же). Зовёт available()."""
    new = x['give'] - x['need']
    # баланс сил: карточка с фактом «<мера>:N» не уживается с объектами, у которых поле «сила» больше N («мера: категория факт» в [пакет], сила по умолчанию 1)
    cat, _, measure = pack.conf.get('мера', '').partition(' ')
    for top in [int(g.partition(':')[2]) for g in x['give'] if measure and g.startswith(measure + ':')]:
        x = {**x, 'ban': x['ban'] | {f'{cat}:{i}' for i, o in pack.objects[cat].items() if int(o.get('сила', 1)) > top}}
    return {**x, 'brings': set(x['cats']) | {pack.letters[l]['категория'] for l, _, _ in x['asks']}, 'new': new, 'once': {f for f in new if not f.startswith((ASK, ANSWER))},
            'debts': {f for f in x['give'] if f.startswith(DEBT)}, 'guns': {f for f in x['give'] if f.startswith(GUN)},
            'asked': {f: ANSWER + f[len(ASK):] for f in x['give'] if f.startswith(ASK)},
            'free': bool(pack.outside & x['give']), 'hold': {f for f in x['need'] if f not in pack.dull and f.partition(':')[0] not in pack.dull_cats}}


def settle(x, cat, letter, ident):
    """Ставит в экземпляр события id на роль буквы, которую подбирают по свойствам («категория:Ж» -> «категория:<id>»)."""
    swap = lambda facts: {f'{cat}:{ident}' if f == f'{cat}:{letter}' else f for f in facts}
    return {**x, 'need': swap(x['need']), 'give': swap(x['give']), 'cats': {**x['cats'], cat: ident} if cat in x['cats'] else x['cats']}


def cast_items(pack, cards, price):
    """Последний шаг сборки: каждой букве, у которой события просили свойства («просит»), подбирает объект по id.
    Просьбы всех карточек складываются, поэтому объект, введённый раньше, подходит и там, где его пускают в ход.
    price(категория, id) = насколько нежелателен объект. -> карточки или None, если подходящего объекта нет."""
    asks = [a for x in cards for a in x['asks']]
    facts, texts = set().union(*(x['give'] for x in cards)), [x['text'] for x in cards]
    for letter in sorted({a[0] for a in asks}):
        cat = pack.letters[letter]['категория']
        if not any(x['cats'].get(cat) == letter for x in cards):
            continue                                     # объект выбрал игрок, он уже стоит
        good = [i for i in pack.objects[cat] if pack.suits(letter, i, asks, facts, texts)]
        if not good:
            return None
        best = min(good, key=lambda i: price(cat, i))
        # «до» = карточка, какой она была до подбора: по ней Shelf.swap() подставляет другой объект
        cards = [{**pack.grant(settle(x, cat, letter, best), {**x['bind'], letter: best}), 'до': x.get('до', x)} for x in cards]
    return cards


def recast(pack, cards, only=None):
    """Чем можно заменить объект, который подобрало ядро (cast_items()), не меняя ни одной карточки. only = id: поставить именно его.
    Вход: карточки готовой книги. Выход: {id: карточки той же книги с этим объектом}; пусто, если в книге такого объекта нет или его выбрал игрок.
    Каждая замена проверена так же, как сама книга: replay(). Зовут Shelf.others() и Shelf.swap()."""
    was = [x.get('до', x) for x in cards]
    asks, out = [a for x in was for a in x['asks']], {}
    facts, texts = set().union(*(x['give'] for x in was)), [x['text'] for x in was]
    for letter in sorted({a[0] for a in asks})[:1]:      # такой объект в книге один
        cat = pack.letters[letter]['категория']
        if not any(x['cats'].get(cat) == letter for x in was):
            continue
        for ident in [only] if only else pack.objects[cat]:
            if pack.suits(letter, ident, asks, facts, texts):
                new = cast_items(pack, was, lambda c, i, want=ident: i != want)
                if new and not replay(new, []):
                    out[ident] = new
    return out


def unanswered(gives):
    """Вопросы читателя, на которые в книге нет ответа. gives = факты книги (или всё, что ещё может в неё попасть).
    Отличие от долга и ружья: порядок не важен, ответ может стоять и до вопроса. Зовёт replay(), propagate() считает то же по полю asked."""
    return {f for f in gives if f.startswith(ASK) and ANSWER + f[len(ASK):] not in gives}


def propagate(dom, wanted, limit, crowd, window=0):
    """Сужает списки кандидатов, пока есть что сужать. wanted = факты, которые обязаны появиться в книге,
    limit = сколько карточек с меткой MARK можно на книгу, crowd = сколько лиц @имя.
    window > 0 = сцепка: карточка обязана найти опору в фактах window прошлых ячеек, см. support(). Готовые ответы на частые вопросы
    лежат в самой карточке (ready()): на это уходит почти всё время вопросов игроку и сборки книги.
    Возвращает False, если какую-то ячейку уже нечем заполнить (тогда build откатывается)."""
    settled = {}                                         # fixed прошлого круга: с ним кандидаты уже сверены
    while True:
        size = sum(map(len, dom.values()))
        fixed = {}
        for s, xs in dom.items():
            if len(xs) == 1:
                for c, v in xs[0]['cats'].items():
                    if fixed.setdefault(c, v) != v:
                        return False
        # самый скупой расклад: в каждой ячейке берём кандидата без метки, если он есть
        least = {s: min((x['marks'] for x in xs), default=0) for s, xs in dom.items()}
        spare = limit - sum(least.values())
        if spare < 0:
            return False
        for s in dom:
            dom[s] = [x for x in dom[s] if x['marks'] - least[s] <= spare]
        # персонажи, которые уже точно есть в книге: общие для всех кандидатов какой-нибудь ячейки
        cast = set().union(*(set.intersection(*(x['actors'] for x in xs)) for xs in dom.values() if xs))
        if len(cast) > crowd:
            return False
        for s in dom:
            dom[s] = [x for x in dom[s] if len(cast | x['actors']) <= crowd]
        given = set().union(*(x['give'] for xs in dom.values() for x in xs))
        for s in dom:                                    # вопрос, на который уже никто не ответит, открывать нельзя
            dom[s] = [x for x in dom[s] if not x['asked'] or given.issuperset(x['asked'].values())]
        facts = {f'{c}:{v}' for c, v in fixed.items()}
        for c, v in fixed.items():                       # объект категории c уже решён -> карточки с другим объектом лишние
            if settled.get(c) != v:
                for s in dom:
                    dom[s] = [x for x in dom[s] if x['cats'].get(c, v) == v]
        settled = fixed
        taken = set().union(*(x['take'] for xs in dom.values() for x in xs))
        possible, present = set(), set()                 # present = объекты каких категорий к шагу s уже могли появиться
        for s in sorted(dom):                            # вперёд: что вообще может быть готово к шагу s
            dom[s] = [x for x in dom[s] if x['need'] <= possible and x['ban'].isdisjoint(facts)]
            present.update(*(x['brings'] for x in dom[s]))
            dom[s] = [x for x in dom[s] if x['roles'] <= present]    # текст называет того, кого в книге нет
            possible.update(*(x['give'] for x in dom[s]))
            if len(dom[s]) == 1:                         # ячейка решена, её факты никто не снимет -> дальше они точно есть
                facts |= dom[s][0]['give'] - taken
        for s, xs in dom.items():                        # решённая ячейка уже дала свои факты: второй раз их давать нельзя (см. replay)
            if len(xs) == 1:
                fresh = xs[0]['once']
                for t in dom:
                    if t != s:
                        dom[t] = [y for y in dom[t] if fresh.isdisjoint(y['new'])]
        row = sorted(dom)
        for i, s in enumerate(row[1:] if window else [], 1):
            before = set().union(*(x['give'] for p in row[max(0, i - window):i] for x in dom[p]))
            dom[s] = [x for x in dom[s] if x['free'] or not x['hold'].isdisjoint(before)]
        later_need, later_take = set(), set()
        for s in sorted(dom, reverse=True):              # назад: долгам и ружьям нужен тот, кто их закроет
            dom[s] = [x for x in dom[s] if x['debts'] <= later_take and x['guns'] <= later_need]
            later_need.update(*(x['need'] for x in dom[s]))
            later_take.update(*(x['take'] for x in dom[s]))
        demands = [(f, STEPS + 1, 'give', -1) for f in wanted]
        for s, xs in dom.items():
            if not xs:
                return False
            if len(xs) == 1:
                demands += [(f, s, 'give', -1) for f in xs[0]['need']]
                demands += [(f, s, 'take', 1) for f in xs[0]['debts']]
                demands += [(f, s, 'need', 1) for f in xs[0]['guns']]
                demands += [(f, -1, 'give', 1) for f in xs[0]['asked'].values()]
        has = {}                                         # (поле, ячейка) -> все факты её кандидатов; после сужения ячейки считаем заново
        for fact, at, key, side in demands:              # требование может закрыть только одна ячейка -> сузить его
            spots = []
            for s in dom:
                if (s - at) * side > 0:
                    if (key, s) not in has:
                        has[key, s] = set().union(*(x[key] for x in dom[s]))
                    if fact in has[key, s]:
                        spots.append(s)
            if not spots:
                return False
            if len(spots) == 1:
                s = spots[0]
                less = [x for x in dom[s] if fact in x[key]]
                if len(less) < len(dom[s]):
                    dom[s] = less
                    for k in ('give', 'take', 'need'):
                        has.pop((k, s), None)
        if sum(map(len, dom.values())) == size:
            return True


def squeezed(dom, wanted):
    """Ранний отсев для fill(). Если несколько обязательных фактов могут появиться только в одной и той же паре соседних ячеек, в ней должны найтись
    две карточки, которые дают их все и не мешают одна другой. Нет такой пары -> книги нет, и перебирать остальные ячейки незачем
    (без этой проверки перебор натыкался на это в самом конце, тысячи раз подряд).
    Проверяем только то, без чего книга точно невозможна, поэтому рабочий план сюда не попадает; всё остальное решают propagate() и replay().
    Вход: {шаг: кандидаты} после propagate() и обязательные факты. -> True, если собрать уже нельзя."""
    pairs, row = {}, sorted(dom)
    for fact in wanted:
        slots = [s for s in row if any(fact in x['give'] for x in dom[s])]
        if len(slots) == 2 and row.index(slots[1]) == row.index(slots[0]) + 1:
            pairs.setdefault(tuple(slots), set()).add(fact)
    for (a, b), both in pairs.items():
        if len(both) < 2:
            continue
        before = {f for s in row if s < a for x in dom[s] for f in x['give']}
        later = {f for s in row if s > b for x in dom[s] for f in x['take']}
        if not any(both <= x['give'] | y['give'] and y['need'] - x['give'] <= before and not y['ban'] & x['give'] and x['debts'] <= y['take'] | later
                   for x in dom[a] for y in dom[b]):     # y перебираем все: обязательные факты может дать одна x, а долг за ней закроет y
            return True
    return False


def support(pack, x, before):
    """Сцепка «поэтому / но»: на какие факты прошлых карточек опирается карточка x. before = факты, которые дали соседние карточки
    перед ней (одна-две). Не считаются факты из «не_опора» и категории из «не_опора_категории» в [пакет]: они есть почти всегда
    и причины не называют. Карточка с фактом «извне» опоры не просит. -> множество фактов, пустое = подходит только «а потом».
    Зовёт loose(); propagate() проверяет то же самое по готовым полям карточки (ready())."""
    return pack.outside & x['give'] or {f for f in x['need'] & before if f not in pack.dull and f.partition(':')[0] not in pack.dull_cats}


def loose(pack, cards, window=2):
    """Карточки готовой книги без опоры на window предыдущих (первая не в счёт). Зовёт check.py."""
    return [x for i, x in enumerate(cards) if i and not support(pack, x, set().union(*(y['give'] for y in cards[max(0, i - window):i])))]


def echo(pack, cards):
    """Одинаковая связка рассказчика в начале двух карточек подряд («связки» в [пакет]). -> True, если такая пара есть."""
    ties = [t.replace('|', ' ') for t in pack.conf.get('связки', '').split()]
    first = [next((t for t in ties if x['opens'].startswith(t + ' ')), None) for x in cards]
    return any(a and a == b for a, b in zip(first, first[1:]))


def replay(cards, wanted):
    """Строгая проверка готовой книги по порядку чтения. -> список ошибок (пусто = всё сошлось)."""
    have, seen, named, errors = set(), set(), set(), []
    for i, x in enumerate(cards):
        if not x['need'] <= have:
            errors.append(f"{i + 1} {x['id']}: нет {x['need'] - have}")
        if x['ban'] & have:
            errors.append(f"{i + 1} {x['id']}: нельзя {x['ban'] & have}")
        named |= x.get('brings', set())
        if not x.get('roles', set()) <= named:
            errors.append(f"{i + 1} {x['id']}: в тексте тот, кого в книге нет: {x['roles'] - named}")
        twice = {f for f in (x['give'] - x['need']) & seen if not f.startswith((ASK, ANSWER))}
        if twice:
            errors.append(f"{i + 1} {x['id']}: повторно {twice}")
        closes = any(ASK + f[len(ANSWER):] in y['give'] for f in x['give'] if f.startswith(ANSWER) for y in cards)
        if 0 < i < len(cards) - 1 and not closes and not any((x['give'] - x['idle']) & (y['need'] | y['take']) for y in cards[i + 1:]):
            errors.append(f"{i + 1} {x['id']}: карточка ни на что не влияет")
        for f in x['give']:
            if f.startswith(GUN) and not any(f in y['need'] for y in cards[i + 1:]):
                errors.append(f'не выстрелило {f}')
        have = (have - x['take']) | x['give']
        seen |= x['give']
    errors += [f'не закрыто {f}' for f in have if f.startswith(DEBT)]
    errors += [f'нет ответа на {f}' for f in unanswered(seen)]
    errors += [f'выбор пропал: {f}' for f in wanted if f not in seen]
    return errors


def build(pack, chosen, seed=0, wear=None, plot=100, spark=50, uses=None, seen=(), skills=None, rounds=None):
    """Собирает книгу. chosen = выбор игрока {категория: id}; wear = износ {событие или факт: штраф} с полки,
    plot = навык Сюжет: сколько ячеек в книге; spark = Креативность: редкость слоя (Pack.layer); uses = как часто слой уже был;
    seen = сочетания («не_повторять» в [пакет]), которые брать нельзя.
    skills = остальные навыки автора {имя: уровень} (allowed()). rounds = сколько заходов из TRIES дать перебору (None = все), см. Shelf.fits().
    -> список экземпляров событий или None, если с таким выбором история не сходится."""
    rnd = random.Random(seed)
    for full in pack.layer(chosen, spark, rnd, uses or {}, pack.volume(plot)[0]):
        cards = assemble(pack, full, rnd, wear or {}, plot, seen, spark, skills, rounds)
        if cards:
            return cards
    return None


def assemble(pack, chosen, rnd, wear, plot, seen, spark=50, skills=None, rounds=None):
    """Одна сборка при уже подобранном слое: перебор с откатом (см. build)."""
    wanted = [f'{c}:{v}' for c, v in chosen.items()]
    dom = available(pack, chosen, plot, skills)
    unique = [[c for c in g.split() if not c.isdigit()] for g in pack.conf.get('не_повторять', '').split(',')]
    cat = pack.conf.get('слой', '').partition(' ')[0]
    if cat in chosen:                                    # условия слоя действуют на всю книгу
        o = pack.objects[cat][chosen[cat]]
        never = set(o.get('кроме', '').split())
        wanted += o.get(f'только.{pack.volume(plot)[0]}', o.get('только', '')).split()    # «только.<объём>» = в короткой книге просим меньше
        dom = {s: [x for x in xs if not never & ({f'{c}:{v}' for c, v in x['cats'].items()} | x['give'])] for s, xs in dom.items()}
    bad = {k for k, v in wear.items() if v == BAN}       # запрещённые объекты: «категория:id» нет ни в одной карточке ни одной попытки
    if bad:
        dom = {s: [x for x in xs if not bad & ({f'{c}:{v}' for c, v in x['cats'].items()} | x['give'] | x['need'])] for s, xs in dom.items()}
        wear = {k: v for k, v in wear.items() if v != BAN}
    # «не_вместе: факт а б» у слоя: первый факт не уживается ни с одним из остальных (фраза держится на том, чего у этих нет)
    apart = pack.objects[cat][chosen[cat]].get('не_вместе', '').split() if cat in chosen else []
    window = int(pack.objects[cat][chosen[cat]].get('сцепка', 0)) if cat in chosen else 0    # слой просит, чтобы карточки вытекали одна из другой
    plans = [dom]
    for rule in filter(None, pack.conf.get('доля', '').split(',')):
        cat, share = rule.split()                        # «категория 0.5»: в остальных книгах событий с ней нет
        if cat not in chosen and rnd.random() >= float(share):
            less = {s: [x for x in xs if cat not in x['cats']] for s, xs in dom.items()}
            plans = [less, dom]                          # не вышло без неё — собираем как обычно: выбор игрока важнее доли
    quick = 0
    # «иногда: факт 0.35»: в такой доле книг сначала пробуем обязательно взять событие с этим фактом (в его ячейке остаются только такие),
    # не сошлось — собираем как обычно. Нужно там, где одним «штраф» редкое событие не вытащить: его путь решает соседняя ячейка.
    for rule in filter(None, pack.conf.get('иногда', '').split(',')):
        fact, share = rule.split()
        if rnd.random() < float(share) and any(fact in x['give'] for xs in dom.values() for x in xs):
            plans = [{s: [x for x in xs if fact in x['give']] or xs for s, xs in plans[0].items()}, *plans]
            quick = 1
    # объекты «не того рода» (Shelf.kind()): сначала собираем совсем без них, чтобы перебор на них не тратился; не вышло — как обычно
    far = {k for k, v in wear.items() if v >= FAR}
    if far:
        without = lambda p, bad: {s: [x for x in xs if not any(f"{pack.letters[l]['категория']}:{i}" in bad for l, i in x['bind'].items())] for s, xs in p.items()}
        worst = {k for k in far if wear[k] >= 2 * FAR}   # этих избегаем и на второй заход
        plans = [without(p, far) for p in plans] + ([without(plans[-1], worst)] if worst else []) + plans[-1:]
        quick = len(plans) - 1                           # на такие заходы тратим только первые QUICK проб из TRIES
    limit = int(pack.conf.get('предел_меток', STEPS))
    crowd = int(pack.conf.get('предел_лиц', 99)) - len(pack.conf.get('лица', '').split())
    pull = float(pack.conf.get('тяга_к_меткам', 0))
    crowd_cost = float(pack.conf.get('штраф_за_лицо', 0))
    tries = 0

    noise, salt, rare = {}, rnd.random(), pack.conf.get('по_редкости', '').split()
    marks = {}                                           # id(карточки) -> score(): внутри одного захода он не меняется

    def luck(key):
        """Случайность 0..spread на событие и на каждый объект (а не на экземпляр: иначе событие,
        размноженное на 9 объектов, выигрывало бы жребий чаще одиночного)."""
        if key not in noise:
            c, _, v = key.partition(':')
            # свой жребий у каждого события и объекта: от навыка меняется только то, на что он влияет, остальная книга та же
            roll = random.Random(f'{salt}:{spread}:{key}').random()
            noise[key] = roll * spread
            if c in rare:                                # см. Pack.whim()
                noise[key] = pack.whim(c, v, spark, roll) * spread / 2
        return noise[key]

    hero = chosen.get(pack.first)                        # без выбора игрока главный объект ещё неизвестен, тон не учитываем

    tired = set(pack.conf.get('отдых_фактов', '').split())    # повороты, которые отдыхают на полке, в какой бы карточке ни встретились

    def score(x):
        # чем меньше, тем раньше пробуем: штраф из пакета + износ события и его объектов + жребий
        # вид считаем всегда, где он назван в пакете: одинаковый ход читается как повтор, даже если имена другие
        # (износ id считаем только у одиночных событий: размноженное каждый раз другое за счёт объекта)
        keys = ([] if x['bind'] else [x['id']]) + [k for k in [x['kind']] if k] + [f for f in x['give'] | x['need'] if f.partition(':')[0] in pack.objects]
        odd = sorted(k for k in keys if k.partition(':')[0] in rare)     # редкость не разбавляем: иначе Креативность не видна
        return x['dear'] + wear.get(tag(x), 0) + pack.clash(hero, x['give'] | x['need']) + crowd_cost * len(x['actors']) - pull * x['marks'] + sum(wear.get(k, 0) for k in keys + sorted(tired & (x['give'] | x['need']))) + sum(luck(k) for k in sorted(keys) if k not in odd) / max(1, len(keys) - len(odd)) + sum(map(luck, odd)) \
            + (luck(x['id']) * 0.3 if x['bind'] else 0)      # два события с одинаковыми объектами (два варианта одного хода): иначе ничья, и всегда берётся первое

    def price(cat, ident):
        """Штраф объекта при подборе по свойству: износ полки + неподходящий тон + жребий."""
        return wear.get(f'{cat}:{ident}', 0) + pack.clash(hero, [f'{cat}:{ident}']) + luck(f'{cat}:{ident}') * 2

    def fill(dom, order):
        nonlocal tries
        if not propagate(dom, wanted, limit, crowd, window) or squeezed(dom, wanted):
            return None
        if seen or apart:                                # сочетание уже сложилось и на полке такое есть (или оно «не_вместе») -> откат
            fixed = {c: v for xs in dom.values() if len(xs) == 1 for c, v in xs[0]['cats'].items()}
            known = {f'{c}:{v}' for c, v in fixed.items()}
            if apart and apart[0] in known and known & set(apart[1:]):
                return None
            if any(tuple(trait(pack, c, fixed) for c in g) in seen for g in unique):
                return None
        if not order:
            cards = cast_items(pack, [dom[s][0] for s in sorted(dom)], price)
            if cards is None or replay(cards, wanted) or window and echo(pack, cards):
                return None
            ids = letters_of(pack, cards)                # теперь известны все объекты: у каждого ли есть фразы, которые просит текст
            return None if any(pack.unfold(x['text'], {**ids, **x['bind']}, form_of(pack, chosen)) is None for x in cards) else cards
        s = order[0]
        for x in dom[s]:
            if id(x) not in marks:
                marks[id(x)] = score(x)
        for x in sorted(dom[s], key=lambda x: marks[id(x)]):
            tries += 1
            if tries > cap:
                return None
            got = fill({**dom, s: [x]}, order[1:])
            if got:
                return got
        return None

    for turn, dom in enumerate(plans):
        dom = dict(dom)
        if not propagate(dom, wanted, limit, crowd, window):    # общее для всех заходов сужение делаем один раз
            continue
        for n, cap in enumerate((TRIES[:QUICK] if turn < quick else TRIES)[:rounds]):
            tries, spread = 0, 1.5 + n                   # чем дольше не выходит, тем смелее отходим от любимых ходов
            noise.clear()
            marks.clear()
            got = fill(dict(dom), split_order(sorted(dom)))
            pack.spent += tries                          # счёт проб заменяет часы: на любой машине книга выйдет одна и та же
            if got:
                return got
            if tries <= cap:                             # перебрано всё: такой книги нет
                break
    return None


def letters_of(pack, cards):
    """{буква: id} всей книги: для каждой буквы, чья категория в книге есть. Зовёт fill() в assemble()."""
    ids = ids_of(pack, cards)
    return {l: ids[c['категория']] for l, c in pack.letters.items() if c.get('категория') in ids}


def ids_of(pack, cards):
    """Книга -> какой объект стоит в каждой ячейке: {категория: id}."""
    out = {}
    for x in cards:
        out.update(x['cats'])
    return out


def ease(text):
    """«с» -> «со» перед словом на с, з, ш, ж и ещё одну согласную: «со сложным», «со шляпой». Вход и выход: готовая фраза.
    Зовут render() (обычные имена) и tell() (после vary(), когда вместо имени встало прозвище)."""
    return re.sub(r'\b([Сс]) (?=[сзшж][бвгджзклмнпрстфхцчшщ])', r'\1о ', text, flags=re.I)


def render(pack, text, ids, facts, form='', plainer=None, trace=None):
    """Шаблон -> готовая фраза. <X.поле> = фраза объекта, {Xр} = падеж, {X!} = полное имя, {X:он|она} = род.
    form = подача: брать вариант фразы «<form>.X», если он есть (см. Pack.phrase).
    trace = категория: за каждым её именем поставить невидимую метку с падежом, её снимает vary()."""
    def phrase(m):                                       # список падежей (без скобок) -> именительный
        key = re.split(r'[?|]', m[1])[0]                  # слабый навык: простой текст вместо фразы, см. tell()
        simple = (plainer or {}).get(key)
        if simple is not None and None in [pack.phrase(r, ids, form) for r in re.findall(REF, simple)]:
            simple = None                                 # у этого объекта простой фразы нет -> остаётся своя
        got = simple if simple is not None else pack.phrase(m[1], ids, form)
        return got if '{' in got or '<' in got else got.split('|')[0]

    for _ in range(4):                                   # фраза объекта может ссылаться на другую фразу
        text = re.sub(REF, phrase, text)

    text = re.sub(r' {2,}', ' ', re.sub(ACTOR, '', text.replace(MARK, '')))

    def fork(m):                                         # буква-развилка без форм -> её текст (регистр не трогаем)
        conf = pack.letters[m[1]]
        return (conf['да'] if conf['если'] in facts else conf['нет']) if 'если' in conf else m[0]

    text = re.sub(r'\{(\w)\}', fork, text)

    def slot(m):
        after, letter, case, full, forms = m[1] or '', m[2], m[3] or ' ', m[4], m[5]
        conf = pack.letters[letter]
        if 'если' in conf:                               # буква-развилка по факту
            word = forms[1:].split('|')[0 if conf['если'] in facts else 1]
        else:
            obj = pack.objects[conf['категория']][ids[letter]]
            if forms:
                variants = forms[1:].split('|')
                g = GENDERS.index(obj['род'])
                word = variants[g if g < len(variants) else 0]
            else:
                word = obj['полное' if full else 'имя'].split('|')[CASES.index(case)]
                if conf['категория'] == trace:
                    word += chr(TRACE + CASES.index(case) + (len(CASES) if full else 0))
        return after + (word[:1].upper() + word[1:] if after else word)

    # after: ячейка объекта сразу за закрытой репликой («…!» {X}) тоже начинает предложение
    text = re.sub(r'([.!?]»\s+)?\{(\w)([рдвтп])?(!)?(:[^}]*)?\}', slot, text)
    text = re.sub(r'\b([Оо]) (?=[«]?[аиоуэАИОУЭ])', r'\1б ', text)   # «о» перед гласной -> «об»
    text = text if trace else ease(text)                 # с trace имена ещё сменит vary(), предлог правит tell() после него
    return re.sub(r'(^|[.!?]\s+)([а-яё])', lambda m: m[1] + m[2].upper(), text.strip())


def premise(pack, picks, gap=None, turn=0):
    """Выборы игрока -> куски одной растущей фразы-синопсиса. picks = [(категория, id)], gap = категория, про которую сейчас спрашиваем.
    -> [(категория, слова перед куском, кусок или None на месте пропуска)]; склеенные подряд через пробел, они и есть фраза (без точки).
    Порядок кусков задаёт «фраза» в [пакет]; вопросы идут в том же порядке (Shelf.then()), поэтому пропуск всегда последний.
    Слова перед куском бывают в нескольких вариантах через « | »; turn = номер книги на полке: пока она пишется, вариант один и тот же, у следующей
    другой. Зовёт proto/bridge.py."""
    chosen, parts, before = dict(picks), [], None
    for cat in pack.conf.get('фраза', '').split():
        if cat not in chosen and cat != gap:
            continue
        q = pack.questions.get(cat, {})
        lead = pack.conf['фраза_начало'] if cat == pack.first else q.get(f'связка.{before}', q.get('связка', ''))
        lead = random.Random(f'{turn}:{cat}').choice(lead.split(' | '))    # пробелы вокруг черты обязательны: {X:он|она} — не варианты
        piece = '' if cat not in chosen else pack.objects[cat][chosen[cat]].get('фраза') or q.get('фраза', '')
        parts.append((cat, lead, piece))
        before = cat
    if not parts:
        return []
    cut = '\x01'                                         # рендерим всё разом, чтобы заглавные буквы встали только в начале предложений
    known = {letter: chosen[o['категория']] for letter, o in pack.letters.items() if o.get('категория') in chosen}
    text = render(pack, cut.join(x for _, lead, piece in parts for x in (lead, ' ' + piece)), known, frozenset()).split(cut)
    return [(cat, text[2 * i], text[2 * i + 1].strip() or None) for i, (cat, _, _) in enumerate(parts)]


def synopsis(pack, picks, ids, turn=0):
    """Готовая фраза над книгой, одной строкой. picks = выборы игрока, ids = кто на самом деле попал в книгу (ids_of()).
    К выборам добавляет то, что требует «фраза_итог» в [пакет]: черта выпала сама, а во фразе она всё равно есть."""
    have = {c: ids.get(c, i) for c, i in picks}
    for group in filter(None, pack.conf.get('фраза_итог', '').split(',')):
        cats = group.strip().split('|')
        if not set(cats) & set(have) and cats[0] in ids:
            have[cats[0]] = ids[cats[0]]
    return ''.join(lead + ' ' + piece for _, lead, piece in premise(pack, list(have.items()), turn=turn)) + '.'


def form_of(pack, ids):
    """Какую подачу («подача: сжато») просит слой книги. ids = {категория: id}. Зовут tell() и faces()."""
    layer = pack.conf.get('слой', '').partition(' ')[0]
    return pack.objects[layer][ids[layer]].get('подача', '') if layer in ids else ''


def asides(pack, cards, style, rnd, last, adult=True, volume=''):
    """Вставки рассказчика для слабого автора: шутка не о событии, а о том, как он пишет. Тексты и условия лежат в пакете (секции [вставка …],
    «вставки» и «места_вставок» в [пакет]), здесь только выбор. last = {id: в какой по счёту книге полки была в последний раз}: сначала
    берём те, каких ещё не было, потом самые давние, поэтому вставка не вернётся, пока годятся другие. adult = можно ли 18+. -> {номер карточки с нуля: (id, встаёт ли спереди)}.
    На карточку не больше одной, манеры в книге разные. Зовёт Shelf.write(), печатает tell()."""
    top, least, most = map(int, pack.conf.get('вставки', '-1 0 0').split())
    if style > top:
        return {}
    have = {str(x['step']) for x in cards}               # какие ячейки в этой книге есть
    places, facts, spots = {}, set(), {}                 # spots: id -> [(карточка, спереди)]
    for rule in pack.conf['места_вставок'].split(','):
        name, *cells = rule.split()
        places[name] = cells
    for n, x in enumerate(cards):
        facts = facts | x['give'] | x['need'] | {f'{c}:{v}' for c, v in x['cats'].items()}
        for ident, a in pack.objects['вставка'].items():
            cells = places.get(a['о_чём'], [str(x['step'])])     # такого нет в списке -> подходит любая карточка
            alone = not have & set(cells)                # своих ячеек в книге нет -> работают запасные: «<» перед карточкой, «>» после неё
            front = alone and f"<{x['step']}" in cells
            if (front or str(x['step']) in cells or alone and f">{x['step']}" in cells) and a.get('карточка', '') in x['give'] | {''} and volume in a.get('объём', volume).split() + [''] * (not volume) \
                    and (adult or 'взрослое' not in a) and not facts & set(a.get('нельзя', '').split()) \
                    and ('одно_из' not in a or facts & set(a['одно_из'].split())):
                spots.setdefault(ident, []).append((n, front or 'спереди' in a))
    out, manners = {}, set()
    want = rnd.randint(least, most) + max(0, len(cards) - 6) // 3
    for ident in sorted(spots, key=lambda i: (last.get(i, 0), rnd.random())):
        free, manner = [s for s in spots[ident] if s[0] not in out], pack.objects['вставка'][ident]['манера']
        if len(out) < want and free and manner not in manners:
            n, front = rnd.choice(free)
            out[n] = ident, front
            manners.add(manner)
    return out


def vary(pack, cat, ident, lines):
    """Имя не звучит в двух предложениях подряд: во втором вместо него прозвище, то есть «полное» без имени (в том же падеже).
    Местоимение не ставим: рядом бывает другой персонаж того же рода, и станет неясно, кто «он».
    Сразу после знакомства («полное» имя) короткое имя оставляем: читатель его ещё запоминает.
    Вход: строки из render(trace=cat) с метками, на выходе меток нет. Зовёт tell() по полю «без_повтора» в [пакет]."""
    o, before, out = pack.objects[cat][ident], '', []
    names, fulls = o['имя'].split('|'), o['полное'].split('|')
    nick = [f[:-len(n)].strip() if f.endswith(' ' + n) else '' for f, n in zip(fulls, names)]
    forms = '|'.join(sorted(map(re.escape, set(names)), key=len, reverse=True))
    word = re.compile(rf'\b({forms})(?:([{chr(TRACE)}-{chr(TRACE + 2 * len(CASES) - 1)}])|\b)')

    def look(m):
        """Имя в тексте -> (названо ли полностью, прозвище в том же падеже или ''). В части фраз имя вписано словом, без метки:
        тогда падеж узнаём по форме, а если у подходящих падежей прозвища разные, не гадаем."""
        if m[2]:
            n = ord(m[2]) - TRACE
            return n >= len(CASES), nick[n % len(CASES)]
        fit = {k for k, x in zip(nick, names) if x == m[1]}
        full = any(k and m.string[:m.start()].rstrip().lower().endswith(k.lower()) for k in fit)
        return full, fit.pop() if len(fit) == 1 else ''

    for line in lines:
        parts = re.split(r'(?<=[.!?:])(\s+)', line)      # нечётные куски = пробелы между предложениями
        for i in range(0, len(parts), 2):
            found = [(m, *look(m)) for m in word.finditer(parts[i])]
            swap = before == 'имя' and found and not found[0][1] and found[0][2]
            rest = word.sub('', parts[i]).lower()        # прозвище спорит со словом рядом -> оставляем имя
            if swap and any(w[:4] in rest for w in re.findall(r'\w{4,}', swap.lower())):
                swap = ''
            now = '' if len(found) <= bool(swap) else 'полное' if found[-1][1] else 'имя'
            text = parts[i]
            if swap:
                m = found[0][0]
                text = text[:m.start()] + (swap if text[:m.start()].strip() else swap[:1].upper() + swap[1:]) + text[m.end():]
            parts[i], before = word.sub(r'\1', text), now
        out.append(''.join(parts))
    return out


def tell(pack, cards, style=100, seed=0, forms=True, skills=None, extra=None):
    """Книга -> строки текста. Готовый текст выходит только отсюда. style = навык Стиль (см. style.py).
    forms=False = не смотреть на поле «подача» (так check.py сверяет контрольные книги). extra = вставки рассказчика из asides()."""
    ids = ids_of(pack, cards)
    by_letter = {l: ids[c['категория']] for l, c in pack.letters.items() if c.get('категория') in ids}
    form = form_of(pack, ids) if forms else ''
    if not form and style <= int(pack.conf.get('кратко_до', -1)):
        form = 'кратко'                                  # у книги со своей подачей фразы и так короткие, рубить нечего
    # секции [проще …] в пакете: слабый навык печатает вместо фразы объекта («вместо: Б.поле») простой «текст»
    plainer = {o['вместо']: o.get('текст', '') for o in pack.objects.get('проще', {}).values() if allowed(pack, o, skills)}
    # зачин: seed растёт с каждой книгой полки, поэтому у соседних книг он разный
    starts = [t.strip() for t in pack.conf.get('зачины', '').split('|')]
    lines, facts = [], set()
    trace, _, least = pack.conf.get('без_повтора', '').partition(' ')     # «категория навык»: с какого Стиля автор следит за повторами
    trace = trace if trace in ids and style >= int(least or 0) else None
    whom = ids.get(trace)
    for x in cards:
        facts = (facts - x['take']) | x['give']
        ids, text = {**by_letter, **x['bind']}, x['raw'].get(form) or x['text']
        if any(pack.phrase(r, ids, form) is None for r in re.findall(REF, text)):
            text = x['text']                             # какой-то фразы для этой подачи нет -> обычный текст карточки
        lines.append(render(pack, text.replace(FIRST, starts[seed % len(starts)]).strip(), ids, facts, form, plainer, trace))
    if trace:
        lines = [ease(l) for l in vary(pack, trace, whom, lines)]
    lines = spoil(lines, style, seed, pack.sounds, calm=bool(extra))
    for n, (ident, front) in (extra or {}).items():
        joke = murmur(pack.objects['вставка'][ident]['текст'], style, f'{seed} {n}', pack.sounds, lines[n].isupper())
        lines[n] = f'{joke} {lines[n]}' if front else f'{lines[n]} {joke}'
    return lines


def faces(pack, cards):
    """Что в каждой карточке узнает читатель: «вид» события, а если его нет — фраза без имён (ссылки <…> раскрыты, буквы {…} нет).
    Одинаковое у двух книг = «я это уже читал», даже когда имена другие. -> список по карточкам.
    Зовут Shelf.write() (предел общих карточек) и check.py."""
    ids, out = ids_of(pack, cards), []
    form = form_of(pack, ids)
    by_letter = {l: ids[c['категория']] for l, c in pack.letters.items() if c.get('категория') in ids}
    for x in cards:
        own = {**by_letter, **x['bind']}
        text = x['raw'].get(form) or x['text']
        for _ in range(2):                               # во фразе объекта бывает своя ссылка
            text = re.sub(REF, lambda m: pack.phrase(m[1], own, form) or '', text)
        out.append(x['kind'] or text.replace(FIRST, '').strip())
    return out


def annotate(pack, cards, lines):
    """Пометки для сносок в игре: какой кусок готового текста какой объект называет.
    Вход: карточки книги и её строки из tell() (уже с ошибками навыка Стиль). Выход: на каждую строку список
    (с какой буквы, по какую, категория, id) по порядку, куски не пересекаются. Местоимения не помечаются.
    Ищем по падежам «полное» и «имя» прямо в готовой строке, а не при подстановке: в части фраз имя вписано словом, без буквы.
    Зовёт игра после Shelf.write(); текст самой сноски отдаёт note()."""
    forms = {}
    for cat, ident in ids_of(pack, cards).items():
        o = pack.objects[cat][ident]
        for form in (o.get('полное', '') + '|' + o.get('имя', '')).split('|'):
            if form:
                forms.setdefault(form.lower(), (cat, ident))
    rows = []
    for form in sorted(forms, key=len, reverse=True):    # длинные раньше: «имя с титулом» целиком, а не только имя
        words = [{w, misspell(w, pack.sounds)} for w in form.split()]     # слово могло быть испорчено Стилем (style.py)
        rows.append((re.compile(r'\b' + r'\s+'.join('(?:' + '|'.join(map(re.escape, sorted(w))) + ')' for w in words) + r'\b', re.I), forms[form]))
    out = []
    for line in lines:
        got = []
        for pattern, owner in rows:
            for m in pattern.finditer(line):
                if all(m.end() <= a or m.start() >= b for a, b, *_ in got):
                    got.append((m.start(), m.end(), *owner))
        out.append(sorted(got))
    return out


def note(pack, cat, ident):
    """Сноска объекта: одна короткая строка или None, если пакет её не написал. Поле «сноска» у объекта главнее всего.
    Иначе собирается по правилу «сноски» в [пакет]: «категория поле_ступени поле_списка категория_списка поле_слова сколько»:
    слово ступени (ряд «ступени» в [пакет]) + слова из списка. «главное» пропускаем: чем объект поможет, читатель узнаёт из книги."""
    o = pack.objects[cat][ident]
    if 'сноска' in o:
        return o['сноска']
    for rule in filter(None, pack.conf.get('сноски', '').split(',')):
        kind, level, field, table, word, most = rule.split()
        if kind == cat:
            step = pack.conf['ступени'].split('|')[int(o.get(level, 1)) - 1]
            words = [pack.objects[table][k][word] for k in o.get(field, '').split() if k not in {o.get('главное'), *pack.conf.get('сноски_без', '').split()} and k in pack.objects[table]]
            return ', '.join([step] + words[:int(most)])
    return None


class Shelf:
    """Полка: все книги игрока. Используется игрой так: ask() -> игрок выбрал -> ask() ... -> write().
    past = память полки, только данные (словари, списки, строки), годится для json и сохранения игры:
    отдай её из сохранения в memory=, а после write() забери обратно. Книга в памяти: picks = ответы игрока,
    ids = какие объекты в ней были, keys = события, виды ходов и факты (нужны, пока они «отдыхают»)."""

    def __init__(self, pack, seed=0, plot=100, style=100, spark=50, memory=None, skills=None, adult=True, only=None):
        self.only = only                                 # игрок хочет только такой род объектов из «доля_родов» (None = обычные доли), см. bans()
        self.adult = adult                               # можно ли вставки 18+, см. asides()
        self.skills = skills                             # прочие навыки: {имя из «навыки» пакета: уровень}
        self.plot, self.style, self.spark = plot, style, spark   # навыки автора, игра меняет их между книгами
        self.pack, self.rnd, self.past = pack, random.Random(seed), memory if memory is not None else []
        self.rest = int(pack.conf.get('отдых', MEMORY))
        self.able = {}                                   # какие ответы уже проверены, см. fits()

    def wear(self):
        """Износ: 4 за прошлую книгу, дальше плавно до нуля через rest книг."""
        out = {}
        for age, book in enumerate(reversed(self.past[-self.rest:])):
            for key in book['keys']:
                out[key] = out.get(key, 0) + 4 * (1 - age / self.rest)
        return out

    def uses(self):
        """Сколько раз каждый объект слоя уже был на полке: {id: число}."""
        cat, out = self.pack.conf.get('слой', '').partition(' ')[0], {}
        for book in self.past:
            out[book['ids'].get(cat)] = out.get(book['ids'].get(cat), 0) + 1
        return out

    def seen(self):
        """Сочетания «не_повторять» с полки, от старых к новым, каждое один раз. Число в конце группы («категория 10») = помнить только
        столько последних книг: так один объект отдыхает, но возвращается, когда остальных уже не хватает."""
        rows = []
        for g in filter(None, map(str.split, self.pack.conf.get('не_повторять', '').split(','))):
            near = int(g.pop()) if g[-1].isdigit() else len(self.past)
            rows += [(n, tuple(trait(self.pack, c, b['ids']) for c in g)) for n, b in enumerate(reversed(self.past[-near:] if near else []))]
        # чего в той книге не было (у новичка нет помощника), то и запрещать нечего
        return list(dict.fromkeys(row for _, row in sorted(rows, key=lambda r: r[0]) if None not in row))[::-1]

    def options(self, cat, chosen, count=None):
        """До count (если не сказано, «вариантов» в [пакет]) вариантов ответа на вопрос cat. Каждый вариант проверен: книга с ним точно собирается."""
        wear, out, table, count = self.wear(), [], self.pack.objects[cat], count or int(self.pack.conf.get('вариантов', 3))
        volume = self.pack.volume(self.plot)[0]
        table = {i: o for i, o in table.items() if volume in o.get('объём', volume).split() or not volume}
        table = {i: o for i, o in table.items() if all(k in o for k in self.pack.questions.get(cat, {}).get('нужно', '').split())}
        if self.past and cat == self.pack.conf.get('доля_родов', '').partition(' ')[0]:                    # семья объекта из прошлой книги отдыхает и в вопросе: рядом на полке не повторяем (см. kind())
            last = self.past[-1]['ids'].get(cat)
            table = {i: o for i, o in table.items() if o.get('семья', i) != self.pack.objects[cat].get(last, {}).get('семья', last)}
        groups = {}                                      # варианты с общей «основой» — один ответ, какой именно, решает «вес»
        for ident, o in table.items():
            groups.setdefault(o.get('основа', ident), []).append(ident)
        names = [self.rnd.choices(g, [float(table[i].get('вес', 1)) for i in g])[0] if len(g) > 1 else g[0] for g in groups.values()]
        pool = sorted(names, key=lambda i: wear.get(f'{cat}:{i}', 0) + self.rnd.random() * 2
                      + self.pack.whim(cat, i, self.spark, self.rnd.random()) + self.pack.clash(chosen.get(self.pack.first), [f'{cat}:{i}']))
        effort = 0
        for ident in pool:
            full = self.pack.settle({**chosen, cat: ident})
            if not full:
                continue
            good, price = self.fits(full)
            effort += price
            if good:
                out.append(ident)
            if len(out) == count or len(out) >= ENOUGH and effort > EFFORT:
                break
        return out

    def fits(self, chosen):
        """Есть ли хоть одна книга с такими ответами. Проверка — настоящая сборка, на неё уходит почти всё время вопросов, поэтому ответ помним:
        сборка идёт с постоянным зерном и без износа полки, значит, от прошлых книг он не зависит, только от навыков и галочек.
        Даём перебору только первые ASKED заходов: тугой ответ проще не предлагать, чем ждать его проверки. write() с теми же ответами
        проходит те же заходы и дальше, поэтому предложенный ответ всегда даёт книгу. Вход: {категория: id}. Выход: (собирается ли, сколько проб стоило). Зовёт options()."""
        key = self.plot, self.spark, self.only, *sorted((self.skills or {}).items()), *chosen.items()
        if key not in self.able:
            before = self.pack.spent
            good = bool(build(self.pack, chosen, wear=self.bans(), plot=self.plot, spark=self.spark, skills=self.skills, rounds=ASKED))
            self.able[key] = good, self.pack.spent - before
        return self.able[key]

    def next_question(self, asked, chosen, need=3, names=None):
        """Какой вопрос задать следующим и варианты к нему. asked = уже заданные категории.
        Третий вопрос берётся из then() второго, поэтому вопросы идут в порядке самой истории. О чём спрашивали в последних PAIRS книгах,
        спрашиваем реже, а ту же пару вопросов не повторяем, пока есть другие."""
        if not asked:
            return self.pack.first, self.options(self.pack.first, chosen)
        chosen, best = self.pack.settle(chosen), (None, [])
        for n in self.order(asked, chosen) if names is None else names:
            opts = self.options(n, chosen)
            if len(opts) >= need:
                return n, opts
            if len(opts) > len(best[1]):
                best = (n, opts)
        return best

    def order(self, asked, chosen):
        """О чём можно спросить следующим, от самого желанного вопроса к запасным. Вход как у next_question(). Зовут next_question() и ask()."""
        volume, chosen = self.pack.volume(self.plot)[0], self.pack.settle(chosen)
        fits = lambda n: volume in self.pack.questions[n].get('объём', volume).split() or not volume
        if len(asked) == 2:
            names = [n for n in self.pack.then(asked[1]) if fits(n) and n not in chosen]
        else:                                            # вторым не бывает вопрос, за которым спросить уже нечего
            names = [n for n in self.pack.questions if fits(n) and any(map(fits, self.pack.then(n)))]
        # «вес» у [вопрос …]: во сколько раз охотнее он выпадает (взвешенная перетасовка)
        pairs = [list(b['picks'])[1:] for b in self.past[-PAIRS:]]
        names.sort(key=lambda n: self.rnd.expovariate(float(self.pack.questions[n].get('вес', 1)) / (1 + sum(n in p for p in pairs))))
        names.sort(key=lambda n: [*asked[1:], n] in pairs or len(asked) == 1 and [n] == pairs[-1][:1] if pairs else 0)
        return names

    def ask(self, picks):
        """Вопрос с учётом слоя: про слой не спросили сразу после первого ответа -> он выпадает сам, и дальше варианты считаются
        уже под него. picks = [(категория, id)] ответов игрока. auto = то же, что выпало само раньше, лежит там же, третьим полем True.
        -> (категория, варианты, что выпало сейчас: (категория, id) или None). Зовёт proto/bridge.py."""
        chosen, asked = {c: i for c, i, *_ in picks}, [c for c, _, *own in picks if not any(own)]
        layer = self.pack.conf.get('слой', '').partition(' ')[0]
        if len(asked) != 1 or layer in chosen or layer not in self.pack.questions:
            return *self.next_question(asked, chosen), None
        names = self.order(asked, chosen)
        if names[0] != layer:                            # слой тянем раньше вопроса: с ним проверка вариантов в разы короче, чем с любым из возможных
            rest = [n for n in names if n != layer]
            for ident in self.options(layer, chosen, 2):
                cat, opts = self.next_question(asked, {**chosen, layer: ident}, names=rest)
                if len(opts) >= 3:
                    return cat, opts, (layer, ident)
        return *self.next_question(asked, chosen, names=[layer, *names]), None

    def common(self, cards):
        """Сколько карточек книги уже было в одной из последних книг полки: наибольшее число и сами карточки (faces()).
        Книга с тем же слоем узнаётся сильнее: её карточки весят больше (третье число «предел_общих»)."""
        own, (near, heavy) = set(faces(self.pack, cards)), map(int, self.pack.conf.get('предел_общих', '0 0 1').split()[1:])
        cat, ids, best = self.pack.conf.get('слой', '').partition(' ')[0], ids_of(self.pack, cards), (0, [])
        for b in self.past[-near:] if near else []:
            same = sorted(own & set(b.get('faces', [])))
            best = max(best, (len(same) * (heavy if cat in ids and b['ids'].get(cat) == ids[cat] else 1), same))
        return best

    def write(self, picks):
        """picks = [(категория, id), ...] -> (карточки, строки). Книга встаёт на полку. Третье поле True = выпало само (ask()):
        в книгу идёт, но ответом игрока не считается.
        Книгу, у которой с одной из последних больше «предел_общих» одинаковых карточек, собираем заново (до AGAIN раз) и берём
        самую непохожую. Если предел так и не взят, что именно повторилось, лежит в self.tight: этого наполнения в пакете мало."""
        asked = {c for c, _, *own in picks if not any(own)}
        picks = list(self.pack.settle({c: i for c, i, *_ in picks}).items())    # ответ про слой уточняет, чей он
        limit, best, push = int(self.pack.conf.get('предел_общих', f'{STEPS} 0').split()[0]), None, self.kind(picks)
        seen = self.seen()                               # список общий на все пробы: ослабленный один раз заново не перебираем
        stale, start = 0, self.pack.spent
        for _ in range(AGAIN):
            cards = self._write(picks, push, seen)
            if cards is None:
                break
            same = self.common(cards)
            if any(push.get(f'{c}:{i}', 0) >= 2 * FAR for c, i in ids_of(self.pack, cards).items()):
                same = (same[0] + STEPS, same[1])        # объект прошлой книги (kind()) всё-таки пролез: такая книга хуже любой другой, пробуем ещё
            stale += 1
            if best is None or same[0] < best[0][0]:
                best, stale = (same, cards), 0
            if same[0] <= limit or stale == STALE or self.pack.spent - start > PATIENCE:
                break
            for x, face in zip(cards, faces(self.pack, cards)):    # следующая проба идёт другим путём: повторившиеся карточки берём
                push[tag(x)] = push.get(tag(x), 0) + (4 if face in same[1] else 1.5)    # намного неохотнее, остальные немного
        if best is None:
            return None, None
        (count, what), cards = best
        self.tight = what if count > limit else []
        how, dice = (self.style, len(self.past) + 1), random.Random(self.rnd.getrandbits(64))    # свой жребий у вставок: Стиль не должен менять следующие книги
        last = {ident: number for number, book in enumerate(self.past, 1) for ident in book.get('вставки', [])}    # вставки помним всю полку: это десяток букв на книгу
        extra = asides(self.pack, cards, self.style, dice, last, self.adult, self.pack.volume(self.plot)[0])
        more = {'skills': self.skills, 'extra': extra}
        lines = tell(self.pack, cards, *how, **more)     # текст готовим ДО записи на полку: если он не вышел, полка остаётся прежней
        self.past.append({'объём': self.pack.volume(self.plot)[0], 'picks': {c: i for c, i in picks if c in asked}, **self.trace(cards)})
        near = int(self.pack.conf.get('предел_общих', '0 0').split()[1])
        for key, age in (('keys', self.rest), ('faces', near)):    # отдохнувшим книгам следы не нужны: сохранение не растёт
            if len(self.past) > age:
                self.past[-age - 1][key] = []
        if extra:
            self.past[-1]['вставки'] = [ident for ident, _ in extra.values()]
        self.last = {'cards': cards, 'how': how, 'more': more}    # для swap()
        return cards, lines

    def trace(self, cards):
        """След книги на полке: объекты, события с фактами и лица карточек. По нему считают износ (wear()) и повторы (common()).
        Зовут write() и swap(): после замены объекта след обязан быть от новой книги целиком."""
        keys = {k for x in cards for k in (x['id'], x['kind']) if k} | {f for x in cards for f in x['give']}
        return {'ids': ids_of(self.pack, cards), 'keys': sorted(keys), 'faces': faces(self.pack, cards)}

    def others(self, most=3):
        """Чем игрок может заменить подобранный объект в книге, которую только что получил от write(). -> (категория, id сейчас, [id замен]) или None.
        Замены берём разные по жребию, без тех, что были в последних книгах. Зовёт proto/bridge.py."""
        able = recast(self.pack, self.last['cards'])
        if len(able) < 2:
            return None
        ids = ids_of(self.pack, self.last['cards'])
        cat, now = next((c, i) for c, i in ids.items() if i in able)
        tired = {b['ids'].get(cat) for b in self.past[-self.rest:]}
        free = [i for i in able if i not in tired] or [i for i in able if i != now]
        return cat, now, self.rnd.sample(free, min(most, len(free)))

    def swap(self, ident):
        """Игрок заменил подобранный объект в последней книге: ход истории тот же, меняются объект и фразы про него. -> (карточки, строки) или (None, None).
        Память полки тоже узнаёт замену."""
        cards = recast(self.pack, self.last['cards'], ident).get(ident)
        if not cards:
            return None, None
        lines = tell(self.pack, cards, *self.last['how'], **self.last['more'])
        self.last['cards'] = cards
        self.past[-1].update(self.trace(cards))
        return cards, lines

    def kind(self, picks):
        """Какого рода объект нужен этой книге, чтобы на полке держались доли из «доля_родов» в [пакет]:
        «категория поле | объём: значение число значение число | …» (например, грустных концов 4 из 10 в самых длинных книгах).
        Жребий с поправкой: чего за последние KINDS книг того же объёма не хватает, то и вероятнее; чего уже с избытком, не выпадает.
        Вход: picks — выбор книги (список пар). Выход: {«категория:id»: штраф} для всех объектов другого рода, это стартовый износ в write().
        Штраф, а не запрет: если с выбором игрока книга такого рода не сходится, соберётся другая. Объект выбрал сам игрок — пусто."""
        head, *rows = [r.strip() for r in self.pack.conf.get('доля_родов', '').split('|')]
        cat, _, field = head.partition(' ')
        volume = self.pack.volume(self.plot)[0]
        row = [self.only, '1'] if self.only else next((r.partition(':')[2].split() for r in rows if r.partition(':')[0] == volume), None)
        if not row or cat in dict(picks):
            return {}
        table, share = self.pack.objects[cat], dict(zip(row[::2], map(float, row[1::2])))
        past = [table.get(b['ids'].get(cat), {}).get(field) for b in self.past if b.get('объём') == volume][-KINDS:]
        whole = sum(share.values())
        lack = {k: max(0.0, v / whole * (len(past) + 1) - past.count(k)) for k, v in share.items()}
        # «не_подряд: объём число …»: семьи объектов из стольких последних книг полки отдыхают (нет поля «семья» = сам себе семья).
        # Род, где свободных нет, жребия не тянет; если нужному роду не хватает свободных, срок отдыха короче, но не меньше одной книги.
        words = self.pack.conf.get('не_подряд', '').split()
        rest = int(dict(zip(words[::2], words[1::2])).get(volume, 0))
        family = lambda i: table.get(i, {}).get('семья', i)
        last = [family(b['ids'].get(cat)) for b in self.past]
        free = lambda n: [i for i in table if not n or family(i) not in last[-n:]]
        able = {table[i].get(field) for i in free(min(rest, 1))}
        lack = {k: v for k, v in lack.items() if k in able} or lack
        want = self.rnd.choices(list(lack), [v or 0.01 for v in lack.values()])[0]
        fit = next((x for n in range(rest, -1, -1) if (x := {i for i in free(n) if table[i].get(field) == want})), set())
        near = set(free(min(rest, 1)))                   # то, что стояло в прошлой книге, отталкиваем вдвое сильнее: рядом оно хуже, чем лишний объект другого рода
        return {f'{cat}:{i}': FAR if i in near else 2 * FAR for i in table if i not in fit}

    def bans(self):
        """Что запрещает self.only: {«категория:id»: BAN} для каждого объекта другого рода (категория и поле — из «доля_родов» в [пакет]).
        В отличие от kind() это запрет, а не штраф: книга с другим родом не соберётся вовсе. Поэтому тот же запрет стоит и в options():
        игроку предлагают только ответы, с которыми нужная книга есть. Объём, где такого рода не бывает, выбирать нельзя (proto/bridge.py plot_for())."""
        cat, _, field = self.pack.conf.get('доля_родов', '').partition('|')[0].strip().partition(' ')
        return {f'{cat}:{i}': BAN for i, o in self.pack.objects.get(cat, {}).items() if o.get(field) != self.only} if self.only else {}

    def _write(self, picks, push, seen):
        """Одна сборка книги с учётом полки, на полку не ставит. push = {tag(карточка): добавочный износ} от прошлых проб.
        seen = Shelf.seen(); если с ним книга не сходится, укорачивается прямо здесь, и следующая проба начинает с короткого. -> карточки или None."""
        chosen, cards = dict(picks), None
        while cards is None:                             # новых сочетаний нет -> разрешаем сначала самые давние
            cards = build(self.pack, chosen, self.rnd.getrandbits(64), {**self.wear(), **push, **self.bans()}, self.plot, self.spark, self.uses(), set(seen), self.skills)
            if cards or not seen:
                break
            del seen[:len(seen) // 2 + 1]
        # износ полки меняет порядок перебора, и лимит попыток изредка кончается раньше. Тогда берём ту же сборку,
        # которой options() проверил ответ игрока: предложенный выбор обязан дать книгу
        return cards or build(self.pack, chosen, wear=self.bans(), plot=self.plot, spark=self.spark, skills=self.skills)

    def auto(self):
        """Книга с игроком-наугад: три вопроса, случайные ответы. -> (picks, карточки, строки)"""
        picks, asked = [], []
        for _ in range(3):
            cat, opts = self.next_question(asked, dict(picks))
            picks.append((cat, self.rnd.choice(opts)))
            asked.append(cat)
        return (picks, *self.write(picks))


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'fantasy'
    seed, count, plot, style, spark = (int(a) for a in sys.argv[2:7] + ['1', '3', '100', '100', '50'][len(sys.argv[2:7]):])
    pack = Pack(Path(__file__).parent / 'packs' / name)
    shelf = Shelf(pack, seed, plot, style, spark)
    for _ in range(count):
        picks, cards, lines = shelf.auto()
        print('===', ' → '.join(f'{c}: {pack.reveal(c, i)}' for c, i in picks), '| концовка:', ids_of(pack, cards)[pack.last])
        for n, line in enumerate(lines, 1):
            print(f'{n}. {line}')
        print()


if __name__ == '__main__':
    main()
