"""Локальные проверки добычи, цены, передачи и взаимоисключающих применений."""
import unittest
from tests.bench import world
from unittest.mock import Mock,patch
from tests import bench
from packs.fantasy.anatomy import AnatomyMixin, audit, EVENTS, line
from packs.fantasy.chapters import world_type
from packs.fantasy.gear import Item
from packs.fantasy.travel import YEAR


class AnatomyTests(unittest.TestCase):
    def setUp(self):
        self.w=world(1,1)

    def harvest(self,kind):
        w=self.w
        donor=next((b for b in w.p.values() if b.beast==kind and b.alive),None) or bench.beast(w,kind)
        site=donor.home
        x=w.add(site,40,False)
        x.career.trade='food'
        h=w.add(site,50,True)
        bench.be(w,h,'healer',95)
        n=w.record('attack',x.id,donor.id,why='hunt',target=donor.id)
        w.kill_or_save(x,donor,n,'hunt')
        return x,h,w.organs[len(w.organs)]

    def graft(self,o,h):
        """Удачная пересадка: согласие зависит от человека, исход от броска
        (grafts35.chances). Здесь важны только последствия удачи."""
        w,x=self.w,self.w.p[o.owner]
        x.traits=(9,4,4,5)
        x.values.update(adventure=100,immortality=100,family=0)
        x.career.rank=max(30,x.career.rank)
        with (patch.object(w.rites,'randrange',return_value=0),
              patch.object(w,'combat_reason38',return_value=dict(reason='war'))):
            return w._graft(o,h)

    def tearDown(self):
        audit(self.w)
        reader=Mock()
        reader.name=lambda i,case='n':'Мира'
        reader.v=lambda word,i:word
        for e in self.w.log[1:]:
            if e.kind in EVENTS:
                _,s=line(reader,e)
                self.assertFalse(s.endswith('.'))
                self.assertLessEqual(len(s.split()),15,s)

    def test_dragon_heart_one_use_and_memory_cost(self):
        w=self.w
        x,h,o=self.harvest('hoard')
        w.graft_received=Mock()
        before=w.strength(x)
        rank=x.career.rank=60
        n=self.graft(o,h)
        self.assertTrue(n)
        self.assertEqual(w.strength(x),before+8)
        self.assertEqual(w.power_refs(x)[n],'graft')
        self.assertLess(x.career.rank,rank)
        self.assertEqual(w.log[x.career.last].kind,'organ_price')
        self.assertFalse(w._brew(o))
        self.assertFalse(w._graft(o,h))
        w.graft_received.assert_called_once_with(x,'hoard',n)

    def test_troll_heals_real_wound(self):
        w=self.w
        x,h,o=self.harvest('troll')
        self.graft(o,h)
        x.hurt=w.record('wound',h.id,x.id,why='duel',wounded=x.id)
        old=x.hurt
        w.day=30
        w.life_month()
        self.assertFalse(x.hurt)
        e=next(e for e in w.log[1:] if e.kind=='organ_heal')
        self.assertIn(old,e.refs)
        self.assertEqual(e.why,'regen')

    def test_basilisk_eye_needs_exposed_target(self):
        w=self.w
        x,h,o=self.harvest('basilisk')
        h.equipment['armor']=None
        before=w.strike(x,h)['attack']
        self.graft(o,h)
        self.assertEqual(w.strike(x,h)['attack'],before+6)
        h.equipment['armor']=Item('латы',2)
        self.assertEqual(w.strike(x,h)['attack'],before)

    def test_spider_immunity_only_recipient(self):
        w=self.w
        x,h,o=self.harvest('spider')
        self.graft(o,h)
        n=w.record('plague',0,why='illness',loc=h.home,sick=2)
        self.assertTrue(w.prevent_plague(x,n))
        self.assertFalse(w.prevent_plague(h,n))

    def test_local_bid_cash_guard_and_expiry(self):
        w=self.w
        x,h,o=self.harvest('firebird')
        for i in w.targets(x.home):
            z=w.p[i]
            z.values.update(immortality=0,adventure=0,knowledge=100)
            if i!=h.id:
                z.career.trade='food'
        h.receive(2000)
        h.values['justice']=100
        total=x.money+h.money
        w.trips[h.id]=Mock(action='trade',target=0,refs={})
        w._use_organ(o)
        self.assertFalse(o.used)
        del w.trips[h.id]
        w._use_organ(o)
        self.assertEqual(o.owner,h.id)
        self.assertEqual(w.log[o.last].kind,'organ_sale')
        self.assertEqual(x.money+h.money,total)
        self.assertEqual(w.log[o.used].kind,'organ_brew')
        self.assertFalse(w._graft(o,x))
        plague=w.record('plague',0,why='illness',loc=x.home,sick=2)
        self.assertTrue(w.prevent_plague(x,plague))
        self.assertTrue(w.prevent_plague(h,plague))
        w.t+=12
        self.assertFalse(w.prevent_plague(x,plague))

    def test_unprocessed_organ_goes_to_local_kin_then_decays(self):
        w=self.w
        x,h,o=self.harvest('spider')
        heir=w.add(x.home,19,True,(x.id,))
        n=w.record('natural',x.id,why='age',dead=x.id)
        w.die(x,n)
        self.assertEqual(o.owner,heir.id)
        self.assertIn(n,w.log[o.last].refs)
        w.day=YEAR
        w.life_month()
        self.assertEqual(w.log[o.used].kind,'organ_lost')
        self.assertFalse(w._graft(o,h))

    def test_no_magic_salvage_without_killer(self):
        w=self.w
        y=w.p[w.wyrm]
        w.die(y,w.record('natural',y.id,why='age',dead=y.id))
        self.assertFalse(w.organs)
        audit(world(1,1))
