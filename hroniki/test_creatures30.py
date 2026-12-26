"""Одинаковый вид и разные отношения. Все проверки идут через мир 30."""
import unittest

from engine.runtime import YEAR
from packs.fantasy.courage21 import world


class CreaturesTests(unittest.TestCase):
    def setUp(self):
        self.w=w=world(12,3,30)
        self.x=x=w.p[w.wyrm]
        x.traits=(5,8,1,3)
        self.a,self.b,self.c=[w.add(x.home,27,False) for _ in range(3)]

    def give(self,who,method='craft'):
        w,x=self.w,self.x
        wish=w.desire(x)
        need=w.log[wish].why
        offer=w.record('beast_offer',who.id,x.id,why=method,trade=w.profession(who),
                       paid=1,refs={wish:'wish'})
        grant=w.record('accord',who.id,x.id,why=method,trade=w.profession(who),
                       need=need,gift='bait' if method=='trick' else need,
                       until=w.day+YEAR,refs={offer:'offer',wish:'wish'})
        w.grants[x.id]=grant
        w.day+=YEAR
        return grant

    def test_company_grows_from_visits(self):
        w,x,a=self.w,self.x,self.a
        self.give(a)
        self.assertEqual(w.log[w.desire(x)].why,'meal')
        self.give(a)
        e=w.log[w.desire(x)]
        self.assertTrue(e.delta['habit'])
        self.assertEqual(e.why,'company')
        self.assertEqual(e.delta['favourite'],a.id)
        a.prisoner=self.b.id
        self.assertFalse(w.honour(x))
        a.prisoner=0
        self.assertTrue(w.honour(x))
        self.assertEqual(w.log[-1].kind,'beast_visit')
        self.assertFalse(w.honour(x))

    def test_deceit_taints_the_former_trade(self):
        w,x,a=self.w,self.x,self.a
        self.give(a,'trick')
        w.desire(x)
        offer=w.record('beast_offer',self.b.id,x.id,why='gift',trade=w.profession(a))
        value,n=w.judge_offer(x,self.b,offer,57,50)
        self.assertLess(value,50)
        self.assertTrue(w.log[n].delta['changed'])
        self.assertEqual(w.log[n].why,'mistrust')
        self.assertIn('memory',w.log[n].refs.values())
        other=w.record('beast_offer',self.b.id,x.id,why='gift',trade='another')
        self.assertEqual(w.judge_offer(x,self.b,other,57,50),(57,0))

    def test_only_real_local_guard_joins_defence(self):
        w,x,a,b=self.w,self.x,self.a,self.b
        self.give(a)
        attack=w.record('attack',b.id,a.id,why='rob')
        right=[a]
        x.prisoner=b.id
        self.assertFalse(w.reinforce([b],right,attack,{}))
        x.prisoner=0
        links={}
        self.assertEqual(w.reinforce([b],right,attack,links),[(x.id,-1)])
        self.assertEqual(right,[a,x])
        self.assertEqual(w.log[-1].why,'favourite')
        self.assertEqual(links[w.log[-1].id],'support')
        self.assertIn(x.id,[hit['actor'] for hit in w.sides([b],right)[2]['hits']])

    def test_defend_place_but_not_against_friend(self):
        w,x,a,b,c=self.w,self.x,self.a,self.b,self.c
        self.give(a)
        self.give(a)
        n=w.record('attack',a.id,b.id,why='rob')
        self.assertFalse(w.reinforce([a],[b],n,{}))
        n=w.record('attack',c.id,b.id,why='rob')
        self.assertEqual(w.reinforce([c],[b],n,{}),[(x.id,-1)])
        self.assertEqual(w.log[-1].why,'place')
