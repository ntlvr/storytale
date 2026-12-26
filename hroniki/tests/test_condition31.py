"""Долгие последствия. Проверяем реальные затраты и прекращение эффекта."""
import unittest
from engine.runtime import YEAR,SEASON
from packs.fantasy.base.courage import world
from packs.fantasy.data.arts import Offer


class ConditionTests(unittest.TestCase):
    def setUp(self):
        self.w=w=world(3,1)
        self.x=w.add(0,35,False)
        self.y=w.add(0,35,True)
        self.beast=w.add(0,30,False,beast='troll')

    def feed(self,method='gift'):
        w=self.w
        n=w.record('beast_offer',self.x.id,self.beast.id,why=method,paid=3,trade='cook')
        return w.record('accord',self.x.id,self.beast.id,why=method,gift='meal',need='meal',
                        refs={n:'offer'},trade='cook',until=w.day+YEAR)

    def test_rest_once_and_only_after_real_meals(self):
        w,b=self.w,self.beast
        self.feed('trick')
        a=self.feed()
        self.assertFalse(w.heavy_rest(b))
        w.day+=YEAR
        c=self.feed()
        self.assertTrue(w.heavy_rest(b))
        self.assertEqual(w.log[-1].refs,{a:'meal',c:'meal'})
        self.assertFalse(w.service_ready(b.id))
        w.day+=SEASON
        self.assertTrue(w.service_ready(b.id))
        self.assertFalse(w.heavy_rest(b))
        w.day+=8*YEAR
        self.feed()
        self.assertFalse(w.heavy_rest(b))

    def test_gifts_raise_expectations(self):
        w,b=self.w,self.beast
        self.feed()
        self.feed()
        offer=w.record('beast_offer',self.y.id,b.id,why='gift',trade='cook',paid=3)
        score,n=w.judge_offer(b,self.y,offer,50,49)
        self.assertLess(score,49)
        self.assertTrue(w.log[n].delta['changed'])
        w.day+=12*YEAR
        self.assertEqual(w.judge_offer(b,self.y,offer,50,49)[0],50)

    def test_rust_only_on_return(self):
        w,x=self.w,self.x
        x.career.rank=37
        w.resume31(x)
        w.day+=4*YEAR
        w.resume31(x)
        self.assertEqual(x.career.rank,31)
        w.resume31(x)
        self.assertEqual(w.hits['rust'],1)
        w.day+=10*YEAR
        w.last_shift31[x.id]=(0,'other')
        w.resume31(x)
        self.assertEqual(x.career.rank,31)

    def test_magic_price_recovers(self):
        w=self.w
        x=next(x for x in w.p.values() if not x.beast and w.profession(x)=='mage')
        x.receive(300)
        def cost():
            def gift(k,n,c):
                return Offer(x.id,x.id,k,{},n,c)
            return next(w.spell_offers(x,gift)).cost
        normal=cost()
        for _ in range(3):
            n=w.record('test_cast',x.id,why='force')
            w.remember31('magic',x.id,n)
        self.assertGreater(cost(),normal)
        w.day+=6*YEAR
        self.assertEqual(cost(),normal)

    def test_ally_absent_and_calm(self):
        w,x=self.w,self.x
        for _ in range(2):
            n=w.record('test_help',self.y.id,x.id,why='help')
            w.remember31('support',x.id,n)
        d=dict(alone31=True)
        w.resolve_limit(x,self.y,'hunt',0,.5,d)
        self.assertEqual(d['condition'],'dependence')
        d={}
        w.resolve_limit(x,self.y,'hunt',0,.5,d)
        self.assertNotIn('condition',d)
        w.alarm31[x.id]=n
        w.day+=9*YEAR
        w.resolve_limit(x,self.y,'hunt',0,.5,d)
        self.assertEqual(d['condition'],'careless')
        w.check_condition(d,d['condition_limit']-.01,'',0,True)
        self.assertTrue(d['condition_changed'])

    def test_large_market_preserves_every_bid_and_tie(self):
        # Одни и те же тела и умения, но разные хозяева и заказчики.
        # Сравнение с полным перебором на тех же объектах, включая порядок.
        from packs.fantasy.base.bids import market
        from packs.fantasy.data.arts import Need
        w=self.w
        offers=[Offer(i,j,'grave',dict(force=i%5,medicine=i%60+5),cost=10)
                for i in range(15,60) for j in (2,3)]
        needs=[Need(job,55,target=i) for job in ('guard','mine','mend','thaw') for i in (1,4)]
        baseline=world(3,1)
        self.assertEqual(market(w,needs,offers,{}),market(baseline,needs,offers,{}))
