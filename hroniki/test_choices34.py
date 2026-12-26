"""Проверки последней правки мира. Не заменяем броски боя и опасности."""
from unittest import TestCase
from types import SimpleNamespace
from engine.model import Life
from engine.runtime import YEAR
from packs.fantasy.courage21 import world
from packs.fantasy.people27 import link
from lives26 import revenge_text


class Decisions34(TestCase):
    def setUp(self):
        self.w=w=world(12,4,34)
        self.beast=b=w.p[w.wyrm]
        self.x=x=w.add(b.home,32,False)
        self.z=w.add(b.home,37,True)
        self.child=w.add(b.home,14,False,(x.id,))
        self.start=w.record('wish',x.id,why='family')

    def events(self,kind):
        return [e for e in self.w.log[1:] if e.kind==kind]

    def test_same_claim_does_not_reroll(self):
        w,x,b=self.w,self.x,self.beast
        x.traits=(0,9,4,0)
        x.values['justice']=20
        w.personal[b.id][x.id]=self.start
        w.personal_turn(None,b,b.home,self.start)
        r,=self.events('first_claim')
        self.assertEqual(r.why,'decline')
        before=w.caution.getstate()
        w.personal_turn(None,b,b.home,w.record('wish',x.id,why='glory'))
        self.assertEqual(before,w.caution.getstate())
        self.assertEqual(len(self.events('first_claim')),1)
        w.training21[x.id]+=1
        w.personal_turn(None,b,b.home,self.start)
        self.assertEqual(len(self.events('first_claim')),2)

    def test_tribute_is_paid_before_hiring(self):
        w,x,b=self.w,self.x,self.beast
        x.traits=(0,9,4,8)
        x.values['justice']=90
        w.personal[b.id][x.id]=self.start
        x.receive(100)
        before=x.money
        w.personal_turn(None,b,b.home,self.start)
        self.assertEqual(x.money,before)
        x.spend(before)
        w.advance(1)
        self.assertFalse(any(e.why=='hire' for e in self.events('rethink')))

    def test_payment_remembers_actual_ward(self):
        w,x=self.w,self.x
        n=w.record('vow',x.id,self.z.id,self.child.id,why='save')
        a=Life(x.id,'save',n,n,100)
        a.failures=6
        pact=w.tempt(x,a)
        self.assertEqual(w.log[pact].delta['price'],'memory')
        w.day+=YEAR
        w.collect_sight(x,pact)
        self.assertIn((x.id,self.child.id),w.forgotten)
        self.assertNotIn((x.id,self.z.id),w.forgotten)

    def test_price_depends_on_means(self):
        w,x=self.w,self.x
        n=w.record('vow',x.id,self.z.id,why='revolt')
        a=Life(x.id,'revolt',n,n,100)
        x.odd='crowd'
        self.assertEqual(w.price34(x,a,False),'shadow')
        w.scars.setdefault(x.id,{})['shadow']=self.start
        self.assertNotEqual(w.price34(x,a,False),'shadow')

    def test_dead_borrower_leaves_real_bill(self):
        w,x,y,z=self.w,self.x,self.child,self.z
        x.receive(100)
        past=dict(death=self.start,killer=0,grudges={},loans={z.id:(5,self.start)},secret=0)
        before=x.money,z.money
        w.cost34(x,self.beast,y,past,self.start,self.start)
        price,=self.events('return_cost')
        self.assertEqual((price.why,price.c),('arrears',z.id))
        self.assertEqual((x.money,z.money),(before[0]-5,before[1]+5))

    def test_inherited_obligation_changes_choice_and_forgetting_removes_it(self):
        w,x,z=self.w,self.x,self.z
        x.traits=(5,9,4,3)
        proof=w.record('old_obligation',x.id,z.id,self.child.id,why='inherit',refs={self.start:'service'})
        w.debts29[x.id][z.id]=proof
        g=SimpleNamespace(start=self.start,c=0)
        proposals=[(40,'work',0,g),(30,'marry',z.id,g)]
        self.assertEqual(w.preferred34(x,proposals)[1],'marry')
        event,=self.events('remembered_choice')
        self.assertTrue(event.delta['changed_by_past'])
        self.assertEqual(link(event,'obligation'),proof)
        w.forgotten[x.id,z.id]=proof
        self.assertEqual(w.preferred34(x,proposals)[1],'work')

    def test_obstacle_is_recorded_once_and_points_to_murder(self):
        w,x,z=self.w,self.x,self.z
        n=w.record('kill',z.id,self.child.id,why='avenge')
        w.obstruction34(x.id,n,'prisoner',proof=self.start)
        w.obstruction34(x.id,n,'prisoner',proof=self.start)
        e,=self.events('justice_blocked')
        self.assertEqual((link(e,'fact'),link(e,'obstacle'),e.b),(n,self.start,0))

    def test_rescue_tempts_without_forcing_a_fall(self):
        w,x,z,y=self.w,self.x,self.z,self.child
        self.assertTrue(w._admit(x,'paladin',self.start))
        x.traits=(9,9,3,2)
        cell=w.record('capture',z.id,y.id,why='hunt',prisoner=y.id)
        w.captive(z,y,cell)
        g=next((g for g in x.goals if g.key=='save'),None) or w.aim(x,'save',z.id,y.id,cell,90)
        a=w.record('attack',x.id,z.id,y.id,why='save')
        n=w.record('win',x.id,z.id,why='save',refs={a:'contest'})
        w.reward(x,z,g,'save',n)
        e,=self.events('oath_choice')
        self.assertIn('kin',e.delta['scores'])
        self.assertTrue(x.hero.oath)
        self.assertFalse(y.prisoner)

    def test_old_character_uses_same_estimate_and_no_new_draw(self):
        w,x,z=self.w,self.x,self.z
        x.traits=(2,9,2,4)
        x.fear='alone'
        x.odd='home'
        before=w.caution.getstate()
        estimate=.60
        self.assertGreater(w.resolve_limit(x,z,'duel',0,.64-.027*x.traits[0],{}),estimate)
        self.assertTrue(w.former_choice(x,z,'duel',0,[],estimate,'',dict(trait=0,before=4)))
        self.assertEqual(x.traits[0],2)
        self.assertEqual(before,w.caution.getstate())

    def test_warning_does_not_break_truce(self):
        w,x,z,b=self.w,self.x,self.z,self.beast
        n=w.record('beast_habit',b.id,x.id,why='fame',favourite=x.id)
        h=w.habits30[b.id]
        h.people[x.id]=4
        h.personal[x.id]=n
        b.traits=(9,8,6,9)
        peace=w.record('wish',x.id,why='peace',until=YEAR)
        w.grants[b.id]=peace
        z.traits=(9,2,3,2)
        theft=w.record('work',z.id,x.id,why='theft',profession='thief',stolen=0)
        answer=w.request33(b,x,'punish',theft,z.id)
        self.assertTrue(answer)
        w.punish33(b,z,answer)
        self.assertTrue(self.events('friend_warning'))
        self.assertFalse(self.events('punishment'))
        self.assertEqual(w.peace(b),peace)

    def test_self_defence_is_not_own_death(self):
        e=SimpleNamespace(a=self.x.id,id=self.start)
        decision=SimpleNamespace(kind='judgement',c=e.a)
        self.assertEqual(revenge_text(self.w,e,decision,None),' в отместку за нападение на себя')

    def test_aid_repays_inherited_favour_without_reverse_debt(self):
        w,x,z=self.w,self.x,self.z
        old=w.record('old_obligation',x.id,z.id,self.child.id,why='inherit',refs={self.start:'service'})
        w.debts29[x.id][z.id]=old
        attack=w.record('attack',z.id,self.beast.id,why='hunt')
        aid=w.record('aid',x.id,z.id,self.beast.id,why='bond',refs={attack:'contest'},side=z.id)
        self.assertEqual(w.log[aid].delta['obligation'],old)
        self.assertNotIn(x.id,w.debts29[z.id])
        self.assertNotIn(z.id,w.debts29[x.id])

    def test_no_work_no_service_credit(self):
        from packs.fantasy.arcana import Risen
        w,x,y,z=self.w,self.x,self.child,self.z
        body=Risen(y.id,z.id,z.home,self.start,'food',35,3)
        w.risen[y.id]=body
        price=w.service34[y.id]=w.record('return_cost',x.id,y.id,z.id,why='service')
        w.release_body(y.id,self.start,'owner')
        end,=self.events('service_due')
        self.assertEqual((end.why,end.delta['shifts'],link(end,'cost')),('owner',0,price))
        self.assertNotIn(y.id,w.service34)

    def test_risk_of_captivity_is_based_on_actual_previous_capture(self):
        w,x,z=self.w,self.x,self.z
        self.assertTrue(w._admit(x,'paladin',self.start))
        x.traits=(9,9,1,1)
        x.fear='cell'
        w.record('capture',z.id,x.id,why='hunt',prisoner=x.id)
        a=w.record('attack',z.id,x.id,why='rob')
        n=w.record('win',x.id,z.id,why='rob',refs={a:'contest'})
        self.assertTrue(w.keep_oath(x,z,n,'rob'))
        scores=self.events('oath_choice')[-1].delta['scores']
        self.assertIn('fear',scores)
        self.assertIn('revenge',scores)
        self.assertTrue(x.hero.oath)

    def test_false_suspect_is_preserved_in_blocked_case(self):
        from packs.fantasy.tidings import Message
        w,x,z,b=self.w,self.x,self.z,self.child
        wrong=w.add(x.home,24,False)
        attack=w.record('attack',z.id,b.id,why='avenge')
        fight=w.record('win',z.id,b.id,why='avenge',refs={attack:'contest'})
        n=w.record('kill',z.id,b.id,why='avenge',refs={fight:'blow'})
        w.hear(x,Message(n,'rumor',x.home,x.id,x.clan,wrong.id,z.id,n))
        x.prisoner=z.id
        x.capture=w.record('capture',z.id,x.id,why='hunt',prisoner=x.id)
        w.day=90
        w.t=1
        w.life_month()
        blocked=next(e for e in self.events('justice_blocked') if e.a==x.id)
        self.assertEqual((blocked.b,blocked.why,link(blocked,'fact')),(wrong.id,'prisoner',n))
