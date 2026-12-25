"""Read-only checks for the actual PV edition and a fresh journal."""
from collections import Counter
from hashlib import sha256
from html import unescape
import json
import re
from unittest import TestCase
from zipfile import ZipFile

from engine.drama import WEIGHTS
from packs.fantasy.cut20 import MAX_CARDS, MIN_CARDS
from round20 import OUT,ROOT,SEEDS,batch,manuscript,readable
from review_pv import build,library


class Round20(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.edition=json.loads((OUT/'evidence.json').read_bytes())
        cls.rows=[book['versions'][0] for book in cls.edition]
        cls.stats=json.loads((OUT/'stats.json').read_bytes())

    def test_journals(self):
        self.assertEqual(self.stats['weights'],WEIGHTS)
        self.assertEqual([s['seed'] for s in self.stats['worlds']],list(SEEDS))
        self.assertEqual(len({s['checksum'] for s in self.stats['worlds']}),len(SEEDS))
        self.assertTrue(all(s['candidates'] for s in self.stats['worlds']))

    def test_sample(self):
        self.assertEqual(len(self.rows),20)
        self.assertEqual(len({r['hero_name'] for r in self.rows}),20)
        self.assertLessEqual(max(Counter(key for r in self.rows for key in r['troubles']).values(),default=0),2)
        used=set()
        for book,r in zip(self.edition,self.rows):
            self.assertTrue(readable(dict(r,proof_data=book['evidence'])))
            self.assertIn(book['seed'],SEEDS)
            self.assertEqual(book['seed'],r['seed'])
            self.assertTrue(MIN_CARDS<=len(r['cards'])<=MAX_CARDS)
            self.assertTrue(1<=len(r['people'])<=4)
            self.assertIn(r['hero'],r['people'])
            self.assertEqual(r['plot'],sorted(set(r['plot'])))
            self.assertEqual(r['plot'],[c['id'] for c in r['cards']])
            self.assertEqual(r['plot'][-1],r['anchor'])
            self.assertEqual(len(r['cards']),len(set(c['text'] for c in r['cards'])))
            for n in r['plot']:
                self.assertNotIn((r['seed'],n),used)
                used.add((r['seed'],n))

    def test_journal_references(self):
        for book,r in zip(self.edition,self.rows):
            facts=book['evidence']['facts']
            for c in r['cards']:
                self.assertIn(c['id'],c['sources'])
                for n in c['sources']:
                    self.assertEqual(facts[str(n)]['id'],n)
                self.assertEqual(facts[str(c['id'])]['day']//360+1,c['year'])
                for a,b,who in c['mentions']:
                    self.assertIn(who,r['people'])
                    self.assertTrue(0<=a<b<=len(c['text']))
            for a,b,label in r['edges']:
                self.assertLess(a,b)
                self.assertEqual(facts[str(b)]['refs'][str(a)],label)
            self.assertTrue(set(r['roles'].values())<=set(r['plot']))
            self.assertEqual(r['actions'],[facts[str(i)]['kind'] for i in r['plot']])

    def test_review_copy(self):
        text=manuscript(self.rows)
        self.assertEqual((OUT/'stories.txt').read_text('utf8'),text)
        self.assertEqual(self.stats['manuscript'],sha256(text.encode('utf8')).hexdigest())
        html=build(20)
        for folder in (OUT,):
            self.assertEqual((folder/'index.html').read_text('utf8'),html)
        self.assertIn('chernila:20:pv:',html)
        journal=(OUT/'journal.txt').read_text('utf8')
        for info,r in zip(library(20),self.rows,strict=True):
            self.assertIn(info['html'],html)
            self.assertEqual(info['events'],r['plot'])
            lines=re.findall(r'<span class="line">(.*?)</span><time>Событие № (\d+)</time>',info['html'])
            for (line,n),c in zip(lines,r['cards'],strict=True):
                self.assertEqual(int(n),c['id'])
                self.assertEqual(unescape(re.sub('<[^>]+>','',line)),c['text'])
                self.assertIn(f"[{n}] {c['text']}",journal)
        with ZipFile(OUT/'PV.zip') as z:
            self.assertEqual(z.read('index.html'),(OUT/'index.html').read_bytes())
            self.assertEqual(z.read('stories.txt'),(OUT/'stories.txt').read_bytes())

    def test_fresh_replay(self):
        seed=self.rows[0]['seed']
        rows,stats=batch(seed)
        saved=next(x for x in self.stats['worlds'] if x['seed']==seed)
        self.assertEqual(stats,saved)
        for r in self.rows:
            if r['seed']==seed:
                self.assertTrue(any(x['plot']==r['plot'] and x['cards']==r['cards'] for x in rows))

