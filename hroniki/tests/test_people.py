"""Два разных исхода при одинаковых обстоятельствах. Без замены бросков."""
import unittest
from unittest.mock import patch
from engine.runtime import YEAR
from packs.fantasy.base.courage import world
from packs.fantasy.people.vocations import JOBS


class PeopleTests(unittest.TestCase):
    def setUp(self):
        self.w=world(5,1)
        with patch.object(self.w,'entry_job',return_value=JOBS['cook']):
            self.x,self.y=[self.w.add(0,32,False) for _ in range(2)]

    def test_promise_is_a_choice(self):
        w,x,y=self.w,self.x,self.y
        n=w.record('wish',x.id,why='glory')
        self.assertTrue(w._admit(x,'paladin',n))
        x.traits=(4,2,3,9)
        self.assertTrue(w.keep_oath(x,y,n,'hunt'))
        self.assertTrue(x.hero.oath)
        x.enemies[y.id]=n
        self.assertFalse(w.keep_oath(x,y,n,'avenge'))
        self.assertEqual(w.profession(x),'cook')
        self.assertFalse(x.hero.oath)
        self.assertEqual(w.log[-1].kind,'oath_broken')
        self.assertIn('consequence',w.log[-1].refs.values())

    def test_changes_need_time_and_a_cause(self):
        w,x,y=self.w,self.x,self.y
        x.traits=(4,9,4,4)
        x.values.update(family=90,justice=90)
        n=w.record('wish',x.id,why='family')
        w.shock(x,y.id,n,False)
        self.assertEqual(x.traits[0],2)
        self.assertIn(n,w.log[w.turns[x.id]].refs)
        w.shock(x,y.id,n,True)
        self.assertEqual(x.traits[0],2)
        w.day+=10*YEAR
        w.shock(x,y.id,n,True)
        self.assertEqual(x.traits[0],4)

    def test_access_and_ambition(self):
        w,x,y=self.w,self.x,self.y
        n=w.record('wish',x.id,why='rule')
        x.traits=(4,3,7,4)
        x.values['authority']=20
        self.assertFalse(w.intent(x,w.log[n],'tyrant'))
        x.values['authority']=99
        x.prisoner=y.id
        self.assertFalse(w.together(x,y))
        self.assertFalse(w.intent(x,w.log[n],'tyrant'))
        x.prisoner=0
        self.assertTrue(w.together(x,y))
        self.assertTrue(w.intent(x,w.log[n],'tyrant'))

    def test_defence_is_not_murder(self):
        w,x,y=self.w,self.x,self.y
        a=w.record('attack',x.id,y.id,why='rob')
        n=w.record('win',y.id,x.id,why='rob',refs={a:'contest'})
        k=w.record('kill',y.id,x.id,why='rob',refs={n:'blow'})
        self.assertEqual(w.log[k].delta['liability'],'defence')
        w.murder_news(x,y,k)
        self.assertFalse(w.inquiries)
