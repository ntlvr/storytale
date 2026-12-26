"""Backwards traversal of recorded obligations, testimony and delayed responses."""
from collections import Counter,defaultdict
from .cut20 import actors
from .prose20 import supported
from .social20 import discover_social

# Meaning, never prescribed order. Ordinary love stories are routed separately.
MAGIC=set("""form_take form_still form_mercy bind_body dead_rise deathless_love soul_return leave_legion bind_counter bind_price
    defy_order unbound magic_forge magic_work magic_shift spellbound legend_rescue law_weight
    law_bell law_strike law_wage gate_open sealed_inside soul_taken relic_will""".split())
FANTASTIC_END=set("""unbound keep_bound rest_granted leave_legion defy_order forced_service
    law_wage law_confess law_repay legend_rescue deathless_love soul_return sealed_inside
    epic_fail refuse_wish bind_counter legend_reclaimed""".split())
ENDS=FANTASTIC_END|set("""kill release shelter crown restore foster recognized jilted verdict
    spare ransom maim compensation take judgement defy marry runaway broken_word renounce
    reject_aid hero_oath expose cleanse""".split())
LINKS=set("""motive decision vow risk preparation result promise cell payment contest blow cause
    evidence love assignment petition opposition price origin change identity binding dead
    death report heard spirit held rescue proof pact witness lie strike sacrifice burden
    freedom vacant trigger contest support source vow trial""".split())
NEW={'bind_struggle','bind_counter','bind_price','wolf_answer','rethink','bind_freed','redirect'}
BRIDGES={'pact_due','epic_call','risk','choice','harm_trigger','harm_effect','inherit','fieldwork','summons',
         'form_sign','opportunity','hero_promotion','ash_trial','family_call','bounty'}
ACTIVE=set("""attack pact ask_rest law_strike magic_shift magic_forge magic_work marry courtship
    runaway release leave_legion spellbound jilted spare judgement deathless_love bind_body
    dead_rise bind_struggle sacrifice keep_bound ransom vow foster village_plea petition
    defy_order forced_service reject_aid harm_choice wolf_answer legend_stolen defy""".split())
SKIP=set("""work training let bond_effect law_drag old_vow old_help gear join trade practice
    deny_aid hero_promotion testify birthright previous join news_chain""".split())


def genre(log,p,ids):
    """Require a concrete supernatural act, opposition or dated consequence."""
    kinds={log[i].kind for i in ids}
    if kinds&{'jilted','runaway','defy','courtship','marry'} and not kinds&{
            'spellbound','epic_win','harm_choice','sacrifice','soul_return','leave_legion',
            'dead_rise','bind_body','pact','legend_rescue','law_weight','law_bell'}:
        return 'romance'
    for i in ids:
        e=log[i]
        if e.kind in MAGIC and (e.kind!='spellbound' or kinds&{'marry','jilted','runaway','defy'}):
            return 'fantasy'
        if e.kind=='pact' and kinds&{'win','maim','pact_due'}:
            return 'fantasy'
        if e.kind=='harm_choice' and e.why not in ('withdraw','buy') and kinds&{'curse_pass','hex','wolf_answer'}:
            return 'fantasy'
        if e.kind in ('epic_fail','epic_win') and e.delta.get('feat') in ('undying','necromancer','souls','egg','underworld','seal','cleanse'):
            return 'fantasy'
        if e.kind in ('attack','kill','peril','release','sacrifice') and any(
                p[z].beast for z in (e.a,e.b) if z in p):
            return 'fantasy'
    return 'ordinary'


def trace(ed,end):
    # Expand causes and outstanding consequences. Do not flood a book with
    # unrelated work by a participant or lists of past owners of a weapon.
    ids=set()
    todo=[end]
    log=ed.w.log
    while todo and len(ids)<=45:
        e=todo.pop()
        if e.id in ids:
            continue
        ids.add(e.id)
        if e.kind=='form_sign':
            for child in ed.j.after.get(e.id,()):
                if child.kind=='form_change' and child.id<end.id:
                    todo.append(child)
            continue
        if e.kind=='peril':
            continue
        if e.kind in ('risk','choice','fieldwork','summons','bounty','ash_trial'):
            continue
        for i,label in e.refs.items():
            if i in ids or label not in LINKS or i>=e.id:
                continue
            p=log[i]
            if p.kind in SKIP or (not supported(p) and p.kind not in BRIDGES|NEW):
                continue
            if label=='vow' and not (e.a==p.a and (p.why==e.why or e.kind in {
                    'epic_call','pact','epic_fail','epic_win','soul_return','maim','epic_oath','sealed_inside'})):
                continue
            if label=='trigger' or label=='held' and p.kind!='take':
                continue
            if label=='source' and p.kind not in ('bind_body','dead_rise','harm_choice','hex','maim'):
                continue
            if label=='origin' and e.kind in ('epic_call','bind_body','dead_rise') and p.kind not in ('kill','natural','peril'):
                continue
            if e.kind=='epic_call' and label=='cause':
                continue
            if p.kind=='harm_choice' and p.why not in ('beast','restrained','challenge','forget'):
                continue
            if label=='decision' and p.kind=='choice':
                continue
            if e.kind in ('aid','turn') and p.kind!='attack':
                continue
            todo.append(p)
        if e.kind in ('win','pact','vow','sacrifice','capture','law_strike','bind_price',
                      'bind_body','dead_rise','unwed_heir'):
            for p in ed.j.after.get(e.id,()):
                if p.id>end.id or p.id in ids:
                    continue
                edge=p.refs[e.id]
                if e.kind=='win' and edge in ('blow','result','vacant','battle') and p.kind in {
                        'capture','kill','spare','release','peril','wound','crown','take','sacrifice','rob','legend_rescue'}:
                    todo.append(p)
                if e.kind=='vow' and edge=='vow' and e.why=='epic' and p.kind in ('epic_oath','epic_win','epic_fail','soul_return') and p.a==e.a:
                    todo.append(p)
                if e.kind=='pact' and p.kind=='win' and p.why==e.why and e.a==p.delta['attacker']:
                    todo.append(p)
                if e.kind=='sacrifice' and p.kind=='shelter':
                    todo.append(p)
                if e.kind=='capture' and edge=='cell' and p.kind in ('release','ransom','free'):
                    todo.append(p)
                if e.kind=='law_strike' and p.kind=='law_wage':
                    todo.append(p)
                if e.kind=='bind_price' and p.kind=='maim':
                    todo.append(p)
        if e.kind=='unwed_heir':
            pair=ed.j.weddings.get(tuple(sorted((e.b,e.c))))
            if pair and e.id<pair.id<end.id:
                todo.append(pair)
    return sorted(ids)


def proposals(ed):
    seen=set()
    for end in ed.w.log[1:]:
        if end.kind not in ENDS and not (end.kind=='harm_choice' and end.why=='restrained'):
            continue
        if end.kind=='maim' and end.why not in ('pact_due','epic_oath','ash_trial'):
            continue
        if end.kind=='bind_counter' and not end.delta['held']:
            continue
        if end.kind in ('marry','jilted','defy','runaway','recognized'):
            continue
        ids=trace(ed,end)
        if 6<=len(ids)<=45:
            seen.add(tuple(ids))
            yield ids
    for _,ids in discover_social(ed):
        if tuple(ids) not in seen:
            seen.add(tuple(ids))
            yield ids


def disjoint(rows):
    """A single journal event or protagonist cannot yield a second book."""
    used=set()
    people=set()
    counts=Counter()
    result=[]
    for r in sorted(rows,key=lambda r:(len(r['plot'])<8,-r['score'],r['anchor'])):
        facts=set(r['proof'])
        if used&facts or people.intersection(r['people']) or counts[r['resolution']]>=2:
            continue
        result.append(r)
        counts[r['resolution']]+=1
        used.update(facts)
        people.update(r['people'])
    return result
