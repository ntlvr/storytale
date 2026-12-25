"""Verify publication, causality, thresholds and isolation of the previous release."""
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest import TestCase

from engine.drama import WEIGHTS
from packs.fantasy.compress16 import search
from packs.fantasy.courage21 import world
from packs.fantasy.binding21 import audit_binding
from review_pv import build
from round21 import SEEDS, fresh, report, analyze
from run import digest

ROOT=Path(__file__).parent


class CourageTests(TestCase):
    def test_decisions(self):
        w=world(114,years=5).run()
        risks={e.id:e for e in w.log[1:] if e.kind=='risk'}
        replies=Counter(i for e in w.log[1:] if e.kind=='rethink' for i,t in e.refs.items() if t=='risk')
        self.assertTrue(risks and replies)
        for i,e in risks.items():
            d=e.delta
            self.assertTrue(0<=d['expected']<=1 and d['fear'])
            if not d['accept']:
                self.assertEqual(replies[i],1)
            elif d['afraid']:
                self.assertIn(d['cause'],('family','love','revenge','rescue','despair','orders','duty'))
        for e in w.log[1:]:
            if e.kind=='attack' and e.why!='ambush':
                risk=next(risks[i] for i,t in e.refs.items() if t=='risk')
                self.assertTrue(risk.delta['accept'])
                self.assertEqual((e.a,e.b),(risk.a,risk.b))
        audit_binding(w)
        before=digest(w)
        w.checksum=before
        analyze(w)
        self.assertEqual(before,digest(w))
        self.assertEqual(before,digest(world(114,years=5).run()))
        with self.assertRaisesRegex(ValueError,'compress16'):
            search(w)

    def test_editions(self):
        reference=json.loads((ROOT/'checks20/stats.json').read_bytes())['worlds']
        baseline={s['seed']:s['checksum'] for s in reference}
        for stage in (21,22):
            out=ROOT/f'checks{stage}'
            stats=json.loads((out/'stats.json').read_bytes())
            self.assertEqual({r['seed']:r['checksum'] for r in stats['previous'] if r['stage']==19},baseline)
            self.assertEqual(stats['weights'],json.loads(json.dumps(WEIGHTS)))
            self.assertEqual([r['seed'] for r in stats['worlds']],list(SEEDS))
            self.assertEqual([r['seed'] for r in stats['draw']],list(fresh(stage)))
            self.assertEqual(stats['manuscript'],sha256((out/'stories.txt').read_text('utf8').encode()).hexdigest())
            self.assertEqual(build(stage),(out/'index.html').read_text('utf8'))
            self.assertIn(f'chernila:{stage}:pv:',build(stage))
            self.assertEqual(report(stats['previous']+stats['worlds']),(out/'balance.md').read_text('utf8'))
            self.assertGreaterEqual(sum(s['long'] for s in stats['worlds']),
                                    sum(s['long'] for s in stats['previous'] if s['stage']==19))
            titles=json.loads((out/'evidence.json').read_bytes())
            self.assertEqual(len(titles),20)
            endings=set()
            per_world=Counter()
            events=set()
            people=set()
            for book in titles:
                seed=book['seed']
                self.assertIn(seed,fresh(stage))
                row=book['versions'][0]
                per_world[seed]+=1
                self.assertLessEqual(per_world[seed],2)
                ending=tuple(row['actions'][-4:])
                self.assertNotIn(ending,endings)
                endings.add(ending)
                self.assertTrue(8<=len(row['cards'])<=12)
                self.assertEqual(row['plot'],sorted(set(row['plot'])))
                self.assertLessEqual(len(row['people']),4)
                self.assertTrue(people.isdisjoint((seed,i) for i in row['people']))
                self.assertTrue(events.isdisjoint((seed,i) for i in row['proof']))
                people.update((seed,i) for i in row['people'])
                events.update((seed,i) for i in row['proof'])
                for c in row['cards']:
                    self.assertIn(c['id'],c['sources'])
                    e=book['evidence']['facts'][str(c['id'])]
                    if e['kind']=='news' and e['why']=='rumor' and e['delta'].get('true') and e['delta']['true']!=e['delta'].get('belief'):
                        self.assertIn('ложный слух',c['text'])
                    for i in c['sources']:
                        self.assertEqual(book['evidence']['facts'][str(i)]['id'],i)
        self.assertEqual(build(21),(ROOT/'checks16/index.html').read_text('utf8'))

