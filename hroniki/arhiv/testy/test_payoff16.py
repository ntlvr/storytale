"""Regression checks for battle consequences, on a short unchanged fantasy run."""
from copy import copy
from unittest import TestCase

from engine.packages import create
from packs.fantasy.incidents import Journal
from packs.fantasy.payoff16 import detect


class PayoffTests(TestCase):
    @classmethod
    def setUpClass(cls):
        world = create('fantasy', 3454, years=18).run().world
        cls.j = Journal(world)
        cls.j.after.clear()
        for e in world.log[1:]:
            for n in e.refs:
                cls.j.after[n].append(e)
        cls.story = next(r for r in detect(cls.j) if r['motif']=='spirit/hunter')

    def test_returns_before_the_hunt(self):
        s = self.story
        self.assertEqual(s['magic'].kind, 'soul_return')
        self.assertEqual(s['cost'].delta['loss'], 'sight')
        self.assertEqual(s['epilogue'].a, s['hero'])
        self.assertEqual(s['epilogue'].b, s['obstacle'].a)
        self.assertGreaterEqual(s['choice'].t, s['obstacle'].delta['until'])
        self.assertEqual(s['cards'][-1][0], s['epilogue'])

    def test_fight_requires_both_spirit_and_injury(self):
        original = self.story['ending']
        for prop in ('magic', 'cost'):
            with self.subTest(prop=prop):
                win = copy(original)
                win.refs = original.refs.copy()
                win.refs[self.story[prop].id] = 'previous'
                changed = copy(self.j)
                changed.kind = dict(self.j.kind, win=[win])
                self.assertFalse(list(detect(changed)))

    def test_no_hunt_while_bound(self):
        changed = copy(self.j)
        changed.kind = dict(self.j.kind, win=[self.story['ending']])
        changed.log = self.j.log.copy()
        web = copy(self.story['obstacle'])
        web.delta = dict(web.delta, until=self.story['choice'].t+1)
        changed.log[web.id] = web
        self.assertFalse(list(detect(changed)))

