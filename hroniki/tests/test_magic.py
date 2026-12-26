"""Проверяем события на самом жителе. Ветка отказа не должна создавать долг."""
import unittest
from engine.model import Life
from engine.runtime import YEAR
from tests.bench import world
from packs.fantasy.people.reasons import link
from packs.fantasy.things.anatomy import Organ


class MagicTests(unittest.TestCase):
    def setUp(self):
        self.w=w=world(7,3)
        self.x=w.add(0,35,True)
        self.y=w.add(0,16,False,(self.x.id,))
        self.z=w.add(0,38,True)

    def wish(self,strength):
        w,x,y=self.w,self.x,self.y
        x.traits=(5,5,3,2)
        x.values.update(family=95,knowledge=30)
        n=w.record('vow',x.id,self.z.id,y.id,why='save')
        return Life(x.id,'save',n,n,strength)

    def test_cure_requires_observation_and_freedom(self):
        w,x=self.w,self.x
        n=w.hex_person(x,w.record('wish',x.id,why='learn'))
        self.assertTrue(n)
        self.assertFalse(w.can_lift(x.id,n))
        w.observations[n]=(12,n)
        self.assertTrue(w.can_lift(x.id,n))
        x.prisoner=self.z.id
        self.assertFalse(w.can_lift(x.id,n))

    def test_busy_market_preserves_all_bids(self):
        from packs.fantasy.data.arts import Offer,Need,options
        from packs.fantasy.base.bids import market
        w=self.w
        sources=[]
        for i in range(24):
            # Разные люди предлагают одинаковую помощь. Учитываем и
            # комбинации двух слабых, которые не справились бы поодиночке.
            x=w.add(0,30,False)
            sources.append(Offer(x.id,x.id,'force',{'force':1+i%3},cost=i%4))
        need=Need('mine',65)
        expected=[]
        for t,group,p in options([need],sources):
            score=65-sum(o.cost for o in group)//2-5*(len(group)-1)+p['force']//8
            expected.append((score,t,group,p))
        self.assertTrue(expected)
        self.assertEqual(expected,market(w,[need],sources,{}))
