import unittest
from unittest.mock import patch

from engine.model import Life
from engine.runtime import YEAR, SEASON
from packs.fantasy.courage21 import world
from packs.fantasy.people27 import link
from tests import test_grafts35


class Masters(unittest.TestCase):
    harvest = test_grafts35.Operations.harvest
    give_job = test_grafts35.Operations.give_job
    operate = test_grafts35.Operations.operate

    def setUp(self):
        self.w = world(12,1)

    def journey(self):
        self.harvest()
        self.x.receive(500)
        self.w.move(self.h, 16, self.o.origin)
        self.w._use_organ(self.o)
        return self.w.trips[self.x.id]

    def test_must_travel(self):
        trip = self.journey()
        w, x = self.w, self.x
        self.assertEqual((trip.action, trip.target), ('seek_master', self.h.id))
        self.assertFalse(w._graft(self.o, self.h))
        self.assertFalse(self.o.used)
        self.assertGreater(w.log[trip.start].delta['paid'], 0)
        w._use_organ(self.o)
        self.assertEqual(self.o.owner, x.id)
        w.advance(trip.pending)
        e = w.log[self.o.used]
        self.assertEqual((e.kind,e.loc,e.b),('organ_graft',16,self.h.id))
        self.assertEqual(w.log[link(e,'arrival')].delta['journey'], trip.start)
        self.assertEqual(w.trips[x.id].action, 'return')
        self.assertNotIn(x.id, w.scars)

    def test_master_left(self):
        trip = self.journey()
        self.w.move(self.h, 15, self.o.origin)
        self.w.advance(trip.pending)
        arrival, = [e for e in self.w.log[1:] if e.why=='seek_master' and e.kind=='arrive']
        self.assertEqual(arrival.delta['graft_miss'], 'gone')
        self.assertFalse(self.o.used)

    def test_delay_and_decay(self):
        self.harvest()
        w,x,h,o = self.w,self.x,self.h,self.o
        x.receive(500)
        w.move(h,16,o.origin)
        w.advance(YEAR-12)
        with patch.object(w,'crossing',return_value=20) as obstacle:
            w._use_organ(o)
            obstacle.assert_called_once()
        trip=w.trips[x.id]
        self.assertGreater(trip.pending,YEAR)
        w.advance(trip.pending)
        self.assertEqual(w.log[o.used].why,'decay')
        self.assertNotIn(x.id,w.grafts)

    def test_road_requires_time_and_supplies(self):
        self.harvest()
        w,x,h,o = self.w,self.x,self.h,self.o
        w.move(h,16,o.origin)
        x.spend(x.money)
        self.assertEqual(w.find_master(x,o,[h],0),(None,0))
        x.receive(500)
        w.advance(YEAR-SEASON)
        self.assertIs(w.find_master(x,o,[h],0)[0],h)
        self.assertFalse(w._graft(o,w.devil))
        w.advance(YEAR-1)
        self.assertIs(w.find_master(x,o,[h],0)[0],w.devil)
        w.advance(YEAR)
        self.assertFalse(w._graft(o,w.devil))

    def test_price_before_consent(self):
        self.harvest()
        w,x,h,o = self.w,self.x,self.h,self.o
        h.career.rank=79
        self.assertFalse(w._graft(o,w.devil))
        w.advance(YEAR-SEASON)
        self.assertEqual(w.devil_price36(x,o),'hearing')
        self.give_job(x,'healer',75)
        e=self.operate(0,w.devil)
        choice=w.log[link(e,'consent')]
        terms=w.log[link(choice,'terms')]
        ask=w.log[link(terms,'wish')]
        self.assertEqual((ask.kind,terms.kind,terms.why),('ask_desire','offer_price','smell'))
        self.assertEqual(terms.delta['due'],e.day)
        self.assertLess(terms.id,choice.id)
        self.assertLess(choice.id,e.id)
        self.assertEqual(w.log[w.scars[x.id]['smell']].delta['loss'],'smell')
        self.assertEqual(w.devil.wake,w.day+YEAR)
        self.assertIn(x.id,w.offered)

    def test_memory_only_of_person_to_rescue(self):
        self.harvest('basilisk')
        w,x,h,o = self.w,self.x,self.h,self.o
        h.career.rank=79
        first=w.add(x.home,17,True,(x.id,))
        ward=w.add(x.home,14,False,(x.id,))
        n=w.record('vow',x.id,h.id,ward.id,why='save')
        w.current[x.id]=Life(x.id,'save',o.origin,n,90)
        e=self.operate(0,w.devil)
        self.assertEqual(e.delta['price'],'memory')
        w.activate_pending()
        self.assertIn((x.id,ward.id),w.excluded)
        self.assertNotIn((x.id,first.id),w.excluded)

    def test_refusal_costs_nothing(self):
        self.harvest()
        w,x,h,o = self.w,self.x,self.h,self.o
        w.advance(YEAR-SEASON)
        h.career.rank=79
        x.traits=(0,5,5,0)
        x.values.update(adventure=0,family=100)
        before=w.rites.getstate()
        self.assertFalse(w._graft(o,w.devil))
        self.assertFalse(o.used)
        self.assertNotIn(x.id,w.scars)
        self.assertEqual(w.rites.getstate(),before)
        self.assertFalse(w._surgeon(w.devil))
        w.devil.wake=0
        self.assertFalse(w._graft(o,w.devil))
        self.assertEqual(sum(e.kind=='offer_price' for e in w.log[1:]),1)

    def test_already_paid_and_eyes(self):
        self.harvest('basilisk')
        w,x,o=self.w,self.x,self.o
        self.give_job(x,'hunter',90)
        w.advance(YEAR-SEASON)
        w.scars[x.id]={'laugh':o.origin, 'craft':o.origin}
        self.assertEqual(w.devil_price36(x,o),'sleep')
        w.promised[x.id]='leg'
        self.assertEqual(w.find_master(x,o,[],0),(None,0))

    def test_remote_mage_beats_devil_but_local_healer_beats_both(self):
        self.harvest()
        w,x,h,o=self.w,self.x,self.h,self.o
        w.advance(YEAR-SEASON)
        x.receive(500)
        self.give_job(h,'mage',100)
        w.move(h,16,o.origin)
        local=w.add(x.home,42,False)
        self.give_job(local,'healer',90)
        self.assertIs(w.find_master(x,o,w.masters36(),0)[0],local)
        local.enemies[x.id]=o.origin
        self.assertIs(w.find_master(x,o,w.masters36(),0)[0],h)
        w._physicians[h.id]=w.day
        self.assertIs(w.find_master(x,o,w.masters36(),0)[0],w.devil)

    def test_no_specialists_anywhere(self):
        self.harvest()
        w,x,o=self.w,self.x,self.o
        for i in w.targets(x.home):
            if w._organ_expert(w.p[i]):
                self.give_job(w.p[i],'knight',60)
        self.assertFalse(w.masters36())
        w._use_organ(o)
        self.assertFalse(o.used)
        w.advance(YEAR-SEASON)
        w._use_organ(o)
        self.assertEqual(w.log[o.used].b,w.devil.id)
        self.assertEqual(w.log[o.used].delta['price'],'hearing')
