"""Read-only event graph. Search starts at producers of supernatural properties."""
from collections import defaultdict,Counter
from itertools import combinations
from math import log2
from .wonder_data233 import (POWERS,NEEDS,LINKS,WORK,COUNTRY,FIGHTS,MATERIAL,
                             DECISIONS,CHOICES,BONDS,WEIGHTS,GOALS,NEUTRAL)
from ..data.troubles_data import CURSES

def persons(e):
    return {i for i in (e.a,e.b,e.c,*e.affected) if i}

def actors(e):
    k=e.kind
    if k in WORK:
        return {e.a,e.b}
    if k in ('marry','law_wage'):
        return {e.a,e.b}
    if k in ('law_strike','reject_aid'):
        return {e.b}
    if k=='harm_choice':
        if e.why not in CHOICES:
            return set()
        if e.why=='restrained':
            return {e.b}
        return {e.a}
    return {e.a} if k in DECISIONS else set()

def token(e):
    k=e.kind
    if k in WORK|{'harm_choice','wolf_answer','redirect','bind_price','relic_will','epic_win'}:
        return k+'/'+e.why if k!='epic_win' else k+'/'+e.delta.get('feat','')
    return k

def kind(e):
    if e.kind=='hex':
        return 'проклятие'
    return POWERS[e.kind][0]

def sources(e):
    if e.kind not in POWERS:
        return ()
    if e.kind=='soul_return' and e.delta.get('feat')!='underworld':
        return ()
    if e.kind=='awaken' and e.why!='skeleton':
        return ()
    return POWERS[e.kind][1].split()

def edge(e,tag,p):
    # Keep only forward dependencies. No closure by date, person, or location alone.
    if tag not in LINKS or e.kind in NEUTRAL:
        return False
    if tag=='previous':
        return bool((e.delta.get('sign') and e.delta.get('sign')==p.delta.get('sign'))
             or (e.delta.get('relic_id') and e.delta.get('relic_id')==p.delta.get('relic_id'))
             or (e.a==p.a and p.kind=='epic_oath' and e.kind in ('sealed_inside','soul_return','maim')))
    if tag in ('abandoned','history','chain','report','held','spirit','access','pact','witness','oath'):
        return False
    if tag=='origin':
        return e.kind not in ('legend_origin','legend_told','legend_stolen','epic_pay','legend_inspire',
                             'epic_call','ambition','power_end','army_pay','restless','dark_end','invasion')
    if tag=='dead':
        return e.kind in ('bind_body','dead_rise','soul_return','organ_taken','bind_freed','free','unbound')
    if tag=='need':
        return False
    if tag=='consequence':
        return False
    if tag=='trigger' and e.kind=='peril':
        return False
    if tag=='assignment':
        return False
    if e.kind in ('legend_told','risk','consider','reckoning','letter','send','after_math',
                  'aftermath','hero_promotion','bounty','practice','hero_quirk','epic_step'):
        return False
    return True

def requirement(e,root):
    # Evidence must be the exact subject, burden, spell, item or worker.
    k=e.kind
    if k in WORK:
        provided={'dead':'afterlife','ghost':'afterlife','dragon':'winged_ally',
                  'firebird':'living_fire','pact':'debt_magic','skeleton':'memory'}
        for z in e.delta['team']:
            if z['source']==root.id and z['kind'] in provided:
                if z['kind']=='dead' and z['worker']!=root.b:
                    continue
                return provided[z['kind']]
        return ''
    if k=='harm_choice' and actors(e) and e.delta.get('source')==root.id:
        return 'compulsion'
    if k=='harm_choice' and e.delta.get('source')!=root.id:
        return ''
    if k=='hex' and root.kind=='peril' and root.why not in ('sleep','web','bite','stone','freeze','lost_path'):
        return ''
    if k=='form_change' and root.kind=='organ_graft' and root.delta['species']!=e.why:
        return ''
    if k=='soul_return' and root.kind=='soul_taken' and root.b!=e.b:
        return ''
    if k=='remembered_aid' and root.kind=='hex' and e.b!=root.a:
        return ''
    if k=='law_confess' and not any(role=='silence' for role in e.refs.values()):
        # An ordinary voluntary retraction is replaceable unless the bell actually rang.
        return ''
    if k=='spellbound' and not root.a==e.a:
        return ''
    if k=='legend_rescue' and e.delta.get('fact')!=root.delta.get('fact'):
        return ''
    if k=='relic_will' and e.delta['relic_id']!=root.delta.get('relic_id'):
        return ''
    if k.startswith('form_') and root.kind=='form_change' and e.delta.get('sign')!=root.delta.get('sign'):
        return ''
    if e.delta.get('identity') and e.delta['identity']!=root.id:
        return ''
    return next((q for q in NEEDS.get(k,'').split() if q in sources(root)),'')

def consequences(e):
    return e.kind in MATERIAL or e.kind=='harm_choice' and e.why in ('forget','reject','retrain','quarrel','betray')

def claim(e):
    if e.kind in WORK:
        return e.c
    return e.b

def relations(w):
    kin=defaultdict(set)
    for i,x in w.p.items():
        for j in x.parents:
            kin[i].add(j)
            kin[j].add(i)
    for i,x in w.p.items():
        for j in x.parents:
            kin[i].update(z for z in kin[j] if j in w.p[z].parents and z!=i)
    return kin

class Atlas:
    def __init__(self,w):
        self.w=w
        self.L=w.log
        self.people=w.p
        self.family=relations(w)
        self.couples=defaultdict(list)
        self.after=defaultdict(list)
        self.before={}
        self.roots=[]
        self.bonds=defaultdict(list)
        self.profiles=defaultdict(list)
        self.branches=defaultdict(list)
        self.dreams=defaultdict(list)
        for x in w.p.values():
            if len(x.parents)==2 and x.born<0:
                self.couples[tuple(sorted(x.parents))].append(0)
        for e in self.L[1:]:
            if e.kind=='marry':
                self.couples[tuple(sorted((e.a,e.b)))].append(e.id)
            if sources(e):
                self.roots.append(e)
            if e.kind in ('wish','vow'):
                self.dreams[e.a].append(e)
            if e.kind in ('practice','work','marry','deny','vow','wish','serve','emerge','born','crown','awaken','hunt'):
                self.profiles[e.c if e.kind=='born' else e.a].append(e)
            if e.kind in BONDS and e.a and e.b:
                self.bonds[tuple(sorted((e.a,e.b)))].append(e)
            if not e.refs or e.kind in NEUTRAL:
                continue
            for n,tag in e.refs.items():
                if edge(e,tag,self.L[n]):
                    self.after[n].append(e)
        for a,b in self.couples:
            self.branches[a].append(b)
            self.branches[b].append(a)
    def relative(self,i,j,n):
        if not i or not j or i==j or j not in self.people or i not in self.people:
            return ''
        x,y=self.people[i],self.people[j]
        if max(x.born,y.born)>self.L[n].t:
            return ''
        if j in x.parents:
            return 'child'
        if i in y.parents:
            return 'parent'
        if self.family[i] and j in self.family[i]:
            return 'sibling'
        if any(m<=n for m in self.couples.get(tuple(sorted((i,j))),())):
            return 'spouse'
        return ''
    def prior(self,r):
        # Backward explanation is separate from the forward proof of necessity.
        past=r.delta.get('past',{})
        ids=set()
        stack=[r]
        while stack:
            e=stack.pop()
            for i,t in e.refs.items():
                p=self.L[i]
                if i in ids or t not in ('dead','cause','motive','origin','need','change','trigger','vow','proof',
                      'assignment','binding','contest','blow','identity','source','lie','promise','result','practice'):
                    continue
                if p.kind in ('returns','peril','attack','win','practice','vow','wish','war','natural','kill',
                      'drink','organ_sale','organ_taken','organ_graft','form_sign','legend_stolen','broken_word',
                      'bind_body','dead_rise','law_strike','magic_work','magic_shift','magic_forge','hex','maim',
                      'hunger','awaken','soul_taken','legend_origin','relic_mark','gate_open','buried','cursed_land',
                      'magic_rescue','news','field_battle','risk','recognition','feather','sacrifice','deny','serve'):
                    ids.add(i)
                    if p.kind not in ('practice','natural','war','vow','risk','field_battle','returns','hunger','peril','awaken'):
                        stack.append(p)
        for i in [past.get('death'),past.get('vow'),*past.get('grudges',{}).values(),*past.get('benefactors',{}).values()]:
            if isinstance(i,int) and 0<i<r.id:
                ids.add(i)
        return sorted(ids)
    def trace(self,r):
        # Each witness is a concrete operation that consumed a power. The bit is
        # propagated along real edges only; an unrelated sibling cannot borrow it.
        direct={}
        parent={}
        seen={r.id}
        todo=[r]
        while todo:
            p=todo.pop()
            for e in self.after.get(p.id,()):
                if e.refs[p.id]=='previous' and e.delta.get('sign') and r.kind not in ('form_change','organ_graft'):
                    continue
                if e.id in seen:
                    continue
                if e.kind in POWERS and e.kind not in ('form_change','hex','soul_return','law_strike','peril'):
                    continue
                if e.kind in ('peril','cursed_land'):
                    continue
                if e.kind=='hex' and p.kind!='curse_pass':
                    # An independently specified curse has its own bearer and price.
                    # The upstream cause is retained in its backward explanation.
                    continue
                seen.add(e.id)
                todo.append(e)
        for n in sorted(seen-{r.id}):
            e=self.L[n]
            links=[i for i,t in e.refs.items() if i in seen and edge(e,t,self.L[i])]
            if not links:
                continue
            q=requirement(e,r)
            # No incidental power credit across ordinary indirect links.
            if q and r.id not in links and not (e.delta.get('sign') and r.kind in ('form_change','organ_graft')
                    or e.delta.get('relic_id') or q=='living_song'):
                q=''
            if q and q in sources(r):
                direct[n]=q
            parent[n]=links
        return parent,direct

    def affected(self,r,parents):
        # Scan witnesses, victims, secondary actors, families, employers and enemies.
        ids=persons(r)
        past=r.delta.get('past',{})
        ids.update(past.get('family',()))
        ids.update(past.get('grudges',{}))
        for n in parents:
            e=self.L[n]
            ids.update(persons(e))
            ids.update(actors(e))
        for i in persons(r):
            ids.update(self.family[i])
            ids.update(j for j in self.branches[i] if self.relative(i,j,r.id))
        return ids & self.people.keys()

    def opening(self,h,r,back):
        x=self.people[h]
        profile=next((p for p in reversed(self.profiles[h]) if p.id<r.id and p.kind!='born'),None)
        prior=[i for i in back if h in persons(self.L[i]) and self.L[i].kind in
               ('vow','wish','deny','serve','marry','attack','legend_stolen','broken_word','organ_sale','practice','kill','natural')]
        if x.born>r.t:
            return None
        if x.beast and not profile and not prior and h!=r.a:
            return None
        if r.t-x.born<4*15 and not prior and not profile:
            return None
        return dict(job=x.job if not x.beast else x.beast,event=prior[-1] if prior else profile.id if profile else 0,
                    role='creature' if x.beast else 'resident')

    def lines(self,r,parents,proof,back,steps):
        # The same supernatural fact can have several different beneficiaries.
        paths={}
        roots=set(proof)
        for n,links in parents.items():
            if n in roots:
                paths[n]=[n]
                continue
            prev=[paths[i] for i in links if i in paths]
            if prev:
                paths[n]=min(prev,key=len)+[n]
        action=defaultdict(list)
        ends=defaultdict(list)
        for n in paths:
            e=self.L[n]
            for i in actors(e)-{0}:
                action[i].append(n)
            if consequences(e):
                for i in persons(e)|actors(e):
                    if i:
                        ends[i].append(n)
        for h in sorted(self.affected(r,parents)):
            opening=self.opening(h,r,back)
            if not opening:
                continue
            steps['past']+=1
            if not action.get(h):
                continue
            steps['act']+=1
            active=action[h]
            if not ends.get(h):
                continue
            finale=ends[h][-1]
            if finale<active[-1]:
                continue
            # Pick the significant decisions about this same person. Do not
            # let a job from another assignment explain an independent fate.
            selected=[n for n in paths if n<=finale and (h in persons(self.L[n]) or h in actors(self.L[n]))]
            if not selected:
                continue
            used=set()
            stack=list(selected)
            while stack:
                n=stack.pop()
                if n in used:
                    continue
                used.add(n)
                stack.extend(parents.get(n,()))
            used.discard(r.id)
            selected=sorted(used)
            steps['end']+=1
            yield h,opening,active,finale,selected

    def story(self,r,h,opening,active,finale,line,back,proof):
        facts=[self.L[i] for i in line]
        before=[self.L[i] for i in back]
        end=self.L[finale]
        acts=[self.L[n] for n in active]
        # Priorities select one personal turning point; repeated operations of
        # the same type and purpose are compressed into an audited set.
        def weight(e):
            return (5 if e.kind in ('leave_legion','defy_order','forced_service','form_mercy','deathless_love',
                   'rest_granted','bind_freed','bind_price','keep_bound','form_burn','remembered_aid','redirect')
                else 4 if e.kind in ('form_still','law_strike','law_wage','form_challenge','wolf_answer','form_life',
                        'reject_aid','form_take','law_confess','bind_struggle','curse_pass','runaway')
                else 3 if e.kind in WORK and e.c or e.kind=='marry' else 2)
        significant=max((e for e in facts if e.id in active or (h in persons(e) and (e.kind in MATERIAL or e.kind=='bind_struggle'))),
                        key=lambda e:(weight(e),h in actors(e),-e.id))
        witness=next((n for n in line if n in proof),None)
        if not witness:
            return
        after_people=persons(end)|persons(significant)
        # Only those without an unambiguous role or kinship need proper names.
        necessary={h}
        for i in sorted(after_people|persons(r)):
            if i not in self.people or i==h or self.relative(i,h,finale):
                continue
            if i in persons(end) and i in persons(significant) or i in persons(r):
                necessary.add(i)
        spine=[e for e in facts if e.id in (finale,significant.id,witness) or e.id in active]
        fights={e.id for e in facts if e.kind in ('attack','field_battle','sortie')}
        public={e.kind for e in spine if e.kind in COUNTRY or
                e.kind in ('remembered_aid','law_wage','ransom')}
        core=sorted({r.id,witness,significant.id,finale,*active})
        return dict(seed=self.w.seed,stage=self.w.stage,root=r.id,kind=kind(r),hero=h,opening=opening,pre=back,
            witness=witness,property=proof[witness],actions=active,turn=significant.id,finish=finale,
            post=line,spine=core,cast=sorted(necessary),fights=len(fights),public=len(public),
            evidence={n:proof[n] for n in line if n in proof})


    def meaning(self,s):
        L=self.L
        r,h,finish=L[s['root']],s['hero'],L[s['finish']]
        line=[L[n] for n in s['post']]
        pre=[L[n] for n in s['pre']]
        prior=r.delta.get('past',{})
        subject=prior.get('person') or (r.b if r.kind in ('law_strike','soul_taken') else r.a)
        flags={}
        def mark(key,*events):
            flags.setdefault(key,[e.id for e in events if e])
        def kin(i,j):
            return self.relative(i,j,r.id)
        allies=set(prior.get('family',())) if subject==h else set()
        allies.update(j for j in self.family[h]|set(self.branches[h]) if kin(h,j))
        # Only pre-existing relationships, attested by a recollection, a
        # literal cause or a past event in the root's backward graph.
        for e in pre:
            if e.kind not in BONDS or h not in (e.a,e.b) or not e.a or not e.b:
                continue
            other=e.a if e.b==h else e.b
            for z in line:
                if z.kind not in BONDS and z.kind not in WORK:
                    continue
                if not {h,other}<=persons(z) or other==h:
                    continue
                if BONDS[e.kind]*BONDS.get(z.kind,1)<0:
                    mark('reversal',e,z)
                if e.a==z.b and e.b==z.a and e.a!=e.b and z.kind not in WORK and e.kind not in ('harm_choice','attack','wound'):
                    mark('irony',e,z)
        # An explicit reversal of power, such as command over one's old enemy.
        if 'binding' in sources(r) or 'afterlife' in sources(r):
            if prior.get('killer')==r.a and h in (r.a,r.b):
                mark('reversal',L[prior['death']],r)
            if h in (r.a,r.b) and prior.get('grudges',{}).get(r.a):
                grievance=L[prior['grudges'][r.a]]
                if grievance.a==r.b and grievance.b==r.a and grievance.kind in ('deny','rob','attack'):
                    mark('irony',grievance,r)
            for e in line:
                if e.kind in ('defy_order','forced_service','deathless_love','reject_aid','leave_legion','bind_freed'):
                    if h in persons(e):
                        mark('reversal',r,e)
                if e.kind in ('defy_order','forced_service','reject_aid') and h in persons(e):
                    mark('irony',r,e)
        for e in line:
            if h not in persons(e):
                continue
            if e.kind=='curse_pass' and h==e.b:
                # Is this an answer to a specific act performed by the hero?
                paid=next((L[i] for i in e.refs if L[i].a==h and L[i].b in (e.a,e.c)),None)
                if paid and paid.kind=='kill':
                    mark('irony',paid,e)
            if e.kind in ('law_confess','jilted') and e.a==h:
                mark('irony',r,e)
            if e.kind in ('wolf_answer','form_still','form_take','reject_aid','defy_order',
                          'forced_service','curse_pass','jilted') and any(j in allies for j in (e.a,e.b)):
                mark('reversal',r,e)
            if e.kind in ('maim','bind_price','pact_due','organ_price','sacrifice','redirect') and e.a==h:
                mark('price',e)
            if e.kind in ('keep_bound','recoil','bind_struggle','ask_rest','reject_aid','kill','curse_pass',
                          'wolf_answer','jilted','form_still','forced_service','defy_order') and (
                    (persons(e)-{h})&allies or e.delta.get('relation') in ('spouse','beloved','child')):
                mark('price',r,e)
            if e.kind=='harm_choice' and e.why in ('forget','quarrel','reject','withdraw','retrain','betray') and e.a==h:
                mark('price',e)
            if e.kind=='harm_choice' and e.why=='beast' and e.b in allies:
                mark('price',e)
            if e.kind=='form_mercy' and e.b in prior.get('grudges',{}):
                mark('reversal',r,e)
            # A named third party is affected, not just present.
            if e.kind in WORK and e.c and e.c!=h:
                mark('reach',e)
            elif e.kind in ('law_wage','bind_price','leave_legion','curse_pass','remembered_aid','wolf_answer',
                      'form_still','form_burn','form_take','soul_return','jilted','form_life','forced_service',
                      'form_challenge','keep_bound','ask_rest','form_mercy','reject_aid','kill') and (
                     persons(e)-persons(r)-{h}):
                mark('reach',e)
        # A price paid at the intervention can be a sibling of the later act.
        costs=[]
        for n in [r.id,*s['pre']]:
            p=L[n]
            if p.kind not in POWERS or h not in persons(p):
                continue
            for e in self.after.get(n,()):
                if e.kind in ('maim','organ_price','pact_due') and e.a==h and e.id<=finish.id:
                    costs.append(e.id)
                    mark('price',p,e)
        # Link initial wishes only with an explicit participant and goal.
        for e in pre:
            if e.kind=='vow' and e.a==h:
                for z in line:
                    if z.kind=='redirect' and z.delta.get('former')==e.why and e.why!=z.why:
                        mark('price',e,z)
        fights=Counter((e.a,e.b) for e in line if e.kind=='attack')
        if any(n>1 for n in fights.values()):
            flags['repeated']=[e.id for e in line if e.kind=='attack']
            for e in line:
                if e.kind=='spare' and any(i<e.id for i in flags['repeated']) and any(i>e.id for i in flags['repeated']):
                    mark('mercy_loop',e)
        # A loose juxtaposition can never serve as the required magical proof.
        if any(i not in s['post'] and i!=r.id and i not in s['pre'] and i not in costs
               for chain in flags.values() for i in chain):
            flags['coincidence']=[]
        s['flags']=flags
        s['costs']=sorted(set(costs))
        # A graft that only matters through the resulting body has the same
        # public theme as a search started one link later at the change.
        if s['property']=='foreign_tissue' and L[s['witness']].kind=='form_change':
            s['kind']=kind(L[s['witness']])
        s['context']='/'.join((r.kind,r.why if r.kind in ('form_change','peril','pact','law_bell') else
                   r.delta.get('trouble',r.delta.get('species','')),self.position(h,r)))
        s['result']=token(L[s['turn']])+'>'+token(finish)
        s['focus']=int(h==subject)*3+int(h in (r.a,r.b))*2+int(h in actors(finish))*2+int(h in actors(L[s['turn']]))
        s['signature']=(s['kind'],token(L[s['turn']]),token(finish))
        # Independent material for a future card budget. Repeated labour,
        # combat rolls, accounting and journey ticks add no narrative beats.
        beats={(e.kind,e.why if e.kind in WORK|{'harm_choice'} else '')
               for e in [r,*pre,*line,*[L[i] for i in costs]]
               if e.kind not in NEUTRAL|{'old_enemy','risk','harm_trigger','harm_effect','win','recognition',
                  'consider','form_sign','legend_origin','relic_mark','old_help','magic_shift','magic_work',
                  'epic_pay','epic_call','echo_map','form_end','plan','vow','wish','war','blood_feud'}}
        work={e.why for e in line if e.kind in WORK}
        s['beats']=1+len(beats)+len(work)
        return s

    def position(self,h,r):
        if h==r.delta.get('past',{}).get('person'):
            return 'bearer'
        if h==r.a:
            return 'actor'
        if h==r.b:
            return 'target'
        if any(self.relative(h,i,r.id) for i in persons(r)):
            return 'kin'
        return 'other'

    def search(self):
        census=Counter()
        groups=[]
        index={}
        for r in self.roots:
            census['wonders']+=1
            parents,proof=self.trace(r)
            if not parents:
                continue
            census['linked']+=1
            if not proof:
                continue
            census['necessary']+=1
            pre=self.prior(r)
            census['examined']+=len(self.affected(r,parents))
            steps=Counter()
            cases=[]
            for h,opening,active,finale,line in self.lines(r,parents,proof,pre,steps):
                s=self.story(r,h,opening,active,finale,line,pre,proof)
                if not s or s['fights']>2 or s['public']>1:
                    continue
                steps['budget']+=1
                if len(s['cast'])>3 and not (len(s['cast'])==4 and set(s['cast'])-{h}<=persons(self.L[finale])):
                    continue
                steps['names']+=1
                self.meaning(s)
                cases.append(s)
            for label,n in steps.items():
                census[label]+=int(n>0)
            if cases:
                census['versions']+=len(cases)
                groups.append(cases)
        return census,groups

def train(rows):
    # One observation per situation per world. A thousand repetitions in
    # one journal cannot dominate the frequency model.
    env=Counter()
    outcomes=Counter()
    wonders=Counter()
    for _,groups,distribution in rows:
        wonders.update(distribution)
        pairs={(s['context'],s['result']) for g in groups for s in g}
        env.update({c for c,z in pairs})
        outcomes.update(pairs)
    return dict(n=len(rows),env=dict(env),outcomes={c+'|'+z:n for (c,z),n in outcomes.items()},
                count=dict(wonders),total=sum(wonders.values()))

def score(s,model):
    ctx=s['context']
    trials=model['env'].get(ctx,0)
    count=model['outcomes'].get(ctx+'|'+s['result'],0)
    # Smoothed estimates. No data is not evidence of surprise.
    surprise=0 if not trials else min(1,log2((trials+2)/(count+1))/5)*trials/(trials+3)
    rarity=min(1,log2((model['total']+1)/(1+model['count'].get(s['kind'],0)))/12)
    s['frequency']=[count,trials,model['count'].get(s['kind'],0)]
    s['score']=round(sum(WEIGHTS[f] for f in s['flags'])+WEIGHTS['surprise']*surprise+WEIGHTS['rarity']*rarity,3)
    return s['score']

def rank(groups,model):
    result=[]
    for cases in groups:
        for s in cases:
            score(s,model)
        # The narrator has a stake and acts, independently of who cast the spell.
        winner=max(cases,key=lambda s:(s['focus']+3*('price' in s['flags'])+2*('reversal' in s['flags']),s['score'],-s['hero']))
        result.append(winner)
    return sorted(result,key=lambda s:(-s['score'],s['root']))


def match_book(w,old,candidates):
    """Score the old events, not the best unrelated story of a familiar hero."""
    L=w.log
    events=set(old['events'])
    support=set(old.get('support',[]))|events
    visible=[L[i] for i in events]
    by_hero=set(old['cast'])
    # Consolidate attack, outcome and injury with their own contest.
    clashes=set()
    for e in visible:
        if e.kind in ('field_battle','sortie','attack'):
            clashes.add(e.id)
        if e.kind=='win':
            clashes.add(next((i for i,t in e.refs.items() if t=='contest'),e.id))
        if e.kind in ('kill','spare','capture','wound'):
            for n in e.refs:
                if L[n].kind=='win':
                    clashes.add(next((i for i,t in L[n].refs.items() if t=='contest'),n))
    if len(clashes)>2:
        return 0,'больше двух боёв',None
    if sum(e.kind in COUNTRY for e in visible)>1:
        return 0,'несколько карточек о власти или войне',None
    if len(by_hero)>4:
        return 0,'больше четырёх имён',None
    matches=[]
    for s in candidates:
        if s['hero'] not in by_hero:
            continue
        if not (support & {s['root'],s['witness']}):
            continue
        # The reading has to contain the change itself and a personal act or
        # consequence from that same line. A cameo alone is not a match.
        core=support.intersection(s['spine'])
        if len(core)<2 or not core.intersection({s['finish'],s['turn'],*s['actions']}):
            continue
        if not events.intersection(s['post']):
            continue
        matches.append((len(core),s['score'],s))
    if not matches:
        return 0,'нет совпадения чуда и личного продолжения',None
    _,score,s=max(matches,key=lambda row:row[:2])
    return score,'совпадение',s

def trace_facts(w,s):
    events=sorted(set([*s['pre'],s['root'],*s['post'],*s['costs'],s['opening']['event']])-{0})
    return [vars(w.log[n]) for n in events]

