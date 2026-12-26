"""Превращения и независимость нового набора правил фэнтези."""
import unittest
from packs.fantasy.courage21 import world

from engine.packages import create
from packs.fantasy.chapters import world_type
from packs.fantasy.forms import audit
from packs.fantasy.travel import SEASON
from packs.fantasy.routes import RouteMemo


class FormTests(unittest.TestCase):
    def setUp(self):
        self.w = world(1,1)

    def test_dragon_remembers_child_then_takes_tribute(self):
        w = self.w
        dragon = w.p[w.wyrm]
        x = w.add(dragon.home, 49, True)
        son = w.add(x.home, 21, False, (x.id,))
        stranger = w.add(x.home, 28, True)
        stranger.receive(1000000)
        healer = w.add(x.home, 50, False)
        healer.career.trade, healer.career.rank = "medicine", 90
        n = w.record("attack", x.id, dragon.id, why="hunt")
        w.first_sign(x,"hoard",n)
        self.assertNotIn(x.id, w.morphs)
        w.kill_or_save(x,dragon,n,"hunt")
        organ = w.organs[len(w.organs)]
        w._graft(organ,healer)
        m = w.morphs[x.id]
        self.assertEqual(m.kind,"hoard")
        self.assertIn(son.id,m.past["children"])
        self.assertFalse(m.changed)
        w.day, w.t = SEASON, 1
        w.life_month()
        self.assertTrue(m.changed)
        self.assertEqual(w.log[m.last].kind,"form_mercy")
        self.assertEqual(w.log[m.last].b,son.id)
        before = stranger.money
        w.instinct(x,m)
        self.assertEqual(before-stranger.money,8*w.d.JOB_PAY)
        loss = stranger.enemies[x.id]
        self.assertEqual(w.log[loss].kind,"form_take")
        self.assertEqual(w.log[loss].b,stranger.id)
        self.assertEqual(w.log[m.last].kind,"form_challenge")
        self.assertIn(loss,w.log[m.last].refs)
        self.assertIn(son.id,x.children)
        self.assertIs(w.p[x.id],x)
        audit(w)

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

    def test_switches_independent(self):
        for option, attr in (("anatomy","organs"),("forms","morphs"),
                             ("relics","relics"),("laws","law_bells")):
            with self.subTest(option=option):
                s = create("fantasy", without=[option], years=1).run()
                self.assertFalse(hasattr(s.world,attr))
                self.assertTrue(list(s.stories()))

    def test_same_timeline_with_every_new_feature_off(self):
        original=world(1,1)
        original.d.YEARS=2
        revised=create("fantasy", without=["anatomy","forms","relics","laws"], years=2).world
        self.assertEqual(original.run().log, revised.run().log)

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
