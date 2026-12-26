"""Поступки чудовища проверяем по состоянию участников, деньгам и пути."""
import unittest

from engine.runtime import YEAR, SEASON
from packs.fantasy.courage21 import world


class FriendsTests(unittest.TestCase):
    def setUp(self):
        self.w=w=world(12,3,31)
        self.x=x=w.p[w.wyrm]
        x.traits=(9,8,3,3)
        self.y=y=w.add(x.home,27,False)
        self.z=w.add(x.home,27,False)
        y.receive(200,0)
        self.give()

    def give(self):
        w,x,y=self.w,self.x,self.y
        wish=w.desire(x)
        need=w.log[wish].why
        offer=w.record('beast_offer',y.id,x.id,why='craft',trade=w.profession(y),
                       paid=1,refs={wish:'wish'})
        w.grants[x.id]=w.record('accord',y.id,x.id,why='craft',trade=w.profession(y),
                         need=need,gift='meal',until=w.day+YEAR,refs={offer:'offer',wish:'wish'})
        self.memory=w.habits30[x.id].personal[y.id]

    def test_follow_witnessed_trip(self):
        w,x,y=self.w,self.x,self.y
        origin=x.home
        dest=next(s for s in w.s if s!=origin and w.depart(y,s,'return'))
        trail=w.trips[y.id].start
        w.advance(SEASON)
        w.follow31(x,y,self.memory)
        self.assertEqual(x.home,origin)
        self.assertEqual(w.trips[x.id].dest,dest)
        plan=next(e for e in w.log[1:] if e.kind=='beast_follow')
        self.assertEqual(plan.refs,{self.memory:'memory',trail:'trail'})
        w.advance(YEAR)
        self.assertEqual(x.home,dest)
        self.assertTrue(w.hits['beast_reunion'])

    def test_fed_twice_delayed_and_can_miss(self):
        w,x,y=self.w,self.x,self.y
        self.give()
        origin=x.home
        dest=next(s for s in w.s if s!=origin and w.depart(y,s,'return'))
        w.advance(SEASON)
        w.follow31(x,y,self.memory)
        self.assertNotIn(x.id,w.trips)
        self.assertFalse(w.service_ready(x.id))
        w.advance(2*SEASON)
        self.assertTrue(w.depart(y,origin,'return'))
        w.follow31(x,y,self.memory)
        w.advance(YEAR)
        self.assertEqual(x.home,dest)
        self.assertTrue(w.hits['beast_miss'])
        self.assertFalse(w.hits['beast_reunion'])

    def test_unseen_move_leaves_no_trail(self):
        w,x,y=self.w,self.x,self.y
        x.prisoner=self.z.id
        self.assertTrue(any(w.depart(y,s,'return') for s in w.s if s!=x.home))
        x.prisoner=0
        w.advance(SEASON)
        w.follow31(x,y,self.memory)
        self.assertNotIn(x.id,w.trips)

    def test_known_loss_changes_attachment(self):
        w,x,y,z=self.w,self.x,self.y,self.z
        y.children.append(z.id)
        z.parents=(y.id,)
        death=w.record('natural',y.id,why='age',dead=y.id)
        w.die(y,death)
        h=w.habits30[x.id]
        self.assertEqual(h.favourite,z.id)
        proof=w.log[h.personal[z.id]]
        self.assertEqual((proof.kind,proof.b,proof.c),('beast_kin',z.id,y.id))
        self.assertEqual(w.log[next(iter(proof.refs))].refs[death],'death')

    def test_ransom_costs_real_coins(self):
        w,x,y,z=self.w,self.x,self.y,self.z
        n=w.record('capture',z.id,y.id,why='rob')
        w.captive(z,y,n)
        price=w.price(x,'ransom',z)
        old=z.money
        x.receive(price-1-x.money,0)
        self.assertFalse(w.care31(x,y,self.memory))
        self.assertEqual(y.prisoner,z.id)
        x.receive(1,0)
        self.assertTrue(w.care31(x,y,self.memory))
        self.assertEqual((x.money,z.money,y.prisoner),(0,old+price,0))
        self.assertEqual(w.log[y.freed].refs[n],'need')

    def test_medicine_requires_skilled_free_worker(self):
        w,x,y,z=self.w,self.x,self.y,self.z
        z.career.trade='medicine'
        z.career.rank=51
        x.spend(x.money-w.d.JOB_PAY)
        old=z.money
        y.hurt=w.record('wound',y.id,why='fight')
        w.leases[z.id]=SEASON
        w.given31.add(self.memory)
        self.assertFalse(w.care31(x,y,self.memory))
        w.advance(SEASON)
        self.assertTrue(w.care31(x,y,self.memory))
        self.assertEqual((x.money,z.money,y.hurt),(0,old+w.d.JOB_PAY,0))
        self.assertFalse(w.service_ready(z.id))

    def stolen_gift(self,justice):
        w,x,y,z=self.w,self.x,self.y,self.z
        x.traits=(9,7,9,4)
        z.traits=(0,0,4,8)
        y.traits=(1,4,6,4)
        y.values['justice']=justice
        z.receive(5000,0)
        before=x.money,y.money,z.money
        self.assertFalse(w.gift31(x,y,self.memory))
        w.advance(YEAR)
        self.assertTrue(w.gift31(x,y,self.memory))
        self.assertEqual(sum(before),x.money+y.money+z.money)
        self.assertIn(x.id,w.wronged[z.id])
        self.assertEqual(x.money,before[0])
        return before

    def test_return_money(self):
        w,x,y,z=self.w,self.x,self.y,self.z
        before=self.stolen_gift(100)
        self.assertEqual((x.money,y.money,z.money),before)
        self.assertGreater(w.regard(z.id,y.id),0)

    def test_keep_money_owner_can_seek_repayment(self):
        w,x,y,z=self.w,self.x,self.y,self.z
        before=self.stolen_gift(0)
        self.assertEqual(y.money,before[1]+w.d.JOB_PAY)
        self.assertEqual(z.money,before[2]-w.d.JOB_PAY)
        self.assertIn(y.id,z.enemies)
        self.assertTrue(any(g.key=='recover' and g.b==y.id for g in z.goals))
