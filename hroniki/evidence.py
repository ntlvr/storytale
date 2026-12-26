"""Собрать отчёт по сохранённым столетиям. python evidence.py 27"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path
from centuries import CACHE,CONTROL,FRESH


def read(stage,seed):
    return json.loads((CACHE/f'{stage}-{seed}.json').read_text(encoding='utf8'))


def totals(items):
    return Counter({k:sum(x['row'][k] for x in items)
                    for k,v in items[0]['row'].items() if type(v)==int})


def report(stage):
    out=Path(f'checks{stage}')
    out.mkdir(exist_ok=True)
    lines=[f'# Измерения мира {stage}','',
        'Время в секундах от создания мира до конца века. Печать и разбор журнала исключены. '
        'В CSV столбец parallel хранит первый замер, если потребовался отдельный повтор. '
        'При повторе проверяется совпадение отпечатков. Население включает войска. '
        'Деньги в кошельках живых людей и в казне считаются отдельно. '
        'В таблицах суммы за 20 миров, время — максимум одного века.','']
    for name,seeds in [('control',CONTROL),('fresh',FRESH[stage])]:
        before,after=([read(v,i) for i in seeds] for v in (stage-1,stage))
        rows=[r['row'] for r in before+after]
        with (out/f'{name}.csv').open('w',encoding='utf-8-sig',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
            writer.writeheader()
            writer.writerows(rows)
        # Подробные доказательства отдельно от краткого отчёта.
        with (out/f'{name}.json').open('w',encoding='utf8') as f:
            json.dump({x['row']['seed']:{k:v for k,v in x['details'].items() if k!='lives'}
                       for x in after},f,ensure_ascii=False,indent=1 if stage<30 else None)
        if name=='fresh':
            (out/'lives.md').write_text('\n\n'.join(after[0]['details']['lives']),encoding='utf8')
        title='Контроль' if name=='control' else 'Новые миры'
        lines.extend([f'## {title}, {seeds[0]}–{seeds[-1]}','',
                      f'Показатель | Мир {stage-1} | Мир {stage}','---|---:|---:'])
        old,new=totals(before),totals(after)
        for k,label in dict(population='Население',named='Жители с именами',troops='Войска',
                            cash='Деньги людей',treasury='Казна',duels='Схватки',battles='Сражения',
                            invasions='Вторжения',events='События').items():
            lines.append(f'{label} | {old[k]} | {new[k]}')
        times=[max(r['row']['seconds'] for r in group) for group in (before,after)]
        lines.extend([f'Век, с | {times[0]} | {times[1]}',''])
        details=[r['details'] for r in after]
        threats=sum(bool(x['paths']) for x in details)
        campaigns=sum(any(s[1]=='invasion' for p in x['paths'].values() for s in p['steps']) for x in details)
        why=Counter(p['reason'] for x in details for p in x['paths'].values())
        methods=Counter(t[3] for x in details for t in x['boss'])
        lines.extend([f"- Характер изменился у {new['changes']} человек. Увеличений черты {new['increased']}, "
            f"уменьшений {new['decreased']}. При той же оценке риска изменился выбор у {new['changed_people']} "
            f"человек, всего {new['changed_choice']} раз.",
            f"- Отношения сдвинули порог риска {new['trust']} раз. Прощений {new['forgiven']}. "
            f"Первых предложений личному врагу {new['first']}. Прозвищ {new['names']}.",
            f"- Крупные угрозы в {threats}/20 мирах, из них до вторжения дошли в {campaigns}. "
            f"Всего {new['threats']} человек. Мотивы {dict(why)}. Оценок сил {new['councils']}, ожиданий {new['wait']}.",
            f"- Гибель опасных чудовищ и крупных злодеев по способу победы {dict(methods)}.",
            f"- Убийств между людьми {new['murder']}. Первым ответом стал суд в {new['trial']} случаях, "
            f"нападение из мести в {new['revenge']}, без обоих исходов {new['none']}. "
            f"Отдельно ошибки в выборе обвиняемого, дошедшие до суда или нападения, в {new['wrong']} делах.",
            f"- Паладины выбирали {new['oaths']} раз, срывов {new['broken']}.",''])
        if stage>=28:
            from witness28 import summary
            lines+=summary(stage,after)
        if stage>=30:
            from witness30 import overview
            section=overview(after)
            if stage>=31:
                section=[line.replace('Передач обычая ученику','Передач обычая в семье и при обучении')
                         .replace('Повлияли на выбор или траты','Повлияли на выбор учителя, предложения или разделение расходов')
                         for line in section]
            lines+=section
        if stage>=31:
            from witness31 import overview31
            section=overview31(after)
            if stage>=32:
                section=[s.split(' Подарков ')[0] if ' Подарков ' in s else s for s in section]
                section.append('- См. [проверку поступков](audit.md).' if stage==32 else '- См. [проверку поступков и разорений](audit.csv).')
            lines+=section
        print(title, times, threats, methods)
    (out/'numbers.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    report(int(sys.argv[1]))
