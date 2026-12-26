"""Восьмой круг и проверка полного архива без отбора героев."""
import unittest
from tests.bench import world
import json
from packs.fantasy.chapters import world_type
from packs.fantasy.deeds.consequences import audit_consequences
from packs.fantasy.base.lives import Life
from packs.fantasy.magic.miracles import audit_magic
from packs.fantasy.base.travel import YEAR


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
