"""Журнал знает исход, но человек принимает решение только по своим данным."""
import unittest

from packs.fantasy.base.courage import world
from packs.fantasy.people.reasons import link


class BeliefTests(unittest.TestCase):
    def setUp(self):
        self.w = w = world(7,1)
        self.x, self.y, self.bard, self.witness = [w.add(0, 32, False) for _ in range(4)]
        self.x.receive(100)
        self.x.traits = (5, 8, 2, 8)
        self.x.odd = ''
        self.x.values.update(justice=90, fame=30)
        self.witness.taboo = 'truth'

    def report(self, win, stolen=False):
        # Контролируем содержание услышанного, но не отклик слушателя.
        w, x, y = self.w, self.x, self.y
        fact = w.record('make', y.id, why='blade', result='blade')
        origin = w.song_origins[fact]
        self.witness = w.p[origin.b]
        self.witness.taboo = 'truth'
        speaker = self.bard if self.bard != self.witness else w.add(0, 40, False)
        credit = speaker.id if stolen else y.id
        n = w.verse('legend_stolen' if stolen else 'legend_told', speaker.id, fact,
                    x.id, credit, prev=origin.id, credit=credit, win=win,
                    distorted=stolen or not win, depth=1, bard=False, posthumous=False)
        w.store_version(x, n)
        return fact

    def test_gift_goes_to_the_person_in_the_song(self):
        x, y, bard = self.x, self.y, self.bard
        funds = (x.money, y.money, bard.money)
        fact = self.report(True, stolen=True)
        n = self.w.opinions30[x.id, fact]
        action = self.w.log[self.w.actions30[n]]
        self.assertTrue(action.delta['mistaken'])
        self.assertEqual(link(action, 'belief'), n)
        self.assertEqual((action.b, action.why), (bard.id, 'honor'))
        self.assertEqual((x.money, y.money, bard.money),
                         (funds[0]-action.delta['paid'], funds[1], funds[2]+action.delta['paid']))

    def test_no_rebuke_of_prisoner(self):
        w, x, y = self.w, self.x, self.y
        y.prisoner = self.bard.id
        fact = self.report(False)
        self.assertNotIn(w.opinions30[x.id, fact], w.actions30)

    def test_witness_requires_contact_and_repair_costs_money(self):
        w, x, y = self.w, self.x, self.y
        fact = self.report(False)
        n = w.opinions30[x.id, fact]
        action = w.actions30[n]
        self.assertEqual(w.wronged[y.id][x.id], action)
        self.witness.prisoner = self.bard.id
        w.advance(1)
        self.assertEqual(w.opinions30[x.id, fact], n)
        self.witness.prisoner = 0
        cash = x.money
        w.ask_witness30(n)
        repair = w.log[w.opinions30[x.id, fact]]
        self.assertTrue(repair.delta['corrected'])
        self.assertEqual(repair.why, 'repay')
        self.assertEqual(cash-x.money, w.d.LOAF)
        self.assertEqual(link(repair, 'action'), action)
        self.assertNotIn(x.id, w.wronged[y.id])
        self.assertTrue(w.log[n].delta['mistaken'])

    def test_stubborn_listener_can_reject_witness(self):
        w, x = self.w, self.x
        x.odd = 'fame'
        x.values.update(fame=80, justice=20)
        fact = self.report(False)
        w.advance(1)
        answer = w.log[w.opinions30[x.id, fact]]
        self.assertEqual(answer.why, 'deny')
        self.assertTrue(answer.delta['quirk_changed'])
        self.assertFalse(answer.delta['corrected'])

    def test_wrong_about_offer_until_the_road_opens(self):
        w = self.w
        beast = next(w.p[i] for i in w.dangers if w.p[i].beast == 'troll')
        x, y = [w.add(beast.home, 36, False) for _ in range(2)]
        x.traits = (4, 2, 3, 8)
        x.values.update(justice=95, fame=0)
        x.odd = ''
        attack = w.record('peril', beast.id, x.id, why='toll', amount=1)
        offer = w.record('beast_offer', y.id, beast.id, why='gift', paid=w.d.LOAF,
                         refs={attack:'threat'}, need='meal', gift='meal')
        deal = w.record('accord', y.id, beast.id, why='gift', need='meal', gift='meal',
                        refs={offer:'offer',attack:'threat'}, trade=w.profession(y))
        belief = w.opinions30[x.id, offer]
        self.assertTrue(w.log[belief].delta['mistaken'])
        self.assertEqual(w.log[w.actions30[belief]].why, 'rebuke')
        w.record('safe_road', y.id, beast.id, why='troll', refs={deal:'accord'})
        self.assertEqual(w.opinions30[x.id, offer], belief)
        proof = w.record('safe_road', x.id, beast.id, why='troll', refs={deal:'accord'})
        answer = w.log[w.opinions30[x.id, offer]]
        self.assertEqual(link(answer, 'evidence'), proof)
        self.assertTrue(answer.delta['corrected'])
