"""Семья, доход и суд. В каждой паре опытов меняется причина решения."""
import unittest
from unittest.mock import patch

from engine.model import Goal
from packs.fantasy.courage21 import world
from packs.fantasy.lives import Life
from packs.fantasy.civic26 import civic_metrics


class CivicCases(unittest.TestCase):
    def setUp(self):
        self.w = world(1, years=1, stage=26)

    def person(self, site=0, female=False, parents=(), age=30):
        x = self.w.add(site,age,female,parents)
        x.receive(8*self.w.price(x,'land'))
        return x

    def purchase(self,x):
        w = self.w
        n = w.record('wish',x.id,why='rich',goal='rich')
        g = Goal(x.id,'rich',0,0,n,x.level,70)
        w.civil(x,None,g,'land',0,{n:'motive'})
        self.assertEqual(w.log[g.end].kind,'land')
        return g.end

    def test_direct_ancestors_and_collateral_kin_even_after_death(self):
        w = self.w
        a,b = self.person(age=87),self.person(female=True,age=86)
        c,d = self.person(parents=(a.id,b.id),age=63),self.person(parents=(a.id,b.id),age=62)
        e = self.person(parents=(c.id,self.person(female=True).id))
        f = self.person(female=True,parents=(self.person().id,d.id))
        z = self.person(parents=(f.id,self.person().id))
        for x in (a,b,c,d):
            x.alive = False
        for x,y in ((a,e),(a,z),(c,f),(d,e),(e,f),(f,e)):
            self.assertFalse(w.unrelated(x,y))
        self.assertTrue(w.unrelated(e,self.person(female=True)))
        n = w.tale('drink',e.id,c.id)
        w.draughts[e.id] = n
        self.assertFalse(w.meet(e,f))
        g = Goal(e.id,'family',f.id,0,n,e.level,70)
        self.assertFalse(list(w.options(e,g,[f])))
        w.civil(e,f,g,'marry',f.id,{n:'motive'})
        self.assertFalse(e.spouse or f.spouse)

    def test_inheritance_keeps_prior_plots_and_rent_then_sells_one(self):
        w = self.w
        father,mother = self.person(site=5),self.person(female=True)
        heir = self.person(parents=(father.id,mother.id))
        own,purchased,inherited = self.purchase(heir),self.purchase(heir),self.purchase(father)
        n = w.record('natural',father.id,why='age',dead=father.id)
        w.die(father,n)
        self.assertEqual(set(heir.plots),{own,purchased,inherited})
        self.assertFalse(father.plots)
        title = w.log[heir.plots[inherited]]
        self.assertEqual((title.kind,title.a,title.b),('plot_inherit',heir.id,father.id))
        self.assertEqual(title.refs[n],'dead')
        w.collect(w.g[0])
        w.collect(w.g[1])
        rents = [e for e in w.log[1:] if e.kind == 'plot_rent' and e.a == heir.id]
        self.assertEqual({e.delta['plot']:e.delta['realm'] for e in rents},{own:0,purchased:0,inherited:1})
        self.assertEqual(sum(e.delta['net']+e.delta['tax'] for e in rents),3*w.d.RENT)
        buyer = self.person()
        vow = w.record('vow',heir.id,why='grain',intensity=100)
        with patch.object(w,'_partners',return_value=[buyer]):
            sale = w.surrender(heir,Life(heir.id,'grain',vow,vow,100),vow,1)
        self.assertEqual(w.log[sale].kind,'sell_estate')
        self.assertEqual(set(heir.plots),{own,purchased})
        self.assertEqual(set(buyer.plots),{inherited})
        self.assertEqual(civic_metrics(w)['lost_plots'],0)

    def test_unclaimed_land_is_accounted_for(self):
        w = self.w
        x = self.person()
        plot = self.purchase(x)
        n = w.record('natural',x.id,why='age',dead=x.id)
        w.die(x,n)
        self.assertFalse(x.plots)
        self.assertEqual(w.log[w.vacant_plots[plot]].refs[n],'dead')
        self.assertEqual(civic_metrics(w)['lost_plots'],0)

    def test_visitor_and_resident_when_the_border_changes(self):
        w = self.w
        x,y = self.person(site=1),self.person(site=5)
        # Ступивший на чужую землю в пути не меняет подданства.
        for actor,dest in ((x,5),(y,1)):
            n = w.record('leg',actor.id,loc=dest,why='shift',origin=actor.home)
            w.move(actor,dest,n)
        self.assertEqual((x.clan,y.clan),(0,1))
        w.record('annex',w.g[2].ruler,w.g[0].ruler,loc=1,why='war',realm=2)
        self.assertEqual((w.s[1].group,w.provinces[1].realm),(2,2))
        self.assertEqual((x.clan,y.clan),(2,1))
        w.record('conquer',w.g[3].ruler,w.g[2].ruler,loc=1,why='raid',site=1,realm=3)
        self.assertEqual((x.clan,y.clan),(3,1))
        for g in w.g.values():
            w.collect(g)
        self.assertEqual(civic_metrics(w)['tax_wrong_land'],0)
        self.assertIn(x.id,w.log[w.tax_log[3]].delta['personal'])
        self.assertIn(y.id,w.log[w.tax_log[1]].delta['personal'])

    def test_resettlement_foreign_oath_and_tax(self):
        w = self.w
        x = self.person()
        n = w.record('move',x.id,why='survive',dest=5)
        w.move(x,5,n)
        self.assertEqual((x.domicile,x.clan),(5,1))
        lord = w.p[w.g[2].ruler]
        motive = w.record('wish',x.id,lord.id,why='serve',goal='serve')
        goal = Goal(x.id,'serve',lord.id,0,motive,x.level,70)
        self.assertTrue(w.valid(x,goal))
        # Житель первой земли гостит во второй. Присяга во время визита
        # меняет подданство, но сама по себе не является переездом.
        visit = w.record('leg',x.id,loc=lord.home,why='shift',origin=5)
        w.move(x,lord.home,visit)
        with patch.object(w,'persuasion',return_value=1):
            w.civil(x,lord,goal,'serve',lord.id,{motive:'motive'})
        self.assertEqual((x.clan,x.service,x.domicile),(2,lord.id,5))
        self.assertNotEqual(x.home,x.domicile)
        # Утрата короны в земле налогоплательщика не отменяет чужую присягу.
        w.seat(w.g[1],self.person(),w.p[w.g[1].ruler],n,'victory')
        self.assertEqual(x.service,lord.id)
        w.collect(w.g[1])
        w.collect(w.g[2])
        self.assertIn(x.id,w.log[w.tax_log[1]].delta['personal'])
        self.assertNotIn(x.id,w.log[w.tax_log[2]].delta['personal'])

    def test_service_journey_ends_at_the_new_court(self):
        w = self.w
        x = self.person(site=4)
        lord = w.p[w.g[1].ruler]
        for site in w.s.values():
            site.wall = 0
        motive = w.record('wish',x.id,lord.id,why='serve',goal='serve')
        goal = Goal(x.id,'serve',lord.id,0,motive,x.level,70)
        with patch.object(w,'persuasion',return_value=1):
            self.assertTrue(w.depart(x,lord.home,'serve',lord.id,goal,{motive:'motive'}))
            self.assertEqual(x.domicile,4)
            w.advance(90)
        self.assertEqual((x.home,x.domicile,x.clan),(lord.home,lord.home,1))
        self.assertNotIn(x.id,w.trips)
        self.assertEqual(civic_metrics(w)['citizenship_serve'],1)

    def test_last_throne_lost_ends_income_and_power_reference(self):
        w = self.w
        x,y,z = self.person(),self.person(),self.person()
        n = w.record('wish',x.id,why='rule',goal='rule')
        profession = x.job
        first = w.seat(w.g[0],x,w.p[w.g[0].ruler],n,'victory')
        second = w.seat(w.g[1],x,w.p[w.g[1].ruler],n,'victory')
        before = x.money
        w.collect(w.g[0])
        w.collect(w.g[1])
        self.assertEqual(x.money-before,w.d.SERVICE_PAY)
        self.assertEqual(w.hits['crown_income'],1)
        self.assertEqual(x.job,profession)
        w.seat(w.g[1],y,x,n,'victory')
        self.assertIn(first,w.power_refs(x))
        self.assertNotIn(second,w.power_refs(x))
        w.seat(w.g[0],z,x,n,'victory')
        self.assertFalse(w.ruler(x.id) or x.reign)
        self.assertEqual(x.job,profession)
        w.collect(w.g[0])
        self.assertEqual(next(e for e in reversed(w.log) if e.kind=='crown_income').a,z.id)

    def test_captured_or_underage_judge_never_sits(self):
        w = self.w
        x,y = self.person(),self.person()
        lord = w.p[w.g[0].ruler]
        self.assertEqual(w.court_officer(x,y),lord.id)
        lord.prisoner = y.id
        for i in w.s[0].people:
            w.p[i].order = False
        junior = self.person(age=14)
        junior.order = True
        self.assertFalse(w.court_officer(x,y))
        n = w.record('news',x.id,y.id,why='witness',belief=y.id,mirror='')
        goal = Goal(x.id,'avenge',y.id,0,n,x.level,75)
        for invalid in (lord,junior):
            self.assertIsNone(w.trial(x,y,goal,invalid,n))
            self.assertIsNone(w.hearing(invalid,x,y))
        self.assertEqual((w.hits['poaching'],w.hits['verdict']),(0,0))
        replacement = self.person()
        replacement.order = True
        self.assertEqual(w.court_officer(x,y),replacement.id)

    def test_accusation_after_battle_and_by_petition(self):
        w = self.w
        x,y = self.person(),self.person()
        x.traits = (1,9,0,0)
        x.odd = 'rebel'
        x.values['justice'] = 100
        judge = w.p[w.g[0].ruler]
        for court in ('petition','battle'):
            for channel in ('rumor','witness'):
                with self.subTest(court=court,channel=channel):
                    n = w.record('news',x.id,y.id,why=channel,belief=y.id,mirror='')
                    x.enemies[y.id] = n
                    goal = Goal(x.id,'avenge',y.id,0,n,x.level,75)
                    before = x.money
                    if court == 'petition':
                        w.trial(x,y,goal,judge,n)
                    else:
                        end = w.reward(x,y,goal,'avenge',n)
                        w.finish(x,goal,end)
                    self.assertEqual(w.log[goal.end].kind,'verdict')
                    self.assertEqual(goal.lost,channel=='rumor')
                    self.assertEqual(x.money>before,channel=='witness')
                    self.assertEqual(y.id in x.enemies,channel=='rumor')
