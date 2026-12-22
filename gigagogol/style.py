"""GigaGogol: слой навыка СТИЛЬ, «портилка» готового текста (PV 2026-12-22: «НУ КАРОЧ ОРК ТИПА ПЛАКАЕТ И ЛЮБИТ ЦВИТЫ»).

ЗАЧЕМ. Один и тот же рассказ слабый автор пишет с ошибками, капслоком и «кароч», сильный пишет чисто.
Слой общий для всех жанров: он не знает ни героев, ни событий, видит только строки.
КТО ЗОВЁТ: engine.py tell() в самом конце, поэтому портится уже готовая фраза. На сюжет и выбор событий слой не влияет.
ЧТО БЕРЕЖЁМ: имена (иначе непонятно, кто действует), короткие слова и надписи в кавычках от вставок.
"""
import random
import re

CLEAN = 60          # с этого навыка текст не трогаем совсем
RATE = 0.28         # доля слов с ошибкой при навыке 0 (PV: ошибки «к месту», поэтому меньше трети)
LOUD = 0.6          # сила порчи, с которой появляются капслок и склеенные предложения (навык примерно ниже 25)

# Ошибки «как слышится» (PV 2026-12-22: «ВЕДРО спокойно станет ВИДРОМ, а СТИНУ никто не напишет»). Здесь только те, что верны
# для любого слова; безударные гласные берём из словаря пакета sounds.txt (его считает tools/build_sounds.py по ударениям).
SOUNDS = [(r'^что$', 'што'), (r'^чтобы$', 'штобы'), (r'^его$', 'ево'), (r'^него$', 'нево'), (r'^сейчас$', 'щас'), (r'^ничего$', 'ничево'),
          (r'^никого$', 'никово'), (r'^конечно$', 'канешно'), (r'^вообще$', 'ваще'), (r'ться$|тся$', 'ца'), (r'(?<=[а-яё]{2})ого$', 'ова'),
          (r'^сч', 'щ'), (r'стн', 'сн'), (r'вств', 'ств'), (r'дцат', 'цат')]
VERB = r'(?:[аяуюеи]ет|[бвглмнрстчшжщ]ит|ёт|[уюая]т)$'   # похоже на глагол «он делает»: перед ним встаёт «типа»
OPENERS = ['Ну кароч', 'Кароч', 'И тут', 'Ну и вот', 'Кароче']
GLUE = [' и ', ' и кароч ', ' ну и ']


def power(skill):
    """Навык Стиль 0..100 -> сила порчи 1..0. При CLEAN и выше ноль."""
    return max(0.0, 1 - skill / CLEAN)


def names_of(lines):
    """Имена из книги: слова с заглавной буквы НЕ в начале предложения -> основы без окончания (Ург, Урга, Ургу)."""
    found = re.findall(r'(?<=[а-яё,:»] )[А-ЯЁ][а-яё]+', ' '.join(lines))
    return {w.lower()[:max(3, len(w) - 2)] for w in found}


def misspell(word, sounds):
    """Одна ошибка в слове: сначала правила SOUNDS, потом словарь безударных гласных пакета. Незнакомое слово остаётся верным."""
    for pattern, wrong in SOUNDS:
        if re.search(pattern, word):
            return re.sub(pattern, wrong, word, count=1)
    return sounds.get(word, word)


def murmur(text, skill, seed, sounds, loud=False):
    """Вставка рассказчика (engine.py asides()) в речи слабого автора: редкие ошибки «на слух», и всё. «Типа» и склейка сломали бы шутку.
    loud = карточка, к которой она приписана, набрана капслоком, значит, и вставка тоже. Зовёт engine.py tell()."""
    rnd, force = random.Random(f'вставка {seed}'), power(skill)
    text = re.sub(r'[а-яё]{3,}', lambda m: misspell(m[0], sounds) if rnd.random() < RATE * force * 0.7 else m[0], text)
    return text.upper() if loud else text


def spoil_line(line, force, names, rnd, sounds, start=False, calm=False):
    """Одна карточка -> она же в пересказе автора с силой порчи force (0..1). start = это первая карточка,
    calm = в книге есть вставки рассказчика, поэтому «кароч» и «типа» нужны вдвое реже."""
    often = 0.5 if calm else 1
    known = lambda w: any(w.lower().startswith(n) for n in names)

    def word(m):
        w = m[0]
        if len(w) < 3 or known(w) or rnd.random() > RATE * force:
            return w
        bad = misspell(w.lower(), sounds)
        return bad[:1].upper() + bad[1:] if w[0].isupper() else bad

    line = re.sub(r'[А-Яа-яЁё]+', word, line)
    line = re.sub(r',(?= )', lambda m: '' if rnd.random() < force * 0.9 else ',', line)
    if force > LOUD:                                     # новичок клеит предложения и вставляет слова-паразиты; «ну и но» не говорят, там просто «но»
        line = re.sub(r'(?<=[а-яё])\. ([А-ЯЁ])([а-яё]*)', lambda m: m[0] if rnd.random() > force * 0.4 else
                      (' ' if (m[1] + m[2]).lower() in ('но', 'а', 'и') else rnd.choice(GLUE)) + (m[1] if known(m[1] + m[2]) else m[1].lower()) + m[2], line)
    if rnd.random() < force * 0.75 * often:
        spots = [m for m in re.finditer(r'(?<=[а-яё] )[а-яё]{4,}', line)
                 if re.search(VERB, m[0]) and not re.search(r'\b(?:не|ни) $', line[:m.start()]) and line[:m.start()].count('«') == line[:m.start()].count('»')]
        if spots:
            at = rnd.choice(spots).start()
            line = line[:at] + 'типа ' + line[at:]
    if force > LOUD and rnd.random() < force * (0.9 if start else 0.45 * often):
        first = re.match(r'[А-ЯЁа-яё]+', line)
        if first and first[0].lower() not in ('но', 'и', 'а', 'ну', 'теперь', 'тут'):     # «Ну и вот но вот» никто не скажет
            line = (OPENERS[0] if start else rnd.choice(OPENERS)) + ' ' + (line if known(first[0]) else line[0].lower() + line[1:])
    if force > LOUD and rnd.random() < force * 0.4:
        line = line.upper()
        if line.endswith('.') and rnd.random() < 0.5:
            line = line[:-1] + '!!!'
    return line


def spoil(lines, skill, seed=0, sounds={}, calm=False):
    """Вся книга. lines = чистые карточки, skill = навык Стиль 0..100, seed = чтобы книга всегда выходила одинаковой,
    sounds = словарь ошибок пакета {слово: как слышится}, calm см. spoil_line()."""
    force = power(skill)
    if not force:
        return lines
    rnd, names = random.Random(f'стиль {seed}'), names_of(lines)
    return [spoil_line(l, force, names, rnd, sounds, i == 0, calm) for i, l in enumerate(lines)]
