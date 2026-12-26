"""Уход за любимцем требует возможности. Цена меняет состояние мира."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from engine.runtime import SEASON
from packs.fantasy.courage21 import world


class AffectionTests(unittest.TestCase):
    def setUp(self):
        self.w=world(12,3,32)

    def couple(self,kind):
        w=self.w
        x=next(p for p in w.p.values() if p.beast==kind)
        y=w.add(x.home,27,False)
        y.receive(200,0)
        x.wake=0
        wish=w.desire(x)
        need=w.log[wish].why
        offer=w.record('beast_offer',y.id,x.id,why='craft',trade=w.profession(y),
                       paid=1,refs={wish:'wish'})
        w.grants[x.id]=w.record('accord',y.id,x.id,why='craft',trade=w.profession(y),
                         need=need,gift=need,until=w.day+SEASON,refs={offer:'offer',wish:'wish'})
        return x,y,w.habits30[x.id].personal[y.id]

    def traits(self,*methods,empathy=2,possess=9,greed=7):
        # Сравниваем решения при заданном нраве, не подбирая удачный мир.
        nature=SimpleNamespace(methods=frozenset(methods),empathy=empathy,
            possess=possess,greed=greed,hunger=8,pride=4)
        return patch.object(self.w,'nature32',return_value=nature)

    def test_life_heals_only_a_recent_wound(self):
        w=self.w
        x,y,m=self.couple('herd')
        old=x.money,y.money
        self.assertFalse(w.care31(x,y,m))
        y.hurt=w.record('wound',y.id,why='fight')
        self.assertTrue(w.care31(x,y,m))
        self.assertEqual((y.hurt,x.money,y.money),(0,*old))
        self.assertEqual(w.log[-2].why,'life')
        self.assertEqual(w.log[-1].why,'thanks')

    def test_only_willing_speaker_can_pay_a_local_doctor(self):
        w=self.w
        x,y,m=self.couple('troll')
        x.traits=(8,7,5,2)
        for i in w.targets(x.home):
            if w.p[i].career.trade=='medicine':
                w.leases[i]=SEASON
        z=w.add(x.home,35,True)
        z.career.trade='medicine'
        z.career.rank=60
        x.receive(40,0)
        old=x.money,y.money,z.money
        wound=y.hurt=w.record('wound',y.id,why='fight')
        with self.traits('speech','coin',possess=0,empathy=2):
            self.assertFalse(w.care31(x,y,m))
        with self.traits('speech',empathy=9,possess=0):
            self.assertFalse(w.care31(x,y,m))
        self.assertEqual((x.money,y.money,z.money,y.hurt),(*old,wound))
        with self.traits('speech','coin',empathy=9,possess=0):
            self.assertTrue(w.care31(x,y,m))
        self.assertEqual((x.money,y.money,z.money),(old[0]-w.d.JOB_PAY,old[1],old[2]+w.d.JOB_PAY))
        self.assertFalse(w.service_ready(z.id))
        self.assertEqual(y.hurt,0)

    def grain(self,justice):
        w=self.w
        x,y,m=self.couple('hoard')
        y.traits=(4,6,4,2)
        y.values['justice']=justice
        w.stores[x.home]=1
        w.last_harvest[x.home]=w.record('harvest_balance',0,why='autumn',
                                        loc=x.home,reserve=1,seed=1)
        y.food=w.record('hunger',0,why='crop',loc=x.home,many=[y.id],short=1)
        before=x.money,y.money
        with self.traits('force','claw'):
            self.assertTrue(w.care31(x,y,m))
        self.assertEqual((x.money,y.money),before)
        self.assertTrue(w.log[-3].delta['seed'])
        return x,y

    def test_returns_seed_but_remains_hungry(self):
        x,y=self.grain(95)
        self.assertTrue(y.food)
        self.assertEqual(self.w.stores[x.home],1)
        self.assertEqual(self.w.log[-2].why,'return')
        self.assertIn(x.id,self.w.wronged[y.id])

    def test_eats_seed_leaves_no_reserve(self):
        x,y=self.grain(12)
        self.assertEqual(y.food,0)
        self.assertEqual(self.w.stores[x.home],0)
        self.assertEqual(self.w.log[-2].why,'eat')

    def test_possessive_guard_helps_and_costs_a_shift(self):
        w=self.w
        x,y,m=self.couple('spider')
        y.values['freedom']=90
        before=w.strength(y)
        with self.traits('web'):
            self.assertTrue(w.care31(x,y,m))
        self.assertGreater(w.strength(y),before)
        self.assertFalse(w.service_ready(y.id))
        self.assertEqual(y.prisoner,0)
        self.assertEqual(w.log[-1].why,'resent')
        self.assertNotIn(y.id,w.familiars['creature',x.id][1])
        w.advance(SEASON)
        self.assertTrue(w.service_ready(y.id))
        self.assertFalse(w.active_guard(y))

    def test_distress_can_reopen_guard_after_resentment(self):
        w=self.w
        x,y,m=self.couple('spider')
        y.values['freedom']=90
        with self.traits('web'):
            self.assertTrue(w.care31(x,y,m))
            w.advance(SEASON)
            self.assertFalse(w.care31(x,y,m))
            y.hurt=w.record('wound',y.id,why='fight')
            self.assertTrue(w.care31(x,y,m))

    def test_dryad_can_feed_at_harvest_and_needs_rest(self):
        w=self.w
        x,y,m=self.couple('dryad')
        x.traits=(4,8,4,4)
        s=w.s[x.home]
        s.crop=0
        w.stores[s.id]=0
        w.settle_harvest(s,[y.id])
        self.assertIn(y.id,w.log[s.famine].affected)
        self.assertFalse(y.food)
        self.assertIn(m,w.given31)
        self.assertGreater(x.wake,w.day)
        self.assertEqual(w.log[-2].why,'growth')

    def test_no_double_help_and_dead_guard_gives_no_bonus(self):
        w=self.w
        x,y,m=self.couple('spider')
        z=w.add(x.home,38,False)
        with self.traits('web'):
            self.assertTrue(w.care31(x,y,m))
        self.assertFalse(w.service_ready(x.id))
        self.assertTrue(w.active_guard(y))
        attack=w.record('attack',z.id,y.id,why='rob')
        side=[y]
        w.reinforce([z],side,attack,{})
        self.assertNotIn(x,side)
        death=w.record('natural',x.id,why='age',dead=x.id)
        w.die(x,death)
        self.assertFalse(w.active_guard(y))

    def test_heat_thaws_a_real_frozen_site(self):
        w=self.w
        x,y,m=self.couple('firebird')
        giant=next(p for p in w.p.values() if p.beast=='frost')
        source=w.record('peril',giant.id,why='freeze',loc=x.home,loss=3)
        w.ice[x.home]=(giant.id,source)
        self.assertTrue(w.care31(x,y,m))
        self.assertNotIn(x.home,w.ice)
        self.assertEqual(w.log[-2].kind,'thaw')
