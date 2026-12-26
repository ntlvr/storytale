"""Сравнение решений при одинаковых условиях в девятом круге."""
import unittest
from packs.fantasy.courage21 import world
from packs.fantasy.chapters import world_type
from packs.fantasy.tales import audit_tales
from packs.fantasy.consequences import audit_consequences
from engine.model import Goal


class Tales(unittest.TestCase):
    def setUp(self):
        self.w=w=world(17,1)
        self.x=x=w.add(0,28,False)
        self.y=y=w.add(0,26,True)
        x.receive(300)
        y.receive(300)
        x.taboo=y.taboo=''
        x.simple=False
        self.n=w.record('wish',x.id,why='family',goal='family')

    def tearDown(self):
        audit_tales(self.w)
        audit_consequences(self.w)

    def test_fear_of_sleeping_alone(self):
        w,x,y=self.w,self.x,self.y
        w.move(y,1,self.n)
        x.taboo='alone'
        g=Goal(x.id,'duel',y.id,0,self.n,x.level,80)
        w.undertake(x,y,g,'duel',y.id,{self.n:'motive'})
        self.assertNotIn(x.id,w.trips)
        self.assertEqual(w.log[g.last].kind,'dark')
        w.undertake(x,y,g,'duel',y.id,{self.n:'motive'})
        self.assertTrue(g.cancelled)
        self.assertEqual(w.log[g.last].kind,'stay_home')

    def test_wish_does_not_transfer_throne(self):
        w,x=self.w,self.x
        spirit=next(w.p[i] for i in w.wild if w.p[i].beast=='spirit')
        sovereign=w.g[x.clan].ruler
        x.taboo='heir'
        w.claim_birthright(x)
        self.assertTrue(any(g.key=='revolt' for g in x.goals))
        wealth=spirit.money+x.money
        w.literal_wish(x,spirit)
        self.assertEqual(x.money,0)
        self.assertEqual(spirit.money,wealth)
        self.assertEqual(w.g[x.clan].ruler,sovereign)
        x.receive(100)
        w.fool_purchase(x)
        self.assertEqual(x.money,100-3*w.d.JOB_PAY)
        self.assertEqual(w.log[-1].kind,'turnip')

    def test_first_meeting(self):
        w,x,y=self.w,self.x,self.y
        other=w.add(0,32,True)
        n=w.tale('drink',x.id,other.id)
        w.draughts[x.id]=n
        self.assertTrue(w.meet(x,y))
        self.assertFalse(w.meet(x,other))
        self.assertEqual(w.loves[x.id][0],y.id)
        self.assertGreater(w.regard(x.id,y.id),0)

    def test_curse_reaches_killer(self):
        w,x,y=self.w,self.x,self.y
        w.hex_person(y,self.n)
        n=w.record('kill',x.id,y.id,why='duel',dead=y.id)
        w.die(y,n,x)
        self.assertNotIn(y.id,w.hexes)
        self.assertIn(x.id,w.hexes)
        self.assertEqual(w.hits['curse_pass'],1)

    def test_unicorn_location_and_law(self):
        w,x=self.w,self.x
        herd=[w.p[i] for i in w.wild if w.p[i].beast=='herd']
        for z in herd:
            z.home=1
        self.assertFalse(w.plague_guard(w.s[0],[x.id]))
        herd[0].home=0
        self.assertTrue(w.plague_guard(w.s[0],[x.id]))
        herd[0].alive=False
        self.assertFalse(w.plague_guard(w.s[0],[x.id]))
        herd[1].home=0
        x.career.trade='hunting'
        x.career.rank=100
        x.faith='horn'
        w.hunt(x,herd[1],None)
        self.assertEqual(w.log[-1].kind,'sacred')
        self.y.order=True
        x.faith='market'
        old=x.money
        w.hunt(x,herd[1],None)
        self.assertEqual(w.log[-1].kind,'poaching')
        self.assertGreater(old,x.money)
        self.assertTrue(herd[1].alive)

    def test_trial_needs_evidence(self):
        w,x,y=self.w,self.x,self.y
        judge=w.add(0,27,False)
        judge.order=True
        for kind in ('rumor','witness'):
            n=w.record('news',x.id,y.id,why=kind,mirror='')
            g=Goal(x.id,'avenge',y.id,2,n,1,60)
            before=x.money
            w.trial(x,y,g,judge,n)
            self.assertEqual(g.lost,kind=='rumor')
            self.assertEqual(x.money>before,kind=='witness')
            self.assertEqual(w.log[g.end].kind,'verdict')
