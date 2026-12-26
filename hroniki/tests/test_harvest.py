"""Проверки запасов и последствий нехватки пищи в десятом круге."""
from unittest import TestCase
from tests.bench import be,world
from unittest.mock import patch
from packs.fantasy.chapters import world_type
from packs.fantasy.places.harvest import audit_harvest


class HarvestTests(TestCase):
    def setUp(self):
        w=self.w=world(1,1)
        x=self.x=w.add(0,30,False)
        x.ambition=3
        x.simple=False
        x.career.trade='food'
        self.s=w.s[0]

    def test_grain_needs_cause_trade_and_can_only_happen_once(self):
        w,x=self.w,self.x
        n=w.record('hunger',0,why='crop',many=[x.id],loc=0,short=1)
        plague=w.record('plague',0,why='plague',loc=0)
        w.consider(x,'grain',plague,100)
        x.simple=True
        w.consider(x,'grain',n,100)
        x.simple=False
        be(w,x,'guard')
        w.consider(x,'grain',n,100)
        self.assertNotIn(x.id,w.current)
        be(w,x,'miller')
        x.occupations=[(0,x.job)]
        w.consider(x,'grain',n,100)
        self.assertEqual(w.current[x.id].key,'grain')
        w.close(w.current[x.id],'changed',n)
        w.consider(x,'grain',n,100)
        self.assertNotIn(x.id,w.current)
        audit_harvest(w)

    def test_reserve_spoils_then_feeds(self):
        w,x,s=self.w,self.x,self.s
        s.crop=7
        w.settle_harvest(s,[x.id])
        self.assertEqual(w.stores[0],6)
        s.crop=0
        w.settle_harvest(s,[x.id])
        self.assertEqual(w.stores[0],4)
        self.assertFalse(x.food)
        audit_harvest(w)

    def test_help_before_starvation(self):
        w,x,s=self.w,self.x,self.s
        x.receive(500)
        child=w.add(0,5,True,(x.id,))
        child.spend(child.money)
        s.crop=0
        w.settle_harvest(s,[child.id])
        price=w.price(child,'buy')
        before=x.money
        w.advance(119)
        self.assertTrue(child.alive and child.food)
        with patch.object(w.fields,'random',return_value=0):
            w.advance(120)
        self.assertTrue(child.alive)
        self.assertFalse(child.food)
        self.assertEqual(before-x.money,price)
        self.assertEqual(w.hits['family_loaf'],1)

    def test_physical_delivery_prioritizes_children(self):
        w,x,s=self.w,self.x,self.s
        src=w.s[next(iter(s.links))]
        src.crop=3
        w.settle_harvest(src,[])
        child=w.add(0,5,False)
        s.crop=0
        w.settle_harvest(s,[x.id,child.id])
        w.g[s.group].treasury=500
        w.winter_market(True)
        self.assertEqual(w.hits['relief_cart'],1)
        self.assertEqual(w.stores[src.id],2)
        self.assertTrue(x.food and child.food)
        w.advance(76)
        self.assertTrue(x.food)
        self.assertFalse(child.food)
        self.assertEqual(w.stores[0],0)
        self.assertEqual(w.hits['soup'],1)
        audit_harvest(w)

    def test_unrelieved_hunger_still_dangerous(self):
        w,x,s=self.w,self.x,self.s
        x.spend(x.money)
        s.crop=0
        w.settle_harvest(s,[x.id])
        with patch.object(w.fields,'random',return_value=0):
            w.advance(120)
        self.assertFalse(x.alive)
        self.assertEqual(w.log[x.death].why,'hunger')
        self.assertIn(s.famine,w.log[x.death].refs)
