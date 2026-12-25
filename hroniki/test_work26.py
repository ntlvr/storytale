"""Checks on real occupations, real order prices and two sides of a theft."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from engine.model import Goal, Life
from engine.runtime import YEAR
from packs.fantasy.arts import Need, Offer
from packs.fantasy.courage21 import world
from packs.fantasy.vocations26 import JOBS
from packs.fantasy.work26 import PRODUCT, watch_work, work_metrics


class WorkCases(unittest.TestCase):
    def setUp(self):
        self.w = watch_work(world(2,years=1,stage=26))

    def specialist(self, key, loc=0):
        # Adults from the unnamed population arrive with a learned craft.
        with patch.object(self.w,'entry_job',return_value=JOBS[key]):
            return self.w.add(loc,30,False)

    def test_professions_sell_different_products_and_no_free_second_year(self):
        w = self.w
        self.assertEqual(set(PRODUCT),set(JOBS)-{'novice'})
        x = self.specialist('smith')
        money = x.money
        tools = w.tools[x.home]
        n = w.regular_shift(x,x.home)
        d = w.log[n].delta
        self.assertEqual((d['profession'],d['activity']),('smith','ковка инструментов'))
        self.assertEqual(w.tools[x.home],tools+1)
        self.assertEqual(x.money-money,d['batches']*d['rate'])
        self.assertGreater(d['gain'],0)
        self.assertIsNone(w.regular_shift(x,x.home))
        self.assertEqual(x.money-money,d['gain'])
        self.assertFalse(w.trade_year(x,w.g[x.clan]))
        w.day = YEAR
        self.assertEqual(w.trade_year(x,w.g[x.clan]),d['gain'])
        self.assertFalse(w.trade_year(x,w.g[x.clan]))

    def test_queue_changes_each_year_but_replays_for_same_seed(self):
        a,b=self.w,world(2,years=1,stage=26)
        def orders(w):
            return [[x.id for x in w.shift_order()] for _ in range(3)]
        queues=orders(a)
        self.assertEqual(queues,orders(b))
        self.assertNotEqual(queues[0],queues[1])
        self.assertEqual(set(queues[0]),set(a.p))
        x=self.specialist('cook')
        first=a.log[a.regular_shift(x,x.home)].delta
        y=self.specialist('cook')
        second=a.log[a.regular_shift(y,y.home)].delta
        self.assertEqual(first['capacity'],second['capacity'])
        self.assertLessEqual(second['sold'],first['capacity'])

    def test_saturated_market_and_missed_shifts_are_not_paid(self):
        w = self.w
        x = self.specialist('cook')
        funds = x.money
        w._local_sales[0,x.home,'cook'] = 2*len(w.s[x.home].people)
        n = w.regular_shift(x,x.home)
        self.assertEqual(w.log[n].delta['gain'],0)
        self.assertEqual(x.money,funds)
        # The same rule applies to a small order and to paying for an expedition.
        y = self.specialist('smith')
        amount,shifts = y.money,y.career.shifts
        src = w.record('wish',y.id,why='rich',goal='rich')
        g = Goal(y.id,'rich',0,0,src,y.level,80)
        with patch.object(w,'practice',return_value=None):
            w.civil(y,None,g,'work',0,{src:'motive'})
            w.earn(y,Life(y.id,'rich',src,src,80),100)
        self.assertEqual((y.money,y.career.shifts,g.last),(amount,shifts,0))

    def test_theft_is_never_an_extra_wage(self):
        w = self.w
        x = self.specialist('thief')
        y = self.specialist('cook')
        y.receive(300)
        left,right = x.money,y.money
        with patch.object(w,'targets',return_value=[x.id,y.id]), patch.object(w.work_rng,'random',return_value=0):
            n = w.regular_shift(x,x.home)
        self.assertEqual(w.log[n].b,y.id)
        self.assertGreater(x.money,left)
        self.assertEqual(x.money-left,right-y.money)
        self.assertEqual(x.money-left,w.log[n].delta['stolen'])
        self.assertEqual(work_metrics(w)['theft_errors'],0)
        self.assertEqual(sum(v for v,_ in y.purse),y.money)
        with patch.object(w,'targets',return_value=[x.id]):
            self.assertIsNone(w._sale(x,x.home,'rich'))

    def test_failed_theft_costs_reputation(self):
        w = self.w
        x = self.specialist('thief')
        before = x.money
        with patch.object(w.work_rng,'random',return_value=1):
            n = w.regular_shift(x,x.home)
        self.assertEqual(x.money,before)
        self.assertEqual(w.log[n].delta['stolen'],0)
        self.assertGreater(w.infamy[x.id],0)
        self.assertEqual(w.p[w.log[n].b].enemies[x.id],n)

    def test_crown_captivity_and_apprenticeship(self):
        w = self.w
        x = self.specialist('smith')
        y = self.specialist('novice')
        buyer = self.specialist('guard')
        w.g[x.clan].ruler = x.id
        self.assertIsNone(w.regular_shift(x,x.home))
        self.assertIsNone(w.commission(buyer,x))
        self.assertIsNone(w.regular_shift(y,y.home))
        self.assertTrue(all(item is None for item in y.equipment.values()))
        w.g[x.clan].ruler = buyer.id
        x.prisoner = buyer.id
        self.assertIsNone(w.regular_shift(x,x.home))
        x.prisoner = 0
        self.assertTrue(w.regular_shift(x,x.home))

    def test_cook_needs_an_actual_reason_for_a_weapon(self):
        w = self.w
        x = self.specialist('cook')
        x.receive(10000)
        smith = self.specialist('smith')
        smith.career.rank = 100
        self.assertEqual(x.equipment['tool'].name,'котёл')
        self.assertIsNone(x.equipment['weapon'])
        self.assertEqual(w.commission(x,smith)[0],'tool')
        self.assertIsNone(w.arm_reason(x))
        self.assertFalse(w.paid_escort(x))
        n = w.record('wish',x.id,why='glory',goal='glory')
        foe = self.specialist('warrior')
        g = Goal(x.id,'avenge',foe.id,0,n,x.level,60)
        x.goals.append(g)
        self.assertEqual(w.commission(x,smith)[0],'weapon')
        self.assertEqual(w.arm_reason(x),('goal',n))
        g.cancelled = True
        self.assertEqual(w.commission(x,smith)[0],'tool')
        self.assertFalse(w.propose(foe,x,SimpleNamespace(key='hunt'),10,20)[0])

    def test_unqualified_spell_supplier_cannot_sell_heat_or_mine(self):
        w = self.w
        x = self.specialist('cook')
        site = w.s[x.home]
        need = Need('mine',50,reward=20)
        cash = x.money, w.g[site.group].treasury
        for kind in ('hand','pact'):
            offer = Offer(x.id,x.id,kind,{'force':5})
            self.assertFalse(w.execute_work(site,need,(offer,),offer.powers,30,{}))
        self.assertEqual(cash,(x.money,w.g[site.group].treasury))

    def test_magic_wage_has_a_real_payer_and_skill(self):
        w = self.w
        x = self.specialist('mage',2)
        x.receive(200)
        site = w.s[x.home]
        need = Need('mine',50,reward=20)
        cash = x.money,w.g[site.group].treasury
        offer = Offer(x.id,x.id,'force',{'force':5},cost=w.d.JOB_PAY)
        n = w.execute_work(site,need,(offer,),offer.powers,30,{})
        self.assertEqual(w.log[n].delta['team'][0]['profession'],'mage')
        self.assertEqual((x.money,w.g[site.group].treasury),(cash[0]+20-w.d.JOB_PAY,cash[1]-20))
        self.assertEqual(work_metrics(w)['outside_specialty'],0)

    def test_potter_and_mason_have_different_outputs(self):
        w = self.w
        gate = next(s for s in w.s.values() if s.gate)
        gate.wall = 0
        potter = self.specialist('potter',gate.id)
        mason = self.specialist('mason',gate.id)
        potter.career.rank = mason.career.rank = 65
        self.assertEqual(potter.equipment['tool'].name,'гончарный круг')
        self.assertEqual(mason.equipment['tool'].name,'отвес')
        w.regular_shift(potter,gate.id)
        self.assertFalse(gate.wall)
        w.regular_shift(mason,gate.id)
        self.assertTrue(gate.wall)

    def test_herbs_are_not_surgery(self):
        w = self.w
        for job in ('healer','mage','herbalist','alchemist'):
            x = self.specialist(job)
            x.career.rank = 80
            self.assertTrue(w._organ_expert(x))
            self.assertEqual(w._surgeon(x),job in ('healer','mage'))
            x.career.rank = 20
            self.assertFalse(w._surgeon(x))
