import unittest
from unittest.mock import patch

from engine.model import Life
from engine.runtime import YEAR, SEASON
from tests.bench import world
from packs.fantasy.people.reasons import link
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
