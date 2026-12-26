"""Граничные случаи календаря, передвижения и доставки."""
import unittest
from packs.fantasy.courage21 import world
from packs.fantasy.guilds import GuildWorld
from packs.fantasy.travel import date
from reports.roads import inspect_roads


class TravelTests(unittest.TestCase):
    def setUp(self):
        self.w=world(1,1)
        self.x=self.w.add(0,30,True)
        self.y=self.w.add(1,30,False)
        self.x.receive(60)
        self.x.career.trade='food'

    def test_dates_and_queue(self):
        w=self.w
        self.assertEqual([date(d) for d in (0,29,30,359,360)],
                         ['01.01.001','30.01.001','01.02.001','30.12.001','01.01.002'])
        seen=[]
        for d in (360,89,90,90):
            w.schedule(d,lambda:seen.append((w.day,w.t)))
        w.advance(360)
        self.assertEqual(seen,[(89,0),(90,1),(90,1),(360,4)])

    def test_speeds(self):
        w=self.w
        foot=w.days(0,1,'foot',0)
        self.assertLess(w.days(0,1,'horse',0),foot)
        self.assertGreater(w.days(0,1,'wagon',0),foot)
        self.assertGreater(w.days(0,1,'march',0),foot)
        self.assertEqual(w.days(0,1,'foot',270),9)
        self.assertEqual(w.itinerary(self.x,0,17,'flight'),(1,(0,17)))

    def test_crossing_and_exclusion(self):
        w,x=self.w,self.x
        before=x.money
        self.assertTrue(w.depart(x,2,'return'))
        self.assertFalse(w.depart(x,3,'return'))
        self.assertLess(x.money,before)
        self.assertNotIn(x.id,w.targets(0))
        self.assertFalse(w.can_help(x,w.p[1]))
        w.advance(5)
        self.assertEqual(x.home,0)
        w.advance(6)
        self.assertEqual(x.home,1)
        self.assertIn(x.id,w.trips)
        w.advance(14)
        self.assertEqual(x.home,2)
        self.assertNotIn(x.id,w.trips)
        inspect_roads(w)

    def test_gate_closes(self):
        w=self.w
        x=w.add(3,30,True)
        x.clan=1
        x.career.trade='food'
        x.receive(100)
        w.s[4].wall=0
        w.depart(x,5,'return')
        self.assertEqual(w.trips[x.id].route,(3,4,5))
        w.s[4].wall=3
        w.advance(150)
        self.assertFalse(any(e.kind=='leg' and e.delta['origin']==4 and e.loc==5 for e in w.log[1:]))
        self.assertEqual(x.home,5)
        inspect_roads(w)

    def test_food(self):
        w,x=self.w,self.x
        x.spend(x.money)
        self.assertFalse(w.depart(x,1,'return'))
        self.assertEqual(w.log[-1].delta['reason'],'supplies')
        before=w.g[x.clan].treasury
        self.assertTrue(w.depart(x,1,'raid'))
        days=w.itinerary(x,0,1,w.mode(x,'raid'))[0]
        self.assertEqual(w.g[x.clan].treasury,before-days*w.price(x,'loaf'))
        self.assertEqual(w.log[w.trips[x.id].start].delta['paid'],0)

    def test_prisoner_already_free(self):
        w,x,y=self.w,self.x,self.y
        child=w.add(1,18,True)
        n=w.record('capture',y.id,child.id,why='raid',prisoner=child.id)
        w.captive(y,child,n)
        goal=w.aim(x,'save',y.id,child.id,n,80)
        w.undertake(x,y,goal,'ransom',y.id,{n:'motive'})
        money=y.money
        w.advance(3)
        event=w.record('release',y.id,child.id,why='save',free=child.id,refs={n:'cell'})
        w.release(child,event)
        w.advance(30)
        self.assertTrue(goal.cancelled)
        self.assertEqual(y.money,money)
        self.assertEqual(w.hits['ransom'],0)
        self.assertEqual(next(e for e in w.log[1:] if e.kind=='miss').delta['reason'],'freed')
        self.assertEqual(x.home,0)
        inspect_roads(w)

    def test_death_in_transit(self):
        w,x=self.w,self.x
        w.depart(x,2,'return')
        w.advance(2)
        death=w.record('natural',x.id,why='age',dead=x.id)
        w.die(x,death)
        w.advance(30)
        self.assertFalse(w.trips)
        self.assertFalse(w.hits['arrive'])
        self.assertEqual(w.hits['miss'],1)
        inspect_roads(w)

    def test_sword_cannot_be_used_before_delivery(self):
        w,x,y=self.w,self.x,self.y
        n=w.record('make',x.id,why='blade',result=1,lot=42)
        sword=w.issue('blade',x,n)
        sale=w.record('sale',x.id,y.id,why='arm',lot=sword.id)
        w.transfer(sword,y,sale,shipping=True)
        w.ship(y,x.home,sale,lot=sword,price=500)
        self.assertTrue(w.has_weapon_order(y))
        w.advance(8)
        self.assertNotIn(y.id,w.armed)
        self.assertNotIn(sale,w.power_refs(y))
        w.advance(9)
        self.assertEqual(w.armed[y.id],sword.id)
        self.assertEqual(w.power_refs(y)[sale],'blade')
        self.assertFalse(w.freight)
        inspect_roads(w)

    def test_delivery_follows_heir(self):
        w,x,y=self.w,self.x,self.y
        heir=w.add(2,18,True,(y.id,))
        n=w.record('make',x.id,why='blade',result=1,lot=42)
        sword=w.issue('blade',x,n)
        w.transfer(sword,y,n,shipping=True)
        w.ship(y,x.home,n,lot=sword)
        w.advance(2)
        death=w.record('natural',y.id,why='age',dead=y.id)
        w.die(y,death)
        w.advance(9)
        self.assertEqual(sword.owner,heir.id)
        self.assertNotIn(heir.id,w.armed)
        w.advance(30)
        self.assertEqual(w.armed[heir.id],sword.id)
        inspect_roads(w)


if __name__=='__main__':
    unittest.main()
