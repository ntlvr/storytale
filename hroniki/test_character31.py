"""Один житель, разные решения, та же черта. Проверяем последствия."""
import unittest
from unittest.mock import patch

from engine.model import Goal,Life
from engine.runtime import YEAR
from packs.fantasy.anatomy import Organ
from packs.fantasy.courage21 import world
from packs.fantasy.vocations26 import JOBS


class CharacterTests(unittest.TestCase):
    def setUp(self):
        self.w = w = world(7,3,31)
        with patch.object(w,'entry_job',return_value=JOBS['cook']):
            self.x = w.add(0,35,False)
        with patch.object(w,'entry_job',return_value=JOBS['smith']):
            self.y = w.add(0,34,True)
        self.x.traits = (5,4,8,4)
        self.x.fear = 'hunger'
        self.cause = w.record('wish',self.x.id,why='glory')

    def test_vanity_costs_money_then_takes_credit(self):
        w,x,y = self.w,self.x,self.y
        x.odd = 'fame'
        x.values['fame'] = 95
        x.taboo = ''
        y.career.rank = 99
        x.receive(100*w.d.JOB_PAY)
        cash = x.money
        with patch.object(w,'station',return_value=x.home):
            w.ordinary_orders([x,y])
        order = next(e for e in w.log[1:] if e.kind == 'proud_order' and e.a == x.id)
        self.assertEqual(x.money,cash-2*order.delta['ordinary'])
        self.assertEqual(x.equipment[order.why].quality,order.delta['without_quirk']+1)
        sale = w.log[x.equipment[order.why].source]
        self.assertEqual((sale.kind,sale.refs[order.id]),('outfit','order'))
        # Песню услышал от очевидца. Сам очевидец чужой подвиг себе
        # приписать не может. У слушателя останется версия рассказчика.
        z = w.add(0,42,False)
        listener = w.add(0,43,True)
        with patch.object(w,'targets',return_value=[z.id]):
            fact = w.record('vault_open',y.id,why='treasure')
        z.taboo = 'truth'
        w.day += 1
        w.spread_song(z,x,fact)
        w.day += 1
        with patch.object(w.voices,'random',return_value=.40):
            n = w.spread_song(x,listener,fact)
        event = w.log[n]
        self.assertEqual(event.kind,'legend_stolen')
        self.assertEqual(event.refs[order.id],'same_quirk')
        self.assertEqual(w.songs[listener.id][fact].credit,x.id)

    def test_curiosity_changes_pact_and_real_graft_consent(self):
        w,x,y = self.w,self.x,self.y
        x.odd = 'beast'
        x.values.update(freedom=50,family=90,adventure=27)
        n = w.record('vow',x.id,y.id,why='hunt')
        pact = w.tempt(x,Life(x.id,'hunt',n,n,84))
        d = w.log[pact].delta
        self.assertFalse(d['without_quirk'])
        self.assertEqual(w.pacts[x.id],pact)
        self.assertLessEqual(d['urgency'],d['resistance'])
        o = Organ(1,'troll',0,x.id,n,n)
        self.assertTrue(w.consent(x,o,y,None))
        e = w.log[w.consents[x.id,o.id]]
        self.assertEqual(e.refs[pact],'same_quirk')
        self.assertEqual(e.delta['risk'],30)
        self.assertFalse(e.delta['without_quirk'])
        # Вторая проверка того же органа не создаёт повтор черты.
        count = len(w.log)
        self.assertTrue(w.consent(x,o,y,None))
        self.assertEqual(len(w.log),count)

    def test_hoarder_postpones_cost_once_then_frees_relative(self):
        w,x,y = self.w,self.x,self.y
        x.odd = 'gold'
        captive = w.add(0,14,False,(x.id,))
        captive.prisoner = y.id
        captive.capture = w.record('capture',y.id,captive.id,why='raid')
        g = Goal(x.id,'save',y.id,captive.id,captive.capture,1,90)
        cost = w.price(x,'ransom',y)
        x.spend(x.money)
        x.receive(w.price(x,'buy')+cost)
        cash = x.money
        with patch.object(w.r,'random',return_value=0):
            w.civil(x,y,g,'ransom',y.id,{})
            self.assertEqual(w.log[-1].kind,'reconsider_offer')
            self.assertEqual((captive.prisoner,x.money),(y.id,cash))
            w.civil(x,y,g,'ransom',y.id,{})
        self.assertEqual((captive.prisoner,x.money),(0,cash-cost))

    def test_no_choice_without_an_available_cure(self):
        w,x = self.w,self.x
        x.odd = 'gold'
        with patch.object(w,'entry_job',return_value=JOBS['healer']):
            healer = w.add(x.home,42,True)
        healer.career.rank = 80
        price = 3*w.d.JOB_PAY
        x.spend(x.money)
        x.receive(price+w.price(x,'buy'))
        cash = x.money
        n = w.record('hex',x.id,why='curse',trouble='hiccup')
        w.hexes[x.id] = n
        w.day += YEAR
        with patch.object(w,'targets',return_value=[healer.id]):
            w.lift_hex(x)
            self.assertFalse(w.deferred31)
            w.observations[n] = 12,n
            w.lift_hex(x)
            self.assertEqual(w.log[-1].kind,'defer_cure')
            self.assertEqual((w.hexes[x.id],x.money),(n,cash))
            w.lift_hex(x)
        self.assertNotIn(x.id,w.hexes)
        self.assertEqual(x.money,cash-price)

    def test_mercy_costs_a_dream_then_changes_risk(self):
        w,x,y = self.w,self.x,self.y
        x.odd = 'mercy'
        x.values['family'] = 65
        child = w.add(x.home,12,True,(x.id,))
        n = w.record('vow',x.id,why='master')
        a = Life(x.id,'master',n,n,w.family_weight(x,child.id)-5)
        w.current[x.id] = a
        self.assertTrue(w.call_home(x,a,child.id,self.cause,'relief'))
        e = next(e for e in w.log[1:] if e.kind=='family_call')
        self.assertFalse(e.delta['without_quirk'])
        self.assertEqual(a.status,'renounced')
        with patch.object(w,'uncertainty',return_value=0):
            risk = w.log[w.weigh(x,y,'rob',self.cause,base=.55)]
        self.assertEqual(risk.refs[e.id],'same_quirk')
        self.assertFalse(risk.delta['accept'])

    def test_grudge_needs_memory_and_the_other_side_must_agree(self):
        w,x,y = self.w,self.x,self.y
        x.odd = 'feud'
        w.wronged[x.id][y.id] = self.cause
        g = Goal(x.id,'learn',y.id,0,self.cause,1,90)
        with patch.object(w.r,'random',return_value=1):
            w.civil(x,y,g,'study',y.id,{})
        self.assertFalse(w.deferred31)
        w.forgotten[x.id,y.id] = self.cause
        x.values['knowledge'] = 55
        with patch.object(w.r,'random',return_value=0):
            w.civil(x,y,g,'study',y.id,{})
        self.assertEqual(x.master,y.id)
        self.assertFalse(w.deferred31)
