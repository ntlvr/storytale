"""Вход в профессию, потеря, возврат, время и независимость знания."""
import unittest
from unittest.mock import patch

from engine.model import Goal
from engine.runtime import YEAR
from packs.fantasy.arts import Need, Offer, SPELLS
from packs.fantasy.courage21 import world
from packs.fantasy.russian import Reader
from packs.fantasy.vocations26 import JOBS
from packs.fantasy.work26 import watch_work
from packs.fantasy.custody26 import watch_custody
from run import digest


class Professions(unittest.TestCase):
    def setUp(self):
        self.w = world(5, 1, 26)

    def adult(self,key,loc=0):
        with patch.object(self.w,'entry_job',return_value=JOBS[key]):
            x=self.w.add(loc,32,False)
        x.receive(200)
        return x

    def year(self):
        self.w.day+=YEAR
        self.w.t+=4

    def study(self,x,y):
        w=self.w
        self.assertTrue(w.apprentice(x,y,'study'))
        self.year()
        self.assertTrue(w.graduate(x,w.lessons[x.id]))
        self.assertEqual(w.profession(x),w.profession(y))

    def test_first_job_needs_age_and_real_teacher(self):
        w=self.w
        a,b=self.adult('mage'),self.adult('cook')
        child=w.add(0,0,False,(a.id,b.id))
        self.assertEqual((w.profession(child),child.hero.path),('novice',''))
        self.assertFalse(w.apprentice(child,a,'first'))
        w.day,w.t=13*YEAR,52
        self.assertTrue(w.apprentice(child,b,'first'))
        self.year()
        self.assertFalse(w.graduate(child,w.lessons[child.id]))
        self.year()
        self.assertTrue(w.graduate(child,w.lessons[child.id]))
        self.assertEqual(w.profession(child),'cook')
        self.assertFalse(w.can_bind(child))
        self.assertFalse(list(w.person_gifts(child)))

    def test_local_training_requires_two_failed_years_and_available_teacher(self):
        w=self.w
        x,y=self.adult('hunter'),self.adult('cook')
        x.spend(x.money)
        def missed():
            return w.record('no_trip',x.id,why='shift',reason='supplies',cost=5,dest=1)
        missed()
        self.assertFalse(w.apprentice(x,y,'local',missed()))
        self.year()
        missed()
        w.record('work',x.id,why='year',gain=1)
        prev=missed()
        self.assertFalse(w.apprentice(x,y,'local',prev))
        self.year()
        cause=missed()
        n=w.apprentice(x,y,'local',cause)
        self.assertEqual(w.log[n].delta['fee'],0)
        self.assertEqual(w.log[n].refs[prev],'earlier')
        self.assertEqual(w.log[n].refs[cause],'cause')
        self.assertFalse(w.graduate(x,w.lessons[x.id]))
        self.year()
        self.assertTrue(w.graduate(x,w.lessons[x.id]))
        self.assertNotIn(x.id,w.missed_years)
        self.assertEqual(w.profession(x),'cook')

    def test_captivity_interrupts_learning_for_both_parties(self):
        for pupil in (False,True):
            w=self.w
            y,x,z=self.adult('smith'),self.adult('cook'),self.adult('hunter')
            n=w.apprentice(x,y,'study')
            who=x if pupil else y
            self.assertTrue(n)
            m=w.record('capture',z.id,who.id,why='raid',prisoner=who.id)
            w.captive(z,who,m)
            self.year()
            w.release(who,m)
            self.assertNotIn(x.id,w.lessons)
            self.assertEqual(w.profession(x),'cook')

    def test_teacher_who_changes_job_cannot_graduate_pupil(self):
        w=self.w
        x,y,z=self.adult('cook'),self.adult('thief'),self.adult('healer')
        w.apprentice(x,y,'study')
        self.study(y,z)
        self.assertFalse(w.graduate(x,w.lessons[x.id]))
        self.assertEqual(w.profession(x),'cook')

    def test_mage_cannot_lend_new_trade_experience_or_cast_by_holding_staff(self):
        w=self.w
        x,y=self.adult('mage'),self.adult('cook')
        before=w.record('wish',x.id,why='rich')
        x.career.rank=96
        old=x.skills[:2]
        self.study(x,y)
        self.assertEqual((x.career.rank,x.hero.path),(5,''))
        self.assertEqual(w.damage_type(x),'physical')
        self.assertEqual(w.strike(x,y)['damage'],'physical')
        w.practice(x,x.home)
        self.assertEqual(x.learned['mage'][0].rank,96)
        self.assertEqual(w.job_at(x,before),JOBS['mage'])
        self.assertEqual(Reader(w).role(x.id,0,before),'маг')
        self.assertEqual(Reader(w).role(x.id,0,len(w.log)-1),'повар')
        # A new graduate cannot accidentally abandon the new trade via a
        # stale bid. A charmed object does not count as using the old craft.
        def spells_now():
            return [o for o in w.person_gifts(x) if o.kind in SPELLS and o.cost]
        self.assertFalse(spells_now())
        stale=Offer(x.id,x.id,'force',{'force':5},cost=w.d.JOB_PAY)
        funds=x.money
        self.assertIs(w.execute_work(w.s[x.home],Need('mine',50),[stale],stale.powers,55,{}),False)
        self.assertEqual(x.money,funds)
        free=Offer(x.id,x.id,'runes',{'ward':3},name='оберег')
        item_use=w.execute_work(w.s[x.home],Need('guard',60,y.id),[free],free.powers,55,{})
        self.assertTrue(item_use)
        self.assertEqual(w.job_at(x,item_use),JOBS['cook'])
        self.assertEqual(w.profession(x),'cook')
        self.year()
        self.year()
        self.assertFalse(spells_now())
        self.year()
        spells=spells_now()
        self.assertEqual(len(spells),3)
        self.assertEqual(w.profession(x),'cook')
        o=spells[0]
        # The village cannot automatically re-enlist a retired specialist to
        # guard a stranger for free. A personal stake changes the decision.
        self.assertIs(w.execute_work(w.s[x.home],Need('guard',60,target=y.id),
                                     [o],o.powers,60,{}),False)
        x.friends[y.id]=0
        spell=w.execute_work(w.s[x.home],Need('guard',60,target=y.id),[o],o.powers,60,{})
        self.assertEqual(w.log[x.career.entry].delta['motive'],'friend')
        self.assertEqual((w.profession(x),x.career.rank,x.skills[:2]),('mage',96,old))
        self.assertEqual(w.log[spell].kind,'magic_work')
        self.assertEqual(w.job_at(x,spell),JOBS['mage'])

    def test_magic_income_only_after_settlement_per_worker(self):
        w=self.w
        x,y=self.adult('mage'),self.adult('mage')
        site=w.s[x.home]
        for z in (x,y):
            w.record('no_trip',z.id,why='shift',reason='supplies',cost=5,dest=1)
        self.year()
        for z in (x,y):
            w.record('no_trip',z.id,why='shift',reason='supplies',cost=5,dest=1)
        self.assertEqual(len(w.missed_years[x.id]),2)
        # If the only coin goes to y, x cannot claim a sale based on the
        # team's total bill. An unpaid rescue also leaves the history intact.
        team=[dict(owner=z.id,wage=0) for z in (x,y)]
        n=w.record('wish',x.id,why='rich')
        w.settle_order(site,Need('mine',50,reward=1),team,n)
        self.assertEqual([v['paid'] for v in team],[0,1])
        self.assertNotIn(y.id,w.missed_years)
        self.assertEqual(len(w.missed_years[x.id]),2)
        o=Offer(x.id,x.id,'force',{'force':5},cost=w.d.JOB_PAY)
        w.execute_work(site,Need('guard',60,y.id),[o],o.powers,60,{})
        self.assertEqual(len(w.missed_years[x.id]),2)
        self.year()
        w.execute_work(site,Need('mine',50,reward=20),[o],o.powers,60,{})
        self.assertNotIn(x.id,w.missed_years)

    def sworn_former_necromancer(self):
        w=self.w
        x=self.adult('necromancer')
        y=self.adult('cook')
        x.children.append(y.id)
        origin=w.record('ransom',x.id,y.id,why='save')
        self.assertTrue(w._admit(x,'paladin',origin))
        self.assertTrue(w.log[x.hero.oath].delta['forbid_binding'])
        body=self.adult('healer')
        grave=w.record('natural',body.id,why='age',dead=body.id)
        w.die(body,grave)
        return x,y,body,Offer(body.id,x.id,'grave',w.bodily(body),grave,w.d.JOB_PAY)

    def test_oath_blocks_a_job_and_does_not_consume_money_or_grave(self):
        w=self.w
        x,y,body,o=self.sworn_former_necromancer()
        funds=x.money
        cause=w.record('war',x.id,y.id,why='land',realm=x.clan)
        self.assertFalse(w.bind(x,body.id,cause))
        for _ in range(2):
            self.assertIs(w.execute_work(w.s[x.home],Need('guard',90,y.id,cause),
                                         [o],o.powers,60,{}),False)
            self.year()
        self.assertEqual((w.profession(x),x.money),('paladin',funds))
        self.assertTrue(w.available_grave(body.id,x.home))
        self.assertFalse(w.hits['oath_broken'])

    def test_violating_oath_requires_new_real_peril_and_records_loss(self):
        w=self.w
        x,y,body,o=self.sworn_former_necromancer()
        oath=x.hero.oath
        def wound():
            y.hurt=w.record('wound',y.id,x.id,why='duel',injured=y.id)
            return Need('mend',70,y.id,y.hurt)
        need=wound()
        self.assertFalse(w.bind(x,body.id,need.cause,need=need))
        self.year()
        need=wound()
        x.children.remove(y.id)
        self.assertFalse(w.bind(x,body.id,need.cause,need=need))
        x.children.append(y.id)
        y.hurt=0
        self.assertFalse(w.bind(x,body.id,need.cause,need=need))
        y.hurt=need.cause
        w.execute_work(w.s[x.home],need,[o],o.powers,60,{})
        violation,=[e for e in w.log[1:] if e.kind=='oath_broken']
        self.assertEqual((violation.a,violation.b,violation.c,violation.why),
                         (x.id,body.id,y.id,'mend'))
        self.assertEqual(violation.refs[oath],'oath')
        self.assertEqual(violation.refs[need.cause],'need')
        self.assertEqual(violation.refs[x.career.entry],'consequence')
        self.assertEqual(violation.refs[w.risen[body.id].source],'binding')
        self.assertEqual(violation.delta['consequence'],'lost_paladin')
        self.assertEqual((w.profession(x),x.hero.oath),('necromancer',0))

    def test_thief_returns_only_on_success(self):
        w=self.w
        x,y=self.adult('thief'),self.adult('cook')
        self.study(x,y)
        n=w.record('wish',x.id,why='rich')
        g=Goal(x.id,'rich',0,0,n,x.level,60)
        y.spend(y.money)
        w.reward(x,y,g,'rob',n)
        self.assertEqual(w.profession(x),'cook')
        y.receive(7)
        before=x.money
        w.reward(x,y,g,'rob',n)
        self.assertEqual((w.profession(x),x.money-before,y.money),('thief',7,0))

    def test_initiation_needs_free_ruler_and_paladin_needs_oath(self):
        w=self.w
        x=self.adult('guard')
        y=w.p[w.g[x.clan].ruler]
        cause=w.record('serve',x.id,y.id,why='serve')
        y.prisoner=x.id
        self.assertFalse(w._admit(x,'knight',cause))
        y.prisoner=0
        n=w._admit(x,'knight',cause)
        proof=w.log[next(iter(w.log[n].refs))]
        self.assertEqual((proof.kind,proof.a,proof.b),('dubbing',y.id,x.id))
        rescue=w.record('ransom',x.id,y.id,why='save')
        self.assertTrue(w._admit(x,'paladin',rescue))
        self.assertEqual(w.log[x.hero.oath].kind,'hero_oath')
        self.study(x,self.adult('cook'))
        self.assertFalse(x.hero.oath or x.hero.path)

    def test_devil_and_necromancer_teach_but_monster_kill_does_not(self):
        w=self.w
        x,y=self.adult('hunter'),self.adult('cook')
        w.record('kill',x.id,w.wyrm,why='hunt',dead=w.wyrm)
        self.assertFalse(w.can_bind(x))
        n=w.record('pact',x.id,w.devil.id,why='save')
        self.assertTrue(w.devil_lesson(x,n))
        self.study(y,x)
        self.assertEqual(w.profession(y),'necromancer')
        with self.assertRaises(AttributeError):
            y.hero.path='mage'
        with self.assertRaises(AttributeError):
            y.job=JOBS['cook']

    def test_genie_returns_exact_rank_without_erasing_subsequent_learning(self):
        for second in (True,False):
            w=self.w
            x=self.adult('smith')
            x.career.rank=84
            x.values['wealth']=0
            n=w.record('maim',x.id,why='accident',loss='craft',trouble='craft')
            w.scars[x.id]={'craft':n}
            w.pulse(x,n,'start')
            self.assertEqual(w.profession(x),'novice')
            if second:
                self.study(x,self.adult('cook'))
            spirit=next(z for z in w.p.values() if z.beast=='spirit')
            m=w.restore(spirit,x)
            self.assertEqual(w.log[m].delta['restored_rank'],84)
            self.assertEqual(x.money,0)
            if second:
                self.assertEqual((w.profession(x),x.career.rank),('cook',5))
                self.assertEqual(x.learned['smith'][0].rank,84)
            else:
                self.assertEqual((w.profession(x),x.career.rank),('smith',84))

    def test_repeatability_and_old_pack_isolation(self):
        before=digest(world(11,3,23).run())
        a=watch_custody(watch_work(world(11,3,26))).run()
        b=world(11,3,26).run()
        self.assertEqual(digest(a),digest(b))
        self.assertNotEqual(before,digest(a))
        self.assertEqual(before,digest(world(11,3,23).run()))
