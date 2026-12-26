"""Round 16. Keep the rendered cards, source facts and reader in agreement."""
import json
from types import SimpleNamespace
from unittest import TestCase
from zipfile import ZipFile

from engine.drama import ROLES, WEIGHTS, evidence, shelf
from engine.packages import create
from packs.fantasy.compress16 import search, CAUSES
from packs.fantasy.russian import form
from round16 import OUT, SEEDS, previous
from review14 import prepare
from run import digest


class Books(TestCase):
    def test_a_shared_person_and_a_combat_modifier_are_insufficient(self):
        log=[None]+[SimpleNamespace(id=i, a=1, refs={i-1:'cause'} if i>1 else {})
                    for i in range(1,7)]
        story=dict(cards=[(e,'fact') for e in log[1:]],goal=log[1],obstacle=log[2],
                   choice=log[3],cost=log[3],turn=log[4],ending=log[5],
                   epilogue=log[6],magic=log[1])
        def check():
            return evidence(log,story,CAUSES,modifiers={'injury'})
        self.assertIsInstance(check(),dict)
        log[6].refs={5:'previous'}
        self.assertEqual(check(),'disconnected')
        log[6].refs={5:'cause'}
        log[4].refs={3:'injury'}
        self.assertEqual(check(),'loose_opening')

    def test_detectors_are_optional_and_read_only(self):
        w=create('fantasy',3454,years=18).run().world
        before=digest(w)
        self.assertEqual(search(w,enabled=[])[0],[])
        rows,_=search(w,enabled=['consequences'])
        self.assertTrue(rows)
        self.assertEqual(rows,search(w,enabled=['consequences'])[0])
        self.assertTrue(all(r['finder']=='consequences' for r in rows))
        self.assertEqual(before,digest(w))

    def test_archive(self):
        html=(OUT/'archive.html').read_text(encoding='utf8')
        with ZipFile(OUT/'PV.zip') as z:
            self.assertEqual(set(z.namelist()),{'stories.txt','index.html'})
            for filename in z.namelist():
                target='archive.html' if filename=='index.html' else filename
                self.assertEqual(z.read(filename),(OUT/target).read_bytes())
        for word in ('"motif"','"scores"','"features"','EDITION_ID','chernila:15:','class="lead"'):
            self.assertNotIn(word,html)
        batches=[]
        excerpts={}
        for s in SEEDS:
            doc=json.loads((OUT/f'{s}.json').read_bytes())
            self.assertEqual(doc['info']['sha256'],previous(s)[0])
            rows=doc['stories']
            batches.append((s,rows))
            proof=excerpts[s]=json.loads((OUT/f'{s}-evidence.json').read_bytes())
            facts=proof['facts']
            for r in rows:
                self.assertEqual(set(r['roles']),set(ROLES))
                self.assertEqual(set(r['scores']),set(WEIGHTS))
                self.assertEqual(r['score'],round(sum(r['scores'].values()),3))
                ids=[c['id'] for c in r['cards']]
                self.assertEqual(sorted(set(ids)),ids)
                self.assertEqual(ids,r['plot'])
                self.assertEqual(r['intro'],r['cards'][0]['text'])
                self.assertEqual(r['cards'][0]['frame'],'opening')
                self.assertEqual(r['cards'][-1]['frame'],'epilogue')
                self.assertEqual([ids[-1]],r['closing'])
                self.assertLessEqual(len(ids),12)
                self.assertIn(r['hero'],r['people'])
                self.assertLessEqual(len(r['people']),4)
                self.assertTrue(all(str(n) in facts for n in r['roles'].values()))
                reachable={ids[-1]}
                for a,b,tag in sorted(r['edges'],reverse=True):
                    self.assertLess(a,b)
                    if not tag.startswith('verified/'):
                        self.assertIn(tag,CAUSES)
                        self.assertEqual(facts[str(b)]['refs'][str(a)],tag)
                    if b in reachable and tag!='injury':
                        reachable.add(a)
                self.assertTrue(reachable.intersection(ids[:2]))
                self.assertTrue((reachable-{ids[-1]}).intersection(r['roles'][k] for k in ('goal','choice','turn','cost')))
                for c in r['cards']:
                    self.assertNotIn('@',c['text'])
                    for a,b,i in c['mentions']:
                        name=proof['people'][str(i)]['name']
                        self.assertIn(c['text'][a:b],{form(name,k) for k in 'ngadi'})
        sample=shelf(batches)
        self.assertEqual(sample,shelf(batches))
        keys=set()
        motifs=set()
        offset=0
        for s,group in sample.items():
            chosen=set()
            for pos,(_,r) in enumerate(group,1):
                self.assertTrue(chosen.isdisjoint(r['plot']))
                chosen.update(r['plot'])
                key=(r['theme'],r['resolution'])
                self.assertNotIn(key,keys)
                self.assertNotIn(r['motif'],motifs)
                keys.add(key)
                motifs.add(r['motif'])
                page,_=prepare(s,pos,r,excerpts[s])
                offset=html.index(page,offset)+len(page)
        self.assertEqual(html.count('class="opening"'),len(keys))
        self.assertEqual(html.count('class="ending"'),len(keys))
        valisa=next(r for _,r in sample[3454] if r['hero_name']=='Валиса')
        log=excerpts[3454]['facts']
        self.assertEqual([log[str(i)]['kind'] for i in valisa['plot']],
                         ['natural','vow','soul_return','maim','form_still','attack','win','kill'])
        self.assertIn('дух отца',valisa['cards'][-2]['text'])
        # Round 15: the purchase, preparation and use of Rita's own remedy
        # were followed by an unrelated promotion and a natural death.
        self.assertFalse(any({37152,37153,37154}.issubset(r['plot']) for r in dict(batches)[3454]))

