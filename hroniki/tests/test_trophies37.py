"""Никакой сделки ради срока хранения. Поездка не гарантирует пересадку."""
import unittest

from engine.model import Life
from engine.runtime import YEAR
from packs.fantasy.things import anatomy
from tests.bench import world
from packs.fantasy.people.reasons import link
from tests import test_grafts35
from tests import test_civic26


class Trophies(unittest.TestCase):
    harvest=test_grafts35.Operations.harvest
    give_job=test_grafts35.Operations.give_job

    def setUp(self):
        self.w=world(12,1)

    def prepare(self,kin=False,local=False):
        self.harvest('basilisk')
        w,s,o=self.w,self.x,self.o
        x=self.buyer=w.add(s.home if local else w.s[s.home].links[0],22,False,(s.id,) if kin else ())
        self.give_job(x,'knight',70)
        x.receive(100 if kin else 1000)
        x.values.update(immortality=100,adventure=100,knowledge=0,family=0)
        s.values.update(immortality=0,adventure=0,family=100,wealth=0)
        self.foe=next(y for y in w.p.values() if y.beast=='troll')
        vow=w.record('vow',x.id,self.foe.id,why='hunt')
        self.arc=w.current[x.id]=Life(x.id,'hunt',o.origin,vow,95,failures=1)

    def test_full_change_leaves_equipment_behind(self):
        self.harvest('troll')
        w,x=self.w,self.x
        w.outfit(x)
        self.assertTrue(x.equipment['weapon'])
        e=test_grafts35.Operations.operate(self,85)
        self.assertEqual(e.delta['outcome'],'full')
        self.assertFalse(any(x.equipment.values()))
        self.assertEqual(w.strike(x,self.h)['weapon'],'без оружия')
        self.assertIsNone(w.strike(self.h,x)['defense'])

    def test_transform_transfers_land_but_not_kinship(self):
        self.harvest('troll')
        w,x=self.w,self.x
        child=w.add(x.home,19,True,(x.id,))
        x.receive(8*w.price(x,'land'))
        plot=test_civic26.CivicCases.purchase(self,x)
        test_grafts35.Operations.operate(self,85)
        self.assertIn(x.id,child.parents)
        self.assertFalse(x.plots)
        self.assertIn(plot,child.plots)
        self.assertEqual(w.log[child.plots[plot]].refs[w.turned35[x.id]],'change')
        cash=x.money
        child.receive(100)
        n=w.record('natural',child.id,why='age',dead=child.id)
        w.die(child,n)
        self.assertIn(plot,w.vacant_plots)
        self.assertFalse(x.plots)
        self.assertEqual(x.money,cash)

    def test_decay_alone_is_not_a_call(self):
        self.harvest()
        w=self.w
        self.h.career.rank=79
        w.advance(YEAR-1)
        self.assertFalse(w._graft(self.o,w.devil))
        self.assertFalse(self.o.used)
        self.assertFalse(any(e.kind=='offer_price' for e in w.log[1:]))

    def test_travel_market_and_graft(self):
        self.prepare()
        w,o,s,x=self.w,self.o,self.x,self.buyer
        origin=x.home
        w.move(self.h,17,o.origin)
        before=s.money
        w._use_organ(o)
        t=w.trips[x.id]
        request=w.log[link(w.log[t.start],'purpose')]
        self.assertEqual(t.action,'seek_trophy')
        self.assertEqual(link(request,'vow'),self.arc.vow)
        self.assertEqual(s.money,before)
        w._use_organ(o)
        self.assertEqual(o.owner,s.id)
        w.advance(110)               # туда, к мастеру и домой: все дороги настоящие
        self.assertEqual(x.home,origin)
        graft=w.log[o.used]
        self.assertEqual(graft.loc,self.h.home)
        self.assertEqual(w.log[link(graft,'arrival')].why,'seek_master')
        self.assertEqual((o.owner,w.log[o.used].kind),(x.id,'organ_graft'))
        sale=w.log[o.last]
        self.assertEqual(sale.kind,'organ_sale')
        self.assertEqual(link(sale,'purpose'),request.id)
        self.assertEqual(w.log[link(sale,'arrival')].delta['journey'],t.start)
        self.assertEqual(s.money-before,sale.delta['paid'])
        anatomy.audit(w)

    def test_family_gift(self):
        self.prepare(kin=True)
        w,o,s=self.w,self.o,self.x
        before=s.money
        w._use_organ(o)
        w.advance(35)
        gift=w.log[o.last]
        self.assertEqual((gift.kind,gift.why,gift.delta['paid']),('organ_pass','kin',0))
        self.assertEqual(s.money,before)
        self.assertEqual(w.log[o.used].a,self.buyer.id)
        anatomy.audit(w)

    def test_thanks_for_release(self):
        self.prepare(local=True)
        w,o,s,x=self.w,self.o,self.x,self.buyer
        proof=w.record('release',x.id,s.id,why='save',free=s.id)
        self.assertEqual(w.debt34(s.id,x.id),proof)
        w._use_organ(o)
        gift=w.log[o.last]
        self.assertEqual((gift.kind,gift.why,gift.delta['paid']),('organ_pass','debt',0))
        self.assertEqual(link(gift,'obligation'),proof)
        self.assertFalse(w.debt34(s.id,x.id))
        anatomy.audit(w)

    def test_no_reason_left_on_arrival(self):
        self.prepare()
        w,o,s=self.w,self.o,self.x
        w._use_organ(o)
        self.arc.end=o.origin
        w.advance(35)
        arrival,=[e for e in w.log[1:] if e.why=='seek_trophy' and e.kind=='arrive']
        self.assertEqual(arrival.delta['trophy_miss'],'changed')
        self.assertEqual(o.owner,s.id)
        self.assertFalse(o.used)

    def test_devils_offer_needs_obstacle_and_motive(self):
        self.prepare()
        w,o,x=self.w,self.o,self.buyer
        self.assertIs(w.find_master(x,o,[self.h],0)[0],self.h)
        self.h.career.rank=79
        self.assertIs(w.find_master(x,o,w.masters36(),0)[0],w.devil)
        w._use_organ(o)
        w.advance(35)
        offer,=[e for e in w.log[1:] if e.kind=='ask_desire' and e.a==x.id]
        self.assertEqual(link(offer,'vow'),self.arc.vow)
        self.assertEqual(offer.delta['urgency'],'vow')
        anatomy.audit(w)
