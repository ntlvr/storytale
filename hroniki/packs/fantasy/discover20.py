"""Read backward from a consequence. The event vocabulary describes
the significance of a fact, never a required ordering or a plot.
"""
from collections import Counter


def words(string):
    return frozenset(string.split())


END = words("""
kill release ransom free judgement verdict spare compensation betray crown
curse_pass cleanse remembered_aid unbound defy_order forced_service keep_bound
old_help deathless_love law_wage leave_legion order_stop reject_aid law_confess
legend_rescue legend_reclaimed hero_oath relic_will form_life shelter form_mercy
expose silence runaway jilted marry bond_promise broken_word kept_word law_repay
sealed_inside soul_return defy calculated deny testify epic_win epic_fail sacrifice restore refuse_wish
form_end capture exile confess discharge disgrace renounce refuse_pact
""")
WILL = words("""
vow attack pact judgement drink organ_graft organ_sale aid turn swear join
dead_rise bind_body ask_rest village_plea sacrifice law_strike leave_legion
petition testify condemn parent_veto courtship blackmail alias marriage_offer
defy_order shelter order_stop spellbound renounce legend_stolen bond_promise
dispel defy rival refuse_wish remember remembered_aid letter harm_choice wish
""")
HURT = words("""
kill natural maim hex curse_pass turn attack capture wound recoil old_enemy
peril dead_rise bind_body defy_order form_change form_take form_still reject_aid
disgrace betray exile rival deny parent_veto jilted alias blackmail broken_word
sacrifice shelter epic_fail gate_open soul_taken sealed_inside rob
""")
BRIGHT = words("""
epic_win epic_fail pact soul_return maim hex curse_pass remembered_aid
legend_rescue legend_stolen legend_reclaimed legend_origin old_help old_enemy
relic_mark relic_will form_change form_still form_mercy form_take form_life
deathless_love defy_order forced_service dead_rise bind_body spirit
law_confess law_wage shelter leave_legion sacrifice turn judgement verdict
jilted parent_veto rival expose silence broken_word kept_word alias runaway
""")
DISPLAY = END | WILL | HURT | BRIGHT | words("""
win news recognition old_vow soul_taken vault_open seed_riot birthright
magic_work magic_shift magic_forge shelter organ_taken organ_price fiend epic_oath
recoil rest_granted evade survive calculated love accident form_burn take bribe
""")
CORE = words("""
cause motive blow result contest dead decision origin evidence identity
trigger proof petition opposition spirit vow pact rescue binding
battle promise sacrifice report release change strike lie love correction
cell burden freedom retry vacant heard support
""")
BRANCH = words("memory source bond hostile curse task enemy company")
EXTRA = words("""
maim wound release ransom capture harm_choice old_help recognition recoil
hero_oath form_mercy form_change forced_service sacrifice judgement curse_pass
reject_aid law_strike village_plea keep_bound rest_granted deathless_love
defy_order turn crown form_take form_still spirit soul_taken soul_return
unbound marry jilted rival calculated parent_veto
""")


def visible(e):
    if e.kind not in DISPLAY:
        return False
    if e.kind=='wish':
        return e.why in ('rich','rule','family','serve','glory','learn','relic')
    if e.kind.startswith('magic_'):
        return bool(e.c) and e.why in ('guard','forge','mend','dispel','rescue')
    if e.kind=='harm_choice':
        return e.why in ('retrain','company','forget','challenge','withdraw','reject',
                         'confide','gift','lie','truth','wood','quarrel','unread','rescue')
    return True


def roles(e):
    """Only people, not sites, skills, teams or numbers in delta."""
    yield e.a
    if e.kind not in ('epic_oath','epic_win','epic_fail','gate_open','vault_open'):
        yield e.b
    if e.kind not in ('maim','magic_shift','epic_oath','epic_win','epic_fail','vow') or e.why in ('save','avenge'):
        yield e.c


def causal(event,other,label,people):
    """Separate a decision's motivation from ambient modifiers. Many facts
    such as ballads or a law passing judgment cite a person's current vow
    even when that person was in the middle of a different undertaking."""
    if label=='origin' and other.kind in ('dark_lord','war'):
        return False
    if label=='vow':
        return other.why==event.why or event.kind in {
            'pact','pact_due','refuse_pact','epic_oath','epic_fail','epic_win',
            'soul_return','sealed_inside','sacrifice','join','vault_open','gate_open'}
    if label=='memory':
        return other.kind=='relic_mark'
    if label=='source':
        return other.kind in {'dead_rise','bind_body','soul_return'}
    if label in ('bond','enemy','hostile'):
        if other.kind=='aid' and event.kind=='aid':
            return False
        return (len(set(roles(event))&set(roles(other))&people)>=2 and
                other.kind in WILL|HURT|{'marry','spare','release','ransom','hero_oath'})
    if label=='support' and other.kind=='aid':
        return any(t in ('bond','enemy','company') and n<other.id for n,t in other.refs.items())
    if label=='previous':
        return other.kind=='form_change'
    if label=='chain':
        return other.kind=='legend_origin'
    if label=='decision' and other.kind=='choice':
        return False
    return label in CORE or label in BRANCH


def candidates(ed,strict):
    log=ed.w.log
    people={i for i,p in ed.w.p.items() if not p.beast}
    proposals=[]
    visited=set()
    for end in log[1:]:
        if end.kind not in END:
            continue
        # Routine protection and repeated applications of a law are often
        # recorded every month, though the relationship hasn't changed.
        if end.kind in ('old_help','law_confess','law_wage','remembered_aid'):
            signature=end.kind,end.a,end.b,end.c,end.delta.get('job'),end.delta.get('identity'),end.delta.get('fact')
            if signature in visited:
                continue
            visited.add(signature)
        depth={end.id:0}
        queue=[end]
        for event in queue:
            d=depth[event.id]
            if d>=11:
                continue
            for n,label in event.refs.items():
                if not 0<n<event.id or n in depth:
                    continue
                other=log[n]
                if not causal(event,other,label,people):
                    continue
                if strict and label in ('hostile','enemy','company','freedom','task'):
                    continue
                if strict and label=='support' and other.kind=='aid' and not (
                        other.a in (end.a,end.b,end.c) or any(log[t].kind in ('marry','turn','release','spare')
                                                              for t in other.refs)):
                    continue
                if strict and label=='origin' and not set(roles(other))&set(roles(event))&people:
                    continue
                cost=3 if label in BRANCH else 1
                if label in ('bond','enemy','retry','freedom','hostile','heard','support','memory'):
                    cost+=1
                if label=='vow' and not (set(roles(event)) & set(roles(other)) & people):
                    continue
                if label=='contest' and event.kind in ('aid','turn') and d>5:
                    continue
                depth[n]=d+cost
                queue.append(other)
                if len(depth)>90:
                    break
            if len(depth)>90:
                break
        material=[e for e in queue if visible(e)]
        if not 4<=len(material)<=22:
            continue
        kinds={e.kind for e in material}
        if not (kinds & BRIGHT and kinds & WILL and kinds & HURT):
            continue
        cast=Counter(i for e in material for i in set(roles(e))&people)
        # A subordinate gets a voice only through deeds tied to evidence here.
        side=[]
        for event in queue:
            for e in ed.j.after.get(event.id,()):
                if e.id>=end.id:
                    break
                if e.id in depth or e.kind not in EXTRA or not visible(e):
                    continue
                if not causal(e,event,e.refs[event.id],people):
                    continue
                if e.kind in ('recognition','old_help') and e.delta.get('relation') in ('enemy','killer'):
                    continue
                if strict and e.kind in ('old_help','law_strike','remembered_aid','turn','capture'):
                    continue
                if e.kind=='maim' and e.refs.get(event.id)=='vow' and not any(
                        n in depth and k=='cause' for n,k in e.refs.items()):
                    continue
                actors=set(roles(e))&people
                known=actors&cast.keys()
                if not known or not actors<=cast.keys():
                    continue
                if e.kind in ('form_take','form_still','old_help','recognition','recoil') and len(known)<2:
                    continue
                side.append(e)
        distinct={(e.kind,e.a,e.b) for e in material}
        for e in sorted(side,key=lambda e:(e.kind not in BRIGHT,e.id)):
            key=e.kind,e.a,e.b
            if key in distinct or len(material)>=16:
                continue
            distinct.add(key)
            # Context must carry its own immediate proof, especially decisions,
            # contested pleas and the settlement of debts.
            attach=[]
            for n,label in e.refs.items():
                if n in depth or label not in ('result','blow','cause','opposition','evidence','love','petition'):
                    continue
                p=log[n]
                if visible(p) and set(roles(p))&people<=cast.keys():
                    attach.append(p)
                    if p.kind=='win':
                        attach.extend(log[k] for k,r in p.refs.items() if r=='contest' and k not in depth)
            if (not all(set(roles(v))&people<=cast.keys() for v in attach)
                    or len(material)+len(attach)>=18):
                continue
            for v in [*attach,e]:
                depth[v.id]=11
                material.append(v)
        if len(material)<8:
            continue
        outcome=set(roles(end))&people
        agency=Counter(e.a for e in material if e.kind in WILL)
        focus=Counter(i for e in material for i in set(roles(e))&people)
        if not focus:
            continue
        early={i for e in sorted(material,key=lambda e:e.id)[:3] for i in roles(e)}
        h=max(sorted(focus),key=lambda i:focus[i]+min(agency[i],4)+2*(i in outcome)+2*(i in early))
        if not agency[h] or focus[h]<4 or not outcome or h not in outcome and not any(
                e.a==h and e.b in outcome or e.a in outcome and e.b==h for e in material):
            continue
        if len(focus)>7 or focus[h]*3<len(material):
            continue
        pairs=Counter()
        for e in material:
            group=set(roles(e))&people
            pairs.update((i,j) for i in group for j in group if i<j)
        close=sum(n>=3 for n in pairs.values())
        score=((h in outcome)*2+min(close,3)+min(len(kinds&BRIGHT),5)+
               min(len(kinds&WILL),4)+min(agency[h],3)+min(focus[h]/len(material),.8)*3-
               max(0,len(focus)-4)*1.25-max(0,len(material)-13)*.35)
        if score>=8:
            proposals.append((score,end.id,h,sorted(depth)))
    return proposals


def discover(ed):
    """Return (protagonist, connected evidence IDs), ordered by promise.
    IDs include hidden waypoints. The last ID is the evaluated denouement.
    Compare a tighter cut against the full graph in scenes where auxiliary
    actors have their own long histories.
    """
    emitted=set()
    pool=candidates(ed,True)+candidates(ed,False)
    for score,n,h,ids in sorted(pool,key=lambda t:(-t[0],t[1])):
        key=h,tuple(ids)
        if key not in emitted:
            emitted.add(key)
            yield h,ids
