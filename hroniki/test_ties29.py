"""Причина, возможность и цена вмешательства в мире 29."""
import unittest
from unittest.mock import patch
from packs.fantasy.courage21 import world
from packs.fantasy.ties29 import WANTS
from packs.fantasy.bestiary import SPECIES
from packs.fantasy.vocations26 import JOBS


class TiesTests(unittest.TestCase):
    def setUp(self):
        self.w=w=world(5,1,29)
        with patch.object(w,'entry_job',return_value=JOBS['cook']):
            self.x,self.y=[w.add(0,30,False) for _ in range(2)]
        self.x.receive(400)
        self.x.values['justice']=95
        self.x.traits=(9,9,1,1)

    def test_ordinary_skill_is_not_species_specific(self):
        w,x=self.w,self.x
        self.assertFalse(set(SPECIES)-WANTS.keys())
        x.career.rank=45
        for key in ('hoard','troll','ghoul'):
            monster=w.add(0,30,False,beast=key)
            self.assertTrue(any(t[1]=='craft' for t in w.offers29(monster,x,'meal',None)))
            self.assertFalse(any(t[1]=='craft' for t in w.offers29(monster,x,'nest',None)))

    def test_debt_is_paid_by_someone_who_is_there(self):
        x,y,w=self.x,self.y,self.w
        n=w.record('family_loaf',y.id,x.id,why='relief')
        y.spend(y.money)
        h=w.record('hunger',0,why='cold',loc=0,many=[y.id])
        y.food=h
        x.prisoner=y.id
        with patch.object(w.fields,'random',return_value=.9):
            w.hunger_check(h)
        self.assertEqual(y.food,h)
        x.prisoner=0
        cash=x.money
        w.hunger_check(h)
        self.assertEqual(y.food,0)
        self.assertLess(x.money,cash)
        self.assertNotIn(y.id,w.debts29[x.id])
        self.assertIn(n,next(e for e in w.log[1:] if e.kind=='return_service').refs)

    def test_different_support_threshold_after_service(self):
        w,x,y=self.w,self.x,self.y
        limit=w.resolve_limit(x,None,'aid',y.id,.6,{})
        n=w.record('family_loaf',y.id,x.id,why='relief')
        d={}
        self.assertLess(w.resolve_limit(x,None,'aid',y.id,.6,d),limit)
        self.assertEqual(d['obligation'],n)
        self.assertEqual(w.resolve_limit(x,None,'aid',0,.6,{}),.6)

    def test_inheritance_remembers_the_original_helper(self):
        w,x,y=self.w,self.x,self.y
        child=w.add(0,16,True,(x.id,))
        n=w.record('family_loaf',y.id,x.id,why='relief')
        death=w.record('natural',x.id,why='age',dead=x.id)
        w.die(x,death)
        debt=w.log[w.debts29[child.id][y.id]]
        self.assertIn(n,debt.refs)
        self.assertEqual(debt.kind,'old_obligation')
