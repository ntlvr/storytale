"""Пограничные случаи чтения прошлого. Мир и его генератор не правим."""
from types import SimpleNamespace as NS
from unittest import TestCase

from engine.model import Event
from modules.timeline import Timeline
from packs.fantasy.search.endings.history import History


class Slices(TestCase):
    def setUp(self):
        # Условные номера местные. Состояние на конец специально неверно,
        # чтобы подмена исторического среза последним значением была видна.
        p = {i: NS(female=i == 2, parents=(), friends={}, spouse=0, alive=False,
                   traits=(0, 0, 0, 0), occupations=[(0, 7), (100, 19)])
             for i in (1, 2, 3, 4)}
        self.w = NS(p=p, log=[None])
        self.start = dict(people={1: dict(home=0, house=1), 2: dict(home=0, house=2)},
                          houses={1: (0, frozenset({1})), 2: (0, frozenset({2}))},
                          places={0: 0}, rulers={0: 1})

    def note(self, k, a, b=0, c=0, *, why='', affected=(), **d):
        n = len(self.w.log)
        e = Event(n, 0, 0, k, a, b, c, why, {}, d, list(affected))
        e.day = 1
        self.w.log.append(e)
        return n

    def test_same_day_and_source(self):
        index = Timeline([None])
        index.set('x', 'state', 1, False)
        index.set('x', 'state', 2, True)
        index.set('x', 'state', 3, True)
        self.assertEqual(index.at('x', 0), {})
        self.assertFalse(index.get('x', 'state', 1))
        self.assertEqual(index.source('x', 'state', 3), 2)
        self.assertTrue(index.at('x', 3)['state'])

    def test_new_identity_has_kin_but_no_marriage_or_office(self):
        wedding = self.note('marry', 1, 2)
        birth = self.note('born', 2, 1, 3, child=3)
        death = self.note('natural', 1, dead=1)
        succession = self.note('crown', 2, 1, realm=0)
        raised = self.note('bind_body', 2, 1, form='risen')
        released = self.note('unbound', 2, 1, freed=True)
        again = self.note('second_life', 2, 1, 4)
        h = History(self.w, self.start)
        self.assertEqual(h.relation(2, 1, wedding), 'жена')
        self.assertEqual(h.at(('person', 3), wedding), {})
        self.assertEqual(h.relation(1, 3, birth), 'отец')
        self.assertEqual(h.get(('person', 2), 'spouse', death), 0)
        self.assertEqual(h.get(('place', 0), 'ruler', birth), 1)
        self.assertEqual(h.get(('place', 0), 'ruler', succession), 2)
        self.assertFalse(h.get(('person', 1), 'alive', raised))
        self.assertEqual(h.get(('person', 1), 'bound', raised), 2)
        self.assertEqual(h.get(('person', 1), 'bound', released), 0)
        self.assertEqual(h.relation(4, 3, again), 'отец')
        self.assertEqual(h.relation(1, 3, again), '')
        self.assertEqual(h.get(('person', 4), 'spouse', again), 0)
        self.assertFalse(h.get(('person', 4), 'realms', again))
        self.assertEqual(h.end_of_day(0), 0)
        self.assertEqual(h.end_of_day(1), again)

    def test_transfer_does_not_use_direction_of_action(self):
        key = self.note('wonder43', 2, props=['cold'])
        theft = self.note('item_change', 1, 2, why='steal', carrier=key, previous=2, owner=1)
        sale = self.note('item_change', 1, 2, why='sell', carrier=key, previous=1, owner=2)
        end = self.note('item_use', 2, why='destroy', carrier=key)
        h = History(self.w, self.start)
        self.assertEqual([h.get(('item', key), 'owner', n) for n in (key, theft, sale, end)],
                         [2, 1, 2, 0])
        self.assertEqual(h.source(('item', key), 'owner', sale), sale)
        self.assertIn(key, h.get(('person', 1), 'items', theft))
        self.assertNotIn(key, h.get(('person', 2), 'items', end))

    def test_forgetting_is_personal_and_profession_can_start_at_deed(self):
        birth = self.note('born', 2, 1, 3)
        forgotten = self.note('harm_choice', 1, 3, why='forget', affected=[3, 2])
        met = self.note('recognition_choice', 1, 3, why='new')
        self.note('profession', 1, job=8, effective=met)
        h = History(self.w, self.start)
        self.assertEqual(h.relation(3, 1, forgotten), 'сын')
        self.assertEqual(h.get(('person', 1), 'forgotten', forgotten), {2, 3})
        self.assertEqual(h.get(('person', 1), 'forgotten', met), {2})
        self.assertEqual(h.get(('person', 1), 'job', birth), 7)
        self.assertEqual(h.get(('person', 1), 'job', met), 8)

    def test_roof_and_curse_and_custody_have_independent_dates(self):
        self.note('marry', 1, 2)
        loss = self.note('roof_lost', 1, affected=[1, 2], house=2)
        stone = self.note('peril', 1, 2, why='stone', prisoner=2)
        self.note('hex', 2, trouble='moon')
        freedom = self.note('dispel', 1, 2, free=2)
        self.note('cleanse', 2)
        repair = self.note('rebuilt', 1, house=2)
        h = History(self.w, self.start)
        self.assertIn(loss, h.by_person[2])
        self.assertTrue(h.get(('family', 2), 'broken', loss))
        self.assertEqual(h.get(('person', 2), 'form', stone), 'stone')
        self.assertEqual(h.get(('person', 2), 'form', freedom), 'human')
        self.assertEqual(h.get(('person', 2), 'hex', freedom), 'moon')
        self.assertTrue(h.get(('person', 2), 'displaced', freedom))
        self.assertFalse(h.get(('person', 2), 'displaced', repair))
        self.assertFalse(h.get(('person', 2), 'hex', repair))
