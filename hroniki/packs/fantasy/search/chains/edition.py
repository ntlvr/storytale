"""Второй круг. Слепой выпуск из hroniki, с запретом повторного запуска.

Числа серий и размеры полок заданы в задании. Шесть процессов нужны
только для ограничения расхода памяти. map сохраняет порядок зёрен.
"""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from random import Random
from subprocess import check_output
from time import perf_counter

from modules.chains import choose, compatible
from ...base.courage import world
from ..endings.history import initial
from .calibration import read
from .search import search

CONTROL=range(45030001,45030021)


def one(seed):
    rates=read()
    w=world(seed,100)
    start=initial(w)
    w.run()
    begin=perf_counter()
    stories,stats,_=search(w,rates,start)
    return seed,len(w.log)-1,perf_counter()-begin,stories,stats


def selection(pool):
    # Жребий зафиксирован до проверки. Случайная часть только из тех,
    # кто собран и прочитан программой, но не прошёл порог развязки.
    return choose([s for s in pool if s.strong],[s for s in pool if not s.strong],
                  Random(CONTROL.start))


def blind(chosen):
    text=['# Хроники','']
    for n,s in enumerate(chosen,1):
        text.extend([f'## {n}. {s.title}',''])
        text.extend(f'{j}. {line}' for j,(_,line) in enumerate(s.cards,1))
        text.append('')
    return '\n'.join(text)


def proof(chosen,best,revision):
    text=['# Ключ ко второму кругу','',f'Код `{revision}`. Жребий {CONTROL.start}.','']
    for n,s in enumerate(chosen,1):
        group='отбор' if s in best else 'случайная'
        size='длинная' if s.long else 'короткая'
        text.extend([f'## {n}. {group}, {size}', '',
                     f'Мир {s.seed}. Выбор {s.decision}. Поворот {s.pivot}. Конец {s.ids[-1]}.',
                     ' / '.join(s.pattern)+f'. На 12 мирах встретился {abs(s.rank[2])} раз.',
                     f'Сила {s.rank[0]}. Тяжесть {s.rank[1]}.',''])
        for r in s.replies:
            text.append(f'- Участник {r.actor} ответил в {r.event} на {r.reason} (`{r.role}`).')
        text.append('')
        text.extend(f'{i}. '+', '.join(map(str,ns)) for i,(ns,_) in enumerate(s.cards,1))
        text.append('')
    return '\n'.join(text)


def report(rows,revision):
    stats=sum((r[-1] for r in rows),Counter())
    secs=[r[2] for r in rows]
    stages=[('Пути через поворот',stats['walks']),
            ('Согласованы участники, предметы и причины',stats['linked']),
            ('Видно, что получено за плату',stats['explained']),
            ('Чудо участвует в цепочке',stats['magic']),
            ('Есть один герой либо доказанный ответ с последствием',stats['single']+stats['response']),
            ('Конец затронул ставку или участника цепочки',stats['closing']),
            ('Одинаковые пути через разные повороты склеены',stats['closed']),
            ('Понятны роли и соблюдён предел имён',stats['clear']),
            ('Подходит число пунктов',stats['size']),
            ('По одной развязке на решение и длину',stats['long']+stats['short']),
            ('Сильная развязка',stats['pass_long']+stats['pass_short'])]
    text=['# Хроники. Поиск цепочек','',f'Заморозка `{revision}`. В каждом мире 100 лет.',
          f'Всего {sum(r[1] for r in rows)} записей, {stats["pivots"]} возможных поворотов.',
          'От поворота может быть несколько путей. Дальше единица счёта — путь.',
          '', '| Этап | Осталось | Убрано |','|:--|--:|--:|']
    prev=stats['walks']
    for name,n in stages:
        text.append(f'| {name} | {n} | {prev-n} |')
        prev=n
    text.extend(['',f'Собрано длинных {stats["long"]}, коротких {stats["short"]}. '
                 f'Порог прошли {stats["pass_long"]} и {stats["pass_short"]} соответственно.',
                 'Затем действуют ограничения выпуска на повторы, названия, миры и размер полок.',
                 '', '## Десять самых частых рисунков','',
                 'Миры 45000001–45000012. Один и тот же рисунок для одного решения считается один раз. '
                 'Учитываются все собранные варианты до оценки силы конца.',
                 '', '| Цель | Чудо | Ход | Исход | Сколько |','|:--|:--|:--|:--|--:|'])
    for pattern,n in list(read().items())[:10]:
        text.append('| '+' | '.join(pattern)+f' | {n} |')
    text.extend(['','## Время','',f'В среднем {sum(secs)/len(rows):.2f} с на мир. '
                 'Включены индекс, обход и пересказ, исключена симуляция.',
                 '', '| Зерно | Записи | Поиск, с |','|--:|--:|--:|'])
    text.extend(f'| {seed} | {count} | {duration:.2f} |' for seed,count,duration,_,_ in rows)
    text.extend(['','## Ограничения','',
        'Поиск видит только разобранные виды событий. Ответ через пересказ слуха '
        'может пропасть, если нет прямой ссылки на основание. Срезы не восстанавливают '
        'каждую монету. Мотив и цена берутся из записей, при нехватке данных рассказ отбрасывается.',
        'Сходные истории с разной ценой всё ещё возможны. Редкость предпочтительна '
        'при равной силе и тяжести исхода. Нулевая частота на двенадцати мирах не доказывает уникальности.',
        'Проверка не оценивает литературное качество и не моделирует альтернативный ход мира.',''])
    return '\n'.join(text)


def publish(rows,folder,revision):
    chosen,best=selection([s for row in rows for s in row[3]])
    assert Counter(s.long for s in chosen if s not in best)=={True:2,False:2}
    for j,s in enumerate(chosen):
        assert compatible(s,chosen[:j])
        assert s.long==bool(s.replies)
        assert all(ns and line for ns,line in s.cards)
        assert s.cards[-1][0][-1]==s.ids[-1]
    files={'stories.md':blind(chosen),'key.md':proof(chosen,best,revision),
           'report.md':report(rows,revision)}
    for name,body in files.items():
        (folder/name).write_text(body,encoding='utf8',newline='\n')
    return len(chosen)


def main():
    def git(*args):
        return check_output(['git',*args],text=True).strip()
    revision=git('rev-parse','HEAD')
    lock=Path(git('rev-parse','--git-path','chains.lock'))
    # Файл создаётся до первой симуляции и сохраняется даже при сбое.
    with lock.open('x',encoding='ascii') as f:
        f.write(revision+'\n')
    with ProcessPoolExecutor(6) as pool:
        rows=[]
        for row in pool.map(one,CONTROL):
            rows.append(row)
            print(row[0],row[1],round(row[2],2),flush=True)
    print(publish(rows,Path.cwd(),revision))


if __name__=='__main__':
    main()
