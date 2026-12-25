"""Round 14 invariants. Long control checks live in verify_round14.py."""
from types import SimpleNamespace
from unittest import TestCase
from engine.packages import create
from engine.story_search import blind, Index, Search, WEIGHTS
from packs.fantasy.incidents import NODES, Journal, search
from run import digest


class StoryTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w=create('fantasy',3454,years=15).run().world

    def test_world_and_search_are_repeatable(self):
        w=self.w
        sha=digest(w)
        rows,meta=search(w)
        self.assertGreaterEqual(meta['eligible'],10)
        self.assertEqual(rows,search(w)[0])
        self.assertEqual(digest(w),sha)
        self.assertEqual(sum(meta['counts'].values()),len(rows))
        self.assertEqual(sum(meta['admitted_counts'].values()),meta['admitted'])
        for r in rows:
            self.assertEqual(set(r['scores']), set(WEIGHTS))
            self.assertEqual(len(r['pattern']),len(r['cards']))
            self.assertLessEqual(len(r['people']),4)
            self.assertTrue(3<=len(r['cards'])<=12)
            ids=[c['id'] for c in r['cards']]
            self.assertEqual(ids,sorted(set(ids)))
            self.assertIn(r['anchor'],ids)
            for a,b,tag in r['edges']:
                self.assertLess(a,b)
                self.assertEqual(w.log[b].refs[a],tag)
                self.assertNotEqual(tag,'identity')

    def test_independent_nodes(self):
        self.assertEqual(search(self.w,[])[0],[])
        with self.assertRaises(ValueError):
            search(self.w,['not_a_node'])
        for key in NODES:
            rows,_=search(self.w,[key])
            self.assertTrue(rows,key)
            for r in rows:
                self.assertEqual(r['node'],key)
                self.assertEqual(r.get('continuation',{}).get('node',key),key)

    def test_kin_at_time_of_event(self):
        j=Journal(self.w)
        wedding=next(e for e in j.kind['marry'] if e.id>1)
        self.assertFalse(j.kin(wedding.a,wedding.b,j.log[wedding.id-1]))
        self.assertTrue(j.kin(wedding.a,wedding.b,wedding))

    def test_identity_does_not_admit_an_event(self):
        events=[None]+[SimpleNamespace(id=i, a=1, b=2, day=i, kind='same',refs=refs)
                       for i,refs in enumerate([{}, {1:'cause'}, {2:'identity'}],1)]
        f=Search(Index(events,{'cause'}),['error'])
        f.submit('error',events[2],{1:'A',2:'B',3:'C'},opening=events[1],
                 ending=events[3],features={k:1 for k in WEIGHTS})
        self.assertEqual(f.rank({k:100000 for k in WEIGHTS}),[])
        self.assertEqual(f.rejected['error','disconnected'],1)

    def test_blind_sample(self):
        for seed in (3454,31415,67):
            order=blind(range(31),seed)
            self.assertEqual(order,blind(range(31),seed))
            self.assertEqual(len(set(order)),10)
            self.assertTrue(set(range(7))<=set(order))
            self.assertTrue(all(i<31 for i in order))
        with self.assertRaises(ValueError):
            blind(range(9),1)
