"""Проверки мира 32. Свидетели и стороны сделки должны быть на месте."""
import unittest

from tests.bench import world


class CoherenceTests(unittest.TestCase):
    def setUp(self):
        self.w = world(7,1)
        self.w.choose_loss = lambda x, origin: 'sight'

    def test_creatures_do_not_inherit_an_occupation_or_a_human_dream(self):
        w = self.w
        for x in w.p.values():
            if x.beast:
                self.assertIsNone(x.job)
                self.assertFalse(x.dream)
                self.assertFalse(w.profession(x))
        # При обращении в зверя уже прожитая человеческая жизнь сохраняется.
        x = w.add(0, 32, False)
        history = x.job, x.dream, w.profession(x)
        x.beast = 'wolf'
        self.assertEqual((x.job, x.dream, w.profession(x)), history)
        self.assertIsNotNone(x.job)
        self.assertTrue(x.dream)

    def test_blind_listener_can_hear_but_not_be_the_original_witness(self):
        w = self.w
        maker, blind = w.add(0, 32, False), w.add(0, 32, False)
        for i in w.targets(0):
            if i not in (maker.id, blind.id):
                w.p[i].prisoner = maker.id
        source = w.record('wound', blind.id, why='fight', injured=blind.id)
        w.maim(blind, source)
        first = w.record('make', maker.id, why='blade', result='blade')
        self.assertNotIn(first, w.song_origins)
        witness = w.add(0, 32, False)
        second = w.record('make', maker.id, why='blade', result='blade')
        self.assertEqual(w.song_origins[second].b, witness.id)
        w.advance(1)
        w.spread_song(witness, blind, second)
        self.assertIn(second, w.songs[blind.id])

    def test_dead_devil_loses_claims_and_cannot_reopen_gates(self):
        w=self.w
        x=w.devil
        h=w.add(x.home,36,True)
        h.receive(300)
        g=w.record('gate_open',h.id,why='seal')
        w.portals[x.home]=g
        w.demon_horde[x.home]=1
        w.souls[h.id]=w.record('soul_taken',x.id,h.id,why='souls',refs={g:'origin'})
        n=w.record('kill',h.id,x.id,why='hunt',dead=x.id)
        w.die(x,n,h)
        self.assertFalse(w.souls or w.portals or w.demon_horde)
        self.assertIn(n,w.log[w.saved_souls[h.id]].refs)
        for _ in range(10):
            w.record('vault_open',h.id,why='vault',artifact='test')
        w._observe_epics()
        w._epic_year()
        self.assertFalse(w.portals or w.hits['hell_tithe'] or w.hits['fiend'])
