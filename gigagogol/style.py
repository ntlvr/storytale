"""GigaGogol: слой навыка СТИЛЬ, «портилка» готового текста (PV 2026-12-22: «НУ КАРОЧ ОРК ТИПА ПЛАКАЕТ И ЛЮБИТ ЦВИТЫ»).

ЗАЧЕМ. Один и тот же рассказ слабый автор пишет с ошибками, капслоком и «кароч», сильный пишет чисто.
Слой общий для всех жанров: он не знает ни героев, ни событий, видит только строки.
КТО ЗОВЁТ: engine.py tell() в самом конце, поэтому портится уже готовая фраза. На сюжет и выбор событий слой не влияет.
ЧТО БЕРЕЖЁМ: имена (иначе непонятно, кто действует), короткие слова и надписи в кавычках от вставок.
"""
import random
import re

CLEAN = 60          # с этого навыка текст не трогаем совсем
RATE = 0.45         # доля слов с ошибкой при навыке 0 (больше — уже трудно читать)
LOUD = 0.6          # сила порчи, с которой появляются капслок и склеенные предложения (навык примерно ниже 25)
VOWELS = 'аеёиоуыэюя'

# Ошибки «как слышится». Пара (что ищем, на что меняем); берём первую подошедшую к слову.
SOUNDS = [(r'^что$', 'што'), (r'^чтобы$', 'штоб'), (r'^его$', 'ево'), (r'^сейчас$', 'щас'), (r'^очень$', 'ваще'),
          (r'^теперь$', 'типерь'), (r'^никого$', 'никаво'), (r'^говорит$', 'грит'), (r'^вообще$', 'ваще'),
          (r'ться$|тся$', 'ца'), (r'(?<=[а-яё]{2})ого$', 'ова'), (r'(?<=[а-яё]{2})его$', 'ево'), (r'жи', 'жы'), (r'ши', 'шы'),
          (r'сч', 'щ'), (r'стн', 'сн'), (r'вств', 'ств'), (r'дц', 'ц'), (r'(?<=[а-яё]{2})ает$', 'аит'), (r'(?<=[а-яё])нн', 'н')]
VERB = r'(?:[аяуюеи]ет|[бвглмнрстчшжщ]ит|ёт|[уюая]т)$'   # похоже на глагол «он делает»: перед ним встаёт «типа»
OPENERS = ['Ну кароч', 'Кароч', 'И тут', 'Ну и вот', 'Кароче']
GLUE = [' и ', ' а ', ' и кароч ', ' ну и ']


def power(skill):
    """Навык Стиль 0..100 -> сила порчи 1..0. При CLEAN и выше ноль."""
    return max(0.0, 1 - skill / CLEAN)


def names_of(lines):
    """Имена из книги: слова с заглавной буквы НЕ в начале предложения -> основы без окончания (Ург, Урга, Ургу)."""
    found = re.findall(r'(?<=[а-яё,:»] )[А-ЯЁ][а-яё]+', ' '.join(lines))
    return {w.lower()[:max(3, len(w) - 2)] for w in found}


def misspell(word, rnd):
    """Одна ошибка в слове: сначала правила SOUNDS, иначе путаница гласной в первом слоге (цветы -> цвиты)."""
    for pattern, wrong in SOUNDS:
        if re.search(pattern, word):
            return re.sub(pattern, wrong, word, count=1)
    spots = [i for i, c in enumerate(word) if c in VOWELS]
    # трогаем только слова от двух слогов и не последний слог: по окончаниям видно, кто кому что сделал
    if len(spots) > 1 and len(word) > 4 and spots[0] > 0:
        swap = {'о': 'а', 'е': 'и', 'я': 'и'}.get(word[spots[0]])
        if swap:
            return word[:spots[0]] + swap + word[spots[0] + 1:]
    return word


def spoil_line(line, force, names, rnd, start=False):
    """Одна карточка -> она же в пересказе автора с силой порчи force (0..1). start = это первая карточка."""
    known = lambda w: any(w.lower().startswith(n) for n in names)

    def word(m):
        w = m[0]
        if len(w) < 3 or known(w) or rnd.random() > RATE * force:
            return w
        bad = misspell(w.lower(), rnd)
        return bad[:1].upper() + bad[1:] if w[0].isupper() else bad

    line = re.sub(r'[А-Яа-яЁё]+', word, line)
    line = re.sub(r',(?= )', lambda m: '' if rnd.random() < force * 0.9 else ',', line)
    if force > LOUD:                                     # новичок клеит предложения и вставляет слова-паразиты
        line = re.sub(r'(?<=[а-яё])\. ([А-ЯЁ])([а-яё]*)', lambda m: m[0] if rnd.random() > force * 0.4 else
                      rnd.choice(GLUE) + (m[1] if known(m[1] + m[2]) else m[1].lower()) + m[2], line)
    if rnd.random() < force * 0.75:
        spots = [m for m in re.finditer(r'(?<=[а-яё] )[а-яё]{4,}', line)
                 if re.search(VERB, m[0]) and not re.search(r'\b(?:не|ни) $', line[:m.start()]) and line[:m.start()].count('«') == line[:m.start()].count('»')]
        if spots:
            at = rnd.choice(spots).start()
            line = line[:at] + 'типа ' + line[at:]
    if force > LOUD and rnd.random() < force * (0.9 if start else 0.45):
        first = re.match(r'[А-ЯЁа-яё]+', line)
        if first:
            line = (OPENERS[0] if start else rnd.choice(OPENERS)) + ' ' + (line if known(first[0]) else line[0].lower() + line[1:])
    if force > LOUD and rnd.random() < force * 0.4:
        line = line.upper()
        if line.endswith('.') and rnd.random() < 0.5:
            line = line[:-1] + '!!!'
    return line


def spoil(lines, skill, seed=0):
    """Вся книга. lines = чистые карточки, skill = навык Стиль 0..100, seed = чтобы книга всегда выходила одинаковой."""
    force = power(skill)
    if not force:
        return lines
    rnd, names = random.Random(f'стиль {seed}'), names_of(lines)
    return [spoil_line(l, force, names, rnd, i == 0) for i, l in enumerate(lines)]
