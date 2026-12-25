"""Structural regressions for aggregate armies and the prerelease reader."""
import unittest,json
from pathlib import Path
from packs.fantasy.courage21 import world
from packs.fantasy.audit23 import replay
from packs.fantasy.shadow23 import degree
from packs.fantasy.preview23 import books,render
from run import digest

class Armies(unittest.TestCase):
    def test_growth_is_not_a_calendar(self):
        w=world(77,1,23)
        w.day=360*95
        w.alert=0
        w.challenge([])
        self.assertEqual(w.waves,[])
        x=world(77,1,23)
        for z in (w,x):
            z.flows.update(plague=200,fallen=200,famine=200)
            z.pressure()
        self.assertGreater(w.alert,0)
        self.assertEqual(x.alert,w.alert)

    def test_balance_and_replay(self):
        w=world(863,12,23).run()
        self.assertEqual(len(w.rolls),13)
        self.assertTrue(w.armies)
        self.assertEqual(digest(w),digest(world(863,12,23).run()))
        replay(w)
        w.provinces[0].people+=1
        with self.assertRaises(AssertionError):
            replay(w)

    def test_no_mustering_from_empty_land(self):
        w=world(42,1,23)
        for p in w.provinces.values():
            p.people=0
        self.assertIsNone(w.muster(w.g[0],1))

    def test_promotions_require_vacancy(self):
        w=world(10,1,23)
        w.emerged=0
        empty=[s for s in w.s if not any(w.eligible_officer(w.p[i],'captain') for i in w.s[s].people)]
        for loc in empty:
            before=w.provinces[loc].people
            x=w.officer(loc,'captain',w.g[w.s[loc].group].ruler,w.provinces[loc].last,True)
            if x:
                self.assertEqual(w.provinces[loc].people,before-1)
                self.assertFalse(w.eligible_officer(x,'captain'))
        self.assertEqual(w.emerged,min(5,len(empty)))
        w.reconcile()

    def test_degree(self):
        self.assertEqual([degree(p) for p in (.39,.4,.65,.90)],['upset','narrow','clear','rout'])

    def test_reading(self):
        root=Path(__file__).parent/'checks23'
        evidence=json.loads((root/'evidence.json').read_bytes())
        rows=[json.loads((root/'worlds'/f'23-{r["seed"]}.json').read_bytes()) for r in evidence]
        self.assertEqual(len(rows),5)
        for s,r in zip(books(rows),evidence):
            self.assertTrue(8<=len(s['cards'])<=12)
            self.assertLessEqual(len(s['cast']),4)
            self.assertEqual(s['events'],sorted(set(s['events'])))
            for c in s['cards']:
                self.assertNotIn('@',render(s,c))
                self.assertTrue(set([c['n'],*c['also']])<={e['n'] for e in r['facts']})

