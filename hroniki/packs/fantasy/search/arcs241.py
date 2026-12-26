"""Read-only interpretation of drama234 proofs. The scene is the unit of admission."""
from collections import Counter,defaultdict
from hashlib import sha256
from .drama234 import reference
from .wonder_data233 import POWERS

# Semantic roles belong to individual acts. No table of transitions.
INTENT=dict(organ_graft='ищет силу',release='спасает',pulled_out='спасает',
            attack='нападает',ask_rest='просит отпустить',rest_granted='отпускает',
            keep_bound='удерживает',bind_struggle='сопротивляется',bind_price='жертвует',
            kill='убивает',spare='щадит',make='создаёт',vault_open='рискует',
            borrow='берёт в долг',settle='возвращает долг',epic_win='совершает подвиг',
            form_mercy='щадит',wolf_answer='отвечает на нападение',
            cleanse='снимает чары',bind_body='подчиняет',dead_rise='подчиняет',
            defy_order='ослушивается',form_burn='лечит',sacrifice='жертвует')
DEAD={'bind_body','soul_return','dead_rise','law_strike'}
FAILED=('нет решения','нет необратимой перемены','чудо заменимо')
EDGES=set('cause result decision motive price trigger sacrifice evidence proof memory contest opposition identity origin change burden remedy binding blow petition love dead'.split())

def family(e):
    return 'мертвецы' if e.kind in DEAD else POWERS[e.kind][0]

def ranked(s):
    # Reproducible tie breaker. No variation of the frozen model's score.
    key=tuple(s[k] for k in ('seed','hero','root','turn','finish'))
    return -s['score'],sha256(str(key).encode()).digest()

def scene(s):
    return s['hero'],s['root'],s['turn']

def trace(L,s):
    # Only follow causal references. Background, co-presence and remote
    # examples of a similar act do not establish authorship.
    ids={*s['path'],s['root']}
    queue=list(ids)
    budget=set(s['proof'])
    for n in queue:
        e=L[n]
        for j,t in e.refs.items():
            if j in ids or not 0<j<n or t not in EDGES:continue
            if j not in budget and t not in ('change','trigger','contest','blow','decision','price'):continue
            if t=='dead' and e.kind=='bind_freed':continue
            ids.add(j);queue.append(j)
    return [L[i] for i in sorted(ids)]

def choice(e,h,L):
    if e.a!=h:return ''
    k=e.kind
    if k=='judgement':return {'spare':'щадит','kill':'выбирает месть'}.get(e.why,'')
    if k=='make' and (e.c or reference(e,'binding')):return ''
    if k=='kill':
        hit=reference(e,'blow')
        if not hit or L[hit].delta.get('attacker')!=h:return ''
    if k=='spare' and not reference(e,'cause'):return ''
    if k=='epic_win' and e.why=='epic' and e.delta.get('feat') in ('evacuate','underworld','souls'):
        return 'спасает'
    if k=='cleanse' and e.b and e.b!=h:return ''
    if k=='pulled_out' and not e.b:return ''
    if k=='attack' and e.why=='avenge':return 'мстит'
    if k=='attack' and e.why=='escape':return 'бежит'
    return INTENT.get(k,'')

def outcome(w,r,z,v,actor,h,kin):
    # End state plus the fact that makes the change lasting.
    k=z.kind
    if k=='kill':
        if h==z.b:return 'погибает',z.id
        if h==z.a and kin:return 'убивает близкого',z.id
        if h==z.a and r.kind=='form_change' and h==r.a:
            return 'убивает противника',z.id
    if k=='spare' and v and not v.delta['former_friend'] and h in (z.a,z.b):
        # In this world a verdict of mercy creates a mutual friendship.
        return 'обретает друга',z.id
    if k=='leave_legion' and reference(z,'price'):
        if h==z.a:return 'обретает свободу',z.id
        if h==z.b:return 'платит за чужую свободу',reference(z,'price')
    if k in ('unbound','rest_granted') and z.why in ('rest','risen'):
        if actor.kind=='ask_rest' and kin:return 'возвращает близкому покой',z.id
        if actor.kind=='rest_granted' and (kin or reference(actor,'love')):
            return 'прощается с близким',z.id
    if k=='keep_bound' and actor.id==z.id and reference(z,'love') and z.delta.get('paid'):
        return 'отказывает семье ради любви',z.id
    if z.delta.get('saved'):
        if z.delta['saved']==h:return 'избегает смерти',z.id
        if kin:return ('не может убить близкого' if z.b==h else 'сохраняет жизнь близкому'),z.id
    # A permanent change of body counts only with a consequence beyond the
    # symptom. Routine theft, temporary paralysis and repeated work do not.
    if r.kind=='form_change' and r.a==h and actor.kind=='organ_graft' and k in ('spare','form_mercy'):
        return 'теряет человеческий облик',r.id
    return '',0

def agency(w,s,events,h,opening,related):
    L=w.log
    r,z=L[s['root']],L[s['finish']]
    v=next((e for e in events if e.kind=='judgement' and e.id in z.refs),None)
    interest=(z.delta.get('saved') or (z.b if z.a==h or z.c==h else z.a))
    kin=related(h,interest,z.id)
    choices=[]
    for e in events:
        label=choice(e,h,L)
        if not label:continue
        # A failed petition, an unsuccessful revolt, or the mere creator
        # of a binding has no causal claim on its eventual dissolution.
        if z.kind=='bind_freed':continue
        if e.kind in ('bind_body','dead_rise') and e.id==r.id:continue
        if e.kind=='ask_rest' and z.kind=='keep_bound':continue
        if e.kind=='attack' and r.kind=='legend_origin' and e.id>r.id:continue
        if e.kind=='attack' and e.id not in s['path'] and not any(
              t.refs.get(e.id)=='contest' and t.id==reference(z,'blow') for t in events):continue
        if e.kind=='dead_rise' and z.kind=='form_life' and e.id!=reference(z,'proof'):continue
        if e.kind=='spare' and v:continue
        if e.kind=='kill' and (v or reference(e,'decision')):continue
        if e.kind=='kill' and e.id<r.id and not (r.delta.get('fact')==e.id or
            r.why=='curse_pass' or z.kind=='form_life'):continue
        if e.kind=='form_mercy' and e.id==z.id:continue
        choices.append((e,label))
    # Prefer a verdict over an attempt. A forced response is not a choice.
    actor,label=choices[-1] if choices else (None,'')
    changed,permanent=outcome(w,r,z,v,actor,h,kin) if actor else ('',0)
    if actor and not changed and z.kind in ('spare','form_mercy'):
        for earlier,action in choices[:-1]:
            changed,permanent=outcome(w,r,z,v,earlier,h,kin)
            if changed:actor,label=earlier,action;break
    power=essential(w,s,events)
    # A challenge made while immobilised is not reliable evidence of choice.
    if any(e.kind=='form_still' and any(t.kind=='attack' and t.a==e.b and e.id<t.id
            and t.t<e.delta['until'] for t in events) for e in events):
        actor=None;label='';changed='';permanent=0
    step=0 if not actor else 1 if not changed else 2 if not power else 3
    cause=r.a
    if r.kind=='hex':
        cause=r.b if r.why!='curse_pass' else r.a
    if r.kind=='relic_awake':cause=L[s['turn']].a if reference(z,'memory') else r.a
    if r.kind=='form_change' and not s['setup']:cause=0
    source='сам' if cause==h else 'близкий' if cause and related(h,cause,z.id) else (
        'враг' if cause and (r.kind in DEAD or r.kind=='hex' or any(e.a==cause and e.b==h and
        e.kind in ('kill','attack','harm_choice') for e in events)) else 'случай')
    if r.kind=='hex' and r.why!='curse_pass' and r.a==h and r.a==r.b:source='случай'
    if r.kind=='hex' and h!=r.a:
        cause=r.a
        source='близкий' if related(h,r.a,z.id) else 'враг'
    start=opening['job']
    if r.kind in DEAD and r.b==h:start+=' после смерти'
    if r.kind in DEAD and r.a==h:start='некромант'
    if r.kind=='form_change' and r.why=='lich':start='некромант';source='сам';cause=r.a
    arc=dict(start=start,opening=opening['event'],source=source,decision=label or 'нет решения',
             actor=actor.id if actor else 0,end=changed or z.kind,irreversible=permanent,
             evidence=[e.id for e in events],power=power)
    arc['origin']=cause
    arc['initial_fact']=s['setup'] or r.id
    arc['permanent_change']=changed
    arc['terminal']=z.id
    return step,arc

def essential(w,s,events):
    # The inherited proof binds each use to the exact producer. Demand a
    # non-substitutable operation on this branch, not just a magical source.
    L=w.log
    r,u,z=(L[s[k]] for k in ('root','witness','finish'))
    prop=s['action']
    if prop not in POWERS[r.kind][1].split():return 0
    if prop=='other_body':
        if u.delta.get('sign')!=r.delta.get('sign') or u.a!=r.a:return 0
        if u.kind=='form_mercy':return 0  # recognition alone would work without magic
        if u.kind=='form_take':
            if not any(e.kind=='attack' and e.why=='hunt' and e.refs.get(u.id)=='motive' for e in events):
                return 0
            return next((e.id for e in events if e.kind=='win' and e.refs.get(r.id)=='body'),0)
        return u.id
    if prop=='compulsion':
        return u.id if u.delta.get('source')==r.id and u.why in ('beast','restrained','forget') else 0
    if prop=='living_song':
        return u.id if u.delta['fact']==r.delta['fact'] and u.delta['count']>0 else 0
    if prop=='own_will':
        mark=reference(u,'memory')
        if mark:
            return u.id if L[mark].delta['relic_id']==r.delta['relic_id'] and L[mark].b==u.delta['saved'] else 0
        return u.id if reference(u,'blow') and u.delta.get('charge')==0 and u.delta.get('saved')==u.a else 0
    if prop in ('binding','afterlife'):
        return u.id if reference(u,'identity')==r.id or any(e.refs.get(r.id)=='binding' for e in events) else 0
    return 0


def collect(w,data,related):
    groups=defaultdict(list)
    for s in data['cases']:
        s['seed']=w.seed
        events=trace(w.log,s)
        best=-1
        for h,op in s.pop('options'):
            step,arc=agency(w,s,events,h,op,related)
            if step>best:
                hero,opening,best,record=h,op,step,arc
            if best==3:break
        s.update(hero=hero,opening=opening,agency_switch=hero!=s['hero'],step=best,arc=record,
                 family=family(w.log[s['root']]))
        s['line']=record['decision']+' → '+(record['end'] if record['irreversible'] else 'без перемены')
        groups[scene(s)].append(s)
    out=[]
    for options in groups.values():
        first=min(options,key=lambda s:(-s['step'],*ranked(s)))
        first['branches']=[dict(finish=t['finish'],step=t['step'],decision=t['arc']['actor']) for t in options]
        first['variants']=len(options)
        first['endings']=sorted({s['finish'] for s in options})
        out.append(first)
    return sorted(out,key=ranked)

def profile(s):
    # Different internal relation flags needn't produce different stories.
    return (s['family'],s['signature'][2],s['arc']['decision'],s['signature'][3])

def select(cases):
    used=set();seen=set()
    lines,types=Counter(),Counter()
    result=[]
    for s in sorted(cases,key=ranked):
        if s['step']!=3 or s['seed'] in used:continue
        if lines[s['line']]>=2 or types[s['family']]>=3:continue
        if profile(s) in seen:continue
        seen.add(profile(s))
        used.add(s['seed'])
        lines[s['line']]+=1
        types[s['family']]+=1
        result.append(s)
        if len(result)==10:break
    # Separate similar readings without changing membership or scores.
    ordered=[]
    def themes(s):
        tags={s['family']}
        if s['signature'][2]=='form_life':tags.add('мертвецы')
        return tags
    while result:
        remaining=Counter(s['family'] for s in result)
        best=min(result,key=lambda s:(int(bool(ordered) and bool(themes(s)&themes(ordered[-1]))),
                -remaining[s['family']],sum(1 for t in ordered[-2:] if t['family']==s['family']),
                *ranked(s)))
        result.remove(best)
        ordered.append(best)
    return ordered

