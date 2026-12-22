"""Словарь «как слышится» для низкого Стиля: packs/<жанр>/sounds.txt.

ЗАЧЕМ. PV 2026-12-22: ошибки должны быть естественными. «Ведро» легко станет «видро», а «стину» вместо «стену» не напишет никто:
ударную гласную слышно, путают только безударную. Чтобы не гадать, ударение берём из морфологического словаря (UDAR, конечные
автоматы .hfstol) и заранее считаем ошибку для каждого слова пакета. Чего в словаре нет, то не портим.
ВХОД: папка с analyser-gt-desc.hfstol и generator-gt-norm.accented.hfstol (пакет pip «udar», каталог resources), нужен pip «pyhfst».
ВЫХОД: sounds.txt, пары «слово=ошибка» через пробел. Читает engine.Pack (поле «слух» в [пакет]), портит style.py misspell().
Запуск после правки текстов:  python3 tools/build_sounds.py <папка resources> [папка пакета]
"""
import re
import sys
from pathlib import Path

import pyhfst

HERE = Path(__file__).resolve().parent.parent
VOWELS = 'аеёиоуыэюя'
SWAP = {'о': 'а', 'е': 'и', 'я': 'и'}                    # что слышно на месте безударной гласной


def stresses(word, analyser, generator):
    """Слово -> множество мест ударной гласной по всем разборам («замок» даёт два)."""
    found = set()
    for tags in {t[0] for t in analyser.lookup(word)}:
        for form in {f[0] for f in generator.lookup(tags)}:
            plain = form.replace('\u0301', '').replace('\u0300', '')
            if plain != word:                            # в пакетах «ё» пишут всегда, поэтому «ведро» и «вёдро» не путаем
                continue
            if 'ё' in form:
                found.add(plain.index('ё'))
            elif '\u0301' in form:
                found.add(form.replace('\u0300', '').index('\u0301') - 1)
    return found


def by_ear(word, stressed, known):
    """Одна ошибка: ближайшая к ударению безударная гласная ПЕРЕД ним. Слово, которое в пакете уже есть и значит другое, не годится. -> слово или None."""
    if not stressed:
        return None
    for i in range(min(stressed) - 1, -1, -1):
        wrong = SWAP.get(word[i])
        if wrong and word[i] in VOWELS and not (i and word[i - 1] in VOWELS) and not (i == 0 and word[i] != 'о'):
            bad = word[:i] + wrong + word[i + 1:]
            return None if known(bad) else bad
    return None


if __name__ == '__main__':
    res, folder = Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / 'packs' / 'fantasy'
    analyser, generator = (pyhfst.HfstInputStream(str(res / n)).read() for n in ('analyser-gt-desc.hfstol', 'generator-gt-norm.accented.hfstol'))
    text = ' '.join(p.read_text(encoding='utf-8') for p in folder.glob('*.txt') if p.name != 'sounds.txt')
    words, pairs = set(re.findall(r'[а-яё]{4,}', text)), []
    for w in sorted(words):
        bad = by_ear(w, stresses(w, analyser, generator), words.__contains__)
        if bad:
            pairs.append(f'{w}={bad}')
    (folder / 'sounds.txt').write_text('\n'.join(' '.join(pairs[i:i + 12]) for i in range(0, len(pairs), 12)) + '\n', encoding='utf-8')
    print(len(pairs), 'слов')
