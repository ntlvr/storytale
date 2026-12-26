"""Blind local ballot and separate, auditable key."""
from contest234 import retrieve,OUT,ROOT,save,read,fetch,sha256,json,Counter
from packs.fantasy.read234 import project,Reader
from collections import defaultdict
from pathlib import Path
import sys,re

def mode(a,b):
    if not a or not b:return 'single' if a or b else 'empty'
    return 'same' if a['text']==b['text'] or (a['finish']==b['finish'] and
            (a['witness']==b['witness'] or a['root']==b['root'])) else 'pair'

def publish():
    rows=retrieve()
    deck=[];key=[];proof=[];issues=[]
    counts=defaultdict(Counter)
    for i,d in enumerate(rows,1):
        w=fetch((23,d['seed']))
        assert w.checksum==d['checksum']
        reader=Reader(w)
        variants=[]
        for tag in ('old','new'):
            s=d[tag]
            if not s:
                variants.append(None)
                continue
            p=project(s)
            try:
                rendered=reader.read(p)
            except (KeyError,ValueError,AttributeError) as exc:
                issues.append([i,tag,str(exc)])
                variants.append(None)
                continue
            visible=rendered['text']
            assert visible.count('.') in (1,2) and 'None' not in visible
            assert len(rendered['names'])<=3,(i,rendered['names'])
            assert p.finish in rendered['used']
            facts=sorted(set(p.ids)|set(rendered['used']))
            events=[vars(w.log[n]) for n in facts]
            variants.append(dict(rendered,root=p.root,hero=p.hero,witness=p.witness,turn=p.turn,
                         finish=p.finish,facts=events))
            counts[tag,'kind'][s['kind']]+=1
            counts[tag,'finish'][w.log[p.finish].kind]+=1
            counts[tag,'pattern'][w.log[p.witness].kind+' → '+w.log[p.finish].kind]+=1
        if d['experimentSide']==0:
            variants.reverse()
        a,b=variants
        m=mode(a,b)
        uid=sha256(('duel|'+w.checksum+'|'+str(i)).encode()).hexdigest()[:16]
        deck.append(dict(key=uid,mode=m,left=(a or b or {'text':'Обе версии отсутствуют'})['text'],
                         right=b['text'] if m=='pair' else ''))
        key.append(dict(key=uid,no=i,seed=d['seed'],mode=m,
                        experiment=('left','right')[d['experimentSide']],single=('left' if a else 'right') if m=='single' else None))
        proof.append(dict(no=i,key=uid,checksum=w.checksum,left=a,right=b))
        del reader,w
    data=json.dumps(deck,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    code=sha256(data.encode()).hexdigest()[:16]
    save(OUT/'index.html',(ROOT/'desk234.html').read_text('utf8').replace('__HASH__',code).replace('__DATA__',data))
    modes=Counter(x['mode'] for x in deck)
    save(OUT/'key.json',dict(version='chernila:duel:'+code,pairs=key))
    save(OUT/'evidence.json',proof)
    save(OUT/'stats.json',dict(modes=modes,errors=issues,
                 counts={tag:{f:counts[tag,f] for f in ('kind','finish','pattern')} for tag in ('old','new')}))
    print(modes,issues)

def tally(votes):
    meta=read(OUT/'key.json')
    if (votes.get('round')!='23.3-tournament' or votes.get('version')!=meta['version']
            or len(votes.get('pairs',[]))!=len(meta['pairs'])):
        raise ValueError('Нужна выгрузка именно этого турнира')
    totals=Counter()
    for pair,item in zip(meta['pairs'],votes['pairs']):
        if pair['key']!=item.get('key'):raise ValueError('Изменился состав пар')
        v=item['vote']
        if v is None:
            totals['без ответа']+=1
        elif pair['mode']!='pair':
            if v not in ('yes','no','skip'):raise ValueError('Неверный ответ')
            totals[pair['mode']+'/'+v]+=1
        else:
            if v not in ('both','neither','left','right'):raise ValueError('Неверный ответ')
            totals['сравнений']+=1
            if v=='both':totals['обе']+=1
            elif v=='neither':totals['ни одна']+=1
            elif v==pair['experiment']:totals['новый']+=1
            else:totals['старый']+=1
    for tag in ('новый','старый'):
        totals[tag+' с учётом обеих']=totals[tag]+totals['обе']
    return dict(totals)

if __name__=='__main__':
    print(json.dumps(tally(read(Path(sys.argv[1]))),ensure_ascii=False,indent=2))

