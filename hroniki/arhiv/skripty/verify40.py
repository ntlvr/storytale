"""Paired journal audit. Only event links and observed changes are used."""
from collections import Counter, defaultdict
import csv
from pathlib import Path
import json
from bench40 import SEEDS, ROOT, read, log
from verify39 import parents, action, serious, MAGIC
from packs.fantasy.properties40 import P, WANTS, OLD, OLD_WEAK, ALIASES, TRAITS, AURA, FLESH, NATIVE, ENDOW, PRICE, OTHER

OUT=Path('checks-world40')
MAIN=('hex','maim','pact','soul_taken','bind_body','organ_graft','form_change','disfigured',
      'spellbound','second_life','legend_lives')
WORK=('magic_work','magic_forge','magic_rescue','magic_shift')
ROLES={'source','lift','custody','access','attempt','division','recovery','overcome',
       'lure','witness','exposure','storage','defence','cover','use','purpose','terms','hex','outcome'}
DO={'item_change','item_use','property_use','caught_taking','reclaim','ask_raise','attack',
    'ask_rest','marry','letter','seek_contact','ransom','release','harm_choice','depart',
    'aid','join','settle','move','separation','safekeeping','seclusion','exchange',
    'profession','renounce','revolt','buy','steal','petition','spare','turn','old_help',
    'refuse_pact','pact','wolf_answer','stand_apart','trial','trade','rob'}
OBSERVED={'harm_effect','harm_choice','property_effect','intercept','unseen','cleanse','legend_rescue',
          'pact_due','wound','law_wage','lost_purpose','form_life','spellbound','devil_lesson',
          'devil_gold','devil_heal','devil_youth','borrowed_fame','devil_voice','devil_restore'}
OPTS=('count','no_trace','self','other','both','neither','goals')


def origin(e):
    if e.kind=='maim' and e.delta.get('origin_type') not in ('pact','magic','graft'):
        return 0
    if e.kind not in MAIN+WORK:
        return 0
    if e.kind=='soul_taken':
        return e.b
    return e.c if e.kind=='second_life' else e.a


def edges(e,L):
    yield from parents(e,L)
    for n,role in e.refs.items():
        if role in ROLES and (role!='source' or e.kind in ('property_effect','intercept')):
            yield n
    if e.kind=='seek_property':
        yield e.delta['reason']


def causal(L):
    labels={}
    marks={}
    reasons={}
    legends={}
    for e in L[1:]:
        n,k=e.id,e.kind
        roots=set()
        links=list(edges(e,L))
        if k=='legend_lives':
            legends[e.delta['fact']]=n
        if k=='legend_rescue' and e.delta['fact'] in legends:
            links.append(legends[e.delta['fact']])
        for j in links:
            if j in labels:
                roots.update(r for r in labels[j] if labels[j][r]<7 and not (
                    k=='soul_return' and L[r].kind=='soul_taken' and e.refs.get(r)!='origin'))
        if roots:
            labels[n]={r:1+min(labels[j].get(r,9) for j in links if j in labels) for r in roots}
            if k in ('vow','seek_property'):
                # A newly discovered tool must not become the motive of an old wish.
                motivated=roots
                if k=='seek_property':
                    motivated=roots.intersection(labels.get(e.delta['reason'],{}))
                if motivated:
                    reasons[n]=min(motivated)
                    for r in motivated:
                        marks[r].setdefault('goals',n)
            move=k in DO or k in ('witness_choice','recognition_choice') and action(e)
            if k=='harm_choice':
                move=action(e)
            if k=='depart' and e.why in ('return','escort','follow_trace','scent'):
                move=False
            if move or serious(e) or k in OBSERVED:
                for r in roots:
                    d=marks[r]
                    d.setdefault('trace',n)
                    if move and e.a:
                        d.setdefault('self' if e.a==origin(L[r]) else 'other',n)
        if origin(e):
            labels.setdefault(n,{})[n]=0
            marks[n]={}
            if k=='organ_graft' and e.delta.get('outcome')=='death':
                marks[n]['trace']=n
    counts=defaultdict(Counter)
    for root,d in marks.items():
        kind=L[root].kind
        for group in (kind,'personal' if kind in MAIN else 'work','all'):
            c=counts[group]
            c['count']+=1
            c['no_trace']+=int('trace' not in d)
            c['self']+=int('self' in d)
            c['other']+=int('other' in d)
            c['both']+=int('self' in d and 'other' in d)
            c['neither']+=int(not ('self' in d or 'other' in d))
    for n,r in reasons.items():
        for group in (L[r].kind,'personal' if L[r].kind in MAIN else 'work','all'):
            counts[group]['goals']+=1
    return counts,marks,reasons


def csvfile(name,rows):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,delimiter=';',lineterminator='\n').writerows(rows)


def report():
    OUT.mkdir(exist_ok=True)
    total=defaultdict(Counter)
    intentional=Counter()
    carriers=defaultdict(set)
    seeds_used=defaultdict(set)
    actual_types=defaultdict(set)
    goal_types=Counter()
    traces=Counter()
    worlds=defaultdict(set)
    triggers=Counter()
    kinds=Counter()
    fees=Counter()
    views=Counter()
    table=[['version','seed','seconds','events','raised','family','lessons','pact','people','cash',*OPTS,'digest']]
    for seed in SEEDS:
        for v in (39,40):
            data=read(v,seed)
            _,L=log(v,seed)
            counts,marks,reasons=causal(L)
            (ROOT/f'proof{v}-{seed}.json').write_text(json.dumps(dict(marks=marks,goals=reasons)),encoding='utf8')
            goal_types.update((v,L[n].kind) for n in reasons)
            for g,c in counts.items():
                total[v,g]+=c
            table.append([v,seed,data['seconds'],data['events'],*[data['kinds'].get(k,0) for k in
                         ('bind_body','return_cost','devil_lesson','pact')],data['people'],data['cash'],
                          *[counts['personal'][k] for k in OPTS],data['digest']])
            for e in L[1:]:
                if e.kind=='pact':
                    fees[v,e.why,e.delta['price']]+=1
                if v==39:
                    continue
                k=e.kind
                if k in ('item_change','item_use','property_use','reclaim','observe_property','seek_property',
                         'caught_taking','spent_effort','heard_property','intercept','beast_bargain','threat_exposed'):
                    kinds[k,e.why]+=1
                if k=='item_change':
                    assert e.delta['owner']!=e.delta['previous']
                    if e.why=='sell':
                        assert e.delta['before'][0]-e.delta['after'][0]==e.delta['paid']>0
                    if e.why=='steal' and e.delta['kind40']=='price':
                        views[e.delta['key']]+=1
                if k in ('seek_property','property_use','item_change','property_effect','observe_property'):
                    assert e.refs and all(0<j<e.id for j in e.refs)
                if k=='seek_property' and e.id in reasons:
                    triggers[e.why]+=1
                if k!='property_effect':
                    continue
                a=e.delta['action']
                key=e.why
                traces[key]+=1
                if 'carrier' in e.delta:
                    ref=e.delta['carrier']
                    carriers[key].add((seed,ref))
                    src=L[ref]
                    actual_types[key].add(e.delta['material']+'/'+str(src.delta.get('item') or
                        src.delta.get('species') or src.delta.get('loss') or src.delta.get('trouble') or src.why))
                if a in ('contact','storage','reflect'):
                    continue
                assert a in ('use','wear','eat','direct','defend','display')
                seeds_used[key].add(seed)
                intentional[key,a]+=1
                worlds[key,a].add(seed)
            del L
        print(seed,flush=True)
    csvfile('goals.csv',[['version','kind','count']]+[[*k,v] for k,v in sorted(goal_types.items())])
    csvfile('worlds.csv',table)
    rows=[['version','seed','devil_lessons','requests','raised','family_cost','army_dead','seconds','digest']]
    if all((ROOT/f'36-{s}.json').exists() for s in SEEDS):
        for v in (36,39,40):
            for seed in SEEDS:
                raw=read(v,seed)
                rows.append([v,seed,*[raw['kinds'].get(k,0) for k in
                              ('devil_lesson','ask_raise','bind_body','return_cost','dead_rise')],
                             raw['seconds'],raw['digest']])
        csvfile('necromancy.csv',rows)
    csvfile('miracles.csv',[['stage','kind','name',*OPTS]]+[
      [v,g,MAGIC.get(g,g),*[total[v,g][k] for k in OPTS]] for g in (*MAIN,*WORK,'personal','work','all') for v in (39,40)])
    csvfile('actions.csv',[['kind','why','count']]+[[*k,v] for k,v in sorted(kinds.items())]+
            [['from_miracle',k,v] for k,v in triggers.items()]+[['stolen_price',k,v] for k,v in views.items()])
    csvfile('prices.csv',[['stage','wish','price','count']]+[[*k,v] for k,v in sorted(fees.items())])
    csvfile('pairs.csv',[['property','action','uses','worlds','seeds']]+[
        [*k,v,len(worlds[k]),','.join(str(i) for i in sorted(worlds[k]))] for k,v in intentional.most_common()])
    catalog={p:[f'{g}/{k}' for g,d in [('beast',NATIVE),('charm',ENDOW),('price',PRICE),('organ',FLESH),
                    ('gift',AURA),('material',OTHER)] for k,v in d.items() if p in v] for p in P}
    csvfile('properties.csv',[['key','name','wants','stops','effect','duration','trace','types',
        'active_carriers','changes','deliberate','sources','worlds_use','observed']]+[
        [k,r.name,','.join(r.wants),','.join(r.stops),r.change,r.duration,r.trace,len(catalog[k]),len(carriers[k]),
         traces[k],sum(v for (p,a),v in intentional.items() if k==p),','.join(catalog[k]),len(seeds_used[k]),','.join(sorted(actual_types[k]))] for k,r in P.items()])
    csvfile('dictionary.csv',[['origin','raw','mapping']]+[
        [g,p,ALIASES.get(p,p if p in P else 'trait' if p in TRAITS else 'legacy')]
        for g,pool in [('property',OLD),('weakness',OLD_WEAK)] for p in sorted(pool)])
    print('personal',total[39,'personal'],total[40,'personal'])
    print('actions',intentional.most_common(6),sum(v>=3 for v in map(len,worlds.values())))


if __name__=='__main__':
    report()
