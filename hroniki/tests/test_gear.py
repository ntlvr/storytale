"""Проверки боёв, экономики и состояния слотов без подбора зерна."""
import unittest
from packs.fantasy.courage21 import world
from unittest.mock import patch
from packs.fantasy.guilds import GuildWorld
from packs.fantasy.revenue import shares
from packs.fantasy.gear import Item,quality,SLOTS


class SystemTests(unittest.TestCase):
    def setUp(self):
        self.w=world(1,1)
        self.x,self.y=self.w.p[1],self.w.p[2]

    def test_pareto(self):
        for size in (1,5,100,117):
            self.assertEqual(sum(shares(size,9387)),9387)
        self.assertEqual(sum(list(shares(100,10000))[:20]),8000)

    def test_levy(self):
        w=self.w
        g=w.g[0]
        total=lambda:sum(x.money for x in w.residents(g))+g.treasury
        initial=total()
        wallets={x.id:x.money for x in w.residents(g)}
        w.collect(g)
        d=w.log[-1].delta
        self.assertEqual(total()-initial,d['gross'])
        self.assertEqual(g.treasury-d['before'],sum(d['payments'].values()))
        self.assertGreater(d['total'],0)
        self.assertNotIn(g.ruler,d['payments'])
        taxpayers=sorted((x for x in w.residents(g) if w.t-x.born>=60),key=lambda x:x.endowment)
        for x,rent in zip(taxpayers,shares(len(taxpayers),d['gross'])):
            self.assertEqual(x.money,wallets[x.id]+rent-d['payments'].get(x.id,0))
            self.assertEqual(x.money,sum(m for m,_ in x.purse))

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

    def test_rarity(self):
        for slot in SLOTS:
            self.assertEqual(quality(0,slot),6)
            self.assertLess(quality(1,slot),6)
            self.assertEqual(quality(999999,slot),0)
        self.assertEqual(quality(50,'armor'),5)
        self.assertEqual(quality(50,'weapon'),4)
        self.assertEqual(quality(51,'armor'),4)
        self.assertEqual(set(self.x.equipment),set(SLOTS))
        self.assertTrue(all(self.x.equipment.values()))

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

    def test_tool_requires_practice(self):
        w,x=self.w,self.x
        x.career.trade='forging'
        x.career.rank=0
        x.equipment['tool']=Item('молот',6)
        x.learn(0,'fight',True)
        self.assertEqual(x.career.rank,0)
        with patch.object(w.market,'randrange',return_value=0),patch.object(w.armory,'random',return_value=.5):
            w.practice(x,w.station(x))
            strong=x.career.rank
            x.career.rank=0
            x.equipment['tool']=Item('молот',0)
            w.practice(x,w.station(x))
            self.assertEqual(strong,x.career.rank+1)

    def test_map(self):
        w=self.w
        self.assertEqual(len(w.s),25)
        self.assertEqual(sum(len(s.links) for s in w.s.values()),72)
        self.x.goods.clear()
        self.assertEqual(w.path(self.x,self.x.home)[0],0)
        self.assertEqual(w.path(self.x,1)[0],1)


if __name__=='__main__':
    unittest.main()
