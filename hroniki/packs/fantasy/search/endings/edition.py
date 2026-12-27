"""Однократная слепая проверка из hroniki. Числа серий заданы в задании.

До заморозки функцию publish проверяем отдельно на данных настройки.
Процессы независимы, результаты читаем по порядку зёрен. Время мира
и время индекса с отбором измеряем раздельно.
"""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from random import Random
from subprocess import check_output
from time import perf_counter

from ...base.courage import world
from .history import initial
from .search import search, shelf, FILTERS

CONTROL = range(45020001,45020021)
# Воспроизводимый жребий, отдельный от генераторов мира. Число фиксируем
# до испытания, берём номер первого мира серии.
DRAW = CONTROL.start


def one(seed):
    t0 = perf_counter()
    w = world(seed,100)
    start = initial(w)
    w.run()
    t1 = perf_counter()
    good, weak, counts, gaps = search(w,start=start)
    t2 = perf_counter()
    return seed, len(w.log)-1, t1-t0, t2-t1, good, weak, counts, gaps


def draw(pool, weak):
    """Из полностью рассказанных, отклонённых по силе конца. Случайный
    порядок без возвращения. Соблюдаем общий лимит по мирам и поворотам.
    """
    best = shelf(pool)
    rng = Random(DRAW)
    other = list(weak)
    rng.shuffle(other)
    chosen = list(best)
    for s in other:
        if any(s.seed==x.seed or s.signature==x.signature for x in chosen):
            continue
        if sum(s.pattern==x.pattern for x in chosen) >= 2:
            continue
        if sum(s.finale==x.finale for x in chosen) >= 2:
            continue
        chosen.append(s)
        if len(chosen)==len(best)+4:
            break
    if len(chosen)!=len(best)+4:
        # Жребий имеет приоритет над количеством лучших. Уменьшаем
        # полку на одну позицию, не подменяя результаты выбором редактора.
        if not best:
            raise ValueError('Недостаточно независимых полных рассказов')
        return draw([s for s in pool if s.seed!=best[-1].seed],weak)
    rng.shuffle(chosen)
    return chosen, best


def publish(rows, folder, revision):
    pool = [s for row in rows for s in row[4]]
    weak = [s for row in rows for s in row[5]]
    chosen, best = draw(pool,weak)
    stories = ['# Хроники', '']
    key = ['# Ключ', '', f'Код поиска `{revision}`. Жребий `{DRAW}`.', '',
           'Номера событий идут в порядке пунктов. Дуги соединяют показанные события, '
           'внутри дуги могут быть служебные ссылки. Частоты идут от всех решений '
           'в сходном положении к такому же поступку и затем к такому же исходу.', '']
    for n,s in enumerate(chosen,1):
        stories.extend([f'## {n}. {s.title}', ''])
        stories.extend(f'{i}. {text}' for i,text in enumerate(s.cards,1))
        stories.append('')
        tag = 'отбор' if s in best else 'жребий'
        key.extend([f'## {n}. {tag}', '',
                    f'- Мир {s.seed}, фокус `{s.focus}`, выбор №{s.choice}',
                    '- Пункты ' + ', '.join(map(str,s.ids)),
                    '- Дуги ' + ', '.join(f'{a}→{b}' for a,b in s.edges),
                    f'- Поворот `{s.turn}`, группа `{s.pattern}`, частоты `{s.counts}`',
                    f'- Проверенные отношения к моменту выбора `{s.accounts}`',''])
    counts = sum((r[6] for r in rows),Counter())
    tested = sum(counts.values())
    ends = tested - counts[FILTERS[0]] - counts[FILTERS[1]]
    total_search = sum(r[3] for r in rows)
    report = ['# Поиск с конца', '',f'Заморозка `{revision}`. Проверено миров — {len(rows)}.',
              f'Найдено концов с переворотом — {ends}. '
              f'Поиск с индексом в среднем занял {total_search/len(rows):.3f} с на мир.',
              '', '## Воронка', '',
              'Единица учёта — последняя запись. Если путей несколько, учитываем самый далеко '
              'прошедший. В первой строке исходный объём распознанных решений и перемен. '
              'Отсутствие причины здесь означает отсутствие поддержанного пути внутри словаря.',
              '', '| Этап | Отсеяно | Осталось |','|---|---:|---:|',f'| Старт | — | {tested} |']
    left = tested
    for k in FILTERS[:-1]:
        left -= counts[k]
        report.append(f'| {k} | {counts[k]} | {left} |')
    assert left == counts['допущено'] == len(pool)
    report.extend(['','После фильтров действуют ограничения разнообразия по мирам, '
                   'мотивам и последним двум событиям. Подробности отбора в ключе.',
                   '', '## Время в секундах', '',
                   '| Зерно | Записи | Мир | Поиск | Концы | Допуск |','|---|---:|---:|---:|---:|---:|'])
    for seed,size,sim,elapsed,_,_,c,_ in rows:
        count = sum(c.values())-c[FILTERS[0]]-c[FILTERS[1]]
        report.append(f'| {seed} | {size} | {sim:.2f} | {elapsed:.3f} | {count} | {c["допущено"]} |')
    report.extend(['', '## Проверка журнала', '',
                   'При настройке в мире 45010004 отмечена возможная нестыковка. После «Межевого камня» '
                   '(1962) и оживления (2224) записаны изгнания и переезды (6040–6041, 9801–9802). '
                   'В places/council.py принудительное переселение проверяет travel41. '
                   'Требует уточнения, распространяется ли запрет уезжать на принудительное изгнание.',
                   '', 'В deeds/epics.py значение cleanse у cursed_land обозначает бедствие. '
                   'Самостоятельное решение очистить землю из него не следует.',
                   '', 'Редкие решения без указанного мотива и исходных ссылок. '
                   'Указаны зерно, запись, вид и число похожих решений в калибровке. '
                   'Это повод для проверки, доказательства ошибки нет.', ''])
    missing = [f'- {r[0]} · {i} · {k} · {hit} из {n}' for r in rows for i,k,hit,n in r[7]]
    report.extend(missing or ['В поддержанном словаре таких записей не встретилось.'])
    for filename, lines in [('stories.md',stories),('key.md',key),('report.md',report)]:
        with (folder/filename).open('x',encoding='utf8',newline='\n') as out:
            out.write('\n'.join(lines).rstrip()+'\n')
    return counts,ends,total_search


def main():
    folder = Path.cwd()
    if not (folder/'START.md').is_file():
        raise SystemExit('Запускать из hroniki')
    if any((folder/file).exists() for file in ('stories.md','key.md','report.md')):
        raise SystemExit('Выпуск уже существует')
    if check_output(['git','status','--porcelain','--untracked-files=no']):
        raise SystemExit('Сначала зафиксируйте код')
    revision = check_output(['git','rev-parse','HEAD'],text=True).strip()
    # Отметка до запуска защищает и от повторения после прерывания.
    marker = Path(check_output(['git','rev-parse','--git-path','endings.lock'],text=True).strip())
    with marker.open('x') as out:
        out.write(revision)
    rows = []
    # Шесть параллельных веков укладываются в память рабочей машины.
    with ProcessPoolExecutor(6) as workers:
        for row in workers.map(one,CONTROL):
            rows.append(row)
            print(row[0],row[1],round(row[3],3),flush=True)
    print(publish(rows,folder,revision))


if __name__ == '__main__':
    main()
