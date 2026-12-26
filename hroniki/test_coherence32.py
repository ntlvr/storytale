"""Проверки мира 32. Свидетели и стороны сделки должны быть на месте."""
import unittest

from packs.fantasy.courage21 import world


class CoherenceTests(unittest.TestCase):
    def setUp(self):
        self.w = world(7, 1, 32)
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

    def test_healer_passes_over_a_remote_patient(self):
        w = self.w
        genie = next(w.p[i] for i in w.wild if w.p[i].beast == 'spirit')
        w.wild = [genie.id]
        genie.wake = 0
        remote = w.add(w.s[genie.home].links[0], 30, False)
        nearby = w.add(genie.home, 30, False)
        for x in remote, nearby:
            x.receive(100)
            x.values['wealth'] = 0
            source = w.record('wound', x.id, why='fight', injured=x.id)
            w.maim(x, source)
        before = remote.money
        w.wilderness([remote, nearby])
        self.assertIn('sight', w.scars[remote.id])
        self.assertEqual(remote.money, before)
        self.assertNotIn('sight', w.scars[nearby.id])
        healing = next(e for e in w.log[1:] if e.kind == 'restore')
        self.assertEqual((healing.a, healing.b), (nearby.id, genie.id))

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

    def test_same_bids_with_repeated_guards_and_different_rewards(self):
        from packs.fantasy.arts import Offer,Need
        from packs.fantasy.bids28 import market
        from unittest.mock import patch
        w=self.w
        choices=[Offer(i,j,'grave',dict(force=i%5),cost=10)
                 for i in range(15,60) for j in (2,3)]
        choices.append(Offer(4,4,'hand',dict(force=4),wage=12))
        needs=[Need(job,55+i,target=i,reward=reward) for job in ('guard','mine','guard')
               for i,reward in [(2,12),(4,0),(7,12),(8,0)]]
        with patch.object(w,'stage',31):
            all_bids=market(w,needs,choices,{})
        self.assertEqual(market(w,needs,choices,{}),all_bids)
