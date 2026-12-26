"""Измерения после века. Читаем только журнал, не используем поиск книг.

Отдельно сохраняем сотню последовательных примеров и все номера
наблюдений. Никаких приоритетов по красоте, длине или редкости.
"""
from collections import Counter,defaultdict
from engine.runtime import YEAR
from packs.fantasy.people27 import link
from packs.fantasy.russian import Reader
from packs.fantasy.condition31 import WORK

FRIENDS={'beast_follow','beast_remember','beast_kin','beast_ransom','beast_treat',
         'beast_gift','beast_levy','gift_choice','beast_visit','beast_guard'}
DISPUTE={'deed_retold','seek_proof','present_proof','request_hearing','defamation_verdict',
         'rumour_retract','reconsider_deed','belief_action','deed_belief'}
CUSTOM={'custom_choice','custom_share','custom_rite','custom_reject','custom_explain'}
# Ветка заканчивается при отсутствии подходящей прямой ссылки. Никаких
# соединений по общему месту, имени, событию в будущем или соседству строк.
STEPS=FRIENDS|DISPUTE|CUSTOM|WORK|{
    'beast_reunion','beast_miss','depart','leg','arrive','miss','attack','win','risk',
    'kill','death','spare','release','ransom','capture','wound','treat','peril','aid',
    'graduation','profession','work','practice','outfit','honour','serve','wish','marry',
    'beast_offer','accord','beast_refusal','keep_peace','safe_road','thaw',
    'pardon_captive','see_through','beast_demand','heavy_rest','creature_wish',
    'custom_adopt','apprenticeship','legend_told','legend_reclaimed','legend_stolen',
    'curse','price','pact','graft_choice','recover','order','inquiry','judgement'}
IGNORE={'same_quirk','history','previous','previous_rite','chain','former','casting',
        'precedent','character','memory_score','generosity','place','last_gift'}


def cause(e):
    d=e.delta
    if d.get('quirk_changed'):
        return 'character'
    if e.kind in FRIENDS or e.kind=='creature_wish' and d.get('habit'):
        return 'creature'
    if e.kind=='belief_action' and d['mistaken']:
        return 'error'
    if e.kind in CUSTOM or e.kind=='apprenticeship' and link(e,'custom'):
        return 'custom'
    if (e.kind in ('heavy_rest','rust') or d.get('condition_changed')
            or e.kind=='beast_demand' and d['changed']
            or e.kind in WORK and any(t.get('extra') for t in d['team'])):
        return 'body'


def trace(w,roots):
    # Обходим события в прямом порядке. Одно звено может продолжать
    # несколько ветвей. В этом случае ни одну из них не убираем.
    waiting=defaultdict(list)
    paths=[]
    for e in roots[:100]:
        path=[e.id]
        paths.append(path)
        waiting[e.id].append(path)
    for e in w.log[1:]:
        if e.kind not in STEPS:
            continue
        for n,role in e.refs.items():
            if n not in waiting or role in IGNORE:
                continue
            if role in ('training','practice','kit','trade') and w.log[n].kind not in ('rust','apprenticeship','graduation'):
                continue
            if e.kind=='creature_wish' and not e.delta.get('habit'):
                continue
            for path in waiting.pop(n):
                path.append(e.id)
                if len(path)<7:
                    waiting[e.id].append(path)
    return paths


def inspect31(w,k,row,data):
    kinds=FRIENDS|DISPUTE|CUSTOM
    roots=[]
    audit=defaultdict(list)
    quirks=defaultdict(set)
    # Отмечаем все действия, происходящие от ошибочного поступка,
    # даже когда прямым продолжением стала другая ветка спора.
    origin=defaultdict(set)
    later=defaultdict(list)
    for e in w.log[1:]:
        kind,d=e.kind,e.delta
        group=cause(e)
        if group:
            roots.append(e)
        if group=='character':
            domain=e.why if kind in ('risk','reconsider_offer') else kind
            if kind in ('pact','refuse_pact'):
                domain='pact'
            quirks[e.a,d['quirk']].add(domain)
        if kind in kinds or kind in ('beast_reunion','beast_miss','custom_learn'):
            if kind not in ('deed_belief','belief_action','reconsider_deed'):
                audit[kind].append(e.id)
        if group=='error':
            origin[e.id].add(e.id)
        if kind in DISPUTE:
            for n in e.refs:
                if n in origin:
                    origin[e.id].update(origin[n])
            if kind!='deed_belief':
                for start in origin.get(e.id,()):
                    if e.id!=start:
                        later[start].append(e.id)
        if kind=='custom_learn':
            if not d['origin_known']:
                audit['lost_origin'].append(e.id)
            if not d['outcome_known']:
                audit['lost_result'].append(e.id)
            if d.get('family'):
                audit['in_family'].append(e.id)
            if d['generation']>1:
                audit['later_generation'].append(e.id)
        if kind in ('custom_choice','custom_share','custom_rite','apprenticeship') and link(e,'custom'):
            if not d['origin_known']:
                audit['blind_use'].append(e.id)
        if kind=='beast_demand' and d['changed']:
            assert d['before']>=d['demand']>d['value']
            audit['spoiled'].append(e.id)
        if d.get('condition_changed'):
            assert d['without_condition']!=d['accept'] and d['condition_refs']
            audit[d['condition']].append(e.id)
        if kind in WORK and any(t.get('extra') for t in d['team']):
            assert link(e,'casting')
            audit['extra_magic'].append(e.id)
        if kind in ('rust','heavy_rest'):
            if kind=='rust':
                assert d['rank']<d['before'] and d['missed']>=2
            else:
                assert len(e.refs)>=2 and all(w.log[n].delta['gift']=='meal' and
                    w.log[n].why!='trick' and w.log[n].b==e.a for n in e.refs)
            audit[kind].append(e.id)
        if kind=='present_proof' and d['disputed']:
            audit['disputed'].append(e.id)
        if kind=='deed_retold' and d['mistaken'] and d['accepted']:
            audit['believed_false'].append(e.id)
        if kind=='reconsider_deed' and d.get('loss_changed'):
            audit['cost_denial'].append(e.id)
        if kind=='gift_choice':
            gift=w.log[link(e,'gift')]
            levy=w.log[link(e,'levy')]
            assert gift.delta['paid']==levy.delta['paid']==d['paid']+d['stolen']
            assert (e.a,e.b,e.c)==(gift.b,levy.b,gift.a)
            audit['gave_back' if e.why=='return' else 'kept'].append(e.id)
    cross={f'{i}/{q}':sorted(domains) for (i,q),domains in quirks.items() if len(domains)>1}
    for key in ('beast_follow','beast_reunion','beast_miss','beast_gift','beast_ransom','beast_treat',
                'beast_remember','beast_kin','gave_back','kept','believed_false','cost_denial',
                'seek_proof','present_proof','disputed','defamation_verdict','lost_origin','lost_result',
                'in_family','later_generation','blind_use','custom_explain','custom_rite',
                'rust','heavy_rest','extra_magic','spoiled','careless','dependence'):
        row[key]=len(audit[key])
    row.update(multi_quirks=len(cross),multi_errors=sum(len(ids)>=2 for ids in later.values()),
               extra_money=sum(t.get('extra',0) for n in audit['extra_magic'] for t in w.log[n].delta['team']))
    report=data['changes31']=dict(cases=audit,cross=cross,consequences=later)
    # Экономим место в общих замерах. Сотня читается с первого нового
    # зерна, её читатель запускается отдельно и проверяет отпечаток.
    report['roots']=len(roots)
    return roots

def sample31():
    import json
    from pathlib import Path
    from run import digest
    from centuries import FRESH,CACHE
    from packs.fantasy.courage21 import world
    rows=[]
    for seed in FRESH[31]:
        w=world(seed,100,31).run()
        saved=json.loads((CACHE/f'31-{seed}.json').read_text(encoding='utf8'))
        assert digest(w)==saved['row']['digest']
        names=Reader(w).names
        roots=[e for e in w.log[1:] if cause(e)]
        for path in trace(w,roots):
            e=w.log[path[0]]
            reason=next((link(e,k) for k in ('belief','order','memory','loss','levy','gift',
                'quirk_reason','custom','condition','meal','casting','terms','motive','practice')
                if link(e,k)),next((n for n,r in e.refs.items() if r not in IGNORE),0))
            def describe(n):
                x=w.log[n]
                people=[f"{names.get(i,'?')} ({i})" for i in (x.a,x.b,x.c) if i]
                return dict(id=n,year=x.day//YEAR+1,kind=x.kind,why=x.why,people=people,
                            refs=x.refs,delta=x.delta,beast=w.p[x.a].beast if x.a else '')
            rows.append(dict(seed=seed,group=cause(e),reason=describe(reason) if reason else None,
                             path=[describe(i) for i in path]))
            if len(rows)==100:
                target=Path('checks31/chains.json')
                target.write_text(json.dumps(rows,ensure_ascii=False,indent=1),encoding='utf8')
                print(seed,len(roots),Counter(t['group'] for t in rows),target)
                return
    raise ValueError('Веков не хватило для ста цепочек')


if __name__=='__main__':
    sample31()

def overview31(after):
    from evidence import totals
    t=totals(after)
    return [
        f"- Отправились следом за знакомым {t['beast_follow']} раз, встретились {t['beast_reunion']}, "
        f"разминулись {t['beast_miss']}. Заметили смерть {t['beast_remember']} раз, "
        f"сблизились с роднёй {t['beast_kin']}. Подарков {t['beast_gift']}, вернули чужие деньги "
        f"{t['gave_back']} раз, оставили {t['kept']}. Выкупов {t['beast_ransom']}, лечений {t['beast_treat']}.",
        f"- Ложную версию переняли {t['believed_false']} раз. Обидевшиеся искали доказательства "
        f"{t['seek_proof']} раз, представили {t['present_proof']}, они оспаривали обвинение "
        f"в {t['disputed']} случаях. Решений суда {t['defamation_verdict']}. Огласка или затраты "
        f"заставили упорствовать {t['cost_denial']} раз. Ошибочных поступков с двумя или более "
        f"последующими действиями в споре {t['multi_errors']}.",
        f"- Пар «человек и черта» с проявлениями в разных решениях {t['multi_quirks']}.",
        f"- Обычай получен от родителя {t['in_family']} раз, через два и более поколения "
        f"передачи {t['later_generation']}. При передаче забыли повод {t['lost_origin']} раз, "
        f"результат {t['lost_result']}. Восстановили сведения {t['custom_explain']} раз. "
        f"Применили без знания причины {t['blind_use']} раз, в том числе оставили еду "
        f"без получателя {t['custom_rite']} раз.",
        f"- Пропущено вылазок или выходов в путь из-за сытости {t['heavy_rest']}. "
        f"Повышенные требования привели к отказу {t['spoiled']} раз. Снижение навыка после "
        f"простоя {t['rust']} раз. Доплата за частое колдовство {t['extra_money']} монет "
        f"в {t['extra_magic']} работах. Спокойная жизнь изменила решение о риске {t['careless']} раз, "
        f"привычка к чужой помощи {t['dependence']} раз.",'']
