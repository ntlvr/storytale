"""Проверки механики отделены от наблюдений за ценами на конкретном зерне."""
import unittest
from packs.fantasy.base.courage import world
from packs.fantasy.base.economy import auction
from packs.fantasy.base.guilds import GuildWorld


class Tests(unittest.TestCase):
    def setUp(self):
        self.w=world(1,1)

    def test_bids(self):
        self.assertIsNone(auction(40,[(39,.5)]))
        self.assertEqual(auction(40,[(90,.3)])[1],40)
        self.assertEqual(auction(40,[(90,.3),(75,.4)])[1],76)
        self.assertEqual(auction(40,[(90,.3),(90,.4)])[1],90)

    def test_food_and_land(self):
        w=self.w
        x=w.p[1]
        s=w.s[x.home]
        s.crop=2*len(s.people)
        cheap=w.price(x,'buy')
        s.crop=0
        self.assertGreater(w.price(x,'buy'),cheap)
        self.assertGreater(w.price(x,'land'),w.price(x,'ordinary'))

    def test_reserve(self):
        w=self.w
        x=w.p[1]
        x.receive(60)
        x.debts[2]=(10,1)
        self.assertEqual(w.budget(x),x.money-w.price(x,'buy')-10)
        x.spend(x.money-4)
        self.assertEqual(w.budget(x),0)

    def test_scarcity(self):
        w=self.w
        x=w.p[1]
        raw=w.issue('horn',x,0)
        self.assertGreater(w.material_floor(raw,x,1),w.material_floor(raw,x,5))
        self.assertGreater(w.demand(x,(22,),0),w.demand(x,(22,),2))
        self.assertGreater(sum(w.blade_cost(20,0).values()),sum(w.blade_cost(10,0).values()))

    def test_orphan_and_recovery(self):
        w=self.w
        owner=w.add(2,40,False)
        finder=w.add(2,40,False)
        n=w.record('make',owner.id,why='blade',result=1)
        lot=w.issue('blade',owner,n)
        w.transfer(lot,owner,n)
        death=w.record('natural',owner.id,why='age',dead=owner.id)
        w.die(owner,death)
        self.assertFalse(lot.used)
        self.assertEqual(w.vault[lot.id],2)
        self.assertNotIn(owner.id,w.armed)
        w.recover_blades([])
        self.assertIn(lot.id,w.vault)
        w.recover_blades([finder])
        self.assertEqual(w.armed[finder.id],lot.id)
        self.assertFalse(w.vault)
        self.assertEqual(w.counts['blade'],1)
        cache=next(iter(w.log[lot.last].refs))
        self.assertEqual(w.log[cache].kind,'cache')
        self.assertIn(n,w.log[cache].refs)

    def test_no_duplication(self):
        w=self.w
        x=w.add(1,20,True)
        y=w.add(2,20,True)
        for n in (1,2):
            sword=w.issue('blade',x,n)
            w.transfer(sword,x,n)
        self.assertEqual(w.armed[x.id],1)
        w.transfer(sword,y,3)
        self.assertEqual(w.armed,{x.id:1,y.id:2})


if __name__=='__main__':
    unittest.main()
