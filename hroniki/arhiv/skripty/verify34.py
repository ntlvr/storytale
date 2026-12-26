"""Сводка двух версий для двух независимых наборов зёрен."""
import csv
from pathlib import Path
from collections import Counter
from evidence import read,CONTROL,FRESH,report

OUT=Path('checks34')
GROUPS=(CONTROL,FRESH[34])
REASONS=dict(suspect_dead='Обвиняемый умер',wrong_action='Судили или атаковали другого',
    wrong_person='До близких дошло только ложное обвинение',no_family='Нет живой родни кроме убийцы',
    no_news='До родных не дошло принятое известие',child='Родственник ещё ребёнок',
    too_young='Все близкие младше девяти лет',withdrawn='Отступили после оценки риска',
    no_goal='Не возникло цели мести',goal_closed='Цель закончилась или отменилась',
    not_started='К делу не приступили',bereaved_dead='Умер близкий',forgotten='Забыли погибшего',
    suspect_captive='Подозреваемый в плену',prisoner='Родственник в плену',
    forbidden='Запрет на нападение',gone='Подозреваемого нет на месте',road='Закрыта дорога',
    in_party='Близкий в чужом отряде',other_goal='Другое обязательство',busy='Занят или не может действовать',
    late='Убийство в последний сезон',forgave='Простили',unresolved='Причина не установлена',
    superseded='Сменилось показание')


def share(a,b):
    return f'{a}/{b} ({100*a/b:.1f}%)' if b else '—'


def collect(version,seed):
    d=read(version,seed)
    r=d['row']
    data=d['details']
    assert not data['changes32']['errors'],(seed,data['changes32']['errors'][:3])
    a=Counter(data['audit34']['counts'])
    a.update({k:r[k] for k in ('threats','first','paid','acted','returned','inherited','none','murder',
                              'oaths','broken','changed_people','changes','changed_choice','long_effects')})
    a.update({k:data['changes33']['counts'].get(k,0) for k in
              ('punishment','friend_warning/retreat','friend_request/punish')})
    assert a['claim_accept']+a['claim_decline']==a['first']
    assert a['beast_accept']+a['beast_refuse']==a['friend_request/punish']
    assert sum(v for k,v in a.items() if k.startswith('unanswered_'))==a['none']
    assert a['cost_service']>=sum(v for k,v in a.items() if k.startswith('service_result_'))
    return dict(seed=seed,stage=version,**a)


def table(c):
    return {
        '1. Умерли от старости среди крупных угроз':share(c['boss_age'],c['threats']),
        'Все предложения выступить лично за 20 миров':c['first'],
        'Из них против крупных злодеев':c['claim_major'],
        'Отказы от личного боя':share(c['claim_decline'],c['first']),
        'Решились на личный бой против крупного злодея':c['major_accept'],
        'После отказа наняли / позвали / учились / вооружились / заработали':
            ' / '.join(str(c['prepare_'+k]) for k in ('hire','recruit','train','arm','work')),
        '2. Видов цен в принятых / оплаченных сделках':
            f"{sum(k.startswith('price_') for k in c)} / {sum(k.startswith('paid_') for k in c)}",
        'После оплаты видно действие или оценку риска':share(c['acted'],c['paid']),
        '3. Содержание и служба вместе':share(c['cost_upkeep']+c['cost_service'],c['returned']),
        'Служба с отдельным исходом':share(sum(n for k,n in c.items() if k.startswith('service_result_')),c['cost_service']),
        'Служба с подтверждённой работой и освобождением':c['service_result_served'],
        '4. Использованные наследственные обязательства':share(c['used_inherited'],c['inherited']),
        'Из них изменили выбор при сравнении с тем же решением без долга':c['changed_inherited'],
        'Отдельно возврат наследственной услуги действием':c['repaid_inherited'],
        'Долг или обида изменили выбор при просьбе / суде / пощаде / браке / мести':
            ' / '.join(str(sum(c['different_'+v] for v in kinds)) for kinds in
                      (('ask','borrow'),('court',),('spare',),('marry',),('avenge',))),
        'Последствия спустя 20 лет без учёбы и земли':c['long_effects'],
        '5. Убийства без суда или мести по адресу':share(c['none'],c['murder']),
        'Записано препятствий для близких':sum(n for k,n in c.items() if k.startswith('block_')),
        '6. Выборы паладина с конкурирующим мотивом':share(c['temptation'],c['oaths']),
        'Спасение / месть / страх, мотивы могут совпадать':' / '.join(str(c['tempt_'+k]) for k in ('kin','revenge','fear')),
        'Срывы при этих решениях':c['broken'],
        '7. Люди, решившие иначе после перемены':share(c['changed_people'],c['changes']),
        'Решений с другим исходом при той же оценке риска':c['changed_choice'],
        '8. Согласия наказать':share(c['beast_accept'],c['friend_request/punish']),
        'Вор отступил / чудовище напало':f"{c['friend_warning/retreat']} / {c['punishment']}",
        '9. Ложное упоминание собственной смерти / проверенные случаи мести за себя':
            f"{c['own_revenge'] if c['stage']==33 else 0} / {c['own_revenge']}"
    }


def main():
    report(34)
    records=[]
    summary=[]
    reasons=[]
    examples=[]
    with open('checks33/control.csv',encoding='utf-8-sig') as f:
        control={int(r['seed']):r['digest'] for r in csv.DictReader(f) if r['stage']=='33'}
    for group in GROUPS:
        for version in (33,34):
            c=Counter()
            for s in group:
                r=collect(version,s)
                records.append(r)
                c.update(r)
                if version==33 and s in control:
                    assert read(33,s)['row']['digest']==control[s],s
                if version==34:
                    for n,d in read(version,s)['details']['kill'].items():
                        if d['answer']=='none':
                            examples.append(dict(seed=s,case=n,who=d['killer'],victim=d['victim'],
                                reason=d['reason'],reports=d['reports'],blocks=d['blocks'],wrong=d['wrong']))
            c['stage']=version
            summary.append(table(c))
            if version==34:
                reasons.append({REASONS[k[11:]]:v for k,v in c.items() if k.startswith('unanswered_')})
    for name,rows in [('audit',records),('cases',examples)]:
        with (OUT/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),restval=0)
            writer.writeheader()
            writer.writerows(rows)
    lines=['# Сравнение на двух группах по 20 веков','',
           'Показатель | Контроль 33 | Контроль 34 | Новые 33 | Новые 34','---|---:|---:|---:|---:']
    for label in summary[0]:
        lacks_record=label.startswith(('Долг или обида','Служба с отдельным','Служба с подтверждённой','После отказа','Отдельно возврат','Записано препятствий'))
        lines.append(' | '.join([label]+['нет записи' if lacks_record and i%2==0 else str(t[label]) for i,t in enumerate(summary)]))
    lines+=['','## Убийства без ответа в мире 34','',
            'Для каждого дела показана одна причина. Сначала проверяем наличие близких и дошедшие сведения. Если поступок был направлен против другого человека, он выделен отдельно. Затем берём последнее записанное препятствие у близкого, получившего верное имя. Это наблюдение, причин может быть несколько. В [списке дел](cases.csv) сохранены все номера сообщений и препятствий.','','Что известно | Контроль | Новые','---|---:|---:']
    for label in dict.fromkeys(k for group in reasons for k in group):
        lines.append(' | '.join([label]+[str(group.get(label,0)) for group in reasons]))
    (OUT/'comparison.md').write_text('\n'.join(lines)+'\n',encoding='utf8')


if __name__=='__main__':
    main()
