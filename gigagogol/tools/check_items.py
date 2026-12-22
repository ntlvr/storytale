# -*- coding: utf-8 -*-
"""
check_items.py — проверка библиотеки вещей packs/fantasy/items.txt.

Зачем: 200+ вещей правят люди и Codex; скрипт ловит то, что глазами не видно.
Кто зовёт: человек после python3 tools/build_items.py (и перед PR).
Вход: путь к items.txt (по умолчанию packs/fantasy/items.txt) и properties.txt рядом.
Выход: отчёт в консоль; код возврата 1, если есть ошибки (ПРЕДУПРЕЖДЕНИЯ код не меняют).

Что проверяет (ошибка = чинить до PR):
  1. у вещи все обязательные поля; род м|ж|с; редкость 1..5; решающая да|нет; тон обычный|смешной;
  2. «имя» и «полное» — ровно 6 падежей; именительный «полного» кончается тем же словом,
     что «имя» (короткое имя = главное слово полного), падежи не пустые;
  3. дубли: id, полное имя (в им. падеже);
  4. id начинается с префикса своей категории (weapon., armor., …);
  5. все свойства есть в properties.txt; нет пар из «кроме» (тонет+плавает, лечит+отравляет…);
  6. у решающей есть главное свойство и надпись, у мелочи — нет;
  7. ПОКРЫТИЕ: у каждого НУЖНОГО свойства (список NEED, их просят события кульминации,
     см. тред движка GigaGogol) не меньше MIN_DECISIVE решающих вещей с этим главным свойством.
Предупреждения: мало свойств у вещи (< MIN_PROPS), среднее по решающим вне 6..9.
Печатает: сколько вещей, решающих, по категориям, по редкости, вещей на каждое свойство.
"""
import collections
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'packs', 'fantasy', 'items.txt')
PROPS = os.path.join(os.path.dirname(PATH), 'properties.txt')

# Категория -> префикс id. Тот же список, что в tools/items.tsv.
PREFIX = {'оружие': 'weapon', 'доспехи': 'armor', 'артефакт': 'artifact', 'зелье': 'potion',
          'реликвия': 'relic', 'снаряжение': 'gear', 'находка': 'find', 'еда': 'food'}
# Свойства, которые просит кульминация (шаг 8): усыпить, связать, поджечь… На каждое
# нужно не меньше MIN_DECISIVE решающих вещей, чтобы книги не повторяли одну и ту же.
NEED = ['sedative', 'invisible', 'healing', 'light_source', 'binding', 'dispels', 'shapechanger',
        'grants_wish', 'sharp', 'poisonous', 'commands', 'wards_weapons', 'haste', 'weakens',
        'shows_truth', 'guides_strike', 'opens_any', 'explodes', 'sets_fire', 'freezes',
        'transforms', 'teleports', 'summons', 'grants_flight', 'turns_undead']
MIN_DECISIVE = 5   # из ТЗ координатора: «по нужным свойствам не меньше 5 решающих вещей»
MIN_PROPS = 5      # меньше — вещь «плоская», движку не за что зацепиться
REQ = ['имя', 'род', 'полное', 'категория', 'редкость', 'решающая', 'свойства', 'тон']


def parse(path):
    """Формат пакета GigaGogol: [кат id] и строки «ключ: значение». Выход: {(кат, id): {…}}."""
    objs, cur = {}, None
    for n, line in enumerate(open(path, encoding='utf-8'), 1):
        line = line.rstrip('\n')
        if not line.strip() or line.startswith('#'):
            continue
        if line.startswith('['):
            cat, ident = line.strip('[]').split()
            cur = objs.setdefault((cat, ident), {'_line': n})
        else:
            k, v = line.split(':', 1)
            if k in cur:
                print(f'ОШИБКА {path}:{n}: ключ «{k}» повторяется')
            cur[k.strip()] = v.strip()
    return objs


def main():
    errs = []
    props = {k[1]: v for k, v in parse(PROPS).items()}
    items = {k[1]: v for k, v in parse(PATH).items() if k[0] == 'вещь'}
    names = collections.Counter()
    per_prop = collections.Counter()
    main_dec = collections.Counter()
    dec_sizes = []
    for i, x in items.items():
        e = lambda m: errs.append(f'{i}: {m}')  # noqa: E731
        for k in REQ:
            if not x.get(k):
                e(f'нет поля «{k}»')
        if x.get('род') not in ('м', 'ж', 'с'):
            e('род не м|ж|с')
        if x.get('редкость') not in list('12345'):
            e('редкость не 1..5')
        if x.get('решающая') not in ('да', 'нет'):
            e('решающая не да|нет')
        if x.get('тон') not in ('обычный', 'смешной'):
            e('тон не обычный|смешной')
        for f in ('имя', 'полное'):
            c = x.get(f, '').split('|')
            if len(c) != 6 or not all(c):
                e(f'«{f}»: нужно 6 непустых падежей, есть {len(c)}')
        full = x.get('полное', '').split('|')[0]
        short = x.get('имя', '').split('|')[0]
        if short and short not in full.split(' ') and short not in full:
            e(f'короткое «{short}» не входит в полное «{full}»')
        names[full.lower()] += 1
        pre = PREFIX.get(x.get('категория'))
        if not pre:
            e(f'неизвестная категория {x.get("категория")}')
        elif not i.startswith(pre + '.'):
            e(f'id должен начинаться с {pre}.')
        ps = x.get('свойства', '').split()
        if len(ps) != len(set(ps)):
            e('свойство повторяется')
        for p in ps:
            if p not in props:
                e(f'свойство {p} нет в properties.txt')
                continue
            per_prop[p] += 1
            for bad in props[p].get('кроме', '').split():
                if bad in ps:
                    e(f'противоречие: {p} и {bad}')
        if len(ps) < MIN_PROPS:
            print(f'ПРЕДУПРЕЖДЕНИЕ {i}: свойств {len(ps)} (< {MIN_PROPS})')
        if x.get('решающая') == 'да':
            m = x.get('главное')
            if not m or m not in ps:
                e('у решающей нет главного свойства в списке')
            if not x.get('надпись'):
                e('у решающей нет надписи')
            main_dec[m] += 1
            dec_sizes.append(len(ps))
        else:
            if x.get('главное') or x.get('надпись'):
                e('у мелочи не должно быть главного свойства и надписи')
        nad = x.get('надпись', '')
        if nad and not re.fullmatch(r'[а-яё][^«»]+\.', nad):
            e('надпись = пересказ со строчной буквы, без кавычек, с точкой')
    for n, c in names.items():
        if c > 1:
            errs.append(f'полное имя «{n}» у {c} вещей')
    for p in NEED:
        if main_dec[p] < MIN_DECISIVE:
            errs.append(f'ПОКРЫТИЕ: «{p}» — решающих {main_dec[p]} (< {MIN_DECISIVE})')

    dec = sum(1 for x in items.values() if x.get('решающая') == 'да')
    print(f'Вещей {len(items)}: решающих {dec}, мелочей {len(items) - dec}')
    print('По категориям:', dict(collections.Counter(x['категория'] for x in items.values())))
    print('По редкости:', dict(sorted(collections.Counter(x['редкость'] for x in items.values()).items())))
    if dec_sizes:
        avg = sum(dec_sizes) / len(dec_sizes)
        print(f'Свойств у решающей в среднем {avg:.1f}; у всех {sum(len(x["свойства"].split()) for x in items.values()) / len(items):.1f}')
        if not 6 <= avg <= 9:
            print('ПРЕДУПРЕЖДЕНИЕ: среднее у решающих вне 6..9')
    print('Решающих по главному свойству:')
    for p in NEED + sorted(set(main_dec) - set(NEED)):
        print(f'  {p:16} {props.get(p, {}).get("слово", "?"):22} {main_dec[p]}')
    print('Вещей на свойство (всего):', ', '.join(f'{p} {c}' for p, c in per_prop.most_common()))
    for m in errs:
        print('ОШИБКА', m)
    print('ИТОГ:', 'ошибок нет' if not errs else f'ошибок {len(errs)}')
    sys.exit(1 if errs else 0)


if __name__ == '__main__':
    main()
