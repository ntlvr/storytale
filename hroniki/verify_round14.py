"""Offline validation of the standard artifacts from python round14.py --control."""
from collections import Counter
from pathlib import Path
import json

from engine.story_search import blind, WEIGHTS
from packs.fantasy.incidents import NODES, LINKS
from round14 import SEEDS, OUT, ROOT, write
from packs.fantasy.russian import form
from zipfile import ZipFile
import re


def read(p):
    return json.loads(p.read_text(encoding='utf8'))


def check():
    stats=read(OUT/'stats.json')
    assert [i['seed'] for i in stats]==[*SEEDS,1]
    lines=[]
    demo=[]
    lengths=Counter()
    links=0
    for stat in stats:
        seed=stat['seed']
        rows=read(OUT/f'{seed}.json')['stories']
        evidence=read(OUT/f'{seed}-evidence.json')
        facts=evidence['facts']
        assert len(rows)==stat['eligible']==sum(stat['counts'].values())
        assert stat['admitted']==sum(stat['admitted_counts'].values())
        assert all(stat['counts'][k]==sum(r['node']==k for r in rows) for k in NODES)
        assert [r['score'] for r in rows]==sorted([r['score'] for r in rows],reverse=True)
        for row in rows:
            ids=[c['id'] for c in row['cards']]
            assert 3<=len(ids)<=12 and ids==sorted(set(ids))
            assert row['anchor'] in ids and set(row['scores'])==set(WEIGHTS)
            assert len(row['people'])<=4
            assert not any('@' in c['text'] for c in row['cards'])
            for a,b,edge in row['edges']:
                assert 0<a<b and facts[str(b)]['refs'][str(a)]==edge and edge in LINKS
            seen={ids[0]}
            while True:
                linked={n for a,b,_ in row['edges'] if a in seen or b in seen for n in (a,b)}
                if linked<=seen:
                    break
                seen.update(linked)
            assert set(ids)<=seen
            if 'continuation' in row:
                continuation=row['continuation']
                assert continuation['via'] in ids and continuation['anchor'] in ids
        if seed!=1:
            order=blind(rows,seed)
            assert len(set(order))==10 and set(range(7))<=set(order)
            for n,idx in enumerate(order,1):
                lines.extend([f'Зерно {seed} · История {n}',''])
                lengths[len(rows[idx]['cards'])]+=1
                names={i:evidence['people'][str(i)]['name'] for i in rows[idx]['people']}
                forms={i:{form(name,case) for case in 'nagdi'} for i,name in names.items()}
                for c in rows[idx]['cards']:
                    text=c['text']
                    for a,b,pid in reversed(c['mentions']):
                        assert text[a:b] in forms[pid]
                        text=text[:a]+text[b:]
                        links+=1
                    assert not any(words.intersection(re.findall(r'\w+',text)) for words in forms.values())
                lines.extend(f"{i}. {c['text']}" for i,c in enumerate(rows[idx]['cards'],1))
                lines.append('')
        else:
            old=read(ROOT/'checks13/seed1_durations/300.json')['info']
            assert stat['sha256']==old['sha256']
            # Control IDs are assertions on the full output, never search inputs.
            assert facts['386645']['refs']['383887']=='motive'
            assert facts['383887']['kind']=='turn'
            assert facts['292701']['refs']['290092']=='bond'
            assert facts['290029']['delta']['fee']==494 and facts['290092']['delta']['paid']==60
            checked=set()
            for label,wanted in [('Марта и Гарид',{376415,381197,383887,386645,386652,408730,409374,411519,411520,411521}),
                                 ('Олаф',{290028,290029,290030,290092}),
                                 ('Сирона и Ронина',{290092,292701,292703})]:
                rank,row=next((i,r) for i,r in enumerate(rows,1) if wanted<={c['id'] for c in r['cards']})
                print(label,'#',rank)
                if rank in checked:
                    continue
                checked.add(rank)
                demo.extend([f"Зерно 1 · 300 лет · место {rank} · {NODES[row['node']]}",''])
                for i,c in enumerate(row['cards'],1):
                    demo.append(f"{i}. {c['text']}  [{c['year']} г., факт {c['id']}]")
                demo.append('')
    assert (OUT/'stories.txt').read_text(encoding='utf8').strip()=='\n'.join(lines).strip()
    html=(OUT/'index.html').read_text(encoding='utf8')
    assert html.count('<article>')==30 and not any(k in html for k in ('семёрка','случайная','балла','score','rank'))
    assert links==html.count('href="#p')
    with ZipFile(OUT/'PV.zip') as archive:
        assert archive.read('index.html')==(OUT/'index.html').read_bytes()
    print('Links',links,'Lengths',lengths)
    write(OUT/'control.txt','\n'.join(demo))
    print('Round 14 OK')


if __name__=='__main__':
    check()
