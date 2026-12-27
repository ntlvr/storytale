"""Сценарии с одним кандидатом, без зависимости от удачи на ярмарке."""
import unittest
from tests.bench import be,world
from unittest.mock import patch
from packs.fantasy.base.lives import Life
from engine.model import Goal
from packs.fantasy.base.parties import Expedition


class Contracts(unittest.TestCase):
    def setUp(self):
        w=self.w=world(1,1)
        x=self.leader=w.add(0,30,False)
        z=self.candidate=w.add(0,30,True)
        target=w.add(1,40,True)
        z.odd=z.fear=''
        be(w,z,'guard')         # за плату в поход идёт только тот, кто умеет драться
        z.traits=(9,9,9,9)
        z.values['adventure']=100
        z.simple=x.simple=False
        x.charm=100
        x.career.trade='food'
        x.spend(x.money)
        w.s[0].crop=len(w.s[0].people)
        n=w.record('vow',x.id,target.id,why='hunt',intensity=85)
        self.arc=Life(x.id,'hunt',n,n,85,Goal(x.id,'hunt',target.id,0,n,1,100))
        self.days=w.itinerary(x,0,1,'foot')[0]
        self.fee=sum(w.contract(z,15,self.days).values())
        self.reserve=w.provisions(x,2*self.days)+w.price(x,'buy')

    def invite(self):
        with patch.object(self.w,'targets',return_value=[self.candidate.id]):
            return self.w.recruit(self.leader,self.arc,15)

    def test_skill_risk_and_distance(self):
        w,z=self.w,self.candidate
        z.career.trade='guard'
        z.career.rank=0
        local=sum(w.contract(z,15,0).values())
        self.assertGreaterEqual(local,7*3+30)
        self.assertGreater(sum(w.contract(z,15,5).values()),local)
        self.assertGreater(sum(w.contract(z,19,0).values()),local)
        z.career.rank=100
        self.assertGreater(sum(w.contract(z,15,0).values()),local)
        self.assertEqual(w.contract(z,15,10)['food'],20*w.price(z,'loaf'))
        for _ in range(9):          # Даже девять бинтов не заменят провиант.
            w.wonder43(z,('heal',),'find',0)
        self.assertEqual(w.contract(z,15,10)['food'],20*w.price(z,'loaf'))
        w.wonder43(z,('nourish',),'find',0)
        self.assertEqual(w.contract(z,15,10)['food'],0)

    def test_poverty_does_not_discount_hire(self):
        self.leader.receive(6)
        before=self.candidate.money
        self.assertIsNone(self.invite())
        self.assertEqual(self.candidate.money,before)
        self.assertEqual(self.w.log[-1].kind,'decline')
        self.assertTrue(self.w.log[-1].delta['blocked'])
        self.assertEqual(self.w.log[-1].delta['fee'],self.fee)

    def test_money_received_once_and_debts_reserved(self):
        self.leader.debts[1]=(35,0)
        self.leader.receive(self.fee+self.reserve+35)
        before=self.candidate.money
        self.assertIs(self.invite(),self.candidate)
        self.assertEqual(self.candidate.money-before,self.fee)
        self.assertEqual(self.leader.money,self.reserve+35)
        self.assertEqual(self.arc.spent,self.fee)
        self.assertIsNone(self.invite())
        self.assertEqual(self.candidate.money-before,self.fee)

    def test_work_and_renegotiate(self):
        self.leader.receive(self.fee+self.reserve-2)
        self.assertIsNone(self.invite())
        self.assertEqual(self.w.log[-1].kind,'hire')
        self.assertIs(self.invite(),self.candidate)
        self.assertEqual(self.arc.spent,self.fee)

    def test_help_for_family(self):
        self.candidate.parents=(self.leader.id,)
        self.candidate.receive(100)
        self.leader.receive(self.reserve)
        self.assertIs(self.invite(),self.candidate)
        d=self.w.log[-1].delta
        self.assertTrue(d['volunteer'])
        self.assertEqual(d['bond'],'family')
        self.assertEqual(d['fee'],0)
        self.assertEqual(self.leader.money,self.reserve)
