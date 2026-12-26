"""Сведения об обычае могут потеряться, восстановиться или оспариваться."""
import unittest
from engine.runtime import YEAR
from packs.fantasy.courage21 import world


class LegacyTests(unittest.TestCase):
    def setUp(self):
        self.w=w=world(3,1,31)
        self.a,self.b,self.c=[w.add(0,35,False) for _ in range(3)]
        for x in (self.a,self.b,self.c):
            x.values.update(justice=92,knowledge=0)
            x.traits=(6,9,0,6)
            x.receive(100)
        self.beast=t=w.add(0,30,False,beast='troll')
        offer=w.record('beast_offer',self.a.id,t.id,why='craft',paid=1,trade='cook')
        deal=w.record('accord',self.a.id,t.id,why='craft',gift='meal',need='meal',
                      refs={offer:'offer'},trade='cook',until=YEAR)
        proof=w.record('safe_road',self.a.id,t.id,why='troll',refs={deal:'accord'})
        self.n=n=w.record('custom_adopt',self.a.id,self.c.id,why='craft',
                          refs={proof:'example'},need='meal',profession='cook')
        w.local_rules[0,'craft','meal']=n
        w.bearers[n]={self.a.id:n}

    def learn(self,x,y):
        n=self.w.record('custom_learn',x.id,y.id,why='craft',refs={self.n:'custom'})
        self.w.bearers[self.n][x.id]=n
        return self.w.log[n]

    def test_child_cannot_invent_missing_origin(self):
        a=self.learn(self.b,self.a)
        self.assertFalse(a.delta['origin_known'])
        self.assertTrue(a.delta['outcome_known'])
        self.c.values['knowledge']=98
        b=self.learn(self.c,self.b)
        self.assertFalse(b.delta['origin_known'])
        self.assertEqual(b.delta['parent_lesson'],a.id)
        self.w.day+=YEAR
        self.w.review_traditions()
        self.assertEqual(self.w.log[-1].kind,'custom_explain')
        self.assertEqual(self.w.log[-1].b,self.a.id)

    def test_refusal_without_witness(self):
        self.learn(self.b,self.a)
        self.b.values['knowledge']=89
        self.a.prisoner=self.c.id
        self.w.day+=YEAR
        self.w.review_traditions()
        self.assertNotIn(self.b.id,self.w.bearers[self.n])
        self.assertEqual(self.w.log[-1].why,'doubt')

    def test_offering_outlives_recipient_without_creating_peace(self):
        self.learn(self.b,self.a)
        self.w.day+=YEAR
        self.beast.alive=False
        old=self.b.money
        self.w.review_traditions()
        self.assertEqual(self.w.log[-1].kind,'custom_rite')
        self.assertEqual(old-self.b.money,3*self.w.d.LOAF)
        self.assertFalse(self.w.peace(self.beast))
