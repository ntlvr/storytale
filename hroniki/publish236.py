"""Reopen exactly the same blind ballot as full, journal-backed cards."""
from pathlib import Path
from hashlib import sha256
import json,sys
from round235 import ROOT,OUT as PRIOR,read,save,fetch,batch
from packs.fantasy.cards236 import Book
from publish235 import tally as previous_tally
from run import digest

OUT=ROOT/'checks236'
ROUND='23.6-cards'

def expand(pair):
    w=fetch((23,pair['seed']))
    if not digest(w)==pair['checksum']==w.checksum:raise ValueError('Изменился журнал')
    reader=Book(w)
    evidence=dict(key=pair['key'],seed=w.seed,checksum=w.checksum)
    deck=dict(key=pair['key'])
    for side in ('left','right'):
        s=pair[side]
        cards=reader.read(s)
        ids=sorted({i for c in cards for i in c['events']})
        deck[side]=dict(title=w.p[s['hero']].name,cards=cards)
        evidence[side]=dict(hero=s['hero'],root=s['root'],finish=s['finish'],
                            facts=[vars(w.log[i]) for i in ids],cards=cards)
    return deck,evidence

def publish():
    pairs=read(PRIOR/'evidence.json')
    sealed=read(PRIOR/'key.json')
    by_key={v[0]['key']:v for _,v in batch(expand,pairs,3)}
    deck,evidence=map(list,zip(*(by_key[p['key']] for p in sealed['pairs'])))
    raw=json.dumps(deck,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    code=sha256(raw.encode('utf8')).hexdigest()[:16]
    lines=[]
    OUT.mkdir(exist_ok=True)
    for i,row in enumerate(deck,1):
        for side,label in [('left','Левая'),('right','Правая')]:
            s=row[side]
            lines.append(f"Пара {i} · {label} · {s['title']}")
            for j,c in enumerate(s['cards'],1):
                gap=c['gap']+' · ' if 'gap' in c else ''
                lines.append(f"{j}. {gap}{c['text']}  [№{c['id']}]")
            lines.append('')
    print(code,[len(d[s]['cards']) for d in deck for s in ('left','right')])
    save(OUT/'stories.txt','\n'.join(lines))
    save(OUT/'evidence.json',evidence)
    save(OUT/'key.json',dict(version='chernila:cards236:'+code,pairs=sealed['pairs']))
    save(OUT/'index.html',(ROOT/'desk236.html').read_text('utf8').replace('__HASH__',code).replace('__DATA__',raw))

def tally(votes):
    key=read(OUT/'key.json')
    if votes.get('round')!=ROUND or votes.get('version')!=key['version']:
        raise ValueError('Нужны ответы из карточного выпуска')
    base=read(PRIOR/'key.json')
    if base['pairs']!=key['pairs']:raise ValueError('Ключи двух выпусков разошлись')
    return previous_tally(dict(votes,round='23.3-variety',version=base['version']))

if __name__=='__main__':
    if len(sys.argv)==1:publish()
    else:
        counts,history=tally(read(Path(sys.argv[1])))
        save(OUT/'reader-history.json',history)
        print(counts)

