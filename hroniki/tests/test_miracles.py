"""Восьмой круг и проверка полного архива без отбора героев."""
import unittest
from packs.fantasy.courage21 import world
import json
from packs.fantasy.chapters import world_type
from packs.fantasy.consequences import audit_consequences
from packs.fantasy.lives import Life
from packs.fantasy.miracles import audit_magic
from packs.fantasy.travel import YEAR


class Miracles(unittest.TestCase):
    def setUp(self):
        w=self.w=world(73,1)
        x=self.x=w.add(0,22,False)
        x.values.update(freedom=0,wealth=0)
        self.n=w.record('vow',x.id,why='hunt',intensity=100)
        self.a=w.current[x.id]=Life(x.id,'hunt',self.n,self.n,100,failures=3)
        self.spirit=next(w.p[i] for i in w.wild if w.p[i].beast=='spirit')

    def tearDown(self):
        audit_magic(self.w)
        audit_consequences(self.w)

    def test_power_and_exact_due_date(self):
        w,x=self.w,self.x
        base=w.strength(x)
        n=w.tempt(x,self.a)
        self.assertEqual(w.power_refs(x)[n],'pact')
        self.assertEqual(base+8,w.strength(x))
        w.advance(YEAR-1)
        self.assertNotIn('sight',w.scars.get(x.id,{}))
        w.advance(YEAR)
        self.assertNotIn(n,w.power_refs(x))
        self.assertLess(w.strength(x),base)
        self.assertEqual(w.log[w.scars[x.id]['sight']].day,YEAR)
        x.receive(100)
        total=x.money+self.spirit.money
        w.restore(self.spirit,x)
        self.assertEqual(x.money,0)
        self.assertEqual(total,self.spirit.money)
        self.assertEqual(w.strength(x),base)
        self.assertTrue(w.maim(x,self.n,'sight'))

    def test_refusal_and_death(self):
        w,x=self.w,self.x
        self.a.intensity=self.a.failures=0
        self.assertEqual(w.log[w.tempt(x,self.a)].kind,'refuse_pact')
        self.assertNotIn(x.id,w.pacts)
        w.maim(x,self.n,'hand')
        x.values['wealth']=100
        before=x.money
        self.assertEqual(w.log[w.restore(self.spirit,x)].kind,'refuse_wish')
        self.assertEqual(before,x.money)
        self.assertIn('hand',w.scars[x.id])
        other=w.add(0,24,False)
        v=w.record('vow',other.id,why='hunt',intensity=100)
        w.tempt(other,Life(other.id,'hunt',v,v,100,failures=5))
        other.alive=False
        w.advance(YEAR)
        self.assertNotIn(other.id,w.pacts)
        self.assertNotIn(other.id,w.scars)

    def test_dryad(self):
        w=self.w
        tree=w.groves[0]
        s=w.s[tree.home]
        p=w.add(s.id,30,False)
        s.famine=p.food=w.record('hunger',0,loc=s.id,why='crop',many=[p.id],short=1)
        w.meals[s.id]=4
        w.grove_help(tree,p,s)
        self.assertFalse(p.food)
        self.assertEqual(w.meals[s.id],5)
        self.assertEqual(tree.wake,w.day+3*YEAR)
