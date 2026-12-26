"""Изолированные проверки пятого круга без подбора удачного зерна."""
import unittest
from tests.bench import world
from unittest.mock import patch

from packs.fantasy.deeds.consequences import ConsequenceMixin,audit_consequences
from packs.fantasy.base.gear import Item
from packs.fantasy.base.lives import Life
from packs.fantasy.base.loyalty import Fellowship


class Consequences(unittest.TestCase):
    def setUp(self):
        self.w=w=world(1,1)
        self.x=x=w.add(0,30,True)
        self.y=y=w.add(0,30,False)
        self.n=n=w.record('vow',x.id,why='grain',intensity=91)
        self.a=w.current[x.id]=Life(x.id,'grain',n,n,91)
        x.receive(100)
        y.receive(300)

    def tearDown(self):
        audit_consequences(self.w)
        for x in (self.x,self.y):
            self.assertEqual(x.money,sum(p[0] for p in x.purse))

    def test_betrayal_taints_trust_and_excludes_return(self):
        w,x,y=self.w,self.x,self.y
        p=w.persuasion(x,y,'ask',.6)
        trust=w.bond(x.id,y.id)
        attack=w.record('attack',y.id,9,why='relic',goal='relic')
        n=w.record('turn',x.id,y.id,9,why='profit',refs={attack:'contest'},side=9)
        w._incidents_due()
        self.assertLess(w.persuasion(x,y,'ask',.6),p)
        self.assertLess(w.bond(x.id,y.id),trust)
        exile=w.outcasts[x.id]
        self.assertIn(n,w.log[next(i for i in w.log[exile].refs
                                    if w.log[i].kind=='disgrace')].refs)
        w._expel(x,exile)
        self.assertIn(x.id,w.trips)
        self.assertEqual(x.home,0)
        w.advance(60)
        self.assertNotEqual(x.home,0)
        self.assertFalse(w.depart(x,0,'return'))

    def test_sell_actual_land_once(self):
        w,x,y=self.w,self.x,self.y
        x.estate=w.record('land',x.id,why='rich',spent=180)
        plot=x.estate
        total=x.money+y.money
        short=w.record('delay',x.id,why='grain',cost=14,reason='money')
        with patch.object(w,'targets',return_value=[y.id]):
            n=w.surrender(x,self.a,short,10)
            self.assertIsNone(w.surrender(x,self.a,short,10))
        self.assertEqual(w.log[n].kind,'sell_estate')
        self.assertEqual((x.estate,y.estate),(0,plot))
        self.assertEqual(x.money+y.money,total)
        self.assertIn(n,self.a.history)

    def test_replacement_does_not_duplicate_item(self):
        w,x,y=self.w,self.x,self.y
        ring=x.equipment['accessory']=Item('перстень',3)
        charm=y.equipment['accessory']=Item('оберег',0)
        with patch.object(w,'targets',return_value=[y.id]):
            n=w.surrender(x,self.a,self.n,20)
        self.assertEqual(w.log[n].kind,'sell_charm')
        self.assertIs(y.equipment['accessory'],ring)
        self.assertIs(x.equipment['accessory'],charm)

    def test_lien_reserves_budget_and_releases_when_paid(self):
        w,x,y=self.w,self.x,self.y
        x.spend(x.money)
        total=x.money+y.money
        need=w.record('need',x.id,why='ruin',coins=0)
        with patch.object(w,'targets',return_value=[y.id]):
            w._incidents_due()
        lien=w.liens[x.id]
        self.assertIn(need,w.log[w._ruins[x.id]].refs)
        self.assertEqual(x.money+y.money,total)
        self.assertEqual(w.budget(x),0)
        self.assertIsNone(w.borrow_against_work(x,need))
        w.day=180
        w._collect_lien(x,lien)
        self.assertTrue(0<lien.balance<25)
        x.receive(80)
        w.day=360
        w._collect_lien(x,lien)
        self.assertNotIn(x.id,w.liens)
        self.assertEqual(total+80,x.money+y.money)
        self.assertEqual(w.hits['discharge'],1)

    def test_no_garnishment_at_distance(self):
        w,x,y=self.w,self.x,self.y
        with patch.object(w,'targets',return_value=[y.id]):
            w.borrow_against_work(x,self.n)
        w.move(y,1,self.n)
        w.day=180
        w._collect_lien(x,w.liens[x.id])
        self.assertEqual(w.hits['garnish'],0)
        death=w.record('natural',y.id,why='age',dead=y.id)
        w.die(y,death)
        w._collect_lien(x,w.liens[x.id])
        self.assertNotIn(x.id,w.liens)
        self.assertEqual(w.log[-1].delta['written_off'],25)
