"""Срез влияния чуда на журнал. Одинаковая разметка Миров 38 и 39."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import csv
import json
import sys

from bench39 import OLD, NEW, CACHE, load
from packs.fantasy.people27 import link
from packs.fantasy.troubles_data import CURSES, LOSSES

OUT=Path('checks-world39')
MAGIC=dict(hex='Проклятие',maim='Потеря',soul_taken='Похищение души',pact='Сделка',
           bind_body='Поднятое тело',dead_rise='Мёртвый в войске',soul_return='Возвращение души',
           second_life='Вторая жизнь',organ_graft='Пересадка',disfigured='Частичное превращение',
           form_change='Полное превращение',spellbound='Приворот',legend_lives='Защита песней',
           organ_heal='Исцеление органом',relic_awake='Пробуждение реликвии',
           magic_work='Волшебный труд',epic_win='Подвиг',peril='Нападение с чарами',
           cleanse='Снятие чар',restore='Восстановление потери',revive='Оживление окаменевшего',
           magic_shift='Смена волшебной работы',magic_forge='Волшебная ковка',
           magic_rescue='Спасение чарами',egg_hatch='Вылупление из яйца',
           plague_ward='Защита от чумы',rebirth='Возрождение из пепла',
           hell_break='Прорыв из ада',cursed_land='Проклятие земли',revelation='Откровение',
           organ_brew='Зелье из органа',devil_voice='Влияние от дьявола',
           borrowed_fame='Временная слава',devil_youth='Возвращённая молодость',
           devil_gold='Золото от дьявола',devil_heal='Лечение у дьявола',
           devil_restore='Возмещение утраты дьяволом',devil_lesson='Урок дьявола',
           dispel='Работа по развеиванию чар',curse_pass='Передача проклятия убийце',
           exchange='Добровольный перенос',legend_rescue='Спасение песней')
# По названию роли не делаем вывода об участии всех событий одной жизни.
ROLES=set('cause motive vow burden choice response incident contest blow identity evidence '
          'gift origin deed magic contact forgot memory binding decision request plea need '
          'reason price ward support claim loss change grievance strength fear obligation '
          'pact consent contract effect service arrival power proof peril contest influence '
          'graft curse deal form release trigger rescue answer aid promise consequence_of_price '
          'fact marriage appointment practice work collision result'.split())
ACTIONS=set('vow attack marry release ransom aid risk_spent petition verdict profession '
            'revolt rescue_choice ask_raise ask_rest old_help lost_purpose wolf_answer '
            'form_mercy form_take form_burn form_visit form_challenge court_rupture '
            'stand_apart separation seclusion safekeeping exchange move pact refuse_pact '
            'join spare quit grant turn rob runaway renounce rebel duel order_stop'.split())
GRAVE=set('kill capture sealed_inside marry separation profession lost_purpose organ_graft '
          'second_life form_change disfigured curse_pass exchange legend_rescue crown '
          'soul_taken soul_return bury free unbound'.split())
VIA=set('epic_call risk win call dispatch summon remembered_aid court_consent '
        'epic_step epic_oath hero_oath offer_price ask_desire plea burden_choice '
        'witness_choice soul_choice pact_due maim hex harm_choice harm_effect devil_lesson '
        'recognition_choice recognition harm_trigger recoil order_stop decline free '
        'attack vow revelation pact move depart arrive aid spare career judgement '
        'rival defy jilted jealous exchange contest apprentice_heir apprenticeship '
        'seal request_hearing court_refusal bind_body form_sign law_strike marriage_offer '
        'spellbound graft_choice approach order peril wound wolf_answer devil_voice '
        'organ_graft soul_return organ_heal form_change disfigured soul_taken epic_win '
        'court_rupture soul_choice organ_sale remembered_choice legend_rescue'.split())


def key(e):
    if e.kind not in MAGIC or (e.kind=='peril' and e.why not in ('stone','sleep','bite')):
        return ''
    if e.kind in ('hex','maim'):
        return e.delta['trouble']
    if e.kind in ('epic_win','soul_return'):
        return e.delta['feat']
    return e.delta.get('outcome') or e.why or e.kind


def action(e):
    if e.kind in ('refuse_pact','pact') and e.why=='cleanse':
        return False
    if e.kind in ACTIONS:
        return True
    if e.kind=='recognition_choice':
        return e.why!='ask'
    if e.kind=='witness_choice':
        return e.why in ('support','hire','expose')
    if e.kind=='depart':
        return e.why in ('consult39','refuge39','hunt','avenge','save')
    if e.kind=='harm_choice':
        return e.why in ('retrain','helper','wood','feed','shelter')
    return False


def serious(e):
    if e.kind in GRAVE:
        return True
    if e.kind=='harm_choice':
        return e.why in ('forget','unlearn','retrain')
    if e.kind=='harm_effect':
        return e.why in ('age_child','barren')
    return e.kind=='move' and e.why=='refuge'


def parents(e,log):
    for j,r in e.refs.items():
        if r not in ROLES and not (r=='source' and e.kind.startswith('magic_')):
            continue
        if r=='practice' and e.kind!='profession':
            continue
        if r=='origin' and e.kind in ('epic_call','epic_win') and log[j].kind=='soul_taken':
            # Выбор общего подвига по последнему ID не равен личному ответу.
            continue
        if r=='origin' and e.kind=='peril':
            continue
        if e.kind=='hex' and log[j].kind in ('curse_pass','exchange'):
            continue
        yield j
    if e.kind in ('maim','legend_rescue') and (n:=e.delta.get('deal') or e.delta.get('fact')):
        yield n


def measure(log):
    # Один источник один раз в каждом столбце. В каждой строке храним
    # первый пример и весь путь до него. Поздняя смерть без связи исключена.
    paths={}
    rows={}
    legends={}
    for e in log[1:]:
        k,n=e.kind,e.id
        topic=key(e)
        if not topic and k not in VIA and not action(e) and not serious(e):
            continue
        traces={}
        if k=='legend_lives':
            legends[e.delta['fact']]=n
        if k=='legend_rescue' and e.delta['fact'] in legends:
            old=legends[e.delta['fact']]
            traces[old]=(old,n)
        for j in parents(e,log):
            if j not in paths:
                continue
            for root,chain in paths[j].items():
                if len(chain)>=8 or root in traces and len(traces[root])<=len(chain)+1:
                    continue
                if log[root].kind=='soul_taken' and k=='soul_return' and link(e,'origin')!=root:
                    continue
                traces[root]=chain+(n,)
        if traces:
            for root,chain in traces.items():
                r=rows[root]
                if action(e) and not r[2]:
                    r[2]=chain
                if serious(e) and not r[3]:
                    r[3]=chain
        if topic:
            fatal=k=='organ_graft' and e.delta.get('outcome')=='death'
            rows[n]=[k,topic,(),(n,) if fatal else ()]
            traces[n]=(n,)
        if traces and (topic or k in VIA):
            paths[n]=traces
    return rows


def inspect(job):
    stage,seed,tag=job
    p,log=load(stage,seed,tag)
    rows=measure(log)
    counts=Counter()
    details=Counter()
    paid=Counter()
    claims=Counter()
    for n,(k,q,choice,end) in rows.items():
        for kind in (k,k+'/'+q):
            counts[kind,'all']+=1
            counts[kind,'choice']+=bool(choice)
            counts[kind,'end']+=bool(end)
        if k=='pact':
            paid[log[n].delta['price']]+=1
        if k=='hex' and choice:
            act=log[choice[-1]]
            details['first/'+act.kind]+=1
            if (act.a==log[n].a and act.kind not in ('profession','old_help','vow',
                    'witness_choice','refuse_pact','recognition_choice','court_rupture')
                    and all(log[j].kind!='hell_break' for j in choice)):
                details['first_self']+=1
        if k=='hex':
            details['new' if log[n].delta['curse']!='exchange' else 'exchange']+=1
    for e in log[1:]:
        if e.kind in ('witness_choice','burden_choice','soul_choice','court_consent',
                      'court_rupture','cure_obstacle','court_patronage'):
            details[e.kind+'/'+e.why]+=1
        if e.kind=='soul_choice':
            details['respondent/'+('self' if e.delta['personal'] else 'family')]+=1
        if e.kind=='witness_choice' and e.why=='hire':
            details['hire/'+e.delta['trouble']]+=1
        if e.kind=='burden_choice' and log[link(e,'burden')].kind=='hex':
            details['hex/'+e.why]+=1
        if e.kind in ('pact','refuse_pact'):
            claims[e.kind+'/'+e.delta['obstacle']]+=1
        if e.kind=='cleanse':
            details['cleansed']+=1
            if stage==39:
                details['cleanse/'+('feat' if link(e,'feat') else 'pact' if link(e,'pact') else 'master')]+=1
            if 'price' in e.delta:
                d=e.delta
                assert d['rank']>=75 and d['price']>=60
                pay=log[link(e,'support')] if link(e,'support') else e
                assert pay.delta['payer']==d['sponsor'] and pay.delta['payee']==e.b
                assert pay.delta['before'][0]-pay.delta['after'][0]==d['price']
                details['charged']+=1
                details['fees']+=d['price']
            elif stage==39:
                assert link(e,'feat') or link(e,'pact'),e
        if e.kind=='depart' and e.why in ('consult39','refuge39'):
            details[e.why]+=1
        if e.kind=='move' and e.why=='refuge':
            details['moved']+=1
        if e.kind=='court_consent':
            reason=log[link(e,'reason')]
            assert reason and reason.id<e.id
        if e.kind=='marry' and (m:=link(e,'consent')) and log[m].kind=='court_consent':
            details['unequal_marriage']+=1
            details['wedding/'+log[m].why]+=1
        if e.kind=='profession' and e.delta['new']=='necromancer':
            details['profession/necromancer']+=1
        if e.kind=='seclusion' and e.why=='hide':
            assert e.delta['blocked']>e.delta['before']
    with (CACHE/f'{tag}{stage}-{seed}.proof').open('w',encoding='utf8') as out:
        json.dump(rows,out,ensure_ascii=False)
    return counts,details,paid,claims

def write(name,rows):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as out:
        writer=csv.writer(out,delimiter=';',lineterminator='\n')
        writer.writerows(rows)


def report(tag):
    OUT.mkdir(exist_ok=True)
    jobs=[(v,s,tag) for s in OLD+NEW for v in (38,39)]
    totals=defaultdict(Counter)
    facts=defaultdict(Counter)
    kinds=defaultdict(Counter)
    other=defaultdict(Counter)
    metrics='people cash empty civilians soldiers provincial treasury events seconds'.split()
    times=[['stage','seed',*metrics]]
    with ProcessPoolExecutor(3) as workers:
        for (v,s,_),(counts,details,paid,claims) in zip(jobs,workers.map(inspect,jobs)):
            row=json.loads((CACHE/f'{tag}{v}-{s}.json').read_text())
            if s in OLD and v==38 and (CACHE/f'38-{s}.json').exists():
                assert row['digest']==json.loads((CACHE/f'38-{s}.json').read_text())['digest']
            times.append([v,s,*[row[k] for k in metrics]])
            for group in ['all','old' if s in OLD else 'new']:
                totals[group,v].update({k:row[k] for k in metrics})
                facts[group,v].update(counts)
                kinds[group,v].update(row['kinds'])
                for prefix,delta in [('fact',details),('price',paid),('wish',claims)]:
                    other[group,v].update({prefix+'/'+k:val for k,val in delta.items()})
    write('worlds.csv',times)
    for name,data in [('events',kinds),('details',other),('totals',totals)]:
        keys=sorted(set(data['all',38])|set(data['all',39]))
        write(name+'.csv',[['key','old38','old39','new38','new39','all38','all39']]+[
              [k,*[round(data[g,v][k],3) for g in ('old','new','all') for v in (38,39)]] for k in keys])
    keys={k for v in (38,39) for k,t in facts['all',v] if t=='all'}
    table=[['sample','kind','key','name','38_count','38_action','38_serious','39_count','39_action','39_serious']]
    for g in ('old','new','all'):
        for k in sorted(keys):
            main,sep,sub=k.partition('/')
            name=MAGIC[main]
            if sub in CURSES and main=='hex':
                name=CURSES[sub].title
            if sub in LOSSES and main=='maim':
                name=LOSSES[sub].title
            table.append([g,main,sub,name,*[facts[g,v][k,t] for v in (38,39)
                                            for t in ('all','choice','end')]])
    write('miracles.csv',table)
    print('Проверены журналы',len(jobs))


if __name__=='__main__':
    report(sys.argv[1] if len(sys.argv)>1 else 'paired')
