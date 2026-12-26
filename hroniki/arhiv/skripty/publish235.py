"""Blind reader, separate key, replayable evidence and reader history."""
from collections import Counter
from hashlib import sha256
import json,random,sys
from pathlib import Path
from round235 import ROOT,OUT,PRIOR,read,save,fetch,memory,WORLDS,TEMP
from packs.fantasy.shelf235 import stamp,topics,features,Memory

def publish():
    data=read(OUT/'selection.json')
    past=memory()
    previous=Memory(past)
    deck=[];keys=[];proof=[];seen=[];last=set()
    coins=[i%2 for i in range(len(data))]
    random.Random('Чернила • независимая жеребьёвка 235').shuffle(coins)
    seeds=set()
    for i,(pair,side) in enumerate(zip(data,coins),1):
        if side==0:pair.reverse()
        a,b=pair
        seed=a['seed']
        assert seed==b['seed'] and seed not in seeds
        seeds.add(seed)
        w=fetch((23,seed))
        assert not topics(a)&topics(b)
        cues=set().union(*(topics(s)|set(features(s)) for s in pair))
        assert not cues&last
        last=cues
        key=sha256(f"235|{w.checksum}|{a['text']}|{b['text']}".encode()).hexdigest()[:16]
        deck.append(dict(key=key,mode='pair',left=a['text'],right=b['text']))
        keys.append(dict(key=key,no=i,seed=seed,experiment=('left','right')[side]))
        evidence=dict(key=key,seed=seed,checksum=w.checksum)
        for name,s in zip(('left','right'),pair):
            assert previous.score(s) is not None
            assert s['root'] in s['used'] and s['finish'] in s['used']
            facts=sorted(set(s['proof'])|set(s['used']))
            evidence[name]=dict(s,facts=[vars(w.log[n]) for n in facts])
            seen.append(dict(stamp(s),key=key,side=name))
        proof.append(evidence)
        del w
    assert len({s['topic'] for s in seen})==len({s['end'] for s in seen})==len(seen)
    body=json.dumps(deck,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    code=sha256(body.encode()).hexdigest()[:16]
    save(OUT/'index.html',(ROOT/'desk235.html').read_text('utf8').replace('__HASH__',code).replace('__DATA__',body))
    save(OUT/'key.json',dict(version='chernila:duel235:'+code,pairs=keys))
    save(OUT/'evidence.json',proof)
    save(OUT/'history.json',past+seen)
    counts={i:list(map(len,read(TEMP/f'read235-{i}.json'))) for i in WORLDS}
    stats=dict(worlds=len(WORLDS),pairs=len(deck),offered=len(seen),previous=len(past),
               considered=counts,unused=sorted(set(WORLDS)-seeds),
               topics=Counter(s['topic'] for s in seen),turns=Counter(s['end'] for s in seen),
               families=Counter(s['family'] for s in seen),sources=Counter(s['source'] for p in data for s in p))
    save(OUT/'stats.json',stats)
    print(stats['pairs'],code)

def tally(votes):
    key=read(OUT/'key.json')
    if (votes.get('round')!='23.3-variety' or votes.get('version')!=key['version'] or
        len(votes.get('pairs',[]))!=len(key['pairs'])):raise ValueError('Нужна выгрузка этого выпуска')
    totals=Counter()
    history=read(OUT/'history.json')
    index={(s['key'],s['side']):s for s in history if 'key' in s}
    for pair,item in zip(key['pairs'],votes['pairs']):
        if pair['key']!=item.get('key'):raise ValueError('Состав пар изменился')
        winner=item['vote']
        if winner not in (None,'both','neither','left','right'):raise ValueError('Неверный ответ')
        method=lambda side:'новый' if pair['experiment']==side else 'старый'
        totals[{None:'без ответа','both':'обе','neither':'ни одна'}.get(winner,method(winner))]+=1
        for side in ('left','right'):
            if item.get(side+'Seen') is True:
                totals['знакомо / '+method(side)]+=1
                index[pair['key'],side]['familiar']=True
    return dict(totals),history

if __name__=='__main__':
    if len(sys.argv)==1:publish()
    else:
        result,history=tally(read(Path(sys.argv[1])))
        save(OUT/'reader-history.json',history)
        print(result)

