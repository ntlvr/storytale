"""Малые воспроизводимые проверки отдельных правил фауны."""
import unittest
from tests.bench import world
from unittest.mock import patch
from tests import bench
from packs.fantasy.base.guilds import GuildWorld
from packs.fantasy.creatures.bestiary import SPECIES
from reports.beasts import audit_beasts


class FaunaTests(unittest.TestCase):
    def setUp(self):
        self.w=world(1,1)

    def beast(self,kind):
        return bench.beast(self.w,kind)

    def test_catalog(self):
        self.assertEqual(SPECIES['basilisk']['source'],'cr_basilisk')
        self.assertIn('pr_reflective',SPECIES['basilisk']['weakness'])
        self.assertIn('sedative',SPECIES['spider']['props'])
        self.assertIn('seeks_gold',SPECIES['hoard']['props'])
        self.assertEqual(sum(x.beast=='hoard' for x in self.w.p.values()),1)
        self.assertIsNone(self.w.settle('hoard',3))

    def test_toll_and_detour(self):
        w=self.w
        troll=self.beast('troll')
        x=w.add(troll.home,30,False)
        x.receive(200)
        total=x.money+troll.money
        x.service=w.g[x.clan].ruler
        self.assertEqual(w.crossing(x.home,0,'horse',x),0)
        self.assertEqual(w.hits['peril'],0)
        x.service=0
        for _ in range(12):
            self.assertEqual(w.crossing(x.home,0,'foot',x),0)
        self.assertEqual(w.dangers[troll.id].level,1)
        self.assertEqual(total,x.money+troll.money)
        x.spend(x.money)
        # Без денег он прорывается, врёт, крадётся или ищет другую дорогу. Здесь
        # важно одно: хозяин моста это заметил и правитель объявил награду.
        w.crossing(x.home,0,'foot',x)
        w.commission_hunt(troll,troll.home,w.danger(troll,'toll',x.id,amount=1))
        contract=w.dangers[troll.id]
        self.assertTrue(contract.call)
        crown=w.g[contract.patron]
        before=crown.treasury+troll.money
        w.kill_or_save(x,troll,contract.last,'hunt')
        self.assertEqual(before,crown.treasury+x.money)
        self.assertNotIn(x.home,w.lairs)
        self.assertEqual(w.crossing(x.home,0,'foot',x),0)
        audit_beasts(w)

    def test_leshy_hides_one_exit(self):
        w=self.w
        wood=self.beast('wood_spirit')
        d=w.dangers[wood.id]
        w.act_maze(wood,d)
        x=w.add(wood.home,30,True)
        x.career.trade='food'
        self.assertGreater(w.crossing(x.home,d.edge,'foot',x),0)
        self.assertEqual(w.crossing(x.home,d.edge,'flight',x),0)
        other=next(i for i in w.s[x.home].links if i!=d.edge)
        self.assertEqual(w.crossing(x.home,other,'foot',x),0)
        x.career.trade='scout'
        self.assertEqual(w.crossing(x.home,d.edge,'foot',x),0)

    def test_web_light_and_training(self):
        w=self.w
        spider=self.beast('spider')
        site=spider.home
        x=w.add(site,31,True)
        x.career.trade='food'
        self.assertEqual(w.crossing(site,0,'wagon'),0)
        w.act_web(spider,w.dangers[spider.id])
        self.assertGreater(w.crossing(site,0,'wagon'),0)
        x.career.trade='hunting'
        x.career.rank=50
        self.assertEqual(w.crossing(site,0,'foot',x),0)
        before=w.strength(spider)
        bird=self.beast('firebird')
        w.move(bird,site,0)
        w.kindle(bird)
        self.assertLess(w.strength(spider),before)
        self.assertEqual(w.crossing(site,0,'wagon'),0)
        w.advance(360)
        self.assertGreater(w.crossing(site,0,'wagon'),0)

    def test_ice_spreads_and_thaws(self):
        w=self.w
        x=self.beast('frost')
        d=w.dangers[x.id]
        w.advance(270)
        a=x.home
        road=w.days(a,a,'foot',0)
        w.act_winter(x,d)
        self.assertEqual(w.days(a,a,'foot',0),road+4)
        w.advance(630)
        w.act_winter(x,d)
        self.assertEqual(len(w.ice),2)
        self.assertIn(next(i for i in w.ice if i!=a),w.s[a].links)
        bird=self.beast('firebird')
        w.move(bird,a,0)
        w.kindle(bird)
        self.assertNotIn(a,w.ice)
        hero=w.add(a,25,False)
        w.kill_or_save(hero,x,d.last,'hunt')
        w.advance(720)
        w.beast_season()
        self.assertFalse(w.ice)
        self.assertEqual(w.hits['thaw'],2)
        audit_beasts(w)

    def test_mirror_breaks_curse(self):
        w=self.w
        x=self.beast('basilisk')
        d=w.dangers[x.id]
        victim=w.add(x.home,20,False)
        w.petrify(x,victim,d.last)
        self.assertFalse(any(w.valid(victim,g) for g in victim.goals))
        self.assertEqual(victim.prisoner,x.id)
        hero=w.add(x.home,24,True)
        w.wonder43(hero,('mirror',),'find',0)
        w.act_gaze(x,d)
        self.assertFalse(x.alive)
        self.assertEqual(w.hits['reflect'],1)
        self.assertEqual(w.hits['revive'],1)
        self.assertFalse(w.stone)
        self.assertFalse(victim.prisoner)
        audit_beasts(w)

    def test_unicorn_can_lift_curse(self):
        w=self.w
        x=self.beast('basilisk')
        victim=w.add(x.home,26,True)
        w.petrify(x,victim,w.dangers[x.id].last)
        unicorn=next(p for p in w.p.values() if p.beast=='herd')
        w.move(unicorn,x.home,0)
        with patch.object(w.fauna,'random',return_value=0):
            w.healing_visit()
        self.assertTrue(x.alive)
        self.assertFalse(victim.prisoner)
        self.assertEqual(w.hits['dispel'],1)

    def test_ghoul_tracks_existing_blood(self):
        w=self.w
        near=w.s[0].links[0]
        x=bench.beast(w,'ghoul',near)
        w.act_drinks(x,w.dangers[x.id])
        self.assertNotIn(x.id,w.trips)
        y=w.add(0,23,False)
        y.hurt=w.record('wound',y.id,why='duel',injured=y.id)
        w.act_drinks(x,w.dangers[x.id])
        self.assertIn(x.id,w.trips)
        w.advance(w.trips[x.id].pending)
        self.assertEqual(x.home,0)
        self.assertFalse(y.alive)
        self.assertEqual(w.log[y.death].a,x.id)

    def test_skeleton_keeps_real_oath(self):
        w=self.w
        lord=w.p[1]
        servant=w.add(lord.home,20,False)
        attacker=w.add(lord.home,28,False)
        attacker.simple=False
        servant.service=lord.id
        servant.oath=w.record('serve',servant.id,lord.id,why='serve',service=lord.id)
        servant.traits=(6,9,0,0)
        with patch.object(w.fauna,'random',return_value=0):
            w.kill_or_save(attacker,servant,servant.oath,'rob')
        skeleton=self.beast('skeleton')
        self.assertEqual(skeleton.former,servant.id)
        attack=w.record('attack',attacker.id,lord.id,why='raid',route=0)
        helper,n=w.ally(lord,attacker,attack,0)
        self.assertEqual(helper,skeleton.id)
        self.assertIn(servant.oath,w.log[n].refs)
        death=w.record('natural',lord.id,why='age',dead=lord.id)
        w.die(lord,death)
        w.act_servant(skeleton,w.dangers[skeleton.id])
        self.assertFalse(skeleton.alive)
        self.assertEqual(w.log[skeleton.death].kind,'rest')
        audit_beasts(w)


if __name__=='__main__':
    unittest.main()
