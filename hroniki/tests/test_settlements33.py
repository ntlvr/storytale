"""Мир 33. Решение, дорога и последствия остаются разными событиями."""
from unittest import TestCase
from unittest.mock import patch
from tests.bench import be,world
from packs.fantasy.people.reasons import link


class World33(TestCase):
    def setUp(self):
        self.w=w=world(12,3)
        self.x=w.p[w.wyrm]
        self.loc=self.x.home
        self.g=w.g[w.s[self.loc].group]

    def events(self,k):
        return [e for e in self.w.log[1:] if e.kind==k]

    def bond(self,x):
        w=self.w
        y=w.add(x.home,34,False)
        y.traits=(6,2,3,9)
        y.values['justice']=90
        y.odd='home'
        y.receive(1000)
        h=w.habits30[x.id]
        n=w.record('beast_habit',x.id,y.id,why='fame',favourite=y.id)
        h.personal[y.id]=n
        h.people[y.id]=4
        h.favourite=y.id
        x.traits=(9,8,6,9)
        return y,n

    def test_troll_pass_is_for_one_journey(self):
        w=self.w
        t=next(w.p[i] for i in w.dangers if w.p[i].beast=='troll')
        y,n=self.bond(t)
        self.assertFalse(w.care31(t,y,n))
        self.assertFalse(w.active_guard(y))
        self.assertTrue(w.depart(y,w.s[t.home].links[0],'roam'))
        proof,=self.events('friend_pass')
        request,=self.events('friend_request')
        self.assertEqual(link(request,'memory'),n)
        self.assertEqual(link(request,'need'),link(proof,'road'))
        self.assertEqual(w.trips[y.id].refs[proof.id],'access')
        self.assertFalse(w.request33(t,y,'passage',link(proof,'road'),road=True))

    def test_refusal_and_forgetting(self):
        w,x=self.w,self.x
        y,m=self.bond(x)
        x.traits=(9,1,6,9)
        w.habits30[x.id].people[y.id]=1
        n=w.record('depart',y.id,why='roam')
        self.assertFalse(w.request33(x,y,'passage',n,price=20))
        self.assertEqual(self.events('friend_answer')[-1].why,'refuse')
        w.forgotten[y.id,x.id]=m
        self.assertFalse(w.acquaintance33(x,y))

    def test_no_secret_theft_or_second_punishment(self):
        w,x=self.w,self.x
        y,m=self.bond(x)
        z=w.add(x.home,36,True)
        n=w.record('work',z.id,y.id,why='theft',profession='thief',stolen=40)
        y.enemies[z.id]=n
        self.assertFalse(w.redress33(x,y))
        attack=w.record('attack',z.id,y.id,why='avenge')
        y.enemies[z.id]=attack
        self.assertTrue(w.redress33(x,y))
        ask,=self.events('friend_request')
        self.assertEqual((link(ask,'need'),ask.c),(attack,z.id))
        order,=self.events('punishment')
        self.assertEqual(link(self.events('attack')[-1],'motive'),order.id)
        self.assertFalse(w.redress33(x,y))

    def test_rival_has_time_to_leave(self):
        w,x=self.w,self.x
        y,_=self.bond(x)
        dest=w.s[x.home].links[0]
        z=w.add(dest,36,True)
        y.enemies[z.id]=w.record('attack',z.id,y.id,why='avenge',loc=dest)
        self.assertTrue(w.redress33(x,y))
        w.move(z,x.home,0)
        w.advance(20)
        self.assertTrue(self.events('friend_miss'))
        self.assertFalse(self.events('punishment'))

    def burn(self):
        w,x=self.w,self.x
        incident=w.record('attack',x.id,why='enforce',loc=self.loc)
        n=w.record('fury',x.id,why='refusal',refs={incident:'incident'},loc=self.loc)
        w.ravage33(x,n,'fire',100)
        return self.events('devastation')[-1]

    def test_absentee_loses_roof_but_is_not_wounded(self):
        w=self.w
        self.assertEqual(len(set(w.room33.values())),125)
        y=next(y for y in w.p.values() if not y.beast and y.domicile==self.loc)
        house=w.room33[y.id]
        w.move(y,self.g.seat,0)
        self.assertEqual(w.room33[y.id],house)
        p=w.provinces[self.loc]
        dead=w.flows['died']
        e=self.burn()
        self.assertEqual((p.grain,p.money,w.stores[self.loc],e.delta['after']),(0,0,0,0))
        self.assertEqual(w.flows['died']-dead,e.delta['loss'])
        self.assertEqual(w.displaced33[y.id],w.houses33[house].broken)
        self.assertFalse(y.hurt)
        self.assertTrue(all(k in w.closed33 for k in w.shops33 if k[0]==self.loc))

    def test_repair_uses_treasury_and_rehouses_family(self):
        w,g=self.w,self.g
        self.burn()
        w.advance(30)
        g.treasury=0
        w.advance(90)
        self.assertFalse(self.events('rebuilt'))
        g.treasury=10000
        w.advance(12*90)
        self.assertEqual(g.treasury,10000-sum(e.delta['paid'] for e in self.events('rebuilt')))
        self.assertFalse(w.closed33)
        self.assertFalse(w.displaced33)
        self.assertEqual(len(self.events('rebuilt')),len(self.events('roof_lost'))+len(self.events('shop_lost')))

    def test_no_army_before_the_messenger(self):
        w=self.w
        self.burn()
        delay=self.events('distress')[0].delta['days']
        w.advance(delay-1)
        self.assertFalse(self.events('relief_march'))
        w.advance(delay)
        march,=self.events('relief_march')
        self.assertFalse(self.events('relief_battle'))
        w.move(self.x,self.g.seat,0)
        w.advance(delay+march.delta['days'])
        self.assertTrue(self.events('relief_miss'))
        self.assertFalse(self.events('relief_battle'))
        self.assertFalse(w.marches33)

    def test_losing_army_calls_neighbours(self):
        w=self.w
        self.burn()
        with patch.object(w.siege_rng,'random',return_value=.9999):
            w.advance(15)
        fight,=self.events('relief_battle')
        self.assertEqual(fight.why,'defeat')
        self.assertGreater(fight.delta['loss'],0)
        self.assertTrue(self.events('relief_appeal'))
        self.assertTrue(self.x.alive)

    def test_absent_attacker_cannot_destroy_village(self):
        w,x=self.w,self.x
        n=w.record('attack',x.id,why='enforce')
        w.move(x,self.g.seat,0)
        w.outburst33(x,n,'refusal')
        self.assertFalse(self.events('devastation'))

    def test_invader_needs_an_army_and_relieved_village_stays_in_ruins(self):
        from packs.fantasy.places.front import Power
        w=self.w
        g=w.g[0]
        a=w.p[g.ruler]
        a.traits=(8,1,9,9)
        p=w.provinces[self.loc]
        n=w.record('attack',a.id,why='hunt')
        u=w.muster(g,n,800)
        d=w.powers[a.id]=Power(a.id,'power',n,n,'power',g.seat,campaign=n,army=u)
        self.assertEqual(w.source33(a,self.loc),('',0))
        u.loc=self.loc
        w.occupy23(d,p,n)
        with patch.object(w.field_rng,'random',return_value=.001):
            w.advance(30)
        e,=self.events('devastation')
        self.assertEqual((e.why,e.delta['after']),('siege',0))
        self.assertTrue(self.events('field_battle'))
        self.assertEqual(p.master,0)
        self.assertNotIn(self.loc,d.lands)
        self.assertEqual(p.ruins,100)
        self.assertTrue(self.events('liberation'))

    def test_builder_can_come_from_second_village_and_get_travel_refund(self):
        w=self.w
        self.burn()
        for y in w.p.values():
            if not y.beast and y.career.trade in ('stone','timber') and y.clan==self.g.id:
                y.blocked=100
        x=be(w,w.add(self.g.seat,35,False),'mason')
        x.simple=False
        x.receive(1000)
        away=next(s for s,v in w.s.items() if v.group==self.g.id and s!=self.loc and s!=x.home)
        w.move(x,away,0)
        w.advance(450)
        self.assertFalse(self.events('rebuilt'))
        w.advance(540)
        repair,=self.events('rebuilt')
        journey=w.log[link(repair,'journey')]
        self.assertEqual(journey.kind,'depart')
        self.assertLess(journey.day,repair.day)
        self.assertEqual(repair.a,x.id)
        self.assertEqual(repair.delta['paid'],journey.delta['paid']+3*w.d.JOB_PAY)
        self.assertEqual(x.home,away)
