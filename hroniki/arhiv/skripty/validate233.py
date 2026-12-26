from rounds.round233 import *
from packs.fantasy.search.wonder233 import *
from hashlib import sha256
import re
def locked():
    # Пути в freeze.json записаны на Windows через обратную черту, на Linux их надо развернуть.
    assert all(sha256((ROOT/p.replace('\\','/')).read_bytes()).hexdigest()==d for p,d in read(OUT/'freeze.json').items())
def old_books(issue):
    html=(ROOT/f'checks{issue}/index.html').read_text('utf8')
    books=json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>',html,re.S)[1])
    if issue!=23:
        marks=read(next(Path.home().joinpath('Downloads').glob(f'PV-{issue}-*.json')))
        lookup={s['key']:s for s in marks['stories']}
    if issue in (20,22):
        proof=read(ROOT/f'checks{issue}/evidence.json')
    for n,b in enumerate(books,1):
        if issue==23:
            b['points']=None
            b['support']=[i for c in b['cards'] for i in c['also']]
        else:
            row=lookup[b['key']]
            if row['points']==None:
                continue
            assert row['events']==b['events']
            b['points']=row['points']
            if issue in (20,22):
                version=proof[n-1]['versions'][0]
                assert b['seed']==version['seed']
                b['support']=[i for c in version['cards'] for i in c.get('sources',[])]
        b['issue']=issue
        b['no']=n
        yield b

def evaluate():
    locked()
    model=read(OUT/'frequencies.json')
    table=[]
    for issue,stage in [(14,13),(20,19),(22,22),(23,23)]:
        cache=defaultdict(list)
        for b in old_books(issue):
            cache[b['seed']].append(b)
        for seed,rows in cache.items():
            key=(stage,seed)
            w=fetch(key)
            candidates=rank(results(key)[1],model)
            for b in rows:
                score,reason,s=match_book(w,b,candidates)
                table.append(dict(issue=issue,no=b['no'],seed=seed,title=', '.join(b['people'][str(i)]['name'] for i in b['cast']),
                   pv=b['points'],score=score,why=reason,hero=s['hero'] if s else None,
                   kind=s['kind'] if s else None,proof=s and [s['root'],s['witness'],s['turn'],s['finish']],
                   flags=s and s['flags'],ids=b['events']))
            del w
            gc.collect()
    save(OUT/'validation.json',table)
    print([(a['issue'],a['no'],a['pv'],a['score'],a['kind']) for a in table])

if __name__=='__main__':
    evaluate()

