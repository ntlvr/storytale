from round233 import ROOT,TEMP,batch,generate,fetch,read,save
import sys
OUT=ROOT/'checks241'
WORLDS=tuple(range(24601,24621))
if __name__=='__main__' and 'cache' in sys.argv:
    OUT.mkdir(exist_ok=True)
    TEMP.mkdir(exist_ok=True,parents=True)
    for (key,_),n in batch(generate,[((23,i),(100,'')) for i in WORLDS],4):
        print(key,n,flush=True)

def journal(key):
    if key[0]==11:
        from control233 import load_volume
        return load_volume(ROOT/'chronicles_fates'/f'round-{key[0]}'/f'{key[1]}-life.js')
    return fetch(key)

def extract(key):
    from packs.fantasy.drama241 import Index,kind,order
    from collections import Counter
    from run import digest
    w=journal(key)
    assert digest(w)==w.checksum
    idx=Index(w)
    model=read(ROOT/'checks234/model.json')
    cases=list(idx.proposals())
    for s in cases:
        order([s],model)
    data=dict(checksum=w.checksum,stage=w.stage,seed=w.seed,stats=idx.stats,
              roots=Counter(kind(e) for e in idx.a.roots),cases=cases)
    idx.act.cache_clear()
    save(raw(key),data)
    return len(cases)

def raw(key):
    return TEMP/('draft241-%d-%d.json'%key)

def samples():
    return [(23,i) for i in WORLDS]

def controls():
    return [(a,b) for _,a,b,_,_ in read(OUT/'controls.json')]
if __name__=='__main__' and 'scan' in sys.argv:
    for k,n in batch(extract,controls()+samples(),4):
        print(k,n,flush=True)

def judged(key):
    return TEMP/('arcs241-%d-%d.json'%key)

def judge(key):
    from packs.fantasy.arcs241 import collect
    from packs.fantasy.wonder233 import Atlas
    w=journal(key)
    data=read(raw(key))
    assert w.checksum==data['checksum']
    a=Atlas(w)
    result=collect(w,data,a.relative)
    save(judged(key),result)
    return len(result),sum(s['step']==3 for s in result)

def all_cases():
    return [s for key in samples() for s in read(judged(key))]

if __name__=='__main__' and 'judge' in sys.argv:
    for k,n in batch(judge,controls()+samples(),4):
        print(k,n,flush=True)


def drafts(key):
    from packs.fantasy.pitch241 import Pitch
    from packs.fantasy.read234 import project
    w=journal(key)
    reader=Pitch(w)
    stories=read(judged(key))
    for s in stories:
        if s['step']!=3:continue
        try:
            reader.read(project(s))
        except (KeyError,ValueError,IndexError,AttributeError,TypeError) as err:
            s['old_gap']=type(err).__name__+' '+str(err)
        try:
            s['preview']=reader.brief(s)
        except (KeyError,ValueError,IndexError,AttributeError,TypeError) as err:
            s['gap']=type(err).__name__+' '+str(err)
    save(rendered(key),stories)
    return [s['gap'] for s in stories if 'gap' in s]

def rendered(key):
    return TEMP/('pitch241-%d-%d.json'%key)

def pool():
    return [s for k in samples() for s in read(rendered(k))]

if __name__=='__main__' and 'text' in sys.argv:
    for k,gaps in batch(drafts,samples(),4):
        if gaps:print(k,gaps[:6],flush=True)


def validate_controls():
    from packs.fantasy.arcs241 import FAILED
    result=[]
    for name,stage,seed,root,end in read(OUT/'controls.json'):
        cases=read(judged((stage,seed)))
        allowed=[s for s in cases if s['step']==3]
        found=[(s,b) for s in cases if s['root']==root for b in s['branches'] if b['finish']==end]
        item=dict(name=name,stage=stage,seed=seed,root=root,finish=end,total=len(allowed))
        if not found:
            item['status']='вне заготовок drama234'
        else:
            s,b=max(found,key=lambda p:p[1]['step'])
            item.update(hero=s['hero'],turn=s['turn'],fallback=s['fallback'],decision=b['decision'])
            if b['step']==3:
                rank=allowed.index(s)+1
                item['status']=f"{rank} из {len(allowed)}"
            else:item['status']=FAILED[b['step']]
        result.append(item)
    return result

def histogram(name,key,steps,roots):
    from collections import Counter
    columns=[Counter(s[key] for s in rows) for rows in steps]
    keys=set(roots).union(*columns)
    lines=['','## '+name,'','|Группа|Журнал|Сцены|Допуск|Первые 10|Есть фраза из первых 10|Есть фраза из допуска|Полка|',
           '|---|---:|---:|---:|---:|---:|---:|---:|']
    for label in sorted(keys,key=lambda k:(-columns[-1][k],-columns[1][k],k)):
        first=roots[label] if roots else '—'
        lines.append('|'+label+'|'+str(first)+'|'+'|'.join(str(c[label]) for c in columns)+'|')
    lines.append('|Всего|'+str(sum(roots.values()) if roots else '—')+'|'+'|'.join(str(len(c)) for c in steps)+'|')
    return lines

def publish():
    from collections import Counter
    from hashlib import sha256
    import json
    from packs.fantasy.arcs241 import select,ranked,FAILED,scene
    cases=pool()
    eligible=sorted([s for s in cases if s['step']==3],key=ranked)
    chosen=select(cases)
    # Neither the renderer nor its diagnostics are consulted in forming the shelf.
    assert [ranked(s) for s in chosen]==[ranked(s) for s in select(all_cases())]
    assert len({(s['seed'],*scene(s)) for s in cases})==len(cases)
    assert len({s['seed'] for s in chosen})==len(chosen)
    assert max(Counter(s['family'] for s in chosen).values(),default=0)<=3
    assert max(Counter(s['line'] for s in chosen).values(),default=0)<=2
    missing=[s for s in eligible if 'preview' not in s]
    gaps=[s for s in eligible if 'old_gap' in s]
    save(OUT/'gaps.json',dict(initial=gaps,remaining=missing))
    if missing:raise RuntimeError('Нужны фразы, см. gaps.json. Перевыбор запрещён.')
    desk=[]
    rows=[]
    for no,s in enumerate(chosen,1):
        text=' '.join(s['preview']['lines'])
        key=sha256((str(s['seed'])+text).encode()).hexdigest()[:16]
        assert 3<=len(s['preview']['lines'])<=5
        desk.append(dict(key=key,text=text))
        rows.append(dict(no=no,key=key,rank=eligible.index(s)+1,**s))
    save(OUT/'index.html',(ROOT/'desk241.html').read_text('utf8').replace('__STORIES__',json.dumps(desk,ensure_ascii=False).replace('</','<\\/')))
    save(OUT/'stories.txt','\n\n'.join(f"{i}. {s['text']}" for i,s in enumerate(desk,1))+'\n')
    save(OUT/'evidence.json',rows)
    save(OUT/'scenes.json',[{k:v for k,v in s.items() if k not in ('weight','preview','old_gap')} for s in cases])
    ledger=[]
    roots=Counter()
    stats=Counter()
    for k in samples():
        data=read(raw(k));roots.update(data['roots']);stats.update(data['stats'])
        ledger.append(dict(stage=k[0],seed=k[1],sha256=data['checksum'],sources=sum(data['roots'].values()),
                    variants=len(data['cases']),scenes=sum(s['seed']==k[1] for s in cases),
                    eligible=sum(s['seed']==k[1] for s in eligible),shown=any(s['seed']==k[1] for s in chosen)))
    assert sum(t['variants'] for t in ledger)==sum(s['variants'] for s in cases)
    control=validate_controls()
    empty=sum(not x['eligible'] for x in ledger)
    losses=Counter(s['step'] for s in cases)
    top=eligible[:10]
    steps=[cases,eligible,top,[s for s in top if 'preview' in s],[s for s in eligible if 'preview' in s],chosen]
    save(OUT/'stats.json',dict(ledger=ledger,opening=stats,losses={label:losses[i] for i,label in enumerate(FAILED)},
          empty=empty,controls=control,roots=roots,top=top,by_step=[{k:Counter(s[k] for s in g) for k in ('family','kind','line')} for g in steps]))
    total=sum(t['variants'] for t in ledger)
    lines=['# 24.1 · Проверка отбора','',
        f"На {len(ledger)} новых мирах этапа 23, зёрна {min(WORLDS)}–{max(WORLDS)}, вышло {len(eligible)} допущенных сцен. Без кандидатов осталось {empty} миров. В показ вошли {len(chosen)} разных миров. Ручных замен нет.",
        '',f"На полке {len(set(s['line'] for s in chosen))} разных дуг и {len(set(s['family'] for s in chosen))} видов чудес. У механизма есть предел. Схожие начала и способы спасения могут повторяться при разных решениях героев. Особенно заметны пересадки, полнолуния и спасение песней. Две истории о мертвецах и одна о личе тоже тематически близки.",
        '', '## Где сужается выбор','',
        f"Проверка вступления не прошла у первого героя в {stats['opening_failed']} сырых вариантах. В {stats['opening_recovered']} из них нашёлся другой участник развязки со вступлением. Остальные {stats['opening_failed']-stats['opening_recovered']} отпали до фильтров drama234. Это ещё не число спасённых сцен.",
        '',f"Число вариантов после условий drama234 составило {total}. Число сцен после объединения по герою, источнику и повороту составило {len(cases)}. Совмещено {total-len(cases)} вариантов, максимум в одной сцене {max(s['variants'] for s in cases)}. В {sum(s['fallback'] for s in cases)} сценах героя сменили на проверке вступления. Из них прошли допуск {sum(s['fallback'] for s in eligible)}. Дополнительно у {sum(s['agency_switch'] for s in eligible)} допущенных сцен герой сменился при проверке решения.",
        '', 'Внутри сцены проверяются все ветви. При пассивном первом герое поиск также проверяет решение других участников развязки с подтверждённым вступлением. Если допуска нет, учитывается последний пройденный шаг. Ветви сами по себе мест на полке не получают.',
        '', '|Проверка|Снято|Осталось|','|---|---:|---:|']
    for i,label in enumerate(FAILED):
        lines.append(f'|{label}|{losses[i]}|{sum(s["step"]>i for s in cases)}|')
    lines+=['|нет фразы|0|'+str(len(eligible))+'|','',
            'Развязки, требующие нападения в период неподвижности, не удостоверяют выбор. Симуляция здесь не исправлялась. На этапе допуска потеря облика сама по себе, обычная плата и принудительная работа не дают права на полку. В зачёт идут, например, зафиксированное спасение от смерти, разрыв подчинения за цену или новая дружба по решению мстителя.',
            '', 'Сохранены оценки drama234 и модель из checks234/model.json. Архив дополнительных вариантов echo235 не используется. Порядок при равенстве задаёт воспроизводимый хеш. Первые десять показаны до квот. Полка берёт по баллу, максимум одну историю из мира, две с одной дугой, три с одним видом чуда. Один и тот же вид чуда с тем же действием, решением и исходом повторно не берётся. Порядок чтения разносит родственные темы. Для квоты поднятие, духи, служба в войске мёртвых и их плата считаются вместе. Лич относится к превращениям.',
            '', 'Журнал содержит источники чудес. Дуги выводятся из причинных связей при сборе сцен, поэтому для них первая измеримая колонка — сцены. Первые десять не ограничивают пул для полки.']
    lines+=histogram('Виды чудес','kind',steps,roots)
    lines+=histogram('Дуги по решению и перемене','line',steps,{})
    lines+=['','## Текст','',f'Снято текстом 0. Десяти выбывших по тексту нет. Для сравнения старый двухфразовый read234 не смог обработать {len(gaps)} допущенных сцен. Во всех этих случаях реликвия спасала владельца без ссылки на память о другом человеке. Добавлены фразы для самостоятельной защиты владельца. Повторная проверка прошла на всех допущенных сценах. Это проверка наличия фразы, без оценки качества редактором 24.2.',
            '', '|Зерно|Событие|Раньше|Теперь|','|---|---:|---|---|']
    for s in gaps[:10]:lines.append(f"|{s['seed']}|{s['finish']}|{s['signature'][3]}|есть фраза|")
    lines+=['','## Контроль вне показанных миров','', 'Место среди допущенных сцен своего мира до квот. Для исключённой ветви указана причина именно этой ветви.','',
            '|Контроль|Зерно|Источник → проверяемое событие|Место или отказ|','|---|---:|---|---|']
    for c in control:lines.append(f"|{c['name']}|{c['seed']}|{c['root']} → {c['finish']}|{c['status']}|")
    lines+=['',(OUT/'control-notes.md').read_text('utf8').strip(),
            '', '## Материалы','',
            'Результаты и номера событий находятся в [evidence.json](evidence.json). [Все сцены](scenes.json) содержат факты дуги и альтернативные развязки. В [статистике](stats.json) есть суммы журналов, первые десять, контроль и расклад по мирам. [Пропуски фраз](gaps.json) зафиксированы до и после.',
            '', 'Редактор, карточки и отдельное исправление мира ещё не запускались. Двадцатка 23.6 не использовалась как оценки PV.']
    save(OUT/'report.md','\n'.join(lines)+'\n')
    print(len(cases),len(eligible),len(chosen),empty,stats,flush=True)

if __name__=='__main__' and 'publish' in sys.argv:
    publish()

