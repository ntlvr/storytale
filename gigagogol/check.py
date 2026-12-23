"""Проверка GigaGogol. Ничего не меняет, только печатает отчёт. Запуск:
  python3 check.py стержни   — только книги на стержне (их показывает прототип), около двух минут: функция cores();
  python3 check.py стержни 1/3 — только первая треть черт; три такие части разом идут втрое быстрее;
  python3 check.py           — всё; перебор — ещё и полный перебор выборов игрока (очень долго).
Если добавить путь к папке пакета, проверим её: удобно для копии с новыми данными.
Что проверяет:
  1 core_is_clean  — в engine.py нет ни одного id, имени или категории из пакетов;
  2 второй пакет   — то же ядро собирает книги другого жанра;
  3 every_choice   — любой вариант, который можно предложить игроку, даёт книгу; вопросов всегда хватает;
  9 one_life       — полка из 50 книг при разной Креативности: повторы сочетаний;
  6 memory         — похожи ли соседние книги глазами читателя;  7 one_skill — короткие книги новичка и середняка;
  4 shelves        — полки по 10 книг подряд: повторы, лимиты слов, судьбы лиц, пустые подстановки."""
import json
import random
import re
import sys
import tempfile
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from engine import annotate, Pack, Shelf, available, build, ids_of, render, replay, tell, STEPS, loose

ROOT = Path(__file__).parent
FANTASY = Pack(next((a for a in sys.argv[1:] if Path(a).is_dir()), ROOT / 'packs' / 'fantasy'))
MEAN = 14                        # книги на стержне (cores()): сколько слов в карточке в среднем. Предел одной карточки задаёт пакет (Pack.ceiling())
OVER = 3                         # на столько готовая карточка может быть длиннее предела: зачин и падежи добавляются уже при рассказе
MAX_WORDS, MAX_EDGE = 21, 30        # слов в карточке; во вступлении и эпилоге больше (просьба PV)
SHELVES, BOOKS = 40, 10


def core_is_clean():
    """Слова ядра (с комментариями) против id, категорий и имён всех пакетов. -> найденные совпадения."""
    core = set(re.findall(r'[а-яё_]+', (ROOT / 'engine.py').read_text(encoding='utf-8').lower()))
    words = set()
    for folder in (ROOT / 'packs').iterdir():
        p = Pack(folder)
        words |= set(p.events) | set(p.questions)
        for cat, table in p.objects.items():
            words.add(cat)
            for ident, o in table.items():
                words |= {ident} | {w.lower() for w in re.findall(r'[А-Яа-яё]{3,}', o.get('имя', '') + ' ' + o.get('полное', ''))}
        words |= {f.partition(':')[0] for x in p.templates for f in x['need'] | x['give']}
    # долг, ружьё, вопрос и ответ — префиксы языка ядра, вид — поле события, кроме — поле запрета (и падеж имени Кром); ключ и книга — слова о самом генераторе, хотя такие вещи тоже бывают
    return sorted((core & words) - {'долг', 'ружьё', 'вопрос', 'ответ', 'кроме', 'проще', 'вместо', 'вставка', 'ход', 'зачем', 'вид', 'ключ', 'книга', 'книге', 'книги', 'книгу', 'книгой'})


def gaps():
    """Чего не хватает характерам (секции [герой …]) и типам сцен. -> список «кто: чего нет»."""
    out, obj = [], FANTASY.objects
    for h, o in obj['герой'].items():
        own = [d for d in obj['мечта'].values() if h in d['чья'].split()]
        if own and all('сцепка' in d for d in own):      # у характера только стержни: фразы обычных книг ему не нужны
            continue
        miss = [k for k in ('имя', 'род', 'ярлык', 'кратко.беда', 'реакция') if k not in o]
        miss += ['с_вещью'] if 'с_вещью' not in o and 'бесстрашный' not in o.get('факты', '') else []
        miss += ['мечты'] if not any(h in d['чья'].split() for d in obj['мечта'].values()) else []
        miss += [f'сцена.{k} или ход.{c["тип"]}' for k, c in obj['сцена'].items()    # сцена без типа (сон, загадка) просто не выпадет
                 if f'сцена.{k}' not in o and c['тип'] and f'ход.{c["тип"]}' not in o]
        miss += [f'{part}: {n}, нужно {least}' for part, least in (('отказ', 3),)
                 if (n := sum(f'{part}.{k}' in o for k in obj[part])) < least]
        out += [f'{h}: {m}' for m in miss]
    for name, o in obj['мечта'].items():
        if 'сцепка' in o:                                # стержень: на каждый конец нужна вся тройка фраз
            miss = [k for k in ['черта', 'клятва', 'согласие'] + [f'согласие.{b}' for b in obj['беда'] if 'о_герое' in obj['беда'][b]] if k not in o]
            miss += ['согласие.отказ'] if 'отказ' in o and 'согласие.отказ' not in o else []    # отказ назвал причину: согласие обязано на неё ответить
            free = o.get('за_награду', '').split()        # у этих концов повод (карточка 10) общий, своя фраза не нужна
            miss += [f'{p}.{k}' for k in obj['конец'] if f'просьба.{k}' in o for p in ('награда', 'судьба') if f'{p}.{k}' not in o and not (p == 'награда' and k in free)]
            miss += [f'просьба.{k}' for k in free if f'просьба.{k}' not in o]
            # у новичка помощника в книге нет, а конец «за_награду» он получить может: помощника (буква П) в нём не называем, иначе книга не допишется
            miss += [f'{p}.{k} называет помощника' for k in free for p in ('просьба', 'судьба') if '{П' in o.get(f'{p}.{k}', '')]
            out += [f'стержень {name}: {m}' for m in miss]
            continue
        miss = [k for k in ('редкость', 'начало', 'кратко.начало') if k not in o]
        for k in (k for k, c in obj['конец'].items() if 'только' not in c):    # у каждого конца есть готовый финал, ответ на мечту или запрет
            answers = [i for i in obj['исход'] if k in o.get(f'концы.{i}', '').split() and f'ответ.{i}' in o]
            if f'конец.{k}' not in o and not answers and 'финал' not in obj['конец'][k] and f'конец:{k}' not in o.get('кроме', '').split():
                miss.append(f'конец.{k}')
            # готовый финал обязан ответить на желание из карточки 1: ищем корни из поля «желание»
            if f'конец.{k}' in o and not re.search(o.get('желание', '$^'), o[f'конец.{k}'].lower()):
                miss.append(f'конец.{k} не отвечает на желание')
        out += [f'мечта {name}: {m}' for m in miss]
    return out


def from_nowhere(cards):
    """После кульминации (ячейка 8) в книге не должно быть ничего нового. Смотрим на условия, а не на слова:
    объект, лицо или основание поворота («откуда») обязаны появиться в ячейках 1–8. -> список нарушений.
    Лицо @x знакомо и тогда, когда о нём говорил факт вида «категория:x» (беда:принцесса -> @принцесса).
    Зовут main и one_skill (кроме книг новичка: у него ячеек для подготовки нет, концы простые)."""
    known, faces, out = set(), set(), []
    for x in cards:
        if x['step'] <= 8:
            known |= x['give']
            faces |= x['actors'] | {f.partition(':')[2] for f in x['give']}
        elif x['step'] < STEPS:
            new = {f'{c}:{v}' for c, v in x['cats'].items() if c in FANTASY.objects} - known
            new |= {'@' + a for a in x['actors'] - faces} | (x['origin'] - known)
            if x['step'] == 10 and not x['origin']:
                new.add('нет поля «откуда»')
            out += [f"{x['step']} {x['id']}: из ниоткуда {n}" for n in new]
    return out


def props(cards, lines):
    """Предмет в ходе героя (карточка 8) не берётся из ниоткуда: он назван в 1–7, стоит на месте сцены или положен герою
    (поля «реквизит» сцены и героя, список корней «предметы» в [пакет]). Книга мастера и середняка. -> список нарушений."""
    ids = ids_of(FANTASY, cards)
    n = next(i for i, x in enumerate(cards) if x['step'] == 8)
    before, now = ' '.join(lines[:n]).lower(), lines[n].lower()
    ok = set(FANTASY.objects['сцена'][ids['сцена']].get('реквизит', '').split())
    for pair in FANTASY.objects['герой'][ids['герой']].get('реквизит', '').split():
        root, _, clues = pair.partition('=')
        if re.search(r'\b(' + clues + ')', before + ' ' + FANTASY.label('герой', ids['герой']).lower()):
            ok.add(root)
    return [f"8 {ids['герой']} {ids['сцена']}: «{r}…» раньше не назван" for r in FANTASY.conf['предметы'].split()
            if r not in ok and re.search(r'\b' + r, now) and not re.search(r'\b' + r, before)]


def speech():
    """Прямой речи в карточках нет (PV 2026-12-22): ни одной кавычки в данных жанра, кроме комментариев и вставок слабого автора (ему можно). -> список строк."""
    return [f'{f.name}:{n}' for f in sorted((ROOT / 'packs' / 'fantasy').glob('*.txt')) if f.name not in ('control.txt', 'etalon.txt', 'asides.txt')
            for n, l in enumerate(f.read_text(encoding='utf-8').split('\n'), 1) if l[:1] != '#' and re.search('[«»]', l)]


def twins(cat):
    """Объекты, которые для сборки неотличимы (вещи с одинаковыми возможностями, запретами и тоном) -> по одному из каждой группы.
    Сами вещи проверяет things(). Нужен one_hero, чтобы не перебирать сотни вещей в парах."""
    seen, table = {}, FANTASY.objects[cat]
    for i, o in table.items():
        if all(k in o for k in FANTASY.questions.get(cat, {}).get('нужно', '').split()):
            seen.setdefault(('ход' in o, 'ворота' in o, o.get('кроме'), o.get('только'), o.get('тон')) if 'главное' in o else i, i)
    return list(seen.values())


def one_hero(hero):
    """Все пары ответов для одного героя. -> (проверено, несходящиеся одиночные, вопросы, где меньше 3 вариантов)"""
    p, n, dead, thin = FANTASY, 0, [], []
    for q2, conf in p.questions.items():
        good = []
        for a in twins(q2):
            n += 1
            (good if build(p, {'герой': hero, q2: a}) else dead).append(a if False else (hero, q2, a))
        if len(good) < 3:
            thin.append((hero, q2, len(good)))
        for _, _, a in good:
            sizes = []
            for q3 in p.then(q2):
                n += len(twins(q3))
                sizes.append(sum(bool(build(p, {'герой': hero, q2: a, q3: b})) for b in twins(q3)))
            if sum(s >= 3 for s in sizes) < 2:          # нужно два полных вопроса: один может быть занят прошлой книгой
                thin.append((hero, q2, a, sizes))
    return n, dead, thin


def one_shelf(seed):
    """Полка из BOOKS книг. -> список (выбор, карточки, строки)"""
    s = Shelf(FANTASY, seed)
    return [s.auto() for _ in range(BOOKS)]


def one_skill(job):
    """Полка автора с навыком Сюжет. job = (навык, seed). -> (карточки, строки) по книгам + ошибки."""
    plot, seed = job
    s, out, bad = Shelf(FANTASY, seed, plot, plot), [], []
    for _ in range(BOOKS):
        picks, cards, lines = s.auto()
        if cards is None:
            bad.append(f'не собралась {picks}')
            continue
        bad += replay(cards, [f'{c}:{v}' for c, v in picks])
        bad += from_nowhere(cards) + props(cards, tell(FANTASY, cards)) if len(cards) > 6 else []
        clean = tell(FANTASY, cards)
        for style in (0, 30, 100):                       # сноски: каждый названный по имени объект книги помечен хотя бы раз
            marked = {c for row in annotate(FANTASY, cards, tell(FANTASY, cards, style)) for *_, c, _ in row}
            bad += [f'сноска: {c} не помечен(а) при Стиле {style}' for c in ('герой', 'враг', 'помощник', 'вещь', 'форма') if c in ids_of(FANTASY, cards) and c not in marked]
        bad += [l for l in tell(FANTASY, cards, 0) if re.search(r'[{}<>|]', l)]
        bad += [l for l in clean if re.search(r'[{}<>|]', l)]
        ids = ids_of(FANTASY, cards)
        if 'помощник' in ids and ids['конец'] != 'все_умерли' and FANTASY.objects['помощник'][ids['помощник']]['имя'][:2] not in clean[-1] + clean[-2]:
            bad.append('помощник пропал: ' + clean[-1])
        out.append((cards, clean, lines))
    return plot, out, bad


def one_author(job):
    """Навыки сверх Сюжета и Стиля: job = (имя, уровень, Сюжет). Пять книг подряд. -> (job, что пошло не так, победы словом)."""
    name, level, plot = job
    s, bad, words = Shelf(FANTASY, 7, plot, 100, skills={name: level}), [], 0
    for _ in range(5):
        picks, cards, lines = s.auto()
        if not cards:
            bad.append(f'не собралась {picks}')
            continue
        bad += replay(cards, []) + from_nowhere(cards) + [l for l in lines if re.search(r'[{}<>|]|  ', l)]
        words += any(x['raw'].get('навык', '').startswith('диалоги') for x in cards)
    return job, bad, words


def things(books):
    """Вещи пакета: каждую ставим в каждую фразу, где она может оказаться, и смотрим, что не осталось дыр.
    Печатает, сколько вещей подключено и сколько попало в книги. -> список ошибок."""
    items, bad, seats = FANTASY.objects['вещь'], [], Counter()
    main = {i: o for i, o in items.items() if 'главное' in o}
    for i, o in main.items():
        if o['главное'] not in FANTASY.objects['свойство']:
            bad.append(f'{i}: нет свойства {o["главное"]} в словаре')
        bad += [f'{i}: нет поля {k}' for k in ('имя', 'полное', 'род', 'надпись', 'жест') if k not in o]
        bad += [f'{i}: в «{k}» {len(o[k].split("|"))} падежей' for k in ('имя', 'полное') if k in o and len(o[k].split('|')) != 6]
    for x in {(x['id']): x for x in FANTASY.templates if x['asks']}.values():     # фраза события + вещь -> готовый текст
        for i in main:
            if FANTASY.suits('Ж', i, x['asks'], x['need'] | x['give'] | {'враг:вальд'}, [x['text']]):
                seats[i] += x['id'].startswith('ход_') or 'вещью' in x['id']
                for who, foe in (('финн', 'вальд'), ('зикка', 'сельва')):
                    ids = {'Г': who, 'В': foe, 'П': 'лир', 'Б': 'лёд', 'М': 'лес', 'С': 'дуэль', **x['bind'], 'Ж': i}
                    t = render(FANTASY, x['text'], ids, set())
                    if re.search(r'[{}<>|]', t):
                        bad.append(f'{i} в {x["id"]}: {t}')
    idle = [i for i in main if not seats[i]]
    used = Counter(ids_of(FANTASY, b[1]).get('вещь') for b in books)
    solved, n = sum(b[1][7]['id'] == 'ход_вещью' for b in books), len(books)
    print(f'8. Вещей в пакете {len(items)}, решающих {len(main)}, из них без дела: {idle or "нет"}')
    print(f'   в книгах: с вещью {(n - used[None]) * 100 // n} %, вещь решает кульминацию {solved * 100 // n} %, разных вещей {len(used) - (None in used)}')
    print('   ошибки вещей:', bad[:20] or 'нет')
    return bad


def one_life(job):
    """Полка из 50 книг одного игрока. job = (Креативность, seed). -> числа о повторах (пункт 9)."""
    spark, seed = job
    s = Shelf(FANTASY, seed, 100, 100, spark)
    books = [s.auto() for _ in range(50)]
    s = Shelf(FANTASY, seed, 100, 100, spark, json.loads(json.dumps(s.past)))    # память пережила сохранение игры
    combos = Counter(tuple(b['ids'].get(c) for c in FANTASY.conf['не_повторять'].split(',')[0].split()) for b in s.past)
    seen = [looks(b[1]) for b in books]
    near = [len(a & b) for a, b in zip(seen, seen[1:])]
    far = [max(len(a & b) for b in seen[:i]) for i, a in enumerate(seen) if i]
    rare = Counter(FANTASY.objects['мечта'][b['ids']['мечта']]['редкость'] for b in s.past)
    bad = [e for p, c, _ in books for e in (replay(c, []) + from_nowhere(c) + props(c, tell(FANTASY, c)) if c else [f'не собралась {p}'])]
    return spark, sum(v - 1 for v in combos.values()), near, far, rare, len(json.dumps(s.past)), bad


def lives(rows):
    """Печатает пункт 9 по Креативности. -> ошибки"""
    for spark in sorted({r[0] for r in rows}):
        mine = [r for r in rows if r[0] == spark]
        near, far = [x for r in mine for x in r[2]], [x for r in mine for x in r[3]]
        rare = sum((r[4] for r in mine), Counter())
        print(f'9. 50 книг подряд, Креативность {spark}: повторов сочетания {sum(r[1] for r in mine)} на {50 * len(mine)} книг,'
              f' похожих карточек с прошлой книгой {sum(near) / len(near):.2f} (макс. {max(near)}), с самой похожей на полке {sum(far) / len(far):.1f} (макс. {max(far)}) из 11,'
              f' мечты по редкости {dict(sorted(rare.items()))}, память {max(r[5] for r in mine) // 1024} КБ')
    return [e for r in rows for e in r[6]]


def looks(cards):
    """Карточки глазами читателя -> {(ячейка, чем она похожа на другие)}. Имя помощника и место не спасают от
    ощущения повтора, поэтому сравниваем вид хода и беду, отказ, сцену, врага, конец. Ячейку 1 не берём: героя выбирает игрок."""
    ids = ids_of(FANTASY, cards)
    out = set()
    for x in cards[1:]:
        s = x['step']
        what = {2: ids['беда'], 3: ids.get('отказ'), 5: ids.get('место'), 7: ids['сцена'], 8: (ids['сцена'], ids['герой'], x['id']),
                9: ids['враг'], 12: ids['конец']}.get(s, x['kind'] or x['id'])
        out.add((s, what))
    return out


def memory(shelves):
    """Насколько похожи соседние книги и какие ячейки повторяются чаще других."""
    near, second, spots = [], [], Counter()
    for sh in shelves:
        seen = [looks(b[1]) for b in sh]
        for a, b in zip(seen, seen[1:]):
            near.append(len(a & b))
            spots.update(s for s, _ in a & b)
        second += [len(a & b) for a, b in zip(seen, seen[2:])]
    n = len(near)
    print(f'6. Похожих карточек у соседних книг: в среднем {sum(near) / n:.2f}, максимум {max(near)} из 11,', dict(sorted(Counter(near).items())))
    print(f'   через одну книгу: в среднем {sum(second) / len(second):.2f}, максимум {max(second)}')
    print('   по ячейкам, % соседних пар:', {s: v * 100 // n for s, v in sorted(spots.items())})


def rooted():
    """Растёт ли победа стержня из черты (PV, книга на 9/10: чем герой навредил себе, тем же и спасся).
    Грубо, но без пропусков: в каждой «победа.<сцена>» должно быть хоть одно значимое слово из черты, клятвы или помехи, иначе герой
    побеждает тем, чего читатель ещё не видел. -> список «мечта сцена» для глаз человека."""
    import pymorphy3
    morph, out = pymorphy3.MorphAnalyzer(), []
    words = lambda t: {p.normal_form for w in re.findall(r'[а-яё]{3,}', re.sub(r'[{<].*?[}>]', ' ', t).lower())
                       for p in [morph.parse(w)[0]] if p.tag.POS in ('NOUN', 'VERB', 'INFN', 'ADJF', 'GRND')}
    names = {w.lower() for o in FANTASY.objects['герой'].values() for w in re.findall(r'[а-яё]{3,}', o.get('имя', '').lower())}
    for name, o in FANTASY.objects['мечта'].items():
        if 'за_награду' in o:
            known = set().union(*(words(v) for k, v in o.items() if k.startswith(('черта', 'клятва', 'помеха')))) - {morph.parse(n)[0].normal_form for n in names}
            out += [f'{name} {k[7:]}' for k, v in o.items() if k.startswith('победа.') and not words(v) & known]
    return out


def unmarked():
    """Размеченный пакет: каждая победа стержня обязана сказать, чем она кончилась для врага («>> враг_взят» или «>> враг_на_ногах», README
    «Состояние после победы»). Без этого карточка 9 не знает, что досказать, и книга снова теряет врага или его войско. -> список [поле]."""
    return [f'{name}.{key}' for name, o in FANTASY.objects['мечта'].items() if 'сцепка' in o for key in o
            if key.startswith('победа.') and len({'враг_взят', 'враг_на_ногах'} & set(o.get('даёт.' + key, '').split())) != 1]


def cores():
    """Книги на стержне: каждая черта × каждая беда × 3 жребия. Печатает ошибки и то, что не выпало ни разу. -> число ошибок."""
    obj, rnd, bad, seen, count = FANTASY.objects, random.Random(1), Counter(), Counter(), 0
    part, parts = next((map(int, a.split('/')) for a in sys.argv[1:] if re.fullmatch(r'\d+/\d+', a)), (1, 1))      # какую часть черт проверяем
    mine = {k for n, k in enumerate(obj['мечта']) if n % parts == part - 1}
    total = []                                           # слов в каждой карточке всех книг
    alone, helpers = Counter(), [k for k, o in obj['помощник'].items() if 'идёт' in o]
    for name, o in obj['мечта'].items():
        for trouble in obj['беда'] if 'сцепка' in o and name in mine else ():
            if 'цель_врага' not in obj['беда'][trouble]:         # беда только для обычных книг
                continue
            for _ in range(3):
                cards = build(FANTASY, {'герой': o['чья'], 'мечта': name, 'беда': trouble, 'помощник': rnd.choice(helpers)}, rnd.random())
                if not cards:
                    alone[f'{name} {trouble}'] += 1
                    continue
                count += 1
                ids, lines = ids_of(FANTASY, cards), tell(FANTASY, cards)
                seen.update([x['id'] for x in cards] + ['враг ' + ids['враг']])
                words = [len(l.split()) for l in lines]      # карточка короткая (PV 2026-12-23: «слишком массивные», образец 11–12 слов)
                total.extend(words)
                bad.update(f"длиннее предела: {x['id']}" for x, w in zip(cards, words) if w > (FANTASY.ceiling('мастер', x['step']) or 99) + OVER)
                extra = {f for x in cards for f in x['give']} & set(FANTASY.conf.get('одно_из', '').split())
                bad.update(['больше одного дополнительного: ' + ' '.join(sorted(extra))] if len(extra) > 1 else [])
                friend = obj['помощник'][ids['помощник']]['имя'].split('|')
                bad.update(map(str, props(cards, lines) + from_nowhere(cards) + replay(cards, []) + [f"без опоры {x['id']}" for x in loose(FANTASY, cards)]
                               + ([] if any(f in ' '.join(lines[8:]) for f in friend) else ['помощник пропал: ' + cards[9]['id']])
                               + (['пустая подстановка'] if re.search(r'[{}<>|]', ' '.join(lines)) else [])))
    # Короткие и средние книги при сильных Диалогах, из того же урезанного пакета, что и прототип (tools/proto_pack.py): фраза черты может
    # назвать помощника, а у новичка его в книге нет, тогда tell() падает с KeyError и книга в прототипе не пишется
    sys.path.insert(0, str(ROOT / 'tools'))
    import proto_pack
    with tempfile.TemporaryDirectory() as folder:
        proto_pack.write(folder)
        pack = Pack(folder)
    for name, o in pack.objects['мечта'].items():
        if name not in mine:
            continue
        for plot, volume in ((10, 'новичок'), (50, 'середняк'), (100, 'мастер')):     # черту игроку предлагают без проверки (Shelf.options()): книга обязана быть
            if volume in o.get('объём', volume).split() and not all(build(pack, {'герой': h, 'мечта': name}, 1, plot=plot) for h in o['чья'].split()):
                bad[f'{name}: нет ни одной книги в объёме {volume}'] += 1
        for i in range(12):
            plot = (10, 50)[i % 2]
            cards = build(pack, {'герой': rnd.choice(o['чья'].split()), 'мечта': name}, rnd.random(), plot=plot, skills={'персонажи': 50, 'диалоги': 95})
            try:
                bad.update(['пустая подстановка'] if cards and re.search(r'[{}<>|]', ' '.join(tell(pack, cards))) else [])
            except KeyError as e:
                bad[f'{name}: при Сюжете {plot} в книге нет {e}'] += 1
    bad.update('победа без разметки: ' + x for x in unmarked())
    mean = sum(total) / max(1, len(total))
    if mean > MEAN:
        bad[f'карточки длинные: в среднем {mean:.1f} слов, предел {MEAN}'] += 1
    print(f'Слов на карточку: в среднем {mean:.1f}, самая длинная {max(total, default=0)}')
    print(f'Стержни: книг {count}, врагов {sum(k.startswith("враг ") for k in seen)}, ошибки:', dict(bad) or 'нет')
    print('   не собралось:', dict(alone) or 'всё собралось')
    print('   ни разу не выпало:', [k for k, x in FANTASY.events.items() if k.startswith(('путь_', 'награда_', 'враг_участь')) and 'новичок' not in x.get('объём', '') and k not in seen] or 'всё выпадает')
    print('   победа не из черты (посмотреть глазами):', rooted() or 'нет')
    return sum(bad.values())


def control():
    """Собирает контрольные книги (packs/fantasy/control.txt) по тем же событиям, что видел PV.
    -> {книга: [(номер, было, стало)] изменённых карточек + ошибки сборки}."""
    text, out = (FANTASY.folder / 'control.txt').read_text(encoding='utf-8'), {}
    for block in text.split('\nкнига: ')[1:]:
        rows = [l for l in block.splitlines() if l]
        head = dict(r.split(': ', 1) for r in rows[1:3])
        dom = available(FANTASY, dict(f.split(':') for f in head['выбор'].split()))
        cards = [next(x for x in dom[i] if x['id'] == e) for i, e in enumerate(head['события'].split(), 1)]
        old = [r.split('. ', 1)[1] for r in rows[3:]]
        out[rows[0]] = [(i, a, b) for i, (a, b) in enumerate(zip(old, tell(FANTASY, cards, forms=False)), 1) if a != b] + replay(cards, [])
    return out


def main():
    if 'стержни' in sys.argv:
        return bool(cores())
    print('1. Слова пакетов в ядре:', core_is_clean() or 'нет')
    noir = Pack(ROOT / 'packs' / 'test_noir')
    s = Shelf(noir, 1)
    books = [s.auto() for _ in range(6)]
    print('2. Второй пакет: книг', sum(b[1] is not None and not replay(b[1], []) for b in books), 'из 6')

    print('   не хватает фраз:', gaps() or 'всё на месте', '| прямая речь в пакете:', speech() or 'нет')
    with Pool() as pool:
        # полный перебор «герой × вопрос × вопрос» растёт вместе с числом врагов и помощников (на 21 × 24 больше 20 минут), поэтому только
        # по просьбе: check.py перебор. Игрока и без него защищает Shelf.options(): вариант предлагают, если книга с ним собралась
        res = pool.map(one_hero, FANTASY.objects['герой'], 1) if 'перебор' in sys.argv else [(0, [], [])]
        shelves = pool.map(one_shelf, range(SHELVES), 1)
        long_shelves = pool.map(one_life, [(p, s) for p in (0, 50, 100) for s in range(3)], 1)
        authors = pool.map(one_author, [(n, v, p) for n in ('персонажи', 'диалоги') for v in (10, 50, 90) for p in (10, 50, 90)], 1)
        skills = pool.map(one_skill, [(p, s) for p in (10, 50) for s in range(12)], 1)
    print('10. Персонажи и Диалоги: книг', 5 * len(authors), '| ошибки:', [(a, e) for a, e, _ in authors if e] or 'нет', '| побед словом при Диалогах 10, 50, 90:', [sum(w for a, _, w in authors if a[:2] == ('диалоги', v)) for v in (10, 50, 90)])
    print('3. Проверено выборов:', sum(r[0] for r in res))
    print('   не сходятся в одиночку (игроку не предлагаются):', [' '.join(d) for r in res for d in r[1]])
    print('   мало вариантов третьего вопроса:', [t for r in res for t in r[2]] or 'нет')

    books = [b for sh in shelves for b in sh]
    lost = sum(b[1] is None for b in books)
    print(f'4. Книг {len(books)}, не собралось {lost}, вариантов меньше 3 —', 'см. выше')
    free = [len(loose(FANTASY, b[1])) for b in books if b[1]]
    core = [b[1] for b in books if b[1] and 'сцепка' in FANTASY.objects['мечта'][ids_of(FANTASY, b[1])['мечта']]]
    print(f'   сцепка: карточек без опоры в среднем {sum(free) / len(free):.2f} на книгу | книг со стержнем {len(core)}, из них с дырами:', sum(bool(loose(FANTASY, x)) for x in core))
    long, bad, steps, names = Counter(), Counter(), Counter(), Counter()
    for picks, cards, lines in books:
        for e in replay(cards, [f'{c}:{v}' for c, v in picks]) + from_nowhere(cards) + props(cards, lines) + (
                ['12: длиннее трёх фраз'] if f"конец.{ids_of(FANTASY, cards)['конец']}" not in FANTASY.objects['мечта'][ids_of(FANTASY, cards)['мечта']] and ids_of(FANTASY, cards)['конец'] != 'все_умерли' and len(re.findall(r'[.!?](?=\s|$)', lines[-1])) > 3 else []):
            bad[e] += 1
        for i, (x, line) in enumerate(zip(cards, lines)):
            if len(re.findall(r'[\w-]+', line)) > (MAX_EDGE if i in (0, STEPS - 1) else MAX_WORDS):
                long[line] += 1
                steps[i + 1] += 1
            if re.search(r'[{}<>|«»]', line):        # кавычки = прямая речь, PV её запретил
                bad[line] += 1
        o = FANTASY.objects['помощник'][ids_of(FANTASY, cards)['помощник']]['имя'][:2]
        ends = ids_of(FANTASY, cards)['конец']
        if o not in lines[-1] and ends != 'все_умерли' and o not in ' '.join(lines[9:]):
            names['помощник пропал'] += 1
    print('   ошибки:', dict(bad) or 'нет', '| судьбы:', dict(names) or 'никто не пропал')
    print('   длинные карточки:', sum(long.values()), 'по номерам:', dict(sorted(steps.items())), *[f'\n     {n}× {l}' for l, n in long.most_common(25)])
    print('   вещь решает в кульминации:', sum(b[1][7]['id'] == 'ход_вещью' for b in books) * 100 // len(books), '%')
    jokes = Counter(sum(x['marks'] for x in b[1]) for b in books)
    print('   шуток на книгу:', dict(sorted(jokes.items())))
    cast = Counter(3 + len(set().union(*(x['actors'] for x in b[1]))) for b in books)
    print('   действующих лиц:', dict(sorted(cast.items())))
    print('5. Контрольные книги, что изменилось:', *[f'\n   {k}: {v or "ничего"}' for k, v in control().items()])
    memory(shelves)
    lost += len(things(books))
    share = sum(any('отказ' in x['give'] or 'отказ' in x['cats'] for x in b[1]) for b in books) * 100 // len(books)
    print(f'   отказ героя в {share} % книг')
    dream = Counter(ids_of(FANTASY, b[1])['мечта'] for b in books)
    print('   мечты, которые не выпали:', [d for d in FANTASY.objects['мечта'] if d not in dream] or 'нет', '| эпизод мечты в', sum(b[1][5]['id'] == 'эпизод_мечты' for b in books) * 100 // len(books), '% книг')
    errs = lives(long_shelves)
    print('   ошибки:', Counter(errs).most_common(9) or 'нет')
    lost += len(errs)
    print('   характеры:', dict(Counter(FANTASY.reveal('герой', ids_of(FANTASY, b[1])['герой']) for b in books if FANTASY.objects['герой'][ids_of(FANTASY, b[1])['герой']].get('характер'))))
    for plot in (10, 50):
        mine = [r for r in skills if r[0] == plot]
        sizes = Counter(len(b[1]) for r in mine for b in r[1])
        errs = Counter(e for r in mine for e in r[2])
        wide = Counter(l for r in mine for b in r[1] for l in b[1][1:-1] if len(re.findall(r'[\w-]+', l)) > MAX_WORDS + 6)
        print(f'7. Сюжет {plot}: книг {sum(sizes.values())}, карточек {dict(sizes)}, ошибки:', dict(errs) or 'нет', '| длинных', sum(wide.values()))
        lost += len(errs)
    # повтор = та же фраза с точностью до имён: событие + его объекты + герой там, где фраза от героя
    pair, ten, worst = [], [], Counter()
    for sh in shelves:
        keys = [[(x['id'], tuple(x['bind'].values()), ids_of(FANTASY, c)['герой'] if '<Г' in x['text'] else '')
                 for x in c[1:-1]] for _, c, _ in sh]
        pair += [len(set(a) & set(b)) for a, b in zip(keys, keys[1:])]
        cnt = Counter(k for ks in keys for k in ks)
        ten.append(sum(v - 1 for v in cnt.values()))
        worst.update(k[0] for k, v in cnt.items() if v > 2)
    print(f'   общих карточек у соседних книг: в среднем {sum(pair) / len(pair):.2f}, максимум {max(pair)} из 10')
    print(f'   повторных карточек на полку из 10 книг (100 карточек): в среднем {sum(ten) / len(ten):.1f}, максимум {max(ten)}')
    print('   чаще двух раз на полку:', worst.most_common(12))
    for cat in ('герой', 'беда', 'конец', 'враг', 'помощник', 'сцена', 'отказ'):
        c = Counter(ids_of(FANTASY, b[1]).get(cat, 'нет') for b in books)
        print(f'   {cat}:', ' '.join(f'{k} {v * 100 // len(books)}%' for k, v in c.most_common()))
    print('   разных книг (без текста):', len({tuple((x['id'], *x['bind'].values()) for x in b[1]) for b in books}))
    return bool(lost or bad)


if __name__ == '__main__':
    sys.exit(main())
