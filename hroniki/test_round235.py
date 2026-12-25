"""Regression tests for the mixed shelf and reader-specific feedback."""
import unittest,json,re,tempfile
from pathlib import Path
from collections import Counter
from round235 import OUT,PRIOR,read,save,memory,WORLDS,next_shelf
from publish235 import tally
from packs.fantasy.shelf235 import choose,features,topics,Memory
from packs.fantasy.read235 import AFTERLIFE

class Variety(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs=read(OUT/'selection.json')
        cls.items=[s for p in cls.pairs for s in p]
        cls.key=read(OUT/'key.json')

    def test_mixed_shelf(self):
        prev=set()
        for a,b in self.pairs:
            self.assertEqual(a['seed'],b['seed'])
            self.assertEqual([a['side'],b['side']],[0,1])
            self.assertFalse(topics(a)&topics(b))
            cues=topics(a)|topics(b)|set(features(a))|set(features(b))
            self.assertFalse(cues&prev)
            prev=cues
        self.assertEqual(len({s['topic'] for s in self.items}),len(self.items))
        self.assertEqual(len({features(s)[2] for s in self.items}),len(self.items))
        self.assertEqual(len({s['lead'] for s in self.items}),len(self.items))

    def test_history(self):
        past=Memory(memory())
        now=Memory(read(OUT/'history.json'))
        for s in self.items:
            self.assertIsNotNone(past.score(s))
            self.assertIsNone(now.score(s))
            self.assertIsNone(now.score(dict(s,seed=-1)))
        a,b=self.pairs[0]
        self.assertFalse(choose({a['seed']:([a],[b])},read(OUT/'history.json')))
        self.assertFalse(choose({a['seed']:([a],[dict(a,hero=-1,root=-2,finish=-3)])},[]))

    def test_reader_memory(self):
        a,b=self.pairs[0]
        groups={a['seed']:([a],[b])}
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            save(folder/'history.json',[])
            self.assertEqual(len(next_shelf(groups,folder)),1)
            recent=dict(read(OUT/'history.json')[-len(self.items)],familiar=True)
            recent.update(seed=-1)
            save(folder/'reader-history.json',[recent]+memory())
            self.assertFalse(next_shelf(groups,folder))

    def test_evidence(self):
        checks={s['seed']:s['checksum'] for s in read(PRIOR/'selection.json')}
        self.assertEqual(set(WORLDS),set(map(int,read(OUT/'stats.json')['considered'])))
        for d in read(OUT/'evidence.json'):
            self.assertEqual(checks[d['seed']],d['checksum'])
            for name in ('left','right'):
                s=d[name]
                log={e['id']:e for e in s['facts']}
                self.assertTrue(set(s['used'])<=set(log))
                self.assertIn(s['finish'],s['used'])
                self.assertIn(s['root'],s['used'])
                self.assertEqual(s['text'].count('.'),2)
                self.assertFalse({e['kind'] for e in log.values()}&AFTERLIFE)
                self.assertNotRegex(s['text'].lower(),'из могилы|воскреш|некромант|оживил|мёртв')

    def test_blind(self):
        html=(OUT/'index.html').read_text('utf8')
        deck=json.loads(re.search(r'id="data">(.*?)</script>',html).group(1))
        self.assertEqual(len(deck),len(self.pairs))
        for d in deck:self.assertEqual(set(d),{'key','mode','left','right'})
        sides=Counter(x['experiment'] for x in self.key['pairs'])
        self.assertLessEqual(abs(sides['left']-sides['right']),1)
        votes=dict(round='23.3-variety',version=self.key['version'],
                   pairs=[dict(key=x['key'],vote=x['experiment'],leftSeen=True) for x in self.key['pairs']])
        result,hist=tally(votes)
        self.assertEqual(result['новый'],len(deck))
        self.assertEqual(sum(bool(s.get('familiar')) for s in hist),len(deck))
        self.assertRaises(ValueError,tally,dict(votes,round='23.3-tournament'))

