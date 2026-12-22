# -*- coding: utf-8 -*-
"""
padezhi.py — склонение коротких русских названий вещей по 6 падежам.

Зачем: у каждой вещи пакета (packs/<жанр>/items.txt) поля «имя» и «полное» хранят
6 падежей через «|» в порядке им|род|дат|вин|твор|предл — так же, как [вещь …]
в packs/fantasy/objects.txt. Руками это 200+ × 12 форм, поэтому формы собирает
pymorphy3, а человек правит исключения в таблице-источнике.

Кто зовёт: tools/build_items.py (сборка items.txt из items.tsv).
Что отдаёт: decline(фраза, род) -> список из 6 строк.

Правило склонения фразы:
  * главное слово = первое существительное в именительном падеже (сапог, «меч» в «меч зари»);
  * слова ДО него и оно само склоняются (прилагательные согласуются с ним по роду и числу);
  * слова ПОСЛЕ него (родительный хвост: «меч ЗАРИ», «зелье ЛЕТАНИЯ», «рог С ПРИКАЗОМ»)
    не меняются;
  * вещи неодушевлённые: винительный = именительный, даже если pymorphy считает слово одушевлённым.
Исключения (несклоняемое, неверный разбор) пишутся в items.tsv готовыми 6 формами.
"""
import pymorphy3

M = pymorphy3.MorphAnalyzer()
CASES = ['nomn', 'gent', 'datv', 'accs', 'ablt', 'loct']   # им, род, дат, вин, твор, предл

# Притяжательные на -ий, которых нет в словаре pymorphy (гномий, троллий): основа -> формы
# по роду главного слова. Окончания как у «волчий»: им, род, дат, вин (неодуш.), твор, предл.
POSS_STEMS = ('гномь', 'тролль')
POSS_END = {
    'masc': ['ий', 'ьего', 'ьему', 'ий', 'ьим', 'ьем'],
    'femn': ['ья', 'ьей', 'ьей', 'ью', 'ьей', 'ьей'],
    'neut': ['ье', 'ьего', 'ьему', 'ье', 'ьим', 'ьем'],
}


def _poss(word):
    """Основа притяжательного на -ий/-ья/-ье из POSS_STEMS или None. «гномья» -> «гном»."""
    w = word.lower()
    for st in POSS_STEMS:
        if w.startswith(st) and w[len(st):] in ('я', 'е') or w == st[:-1] + 'ий':
            return st[:-1]
    return None


def _parse_nom(word, want_pos, gender=None):
    """Разбор слова, стоящего в именительном падеже. want_pos — множество частей речи.
    Сначала ищет разбор в единственном числе (у вещей названия в ед. ч.: «руна», а не
    род. мн. «рун»); gender — нужный род для прилагательного («гномья» = ж, не мн. ч.).
    Возвращает подходящий разбор или None."""
    ps = [p for p in M.parse(word) if p.tag.POS in want_pos and 'nomn' in p.tag]
    for p in ps:
        if p.tag.number == 'sing' and (gender is None or p.tag.gender == gender):
            return p
    return ps[0] if ps else None


def decline(phrase):
    """Вход: фраза в именительном падеже («ледяной камертон», «зелье полёта»).
    Выход: 6 форм (им|род|дат|вин|твор|предл). Падает ValueError, если не нашлось
    главного существительного — тогда формы надо дать вручную в items.tsv."""
    words = phrase.split(' ')
    head = None
    for i, w in enumerate(words):
        if _poss(w):
            continue
        if _parse_nom(w.lower(), {'NOUN'}) and not _parse_nom(w.lower(), {'ADJF', 'PRTF'}):
            head = i
            break
    if head is None:
        raise ValueError('нет главного слова: ' + phrase)
    hp = _parse_nom(words[head].lower(), {'NOUN'})
    num = hp.tag.number or 'sing'
    out = []
    for c in CASES:
        res = []
        for i, w in enumerate(words):
            if i > head:
                res.append(w)
                continue
            if i == head:
                # вещь неодушевлённая всегда: «моргенштерн» pymorphy считает одушевлённым,
                # а у неодушевлённых м. и ср. рода вин. = им. (ж. род склоняется как обычно)
                if c == 'accs' and hp.tag.animacy == 'anim' and hp.tag.gender != 'femn':
                    f = hp
                else:
                    f = hp.inflect({c, num})
            elif _poss(w):
                res.append(_poss(w) + POSS_END[hp.tag.gender or 'masc'][CASES.index(c)])
                continue
            else:
                p = _parse_nom(w.lower(), {'ADJF', 'PRTF', 'NUMR'}, hp.tag.gender if num == 'sing' else None)
                if p is None:          # неизменяемое слово перед главным
                    res.append(w)
                    continue
                g = {c, num}
                if num == 'sing':
                    g.add(hp.tag.gender)
                if c == 'accs':          # вещи неодушевлённые: вин. = им.
                    g.add('inan')
                f = p.inflect(g) or p.inflect({c, num})
            word = f.word if f else w
            if w[:1].isupper():
                word = word[:1].upper() + word[1:]
            res.append(word.replace('ё', 'ё'))
        out.append(' '.join(res))
    return out


if __name__ == '__main__':
    import sys
    for ph in sys.argv[1:]:
        print('|'.join(decline(ph)))
