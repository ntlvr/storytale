"""One reading history for both sides. No dependence on a vote or a method."""
from collections import Counter,defaultdict
from random import Random
from .read235 import EFFECT,AFTERLIFE,LOSSES
import re

# Similar changes remain similar across source powers and spell names.
GROUPS={'превращение':'тело','пересадка':'тело','неблагодарность':'помощь','выкуп':'помощь',
        'плен':'спасение','семья':'спасение','зелье':'тело'}
LIMIT={'тело':3,'дьявол':2,'близкие':3,'помощь':2,'мечта':2,'любовь':2}
PIVOT={'ответная помощь':'ответ добром','взаимность':'ответ добром',
       'плен':'пощадил своего','кража':'пощадил своего',
       'потеря памяти':'забвение','утрата ремесла':'немота'}
def features(s):
    family=GROUPS.get(s['family'],s['family'])
    turn=PIVOT.get(s['end'],s['end'])
    return family,s['topic'],turn

def stamp(s):
    f,k,t=features(s)
    return dict(seed=s['seed'],hero=s['hero'],root=s['root'],finish=s['finish'],
                topic=k,end=t,family=f)

def previous(s,seed,facts):
    by={e['id']:e for e in facts}
    root=by[s['root']]
    z=by[s['finish']]
    k=root['kind']
    d=root['delta']
    theme=d.get('trouble',d.get('species',root['why']))
    theme=EFFECT.get(theme,theme)
    family={'form_change':'тело','organ_graft':'тело','pact':'дьявол','law_bell':'слава',
            'drink':'любовь','relic_awake':'реликвия','hex':'близкие'}.get(k,k)
    topic={'pact':'сделка/'+str(d.get('price')),'law_bell':'колокол',
           'drink':'приворот','relic_awake':'память вещи'}.get(k,theme)
    if k in AFTERLIFE or theme=='lich':family=topic='посмертие'
    end={'harm_choice':{'reject':'страх','quarrel':'ссора','forget':'забвение'}.get(z['why'],z['why']),
         'settle':'заём','relic_will':'отказ убить','kill':'расплата','law_confess':'признание',
         'form_mercy':'узнавание','curse_pass':'наследство','cleanse':'ответ добром'}.get(z['kind'],z['kind'])
    return dict(seed=seed,root=s['root'],hero=s['hero'],finish=s['finish'],topic=topic,end=end,family=family)

def words(s):
    # Ignore proper names, amounts and the shortest function words.
    return frozenset(x for x in re.findall('[а-яёА-ЯЁ]+',s['text']) if len(x)>3 and x.islower())

def overlap(a,b):
    return len(a&b)/max(1,len(a|b))

def topics(s):
    costs={'цена/'+code for code,loss in LOSSES.items() if loss.price in s['text']}
    if 'кто делал' in s['text']:costs.add('ход/против мастера')
    if s.get('aim'):costs.add('цель/'+s['aim'])
    if s['family']=='вечная молодость' or s['family']=='дьявол':costs.add('плата за желание')
    return {s['topic'],'дело/'+s['trade']}|costs|{t for t,stem in (('hoard','дракон'),('spider','паук'),('basilisk','василиск'),
            ('troll','тролл'),('приворот','приворот'),('песня','песн'),('песня','пев'),('seal','врата'),
            ('evacuate','долин'),('оборотень','волком'),('дьявол','дьявол')) if stem in s['text'].lower()}

class Memory:
    def __init__(self,history):
        self.past={(s['seed'],s['root']) for s in history}
        self.heroes={(s['seed'],s['hero']) for s in history}
        self.outcomes={(s['seed'],s['finish']) for s in history}
        self.topics=Counter()
        self.families=Counter()
        self.turns=Counter()
        self.recent=set()
        for ago,s in enumerate(reversed(history[-80:])):
            weight=(1-ago/80)*(2 if s.get('familiar') else 1)
            self.topics[s['topic']]+=weight
            self.families[s['family']]+=weight
            self.turns[s['end']]+=weight
            if ago<40 or s.get('familiar'):self.recent.add((s['topic'],s['end']))

    def score(self,s):
        i=s['seed']
        if ((i,s['root']) in self.past or (i,s['hero']) in self.heroes or
            (i,s['finish']) in self.outcomes):return
        f,k,t=features(s)
        if (k,t) in self.recent:return
        fatigue=6*self.topics[k]+2*self.turns[t]+self.families[f]
        return min(s['score'],65)+s['bonus']-min(25,fatigue)

def choose(groups,history,random_seed='Чернила • полка 235'):
    rng=Random(random_seed)
    memory=Memory(history)
    rows={}
    for i,sides in groups.items():
        for side,group in enumerate(sides):
            options=defaultdict(list)
            for s in group:
                q=memory.score(s)
                if q is None:continue
                f,k,t=features(s)
                options[f,k,t].append((q,s))
            choices=[]
            for (f,k,t),items in options.items():
                for q,s in sorted(items,key=lambda pair:-pair[0])[:3]:
                    choices.append((q,s,f,k,t,words(s),topics(s)))
            rows[i,side]=choices
    best=(-1,0)
    solution=[]
    for _ in range(480):
        order=list(groups)
        rng.shuffle(order)
        order.sort(key=lambda i:min(len(rows[i,j]) for j in range(2))*rng.uniform(.45,1.55))
        families=Counter();kinds=Counter();turns=Counter();tags=Counter()
        leads=set();printed=[];pairs=[]
        total=0
        for i in order:
            def viable(side):
                for q,s,f,k,t,w,more in rows[i,side]:
                    if s['lead'] in leads or families[f]>=LIMIT.get(f,1):continue
                    if kinds[k]>=1 or turns[t]>=1:continue
                    if any(tags[x]>=(1 if x.startswith(('цена/','цель/','ход/')) else 3 if x=='плата за желание' else 2) for x in more):continue
                    if any(overlap(w,other)>.29 for other in printed):continue
                    yield (q-5*families[f]+rng.uniform(0,18),s,f,k,t,w,more)
            sides=[sorted(viable(j),key=lambda x:-x[0]) for j in range(2)]
            if not all(sides):continue
            pick=None
            for a in sides[0]:
                for b in sides[1]:
                    if a[1]['lead']==b[1]['lead'] or a[2]==b[2] or a[4]==b[4] or a[6]&b[6] or overlap(a[5],b[5])>.29:continue
                    if {a[1]['hero'],*a[1]['names']}&{b[1]['hero'],*b[1]['names']}:continue
                    if set(a[1]['used'])&set(b[1]['used']):continue
                    if not pick or pick[0]<a[0]+b[0]:pick=a[0]+b[0],a,b
                    break
            if not pick:continue
            pair=[]
            for q,s,f,k,t,w,more in pick[1:]:
                total+=memory.score(s)-4*families[f]
                families[f]+=1;kinds[k]+=1;turns[t]+=1;tags.update(more)
                leads.add(s['lead']);printed.append(w);pair.append(s)
            pairs.append(pair)
        if (len(pairs),total)>best:
            best=len(pairs),total
            solution=pairs
    # Put space between related readings, even on opposite sides of the screen.
    def cues(pair):
        return set().union(*(topics(s)|set(features(s)) for s in pair))
    arranged=[]
    for _ in range(100):
        pending=solution[:]
        rng.shuffle(pending)
        arranged=[]
        while pending:
            conflict=lambda p:sum(len(cues(p)&cues(q))*weight for q,weight in zip(reversed(arranged),[100,6,1]))
            pair=min(pending,key=conflict)
            if conflict(pair)>=100:break
            arranged.append(pair);pending.remove(pair)
        if not pending:return arranged
    raise RuntimeError('Не удалось разнести соседние темы')

