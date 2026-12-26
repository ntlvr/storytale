"""Притязания на трон и настоящая нужда при встрече с джинном."""
import unittest

from packs.fantasy.courage21 import world


class Crowns(unittest.TestCase):
    def encounter(self, stage=38):
        w = world(7, 1, stage)
        genie = next(w.p[i] for i in w.wild if w.p[i].beast == 'spirit')
        w.wild = [genie.id]
        genie.wake = 0
        x = w.add(genie.home, 36, False)
        x.taboo = 'heir'
        x.simple = False
        x.spend(x.money)
        x.receive(30)
        w.claim_birthright(x)
        self.assertIn(x.id, w.pretenders)
        return w, x, genie

    def test_claim_does_not_authorize_a_purchase(self):
        w, x, genie = self.encounter()
        coins = x.money, genie.money
        w.wilderness([x])
        self.assertIsNone(w.literal_wish(x, genie))
        self.assertEqual((x.money, genie.money), coins)
        self.assertNotIn(x.id, w.tin)
        self.assertTrue(any(g.key == 'revolt' for g in x.goals))
        self.assertFalse(any(e.kind in ('wish_crown', 'tin_crown') for e in w.log[1:]))

    def test_ruler_and_claimant_keep_their_money(self):
        w, x, genie = self.encounter()
        king = w.p[w.g[x.clan].ruler]
        for person in (king, x):
            person.receive(3*w.d.JOB_PAY)
            coins = person.money
            w.fool_purchase(person)
            self.assertEqual(person.money, coins)
        w.life_month()
        self.assertFalse(any(e.kind == 'turnip' for e in w.log[1:]))

    def test_claimant_can_choose_to_pay_for_healing(self):
        w, x, genie = self.encounter()
        x.values['wealth'] = 0
        wound = w.record('wound', x.id, why='fight', injured=x.id)
        w.maim(x, wound, 'sight')
        total = x.money + genie.money
        w.wilderness([x])
        self.assertNotIn('sight', w.scars[x.id])
        self.assertEqual((x.money, genie.money), (0, total))
        self.assertTrue(any(e.kind == 'restore' and e.a == x.id and e.b == genie.id
                            for e in w.log[1:]))

    def test_claimant_can_free_a_relative_or_keep_savings(self):
        for loyalty, greed, accepted in ((9, 1, True), (1, 9, False)):
            with self.subTest(accepted=accepted):
                w, x, genie = self.encounter()
                x.traits = (5, loyalty, greed, 5)
                guard = w.add(x.home, 45, True)
                child = w.add(x.home, 18, True, (x.id,))
                n = w.record('capture', guard.id, child.id, why='raid', prisoner=child.id)
                w.captive(guard, child, n)
                price, coins = x.money, genie.money
                w.wilderness([x])
                deal = next(e for e in w.log[1:] if e.kind == 'bargain' and e.a == x.id)
                self.assertEqual((deal.b, deal.c, deal.delta['accepted']), (genie.id, child.id, accepted))
                self.assertEqual(deal.refs[n], 'cell')
                self.assertEqual(bool(child.prisoner), not accepted)
                self.assertEqual((x.money, genie.money), (0, coins+price) if accepted else (price, coins))

    def test_old_world_still_replays_literal_wish(self):
        w, x, genie = self.encounter(37)
        w.literal_wish(x, genie)
        self.assertIn(x.id, w.tin)
        x.receive(3*w.d.JOB_PAY)
        w.fool_purchase(x)
        self.assertEqual(w.log[-1].kind, 'turnip')
