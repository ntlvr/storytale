"""Choose what the reader needs to see. No detector names or expected plots.

The input includes proof-only nodes. The final event is fixed by the search.
Reject a thin or confusing thread instead of introducing extra incidents.
"""
from collections import Counter,defaultdict
from .prose20 import supported,render

MIN_CARDS,MAX_CARDS=8,12
# Dramatic functions, not scene slots. One act can be both obstacle and cost.
AGENCY=set('courtship marriage_offer calculated parent_veto jilted defy runaway petition wish rival blackmail spellbound veto vow attack join pact sacrifice aid turn ask_rest village_plea keep_bound rest_granted '
           'defy obey marry runaway drink legend_stolen legend_reclaimed release ransom shelter '
           'law_strike hero_oath judgement spare confess expose refuse_pact unbound leave_legion '
           'bond_promise kept_word broken_word soul_return epic_oath sealed_inside reject_aid '
           'order_stop blackmail verdict bind_body dead_rise renounce'.split())
FRICTION=set('rival jilted marriage_offer defy runaway attack turn capture kill maim hex death wound peril form_take form_still lie '
             'news parent_veto jilted law_strike recoil reject_aid keep_bound village_plea '
             'legend_stolen sacrifice order_stop broken_word deny soul_taken exile petition '
             'restless curse_pass blight gate_open blood_feud blackmail refuse_wish'.split())
COST=FRICTION|set('natural sacrifice pact spare unbound sealed_inside spellbound crown judgement '
                  'ransom release verdict leave_legion harm_choice hero_oath form_change'.split())
CHOICE_DETAIL={'retrain','challenge','withdraw','reject','forget','company','rescue','refuse'}
THIN={'practice','previous','history','training','kit','gear','antique','title','delivery','road',
      'equipment','escort','arrival','chain_of_office'}
# Avoid copying ledger entries or displaying the acquisition of raw materials.
INTERNAL={'organ_taken','organ_price','organ_brew','organ_sale','organ_graft','harm_trigger','harm_effect',
          'garnish','hero_promotion','epic_pay','epic_step','work','practice','arrival','let','depart'}
TERMINAL_NO={'attack','vow','join','peril','news','win','aid','recoil','harm_choice','wound',
             'hero_promotion','legend_origin','soul_taken','hex','pact','turn','rob','form_still',
             'recognition','natural','magic_shift','legend_told','born','judgement'}


def actors(e):
    return {e.a,e.b,e.c}-{0}


def evidence(log,raw):
    ids=set(raw)
    edges=[]
    ancestors=defaultdict(set)
    for i in sorted(ids):
        e=log[i]
        for p,label in e.refs.items():
            if p in ids and p<i and label not in THIN:
                ancestors[i].update(ancestors[p],{p})
                edges.append((p,i,label))
    return ancestors,edges


def visible(e):
    if e.kind in INTERNAL or not supported(e):
        return False
    if e.kind=='harm_choice' and e.why not in CHOICE_DETAIL:
        return False
    return True


def scenes(ed,raw):
    log=ed.w.log
    shown=[log[i] for i in raw if visible(log[i])]
    # Reports of a witnessed death already name the victim and killer.
    suppressed=set()
    for e in shown:
        if e.kind in ('recoil','recognition','old_enemy') and not any(
                t in ('identity','cause') and p in raw for p,t in e.refs.items()):
            suppressed.add(e.id)
        if e.kind=='law_drag' and not any(t.kind=='attack' and t.id>e.id for t in shown):
            suppressed.add(e.id)
        if e.kind=='marry' and any(t.kind=='defy' and actors(e)<=actors(t) for t in shown):
            suppressed.add(e.id)
        if e.kind=='born' and any(t.kind=='unwed_heir' and e.id in t.refs for t in shown):
            suppressed.add(e.id)
        if e.kind=='news' and any(x.kind=='letter' and e.id in x.refs for x in shown) and e.why!='witness':
            suppressed.add(e.id)
        if e.kind=='family_call' and any(x.kind=='letter' and x.id in e.refs for x in shown):
            suppressed.add(e.id)
        if e.kind=='vow' and any(t.kind=='wish' and (e.why,e.a)==(t.why,t.a) for t in shown):
            suppressed.add(e.id)
        if e.kind=='news' and e.why=='witness':
            suppressed.update(i for i,t in e.refs.items() if t=='report' and log[i].kind=='kill')
        if e.kind=='win' and not {'spirit','pact','support','sacrifice'}&set(e.refs.values()):
            if any(x.refs.get(e.id) in ('result','blow') for x in shown):
                suppressed.add(e.id)
        if e.kind in ('kill','spare','compensation','verdict'):
            suppressed.update(i for i,t in e.refs.items() if log[i].kind=='judgement' and log[i].why in ('kill','spare'))
        if e.kind in ('blood_feud','calculated') and any(x.kind in ('vow','marriage_offer') and x.a==e.a for x in shown):
            suppressed.add(e.id)
        if e.kind=='win' and not {'pact','spirit','sacrifice'}&set(e.refs.values()) and any(x.kind in ('spare','capture','kill') and (x.a,x.b)==(e.a,e.b) and e.id in x.refs for x in shown):
            suppressed.add(e.id)
        if e.kind=='win' and any(x.kind=='kill' and x.why in ('shield','aid') and e.id in x.refs for x in shown):
            suppressed.add(e.id)
        if e.kind=='letter' and e.why=='witness' and any(t.kind=='capture' and t.id in e.refs for t in shown):
            suppressed.add(e.id)
        if e.kind=='join' and any(t.kind=='aid' and t.a==e.b and t.b==e.a for t in shown):
            suppressed.add(e.id)
        if e.kind=='recognition' and e.delta.get('relation') in ('grateful','friend','enemy'):
            suppressed.add(e.id)
        if e.kind in ('magic_work','magic_shift','magic_forge') and any(
            t.id>e.id and t.kind in ('magic_shift','magic_forge','magic_work') and
            (t.why,t.b,t.c)==(e.why,e.b,e.c) for t in shown):
            suppressed.add(e.id)
        if e.kind=='old_help' and any(t.kind in ('magic_work','magic_forge','magic_shift') and t.b==e.a
                                     and t.c==e.b and t.why==e.delta.get('job') for t in shown):
            suppressed.add(e.id)
        if e.kind=='epic_win' and any(t.kind=='soul_return' and t.a==e.a for t in shown):
            suppressed.add(e.id)
    # If the same exchange is replayed, keep a new attempt only after an
    # actual change of situation. Keep the last identical outcome.
    last={}
    for k,e in enumerate(shown):
        sig=(e.kind,e.why,e.a,e.b,e.c)
        if sig in last:
            prev=last[sig]
            changes=[x for x in shown[prev+1:k] if x.kind in COST|{'aid','soul_return','form_change','pact','turn'} and
                     actors(x)&actors(e)]
            if not changes or e.kind in ('magic_work','magic_shift','recognition','harm_choice','law_wage','news'):
                suppressed.add(shown[prev].id)
        last[sig]=k
    return [e for e in shown if e.id not in suppressed]


def trim(facts,anc,hero):
    # Prefer short self-contained scenes. Remove a reiteration only if its
    # participants and the transition survive on neighbouring cards.
    result=list(facts)
    while len(result)>MAX_CARDS:
        options=[]
        for k,e in enumerate(result[1:-1],1):
            if e.kind not in ('win','recoil','recognition','aid','legend_origin','join','attack','news'):
                continue
            left,right=result[k-1],result[k+1]
            if actors(e)-(actors(left)|actors(right)) or not (actors(left)&actors(right)):
                continue
            if e.id not in anc[right.id] or e.kind=='attack' and e.why in ('save','avenge','recover'):
                continue
            options.append((e.kind!='win',hero in actors(e),k))
        if not options:
            break
        result.pop(min(options)[-1])
    return result


def settle(ed,raw):
    """Close an obligation at the recorded date, even if the last contest
    happened sooner. A vow alone isn't evidence that the price was paid."""
    ids=set(raw)
    for n in raw:
        e=ed.w.log[n]
        if e.kind=='unwed_heir':
            wedding=ed.j.weddings.get(tuple(sorted((e.b,e.c))))
            if wedding and e.id<wedding.id<raw[-1]:
                ids.add(wedding.id)
        if e.kind=='kill' and e.why=='aid':
            win=ed.take(e,'blow')
            if win:
                ids.add(win.id)
                for result in ed.j.children(win,'spare','kill','capture','wound','crown','take','peril'):
                    if result.why!='aid' and result.id<=raw[-1]:
                        ids.add(result.id)
        if e.kind=='sacrifice':
            shelter=ed.child(e,'shelter','sacrifice')
            if shelter and e.id==raw[-1]:
                ids.add(shelter.id)
            battle=ed.take(e,'battle')
            if battle:
                for loss in ed.j.children(battle,'kill','wound',edge='blow'):
                    if loss.b==e.b or loss.kind=='wound' and loss.a==e.b:
                        ids.add(loss.id)
        if e.kind=='vow' and e.why=='epic':
            for close in ed.j.children(e,'epic_fail','epic_win',edge='vow'):
                if close.a==e.a and close.id<raw[-1]:
                    ids.add(close.id)
        if e.kind in ('keep_bound','rest_granted'):
            love=ed.take(e,'love')
            if love and love.kind=='deathless_love':
                ids.add(love.id)
        if e.kind=='capture':
            free=next((x for x in ed.j.children(e,'release','ransom','free',edge='cell')
                       if x.delta.get('free')==e.b and x.id<raw[-1]),None)
            if free:
                ids.add(free.id)
        if e.kind=='pact':
            due=ed.child(e,'pact_due','cause')
            loss=ed.child(due,'maim','cause')
            if loss:
                ids.update((due.id,loss.id))
        if e.kind=='soul_return' and e.delta.get('feat')=='underworld':
            vow=ed.take(e,'vow')
            for outcome in ed.j.children(vow,'maim','epic_oath',edge='vow'):
                if outcome.a==e.a:
                    ids.add(outcome.id)
        if e.kind=='attack' and e.why=='recover':
            taken=ed.take(e,'motive')
            if taken and taken.kind in ('take','rob'):
                ids.add(taken.id)
        if e.kind=='law_strike':
            payment=ed.child(e,'law_wage','cause')
            if payment and e.id==raw[-1]:
                ids.add(payment.id)
    for n in sorted(ids-set(raw)):
        event=ed.w.log[n]
        if event.kind=='capture':
            for child in ed.j.children(event,'free','ransom','release',edge='cell'):
                if child.id<raw[-1] and child.delta.get('free')==event.b:
                    ids.add(child.id)
    return sorted(ids)


def coherent(ed,events,anc):
    """Check narrative continuity separately from connectivity in the journal.
    Each change of subject must be intelligible from the published scenes."""
    ids={e.id for e in events}
    kinds={e.kind for e in events}
    seen=set()
    known=set()
    conflicts=set()
    humans=lambda e:{i for i in actors(e) if i in ed.w.p and not ed.w.p[i].beast}
    if events[-1].kind in {'old_help','form_end','testify','epic_win','remembered_aid','confess','calculated','kept_word','broken_word','curse_pass','blackmail','bribe'}:
        return 'weak end'
    if 'sacrifice' in kinds and events[-1].kind=='kill' and events[-1].why=='shield':
        return 'incomplete sacrifice'
    if events[-1].kind in ('sacrifice','compensation','ransom'):
        return 'deferred'
    if events[-1].kind=='reject_aid' and kinds&{'ask_rest','keep_bound'}:
        return 'weak coda'
    if events[-1].kind=='deathless_love' and not kinds&{'law_strike','recoil','recognition','old_enemy','old_help'}:
        return 'new conflict'
    if 'runaway' in kinds and 'jilted' in kinds:
        return 'competing triangles'
    if 'rob' in kinds and any(t.kind=='attack' and t.why=='rob' for t in events):
        return 'duplicate theft'
    if 'alias' in kinds and not kinds&{'petition','verdict'}:
        return 'unexplained disguise'
    if 'soul_return' in kinds and events[-1].kind not in ('maim','soul_return') and 'harm_choice' not in kinds:
        return 'new quest'
    if 'hex' in kinds and not any(t.kind=='harm_choice' and t.why!='withdraw' for t in events):
        return 'unspent curse'
    if 'attachment' in kinds and 'apprentice_heir' not in kinds:
        return 'detour'
    if any(sum(t.kind==k for t in events)>1 for k in
           ('law_strike','recoil','confess','rival','news','parent_veto')):
        return 'same beat'
    if 'letter' in kinds and 'news' in kinds and len({e.a for e in events if e.kind in ('letter','news')})==1:
        return 'same report'
    if 'wish' in kinds and 'refuse_wish' in kinds and 'courtship' in kinds:
        return 'split story'
    if events[-1].kind=='kill' and events[-1].why=='aid':
        return 'lost focus'
    if kinds & {'form_change','form_still','form_take','form_mercy','form_end'}:
        return 'missing motive for transformation'
    if kinds & {'relic_will'} and 'relic_mark' not in kinds:
        return 'unintroduced item'
    if events[0].kind in {'capture','village_plea','recognition','recoil','aid','turn','hero_oath','maim',
                           'letter','news','wound','soul_return','spare','release','ransom','win','kill',
                           'harm_choice','old_help','sacrifice','join','pact','curse_pass','judgement'}:
        return 'cold open'
    if len([e for e in events if e.kind in ('wish','vow')])>3:
        return 'competing desires'
    if not kinds&{'wish','vow','ask_rest','bond_promise','defy','spellbound','courtship','petition',
                  'sacrifice','parent_veto','legend_stolen','law_strike','turn','blood_feud','reject_aid',
                  'deny','pact','hero_oath','village_plea','leave_legion','blackmail','law_repay'}:
        return 'no desire'
    if len([e for e in events if e.kind=='wish'])>1:
        return 'competing goals'
    if len([e for e in events if e.kind=='turn'])>1:
        return 'repetitive betrayal'
    if events[-1].kind in ('capture','bond_promise','restore','free'):
        return 'deferred'
    if events[-1].kind=='unbound' and events[-1].why!='rest':
        return 'accidental finish'
    if 'gate_open' in kinds and 'sealed_inside' not in kinds:
        return 'unresolved gate'
    if events[-1].kind=='shelter' and 'sacrifice' not in kinds:
        return 'missing sacrifice'
    if 'law_strike' in kinds and 'law_wage' not in kinds:
        return 'unanswered claim'
    if events[-1].kind=='recognized' and kinds&{'marry','defy'} and 'kill' not in kinds:
        return 'resolved inheritance'
    if events[-1].kind=='reject_aid' and not kinds&{'deathless_love','old_enemy','old_help','defy_order'}:
        return 'unprepared refusal'
    if 'dead_rise' in kinds and not kinds&{'leave_legion','order_stop','defy_order','deathless_love'}:
        return 'decorative resurrection'
    if kinds&{'hex','curse_pass'} and not kinds&{'harm_choice','reject_aid'}:
        return 'unrelated curse'
    if len([e for e in events if e.kind=='attack'])>=3 and not kinds&{'turn','relic_will','sacrifice'}:
        return 'brawl'
    if not kinds&{'parent_veto','leave_legion','deathless_love','jilted','curse_pass','sacrifice','reject_aid',
                 'pact','hero_oath','relic_will','legend_rescue','law_wage','law_repay','law_confess','expose',
                 'blackmail','turn','soul_return','refuse_wish','ask_rest','village_plea','bond_promise',
                 'unwed_heir','renounce','runaway','foster','obey','spellbound','law_weight','recognized',
                 'judgement','verdict','refuse_pact','broken_word','sealed_inside','defy_order'}:
        return 'no reversal'
    captives=set()
    for k,e in enumerate(events):
        a,b,c=e.a,e.b,e.c
        prior=events[:k]
        past=anc[e.id]&ids
        if e.kind=='jilted' and not any(t.kind in ('defy','marry') for t in prior):
            return 'missing union'
        if e.kind=='maim' and e.delta['trouble']=='memory' and not any(
                t.kind=='harm_choice' and t.why=='forget' and t.b in seen for t in ed.graph.children(e)):
            return 'unknown loss'
        if e.kind=='courtship' and any(t.kind=='courtship' and {t.a,t.b}=={a,b} for t in prior):
            return 'duplicate proposal'
        if e.kind in ('recognition','recoil') and any(t.kind=='law_wage' and t.c==b for t in prior):
            return 'late recognition'
        if e.kind=='turn' and not any(t.kind in ('deny','spare','attack') and t.a==b and t.b==a
              or t.kind=='deny' and t.a==a and t.b==b for t in prior) and not ed.j.kin(a,c,e):
            return 'unexplained reversal'
        if e.kind=='vow' and e.why=='avenge' and not any(x.a==a and b in actors(x)
                and x.kind in ('attack','verdict','petition') for x in events[k+1:]):
            return 'unresolved vengeance'
        if e.kind=='vow' and e.why in ('master','grain','famine','craft','feed') and not any(
                x.kind=='epic_win' and e.id in anc[x.id] for x in events):
            return 'abandoned quest'
        if e.kind=='capture':
            captives.add(b)
        if e.kind in ('ransom','release','free'):
            captives.discard(e.delta['free'])
        if a in captives and e.kind in ('marry','courtship','petition','attack','aid','turn','join') and e.why!='escape':
            return 'still captive'
        if e.kind in ('wish','vow') and k and not actors(e)&known:
            if not any((x.kind=='attack' and actors(x)&known and a==x.a) or
                       (x.kind=='spellbound' and x.b in known) for x in events[k+1:k+3]):
                return 'second goal'
        if e.kind in ('wish','vow') and not any(t.id>e.id and t.day<=e.day+12*360 and
             e.id in anc[t.id] for t in events):
            return 'abandoned goal'
        if e.kind in ('curse_pass','hex','maim') and not any(e.id in anc[t.id] and t.kind not in
            ('win','attack','aid','kill','wound') for t in events) and e!=events[-1]:
            return 'ornament'
        if e.kind=='maim' and e==events[-1] and not kinds&{'soul_return','pact','epic_oath'}:
            return 'abrupt'
        if e.kind=='vow' and e.why=='save' and not any(t.kind in ('release','ransom','free','capture',
            'wound','kill','spare') and a in actors(t) for t in events[k+1:]):
            return 'unresolved vow'
        if e.kind in ('alias','legend_stolen','legend_reclaimed') and not past:
            return 'no subject'
        if e.kind=='legend_reclaimed' and not 'legend_stolen' in kinds:
            return 'no theft'
        if e.kind in ('aid','turn') and not any(x.kind in ('attack','win','kill','vow',
            'capture','marry','deny','join','turn','spare','sacrifice') and a in actors(x) and x!=e for x in events):
            if not any(ed.j.kin(a,i,e) for i in actors(e)-{a}):
                return 'walk-on'
        if e.kind=='turn' and not any({a,b}=={t.a,t.b} and t.kind in {'marry','aid','join',
                'ransom','release','bond_promise','sacrifice','courtship'} for t in prior):
            return 'unseen alliance'
        if e.kind=='law_wage' and not any(t.kind=='law_strike' for t in prior):
            return 'no demand'
        role=humans(e)
        if seen and role and not (seen&role or past):
            return 'stray branch'
        if k>1 and role and not role&seen and not actors(e)&known:
            return 'detour'
        if k>=len(events)-2 and role-seen and not past:
            return 'late cast'
        if k and e.day-prior[-1].day>360*12 and e.kind not in {'dead_rise','bind_body','legend_stolen'}:
            return 'lost years'
        if e.kind in ('wish','vow') and e.why in ('hunt','save','avenge','revolt','recover','rule'):
            if not any(t.id>e.id and (b in actors(t) or c and c in actors(t))
                       and t.kind not in ('vow','wish','letter','news') for t in events):
                return 'abandoned aim'
        if e.kind=='maim':
            cause=ed.take(e,'cause')
            if not cause or (cause.id not in ids and not past):
                return 'unexplained loss'
            if cause.kind=='pact_due' and not any(t.kind=='pact' and t.a==a and t.id in past for t in prior):
                return 'unexplained price'
        if e.kind=='pact' and not any(t.kind=='maim' and e.id in anc[t.id] for t in events):
            return 'unpaid pact'
        if e.kind=='vow' and e.delta.get('feat')=='underworld':
            if not any(t.kind in ('soul_return','epic_fail') and t.a==e.a for t in events):
                return 'unresolved quest'
            if not any(ed.j.kin(b,a,t) for t in prior if b in actors(t)) and not any(
                    {a,b}<=actors(t) and t.kind in ('magic_work','magic_shift','sacrifice','aid','release','ransom') for t in prior):
                return 'unmotivated sacrifice'
        if e.kind=='attack':
            conflicts.add(e.id)
            if k and not any(actors(t)&{a,b} for t in prior):
                return 'disjoint setup'
            if k==1 and prior[0].kind=='wish' and prior[0].a!=a:
                return 'stalled setup'
            if e.why in ('avenge','save','recover','escape') and not past:
                return 'unknown dispute'
            if k and not actors(e)&known:
                return 'unrelated fight'
            if k>1 and e.why in ('hunt','duel','relic','revolt','raid') and not past and not (
                    b in seen and any(b in actors(x) for x in events[k+1:])):
                return 'unmotivated switch'
        if e.kind in ('aid','turn'):
            if not set(e.refs)&conflicts:
                return 'missing battle'
        if e.kind in ('spare','capture','wound','kill','win') and k and not conflicts&past:
            if not e.why in ('hunger','magic','plague','punish','mirror'):
                return 'missing attack'
        if e.kind in ('ransom','release','free') and not any(t.kind in ('capture','peril') and
              t.b==e.delta.get('free') for t in prior):
            return 'missing prisoner'
        if e.kind in ('recognition','recoil','reject_aid','remembered_aid','old_help','harm_choice',
                     'law_wage','unbound','legend_origin','curse_pass','cleanse','judgement','news',
                     'letter','harm_choice','law_strike','turn','refuse_wish','restore') and not past:
            return 'hidden cause'
        if e.kind=='hex' and not any(e.id in anc[t.id] for t in events if t.kind in
             ('remembered_aid','curse_pass','cleanse','reject_aid','harm_choice','recoil')):
            return 'unspent trouble'
        if e.kind=='soul_taken' and not any(t.kind in ('soul_return','sealed_inside') for t in events):
            return 'unresolved debt'
        seen.update(role)
        known.update(actors(e))
    return None


def plan(ed,h,raw):
    raw=settle(ed,raw)
    log=ed.w.log
    anc,edges=evidence(log,raw)
    events=trim(scenes(ed,raw),anc,h)
    if not MIN_CARDS<=len(events)<=MAX_CARDS:
        return 'size'
    last=events[-1]
    if (last.id!=raw[-1] and log[raw[-1]].kind!='epic_win') or last.kind in TERMINAL_NO:
        return 'unfinished'
    reason=coherent(ed,events,anc)
    if reason:
        return reason
    ids=[e.id for e in events]
    relevant=anc[last.id]&set(ids)
    if not relevant.intersection(ids[:2]) or len(relevant)<3:
        return 'detached'
    # Require a real connection between each scene and the others, including
    # supporting evidence pointing at a common cause.
    roots=set(anc[last.id])|{last.id}
    for e in events:
        if e.id not in roots and not anc[e.id]&roots:
            return 'orphan'
    choice=[e for e in events[:-1] if e.kind in AGENCY]
    opposition=[e for e in events if e.kind in FRICTION]
    cost=[e for e in events if e.kind in COST]
    if not choice or not opposition or not cost or not any(e.id in relevant for e in choice):
        return 'agency'
    if not any(e.kind in AGENCY|FRICTION for e in events[:3]):
        return 'late'
    humans=Counter()
    for e in events:
        humans.update(i for i in sorted(actors(e)) if i in ed.w.p and not ed.w.p[i].beast)
    if h not in humans or len(humans)<2:
        return 'cast'
    cast=[h]+[i for i,_ in humans.most_common() if i!=h][:3]
    if len({ed.j.names[i] for i in cast})!=len(cast):
        return 'names'
    if humans[h]<3 or not any(h in actors(e) for e in events[:3]):
        return 'focus'
    if any(ed.j.names[i][-4:]==ed.j.names[j][-4:] and ed.j.names[i][:1]==ed.j.names[j][:1] for i in humans for j in humans if j<i):
        return 'ambiguous'
    if len(humans)>4:
        return 'crowd'
    if any(not actors(e)&set(cast) for e in events[1:-1] if actors(e)):
        return 'sideline'
    if sum(e.kind=='attack' for e in events)>3 or sum(e.kind=='kill' for e in events)>3:
        return 'battle'
    if len({(e.kind,e.why) for e in events})<len(ids)-2:
        return 'repetition'
    # Both the last choice and its effect should concern someone familiar.
    if not actors(last).intersection(set().union(*(actors(e) for e in events[:-2]))):
        return 'stranger'
    decision=next((x for x in choice if x.a==h and x.id in relevant),next(x for x in choice if x.id in relevant))
    goal=next((x for x in events if x.kind=='vow' and x.id<=decision.id),decision)
    change=next((e for e in reversed(events[1:-1]) if e.kind in COST|AGENCY and e.id in relevant),events[-2])
    roles=dict(goal=goal.id,choice=decision.id,obstacle=opposition[0].id,cost=cost[0].id,
               turn=change.id,ending=events[-2].id,epilogue=last.id)
    metrics={'actions':sum(e.a==h for e in choice),'opposition':len(opposition),
             'return':int(bool(relevant.intersection(ids[:len(ids)//2])))}
    return ids,cast,dict(roles=roles,measurements=metrics,edges=edges,anchor=last.id,
                         proof=raw,motif='/'.join(e.kind for e in events),seed=ed.w.seed)


def compose(ed,hero,raw):
    cut=plan(ed,hero,raw)
    if isinstance(cut,str):
        return cut
    ids,cast,meta=cut
    try:
        row=render(ed,ids,hero,cast)
    except ValueError as why:
        return 'phrase '+str(why)[:60]
    assert [c['id'] for c in row['cards']]==ids
    if len(set(c['text'] for c in row['cards']))!=len(ids):
        return 'echo'
    row.update(meta)
    return row
