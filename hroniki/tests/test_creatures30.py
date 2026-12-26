"""Одинаковый вид и разные отношения. Все проверки идут через мир 30."""
import unittest

from engine.runtime import YEAR
from tests.bench import world


class CreaturesTests(unittest.TestCase):
    def setUp(self):
        self.w=w=world(12,3)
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
