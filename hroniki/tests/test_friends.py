"""Поступки чудовища проверяем по состоянию участников, деньгам и пути."""
import unittest

from engine.runtime import YEAR, SEASON
from tests.bench import world


class FriendsTests(unittest.TestCase):
    def setUp(self):
        self.w=w=world(12,3)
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
