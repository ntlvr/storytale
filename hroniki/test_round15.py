"""Check the published collection against the recorded journal excerpts."""
import json
from zipfile import ZipFile
import unittest
from round15 import OUT, SEEDS, previous, edition, WEIGHTS
from review14 import prepare
from packs.fantasy.russian import form
from packs.fantasy.edition import search
from engine.packages import create
from run import digest


class Edition(unittest.TestCase):
    def test_read_only_and_opt_out(self):
        w=create('fantasy',3454,years=8).run().world
        before=digest(w)
        self.assertFalse(search(w,enabled=[])[0])
        a=search(w)[0]
        self.assertTrue(a)
        self.assertEqual(a,search(w)[0])
        self.assertEqual(before,digest(w))
        for r in search(w,enabled=['return_effect'])[0]:
            self.assertEqual(r['node'],'return_effect')

    def test_published(self):
        docs={s:json.loads((OUT/f'{s}.json').read_bytes()) for s in SEEDS}
        batches=[(s,d['stories']) for s,d in docs.items()]
        sample=edition(batches)
        self.assertEqual(sample,edition(batches))
        seen=set()
        html=(OUT/'index.html').read_text(encoding='utf8')
        for s,doc in docs.items():
            checksum,old=previous(s)
            self.assertEqual(checksum,doc['info']['sha256'])
            proof=json.loads((OUT/f'{s}-evidence.json').read_bytes())
            log=proof['facts']
            people=proof['people']
            for r in doc['stories']:
                ids=r['plot']
                self.assertFalse(any(r['anchor'] in x for x in old))
                self.assertEqual(ids+r['closing'],[c['id'] for c in r['cards']])
                self.assertEqual(sorted(set(ids+r['closing'])),ids+r['closing'])
                self.assertIn(r['hero'],r['people'])
                self.assertLessEqual(len(r['people']),4)
                self.assertLessEqual(len(r['cards']),12)
                self.assertIn(people[str(r['hero'])]['name'],r['intro'])
                self.assertEqual(r['features']['genre'],1)
                self.assertEqual(set(r['scores']),set(WEIGHTS))
                self.assertEqual(r['score'],round(sum(r['scores'].values()),3))
                for a,b,kind in r['edges']:
                    self.assertLess(a,b)
                    self.assertEqual(log[str(b)]['refs'][str(a)],kind)
                    self.assertNotIn(kind,('identity','location'))
                    self.assertFalse({a,b}.intersection(r['closing']))
                    if kind=='previous':
                        self.assertEqual(log[str(b)]['kind'],'relic_will')
                        self.assertEqual(log[str(a)]['delta']['charge'],1)
                        self.assertEqual(log[str(b)]['delta']['charge'],0)
                for c in r['cards']:
                    e=log[str(c['id'])]
                    if c['id'] in r['closing']:
                        self.assertIn(r['hero'],(e['a'],e['b']))
                    if e['kind']=='attack' and e['why']=='save':
                        self.assertIn(e['c'],[m[2] for m in c['mentions']])
                        self.assertTrue(any(log[str(n)]['kind']=='capture' and log[str(n)]['b']==e['c']
                                            for n in ids if n<c['id']))
                    for a,b,i in c['mentions']:
                        self.assertIn(c['text'][a:b],{form(people[str(i)]['name'],k) for k in 'ngadi'})
            self.assertEqual(len(sample[s]),10)
            self.assertEqual(len({r['hero'] for _,r in sample[s]}),10)
            self.assertEqual(sum(i<=7 for i,r in sample[s]),7)
            for pos,(i,r) in enumerate(sample[s],1):
                self.assertNotIn(r['motif'],seen)
                seen.add(r['motif'])
                article,_=prepare(s,pos,r,proof)
                self.assertIn(article,html)
        self.assertEqual(len(seen),30)
        self.assertEqual(html.count('class="lead"'),30)
        self.assertEqual(html.count('class="ending"'),30)
        for word in ('семёрка','случайная','"motif"','"scores"','EDITION_ID','chernila:14:'):
            self.assertNotIn(word,html)
        with ZipFile(OUT/'PV.zip') as z:
            self.assertEqual(set(z.namelist()),{'stories.txt','index.html'})
            for name in z.namelist():
                self.assertEqual(z.read(name),(OUT/name).read_bytes())

