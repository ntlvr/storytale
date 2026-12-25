"""Social consequences. Follow a shared decision into competing responses.

Each response must itself be on the record and point to a shared cause.
Sharing a person, an occupation or a date never constitutes a link.
"""
from collections import Counter
from .cut20 import actors, visible, THIN, AGENCY, scenes

# Events that settle a claim or change a relation between people.
_CONSEQUENCES = set("""
    jilted obey defy marry runaway renounce recognized foster family_call
    law_confess law_wage law_repay broken_word kept_word deathless_love
    unbound keep_bound rest_granted leave_legion refuse_wish expose
    verdict compensation legend_reclaimed legend_rescue cleanse
    sealed_inside curse_pass reject_aid blackmail bribe refuse_pact
""".split())
# Evidence, as distinct from records of routine work or concurrent activity.
_LINKS = set("""
    origin cause motive retry vow decision result consequence proof evidence
    identity dead death binding source memory opposition petition promise
    lie silence charge judgement report contest blow support burden held
    oath obligation bond witness claimant claim hostile battle strike company
""".split()) - THIN
_SILENT = {'choice', 'inherit', 'epic_call','harm_trigger','harm_effect','harm_choice'}
# Reactions to a common choice. Include a parallel conflict only when it
# actually affects someone already involved, not just another errand.
_REACTIONS = AGENCY | set("""
    deny rival recoil recognition remembered_aid
    law_weight law_drag law_clang law_wage law_strike magic_work magic_shift magic_forge
    attachment shelter bribe sacrifice
""".split())
_SKIP = {'attack', 'turn', 'join', 'aid', 'pact', 'wish', 'confess'}


def _signature(e):
    # Reassignment and work can describe the very same service.
    if e.kind in ('magic_work','magic_forge','magic_shift'):
        return ('service',e.why,e.b,e.c)
    return e.kind,e.a,e.b,e.c


def discover_social(ed):
    log = ed.w.log

    def people(e):
        return {i for i in actors(e) if i in ed.w.p and not ed.w.p[i].beast}

    def ancestry(end):
        pending = [end]
        seen = set()
        while pending and len(seen)<26:
            e = pending.pop()
            if e.id in seen:
                continue
            seen.add(e.id)
            for i,t in e.refs.items():
                if t not in _LINKS or not 0<i<e.id:
                    continue
                p = log[i]
                if t in ('memory','vow') and (p.kind!='vow' or p.a not in actors(e)):
                    continue
                if t=='vow' and p.why not in (e.why,'family') and e.kind not in ('family_call','renounce','attack','vow'):
                    continue
                if t=='bond' and p.kind not in ('marry','courtship','spare','bond_promise'):
                    continue
                if t=='support' and p.kind=='aid' and not (actors(p)&actors(end)):
                    continue
                if visible(p) or p.kind in _SILENT:
                    pending.append(p)
        return seen

    def proposals(end, core):
        # A desire that two rivals share adds no information when repeated.
        wishes = sorted(i for i in core if log[i].kind=='wish')
        core = core-set(wishes[1:])
        cast = set().union(*(people(log[i]) for i in core))
        if len(cast)>4 or sum(log[i].kind=='attack' for i in core)>1:
            return
        yield core
        # A third party may arbitrate in or suffer from this conflict.
        # Demand an explicit connection to two principals and a further
        # recorded response before introducing another name.
        outsiders = set()
        if len(cast)<4:
            for i in sorted(core):
                for p in ed.j.after.get(i,()):
                    if p.id>=end.id or p.refs.get(i) not in _LINKS or p.kind not in _REACTIONS:
                        continue
                    if len(people(p)&cast)>=2 and len(people(p)-cast)==1 and visible(p):
                        outsiders.update(people(p)-cast)
        for person in sorted(outsiders):
            linked = branch_of(end,core,cast|{person})
            if sum(person in actors(log[i]) for i in linked)>=2:
                yield core|linked
        branch = branch_of(end,core,cast)
        if branch:
            yield core|branch
            if len(branch)>2:
                # Prefer direct collisions of two distinct courses of action.
                joined = {i for i in branch if len(set(log[i].refs)&core)>1}
                if joined and joined!=branch:
                    yield core|joined

    def branch_of(end,core,cast):
        branch = set()
        frontier = core
        for _ in range(3):
            add = set()
            for i in sorted(frontier):
                for p in ed.j.after.get(i,()):
                    if p.id>=end.id or p.id in core or p.id in branch or p.refs.get(i) not in _LINKS:
                        continue
                    if p.kind not in _REACTIONS or p.kind in _SKIP or not visible(p):
                        continue
                    if not people(p) <= cast or len(people(p))<2:
                        continue
                    if p.kind=='vow' and not any(p.id in t.refs for t in (log[j] for j in core)):
                        continue
                    add.add(p.id)
            branch.update(add)
            frontier = add
        # Compress repeated refusals, demands and services to the event that
        # explains a later choice. The underlying records are left intact.
        used = {_signature(log[i]) for i in core}
        result = set()
        for i in sorted(branch):
            key = _signature(log[i])
            if key not in used:
                result.add(i)
                used.add(key)
        return result

    published = set()
    for end in log[1:]:
        if end.kind not in _CONSEQUENCES or not visible(end):
            continue
        core = ancestry(end)
        if len(core)<4 or len(core)>22:
            continue
        for ids in proposals(end,core):
            if len(ids)<8:
                continue
            events = scenes(ed,sorted(ids))
            if len(events)<8:
                continue
            key = tuple((e.kind,e.why,e.a,e.b,e.c) for e in events)
            if key in published:
                continue
            if len({_signature(e) for e in events})<len(events):
                continue
            # No walk-ons whose second appearance was cut as a duplicate.
            principals = set().union(*(people(log[i]) for i in core))
            freq = Counter(i for e in events for i in sorted(people(e)))
            if any(e.kind in ('magic_work','magic_forge','magic_shift') and e.c in freq and freq[e.c]<2
                   for e in events):
                continue
            if any(freq[i]<2 for i in freq.keys()-principals):
                continue
            # Do not leave a secondary demand open or omit the service that
            # somebody is thanking a worker for.
            visible_ids = {e.id for e in events}
            if any(e.kind=='law_strike' and not any(e.id in p.refs and p.kind in ('law_wage','unbound')
                   for p in events) for e in events):
                continue
            if any(e.kind=='village_plea' and not any(i in visible_ids and t=='evidence'
                   for i,t in e.refs.items()) for e in events):
                continue
            if any(e.kind=='law_strike' and not ed.j.kin(e.c,e.b,e) and
                   not any(e.c in actors(p) for p in events if p.id<e.id) for e in events):
                continue
            if any(e.kind=='old_enemy' and not any(actors(e)<=actors(p) for p in events if p.id>e.id)
                   for e in events):
                continue
            if freq:
                published.add(key)
                yield freq.most_common(1)[0][0], sorted(ids)

