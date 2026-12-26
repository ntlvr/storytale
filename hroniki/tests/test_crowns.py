"""Притязания на трон и настоящая нужда при встрече с джинном."""
import unittest

from tests.bench import world


class Crowns(unittest.TestCase):
    def encounter(self, stage=38):
        w = world(7,1)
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
