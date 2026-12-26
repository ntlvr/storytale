"""Read-only search over decisions, magical interventions and their recipients.

The unit of comparison is one outcome with its own evidence. Related facts
outside that proof can illustrate a contrast but cannot supply a motive.
"""
from collections import Counter,defaultdict
from dataclasses import dataclass
from functools import lru_cache
from math import log2
from .wonder233 import Atlas,kind,requirement,sources,WORK
from ..data.troubles_data import CURSES

# Properties of individual acts, never required transitions.
GOOD=set('spare release cure rescue shelter remembered_aid form_mercy form_burn '
         'leave_legion bind_price deathless_love marry foster rest_granted guard aid '
         'magic_rescue old_help bind_freed law_wage legend_rescue relic_will stay_blade'.split())
BAD=set('kill rob attack wound capture betray deny harm jilted form_challenge form_take '
        'form_still bind_body dead_rise forced_service reject_aid defy_order '
        'keep_bound curse_pass law_bell form_life legend_stolen'.split())
PERSONAL={'guard','forge','mend','rescue','feed'}
SETTLED=set('kill spare release cure settle cleanse unbound leave_legion bind_freed law_confess '
            'law_repay legend_lost form_life sacrifice foster deathless_love forced_service '
            'defy_order reject_aid relic_will form_mercy keep_bound rest_granted legend_rescue '
            'law_wage form_still form_take form_burn jilted marry stay_blade'.split())
HARD=set('kill sacrifice form_life cure release leave_legion bind_freed'.split())
# A common assignment/source, a journey or one more day never transmits intent.
LINK=set('cause decision response motive contest result blow consequence opposition petition '
         'evidence price burden support memory silence binding sacrifice affliction '
         'love promise dead remedy work report'.split())
GATE=set('win news judgement bind_struggle bind_counter harm_trigger curse_pass '
         'old_enemy recognition form_challenge ask_rest law_strike wolf_answer attack '
         'borrow make vow bond_promise kept_word spellbound rival village_plea '
         'harm_choice harm_effect deathless_love bind_price capture'.split()) | SETTLED
SPEAK=GOOD|BAD|SETTLED|WORK|set('borrow law_strike ask_rest village_plea legend_lost '
         'wolf_answer spellbound vow harm_choice harm_effect unbound organ_graft '
         'form_change law_confess bind_struggle'.split())
BACKGROUND=set('kill spare release rob deny marry betray capture remembered_aid attack '
               'form_still form_take form_mercy form_burn forced_service defy_order '
               'reject_aid deathless_love legend_stolen cure foster'.split())

@dataclass(frozen=True)
class Act:
    a:int
    b:int
    sign:int
    label:str
    @property
    def pair(self):
        return tuple(sorted((self.a,self.b)))
    @property
    def people(self):
        return {self.a,self.b}-{0}

def role(e):
    k=e.kind
    a,b=e.a,e.b
    sign=int(k in GOOD)-int(k in BAD)
    if k in WORK:
        a,b=e.b,e.c
        sign=int(e.why in PERSONAL)
    elif k=='harm_choice':
        sign=-int(e.why in ('beast','reject','forget','quarrel','betray'))
        if e.why=='restrained':
            a,b,sign=b,a,1
    elif k=='release':
        b=e.delta.get('free',e.c or e.b)
    elif k in ('legend_stolen','law_bell','law_confess'):
        b=e.c
    elif k in ('keep_bound','rest_granted'):
        b=e.c
    elif k=='law_wage':
        a,b=e.b,e.c
    elif k=='legend_rescue':
        a,b=e.b,e.a
    elif k=='wolf_answer':
        sign=-int(e.why=='avenge')
    elif k=='forced_service':
        sign=1
    elif k=='reject_aid':
        a,b=b,a
    elif k=='vow':
        sign={'save':1,'avenge':-1,'hunt':-1}.get(e.why,0)
    elif k=='form_life':
        a,b=e.a,e.b
    elif k=='curse_pass':
        sign=0
    return Act(a,b,sign,k+'/'+e.why if k in WORK|{'wolf_answer','harm_choice','harm_effect'} else k)

def reference(e,tag):
    return next((i for i,v in e.refs.items() if v==tag),0)

def group_focus(e):
    return e.b if e.kind in ('bind_body','dead_rise','soul_return','law_strike') else e.a

def allowed(e):
    if e.kind in WORK:
        return e.why in PERSONAL and e.b and e.c and e.b!=e.c
    if e.kind=='harm_choice':
        return e.why in ('beast','restrained','forget','quarrel','reject','withdraw','betray','credit','reprieve','refuse','miss_work')
    if e.kind=='harm_effect':
        return e.why=='convert'
    if e.kind=='deny':
        return e.why in ('family','serve','save')
    if e.kind=='vow':
        return e.why in ('hunt','save','avenge')
    return e.kind in SPEAK

def links(e,p,tag):
    if tag not in LINK or e.kind not in GATE or p.id>=e.id:
        return False
    if tag=='report':
        return e.kind=='news' and e.why=='witness' and e.delta.get('fact')==p.id
    if tag=='burden':
        return e.delta.get('source')==p.id
    if tag=='memory':
        return e.kind=='relic_will'
    if tag=='support':
        return e.kind in ('cleanse','win') and p.kind in ('remembered_aid','aid')
    if tag=='dead':
        return e.kind in ('bind_freed','unbound','bond_promise')
    if tag=='binding':
        return e.kind in ('make','unbound','law_strike')
    if tag=='remedy':
        return p.kind=='make' and e.kind=='cure'
    if tag=='consequence':
        return e.kind=='harm_choice' and p.kind=='harm_effect'
    if tag=='evidence':
        return p.kind in ('ask_rest','old_enemy','recognition','recoil') or p.kind in WORK
    if tag=='motive':
        return p.kind!='vow' or (e.a==p.a and e.b==p.b)
    return True

class Index:
    def __init__(self,w):
        self.w=w
        self.L=L=w.log
        self.a=Atlas(w)
        self.cause=defaultdict(list)
        self.by_pair=defaultdict(list)
        self.by_role=defaultdict(list)
        self.by_item=defaultdict(list)
        self.identity=defaultdict(list)
        self.power={}
        self.forms={}
        self.songs={}
        self.awake={}
        self.facts={}
        self.marks=defaultdict(list)
        self.returns={}
        self.cured=defaultdict(list)
        self.parents=defaultdict(list)
        self.act=lru_cache(None)(lambda n: role(L[n]))
        for e in L[1:]:
            n,k,d=e.id,e.kind,e.delta
            if k=='form_change':
                self.forms[d['sign']]=n
            if k=='legend_origin':
                self.songs[d['fact']]=n
            if k=='relic_awake':
                self.awake[d['relic_id']]=n
            if k=='legend_lives':
                self.marks[d['fact']].append(n)
            if k=='cure':
                self.cured[reference(e,'remedy')].append(n)
            if k in GATE:
                for i,tag in e.refs.items():
                    if links(e,L[i],tag):
                        self.cause[i].append(n)
                        self.parents[n].append(i)
            if k=='win':
                for hit in d.get('hits',()):
                    if hit.get('lot'):
                        self.by_item[hit['lot'],hit['actor'],hit['target']].append((n,-1))
            if k in WORK and e.c:
                for z in d.get('team',()):
                    if z['kind']=='blade' and z['source'] and e.why in PERSONAL:
                        item=L[z['source']].delta.get('lot')
                        if item:
                            self.by_item[item,z['worker'],e.c].append((n,1))
            if not allowed(e):
                continue
            f=self.act(n)
            self.facts[n]=f
            if f.a and f.b and f.a!=f.b:
                self.by_pair[f.pair].append(n)
                if f.sign:
                    self.by_role[f.a,f.sign].append(n)
            proof=self.proof(e)
            if proof:
                r,prop=proof
                self.power[n]=proof
                self.identity[r].append(n)
        for key,acts in self.by_item.items():
            past={}
            for n,sign in acts:
                if -sign in past:
                    self.returns[past[-sign],n]=key
                past[sign]=n

    def proof(self,e):
        # Check the same resource, curse, agent or legend, not a nearby event.
        k,d,L=e.kind,e.delta,self.L
        if k=='cure':
            make=reference(e,'remedy')
            if make and L[make].kind=='make':
                r=reference(L[make],'binding')
                if r and L[r].kind=='bind_body' and L[r].b==L[make].c:
                    return r,'afterlife'
        if k=='legend_rescue':
            r=self.songs.get(d['fact'])
            if r and L[r].a==e.a and d.get('count',0)>0:
                return r,'living_song'
        if k=='relic_will':
            r=self.awake.get(d['relic_id'])
            if r and d.get('saved'):
                return r,'own_will'
        if k.startswith('form_') and k!='form_change':
            r=self.forms.get(d.get('sign'))
            if r and L[r].a==e.a:
                return r,'other_body'
        if k in ('harm_choice','harm_effect'):
            r=d.get('source')
            if r and L[r].kind=='hex' and L[r].a in (e.a,e.b) and d.get('trouble')==L[r].delta.get('trouble'):
                return r,'compulsion'
        if k in ('keep_bound','rest_granted','deathless_love','leave_legion','forced_service',
                 'reject_aid','defy_order','bind_freed','stay_blade','bind_struggle','ask_rest'):
            r=reference(e,'identity')
            if r and L[r].kind in ('dead_rise','bind_body','soul_return') and L[r].b in (e.a,e.b):
                return r,('afterlife' if L[r].kind=='soul_return' else 'binding')
        if k in WORK or k in ('spellbound','law_confess','law_wage','law_repay','remembered_aid'):
            for n in e.refs:
                root=L[n]
                if not sources(root):
                    continue
                prop=requirement(e,root)
                if prop in sources(root):
                    return n,prop
        return None

    def endpoints(self,n):
        # Each branch owns its facts. A later unrelated assignment cannot
        # substitute for the answer to a different decision.
        paths={n:(n,)}
        queue=[n]
        for node in queue:
            path=paths[node]
            e=self.L[node]
            if node in self.facts and (e.kind in SETTLED or e.kind in WORK or
                     e.kind=='harm_choice' or e.kind in ('borrow','wolf_answer')):
                yield path
            if len(path)>=10 or e.kind in HARD:
                continue
            for child in self.cause.get(node,()):
                if child not in paths and child not in self.power:
                    paths[child]=path+(child,)
                    queue.append(child)

    def story_entries(self):
        # Start at the point where a possibility is actually used. Also
        # intersect paths with a later use of the identical physical object.
        for n,(r,prop) in self.power.items():
            for path in self.endpoints(n):
                yield r,prop,path,None
        for (strike,job),key in self.returns.items():
            if self.L[strike].kind!='win':
                continue
            for end in self.cause.get(strike,()):
                if end in self.power and self.L[end].delta.get('saved') in key[1:]:
                    r,prop=self.power[end]
                    yield r,prop,(end,),('object',strike,job)

    def background(self,r,n,path):
        L=self.L
        root=L[r]
        # Event roles, not a fixed plot, determine the strength of a return.
        candidates=[]
        for v in {n,path[-1]}:
            e=L[v];now=self.act(v)
            if not now.sign or not now.b or not now.a:
                continue
            pair=now.pair
            for b in self.by_pair[pair]:
                if b>=n: break
                if b in path or b==r:continue
                earlier=L[b];old=self.act(b)
                if earlier.kind not in BACKGROUND or not old.sign or earlier.kind==e.kind:
                    continue
                if earlier.kind=='attack' and earlier.id in self.parents.get(reference(e,'blow'),()):
                    continue
                if b>r and b not in self.power and earlier.kind not in ('marry','kill','spare','release','rob'):
                    continue
                if b in self.power and b>r and self.power[b][0]!=r:
                    continue
                if earlier.kind=='deny' and earlier.why not in ('family','serve'):continue
                if earlier.kind=='deny' and any(b<i<v and L[i].kind=='marry' for i in self.by_pair[pair]):
                    continue
                reverse=old.a==now.b
                if old.sign!=now.sign:
                    value=24+6*reverse
                elif reverse and old.sign>0:
                    value=19
                else:
                    continue
                # Several records from one act do not attest to two choices.
                if earlier.day==e.day and earlier.kind not in ('kill','marry'):
                    continue
                if earlier.kind=='attack':value-=12
                candidates.append((value,b,v,'return' if reverse else 'change'))
        return candidates


    def alternatives(self,r,path):
        L=self.L
        root=L[r]; n=path[0]; e=L[n]; end=L[path[-1]]
        focus=group_focus(root)
        past=root.delta.get('past',{})
        hints=self.background(r,n,path)
        reasons=[]
        for q in {n,end.id}:
            z=L[q]
            for i,tag in z.refs.items():
                if tag in ('price','petition','opposition','love','contest','silence','remedy','memory','blow','evidence'):
                    reasons.append(i)
        # Competing interests have to participate in the very same verdict.
        opposition=reference(end,'opposition')
        if opposition and 'mercy' in end.delta and 'keep' in end.delta:
            delta=end.delta['keep']-end.delta['mercy']
            love=reference(end,'love')
            if L[opposition].kind=='village_plea':
                proposal=reference(L[opposition],'petition')
                work=reference(L[opposition],'evidence')
                if proposal and work:
                    reasons.extend([proposal,work])
                    if end.kind=='keep_bound':
                        impact=0<delta<=24+min(30,L[opposition].delta['support']*9)
                    else:
                        impact=False
                    hints.append((31 if impact else 17,opposition,end.id,'opposition'))
        if reference(end,'love') and end.kind=='keep_bound':
            delta=end.delta['keep']-end.delta['mercy']
            hints.append((31 if 0<delta<=100 else 17,reference(end,'love'),end.id,'attachment'))
        # Linked interventions, including makers who occupy a third role.
        memory=reference(e,'memory')
        if memory and e.delta.get('relic_id') and L[memory].delta.get('relic_id')==e.delta['relic_id']:
            original=reference(L[memory],'cause')
            if original and L[memory].b==e.delta.get('saved'):
                reasons.append(original)
                hints.append((39,original,n,'memory'))
        if e.kind=='legend_rescue':
            fact=e.delta['fact']
            reasons.extend(self.marks[fact][:1])
            hints.append((20+8*(e.delta['count']==1),fact,n,'memory'))
        # Pressure and the result of a choice are kept on the same line.
        for i in path:
            decision=L[i]
            if decision.kind=='judgement':
                d=decision.delta
                if d.get('kin') or d.get('former_friend') or d.get('debt'):
                    reasons.append(i)
                    if d.get('scores') and decision.why=='spare':
                        alt=[x for action,x in d['scores'].items() if action!=decision.why]
                        bound=9*int(d['kin'])+6*int(d['former_friend'])+5*int(d['debt'])
                        if alt and max(alt)>d['scores'][decision.why]-bound:
                            hints.append((27,i,end.id,'choice'))
                    prior=reference(decision,'bond')
                    if prior and L[prior].kind=='spare':
                        old=reference(L[prior],'cause')
                        if old and L[old].c!=decision.c:
                            hints.append((32,prior,i,'changed_stake'))
        # A continuing identity can have different victims, or make one
        # exception. Merely carrying the same curse in two lives is insufficient.
        if self.act(n).sign and n==end.id:
            a=self.act(n)
            for b in reversed(self.identity[r]):
                if b>=n: continue
                other=self.act(b)
                if other.a!=a.a or not other.b or a.b==other.b or other.sign*a.sign>=0:
                    continue
                if not L[b].delta.get('relation') and not e.delta.get('relation'):
                    continue
                hints.append((23,b,n,'exception'))
                break
        if focus and focus in self.w.p:
            # Desire -> result. Look for an explicit beneficiary, including
            # a former enemy or ruler, in the decision or its immediate proof.
            for i in (past.get('death'),past.get('vow'),
                      past.get('grudges',{}).get(root.a),past.get('benefactors',{}).get(root.a)):
                if not i or not allowed(L[i]):
                    continue
                before=L[i]
                if not before.b or set((before.a,before.b))!={focus,root.a}:
                    continue
                if root.a not in self.act(n).people and root.a!=e.c:
                    continue
                weight=32 if before.kind in ('kill','rob','deny') else 17
                if before.kind=='deny' and before.why!='serve':continue
                hints.append((weight,i,n,'old_deed'))
        # A product of the intervention carries its maker's identity.
        if e.kind=='cure':
            make=reference(e,'remedy')
            reasons.append(make)
            if self.a.relative(e.a,focus,n):
                hints.append((32,make,n,'legacy'))
            else:
                hints.append((16,make,n,'legacy'))
        if e.kind=='harm_effect' and e.why=='convert' and end.kind!='borrow':
            for i in path:
                if L[i].kind=='borrow':
                    hints.append((21,i,end.id,'cost'))
        return hints,reasons

    def originators(self,r):
        # Follow the actual introducer of a power even if the origin was
        # recorded as a symptom, a later activation or a change of owner.
        todo=[r];seen=set()
        for n in todo:
            if n in seen:continue
            seen.add(n)
            e=self.L[n]
            if e.kind in ('bind_body','dead_rise','soul_return','organ_graft','drink','pact',
                          'law_bell','form_sign','legend_origin','relic_mark','peril','curse_pass'):
                if e.a and e.b:
                    yield n,{e.a,e.b}
            if e.kind in ('form_change','form_sign','hex','relic_awake','law_bell'):
                todo.extend(i for i,t in e.refs.items() if t in ('change','trigger','cause'))

    def proposals(self):
        L=self.L
        for r,prop,path,obj in self.story_entries():
            n=path[0];out=path[-1]
            root=L[r];use=L[n];end=L[out]
            h=group_focus(root)
            if not h or h not in self.w.p:
                continue
            x=self.act(n);y=self.act(out)
            if len(path)>1 and not x.people & y.people:
                continue
            if (len(path)>1 and y.people!=x.people and end.kind in ('kill','spare','release')):continue
            if end.kind in ('wolf_answer','borrow') or (len(path)==1 and end.kind=='harm_choice' and end.why in ('withdraw','credit','miss_work')):
                continue
            if end.kind in WORK and not end.c:
                continue
            if end.kind in ('kill','spare') and not (h in y.people or set((root.a,root.b)) & y.people):
                continue
            if len(path)>1 and sum(L[i].kind=='attack' for i in path)>2:
                continue
            hints,why=self.alternatives(r,path)
            if obj:
                why.extend(obj[1:])
                hints.append((38,obj[1],obj[2],'object'))
            if len(path)>1:
                hints=[q for q in hints if q[3] not in ('return','change') or (self.act(q[1]).people==y.people)]
            # Look for an intervention directed back at a person who made it possible.
            # The source may have a chain of custody or an earlier transaction.
            for carrier,both in self.originators(r):
                if carrier!=r and len(both)==2 and both==x.people and x.sign<0:
                    hints.append((28,carrier,n,'maker'))
            if len(path)==1 and use.kind=='form_life':
                pawn=reference(use,'proof')
                if pawn and L[pawn].b==use.b:
                    death=reference(L[pawn],'dead')
                    if death and L[death].a==use.a:
                        hints.append((30,death,n,'old_deed'))
                        why.append(pawn)
            hints.sort(key=lambda a:(-a[0],a[1],a[2],a[3]))
            strength,b,at,reason=hints[0] if hints else (0,0,0,'effect')
            # Only the one turn and one distinct supporting fact that fit
            # in the reader's account can influence its evaluation.
            if b and b not in path:why.append(b)
            if use.kind in ('relic_will','legend_rescue') and prop in ('living_song','own_will'):
                if not b:continue
            extra=0
            if obj and reason=='memory':
                extra=obj[2]
            elif reason=='choice' and len(hints)>1:
                extra=next((i for _,i,_,why2 in hints if why2 in ('change','return')),0)
            if extra:why.append(extra)
            if not b and len(path)==1 and end.kind not in SETTLED:
                continue
            # Determine the point of view after choosing an ending.
            central={h}|y.people
            if b:
                central|=self.act(b).people & x.people
            def stake(i):
                return (4*(i in y.people)+3*(i==h)+2*(i in x.people)+
                        2*bool(b and i in self.act(b).people)+int(i==y.b))
            hero=max((i for i in central if i in self.w.p),key=lambda i:(stake(i),-i))
            if self.w.p[hero].born>root.t and hero!=h:
                hero=h
            if not self.a.opening(hero,root,[i for i in why if i<r]):
                continue
            if use.kind=='cure':
                hero=h
            close=False
            for i in (n,out,b):
                if not i: continue
                f=self.act(i)
                close|=bool(self.a.relative(f.a,f.b,i))
            if use.kind=='cure':
                close=bool(self.a.relative(use.a,h,n))
            old=0
            if root.kind in ('bind_body','dead_rise'):
                old=reference(root,'dead')
            if root.kind=='hex' and root.why=='curse_pass':
                moved=reference(root,'cause')
                if moved:
                    old=reference(L[moved],'cause')
                    why.append(moved)
            if root.kind=='form_change':
                sign=root.delta.get('sign')
                if sign:old=reference(L[sign],'trigger')
                if old and L[old].kind!='organ_graft':old=0
            if old:why.append(old)
            if use.kind in ('relic_will','legend_rescue','form_life'):
                blow=reference(use,'blow')
                if blow:
                    attempt=reference(L[blow],'contest')
                    if attempt:why.append(attempt)
            # Evidence budget: distinct recorded events, not a reward for length.
            proof=sorted(set([r,*path,*why])-{0})
            if len(proof)<3 or (len(proof)<4 and not (strength and close)):
                continue
            if not strength and not close and len(path)<3:
                continue
            if len(path)==1 and strength<15 and end.kind not in HARD:
                continue
            if strength==0 and x.label==y.label:
                continue
            # An action that is followed by its direct resolution cannot
            # stand in for the resolution itself.
            if end.kind in ('borrow','harm_choice','form_still') and any(
                   L[i].kind in SETTLED|{'attack','wolf_answer'} for i in self.cause.get(out,())):
                continue
            if any(L[i].kind in ('law_wage','settle','borrow') for i in path) and sum(
                   L[i].kind in ('law_wage','settle') for i in path)>1:continue
            if use.kind in WORK and (not b or not use.c or self.act(n).people!=self.act(b).people):continue
            if use.kind=='remembered_aid' and n==out: continue
            if len(path)>1 and sum(L[i].kind=='attack' for i in path)>1 and reason not in ('changed_stake','choice'): continue
            if end.kind=='bind_freed':
                why.extend([reference(end,'dead'),reference(end,'contest')])
                proof=sorted(set(proof+why)-{0})
            # A whole family of similar acts should not win for being plentiful.
            # Test whether receiver, object or choice on the first beat returns.
            direct = b and self.act(b).people == y.people and len(y.people)>1
            decisive = reason in ('opposition','attachment','choice','changed_stake','memory','legacy','maker','object')
            effect=14 if end.kind in HARD else 11 if end.kind in SETTLED else 4
            # A contrast must be readable without a second independent dispute.
            if b and reason in ('change','return') and L[b].kind==use.kind:
                continue
            if end.kind in ('reject_aid','defy_order') and not end.b:continue
            if end.kind=='cleanse' and use.kind!='remembered_aid':continue
            if root.kind=='soul_return' and root.delta.get('feat')!='underworld':continue
            if root.kind=='hex' and root.delta.get('trouble') not in CURSES:continue
            if end.kind=='kill' and any(L[i].kind=='win' and {L[i].a,L[i].b}!=y.people for i in path):continue
            change=bool(out!=n and any(L[i].kind in ('attack','judgement','borrow','ask_rest','bind_struggle','wolf_answer') for i in path))
            weight=dict(turn=strength,closure=effect,stake=8*int(close),decision=6*int(change),continuity=7*int(bool(direct or decisive)),
                        echo=9*int(bool(extra)),exact=5*int(bool(old and old in (b,at) and reason!='maker')),
                        weak=-8*int(end.kind in WORK or end.kind=='law_wage'))
            if strength<15 and effect<10:continue
            sig=(kind(root),reason,x.label,y.label)
            yield dict(root=r,witness=n,turn=b or n,finish=out,hero=hero,kind=kind(root),
                  action=prop,contrast=extra,reason=reason,setup=old,proof=proof,
                  path=list(path),signature=sig,weight=weight,focus=at or n)

def candidates(w):
    index=Index(w)
    result=list(index.proposals())
    index.act.cache_clear()
    return result

def frequencies(groups):
    contexts=Counter()
    cases=Counter()
    common=Counter()
    for g in groups:
        common.update((s['kind'],s['signature'][2],s['signature'][3]) for s in g)
        labels={tuple(s['signature']) for s in g}
        contexts.update({l[0] for l in labels})
        cases.update(labels)
    return dict(worlds=dict(contexts),common={'|'.join(k):v for k,v in sorted(common.items())},observed={'|'.join(k):v for k,v in sorted(cases.items())})

def order(cases,model):
    unique={}
    for s in cases:
        n=model['worlds'].get(s['kind'],0)
        k=model['observed'].get('|'.join(s['signature']),0)
        s['weight']['surprise']=round(min(6,1.7*log2((n+2)/(k+1))*n/(n+3)),3)
        prevalence=model['common'].get('|'.join((s['kind'],*s['signature'][2:])),0)
        s['weight']['familiar']=-round(min(12,3*log2(1+prevalence/max(1,n))),3)
        s['score']=round(sum(s['weight'].values()),3)
        key=s['hero'],s['root'],s['finish']
        if key not in unique or unique[key]['score']<s['score']:
            unique[key]=s
    return sorted(unique.values(),key=lambda s:(-s['score'],s['root'],s['finish'],s['hero']))

