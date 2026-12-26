"""Локальные проверки нечисти и происхождения мечты в круге 21."""
import unittest
from unittest.mock import patch

from engine.model import chance
from tests import bench
from tests.bench import world
from packs.fantasy.creatures.wild import HABITATS


class WildTests(unittest.TestCase):
    def setUp(self):
        self.w = world(13,1)

    def monster(self,kind):
        return bench.beast(self.w,kind)

    def worker(self,name,loc):
        w = self.w
        x = w.add(loc,30,False)
        x.skills = [1,1,1,1]
        x.hero.quirk = ''
        x.simple = False
        return bench.be(w,x,name,30)

    def test_solo_training_and_team(self):
        w = self.w
        troll = self.monster('troll')
        civilian = self.worker('shepherd',troll.home)
        hunter = self.worker('hunter',troll.home)
        civilian.traits = (9,9,9,9)
        self.assertFalse(w.qualified(civilian))
        self.assertTrue(w.qualified(hunter))
        def odds(*side):
            a,b,detail = w.sides(list(side),[troll])
            self.assertEqual(detail['wild']['team'],[x.id for x in side[1:]])
            return chance(a,b)
        solo = odds(civilian)
        self.assertLess(solo,.15)
        before = len(w.log),w.r.getstate(),w.woods.getstate(),w.caution.getstate()
        scale,_ = w.estimate_wild(civilian,troll,[])
        self.assertEqual(before,(len(w.log),w.r.getstate(),w.woods.getstate(),w.caution.getstate()))
        w.training21[civilian.id] = 2
        self.assertGreater(w.estimate_wild(civilian,troll,[])[0],scale)
        self.assertGreater(odds(civilian),solo)
        self.assertGreater(odds(hunter,civilian),odds(hunter))

    def test_patron_and_reward_survive_to_payment(self):
        w = self.w
        spider = self.monster('spider')
        s = spider.home
        local = self.worker('miller',s)
        local.traits = (9,9,9,9)
        hunter = self.worker('hunter',s)
        group = w.g[w.s[s].group]
        group.treasury = 5000
        with patch.object(w,'targets',return_value=[local.id,hunter.id]):
            n = w.danger(spider,'web')
            w.commission_hunt(spider,s,n)
        summons = next(e for e in w.log[1:] if e.kind=='summons')
        self.assertEqual(summons.a,hunter.id)
        self.assertTrue(summons.delta['qualified'])
        bounty = w.log[summons.delta['bounty']]
        attack = w.record('attack',hunter.id,spider.id,why='hunt',
                          refs={summons.id:'motive'},route=0,treason=False)
        w.kill_or_save(hunter,spider,attack,'hunt')
        prize = w.log[w.payouts[spider.id]]
        for event in (summons,w.log[attack],prize):
            self.assertEqual(event.refs[bounty.id],'bounty')
            self.assertEqual(event.delta['patron'],bounty.a)
            self.assertEqual(event.delta['reward'],bounty.delta['reward'])

    def test_actual_work_in_the_den(self):
        w = self.w
        wood = self.monster('wood_spirit')
        herb = self.worker('herbalist',wood.home)
        miller = self.worker('miller',wood.home)
        w.practice(miller,miller.home)
        w.practice(herb,herb.home)
        self.assertNotIn(miller.id,w.day_jobs[miller.home])
        with patch.object(w.woods,'random',return_value=0.):
            w.beast_season()
        attack = next(e for e in w.log[1:] if e.kind=='attack' and e.why=='ambush')
        self.assertEqual((attack.a,attack.b,attack.loc),(wood.id,herb.id,wood.home))
        work = w.log[next(i for i,t in attack.refs.items() if t=='activity')]
        self.assertEqual((work.a,work.loc,work.why),(herb.id,wood.home,'herbs'))
        self.assertIn(work.why,HABITATS[wood.beast])
        self.assertFalse(herb.alive)
        win = w.log[next(iter(w.log[herb.death].refs))]
        self.assertEqual(win.refs[attack.id],'contest')

    def test_troll_interrupts_a_real_journey(self):
        w = self.w
        troll = self.monster('troll')
        x = self.worker('baker',troll.home)
        x.receive(500)
        dest = w.s[x.home].links[0]
        with bench.chooses(w,'pay'):        # на мосту заплатил, беда ждёт дальше
            self.assertTrue(w.depart(x,dest,'return'))
        trip = w.trips[x.id]
        w.day = trip.pending
        with patch.object(w.woods,'random',return_value=0.):
            w.step(trip)
        self.assertFalse(x.alive)
        self.assertNotIn(x.id,w.trips)
        attack = next(e for e in w.log[1:] if e.kind=='attack' and e.why=='ambush')
        self.assertEqual(attack.refs[trip.start],'activity')
        self.assertEqual(attack.delta['activity'],'bridge')
        self.assertFalse(any(e.kind=='arrive' and e.a==x.id for e in w.log[1:]))

    def test_unusual_dream_has_a_recorded_reason(self):
        w = self.w
        farmer = self.worker('shepherd',1)
        hunter = self.worker('hunter',1)
        self.assertEqual(w.dream_weights(farmer)['glory'],0)
        self.assertGreater(w.dream_weights(hunter)['glory'],0)
        deed = w.record('kill',hunter.id,w.add(1,40,False).id,why='hunt')
        w.song_origins[deed] = w.log[w.record('legend_origin',hunter.id,hunter.id,why='kill',
            fact=deed,origin_vow=0,credit=hunter.id,win=True,distorted=False,depth=0)]
        n = w.record('legend_told',hunter.id,farmer.id,why='kill',win=True,
                     credit=hunter.id,fact=deed,depth=0,distorted=False,active=False)
        self.assertGreater(w.dream_weights(farmer)['glory'],0)
        with patch.object(w.aspirations,'choices',return_value=['glory']):
            w.offer(farmer)
        wish = next(e for e in w.log[1:] if e.kind=='wish' and e.a==farmer.id)
        self.assertTrue(wish.delta['unusual'])
        self.assertEqual(wish.refs[n],'inspiration')
        self.assertEqual(wish.delta['trade'],'food')


if __name__=='__main__':
    unittest.main()

