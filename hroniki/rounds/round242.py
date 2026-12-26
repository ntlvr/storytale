"""Круг 24.1б. Расширенный поиск: зелье, похищенная душа, сделка; сильные финалы.

Запуск из папки hroniki:
  python -m rounds.round242 cache     миры показа и контроля (журналы в __pycache__/corpus233)
  python -m rounds.round242 scan      сырые варианты старого поиска (`round241.extract`)
  python -m rounds.round242 judge     допуск по старым и новым правилам на ОДНИХ мирах
  python -m rounds.round242 text      карточки всех допущенных
  python -m rounds.round242 publish   полка, отчёт, свидетельства в checks242/

Мир, баллы drama234 и выпуск checks241 не меняются. Настраивали на зёрнах
24601–24620, показываем зёрна 24701–24720, которых при настройке не видели.
"""
import sys
from collections import Counter

from rounds.common import ROOT, TEMP, batch, generate, read, save
from rounds.round241 import controls, extract, journal, raw

OUT = ROOT/'checks242'
WORLDS = tuple(range(24701, 24721))
WORKERS = 4


def samples():
    return [(23, i) for i in WORLDS]


def verdict(key):
    return TEMP/('arcs242-%d-%d.json' % key)


def judge(key):
    """Один мир: старый допуск (для сравнения) и новый. Вход — журнал и scan."""
    from packs.fantasy.search import arcs241; from packs.fantasy.search import arcs242
    from packs.fantasy.search.links242 import Wonders
    w = journal(key)
    before = arcs241.collect(w, read(raw(key)), Wonders(w).a.relative)
    wonders = Wonders(w)
    after = arcs242.collect(w, read(raw(key)), wonders.a.relative)+wonders.cases()
    for s in after:
        # Тема «оборотень» проходит сквозь разные виды чудес, полка её ограничивает.
        s['wolf'] = any(w.log[i].kind == 'harm_choice' and w.log[i].why == 'beast'
                        for i in s['arc']['evidence'])
    after.sort(key=arcs242.ranked)
    save(verdict(key), dict(before=before, after=after, stats=wonders.stats))
    return sum(s['step'] == 3 for s in before), sum(s['step'] == arcs242.ADMITTED for s in after)


def pool(key):
    return read(TEMP/('cards242-%d-%d.json' % key))


def cards(key):
    """Карточки для каждой допущенной сцены мира. Пропуски фраз идут в отчёт."""
    from packs.fantasy.search.arcs242 import ADMITTED
    from packs.fantasy.search.cards242 import Cards
    data = read(verdict(key))
    reader = Cards(journal(key))
    gaps = []
    for s in data['after']:
        if s['step'] != ADMITTED:
            continue
        try:
            s['cards'] = reader.book(s)
        except (KeyError, ValueError, IndexError, AttributeError, TypeError) as err:
            s['gap'] = type(err).__name__+' '+str(err)
            gaps.append((s['kind'], s['signature'][3], s['gap']))
    save(TEMP/('cards242-%d-%d.json' % key), data)
    return gaps


def table(steps, roots, key):
    """Таблица «журнал → сцены → допуск → полка» до и после."""
    counts = [Counter(s[key] for s in rows) for rows in steps]
    lines = ['|Вид чуда|Журнал|Сцены было|Сцены стало|Допуск был|Допуск стал|Полка была|Полка стала|',
             '|---|---:|---:|---:|---:|---:|---:|---:|']
    for name in sorted(set(roots).union(*counts), key=lambda k: (-counts[-1][k], -counts[3][k], -roots[k], k)):
        lines.append('|'+'|'.join([name, str(roots[name]), *(str(c[name]) for c in counts)])+'|')
    lines.append('|Всего|'+'|'.join([str(sum(roots.values())), *(str(len(r)) for r in steps)])+'|')
    return lines


def control_rows():
    """Место семи контрольных историй. В показ их миры не входят."""
    from packs.fantasy.search.arcs242 import ADMITTED, FAILED
    rows = []
    for name, stage, seed, root, end in read(ROOT/'checks241/controls.json'):
        data = read(verdict((stage, seed)))
        row = [name, str(seed)]
        for cases, passed, labels in ((data['before'], 3, FAILED[:3]), (data['after'], ADMITTED, FAILED)):
            good = [s for s in cases if s['step'] == passed]
            found = [(b['step'], s, b) for s in cases if s['root'] == root
                     for b in s['branches'] if b['finish'] == end]
            if not found:
                row.append('нет сцены')
                continue
            step, s, b = max(found, key=lambda t: t[0])
            row.append(f'{good.index(s)+1} из {len(good)}' if step == passed
                       else labels[step]+(': '+b['weak'] if b.get('weak') else ''))
        rows.append(row)
    return rows


def publish():
    from packs.fantasy.search import arcs241; from packs.fantasy.search import arcs242
    data = {k: pool(k) for k in samples()}
    before = [s for d in data.values() for s in d['before']]
    after = [s for d in data.values() for s in d['after']]
    old_good = [s for s in before if s['step'] == 3]
    good = sorted((s for s in after if s['step'] == arcs242.ADMITTED), key=arcs242.ranked)
    old_shelf, shelf = arcs241.select(before), arcs242.select(after)
    gaps = [s for s in good if 'gap' in s]
    if gaps:
        # Нельзя молча заменить историю, для которой не нашлось слов.
        save(OUT/'gaps.json', gaps)
        raise RuntimeError('Нужны фразы, см. gaps.json. Перевыбор запрещён.')
    roots = Counter()
    for k in samples():
        roots.update(read(raw(k))['roots'])
    text = '\n\n'.join(f'{n}.\n'+'\n'.join(f'{i}) {c["text"]}' for i, c in enumerate(s['cards'], 1))
                       for n, s in enumerate(shelf, 1))
    save(OUT/'stories.txt', text+'\n')
    # Все допущенные сцены без текста: по ним тест повторяет отбор полки без кэша миров.
    slim = ('seed', 'hero', 'root', 'witness', 'turn', 'finish', 'step', 'score', 'kind', 'family',
            'line', 'signature', 'wolf', 'namesakes')
    save(OUT/'admitted.json', [{k: s[k] for k in slim} | dict(arc={k: s['arc'][k] for k in ('decision', 'end')})
                               for s in good])
    save(OUT/'evidence.json', [dict(no=n, rank=good.index(s)+1, **s) for n, s in enumerate(shelf, 1)])
    # Снятые новыми правилами: были допущены прежде, теперь нет.
    now = {(s['seed'], s['root'], s['turn'], s['finish']) for s in good}
    texts = {(s['seed'], *arcs241.scene(s)): s for s in after}
    dropped = [texts[k] for s in sorted(old_good, key=arcs241.ranked)
               if (k := (s['seed'], *arcs241.scene(s))) in texts
               and (s['seed'], s['root'], s['turn'], s['finish']) not in now and texts[k]['arc'].get('weak')]
    stats = Counter()
    for d in data.values():
        stats.update(d['stats'])
    lost = Counter(s['step'] for s in after)
    save(OUT/'stats.json', dict(roots=roots, reasons=stats, losses={f: lost[i] for i, f in enumerate(arcs242.FAILED)},
                                admitted=len(good), namesakes=sum(s.get('namesakes', False) for s in good), dropped=Counter(s['arc']['weak'] for s in dropped),
                                lines=Counter(s['line'] for s in good), controls=control_rows(),
                                worlds={k[1]: read(raw(k))['checksum'] for k in samples()}))
    lines = ['# 24.1б · Расширенный поиск', '',
             f'Двадцать новых миров, зёрна {WORLDS[0]}–{WORLDS[-1]}. Старые и новые правила прогнаны на одних и тех же журналах. '
             'Настройка шла на зёрнах 24601–24620. Ручных замен на полке нет.', '',
             *table([before, after, old_good, good, old_shelf, shelf], roots, 'kind'), '',
             '## Где отпадают новые три чуда', '', '|Причина|Случаев|', '|---|---:|',
             *(f'|{k}|{v}|' for k, v in sorted(stats.items())), '',
             '## Где отпадают сцены', '', '|Проверка|Снято|', '|---|---:|',
             *(f'|{f}|{lost[i]}|' for i, f in enumerate(arcs242.FAILED)), f'|допущено|{len(good)}|', '',
             f'Из допущенных {sum(s.get("namesakes", False) for s in good)} не идут на полку: в них два человека с одним именем.', '',
             '## Контрольные истории', '', '|История|Зерно|Было|Стало|', '|---|---:|---|---|',
             *('|'+'|'.join(r)+'|' for r in control_rows()), '',
             '## Десять снятых историй', '',
             'Прежде проходили, теперь нет. По баллу подряд, не больше одной из мира.', '']
    seen = set()
    for s in dropped:
        if s['seed'] in seen or len(seen) == 10:
            continue
        seen.add(s['seed'])
        lines += [f"{len(seen)}. Зерно {s['seed']}, события {s['root']} → {s['finish']}. "
                  f"{s['arc']['weak'].capitalize()}. "+' '.join(removed(s)), '']
    save(OUT/'report.md', '\n'.join(lines)+'\n')
    print(len(old_good), '->', len(good), 'полка', len(shelf), Counter(s['kind'] for s in shelf))


def removed(s):
    """Короткий пересказ снятой сцены прежним рассказчиком круга 24.1."""
    from packs.fantasy.search.pitch241 import Pitch
    try:
        return Pitch(journal((23, s['seed']))).brief(s)['lines']
    except (KeyError, ValueError, IndexError, AttributeError, TypeError) as err:
        return [f'Прежний рассказчик не нашёл фразы ({err}).']


STEPS = dict(scan=extract, judge=judge, text=cards)
if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    TEMP.mkdir(exist_ok=True, parents=True)
    for step in sys.argv[1:]:
        if step == 'cache':
            keys = [k for k in controls()+samples() if k[0] != 11]   # круг 11 читается из архива
            for k, n in batch(generate, [(k, (100, '')) for k in keys], WORKERS):
                print(k, n, flush=True)
        elif step == 'publish':
            publish()
        else:
            for k, n in batch(STEPS[step], samples()+(controls() if step != 'text' else []), WORKERS):
                if n:
                    print(step, k, n, flush=True)
