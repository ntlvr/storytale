"""Связь чар с источником и судьба двух уже оплаченных вещей."""
from unittest import TestCase
from unittest.mock import patch

from packs.fantasy.courage21 import world


class AfflictionsTests(TestCase):
    def setUp(self):
        self.w = w = world(12, 1, 38)
        self.x = x = w.add(0, 35, False)
        self.y = w.add(0, 35, True)
        x.receive(100)

    def start(self, key):
        w, x = self.w, self.x
        with patch.object(w, 'curse_for', return_value=key):
            n = w.hex_person(x, w.record('cursed_land', x.id, why='cleanse'))
        w.activate_pending()
        return n

    def famine(self):
        w, x = self.w, self.x
        s = w.s[x.home]
        w.stores[s.id] = s.crop = 0
        w.settle_harvest(s, [x.id])
        return s.famine

    def test_bite_traces_to_ghoul_even_if_turnips_are_rarest(self):
        w, x = self.w, self.x
        ghoul = w.add(0, 35, True, beast='ghoul')
        w.awarded['turnips'] = -100
        source = w.record('peril', ghoul.id, x.id, why='bite')
        w._incidents_due()
        e = w.log[w.hexes[x.id]]
        self.assertEqual(e.refs[source], 'cause')
        self.assertIn(e.delta['trouble'], ('mirror', 'threshold', 'sleepwalk'))
        self.assertEqual(w.curse_for(x), 'turnips')

    def test_stone_and_sleep_consider_the_victim(self):
        w, x = self.w, self.x
        for why, key in [('stone', 'chain'), ('sleep', 'sleepwalk')]:
            event = w.log[w.record('peril', self.y.id, x.id, why=why)]
            self.assertEqual(w.curse38(x, event), key)

    def test_stone_delays_purchase_until_release(self):
        w = self.w
        basilisk = next(y for y in w.p.values() if y.beast == 'basilisk')
        x = w.add(basilisk.home, 35, False, (self.y.id,))
        x.receive(100)
        cash = x.money
        with patch.object(w, 'curse_for', return_value='wax'):
            w.petrify(basilisk, x, 0)
            w._incidents_due()
        n = w.hexes[x.id]
        w.activate_pending()
        self.assertEqual(x.money, cash)
        self.assertIn((x.id, n), w.pending_harm)
        w.release(x, w.record('free', x.id, basilisk.id, why='hunt'))
        w.activate_pending()
        self.assertEqual(x.money, cash - w.d.JOB_PAY)
        self.assertNotIn((x.id, n), w.pending_harm)

    def test_paid_chain_restrains_locally_but_does_not_cure(self):
        w, x, y = self.w, self.x, self.y
        cash, skills = x.money, x.skills[:]
        n = self.start('moon')
        self.assertEqual(cash - x.money, w.d.JOB_PAY)
        with patch.object(w, 'peers', return_value=[y]):
            w.pulse(x, n, 'moon')
            held = w.log[w.journal_tail[n]]
            self.assertEqual((held.why, held.delta['item']), ('restrained', 'chain'))
            trigger = next(i for i, t in held.refs.items() if t == 'response')
            self.assertEqual(w.log[trigger].refs[x.chain38], 'cause')
            self.assertEqual(x.beast, 'wolf')
            self.assertFalse(y.hurt)
            w.pulse(x, n, 'dawn')
            self.assertEqual((x.beast, x.skills), ('', skills))
            w.move(x, 1, n)
            w.move(y, 1, n)
            w.pulse(x, n, 'moon')
            self.assertTrue(y.hurt)

    def test_unpaid_chain_does_not_replace_a_guard(self):
        w, x, y = self.w, self.x, self.y
        x.spend(x.money)
        y.odd = 'mercy'
        n = self.start('moon')
        with patch.object(w, 'peers', return_value=[y]):
            w.pulse(x, n, 'moon')
            self.assertTrue(y.hurt)
            self.assertIn(x.id, w.wolf_watch)
            w.pulse(x, n, 'dawn')
            w.pulse(x, n, 'moon')
            held = w.log[w.journal_tail[n]]
            self.assertEqual((held.why, held.b), ('restrained', y.id))

    def test_turnips_feed_once_per_shortage_even_after_cure(self):
        w, x = self.w, self.x
        cash = x.money
        n = self.start('turnips')
        self.assertEqual((x.turnips, x.money), (cash, 0))
        del w.hexes[x.id]
        for used in (1, 2):
            shortage = self.famine()
            w.hunger_check(shortage)
            self.assertEqual((x.food, x.turnips, x.money), (0, cash - used, 0))
            meal = w.log[w.journal_tail[n]]
            self.assertEqual((meal.why, meal.refs[shortage]), ('feed', 'hunger'))
            trigger = next(i for i, t in meal.refs.items() if t == 'response')
            self.assertEqual(w.log[trigger].refs[x.turnip_source38], 'cause')
        x.turnips = 0
        shortage = self.famine()
        self.assertEqual(x.food, shortage)

    def test_new_turnips_feed_already_hungry_person(self):
        x = self.x
        cash = x.money
        self.famine()
        self.start('turnips')
        self.assertEqual((x.food, x.turnips, x.money), (0, cash - 1, 0))

    def test_37_unchanged(self):
        self.w = w = world(12, 1, 37)
        self.x = x = w.add(0, 35, False)
        x.receive(100)
        self.start('turnips')
        shortage = self.famine()
        self.assertEqual(x.food, shortage)
