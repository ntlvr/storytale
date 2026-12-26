"""Independent stock reconstruction from journal movements only."""
from collections import Counter,defaultdict
from engine.runtime import YEAR
from .russian import Reader
from .shadow23 import degree,odds

def replay(w):
    people=Counter()
    graves=Counter()
    armies=Counter()
    emerged=Counter()
    used=set()
    dust=0
    seen=Counter()
    expected=0.
    for e in w.log[1:]:
        k,d,j=e.kind,e.delta,e.loc
        if k=='census':
            people[j]=d['living']
            graves[j]=d['graves']
        elif k=='devastation':
            people[j]-=d['loss']
            graves[j]+=d['loss']
            assert people[j]==d['living'] and 0<=d['after']<=d['before']
        elif k=='relief_battle':
            assert armies[d['host']]==d['size'] and 0<=d['loss']<=d['size']
            assert (d['roll']<odds(d['power'],d['enemy']))==(e.why=='win')
            armies[d['host']]-=d['loss']
            graves[j]+=d['loss']
        elif k=='returns':
            people[j]+=d['births']-d['loss']
            graves[j]+=d['loss']-d['cleared']
            dust+=d['cleared']
            assert people[j]==d['living'] and graves[j]==d['graves'],e
        elif k=='migration':
            people[j]-=d['moved']
            people[d['dest']]+=d['moved']
        elif k=='emerge':
            emerged[e.day//YEAR]+=1
            people[j]-=1
        elif k=='commission':
            key=e.day//YEAR,e.a
            assert key not in used,e
            used.add(key)
        elif k=='muster':
            for loc,num in d['origin']:
                people[loc]-=num
                armies[d['host']]+=num
                assert people[loc]>=0
            assert armies[d['host']]==d['total']
        elif k=='army_pay':
            armies[d['host']]-=d['deserted']
            people[j]+=d['deserted']
            assert armies[d['host']]==d['remaining']
        elif k=='raise_host':
            graves[j]-=d['raised']
            armies[d['host']]+=d['raised']
            assert armies[d['host']]==d['total'] and graves[j]==d['left']
        elif k=='host_free':
            assert w.armies[d['host']].dead and d['raised_by']==e.a
            assert armies[d['host']]==d['released']
            armies[d['host']]=0
            seen['released_host']+=d['released']
        elif k=='crumble':
            armies[d['host']]-=d['dust']
            dust+=d['dust']
            assert armies[d['host']]==d['remaining']
        elif k=='demobilize':
            armies[d['host']]-=d['returned']
            assert armies[d['host']]==0
            for loc,num in d['places'].items():
                people[loc]+=num
        elif k=='field_battle':
            assert degree(d['probability'])==e.why
            assert (d['roll']<odds(d['left'],d['right']))==(e.a==d['attacker'])
            seen[e.why]+=1
            seen[d['fate']]+=1
            for i,count,lost,team in zip(d['hosts'],d['counts'],d['losses'],d['rolls']):
                assert armies[i]==count and 0<=lost<=count
                armies[i]-=lost
                if w.armies[i].dead:
                    dust+=lost
                else:
                    graves[j]+=lost
                expected+=len(team)*lost/count
                seen['served']+=len(team)
        elif k in ('kill','capture') and e.why=='campaign':
            seen[k]+=1
        else:
            continue
        assert people[j]>=0 and graves[j]>=0
    for i,p in w.provinces.items():
        assert (p.people,p.graves)==(people[i],graves[i]),(i,p,people[i],graves[i])
    assert dust==w.cleared and max(emerged.values(),default=0)<=5
    if w.stage>=26:
        assert seen['released_host']==w.inventory()['free_dead']
    assert all(u.size==armies[i] for i,u in w.armies.items())
    alive={i for s in w.s.values() for i in s.people}
    assert alive=={x.id for x in w.p.values() if x.alive and not x.beast}
    deaths=sum(not x.beast and not x.alive for x in w.p.values())
    transformed={e.a for e in w.log[1:] if e.kind=='form_change' and e.delta.get('wild')}
    newborn=sum((not x.beast or x.id in transformed) and x.id>w.initial_named
                and x.id not in w.promotions for x in w.p.values())
    assert len(alive)==w.initial_humans+newborn+len(w.promotions)-deaths-len(transformed)
    if w.stage>=37:
        revived={e.b:e.c for e in w.log[1:] if e.kind=='second_life'}
        assert revived==w.returned37 and len(set(revived.values()))==len(revived)
        assert all(w.p[j].former==i and w.p[i].death in w.spent_graves
                   and not w.p[i].alive for i,j in revived.items())
        newborn-=len(revived)
    return dict(expected=round(expected,4),newborn=newborn,deaths=deaths,
                max_emerged=max(emerged.values(),default=0),**seen)

def measure(w):
    result=replay(w)
    names=Reader(w).names
    def person(i):
        return f'{names[i]} №{i}' if i else ''
    def year(n):
        return w.log[n].day//YEAR+1 if n else None
    waves=[]
    for c in w.waves:
        d=w.powers[c.who]
        e=w.log[c.start]
        last=w.log[c.end] if c.end else None
        consequences=w.log[d.end] if d.end else None
        waves.append(dict(kind=c.kind,who=person(c.who),hero=c.who,origin=d.origin,why=e.why,
            since=year(d.origin),start=year(c.start),event=c.start,target=w.d.PLACES[c.goal],
            forces=c.size,pressure=e.delta['pressure'],victims=e.delta['victims'],allies=len(e.delta['clients']),
            finish=year(c.end),conclusion=c.end,result=c.result or 'open',
            battles=c.steps,fallen=c.loss,named=c.named,opponents=[person(i) for i in sorted(c.sides)],
            taken=[w.d.PLACES[i] for i in c.taken],held=[w.d.PLACES[i] for i in last.delta['held']] if last else [],
            throne=person(last.c) if last else '',later=consequences.why if consequences else '',
            last=d.end,until=year(d.end),killer=person(consequences.b) if consequences and consequences.kind=='power_end' else ''))
    def peak(u):
        return max((w.log[n].delta.get('total',0) for n in u.history),default=0)
    figures=defaultdict(Counter)
    for i,d in w.powers.items():
        figures[d.kind].update(actors=1,events=len(set([d.origin,*d.events])),invasions=int(bool(d.campaign)))
    return dict(flows=w.flows,rolls=w.rolls[::10],account=result,waves=waves,
             promoted=w.promotions,figures=figures,armies=[peak(u) for u in w.armies.values() if peak(u)],
             buried=sum(1 for u in w.armies.values() if u.dead and peak(u)),
             shadow_seconds=round(w.shadow_seconds,4),decisions=round(w.decision_seconds,4),
             counts={k:w.hits[k] for k in ('field_battle','league','sortie','kin_at_arms','homecoming','dark_service',
                        'designate','seek_life','power_end','occupation','liberation','infiltrate','annex')},
             trace=w.pressures,resilience=w.resilience,
             short=str([(c['kind'],c['start'],c['result'],c['fallen']) for c in waves]))

from statistics import mean,median
import json

TYPES=dict(tyrant='тиран',changed='превращённый',dragon='дракон',necromancer='некромант')
MOTIVES=dict(grave='поднятие павших',gold='сбор золота',hunger='новый голод после превращения',
             grudge='старые обиды',victory='капитан после победы',border='война за землю',conquest='захват земли')
ENDS=dict(rule='захват власти',routed='разбит',split='раздел',age='смерть от старости',mutiny='мятеж',
          slain='убит',betrayal='измена своих',deal='выкуп',captured='плен',open='война продолжается',
          plague='мор',hunger='голод')

def report(out,base,old,other,verify,rows,shelf):
    text=['# Круг 23.1–23.2 · Народ, войска и угрозы','',
          'Проверка мира до переработки поиска. [Пять книг](index.html) · [Тексты](stories.txt) · [События карточек](evidence.json) · [Переписи](population.csv) · [Войны по мирам](invasions.csv)','']
    put=text.append
    def table(headers,lines):
        put('| '+' | '.join(headers.split('/'))+' |')
        put('|'+'---|'*len(headers.split('/')))
        for line in lines:
            put('| '+' | '.join(map(str,line))+' |')
        put('')
    def wars(L):
        return [c for r in L for c in r['waves']]
    def comparison(label,L):
        a=wars(L)
        starts=[c['start'] for c in a]
        return [label,len(L),sum(bool(r['waves']) for r in L),len(a),median(starts),
                sum(65<=n<=85 for n in starts),sum(len(c['battles'])<2 for c in a),
                *(sum(any(c['kind']==k for c in r['waves']) for r in L) for k in TYPES)]
    put('## Частота и сроки')
    put('')
    put('Началом считаю открытое объявление похода с реальным войском, выбранной целью и бегством жителей. Короткие походы включены в общий счёт. Столбцы видов считают миры. В одном мире может быть два похода. Пятёрка для чтения в замер не входит.')
    put('')
    table('Зёрна/Миров/С походом/Походов/Медиана начала/В 65–85/Менее двух боёв/Тиран/Превращённый/Дракон/Некромант',
        [comparison(k,L) for k,L in [('19012–19043',base),('23601–23616',other),('23801–23832',verify),('Всего',base+other+verify)]])
    put('Первые 32 мира служили для настройки. Следующие 16 выявили двойной учёт силы некроманта. После исправления отдельно проверены 32 новых мира. Календарь не входит в расчёт напряжения. На него влияют потери, мобилизация, дань, бегство, голод, эпидемии, разрушенные места с могилами и слабая власть. Переселение, расчистка могил и окончание войны его снижают.')
    put('')
    put('Результат нестабилен между сериями. Для требования о многолетней войне отдельно считаю случаи с двумя полевыми сражениями или больше. В них не входят сорванные вторжения, быстрые победы и часть незавершённых войн.')
    put('')
    table('Серия/Миров с двумя боями одной войны/До 65 года/65–85/После 85 года',
          [[L[0]['seed'],sum(any(len(c['battles'])>=2 for c in r['waves']) for r in L),
             *[sum(lo<=c['start']<=hi for c in wars(L)) for lo,hi in [(1,64),(65,85),(86,100)]]]
             for L in [base,other,verify]])
    put('## Первые 32 мира')
    put('')
    table('Зерно/Угроза и первое дело/Начало/Конец/Исход/Погибло/Земли под властью на исходе',
       [[r['seed'],f'{TYPES[c["kind"]]} {c["who"]}, {MOTIVES[c["why"]]} в {c["since"]} г.',c['start'],c['finish'] or '—',
          ENDS.get(c['result'],c['result']),c['fallen']+c['named'],', '.join(c['held']) or '—'] if c else [r['seed'],'—','—','—','—','—','—']
          for r in base for c in r['waves'] or [None]])
    put('Погибшие включают потери живых в полевых битвах похода, именных участников и смерть самой угрозы во время войны. Гибель уже поднятых не считается второй смертью. Косвенные потери от голода и мора не приписываются походу.')
    put('')
    put('### Войска и сохранение численности')
    put('')
    def total(key):
        return sum((Counter(r[key]) for r in base),Counter())
    f=total('flows')
    acc=total('account')
    cnt=total('counts')
    sizes=[i for r in base for i in r['armies']]
    put(f'За 32 века было {len(sizes)} войск, в среднем {len(sizes)/32:.1f} на век. Из них {sum(r["buried"] for r in base)} войск мёртвых. Медиана наибольшего состава каждого войска равна {median(sizes):g}, максимум {max(sizes)}. От 200 до 2 000 бойцов набрали {sum(200<=i<=2000 for i in sizes)} войск. Десять тысяч и больше набрали {sum(i>=10000 for i in sizes)}. Большие армии встречаются реже ориентира.')
    put('')
    put(f'Из населения призвано {f["muster"]}, вернулось {f["home"]}, дезертировало {f["deserted"]}, пало {f["fallen"]}, осталось на службе {sum(r["rolls"][-1]["troops"] for r in base)}. Из кладбищ поднято {f["raised"]}, обращено в прах {f["dust"]}, осталось в строю {sum(r["rolls"][-1]["dead"] for r in base)}. Очищено захоронений без поднятия {f["cleared"]}.')
    put('')
    put(f'Битв {cnt["field_battle"]}, атакующая сторона победила {acc["taken"]} раз, оборонявшаяся {acc["held"]}. Разгромов {acc["rout"]}, уверенных побед {acc["clear"]}, трудных {acc["narrow"]}, вопреки ожиданиям {acc["upset"]}. Союзов {cnt["league"]}, вылазок {cnt["sortie"]}.')
    put('')
    put(f'Именных выходов в поле {acc["served"]}, погибло {acc["kill"]} при ожидании {acc["expected"]:.1f} по долям потерь, попало в плен {acc["capture"]}, встреч с поднятыми родственниками {cnt["kin_at_arms"]}. Из тени вышло {sum(len(r["promoted"]) for r in base)}, максимум {max(r["account"]["max_emerged"] for r in base)} за год на мир. На пробной полке в составе персонажей {sum(len(set(r["promoted"])&set(s["cast"])) for r,s in zip(rows,shelf))} из {sum(len(r["promoted"]) for r in rows)} вышедших на пяти зёрнах.')
    put('')
    put('Двойная проверка на каждом зерне. Ежегодно сходятся общие остатки живых и мёртвых. После моделирования журнал отдельно воспроизводит движение людей, могил и состав каждого войска. Выход из тени списывает одного жителя. Именные смерти и воскрешения учитываются в собственном реестре. Расхождений не обнаружено.')
    put('')
    table('Год/Мирные/Под оружием/Живые именованные/Могилы/Мёртвые в строю',
         [[j*10,*[round(mean(r['rolls'][j][k] for r in base),1) for k in ('civil','troops','named','graves','dead')]] for j in range(11)])
    put('Средние по 32 мирам. Для каждого мира точные числа лежат в population.csv.')
    put('')
    put('### Угрозы')
    put('')
    table('Вид/Кандидаты/Факты в личных цепочках/Походы/В пробных пяти книгах',
            [[v,*[sum(r['figures'].get(k,{}).get(t,0) for r in base) for t in ('actors','events','invasions')],
              sum(s['kind']==k for s in shelf)] for k,v in TYPES.items()])
    put('Пробная полка взята с других зёрен. Подсчёт заготовок, допуска, тем и книг на мир относится к 23.3–23.4.')
    put('')
    put('### Время и бои')
    put('')
    timings=json.loads((out/'timings.json').read_bytes())
    def seconds(s,k):
        return round(mean(t.get(k,0) for t in timings if t['stage']==s),3)
    table('Этап/Личных боёв за век/Убийств за век/Век, с/Решения, с/Годовой расчёт тени и угроз, с',
         [[s,round(mean(r['fights'] for r in L),2),round(mean(r['kills'] for r in L),2),seconds(s,'seconds'),
           seconds(s,'decisions'),seconds(s,'shadow_seconds')] for s,L in [(22,old),(23,base)]])
    put('Бои и убийства посчитаны по attack и kill за 32 века, войсковые битвы отдельно. Время измерено последовательно на четырёх парных зёрнах 19012–19015 без хеширования, проверки и поиска. Отдельный таймер годового расчёта не охватывает обработчики внутри обычных событий. Повторные суммы проверены. Контроли этапов 19, 21 и 22 совпали с опубликованными по всем 32 зёрнам каждого этапа.')
    put('')
    put('### Кто выступил против и что стало дальше')
    put('')
    for r in base:
        for c in r['waves']:
            desc=f'**{r["seed"]} · {c["who"]}**. Цель — {c["target"]}. На стороне обороны зарегистрированы '+(', '.join(c['opponents']) or 'только местные силы')+'.'
            if c['throne']:
                desc+=f' Престол занял персонаж {c["throne"]}.'
            if c['until'] and c['until']>c['finish']:
                desc+=f' Конец личной власти в {c["until"]} г. ({ENDS.get(c["later"],c["later"])}).'
            if c['killer']:
                desc+=f' Убийца — {c["killer"]}.'
            put(desc+f' Начало №{c["event"]}, итог №{c["conclusion"] or "—"}.')
            put('')
    (out/'report.md').write_text('\n'.join(text),encoding='utf8')
    import csv
    all_rows=base+other+verify+rows
    with (out/'population.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        writer=csv.writer(fp,delimiter=';')
        writer.writerow(['Зерно','Год','Мирные','Войска живых','Погребённые','Войска мёртвых','Именованные','Прах и расчистка','Из тени','Рождения в тени'])
        for r in all_rows:
            for j,values in enumerate(r['rolls']):
                writer.writerow([r['seed'],j*10,*values.values()])
    with (out/'invasions.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        keys=list(wars(base)[0])
        writer=csv.DictWriter(fp,['seed',*keys],delimiter=';')
        writer.writeheader()
        for r in all_rows:
            for c in r['waves'] or [{}]:
                writer.writerow(dict(seed=r['seed'],**c))

