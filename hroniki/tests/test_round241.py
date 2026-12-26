import json
import unittest
from collections import Counter
from types import SimpleNamespace
from packs.fantasy.search.arcs241 import choice,scene,select,ranked,profile
from rounds.round241 import OUT,read


class Round241(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases=read(OUT/'scenes.json')
        cls.published=read(OUT/'evidence.json')
        cls.stats=read(OUT/'stats.json')

    def test_unique_scene_and_funnel(self):
        self.assertEqual(len(self.cases),len({(s['seed'],*scene(s)) for s in self.cases}))
        self.assertEqual(sum(s['variants'] for s in self.cases),sum(t['variants'] for t in self.stats['ledger']))
        self.assertEqual(sum(self.stats['losses'].values()),sum(s['step']<3 for s in self.cases))
        self.assertTrue(all(s['step']==max(b['step'] for b in s['branches']) for s in self.cases))

    def test_no_text_reroll(self):
        chosen=select(list(reversed(self.cases)))
        self.assertEqual([ranked(s) for s in chosen],[ranked(s) for s in self.published])
        self.assertEqual(len(chosen),10)
        self.assertEqual(len(set(s['seed'] for s in chosen)),len(chosen))
        self.assertEqual(len(set(map(profile,chosen))),len(chosen))
        for key,limit in [('family',3),('line',2)]:
            self.assertLessEqual(max(Counter(s[key] for s in chosen).values()),limit)
        for s in self.published:
            self.assertEqual(round(sum(s['weight'].values()),3),s['score'])
            self.assertIn(len(s['preview']['lines']),range(3,6))
            self.assertTrue({s['root'],s['finish'],s['arc']['actor'],s['witness']}<=set(s['preview']['used']))

    def test_evidence(self):
        for s in self.cases:
            if s['step']!=3:continue
            arc=s['arc']
            for name in ('actor','terminal','irreversible','power'):
                self.assertIn(arc[name],arc['evidence'])
            self.assertTrue(arc['permanent_change'])
            self.assertLessEqual(arc['actor'],s['finish'])
        self.assertFalse(read(OUT/'gaps.json')['remaining'])

    def test_involuntary_is_not_a_decision(self):
        for event in ('forced_service','harm_choice','form_still','form_take','bind_freed'):
            actor=object()
            self.assertFalse(choice(SimpleNamespace(kind=event,a=actor),actor,[]))

    def test_blind_page(self):
        page=(OUT/'index.html').read_text('utf8')
        stories,_=json.JSONDecoder().raw_decode(page.split('const stories=',1)[1])
        self.assertEqual(stories,[dict(key=s['key'],text=' '.join(s['preview']['lines'])) for s in self.published])

    def test_controls_do_not_enter_draw(self):
        controls={(c['stage'],c['seed']) for c in self.stats['controls']}
        self.assertFalse(controls & {(c['stage'],c['seed']) for c in self.stats['ledger']})

