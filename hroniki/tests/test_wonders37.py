import unittest

from engine.runtime import SEASON, YEAR
from packs.fantasy.base.audit import replay
from packs.fantasy.deeds.consequences import audit_consequences
from packs.fantasy.base.courage import world
from packs.fantasy.telling.russian import Reader


class WondersTest(unittest.TestCase):
    def setUp(self):
        self.w = w = world(42,1)
        self.x,self.y = w.p[1],w.p[2]
        self.x.values.update(family=100,freedom=0)
        self.x.traits=(9,9,9,9)
        self.x.odd='mercy'

    def need(self,wish):
        return next((r for r in self.w.needs37() if r.x==self.x and r.wish==wish),None)

    def die(self,y,why='plague'):
        n=self.w.record('natural',y.id,why=why,dead=y.id)
        self.w.die(y,n)
        return n

    def test_second_life_honors_the_original_death_and_collects_memory(self):
        x,y,w=self.x,self.y,self.w
        n=self.die(y)
        pact=w.bargain37(self.need('return_dead'))
        self.assertEqual(w.log[pact].kind,'pact')
        z=w.p[w.returned37[y.id]]
        self.assertEqual(Reader(w).names[z.id],Reader(w).names[y.id])
        self.assertEqual(z.career.rank,y.career.rank)
        self.assertEqual(z.skills,y.skills)
        self.assertIsNot(z.skills,y.skills)
        self.assertEqual(z.money,0)
        self.assertEqual(y.death,n)
        self.assertFalse(y.alive)
        self.assertTrue(z.alive)
        self.assertIn(z.id,w.s[z.home].people)
        self.assertIn(n,w.spent_graves)
        self.assertNotIn(y.id,w.burials[y.home])
        self.assertFalse(w.available_grave(y.id,y.home))
        self.assertNotIn(y.id,w.fallen)
        self.assertEqual(replay(w)['newborn'],0)
        self.assertEqual(w.births,0)
        for child in y.children:
            self.assertIn(z.id,w.p[child].parents)
            self.assertFalse(w.unrelated(w.p[child],z))
        w.advance(YEAR)
        self.assertEqual(w.log[pact].delta['price'],'memory')
        self.assertIn((x.id,z.id),w.forgotten)
        self.assertNotIn((x.id,y.id),w.forgotten)
        audit_consequences(w)
        self.die(z)
        self.assertFalse(any(r[1]=='return_dead' and r[2]==z.id for r in w.personal37()))
        self.assertEqual(replay(w)['newborn'],0)

    def test_second_life_does_not_overwrite_a_new_marriage(self):
        x,y,w=self.x,self.y,self.w
        self.die(y)
        partner=w.add(x.home,35,True)
        x.spouse,partner.spouse=partner.id,x.id
        w.bargain37(self.need('return_dead'))
        z=w.p[w.returned37[y.id]]
        self.assertFalse(z.spouse)
        self.assertEqual(x.spouse,partner.id)
        self.assertEqual(partner.spouse,x.id)

    def test_no_twice_used_grave(self):
        n=self.die(self.y)
        self.assertIsNotNone(self.need('return_dead'))
        self.w.spent_graves.add(n)
        self.assertIsNone(self.need('return_dead'))

    def test_time_for_healers(self):
        x,y,w=self.x,self.y,self.w
        n=y.hurt=w.record('wound',y.id,why='attack',injured=y.id)
        self.assertIsNone(self.need('heal'))
        w.advance(SEASON)
        for i in w.targets(y.home):
            if w.profession(w.p[i])=='healer' and i!=y.id:
                y.enemies[i]=n
        pact=w.bargain37(self.need('heal'))
        self.assertFalse(y.hurt)
        self.assertEqual(w.log[w.gifts37[x.id]].refs[n],'cause')
        self.assertIn(pact,w.log[w.gifts37[x.id]].refs)

    def test_age_delta_does_not_change_birth_dates(self):
        x,w=self.x,self.w
        x.born=-70*4
        x.fear='death'
        x.values['immortality']=100
        x.career.last=w.record('practice',x.id,why='work')
        w.bargain37(self.need('youth'))
        self.assertEqual(x.born,-70*4)
        self.assertEqual(w.age_years(x),50)

    def test_restore_does_not_fake_a_genie(self):
        x,w=self.x,self.w
        cause=w.record('wound',x.id,why='attack',injured=x.id)
        loss=w.maim(x,cause,'smell')
        w.advance(SEASON)
        w.bargain37(self.need('restore'))
        self.assertNotIn('smell',w.scars[x.id])
        self.assertEqual(w.log[w.gifts37[x.id]].refs[loss],'cause')
        audit_consequences(w)

    def test_lasting_curse_after_failed_treatment(self):
        x,w=self.x,self.w
        cause=w.record('attack',x.id,why='hunt')
        n=w.hex_person(x,cause)
        self.assertIsNone(self.need('cleanse'))
        w.advance(YEAR)
        proof=w.record('observe_hex',self.y.id,x.id,why=w.log[n].delta['trouble'],refs={n:'hex'})
        w.observations[n]=(1,proof)
        w.action(x,n,'miss_work')
        w.bargain37(self.need('cleanse'))
        self.assertNotIn(x.id,w.hexes)
        self.assertEqual(w.log[w.gifts37[x.id]].refs[proof],'notes')
        audit_consequences(w)
