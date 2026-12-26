"""Reproducible blind issue. Rendering cannot change the draw."""
from rounds.round233 import OUT, ROOT, TRAIN, SAMPLE, read, save, fetch, results
from rounds.validate233 import locked
from packs.fantasy.search.wonder233 import rank, trace_facts
from collections import Counter
import random,json

def pool():
    model=read(OUT/'frequencies.json')
    totals=Counter()
    rows=[]
    lines=[]
    for seed in SAMPLE:
        c,g,_=results((23,seed))
        seen=set()
        for s in rank(g,model):
            key=(s['hero'],s['witness'],tuple(s['actions']),s['finish'])
            if key in seen:
                continue
            seen.add(key)
            if s['beats']>=7:
                lines.append(s)
                c['long']+=1
        c['unique']=len(seen)
        totals.update(c)
        rows.append(dict(seed=seed,**c))
    return sorted(lines,key=lambda s:(-s['score'],s['seed'],s['root'])),totals,rows

def draw(lines):
    rng=random.Random('chernila/23.3/blind/1')
    kinds=Counter()
    chosen={}
    def fits(s):
        return s['seed'] not in chosen and kinds[s['kind']]<3
    def take(s,group):
        chosen[s['seed']]=(s,group)
        kinds[s['kind']]+=1
    for s in lines:
        if fits(s):
            take(s,'верх')
        if len(chosen)==11:
            break
    for i in range(4):
        left=[s for s in lines if fits(s)]
        if not left:
            break
        take(rng.choice(left),'случайная')
    order=list(chosen.values())
    for _ in range(10000):
        rng.shuffle(order)
        if all(a[0]['kind']!=b[0]['kind'] for a,b in zip(order,order[1:])):
            return order
    raise ValueError('нет допустимой перестановки')


def publish():
    from packs.fantasy.search.pitch233 import pitch
    from hashlib import sha256
    from engine.journal import digest
    locked()
    lines,c,rows=pool()
    roll=draw(lines)
    cards=[]
    key=[]
    proof=[]
    warnings=[]
    from rounds.round233 import corpus
    ledger=[]
    for (stage,seed),(years,original) in corpus().items():
        w=fetch((stage,seed))
        if original:
            assert w.checksum==original
        ledger.append(dict(stage=stage,seed=seed,years=years,checksum=w.checksum,archive=original or None))
        del w
    save(OUT/'journals.json',ledger)
    for i,(s,group) in enumerate(roll,1):
        w=fetch((23,s['seed']))
        text,used,issues=pitch(w,s)
        uid=sha256(f"23.3/{w.checksum}/{s['root']}/{s['hero']}".encode()).hexdigest()[:16]
        cards.append(dict(key=uid,text=text))
        key.append(dict(no=i,key=uid,group=group,score=s['score'],seed=s['seed'],kind=s['kind'],flags=s['flags'],
                        frequency=s['frequency'],context=s['context'],result=s['result']))
        detail={e['id']:e for e in trace_facts(w,s)}
        detail.update({n:vars(w.log[n]) for n in used})
        events=[e for n,e in sorted(detail.items())]
        proof.append(dict(no=i,key=uid,checksum=w.checksum,used=used,issues=issues,
                    **{k:s[k] for k in ('seed','hero','opening','root','witness','property','evidence','turn','finish','actions','post','pre','costs')},
                    events=events))
        if issues:
            warnings.append((i,issues))
        assert w.checksum==digest(w)
        del w
    save(OUT/'key.json',key)
    save(OUT/'evidence.json',proof)
    save(OUT/'funnel.json',dict(total=c,worlds=rows))
    body=json.dumps(cards,ensure_ascii=False).replace('</','<\\/')
    html=(ROOT/'desk233.html').read_text('utf8').replace('__DATA__',body).replace('__HASH__',sha256(body.encode()).hexdigest()[:14])
    save(OUT/'index.html',html)
    report(lines,c,rows,roll,warnings)
    print(len(cards),len(warnings),c)


def report(lines,c,rows,roll,warnings):
    scored=read(OUT/'validation.json')
    tests=read(OUT/'controls.json')
    high=[r for r in scored if r['pv']==7]
    low=[r for r in scored if r['pv'] in (2,3,4)]
    pairs=Counter((a['score']>b['score'])-(a['score']<b['score']) for a in high for b in low)
    head=f"Семёрки выше оценок 2–4 в {pairs[1]} из {sum(pairs.values())} пар. Ничьих {pairs[0]}, проигрышей {pairs[-1]}. Цель большинства не достигнута."
    table=['# Проверка по прежним выпускам','',head,'',
           'Всего 20 числовых оценок. Шесть семёрок сравниваются с шестью книгами на 2–4. Ноль у ненайденной истории означает отсутствие совпадения или отказ. Балл поиска не переводится в десятибалльную шкалу. Пять историй 23.2 проверены без приписанной автору оценки.',
           '','|Круг · №|Зерно|Участники старой книги|PV|Новый балл|Что нашлось или причина отказа|',
           '|---|---:|---|---:|---:|---|']
    for a in scored:
        table.append(f"|{a['issue']} · {a['no']}|{a['seed']}|{a['title']}|{a['pv'] or '—'}|{a['score']}|{a['kind'] or a['why']}|")
    table+=['','## Промахи и контрольные судьбы','',
       '* Ратила (20 · 1). После укуса к мести ведёт свидетельство №113410. Ссылка report не проходит, у мести нет доказанного уникального свойства укуса. Линия признания ребёнка имеет свой источник.',
       '* Арид (20 · 2). Жертва в бою, обещание и опека доказаны. Для такой последовательности достаточно обычного врага. Прямое следствие строгой проверки заменой.',
       '* Брун (22 · 5). Кража славы и признание записаны. У признания №97796 нет ссылки на вынужденное молчание. Без доказанного срабатывания закона признание допускает обычное объяснение.',
       '* Норвит (22 · 6). Нашлась только первая часть до смерти №84651. Вторая линия после поднятия №99643 доходит до сопротивления №99691 и ответа хозяина №99692. Действие есть, ответ не признан самостоятельным итогом в 4г. Ирония пропала. Это частичный промах.',
       '* Русанд (22 · 4) получил 43,054 и обошёл даже Малана (14 · 3). Это ложное совпадение по началу. Балл начислен за цену и распространение превращения. Новая линия заканчивается №52795, старая выкупом №28256. Линия оказалась 22-й из 516 в мире. Пожелание отсеять Русанда не выполнено.',
       '* Две четвёрки 14 · 1 и 14 · 9 получили по 41,802. Цена и распространение сами по себе дают высокий балл даже при слабой развязке. Сравнение охватывает совпавшую цепочку, литературное качество карточек не оценивается.',
       '* Ларвит (22 · 7) найден. В принудительной службе №25563 вернулся отказ №1070. Все пять выпусков 23.2 отсеяны. У Глеба (23703, житель 604) нет ни одной выигравшей линии.' if not tests['other'] else '* Нужен разбор линий Глеба.',
       '* Савус, оружейник из мира 1, найден по посмертной любви на этапе 13. Поворот №'+str(tests['love'][0]['turn'])+', балл '+str(tests['love'][0]['score'])+'.',
       '* Ронина проверена на подлинном томе 11, зерно 1. Повторный расчёт этого раннего этапа текущим движком дал другую сумму. Взят сохранённый журнал 1-life.js, его SHA-256 совпал с опубликованным. Поднятие №46526 → изготовление лекарства №49081 → '+str(len(tests['medicine'][0]['cures']))+' исцелений. Изготовитель записан в роли c события make. Он не распознан как исполнитель волшебной работы, а связи remedy не проходят дальше. Потеря на проверке поступка и продолжения. В архивном томе родство восстанавливается по записям рождений, на эту проверку оно не влияет.',
       '','Полные источники находятся в [validation.json](validation.json) и [controls.json](controls.json). Правила и веса после сравнения не менялись. Для следующей версии стоит различать продолжение одного конфликта и вторую самостоятельную линию, проверять совпадение финала архивной книги и учитывать перенос результата через изготовленную вещь. Это предложения, в расчёт они не внесены.']
    save(OUT/'validation.md','\n'.join(table)+'\n')
    kinds=Counter(s['kind'] for s,g in roll)
    dist=Counter(s['kind'] for s in lines)
    sig=Counter(s['signature'] for s in lines)
    out=['# 23.3.1–23.3.3 · Поиск от чуда','',head,'',
         'Слепая вычитка в [index.html](index.html). Ниже есть разбор результатов. [Таблица PV и разбор промахов](validation.md).',
         '','## Что считали','',
         'Этап мира 23 сохранён. 16 миров 24201–24216 дали частоты, 40 миров 24301–24340 дали пересказы. Миры 24401–24440 оставлены для книг. У всех 40 контрольных расчётов выпусков 14, 20, 22 и 23.2 суммы совпали с архивами. Отдельная оговорка о раннем томе 11 есть в проверке Ронины. [Суммы](journals.json) · [Правила](protocol.md) · [Зафиксированные SHA-256](freeze.json).',
         '','За единицу до шага выбора героя взято одно событие-источник. На каждом шаге остаются источники, у которых есть хотя бы одна подходящая версия с тем же героем на всех пройденных проверках.','',
         '|Условие|Осталось|Выбыло|','|---|---:|---:|']
    last=c['wonders']
    for col,title in [('wonders','Чудеса'),('linked','Есть связанное продолжение'),('necessary','4а · Использовано свойство чуда'),('past','4б · Видно прошлое'),('act','4в · Герой действует'),('end','4г · Собрана цепочка с личным итогом'),('budget','4д · Бои и общественные дела в пределах лимита'),('names','4е · Укладывается в лимит имён'),('unique','Разные линии после выбора героя'),('long','Не менее семи предполагаемых фактов')]:
        out.append(f'|{title}|{c[col]}|{last-c[col]}|')
        last=c[col]
    out+=['',f"Проверено {c['examined']} сочетаний чуда и участника, дошло {c['versions']} вариантов с разными героями. Во всех {sum(x['long']>0 for x in rows)} мирах есть кандидаты на пересказ, от {min(x['long'] for x in rows)} до {max(x['long'] for x in rows)} на мир. До семи фактов не дошло {c['unique']-c['long']} линий. Это сырьё поиска. Сколько из них станут полноценными книгами, пока неизвестно.",
       '', 'Проверка прошлого почти ничего не отсекает. Среди затронутых чудом обычно есть хотя бы один взрослый с известным ремеслом. На 4г достаточно события из перечня личных исходов. Бывает, что это только реакция или намерение. На 4д и 4е проверяются записи до разбивки на карточки. Подсчёт различимых фактов включает предысторию, завышая запас материала. Повторное срабатывание одного закона может дать несколько отдельных требований и выплат.',
       '', '## Какие чудеса попали в вычитку','',
       '|Вид чуда|Кандидатов от 7 фактов|В вычитке|Доля|','|---|---:|---:|---:|']
    for k,count in dist.most_common():
        out.append(f'|{k}|{count}|{kinds[k]}|{100*kinds[k]/len(roll):.1f}%|')
    out+=['',f"В запасе {len(sig)} сочетаний вида, поворота и финала. Два самых частых дают {sum(n for _,n in sig.most_common(2))} из {len(lines)} линий. У {sum(s['frequency'][1]==0 for s in lines)} нет контрольного контекста, балл неожиданности равен нулю. В первых одиннадцати без ограничений десять поднятий из могилы и один выход из войска. Лимиты помогают, но разные источники всё ещё могут давать похожее чтение. Две пары в вычитке совпадают по виду, операции поворота и типу финала.",
       '', 'По одному тексту с мира. Сначала взяты 11 лучших доступных по баллу с пределом три на вид. Затем четыре равновероятных выбора среди оставшихся допустимых линий с теми же ограничениями. После каждого выбора мир исключается. Перемешивание исключает соседство одного вида. Порядок воспроизводится, отрисовка начинается после выбора. Ручных замен нет.',
       '', '## Где теряется главная линия','',
       'Проверены все 15 выданных пересказов. Две фразы есть у каждого. Ниже сигналы риска. При втором источнике чудес, пропуске поворота или финале-намерении пересказ сохранён без замены. Для всего запаса короткие тексты не генерировались.','']
    out.extend(f"* №{i} — "+', '.join(notes)+'.' for i,notes in warnings)
    out+=['','В частности, общее обещание может связать далёкие поступки, не объясняя второй исход. Отдельная принесённая извне магия иногда завершает уже другой конфликт. В журнале хватает событий, ограничения ослаблять оснований нет.',
          '', '## По мирам','', '|Зерно|Чудеса|Связь|4а|4б|4в|4г|4д|4е|От 7 фактов|','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for row in rows:
        out.append('|'+'|'.join(str(row[k]) for k in ('seed','wonders','linked','necessary','past','act','end','budget','names','long'))+'|')
    out+=['','[Данные по мирам](funnel.json) · [Журнал и обоснование каждой из 15 историй](evidence.json). Ключ отбора хранится отдельно в key.json. На этом работа остановлена до ответа PV.']
    save(OUT/'report.md','\n'.join(out)+'\n')

