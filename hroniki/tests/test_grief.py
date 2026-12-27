"""Проверки правил на учебной карте. Восемь контрольных миров не изменяем."""
import unittest
from unittest.mock import patch

from engine.runtime import SEASON, YEAR
from modules.grief import Loss, motives, threshold
from packs.fantasy.data.arts import craftable, fits, work_powers
from packs.fantasy.data.craft_data import MATERIAL_PROPS
from tests.bench import be, beast, chooses, world


class Food(unittest.TestCase):
    def setUp(self):
        self.w=w=world(5,1)
        self.x=w.add(0,30,False)
        self.y=w.add(0,8,True,(self.x.id,))

    def test_food_never_closes_wound_and_healing_never_feeds(self):
        w,x,y=self.w,self.x,self.y
        hunger=y.food=w.record('hunger',0,loc=0,why='crop',many=[y.id])
        wound=y.hurt=w.record('wound',y.id,why='attack',injured=y.id)
        for t in w.held[x.id].values():
            t.hidden=True
        w.wonder43(x,('heal',),'find',0)
        with patch.object(w,'targets',return_value=[x.id,y.id]):
            self.assertFalse(w.help_at_hand(y,hunger,'food'))
        self.assertEqual(y.food,hunger)
        w.expose(x,y,'nourish',hunger)
        self.assertFalse(y.food)
        self.assertEqual(y.hurt,wound)
        y.food=hunger
        w.expose(x,y,'heal',wound)
        self.assertEqual(y.food,hunger)
        self.assertFalse(y.hurt)

    def test_real_order(self):
        w,x,y=self.w,self.x,self.y
        be(w,x,'miller',90)
        self.assertFalse(fits('feed',work_powers(('heal',),3)))
        self.assertTrue(fits('feed',work_powers(('nourish',),1)))
        self.assertNotIn('nourish',list(craftable(x.career.trade,90,MATERIAL_PROPS['ash'],False)))
        self.assertIn('nourish',list(craftable(x.career.trade,90,MATERIAL_PROPS['horn'],False)))
        x.food=w.record('hunger',0,loc=0,why='crop',many=[x.id])
        x.spend(x.money)
        n=w.record('drop',x.id,why='harvest',material='horn',lot=1)
        lot=w.issue('horn',x,n)
        w.gather_orders([x])
        order=w.use_for(x,lot)
        self.assertEqual(order[1:],('nourish',x.id,x.food))
        w.make(x,lot,order)
        self.assertTrue(lot.used)
        self.assertFalse(x.food)
        self.assertFalse(w.means(x,'wound'))

    def test_village_and_surplus(self):
        w,x,y=self.w,self.x,self.y
        t=w.wonder43(x,('nourish',),'find',0)
        w.might43[t.origin]=2
        y.food=w.record('hunger',0,loc=0,why='crop',many=[y.id])
        w.radiate()
        self.assertFalse(y.food)
        w.day+=SEASON
        w.stores[0]=4
        # Лёд в соседнем дворе не должен исказить опыт с избытком еды.
        w.without40.add('cold')
        w.chilled.pop(0,None)
        w.radiate()
        self.assertEqual(w.stores[0],3)
        self.assertTrue(any(e.kind=='food_spoiled' for e in w.log[1:]))
        # Второй раз за тот же год излишек уже не портит запасы.
        w.day+=SEASON
        w.radiate()
        self.assertEqual(w.stores[0],3)

    def test_meal_can_be_spoiled(self):
        w,x,y=self.w,self.x,self.y
        n=y.food=w.record('hunger',0,loc=0,why='crop',many=[y.id])
        w.status40[y.id,'rot']=SEASON,n
        w.expose(x,y,'nourish',n)
        self.assertEqual(y.food,n)
        self.assertEqual(w.log[-1].kind,'intercept')

    def test_exact_price_is_not_poverty(self):
        w,x=self.w,self.x
        x.spend(x.money)
        x.receive(w.price(x,'buy'))
        x.food=w.record('hunger',0,loc=0,why='crop',many=[x.id])
        self.assertEqual(w.budget(x),0)
        with patch.object(w,'help_at_hand') as help_now:
            w.distress_calls()
            help_now.assert_not_called()
        w.hunger_check(x.food)
        self.assertEqual((x.money,x.food),(0,0))

    def test_healing_does_not_bypass_buying_bread(self):
        w,x=self.w,self.x
        x.receive(100)
        t=w.wonder43(x,('heal',),'find',0)
        w.might43[t.origin]=3
        n=x.food=w.record('hunger',0,loc=0,why='crop',many=[x.id])
        cash=x.money
        w.hunger_check(n)
        self.assertLess(x.money,cash)
        self.assertFalse(x.food)


class Responses(unittest.TestCase):
    def setUp(self):
        self.w=w=world(5,1)
        self.y=y=w.add(0,50,False)
        self.x=x=w.add(0,20,True,(y.id,))
        self.foe=beast(w,'ghoul',0)
        x.traits=(8,9,2,9)
        x.odd=''
        x.values.update(family=100,justice=100)
        x.simple,x.ambition=True,0
        x.receive(120)

    def death(self,defence=False):
        w,y,b=self.w,self.y,self.foe
        actor,other=(y,b) if defence else (b,y)
        a=w.record('attack',actor.id,other.id,why='hunt')
        win=w.record('win',b.id,y.id,why='hunt',refs={a:'contest'})
        n=w.record('kill',b.id,y.id,why='hunt',refs={win:'blow'},dead=y.id)
        w.die(y,n,b)
        return n

    def test_strong_loss_opens_vow_and_support_against_ruler(self):
        w,x,y=self.w,self.x,self.y
        king=w.p[w.g[0].ruler]
        y.simple=False
        a=w.record('attack',y.id,king.id,why='revolt')
        self.assertFalse(w.allow_support(x,y,king,a))
        with chooses(w,'avenge'):
            case=self.death()
            w.advance(2)
        self.assertFalse(x.simple)
        self.assertEqual(x.ambition,0)
        shock=w.awakened_by[x.id]
        self.assertIn(case,w.log[shock].refs)
        self.assertTrue(w.allow_support(x,y,king,a))
        vow=w.log[w.current[x.id].vow]
        self.assertEqual(vow.why,'avenge')
        self.assertIn(shock,vow.refs)

    def test_weak_loss_preserves_ceiling(self):
        w,x=self.w,self.x
        x.values['family']=0
        x.traits=(1,0,1,0)
        self.assertGreater(threshold(0),threshold(1))
        with chooses(w,'accept'):
            case=self.death()
            w.advance(2)
        self.assertTrue(x.simple)
        self.assertNotIn(x.id,w.awakened_by)
        self.assertEqual(w.log[w.personal_losses[x.id,case].previous].why,'accept')
        g=w.aim(x,'hunt',self.foe.id,0,case,90)
        w.consider(x,'hunt',case,100,g)
        self.assertNotIn(x.id,w.current)

    def test_no_murder_when_hunter_attacks_first(self):
        w,x=self.w,self.x
        with chooses(w,'avenge','accept'):
            case=self.death(True)
            w.advance(2)
        decision=w.log[w.personal_losses[x.id,case].previous]
        self.assertEqual(decision.why,'accept')
        self.assertNotIn('avenge',decision.delta['reasons'])
        self.assertIn('break_down',decision.delta['reasons'])
        self.assertFalse(x.reports.get(('murder',self.y.id)))

    def test_training_costs_money_and_delays_revenge(self):
        w,x=self.w,self.x
        tutor=be(w,w.add(0,40,False),'guard',95)
        tutor.skills[:2]=[20,20]
        skill=w.battle_skill(x)
        before=x.skills[skill]
        with chooses(w,'train','avenge'):
            case=self.death()
            money=x.money
            w.advance(2)
            self.assertEqual(x.skills[skill],before+1)
            self.assertEqual(x.money,money-w.d.JOB_PAY)
            self.assertNotIn(x.id,w.current)
        with chooses(w,'avenge'):      # мог бы учиться и дальше, решил не ждать
            w.advance(YEAR+2)
        after=w.log[w.personal_losses[x.id,case].previous]
        self.assertEqual((after.kind,after.why),('grief_turn','avenge'))
        self.assertIn(x.school,after.refs)
        self.assertEqual(w.current[x.id].key,'avenge')

    def test_several_lessons_then_revenge(self):
        # Один урок редко уравнивает силы. Ученик вправе учиться дальше,
        # но не больше четырёх раз за жизнь, и потом всё равно может выйти.
        w,x=self.w,self.x
        tutor=be(w,w.add(0,40,False),'guard',95)
        tutor.skills[:2]=[25,25]
        x.receive(1000)
        with chooses(w,'train','avenge'):
            case=self.death()
            loss=None
            with patch.object(w,'strength',side_effect=lambda z:99 if z is self.foe else 1):
                w.advance(2)
                self.assertEqual(w.training21[x.id],1)
                for year in range(1,6):
                    w.advance(year*(YEAR+2))
                loss=w.personal_losses[x.id,case]
        lessons=[e for e in w.log[1:] if e.kind=='grief_lesson' and e.a==x.id]
        self.assertGreater(len(lessons),1)
        self.assertLessEqual(len(lessons),4)
        self.assertEqual(loss.lessons,len(lessons))
        self.assertEqual(w.log[loss.previous].why,'avenge')

    def test_preparation_and_excuse_change_motives(self):
        x=self.x
        loss=Loss(3,'killed',2,4,6,100)
        case=dict(danger=True,dependent=False,alone=False,poor=False)
        raw=motives(x,loss,**case)
        self.assertLess(motives(x,loss,**case,excused=True)['blame'],raw['blame'])
        loss.lessons=1
        self.assertGreater(motives(x,loss,**case)['avenge'],raw['avenge'])

    def test_broken_person_decides_again(self):
        w,x=self.w,self.x
        with chooses(w,'break_down','accept'):
            case=self.death()
            w.advance(SEASON+5)
        last=w.log[w.personal_losses[x.id,case].previous]
        self.assertEqual((last.kind,last.why),('grief_turn','accept'))
        before=next(n for n,role in last.refs.items() if role=='previous')
        self.assertEqual(w.log[before].why,'break_down')

    def test_care_changes_guardianship(self):
        w,x,y=self.w,self.x,self.y
        little=w.add(0,6,False,(y.id,))
        cash=little.money
        with chooses(w,'care'):
            self.death()
            w.advance(2)
        self.assertIn(x.id,w.guards_of[little.id])
        self.assertGreater(little.money,cash)
        self.assertIn(little.id,w.dependents[x.id])

    def test_hunger_and_home_are_checked_after_recording(self):
        w,x=self.w,self.x
        x.spend(x.money)
        child=w.add(0,7,True,(x.id,))
        child.spend(child.money)
        n=child.food=w.record('hunger',0,loc=0,why='crop',many=[child.id])
        with chooses(w,'accept'):
            w.family_shortage(n)
            roof=w.record('roof_lost',x.id,why='fire',loc=0,many=[x.id],house=w.room[x.id])
            w.displaced[x.id]=roof
            w.advance(1)
        seen=[e.delta['source'] for e in w.log[1:] if e.kind=='grief' and e.a==x.id]
        self.assertEqual(seen,[n,roof])

    def test_new_evidence_changes_suspect_without_repeating_loss(self):
        loss=Loss(3,'killed',2,4,6,55)
        self.assertFalse(loss.learn(5,7,40))
        self.assertEqual(loss.suspect,6)
        self.assertTrue(loss.learn(6,7,90))
        self.assertEqual((loss.source,loss.suspect,loss.evidence),(3,7,6))

    def test_changed_story_stops_old_revenge(self):
        w,x,y=self.w,self.x,self.y
        other=be(w,w.add(0,41,False),'guard')
        # Только молва. Близкий знает имя из сообщения, не из поля actual.
        with patch.object(w,'murder_news'):
            case=self.death()
        from packs.fantasy.telling.tidings import Message
        with chooses(w,'avenge'):
            w.hear(x,Message(case,'rumor',0,x.id,x.clan,other.id,other.id,last=case))
            w.advance(2)
            wrong=next(g for g in x.goals if g.key=='avenge')
            self.assertEqual(wrong.b,other.id)
            w.hear(x,Message(case,'witness',0,x.id,x.clan,self.foe.id,x.id,last=case))
            w.advance(4)
        self.assertTrue(wrong.cancelled)
        self.assertEqual(w.personal_losses[x.id,case].suspect,self.foe.id)
        self.assertTrue(any(g.key=='avenge' and g.b==self.foe.id for g in x.goals))
        self.assertEqual(sum(e.kind=='turning_point' and e.a==x.id for e in w.log[1:]),1)

    def test_blame_requires_an_actual_refusal(self):
        w,x=self.w,self.x
        h=be(w,w.add(0,34,True),'guard',99)
        h.skills[:2]=[25,25]
        x.friends[h.id]=1
        with chooses(w,'blame','ask','refuse'):
            case=self.death()
            w.advance(3)
        last=w.log[w.personal_losses[x.id,case].previous]
        self.assertEqual(last.why,'blame')
        refusal=next(w.log[n] for n,r in last.refs.items() if r=='refusal')
        self.assertEqual((refusal.kind,refusal.why),('grief_help','refused'))
        self.assertIn(refusal.a,x.enemies)

    def test_work_lost_until_next_season(self):
        w,x=self.w,self.x
        be(w,x,'miller')
        self.assertTrue(w.can_work(x))
        with chooses(w,'break_down'):
            self.death()
            w.advance(2)
        self.assertFalse(w.can_work(x))
        w.advance(SEASON+2)
        self.assertTrue(w.can_work(x))

    def test_no_trial_for_a_beast_under_a_truth_spell(self):
        # В основном мире у зверя поля taboo вообще нет.
        w=self.w
        self.assertFalse(hasattr(self.foe,'taboo'))
        old=w.ban
        with patch.object(w,'ban',side_effect=lambda i,k:1 if i==self.foe.id and k=='lie' else old(i,k)):
            self.death()
        self.assertNotIn('taboo',vars(self.foe))


class Medicine(unittest.TestCase):
    def test_old_epidemic_is_less_urgent(self):
        """Мастер помнит мор двенадцать лет, но ценит запас всё меньше."""
        w=world(5,1)
        x=be(w,w.add(0,40,False),'healer',90)
        w.outbreaks[x.home]=w.record('plague',0,loc=x.home,many=[x.id],why='illness',sick=1)
        w.wards.pop(x.home,None)
        lot=w.issue('horn',x,w.record('drop',x.id,why='harvest',material='horn',lot=1))
        value=lambda:max((r[0] for r in w.orders_for(x,lot,('remedy',))),default=0)
        fresh=value()
        w.day+=6*YEAR
        self.assertAlmostEqual(value(),fresh/2,delta=1)
        w.day+=6*YEAR
        self.assertEqual(value(),0)
