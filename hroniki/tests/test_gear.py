"""Проверки боёв, экономики и состояния слотов без подбора зерна."""
import unittest
from tests.bench import world
from unittest.mock import patch
from packs.fantasy.base.guilds import GuildWorld
from packs.fantasy.base.revenue import shares
from packs.fantasy.base.gear import Item,quality,SLOTS


class SystemTests(unittest.TestCase):
    def setUp(self):
        self.w=world(1,1)
        self.x,self.y=self.w.p[1],self.w.p[2]

    def test_pareto(self):
        for size in (1,5,100,117):
            self.assertEqual(sum(shares(size,9387)),9387)
        self.assertEqual(sum(list(shares(100,10000))[:20]),8000)

    def test_office(self):
        w=self.w
        g=w.g[0]
        money=self.x.money
        before=g.treasury
        sources,paid=w.arm_payment(self.x,2500)
        self.assertEqual((sum(sources.values()),paid),(2500,2500))
        self.assertEqual(self.x.money,money)
        self.assertEqual(g.treasury,before-2500)
        w.seat(g,self.y,self.x,w.log[-1].id,'victory')
        self.assertEqual(w.arm_budget(self.x),w.budget(self.x))
        self.assertEqual(w.arm_budget(self.y)-w.budget(self.y),g.treasury//8)
        self.assertLessEqual(w.garrison(g),8)

    def test_resistance(self):
        x,y,w=self.x,self.y,self.w
        y.equipment['accessory']=None
        x.equipment['weapon']=Item('лук',3,'physical')
        def hit(armor):
            y.equipment['armor']=Item(armor,3)
            return w.strike(x,y)['net']
        self.assertLess(hit('латы'),hit('кольчуга'))
        self.assertLess(hit('кольчуга'),hit('мантия'))
        x.equipment['weapon']=Item('посох',3,'magic')
        self.assertLess(hit('мантия'),hit('кольчуга'))
        self.assertLess(hit('кольчуга'),hit('латы'))
        old=hit('латы')
        y.equipment['accessory']=Item('оберег',2)
        self.assertLess(hit('латы'),old)
        self.assertEqual(w.battle_skill(x),1)

    def test_blade_backup(self):
        w,x,y=self.w,self.x,self.y
        x.equipment['weapon']=Item('лук',2,'physical')
        old=w.strike(x,y)
        sword=w.issue('blade',x,1)
        w.transfer(sword,x,1)
        hit=w.sides([x],[y])[2]['hits'][0]
        self.assertEqual(hit['damage'],'magic')
        self.assertAlmostEqual(hit['spare'],old['net'])
        w.transfer(sword,y,2)
        self.assertEqual(w.strike(x,y),old)
        self.assertEqual(y.equipment['weapon'].lot,sword.id)

    def test_map(self):
        w=self.w
        self.assertEqual(len(w.s),25)
        self.assertEqual(sum(len(s.links) for s in w.s.values()),72)
        self.x.goods.clear()
        self.assertEqual(w.path(self.x,self.x.home)[0],0)
        self.assertEqual(w.path(self.x,1)[0],1)


if __name__=='__main__':
    unittest.main()
