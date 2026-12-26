"""Проверяем события на самом жителе. Ветка отказа не должна создавать долг."""
import unittest
from engine.model import Life
from engine.runtime import YEAR
from packs.fantasy.courage21 import world
from packs.fantasy.people27 import link
from packs.fantasy.anatomy import Organ


class MagicTests(unittest.TestCase):
    def setUp(self):
        self.w=w=world(7,3,28)
        self.x=w.add(0,35,True)
        self.y=w.add(0,16,False,(self.x.id,))
        self.x.children.append(self.y.id)
        self.z=w.add(0,38,True)

    def wish(self,strength):
        w,x,y=self.w,self.x,self.y
        x.traits=(5,5,3,2)
        x.values.update(family=95,knowledge=30)
        n=w.record('vow',x.id,self.z.id,y.id,why='save')
        return Life(x.id,'save',n,n,strength)

    def test_named_price_even_after_change_of_plans(self):
        w,x,y=self.w,self.x,self.y
        a=self.wish(100)
        a.failures=6
        n=w.tempt(x,a)
        self.assertEqual(w.log[n].kind,'pact')
        self.assertEqual(w.log[n].delta['person'],y.id)
        self.assertLess(link(w.log[n],'terms'),n)
        w.current[x.id]=self.wish(30)
        w.day+=YEAR
        w.collect_sight(x,n)
        self.assertEqual(w.know_person(x,y.id),'forgotten')
        self.assertEqual(link(w.log[w.scars[x.id]['memory']],'vow'),a.vow)
        for _ in range(5):
            w.recognize(x,y.id,n,'meeting')
        self.assertEqual(w.know_person(x,y.id),'again')
        self.assertNotIn((x.id,y.id),w.excluded)

    def test_refusal(self):
        w,x=self.w,self.x
        n=w.tempt(x,self.wish(15))
        self.assertEqual(w.log[n].kind,'refuse_pact')
        self.assertNotIn(x.id,w.pacts)
        self.assertNotIn(x.id,w.promised)

    def test_artifact_does_not_guarantee_a_change(self):
        w,x=self.w,self.x
        origin=w.record('wish',x.id,why='glory')
        o=Organ(1,'troll',0,x.id,origin,origin)
        x.traits=(0,0,0,0)
        x.values.update(family=90,adventure=0)
        self.assertFalse(w.consent(x,o,self.z,None))
        self.assertEqual(w.log[-1].delta['risk'],30)
        self.assertNotIn(x.id,w.morphs)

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
        from packs.fantasy.arts import Offer,Need,options
        from packs.fantasy.bids28 import market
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
