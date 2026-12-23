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
import time
from pathlib import Path

from style import misspell, murmur, spoil

STEPS = 12          # ячеек в полной книге (решение PV: строгий потолок 12)
CLIMAX = 8          # ячейка кульминации
DEBT = 'долг:'      # факт-обязательство: кто-то обязан его закрыть (поле «снимает»)
REF = r'<(\w\.[^>]+)>'   # ссылка на фразу объекта в шаблоне, разбор: Pack.phrase()
GUN = 'ружьё:'      # чеховское ружьё: кто-то позже обязан им воспользоваться (поле «надо»)
ASK = 'вопрос:'     # вопрос читателя: любой факт может его открыть, но в книге обязан быть факт ANSWER с тем же именем
LONG = 25          # сколько последних книг тот же самый объект из «доля_родов» уступает другим объектам своей семьи, см. Shelf.idle()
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
BUDGET = 90         # сколько всего можно потратить на один вопрос игроку, чтобы он не ждал: проба перебора стоит 1, сама сборка ещё START.
START = 5           # Книга сходится проб за двенадцать, то есть стоит 17: хватает на четыре ответа и пару неудач, см. Shelf.options()
SPARE = 45          # ...и сколько сверх того, если без этого вопрос остался бы с одним-двумя ответами
HINTS = 6           # сколько книг «с любым ответом» собрать ради вариантов одного вопроса, см. Shelf.hint()
RANK = 0.5          # на сколько каждый следующий по желанию ответ дороже для такой книги (жребий события 1,5, износ прошлой книги 4)
ENOUGH = 3          # ...и сколько ответов считаем достаточным, см. Shelf.options()
NEAR = 4            # сколько последних книг отдыхающий объект («категория число» в «не_повторять») не предлагаем и ради другого пересобираем книгу
OVER = 10           # за сколько лишних слов книге даётся одно очко перегрузки, см. Shelf.heavy()
PATIENCE = 250      # сколько проб можно потратить на пересборку похожей книги, когда одна уже готова, см. Shelf.write()
HURRY = 120         # сколько проб на всю запись, если готовая книга с такими ответами есть про запас: игроку ждать не дольше пары секунд, см. Shelf.write()
PROVEN = 2          # сколько заходов из TRIES даём сборке, если готовая книга с такими ответами уже есть про запас, см. Shelf._write()
GLANCE = 20         # сколько проб даём книге «с любым ответом»: удачной хватает двенадцати-пятнадцати, см. Shelf.hint()
QUICK = 5           # сколько заходов из TRIES даём сборке «только с объектами нужного рода», см. assemble()
ROOTS = 30          # для скольких последних выборов помнить суженные списки, см. assemble()
STORE = 40000       # сколько готовых карточек помнить: килобайта по три на каждую, см. available()
MORE = 0.6          # во сколько раз ещё продлить срок вопроса, если к сроку не нашлось и двух ответов, см. Shelf.surely()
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
        # Следствие фразы: «поле: текст >> факт факт» = что эта фраза меняет в мире книги. Текст остаётся в «поле», факты уходят в «даёт.поле»,
        # и событие берёт их сразу с фразой: «даёт: <X.даёт.поле>». Состояние мира записано там же, где о нём рассказано, а не в отдельном списке.
        for _, _, f in sections:
            for key in [k for k, v in f.items() if ' >>' in v]:
                f[key], _, f['даёт.' + key] = map(str.strip, f[key].partition(' >>'))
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
        self.stored = 0                                  # сколько готовых карточек лежит в pools, см. available()
        self.reach = None                                # id категории about, которые возможны в последней сборке (None = любые), см. assemble()
        self.until = None                                # до какого момента (time.perf_counter()) можно собирать книги ради вопроса; None = без часов, см. Shelf.late()
        self.stop = None                                 # на каком значении spent сборка сдаётся (None = без предела), ставит Shelf.write()
        self.spent = 0                                   # сколько проб перебора сделано за всё время, см. BUDGET и PATIENCE
        self.numbers = {}                                # факт -> его бит в наборах битов, см. mask()
        self.roots = {}                                  # {выбор: списки карточек после первого сужения}, см. assemble()
        self.pools = {}                                  # события, отобранные под объём и навыки, см. available()
        # сцепка: какие факты опорой не считаются и какие освобождают от неё, см. support(); здесь множествами, для ready()
        self.outside, self.dull, self.dull_cats = (set(self.conf.get(k, '').split()) for k in ('извне', 'не_опора', 'не_опора_категории'))
        self.templates = [x for ident, f in self.events.items() for x in self._expand(ident, f)]

    def holds(self, rule, facts):
        """Выполнено ли условие «если» у буквы-развилки: «а -б | в» = (есть а и нет б) или есть в. facts = все факты книги. Зовёт fork()."""
        return any(all((w[1:] not in facts) if w[0] == '-' else w in facts for w in way.split()) for way in rule.split('|'))

    def fork(self, text, facts):
        """Раскрывает буквы-развилки {X:есть|нет} по фактам книги. Сами варианты могут содержать ячейки и ссылки: {X:|{Yд} <Y.поле>}, поэтому ищем
        парную скобку, а не ближайшую. Вход и выход: шаблон. Зовёт render() до и после каждой подстановки фраз."""
        out, at = '', 0
        for m in re.finditer(r'\{(\w):', text):
            if m.start() < at or 'если' not in self.letters.get(m[1], {}):
                continue
            parts, depth, i = [''], 0, m.end()
            while depth >= 0:                            # до своей закрывающей скобки; «|» считаем только на верхнем уровне
                ch = text[i]
                depth += (ch in '{<') - (ch in '}>')
                if ch == '|' and not depth:
                    parts.append('')
                elif depth >= 0:
                    parts[-1] += ch
                i += 1
            out += text[at:m.start()] + self.fork(parts[0 if self.holds(self.letters[m[1]]['если'], facts) else 1], facts)
            at = i
        return out + text[at:]

    def longest(self, text, sure, never):
        """То же, что fork(), но книги ещё нет: где факты уже решают развилку, берём верный вариант, иначе тот, в котором больше слов.
        Вход: шаблон, факты, которые в карточке точно есть (sure) и которых точно нет (never). Выход: шаблон без развилок. Зовёт size()."""
        out, at = '', 0
        for m in re.finditer(r'\{(\w):', text):
            if m.start() < at or 'если' not in self.letters.get(m[1], {}):
                continue
            parts, depth, i = [''], 0, m.end()
            while depth >= 0:
                ch = text[i]
                depth += (ch in '{<') - (ch in '}>')
                if ch == '|' and not depth:
                    parts.append('')
                elif depth >= 0:
                    parts[-1] += ch
                i += 1
            rule = self.letters[m[1]]['если']
            atoms = {w.lstrip('-') for w in rule.split()} - {'|'}
            ways = [self.longest(q, sure, never) for q in parts]
            if atoms <= sure | never:
                got = ways[0 if self.holds(rule, sure) else 1]
            else:
                got = max(ways, key=lambda q: len(q.split()))
            out, at = out + text[at:m.start()] + got, i
        return out + text[at:]

    def size(self, words, ids, sure=frozenset(), never=frozenset()):
        """Сколько слов выйдет из шаблона, когда вместо ячеек встанут имена. words = текст из unfold(), ids = {буква: id} (чьё имя ещё неизвестно,
        считаем за одно слово, а полное за три), sure и never — см. longest(). Число не меньше настоящего. Зовёт bulky()."""
        def slot(m):
            obj = self.objects.get(self.letters.get(m[1], {}).get('категория'), {}).get(ids.get(m[1]), {}) if m[1] in ids else {}
            if m[2].startswith(':'):                     # слово по роду: «{X:он|она}», бывает и окончание «начал{X:|а}»
                return max(m[2][1:].split('|'), key=lambda w: len(w.split()))
            if '!' in m[2]:
                return 'х ' * max(1, len(obj['полное'].split('|')[0].split()) if 'полное' in obj else 3)
            return 'х ' * max(1, len(obj.get('имя', 'х').split('|')[0].split()))
        text = re.sub(ACTOR, '', self.longest(words, sure, never).replace(MARK, '').replace(FIRST, ''))
        return len(re.findall(r'[\w-]+', re.sub(r'\{(\w)([^}]*)\}', slot, text)))

    def ceiling(self, volume, step):
        """Предел слов на готовую карточку: «предел_карточки: объём число ячейка:число …, объём …» в [пакет]. Нет правила — 0. Зовут bulky() и check.py."""
        for rule in self.conf.get('предел_карточки', '').split(','):
            name, most, *own = rule.split() or [None, 0]
            if name == volume:
                return int(dict(w.split(':') for w in own).get(str(step), most))
        return 0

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

    def mask(self, words):
        """Множество слов -> целое число, где у каждого слова свой бит. Новое слово получает следующий номер. Пересечь или вычесть такие числа в разы
        быстрее, чем множества, а propagate() только этим и занят. Зовут ready() и propagate()."""
        out = 0
        for w in words:
            out |= 1 << self.numbers.setdefault(w, len(self.numbers))
        return out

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

    def field(self, letter, path, ids, plain=False):
        """Поле объекта, на который сейчас указывает буква. Части пути, равные буквам, заменяются на id.
        «поверх: Б» у буквы = сначала ищем поле у объекта буквы Б (слой), и только потом у самого объекта.
        plain=True — не звать Watch.look(), это он и спрашивает."""
        if isinstance(ids, Watch) and not plain:
            return ids.look(self, letter, path)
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
        что были реже; в одном круге решают редкость и жребий; с нулевым весом — в самом конце."""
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


class Watch(dict):
    """{буква: id}, который записывает, что о нём спросили: log = {(вид вопроса, о чём): ответ}. Нужен available(): карточка зависит только от этих ответов,
    и чем уже вопрос, тем больше выборов её разделят. Виды: 'id' = какой объект у буквы, 'есть' = выбран ли он, 'поле' = что написано в его поле
    (Pack.field()). own = буквы самой карточки, letters = все буквы пакета: ответ про чужое слово или про свою букву всегда один, его не пишем."""

    def __init__(self, data, log, letters, own=()):
        super().__init__(data)
        self.log, self.letters, self.own = log, letters, own

    def _outer(self, key):
        return key in self.letters and key not in self.own

    def get(self, key, default=None):
        if self._outer(key):
            self.log.setdefault(('id', key), dict.get(self, key))
        return dict.get(self, key, default)

    def __getitem__(self, key):
        if self._outer(key):
            self.log.setdefault(('id', key), dict.get(self, key))
        return dict.__getitem__(self, key)

    def __contains__(self, key):
        there = dict.__contains__(self, key)
        if self._outer(key):
            self.log.setdefault(('есть', key), there)
        return there

    def look(self, pack, letter, path):
        """Pack.field() для карточки: если ответ зависит только от выбора игрока, пишем в log само значение поля, а не id объекта."""
        if letter in self.own or any(p in self.own for p in path.split('.')) or pack.letters[letter].get('поверх') in self.own:
            return pack.field(letter, path, self, True)
        got = pack.field(letter, path, dict(self))
        self.log.setdefault(('поле', (letter, path)), got)
        return got


def available(pack, fixed, plot=100, skills=None):
    """Кандидаты на каждую ячейку при уже выбранных объектах fixed={категория: id} и навыке Сюжет plot.
    Поле события «объём» = в книгах какого объёма оно бывает (нет поля = в любых).
    Подготовка карточки (prepare()) занимала три четверти времени любой сборки, а от большинства выборов она не зависит. Поэтому каждая карточка помнит
    готовые ответы деревом: node = [о чём спросить, {ответ: следующий node}, готовая карточка]. Идём по тем же вопросам, что и в первый раз;
    дошли до листа — берём готовое, нет такой ветки — готовим и дописываем её. Готовые карточки дальше никто не меняет, только копирует."""
    by_cat = {v['категория']: k for k, v in pack.letters.items() if 'категория' in v}
    ids0 = {by_cat[c]: v for c, v in fixed.items()}
    volume, steps = pack.volume(plot)
    dom = {s: [] for s in steps}
    key = volume, *sorted((skills or {}).items())        # что подходит объёму и навыкам, от выбора игрока не зависит: считаем один раз на пакет
    if pack.stored > STORE:                              # память не бесконечна: начинаем копить заново, это одна сборка на десятую секунды дольше
        pack.pools.clear()
        pack.stored = 0
    if key not in pack.pools:
        pack.pools[key] = [(x, [None, {}, None]) for x in pack.templates if x['step'] in dom and (not x['volumes'] or volume in x['volumes']) and allowed(pack, x['raw'], skills)
                           and all(allowed(pack, pack.objects[c].get(v, {}), skills) for c, v in x['cats'].items())]
    form, seen = form_of(pack, fixed), {}                # seen = ответы на вопросы Watch.log при этом выборе: у тысяч карточек они одни и те же

    def answer(ask):
        kind, what = ask
        if kind == 'поле':
            return pack.field(*what, ids0) if what[0] in ids0 else None
        return what in ids0 if kind == 'есть' else form if kind == 'подача' else ids0.get(what)

    for x, root in pack.pools[key]:
        node = root
        while node and node[0]:
            ask = node[0]
            if ask not in seen:
                seen[ask] = answer(ask)
            node = node[1].get(seen[ask])
        if node is None or node is root and not root[1]:    # такого ещё не было
            log = {('подача', ''): form}
            got = prepare(pack, x, Watch(ids0, log, pack.letters), by_cat, form, volume, skills)
            node = root
            for ask, said in log.items():
                if node[0] not in (None, ask):           # спросили в другом порядке: не запоминаем, посчитаем и в следующий раз
                    break
                node[0] = ask
                node = node[1].setdefault(said, [None, {}, None])
            else:
                node[2] = got
                pack.stored += got is not None
                node[1] = node[1] or {None: None}        # лист: дальше спрашивать не о чем
        else:
            got = node[2]
        if got:
            dom[got['step']].append(got)
    return dom


def prepare(pack, x, ids0, by_cat, form, volume, skills):
    """Одна карточка под выбранные объекты. x = экземпляр события из pack.templates, ids0 = {буква: id} (Watch), by_cat = {категория: буква},
    form = подача книги (form_of()). -> карточка для перебора (ready()) или None: спорит с выбором или у объекта нет нужной фразы.
    Зовёт available() и помнит ответ, поэтому всё, от чего зависит карточка, обязано прийти через ids0 и form (или быть одним при таких объёме и навыках)."""
    alien = lambda x: any(ids0.get(by_cat[c], v) != v for c, v in x['cats'].items() if c in by_cat)     # в карточке не тот объект, что выбран
    if not x['asks'] and alien(x):
        return None
    for l in {a[0] for a in x['asks']}:                  # подбираемый объект уже выбрал игрок: ставим его id сразу
        if l in ids0:
            o = pack.objects[pack.letters[l]['категория']][ids0[l]]
            only, never = set(o.get(f'только.{volume}', o.get('только', '')).split()), set(o.get('кроме', '').split())
            x = settle(x, pack.letters[l]['категория'], l, ids0[l]) if pack.suits(l, ids0[l], x['asks'], x['give'] | x['need'] | only, [x['text']]) else None
            x = x and {**x, 'need': x['need'] | only, 'ban': x['ban'] | never}
            break
    if x is None or alien(x):
        return None
    ids = Watch({**ids0, **x['bind']}, ids0.log, pack.letters, x['bind'])
    x = pack.grant(x, ids)
    if bulky(pack, x, ids, form, volume):
        return None
    if x['late']:                                        # «где: A в B.поле», где B — уже выбранный объект
        a, _, ref = x['late'].split()
        b, path = ref.split('.', 1)
        if b in ids0 and ids[a] not in (pack.field(b, path, ids) or '').split():
            return None
    got = [pack.phrase(r, ids) for r in re.findall(REF, x['text']) if r[0] in ids]    # буквы ещё нет -> проверять рано
    words = None if None in got else pack.unfold(x['text'], ids, form)
    if words is None:
        return None
    asked_for = {l for l, _, _ in x['asks']}             # эти объекты подберёт cast_items()
    roles = {pack.letters[l].get('категория') for l in re.findall(r'\{(\w)[^}]*\}', words) if l in pack.letters and l not in ids and l not in asked_for}
    x = pack.beside({**x, 'roles': roles - {None}}, words)
    full = ' '.join([x['text']] + got)
    opens = re.sub(ACTOR, '', re.sub(REF, lambda m: pack.phrase(m[1], ids) or '' if m[1][0] in ids else '', x['text'])).strip().lower()
    return ready(pack, {**x, 'dear': x['dear'] - eager(pack, x['raw'], skills), 'opens': opens, 'marks': int(MARK in full), 'actors': set(re.findall(ACTOR, full))})


def bulky(pack, x, ids, form, volume):
    """Не лезет ли карточка в предел слов (Pack.ceiling()). Меряем её целиком, со всеми фразами объектов: читатель видит готовый текст, а не поля.
    Кусок «<…?>» не выкидываем, даже если без него влезло бы: на нём часто держится следующая карточка. Не лезет — значит, этой пары в книге не будет.
    Вход: экземпляр события, известные объекты, подача и объём книги. Выход: True или False. Зовёт prepare()."""
    most = pack.ceiling(volume, x['step'])
    words = pack.unfold(x['text'], ids, form) if most else None
    return words is not None and pack.size(words, ids, x['need'] | x['give'], x['ban']) > most


def ready(pack, x):
    """Готовит карточку к перебору: то, что propagate() спрашивал бы у неё десятки тысяч раз, считаем один раз и кладём рядом.
    Вход: экземпляр события, у которого «need» и «give» до конца сборки уже не меняются. Выход: он же с полями
    new = факты, которых без него не было; once = те из них, что второй раз давать нельзя; debts, guns = долги и ружья; asked = {вопрос: нужный ответ};
    free, hold = на что карточка опирается в сцепке (см. support(), смысл тот же); «_имя» = то же множество одним числом (Pack.mask()),
    _answers = ответы на её вопросы, _ids = её объекты «категория:id», _same = все объекты тех же категорий. Зовёт available()."""
    new = x['give'] - x['need']
    # баланс сил: карточка с фактом «<мера>:N» не уживается с объектами, у которых поле «сила» больше N («мера: категория факт» в [пакет], сила по умолчанию 1)
    cat, _, measure = pack.conf.get('мера', '').partition(' ')
    for top in [int(g.partition(':')[2]) for g in x['give'] if measure and g.startswith(measure + ':')]:
        x = {**x, 'ban': x['ban'] | {f'{cat}:{i}' for i, o in pack.objects[cat].items() if int(o.get('сила', 1)) > top}}
    x = {**x, 'brings': set(x['cats']) | {pack.letters[l]['категория'] for l, _, _ in x['asks']}, 'new': new, 'once': {f for f in new if not f.startswith((ASK, ANSWER))},
            'debts': {f for f in x['give'] if f.startswith(DEBT)}, 'guns': {f for f in x['give'] if f.startswith(GUN)},
            'asked': {f: ANSWER + f[len(ASK):] for f in x['give'] if f.startswith(ASK)},
            'free': bool(pack.outside & x['give']), 'hold': {f for f in x['need'] if f not in pack.dull and f.partition(':')[0] not in pack.dull_cats}}
    # «одно_из» (см. assemble()): какие дополнительные есть в карточке. «категория:x» и другие факты с объектом считаются сами по себе
    single = pack.conf.get('одно_из', '').split()
    x['extra'] = frozenset(g for g in single if g in x['brings'] or any(f == g or f.startswith(g + ':') for f in x['give']))
    return {**x, **{'_' + k: pack.mask(x[k]) for k in ('need', 'give', 'ban', 'take', 'new', 'once', 'debts', 'guns', 'hold', 'actors', 'brings', 'roles')},
            '_answers': pack.mask(x['asked'].values()), '_ids': pack.mask(f'{c}:{i}' for c, i in x['cats'].items()),
            '_same': pack.mask(f'{c}:{i}' for c in x['cats'] for i in pack.objects.get(c, ()))}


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


def union(xs, key):
    """Все факты поля key (число битов, см. Pack.mask()) у карточек xs одним числом. Зовёт propagate()."""
    out = 0
    for x in xs:
        out |= x[key]
    return out


def bits(mask):
    """Число из битов -> его единичные биты по одному: bits(0b101) -> 0b1, 0b100. Зовёт propagate()."""
    while mask:
        low = mask & -mask
        yield low
        mask ^= low


def propagate(pack, dom, wanted, limit, crowd, window=0):
    """Сужает списки кандидатов, пока есть что сужать. wanted = факты, которые обязаны появиться в книге,
    limit = сколько карточек с меткой MARK можно на книгу, crowd = сколько лиц @имя.
    window > 0 = сцепка: карточка обязана найти опору в фактах window прошлых ячеек, см. support(). На это уходит почти всё время вопросов игроку
    и сборки книги, поэтому множества фактов здесь — целые числа, по биту на факт (Pack.mask(), поля «_имя» из ready()): «a входит в b» = «not a & ~b».
    Возвращает False, если какую-то ячейку уже нечем заполнить (тогда build откатывается)."""
    settled, needed, row = 0, pack.mask(wanted), sorted(dom)
    while True:
        size = sum(map(len, dom.values()))
        fixed = known = 0                                # решённые объекты: число битов «категория:id» и биты всех id тех же категорий
        for xs in dom.values():
            if len(xs) == 1:
                x = xs[0]
                if x['_ids'] & known & ~fixed:           # та же категория, а объект другой
                    return False
                fixed |= x['_ids']
                known |= x['_same']
        # самый скупой расклад: в каждой ячейке берём кандидата без метки, если он есть
        least = {s: min((x['marks'] for x in xs), default=0) for s, xs in dom.items()}
        spare = limit - sum(least.values())
        if spare < 0:
            return False
        for s in row:
            top = least[s] + spare
            dom[s] = [x for x in dom[s] if x['marks'] <= top]
        # персонажи, которые уже точно есть в книге: общие для всех кандидатов какой-нибудь ячейки
        cast = 0
        for xs in dom.values():
            if xs:
                common = -1
                for x in xs:
                    common &= x['_actors']
                cast |= common
        if cast.bit_count() > crowd:
            return False
        for s in row:
            dom[s] = [x for x in dom[s] if not x['_actors'] or (cast | x['_actors']).bit_count() <= crowd]
        lack = ~union((x for xs in dom.values() for x in xs), '_give')
        for s in row:                                    # вопрос, на который уже никто не ответит, открывать нельзя
            dom[s] = [x for x in dom[s] if not x['_answers'] & lack]
        if fixed != settled:                             # объект категории уже решён -> карточки с другим объектом лишние
            wrong = known & ~fixed
            for s in row:
                dom[s] = [x for x in dom[s] if not x['_ids'] & wrong]
        settled = facts = fixed
        taken = union((x for xs in dom.values() for x in xs), '_take')
        possible = present = 0                           # present = объекты каких категорий к шагу s уже могли появиться
        for s in row:                                    # вперёд: что вообще может быть готово к шагу s
            lack = ~possible
            xs = [x for x in dom[s] if not x['_need'] & lack and not x['_ban'] & facts]
            present |= union(xs, '_brings')
            dom[s] = xs = [x for x in xs if not x['_roles'] & ~present]    # текст называет того, кого в книге нет
            possible |= union(xs, '_give')
            if len(xs) == 1:                             # ячейка решена, её факты никто не снимет -> дальше они точно есть
                facts |= xs[0]['_give'] & ~taken
        for s in row:                                    # решённая ячейка уже дала свои факты: второй раз их давать нельзя (см. replay)
            if len(dom[s]) == 1:
                fresh = dom[s][0]['_once']
                for t in row:
                    if t != s:
                        dom[t] = [y for y in dom[t] if not fresh & y['_new']]
        for i, s in enumerate(row[1:] if window else [], 1):
            before = 0
            for p in row[max(0, i - window):i]:
                before |= union(dom[p], '_give')
            dom[s] = [x for x in dom[s] if x['free'] or x['_hold'] & before]
        later_need = later_take = 0
        for s in reversed(row):                          # назад: долгам и ружьям нужен тот, кто их закроет
            dom[s] = xs = [x for x in dom[s] if not x['_debts'] & ~later_take and not x['_guns'] & ~later_need]
            later_need |= union(xs, '_need')
            later_take |= union(xs, '_take')
        demands = [(needed, STEPS + 1, '_give', -1)]     # (факты, у какой ячейки, поле, до неё (-1) или после (1))
        for s in row:
            xs = dom[s]
            if not xs:
                return False
            if len(xs) == 1:
                x = xs[0]
                demands += [(x['_need'], s, '_give', -1), (x['_debts'], s, '_take', 1), (x['_guns'], s, '_need', 1), (x['_answers'], -1, '_give', 1)]
        has = {}                                         # (поле, ячейка) -> все факты её кандидатов; после сужения ячейки считаем заново
        for mask, at, key, side in demands:              # требование может закрыть только одна ячейка -> сузить его
            for fact in bits(mask):
                spots = []
                for s in row:
                    if (s - at) * side > 0:
                        if (key, s) not in has:
                            has[key, s] = union(dom[s], key)
                        if fact & has[key, s]:
                            spots.append(s)
                if not spots:
                    return False
                if len(spots) == 1:
                    s = spots[0]
                    less = [x for x in dom[s] if fact & x[key]]
                    if len(less) < len(dom[s]):
                        dom[s] = less
                        for k in ('_give', '_take', '_need'):
                            has.pop((k, s), None)
        if sum(map(len, dom.values())) == size:
            return True


def squeezed(pack, dom, wanted):
    """Ранний отсев для fill(). Если несколько обязательных фактов могут появиться только в одной и той же паре соседних ячеек, в ней должны найтись
    две карточки, которые дают их все и не мешают одна другой. Нет такой пары -> книги нет, и перебирать остальные ячейки незачем
    (без этой проверки перебор натыкался на это в самом конце, тысячи раз подряд).
    Проверяем только то, без чего книга точно невозможна, поэтому рабочий план сюда не попадает; всё остальное решают propagate() и replay().
    Вход: {шаг: кандидаты} после propagate() и обязательные факты. -> True, если собрать уже нельзя."""
    pairs, row = {}, sorted(dom)
    gives = {s: union(dom[s], '_give') for s in row}
    for fact in wanted:
        slots = [s for s in row if gives[s] & pack.mask([fact])]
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


def build(pack, chosen, seed=0, wear=None, plot=100, spark=50, uses=None, seen=(), skills=None, rounds=None, about=None):
    """Собирает книгу. chosen = выбор игрока {категория: id}; wear = износ {событие или факт: штраф} с полки,
    plot = навык Сюжет: сколько ячеек в книге; spark = Креативность: редкость слоя (Pack.layer); uses = как часто слой уже был;
    seen = сочетания («не_повторять» в [пакет]), которые брать нельзя.
    skills = остальные навыки автора {имя: уровень} (allowed()). rounds = сколько заходов из TRIES дать перебору (None = все), см. Shelf.fits().
    about = категория, объект которой обязан быть в книге, всё равно какой (Shelf.hint()).
    -> список экземпляров событий или None, если с таким выбором история не сходится."""
    rnd = random.Random(seed)
    for full in pack.layer(chosen, spark, rnd, uses or {}, pack.volume(plot)[0]):
        cards = assemble(pack, full, rnd, wear or {}, plot, seen, spark, skills, rounds, about)
        if cards:
            return cards
    return None


def alone(dom, must=frozenset()):
    """Правило «одно_из: а б в» в [пакет]: на книгу одно дополнительное (категория объекта или факт), чтобы читатель не следил за всем сразу.
    Как только в какой-то ячейке без него уже никак, карточки с любым другим дополнительным отпадают. Исключений нет: ответы игрока, которым нужны
    два, просто не предлагаются сразу оба, потому что варианты проверяет та же сборка (Shelf.fits()).
    Вход: {ячейка: карточки}; must = дополнительные, которых требуют сами ответы (см. assemble()). Выход: такой же словарь или None, если книги с этим правилом нет. Зовёт assemble()."""
    while True:
        fixed = set(must)
        for xs in dom.values():
            fixed |= frozenset.intersection(*[x['extra'] for x in xs])
        if len(fixed) > 1:
            return None
        less = {s: [x for x in xs if x['extra'] <= fixed] if fixed else xs for s, xs in dom.items()}
        if not all(less.values()):
            return None
        if all(len(less[s]) == len(dom[s]) for s in dom):
            return less
        dom = less


def assemble(pack, chosen, rnd, wear, plot, seen, spark=50, skills=None, rounds=None, about=None):
    """Одна сборка при уже подобранном слое: перебор с откатом (см. build)."""
    wanted = [f'{c}:{v}' for c, v in chosen.items()]
    unique = [[c for c in g.split() if not c.isdigit()] for g in pack.conf.get('не_повторять', '').split(',')]
    cat = pack.conf.get('слой', '').partition(' ')[0]
    if cat in chosen:                                    # условия слоя действуют на всю книгу
        o = pack.objects[cat][chosen[cat]]
        never = set(o.get('кроме', '').split())
        wanted += o.get(f'только.{pack.volume(plot)[0]}', o.get('только', '')).split()    # «только.<объём>» = в короткой книге просим меньше
    else:
        never = set()
    limit = int(pack.conf.get('предел_меток', STEPS))
    crowd = int(pack.conf.get('предел_лиц', 99)) - len(pack.conf.get('лица', '').split())
    window = int(pack.objects[cat][chosen[cat]].get('сцепка', 0)) if cat in chosen else 0    # слой просит, чтобы карточки вытекали одна из другой
    # Первое, общее для всех сужение списков — самая долгая часть сборки, а от жребия и износа не зависит. С одними ответами собираем по многу раз
    # (варианты вопроса, пробы Shelf.write()), поэтому готовые списки последних ROOTS выборов помним. False = с такими ответами книги нет.
    key = pack.volume(plot)[0], *sorted((skills or {}).items()), *sorted(chosen.items())
    if key not in pack.roots:
        dom = available(pack, chosen, plot, skills)
        dom = {s: [x for x in xs if not never & ({f'{c}:{v}' for c, v in x['cats'].items()} | x['give'])] for s, xs in dom.items()}
        dom = {s: [x for x in xs if len(x['extra']) < 2] for s, xs in dom.items()}      # сразу два дополнительных в одной карточке
        while len(pack.roots) >= ROOTS:
            del pack.roots[next(iter(pack.roots))]
        extra = pack.conf.get('одно_из', '').split()     # ответ игрока из этого списка сам и есть то единственное дополнительное
        must = {c for c in chosen if c in extra} | {f'{c}:{v}' for c, v in chosen.items() if f'{c}:{v}' in extra}
        dom = all(dom.values()) and alone(dom, must)
        pack.roots[key] = dom if dom and propagate(pack, dom, wanted, limit, crowd, window) else False
    pack.reach = set()
    dom = pack.roots[key]
    if not dom:
        return None
    bad = {k for k, v in wear.items() if v == BAN}       # запрещённые объекты: «категория:id» нет ни в одной карточке ни одной попытки
    if bad:
        dom = {s: [x for x in xs if not bad & ({f'{c}:{v}' for c, v in x['cats'].items()} | x['give'] | x['need'])] for s, xs in dom.items()}
        wear = {k: v for k, v in wear.items() if v != BAN}
    # «не_вместе: факт а б» у слоя: первый факт не уживается ни с одним из остальных (фраза держится на том, чего у этих нет)
    apart = pack.objects[cat][chosen[cat]].get('не_вместе', '').split() if cat in chosen else []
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
    pack.reach = None
    if about:                                            # ищем книги с объектом этой категории: по плану на каждую ячейку, которая может его принести
        base = dict(plans[-1])
        if bad and not propagate(pack, base, wanted, limit, crowd, window):    # с такими ответами книги нет вовсе
            pack.reach = set()
            return None
        having = {s: [x for x in xs if about in x['brings']] for s, xs in base.items()}
        pack.reach = {x['cats'].get(about) for xs in having.values() for x in xs}
        pack.reach = None if None in pack.reach else pack.reach      # None среди них = объект подбирают по свойству, годится многое
        share = {s: len(xs) / len(base[s]) for s, xs in having.items() if xs}      # где объект есть почти в каждой карточке, книга сойдётся легче всего
        plans = [{**base, s: having[s]} for s in sorted(share, key=lambda s: -share[s])]
        plans = plans[:1] if share and max(share.values()) == 1 else plans       # без него эту ячейку не заполнить: остальные планы — часть первого
        quick = 0
    pull = float(pack.conf.get('тяга_к_меткам', 0))
    crowd_cost = float(pack.conf.get('штраф_за_лицо', 0))
    tries = 0

    noise, salt, rare = {}, rnd.random(), pack.conf.get('по_редкости', '').split()
    marks = {}                                           # id(карточки) -> score(): за один заход он не меняется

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

    def fill(dom, order, narrow=True):                   # narrow=False: списки только что сужены
        nonlocal tries, late
        dom = alone(dom)
        if dom is None:
            return None
        if late or narrow and not propagate(pack, dom, wanted, limit, crowd, window) or squeezed(pack, dom, wanted):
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
            if pack.until and time.perf_counter() > pack.until:
                late = True                              # срок вопроса вышел: бросаем всё, про книгу так ничего и не узнали
                return None
            got = fill({**dom, s: [x]}, order[1:])
            if got:
                return got
        return None

    cut = late = False                                   # cut = бросали ли какой-нибудь перебор на полдороге, late = вышел ли срок вопроса (pack.until)
    for turn, dom in enumerate(plans):
        dom = dict(dom)
        if dom != pack.roots[key] and not propagate(pack, dom, wanted, limit, crowd, window):    # общее для всех заходов сужение делаем один раз
            continue
        for n, cap in enumerate([GLANCE] if about else (TRIES[:QUICK] if turn < quick else TRIES)[:rounds]):
            if pack.stop is not None:                    # Shelf.write() дал предел: проб не больше, чем до него осталось
                cap = min(cap, pack.stop - pack.spent)
                if cap <= 0:
                    return None
            tries, spread = 0, 1.5 + n                   # чем дольше не выходит, тем смелее отходим от любимых ходов
            noise.clear()
            marks.clear()
            got = fill(dict(dom), split_order(sorted(dom)), False)
            pack.spent += tries                          # счёт проб заменяет часы: на любой машине книга выйдет одна и та же
            if got:
                return got
            if late:
                pack.reach = None
                return None
            if tries <= cap:                             # перебрано всё: такой книги нет
                break
            cut = True
    if about and not cut:
        pack.reach = set()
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

    text = pack.fork(text, facts)
    for _ in range(4):                                   # фраза объекта может ссылаться на другую фразу
        text = pack.fork(re.sub(REF, phrase, text), facts)

    text = re.sub(r' {2,}', ' ', re.sub(ACTOR, '', text.replace(MARK, '')))

    def fork(m):                                         # буква-развилка без форм -> её текст (регистр не трогаем)
        conf = pack.letters[m[1]]
        return (conf['да'] if pack.holds(conf['если'], facts) else conf['нет']) if 'если' in conf else m[0]

    text = re.sub(r'\{(\w)\}', fork, text)

    def slot(m):
        after, letter, case, full, forms = m[1] or '', m[2], m[3] or ' ', m[4], m[5]
        conf = pack.letters[letter]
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
    brief = int(pack.conf.get('зачин_до', 999))          # фраза длиннее стольких слов начинается сразу с дела, без зачина
    for x in cards:
        facts = (facts - x['take']) | x['give']
        ids, text = {**by_letter, **x['bind']}, x['raw'].get(form) or x['text']
        if any(pack.phrase(r, ids, form) is None for r in re.findall(REF, text)):
            text = x['text']                             # какой-то фразы для этой подачи нет -> обычный текст карточки
        line = render(pack, text.replace(FIRST, '').strip(), ids, facts, form, plainer, trace)
        if FIRST in text and len(line.split()) <= brief:
            line = render(pack, text.replace(FIRST, starts[seed % len(starts)]).strip(), ids, facts, form, plainer, trace)
        lines.append(line)
    if trace:
        lines = [ease(l) for l in vary(pack, trace, whom, lines)]
    lines = follow(pack, ids_of(pack, cards), lines)
    lines = spoil(lines, style, seed, pack.sounds, calm=bool(extra))
    for n, (ident, front) in (extra or {}).items():
        joke = murmur(pack.objects['вставка'][ident]['текст'], style, f'{seed} {n}', pack.sounds, lines[n].isupper())
        lines[n] = f'{joke} {lines[n]}' if front else f'{lines[n]} {joke}'
    return lines


def follow(pack, ids, lines):
    """Карточка продолжает прошлую: имя в самом её начале становится местоимением, если последняя фраза перед ней была о нём же.
    Правило «подхват: категория он она оно» в [пакет] (слова по родам GENDERS); нет правила — строки не меняются.
    Меняем, только когда «он» понятен: в последней фразе это имя стоит в именительном падеже, а других лиц (категории «лица») нет.
    Дважды подряд не меняем: через карточку имя звучит снова. Вход и выход: готовые строки книги. Зовёт tell()."""
    cat, *words = pack.conf.get('подхват', '').split() or ['']
    if cat not in ids:
        return lines
    o, out, done = pack.objects[cat][ids[cat]], lines[:1], False
    name = o['имя'].split('|')[0]
    others = {f for c in pack.conf.get('лица', '').split() if c != cat and c in ids for f in pack.objects[c][ids[c]]['имя'].split('|')}
    for before, line in zip(lines, lines[1:]):
        last = re.split(r'(?<=[.!?])\s+', before.strip())[-1]
        said = set(re.findall(r'\w+', last))
        done = not done and name in said and not said & others and re.match(rf'{name}\b', line) is not None
        out.append(words[GENDERS.index(o['род'])].capitalize() + line[len(name):] if done else line)
    return out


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


class Pause(Exception):
    """Вопрос считали заранее и отпущенные сборки кончились: Shelf.fits() бросает, proto/bridge.py guess() ловит. Сделанное помнит Shelf.able."""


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
        self.proof = {}                                  # {under(ответы): (объекты книги, карточки), где они все} для каждого предложенного варианта, см. options()
        self.known = []                                  # ({категория: id}, карточки) каждой книги, собранной ради этого вопроса, см. proven()
        self.left = BUDGET                               # сколько ещё можно потратить на этот вопрос; заново его даёт fresh()
        self.paid = set()                                # за какие проверки fits() в этом вопросе уже взято из self.left
        self.hurry = None                                # сколько секунд можно искать ответы на вопрос. Часы ставит только страница (proto/bridge.py):
                                                         # без них вопросы одни и те же на любой машине, это нужно проверкам
        self.pause = None                                # сколько новых сборок можно до остановки Pause; None = сколько угодно, см. proto/bridge.py guess()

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

    def recent(self, cat, most=STEPS):
        """Объекты категории cat, которые «отдыхают»: группа «категория число» из «не_повторять», книги не дальше числа (и не дальше most) назад.
        -> множество id, пустое, если такой группы нет. Зовут options() (не предлагать) и echoes() (не повторять)."""
        groups = [g.split() for g in self.pack.conf.get('не_повторять', '').split(',')]
        near = max([int(g[1]) for g in groups if len(g) == 2 and g[0] == cat and g[1].isdigit()] or [0])
        return {b['ids'].get(cat) for b in self.past[-min(near, most):]} - {None} if near else set()

    def echoes(self, cards, asked):
        """Сколько отдыхающих объектов всё-таки попало в книгу: build() снимает запреты, когда с ними не сходится, а write() с этим числом поищет ещё.
        asked = категории, которые выбрал игрок: их не считаем. Вход: карточки. Зовёт write()."""
        return sum(ident in self.recent(cat, NEAR) for cat, ident in ids_of(self.pack, cards).items() if cat not in asked)

    def options(self, cat, chosen, count=None, hard=True, dice=None):
        """До count (если не сказано, «вариантов» в [пакет]) вариантов ответа на вопрос cat. Каждый вариант проверен: книга с ним точно собирается.
        Порядок желания — износ, редкость, жребий. Раньше брали ответы по этому порядку и под каждый искали книгу: упрямые (чаще всего предмет, для которого
        у черты нет хода) съедали секунды. Теперь наоборот: hint() собирает книгу, где ответ любой, желанные дешевле, и мы смотрим, какой в неё попал.
        Лишь если так набралось меньше ENOUGH, проверяем ответы по одному (fits()). Всё это ограничено self.left, см. BUDGET.
        hard=False: по одному не проверять, сколько набралось, столько и отдать (next_question() сначала пробует другие вопросы)."""
        rnd = self.rnd if dice is None else random.Random(dice)
        wear, out, table, count = self.wear(), [], self.pack.objects[cat], count or int(self.pack.conf.get('вариантов', 3))
        volume = self.pack.volume(self.plot)[0]
        table = {i: o for i, o in table.items() if volume in o.get('объём', volume).split() or not volume}
        table = {i: o for i, o in table.items() if all(k in o for k in self.pack.questions.get(cat, {}).get('нужно', '').split())}
        if self.past and cat == self.pack.conf.get('доля_родов', '').partition(' ')[0]:                    # семья отдыхает и в вопросе, не только в kind()
            table = self.resting(cat, table, count)
        tired = self.recent(cat, NEAR)                   # что было в самых последних книгах, не предлагаем, пока хватает другого
        fresh = {i: o for i, o in table.items() if i not in tired}
        table = fresh if len(fresh) >= count else table
        groups = {}                                      # варианты с общей «основой» — один ответ, какой именно, решает «вес»
        for ident, o in table.items():
            groups.setdefault(o.get('основа', ident), []).append(ident)
        names = [rnd.choices(g, [float(table[i].get('вес', 1)) for i in g])[0] if len(g) > 1 else g[0] for g in groups.values()]
        pool = sorted(names, key=lambda i: wear.get(f'{cat}:{i}', 0) + rnd.random() * 2
                      + self.pack.whim(cat, i, self.spark, rnd.random()) + self.pack.clash(chosen.get(self.pack.first), [f'{cat}:{i}']))
        # главный объект и его слой одни: книга есть у каждого, это держит check.py (cores()), при игроке проверять незачем
        # («род концов» игрока годится не всякому слою, тогда проверяем)
        if set(chosen) <= {self.pack.first} and not (chosen and self.only) and cat in (self.pack.first, self.pack.conf.get('слой', '').partition(' ')[0]):
            return [i for i in pool if self.pack.settle({**chosen, cat: i})][:count]
        full = {ident: self.pack.settle({**chosen, cat: ident}) for ident in pool}
        # чего в списке нет (другой вариант с той же «основой», семья прошлой книги), то и в книге не нужно
        push = {**{f'{cat}:{i}': BAN for i in self.pack.objects[cat]}, **{f'{cat}:{ident}': RANK * place for place, ident in enumerate(pool)}}
        reach, missed = None, 0
        self.known += [b for b in [self.proof.get(self.under(chosen))] if b]      # книга, которой доказали прошлый ответ игрока: одним ответом больше
        for turn in range(HINTS + 1):                    # собираем книги, где этот ответ любой: они сходятся почти всегда и готовить под них нечего
            out += [i for i in pool if i not in out and full[i] and self.proven(full[i])][:count - len(out)]
            if len(out) == count or self.left <= 0 or self.late() or turn == HINTS or missed > hard:
                break
            good, alive = self.hint(cat, chosen, push, out, turn)
            reach = alive if reach is None else reach    # какие ответы вообще возможны; остальных нет ни в одной карточке
            missed += not good
            if not good and alive == set():              # перебрано всё до конца: других ответов нет, по одному искать незачем
                reach = set()
                break
        for ident in pool if hard else ():               # мало -> проверяем по одному
            if len(out) >= min(ENOUGH, count) or self.late() or self.left <= -SPARE * (1 if len(out) > 1 else 2):     # один ответ — не выбор: ради второго ищем дольше
                break
            if ident not in out and full[ident] and (reach is None or ident in reach) and self.fits(full[ident])[0]:
                out.append(ident)
        for ident in out:
            self.proof[self.under(full[ident])] = next(b for b in self.known if all(b[0].get(c) == i for c, i in full[ident].items()))
        return sorted(out, key=pool.index)

    def resting(self, cat, table, count):
        """Убирает из ответов семьи объектов, которые ещё отдыхают («не_подряд» в [пакет]): те же карточки на одной полке не нужны и тогда, когда объект
        выбирает игрок. Объект с полем «свой_текст» (его фразы каждый раз даёт слой) отдыхает только одну книгу.
        Вход: table = {id: объект}, count = сколько ответов нужно. Если свободных меньше, отдых короче, но не меньше одной книги. Зовёт options()."""
        words, every = self.pack.conf.get('не_подряд', '').split(), self.pack.objects[cat]
        rest = int(dict(zip(words[::2], words[1::2])).get(self.pack.volume(self.plot)[0], 1))
        family = lambda i: every.get(i, {}).get('семья', i)
        past = [b['ids'].get(cat) for b in self.past]
        for n in range(max(rest, 1), 0, -1):
            tired = {family(i) for back, i in enumerate(reversed(past[-n:])) if not back or not every.get(i, {}).get('свой_текст')}
            free = {i: o for i, o in table.items() if family(i) not in tired}
            if len(free) >= count:
                break
        return free

    def idle(self):
        """Штраф объектам, которые отдыхают: {«категория:id»: FAR}. Штраф, а не запрет: если с ответами игрока другого нет, книга всё равно выйдет.
        Зовёт fits(): без этого готовые книги, собранные ради вопроса, приносили бы на полку одно и то же."""
        cat = self.pack.conf.get('доля_родов', '').partition(' ')[0]
        table = self.pack.objects.get(cat, {})
        free = self.resting(cat, table, 1) if self.past and cat else table
        same = {i for i in (b['ids'].get(cat) for b in self.past[-LONG:]) if not table.get(i, {}).get('свой_текст')}    # сам объект отдыхает дольше, чем его семья
        # то же для прочих отдыхающих категорий («категория число» в «не_повторять»): recent() отдаёт только книги не дальше NEAR
        names = [g[0] for g in map(str.split, self.pack.conf.get('не_повторять', '').split(',')) if len(g) == 2 and g[1].isdigit()]
        out = {f'{c}:{i}': FAR / 2 for c in names if c in self.pack.objects for i in sorted(self.recent(c, NEAR), key=str)}
        out.update({f'{cat}:{i}': FAR if i not in free else FAR / 2 for i in table if i not in free or i in same})
        # род, которого на полке уже хватает, тоже уступает: иначе доли из kind() держались бы только у книг, собранных после вопросов
        _, field, lack = self.lack()
        for i, o in table.items() if self.past and any(lack.values()) else ():
            if not lack.get(o.get(field)):
                out[f'{cat}:{i}'] = out.get(f'{cat}:{i}', 0) + FAR / 2
        return out

    def late(self):
        """Вышел ли срок вопроса. Срок ставит ask() (hurry), продлевает surely(). После него новых книг не собираем: отдаём, что нашли.
        Зовут options(), fits(), next_question(), ask()."""
        return bool(self.pack.until) and time.perf_counter() > self.pack.until

    def proven(self, chosen):
        """Есть ли среди книг, собранных ради этого вопроса, такая, где есть все эти ответы. Вход: {категория: id}. Зовёт options()."""
        return any(all(b.get(c) == i for c, i in chosen.items()) for b, _ in self.known)

    def hint(self, cat, chosen, push, out, turn):
        """Собирает книгу с ответами chosen, где категория cat есть, но любая, кроме уже найденных out. push = штрафы, чтобы желанные ответы выпадали
        первыми, turn = который раз подряд (это и зерно). Книга попадает в self.known. -> то же, что fits(). Зовёт options()."""
        return self.fits(dict(chosen), cat, {**push, **{f'{cat}:{i}': BAN for i in out}}, turn)

    def fresh(self):
        """Новый вопрос: полный запас сборок и ни одной книги про запас. Книги прошлых вопросов нарочно забываем: иначе варианты зависели бы от того,
        что успели посчитать заранее (proto/bridge.py guess()). Зовут ask() и auto()."""
        self.left, self.known, self.paid = BUDGET, [], set()

    def fits(self, chosen, about=None, push={}, turn=0):
        """Есть ли хоть одна книга с такими ответами. Проверка — настоящая сборка, на неё уходит почти всё время вопросов, поэтому ответ помним:
        сборка идёт с постоянным зерном и без износа полки, значит, от прошлых книг он почти не зависит (только от того, какие объекты отдыхают, idle()).
        Даём перебору только первые ASKED заходов: тугой ответ проще не предлагать, чем ждать его проверки, у write() заходов больше.
        Вход: {категория: id}; about, push и turn — для hint(): какая категория обязана быть в книге, штрафы объектам и зерно. Выход: (собирается ли, какие id категории about
        вообще возможны при таких ответах; None = любые, пусто = перебрали всё, таких книг больше нет).
        Каждая сборка, и новая и вспомненная, вычитается из self.left: поэтому вопрос, начатый заранее по кускам (Pause), выйдет таким же. Зовут options() и hint()."""
        push = {**self.idle(), **push}                   # эта книга часто и становится готовой (proof), поэтому отдых нужен уже здесь
        key = self.under(chosen), self.spark, about, tuple(push.items()), turn
        if key not in self.able:
            if self.pause == 0:
                raise Pause
            if self.late():
                return False, None
            self.pause = self.pause and self.pause - 1
            before = self.pack.spent
            cards = build(self.pack, chosen, turn, wear={**push, **self.bans()}, plot=self.plot, spark=self.spark, skills=self.skills, rounds=ASKED, about=about)
            if not cards and self.late():                # не «книги нет», а «не успели»: такое не запоминаем
                return False, None
            self.able[key] = cards and (ids_of(self.pack, cards), cards), self.pack.spent - before + START, self.pack.reach
        book, price, reach = self.able[key]
        if key not in self.paid:                         # второй раз за тот же вопрос — даром: ответ уже лежит готовый
            self.paid.add(key)
            self.left -= price
        if book:
            self.known.append(book)
        return bool(book), reach

    def under(self, chosen):
        """Ключ для памяти о сборках: ответы и то, от чего зависит, есть ли такая книга (объём, навыки, род концов). Зовут fits(), options(), _write()."""
        return self.pack.volume(self.plot)[0], self.only, *sorted((self.skills or {}).items()), frozenset(chosen.items())

    def next_question(self, asked, chosen, need=3, names=None):
        """Какой вопрос задать следующим и варианты к нему. asked = уже заданные категории.
        Третий вопрос берётся из then() второго, поэтому вопросы идут в порядке самой истории. О чём спрашивали в последних PAIRS книгах,
        спрашиваем реже, а ту же пару вопросов не повторяем, пока есть другие."""
        if not asked:
            return self.pack.first, self.options(self.pack.first, chosen)
        chosen, best = self.pack.settle(chosen), (None, [])
        names = self.order(asked, chosen) if names is None else names
        dice = {n: self.rnd.getrandbits(64) for n in names}      # на втором круге порядок желания тот же, и сборки первого круга пригодятся
        for hard in (False, True):                       # второй круг — если ни у одного вопроса ответов не набралось легко
            for n in names:
                opts = self.options(n, chosen, hard=hard, dice=dice[n])
                if len(opts) >= need:
                    return n, opts
                if len(opts) > len(best[1]):
                    best = (n, opts)
                if self.late() and len(best[1]) > 1:     # двух ответов хватает для выбора, ждать третьего некогда
                    return best
        return best if len(best[1]) > 1 else max([best, *((n, self.gleaned(n, chosen)) for n in names)], key=lambda b: len(b[1]))

    def gleaned(self, cat, chosen):
        """Варианты ответа на вопрос cat из книг, которые уже собраны ради других вопросов: ничего нового не строим, поэтому даром. Нужны, когда запас
        кончился, а выбирать не из чего. Вход: категория и ответы игрока. Выход: id, не больше «вариантов». Зовёт next_question()."""
        need, out = self.pack.questions.get(cat, {}).get('нужно', '').split(), []
        for b, _ in self.known:
            i = b.get(cat)
            full = i and i not in out and all(k in self.pack.objects[cat][i] for k in need) and self.pack.settle({**chosen, cat: i})
            if full and self.proven(full):
                out.append(i)
                self.proof[self.under(full)] = next(k for k in self.known if all(k[0].get(c) == v for c, v in full.items()))
        return out[:int(self.pack.conf.get('вариантов', 3))]

    def surely(self, asked, chosen, names=None):
        """next_question(), но без пустого ответа: запас кончился, а вариантов ни одного — лучше подождать, чем остаться без вопроса. Зовут ask() и auto()."""
        cat, opts = self.next_question(asked, chosen, names=names)
        if self.late() and len(opts) < 2:                # срок вышел раньше, чем набрался выбор: ещё немного времени
            self.pack.until = time.perf_counter() + self.hurry * MORE
            cat, opts = max((cat, opts), self.next_question(asked, chosen, names=names), key=lambda q: len(q[1]))
        if not opts:
            self.left, self.pack.until = math.inf, None
            cat, opts = self.next_question(asked, chosen, 1, names)
        if len(opts) < 2 and asked and names is None:    # выбирать не из чего: спрашиваем о том, что идёт в истории не сразу следом (then() это не предлагает)
            volume, known = self.pack.volume(self.plot)[0], self.pack.settle(chosen)
            self.left = max(self.left, BUDGET // 2)          # запас к этому месту обычно весь потрачен
            rest = [n for n, q in self.pack.questions.items() if n not in known and n not in asked and volume in q.get('объём', volume).split()]
            cat, opts = max((cat, opts), *((n, self.options(n, known) or []) for n in rest), key=lambda q: len(q[1]))
        return cat, opts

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
        self.fresh()
        self.pack.until = time.perf_counter() + self.hurry if self.hurry else None
        try:
            return self._ask(picks)
        finally:
            self.pack.until = None                       # книгу write() собирает уже без часов

    def _ask(self, picks):
        """ask() без часов. Когда срок вышел, вместо вопроса с готовым слоем спрашиваем про сам слой: его ответы проверять не надо, они есть сразу."""
        chosen, asked = {c: i for c, i, *_ in picks}, [c for c, _, *own in picks if not any(own)]
        layer = self.pack.conf.get('слой', '').partition(' ')[0]
        if len(asked) != 1 or layer in chosen or layer not in self.pack.questions:
            cat, opts = self.surely(asked, chosen)
            return cat, opts, None
        names = self.order(asked, chosen)
        if names[0] != layer:                            # слой тянем раньше вопроса: с ним проверка вариантов в разы короче, чем с любым из возможных
            rest = [n for n in names if n != layer]
            for ident in self.options(layer, chosen, 2):
                cat, opts = self.next_question(asked, {**chosen, layer: ident}, names=rest)
                if len(opts) >= (2 if self.late() else 3):
                    return cat, opts, (layer, ident)
                if self.late():
                    break
        cat, opts = self.surely(asked, chosen, [layer, *names])
        return cat, opts, None

    def common(self, cards):
        """Сколько карточек книги уже было в одной из последних книг полки: наибольшее число и сами карточки (faces()).
        Книга с тем же слоем узнаётся сильнее: её карточки весят больше (третье число «предел_общих»)."""
        own, (near, heavy) = set(faces(self.pack, cards)), map(int, self.pack.conf.get('предел_общих', '0 0 1').split()[1:])
        cat, ids, best = self.pack.conf.get('слой', '').partition(' ')[0], ids_of(self.pack, cards), (0, [])
        for b in self.past[-near:] if near else []:
            same = sorted(own & set(b.get('faces', [])))
            best = max(best, (len(same) * (heavy if cat in ids and b['ids'].get(cat) == ids[cat] else 1), same))
        return best

    def heavy(self, cards):
        """Насколько книга перегружена: 0, если слов не больше «предел_слов» из [пакет] («объём число …»), иначе больше «предел_общих»: такую книгу write() не берёт
        сразу, а ищет другую. Каждые начатые OVER лишних слов = ещё единица.
        Меряем текст без ошибок и вставок рассказчика: они зависят от Стиля, а не от того, сколько в книге событий.
        Вход: карточки книги. Зовёт write(): складывает с числом повторов, поэтому перегруженная проигрывает простой с теми же повторами."""
        limits = self.pack.conf.get('предел_слов', '').split()
        most = dict(zip(limits[::2], map(int, limits[1::2]))).get(self.pack.volume(self.plot)[0])
        if not most:
            return 0
        extra = sum(len(line.split()) for line in tell(self.pack, cards, 100, skills=self.skills)) - most
        return 0 if extra <= 0 else int(self.pack.conf.get('предел_общих', '0').split()[0]) + (extra - 1) // OVER + 1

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
        self.pack.stop = start + HURRY if self.under(dict(picks)) in self.proof else None    # дальше берём готовую книгу, см. _write()
        for _ in range(AGAIN):
            cards = self._write(picks, push, seen)
            if cards is None:
                break
            same = self.common(cards)
            if any(push.get(f'{c}:{i}', 0) >= 2 * FAR for c, i in ids_of(self.pack, cards).items()):
                same = (same[0] + STEPS, same[1])        # объект прошлой книги (kind()) всё-таки пролез: такая книга хуже любой другой, пробуем ещё
            same = (same[0] + self.heavy(cards) + (limit + 1) * self.echoes(cards, asked), same[1])
            stale += 1
            if best is None or same[0] < best[0][0]:
                best, stale = (same, cards), 0
            if same[0] <= limit or stale == STALE or self.pack.spent - start > PATIENCE:
                break
            for x, face in zip(cards, faces(self.pack, cards)):    # следующая проба идёт другим путём: повторившиеся карточки берём
                push[tag(x)] = push.get(tag(x), 0) + (4 if face in same[1] else 1.5)    # намного неохотнее, остальные немного
        self.pack.stop = None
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

    def lack(self):
        """Каких родов («доля_родов» в [пакет]) на полке не хватает. Выход: (категория, поле рода, {род: скольких книг не хватает за последние KINDS;
        0 = хватает}); последнее пусто, если для этого объёма долей нет. Зовут kind() (жребий для новой книги) и idle() (книги ради вопросов)."""
        head, *rows = [r.strip() for r in self.pack.conf.get('доля_родов', '').split('|')]
        cat, _, field = head.partition(' ')
        volume = self.pack.volume(self.plot)[0]
        row = [self.only, '1'] if self.only else next((r.partition(':')[2].split() for r in rows if r.partition(':')[0] == volume), None)
        if not row:
            return cat, field, {}
        table, share = self.pack.objects[cat], dict(zip(row[::2], map(float, row[1::2])))
        past = [table.get(b['ids'].get(cat), {}).get(field) for b in self.past if b.get('объём') == volume][-KINDS:]
        whole = sum(share.values())
        return cat, field, {k: max(0.0, v / whole * (len(past) + 1) - past.count(k)) for k, v in share.items()}

    def kind(self, picks):
        """Какого рода объект нужен этой книге, чтобы на полке держались доли из «доля_родов» в [пакет]:
        «категория поле | объём: значение число значение число | …» (например, грустных концов 4 из 10 в самых длинных книгах).
        Жребий с поправкой: чего за последние KINDS книг того же объёма не хватает, то и вероятнее; чего уже с избытком, не выпадает.
        Вход: picks — выбор книги (список пар). Выход: {«категория:id»: штраф} для всех объектов другого рода, это стартовый износ в write().
        Штраф, а не запрет: если с выбором игрока книга такого рода не сходится, соберётся другая. Объект выбрал сам игрок — пусто."""
        cat, field, lack = self.lack()
        if not lack or cat in dict(picks):
            return {}
        table, volume = self.pack.objects[cat], self.pack.volume(self.plot)[0]
        # «не_подряд: объём число …»: семьи объектов из стольких последних книг полки отдыхают (нет поля «семья» = сам себе семья).
        # Род, где свободных нет, жребия не тянет; если нужному роду не хватает свободных, срок отдыха короче, но не меньше одной книги.
        words = self.pack.conf.get('не_подряд', '').split()
        rest = int(dict(zip(words[::2], words[1::2])).get(volume, 0))
        family = lambda i: table.get(i, {}).get('семья', i)
        last = [family(b['ids'].get(cat)) for b in self.past]
        last = [f if n >= len(last) - 1 or not table.get(f, {}).get('свой_текст') else None for n, f in enumerate(last)]    # см. resting()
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
            cards = build(self.pack, chosen, self.rnd.getrandbits(64), {**self.wear(), **push, **self.bans()}, self.plot, self.spark, self.uses(), set(seen), self.skills, PROVEN if self.under(chosen) in self.proof else None)
            if cards or not seen:
                break
            del seen[:len(seen) // 2 + 1]
        # износ полки меняет порядок перебора, и лимит попыток изредка кончается раньше. Тогда берём саму книгу,
        # которой options() проверил ответ игрока (self.proof): предложенный выбор обязан дать книгу, и искать её второй раз незачем
        proof = self.proof.get(self.under(chosen))
        return cards or proof and proof[1] or build(self.pack, chosen, wear=self.bans(), plot=self.plot, spark=self.spark, skills=self.skills)

    def auto(self):
        """Книга с игроком-наугад: три вопроса, случайные ответы. -> (picks, карточки, строки)"""
        picks, asked = [], []
        for _ in range(3):
            self.fresh()
            cat, opts = self.surely(asked, dict(picks))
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
