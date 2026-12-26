"""Превращения и независимость нового набора правил фэнтези."""
import unittest
from tests.bench import world

from engine.packages import create
from packs.fantasy.chapters import world_type
from packs.fantasy.things.forms import audit
from packs.fantasy.base.travel import SEASON
from packs.fantasy.base.routes import RouteMemo


class FormTests(unittest.TestCase):
    def setUp(self):
        self.w = world(1,1)

    def test_lich_cannot_renew_lives(self):
        w = self.w
        x = w.add(0,45,False)
        w.lord = x.id
        def raise_one():
            z = w.add(0,42,False)
            death = w.record("natural",z.id,why="age",dead=z.id)
            w.die(z,death)
            w.legion[z.id] = w.record("dead_rise",x.id,z.id,why="necromancer",
                                      refs={death:"dead"},army=len(w.legion)+1)
            return z.id
        for _ in range(6):
            raise_one()
        w.life_month()
        w.day,w.t = 2*SEASON,2
        w.life_month()
        m = w.morphs[x.id]
        self.assertTrue(m.changed)
        newcomer = raise_one()
        self.assertNotIn(newcomer,m.anchors)
        for _ in m.anchors:
            self.assertTrue(w.remembered(x))
        self.assertEqual(set(w.legion),{newcomer})
        self.assertFalse(w.remembered(x))
        audit(w)

    def test_route_memo_respects_changes(self):
        w = self.w
        x = w.p[1]
        x.clan = 1
        for wall, region, ice, day in [(3,0,False,0),(0,0,False,0),(0,0,True,0),
                                      (0,0,True,270),(3,1,True,270)]:
            w.s[4].wall, w.s[4].group = wall,region
            w.ice = {4:(1,1)} if ice else {}
            w.day = day
            direct = super(RouteMemo,w)
            self.assertEqual(w.itinerary(x,4,5,"foot"),direct.itinerary(x,4,5,"foot"))
            self.assertEqual(w.path(x,5),direct.path(x,5))
