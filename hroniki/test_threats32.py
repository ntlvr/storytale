"""Деньги, пленные и потерянные дни должны совпадать с решениями."""
from unittest import TestCase
from unittest.mock import patch
from packs.fantasy.courage21 import world


class ThreatTests(TestCase):
    def setUp(self):
        self.w = w = world(7,3,32)
        self.x = w.p[w.wyrm]
        self.troll = next(w.p[i] for i in w.dangers if w.p[i].beast=='troll')
        self.z = z = w.add(self.x.home,35,True)
        z.odd = 'home'
        z.intellect = 3
        z.traits = (1,7,2,2)
        z.fear = 'alone'
        z.receive(2000)

    def test_full_payment_protects_everyone_from_automatic_capture(self):
        w,x,z = self.w,self.x,self.z
        cash = x.money,z.money
        with patch.object(w,'pressure32',return_value=95):
            w.tribute(x)
        demand = next(e for e in w.log[1:] if e.kind=='threat_demand')
        answer = next(e for e in w.log[1:] if e.kind=='threat_reply')
        paid = next(e for e in w.log[1:] if e.kind=='peril' and e.why=='tribute')
        price = demand.delta['price']
        self.assertEqual(answer.why,'yield')
        self.assertEqual(paid.refs[answer.id],'trigger')
        self.assertEqual((x.money,z.money),(cash[0]+price,cash[1]-price))
        self.assertFalse(w.guarding(x))
        w._observe_epics()
        self.assertEqual(w.last_tithe,paid.id)
        before = len(w.log)
        w.tribute_free.add(x.home)
        w.tribute(x)
        self.assertEqual(before,len(w.log))

    def test_force_needs_a_real_victory_to_take_a_captive(self):
        w,x,z = self.w,self.x,self.z
        z.odd = 'rebel'
        z.traits = (9,1,9,8)
        cash = x.money,z.money
        with patch.object(w,'pressure32',return_value=60), patch.object(w.woods,'random',side_effect=[0.,.99]):
            w.tribute(x)
        fight = next(e for e in w.log[1:] if e.kind=='win' and e.why=='enforce')
        self.assertEqual(fight.a,x.id)
        self.assertEqual(z.prisoner,x.id)
        self.assertEqual(w.log[z.capture].kind,'capture')
        self.assertEqual((x.money,z.money),cash)
        self.assertTrue(w.last_tithe)

    def test_strong_opponent_can_expose_bluff_and_remember_it(self):
        w,x,z = self.w,self.x,self.z
        cash = x.money,z.money
        with patch.object(w,'pressure32',return_value=5):
            w.tribute(x)
        proof = w.called_bluff32[z.id,x.id]
        self.assertEqual(w.log[proof].kind,'threat_exposed')
        self.assertFalse(w.guarding(x))
        self.assertEqual((x.money,z.money),cash)
        with patch.object(w,'pressure32',return_value=38):
            w.tribute(x)
        replies = [e for e in w.log[1:] if e.kind=='threat_reply']
        self.assertEqual(replies[-1].refs[proof],'bluff')
        self.assertEqual(replies[-1].delta['resolve'],replies[0].delta['resolve']+20)

    def test_ransom_answer_alone_neither_pays_nor_releases(self):
        w,x,z = self.w,self.x,self.z
        child = w.add(x.home,20,False,(z.id,))
        n = w.record('capture',x.id,child.id,why='tribute',prisoner=child.id)
        w.captive(x,child,n)
        cash = z.money
        affordable = w.reply32(x,z,n,95,price=cash//2,ward=child.id)
        expensive = w.reply32(x,z,n,95,price=cash+1,ward=child.id)
        self.assertEqual((w.log[affordable].why,w.log[expensive].why),('yield','refuse'))
        self.assertEqual((child.prisoner,z.money),(x.id,cash))

    def test_real_detour_costs_time_and_an_open_bridge_costs_nothing(self):
        w,x = self.w,self.troll
        z = w.add(x.home,35,False)
        z.odd = 'gold'
        z.intellect = 1
        z.traits = (9,1,9,1)
        z.fear = 'alone'
        z.receive(200)
        dest = w.s[x.home].links[0]
        with patch.object(w,'pressure32',return_value=50):
            self.assertTrue(w.depart(z,dest,'roam'))
        trip = w.trips[z.id]
        a,b = trip.route[:2]
        delay = next(e for e in w.log[1:] if e.kind=='peril' and e.why=='detour')
        self.assertEqual(trip.pending,w.day+w.days(a,b,trip.mode,w.day)+delay.delta['days'])
        w.bridges[a] = delay.id
        count = len(w.log)
        self.assertEqual(w.crossing(a,b,'foot',z),0)
        self.assertEqual(len(w.log),count)

    def test_a_caught_liar_cannot_repeat_the_excuse(self):
        w,x = self.w,self.troll
        z = w.add(x.home,35,False)
        z.intellect,z.charm,z.skills[2],z.taboo = 6,1,1,''
        z.spend(z.money)
        dest = w.s[x.home].links[0]
        with patch.object(w,'pressure32',return_value=85):
            day1 = w.toll32(x,z,dest)
            day2 = w.toll32(x,z,dest)
        replies = [e for e in w.log[1:] if e.kind=='threat_reply']
        self.assertEqual([r.why for r in replies],['lie','flee'])
        self.assertEqual(w.log[w.wronged[x.id][z.id]].why,'caught')
        self.assertEqual(day1,day2+1)

    def test_family_covers_only_the_shortfall(self):
        w,x,z = self.w,self.x,self.z
        h = w.add(z.home,20,False,(z.id,))
        h.traits = (4,9,1,3)
        z.spend(z.money-160)
        h.spend(h.money)
        h.receive(100)
        cash = x.money,h.money
        with patch.object(w,'targets',return_value=[z.id,h.id]), patch.object(w,'pressure32',return_value=95):
            w.tribute(x)
        gift = w.log[w.debts29[z.id][h.id]]
        self.assertEqual((gift.kind,gift.delta['amount']),('tribute_help',10))
        self.assertEqual((z.money,h.money,x.money),(0,cash[1]-10,cash[0]+170))

    def test_accepted_bargain_charges_only_the_agreed_price(self):
        w,x = self.w,self.troll
        w.dangers[x.id].level = 4
        x.traits = (3,8,2,9)
        x.hero.quirk = 'lavish'
        z = w.add(x.home,35,False)
        z.traits = (9,1,9,4)
        z.odd,z.fear,z.taboo,z.intellect = 'home','alone','truth',8
        z.receive(200)
        cash = x.money,z.money
        with patch.object(w,'pressure32',return_value=75):
            self.assertEqual(w.toll32(x,z,w.s[x.home].links[0]),0)
        deal = next(e for e in w.log[1:] if e.kind=='beast_bargain')
        self.assertEqual(deal.why,'accept')
        self.assertEqual((x.money,z.money),(cash[0]+2,cash[1]-2))

    def test_friendship_changes_the_target_but_is_not_a_general_peace(self):
        w,x,z = self.w,self.x,self.z
        other = w.add(z.home,27,True)
        other.receive(1000)
        other.traits = (1,1,1,1)
        h = w.habits30[x.id]
        h.people[z.id] = 5
        h.personal[z.id] = w.record('beast_habit',x.id,z.id,why='company')
        cash = z.money,other.money
        with patch.object(w,'pressure32',return_value=95):
            w.tribute(x)
        spared = next(e for e in w.log[1:] if e.kind=='threat_spared')
        demand = next(e for e in w.log[1:] if e.kind=='threat_demand')
        self.assertEqual(spared.refs[h.personal[z.id]],'memory')
        self.assertEqual(demand.refs[spared.id],'exemption')
        self.assertEqual((spared.b,spared.c,demand.b),(z.id,other.id,other.id))
        self.assertEqual(z.money,cash[0])
        self.assertLess(other.money,cash[1])

    def test_troll_exempts_its_friend_only(self):
        w,x = self.w,self.troll
        z,other = w.add(x.home,25,True),w.add(x.home,25,False)
        dest = w.s[x.home].links[0]
        h = w.habits30[x.id]
        h.people[z.id] = 5
        h.personal[z.id] = w.record('beast_habit',x.id,z.id,why='company')
        self.assertEqual(w.toll32(x,z,dest),0)
        self.assertEqual(w.log[-1].kind,'threat_spared')
        self.assertFalse(w.peace(x))
        w.toll32(x,other,dest)
        demands = [e.b for e in w.log[1:] if e.kind=='threat_demand']
        self.assertEqual(demands,[other.id])

    def test_repeated_demands_remember_only_real_payments_of_this_person(self):
        from engine.runtime import YEAR
        w,x,z = self.w,self.x,self.z
        z.traits = (7,4,6,1)
        other = w.add(x.home,30,True)
        with patch.object(w,'pressure32',return_value=95):
            w.tribute(x)
            w.tribute(x)
        first,second = [e for e in w.log[1:] if e.kind=='threat_demand']
        proof = next(e.id for e in w.log[1:] if e.kind=='peril' and e.why=='tribute')
        self.assertEqual(second.refs[proof],'paid')
        self.assertGreater(second.delta['price'],first.delta['price'])
        answers = [e for e in w.log[1:] if e.kind=='threat_reply']
        self.assertGreater(answers[1].delta['resolve'],answers[0].delta['resolve'])
        self.assertFalse(w.recent_dues32(x,other))
        w.day += 9*YEAR
        self.assertFalse(w.recent_dues32(x,z))
