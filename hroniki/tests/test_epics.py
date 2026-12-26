"""Целевые проверки открытых бедствий. Мировые срезы не изменяются."""
from unittest import TestCase
from packs.fantasy.courage21 import world
from unittest.mock import patch

from packs.fantasy.chapters import world_type
from packs.fantasy.epics import Feat,audit_epics
from reports.roads import inspect_roads


class Epics(TestCase):
    def setUp(self):
        self.w=w=world(1,1)
        self.x=x=w.add(0,25,False)
        x.ambition=2
        x.simple=False
        x.receive(2000)
        self.cause=w.record('wish',x.id,why='hunt',goal='hunt')

    def pledge(self,k,target=0):
        w=self.w
        t=Feat(k,self.x.home,target,self.cause)
        w._pledge_epic(self.x,self.cause,t)
        return w.current[self.x.id],t

    def win(self,a,t):
        with patch.object(self.w.saga,'randrange',return_value=0):
            self.w._attempt_epic(self.x,a,t)
        self.assertEqual(a.status,'done')

    def test_frost_recovers_fields(self):
        w=self.w
        for loc in [0,1]:
            n=w.danger(w.p[w.giant],'freeze',loc=loc,loss=3)
            w.ice[loc]=(w.giant,n)
        a,t=self.pledge('frost',w.giant)
        self.win(a,t)
        self.assertFalse(w.ice)
        self.assertTrue(w.lit(0))
        self.assertTrue(w.lit(1))
        self.assertEqual(w.hits['thaw'],2)
        audit_epics(w)

    def test_seal_requires_sacrifice(self):
        w=self.w
        n=w.record('gate_open',self.x.id,why='seal',refs={self.cause:'origin'},ruin=0)
        w.portals[0]=n
        a,t=self.pledge('seal')
        self.win(a,t)
        self.assertFalse(self.x.alive)
        self.assertEqual(w.log[self.x.death].kind,'sealed_inside')
        self.assertNotIn(self.x.id,w.trips)
        self.assertNotIn(0,w.portals)
        w.follow(a)
        self.assertFalse(w.log[a.after].delta['rift'])
        audit_epics(w)

    def test_pact_and_souls_are_independent(self):
        w=self.w
        w.record('pact',self.x.id,w.devil.id,why='save',due=360,bonus=8)
        w._observe_epics()
        self.assertFalse(w.souls)
        n=w.record('gate_open',self.x.id,why='seal',refs={self.cause:'origin'},ruin=0)
        w.portals[0]=n
        for _ in range(3):
            w._epic_year()
        self.assertTrue(w.breach)
        self.assertGreaterEqual(len(w.souls),3)
        self.assertEqual(w.hits['fiend'],3)
        lost=set(w.souls)
        a,t=self.pledge('souls',w.devil.id)
        self.win(a,t)
        self.assertFalse(w.souls)
        self.assertFalse(w.breach)
        self.assertEqual(set(w.saved_souls),lost)
        audit_epics(w)

    def test_fallen_remain_dead(self):
        w=self.w
        for _ in range(4):
            victim=w.add(0,30,False)
            w.kill_or_save(self.x,victim,self.cause,'hunt')
        w._observe_epics()
        w._epic_year()
        self.assertTrue(w.lord)
        self.assertTrue(w.legion)
        for i,n in w.legion.items():
            self.assertFalse(w.p[i].alive)
            self.assertIn(w.p[i].death,w.log[n].refs)
        lord=w.p[w.lord]
        n=w.record('natural',lord.id,why='age',dead=lord.id)
        w.die(lord,n)
        self.assertFalse(w.legion)
        audit_epics(w)

    def test_evacuated_people_move_on_roads(self):
        w=self.w
        for _ in range(4):
            p=w.add(0,22,False)
            p.simple=True
            p.receive(50)
        a,t=self.pledge('evacuate')
        t.action=w.step_of(a,'epic_pay',feat='evacuate',cost=10,total=10,effort=2)
        w._attempt_epic(self.x,a,t)
        self.assertEqual(w.hits['hold_pass'],1)
        self.assertTrue(t.companions)
        self.assertTrue(all(i in w.trips for i in t.companions))
        w.advance(90)
        w.pursue(a)
        self.assertEqual(a.status,'done')
        self.assertTrue(all(w.p[i].home!=0 for i in t.companions))
        inspect_roads(w)

    def test_hunger_needs_a_local_response(self):
        w=self.w
        n=w.record('hunger',0,loc=0,many=[self.x.id],why='crop',short=1)
        w.ice[0]=(w.giant,n)
        self.assertTrue(w.seek_epic(self.x,n))
        feat=w.epic_tasks[w.current[self.x.id].vow]
        self.assertEqual(feat.kind,'frost')
        self.assertEqual(feat.site,0)
        audit_epics(w)

    def test_egg_takes_time_and_food(self):
        w=self.w
        a,t=self.pledge('egg',w.wyrm)
        with patch.object(w.saga,'randrange',return_value=0):
            for _ in range(9):
                w.pursue(a)
                w.advance(w.day+30)
            self.assertFalse(w.hatchling)
            self.assertEqual(w.egg_owner,self.x.id)
            w.pursue(a)
        self.assertEqual(w.hatchling,self.x.id)
        self.assertEqual(a.spent,10*w.d.JOB_PAY)
        self.assertFalse(w.egg_owner)
        audit_epics(w)
