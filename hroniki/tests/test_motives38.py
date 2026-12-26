"""Причины операции и условия сделки до принятия решения."""
import unittest

from engine.model import Goal, Life
from packs.fantasy.base.courage import world
from tests import test_grafts35


class MotivesTests(unittest.TestCase):
    harvest = test_grafts35.Operations.harvest
    give_job = test_grafts35.Operations.give_job

    def setUp(self):
        self.w = world(12,1)

    def test_heart_is_not_a_reason_to_risk_death(self):
        self.harvest('hoard')
        w, x = self.w, self.x
        self.assertFalse(w._graft(self.o, self.h))
        self.assertFalse(w.consents)
        foe = next(y for y in w.p.values() if y.beast == 'troll')
        vow = w.record('vow', x.id, foe.id, why='hunt')
        arc = w.current[x.id] = Life(x.id, 'hunt', self.o.origin, vow, 95, failures=1)
        self.assertTrue(w.patient35(x, self.o))
        self.assertTrue(w.consent(x, self.o, self.h, arc))
        choice = w.log[w.consents[x.id, self.o.id, self.h.id]]
        self.assertIn(vow, choice.refs)
        self.assertEqual(choice.delta['reason'], vow)
        self.assertEqual(choice.delta['foe'], foe.id)
        self.assertEqual(choice.delta['effect'], 'драконью силу')
        arc.end = w.record('natural', foe.id, why='age', dead=foe.id)
        self.assertFalse(w._graft(self.o, self.h))
        self.assertFalse(self.o.used)

    def test_eye_requires_a_target_it_can_hurt(self):
        self.harvest('basilisk')
        w, x = self.w, self.x
        foe = next(y for y in w.p.values() if y.beast == 'troll')
        foe.skills[:] = [100] * len(foe.skills)
        cause = w.record('peril', foe.id, x.id, why='toll')
        g = Goal(x.id, 'hunt', foe.id, 0, cause, x.level, 90)
        x.goals.append(g)
        self.assertTrue(w.patient35(x, self.o))
        self.assertTrue(w.consent(x, self.o, self.h, None))
        choice = w.log[w.consents[x.id, self.o.id, self.h.id]]
        self.assertEqual(choice.refs[cause], 'purpose')
        self.assertEqual(choice.delta['foe'], foe.id)
        foe.equipment['armor'] = cause
        self.assertFalse(w.patient35(x, self.o))
        foe.equipment['armor'] = 0
        g.cancelled = True
        self.assertFalse(w.patient35(x, self.o))

    def test_prevention_does_not_require_an_enemy(self):
        self.harvest('spider')
        self.assertTrue(self.w.patient35(self.x, self.o))

    def test_payment_when_the_child_lives_or_turns(self):
        for turned in (False, True):
            with self.subTest(turned=turned):
                w = world(7,1)
                x = w.add(0, 51, False)
                y = w.add(0, 27, True, (x.id,))
                offer = w.offer_price(x, x.id, 0, 'youth', {}, 'child_years', w.day+360)
                if turned:
                    y.beast = 'basilisk'
                    change = w.record('organ_graft', y.id, why='power', outcome='full')
                    w.turned35[y.id] = change
                due = w.record('pact_due', x.id, w.devil.id, why='youth', refs={offer:'cause'})
                n = w.maim(x, due, 'child_years')
                w.log[n].delta['person'] = y.id
                w.activate_pending()
                loss = w.log[n]
                self.assertEqual(loss.delta['debtor'], x.id)
                if turned:
                    self.assertEqual(loss.delta['fallback_reason'], 'beast')
                    self.assertEqual(loss.refs[change], 'change_of_child')
                    self.assertEqual(loss.delta['aged'], x.id)
                else:
                    self.assertNotIn('fallback_reason', loss.delta)
                    self.assertEqual(loss.delta['aged'], y.id)
                    self.assertEqual(w.age_years(y), 37)

    def test_named_child_is_not_the_debtor(self):
        w = self.w
        x = w.add(0, 51, True)
        y = w.add(0, 27, False, (x.id,))
        z = w.add(0, 21, True, (x.id,))
        offer = w.offer_price(x, x.id, 0, 'youth', {}, 'child_years', w.day+360)
        terms = w.log[offer].delta
        self.assertEqual((terms['person'], terms['debtor'], terms['fallback']), (y.id, x.id, x.id))
        self.assertEqual(terms['fallback_if'], ('dead', 'beast'))
        self.assertEqual(terms['years'], 10)
        death = w.record('natural', y.id, why='age', dead=y.id)
        w.die(y, death)
        due = w.record('pact_due', x.id, w.devil.id, why='youth', refs={offer:'cause'})
        n = w.maim(x, due, 'child_years')
        w.log[n].delta['person'] = y.id
        w.activate_pending()
        loss = w.log[n]
        self.assertEqual(loss.delta['aged'], x.id)
        self.assertEqual(loss.delta['fallback_reason'], 'dead')
        self.assertEqual(loss.refs[death], 'death_of_child')
        self.assertEqual((w.age_years(x), w.age_years(z)), (61, 21))
