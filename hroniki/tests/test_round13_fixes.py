"""Регрессии круга 13. Проверяем поступки и журнал по отдельности."""
from unittest import TestCase
from packs.fantasy.courage21 import world
from unittest.mock import patch

from packs.fantasy.chapters import world_type
from packs.fantasy import laws, relics
from packs.fantasy.travel import SEASON
from packs.fantasy.gear import Item


class Round13Fixes(TestCase):
    def setUp(self):
        self.w = world(1,1)

    def test_runaways_can_marry_after_refusals(self):
        w = self.w
        x, y, other = [w.add(11, 30, sex) for sex in (False, True, False)]
        w.fall(y,other,'courtship')
        failed = next(g for g in y.goals if g.key=='family')
        with patch.object(w.r,'random',return_value=1):
            for _ in range(2):
                w.civil(y,other,failed,'marry',other.id,{})
        self.assertIn((y.id,other.id),w.rejected)
        self.assertEqual(w.loves[y.id][0],other.id)
        w.rejected.add((other.id,y.id))
        w.fall(x,y,'courtship')
        first = next(g for g in x.goals if g.key=='family')
        w.civil(x,y,first,'marry',y.id,{})
        self.assertEqual(w.hits['runaway'],1)
        self.assertIn((x.id,y.id),w.rejected)
        self.assertNotIn((other.id,y.id),w.rejected)
        self.assertNotIn((y.id,other.id),w.rejected)
        g = next(g for g in y.goals if g.key=='family' and not g.cancelled)
        offers = list(w.options(y,g,[other,x]))
        self.assertEqual([(a,b) for _,a,b,_ in offers],[('marry',other.id)])
        with patch.object(w.r,'random',return_value=0):
            w.civil(y,other,g,'marry',other.id,{})
        self.assertEqual((y.spouse,other.spouse),(other.id,y.id))
        self.assertEqual(w.hits['marry'],1)

    def test_weight_multileg_records_entire_actual_delay(self):
        w = self.w
        x = w.add(11,30,False)
        x.receive(2000)
        w.lairs.clear()
        for sex in (False,True):
            y = w.add(11,22,sex)
            promise = w.record('promise',x.id,y.id,why='care',amount=40)
            w.record('broken_word',x.id,y.id,why='care',promise=promise)
        self.assertTrue(w.depart(x,13,'return'))
        start = w.trips[x.id].start
        departure = w.log[start]
        self.assertGreater(len(departure.delta['route']),2)
        w.advance(60)
        drags = [e for e in w.log[1:] if e.kind=='law_drag' and start in e.refs]
        self.assertEqual(len(drags),1)
        self.assertEqual(drags[0].delta['days'],4)
        arrive = next(e for e in w.log[1:] if e.kind=='arrive' and e.delta['journey']==start)
        self.assertEqual(arrive.day-departure.day,departure.delta['estimate']+4)
        laws.audit(w)
        leg = next(e for e in w.log[1:] if e.kind=='leg' and e.delta['journey']==start and start not in e.refs)
        leg.delta['days']+=4
        with self.assertRaises(AssertionError):
            laws.audit(w)

    def steal(self):
        w = self.w
        thief, listener, hero = [w.add(11,35,False) for _ in range(3)]
        thief.taboo=''
        thief.traits=(4,1,9,3)
        thief.values['fame']=100
        fact=w.record('release',hero.id,1,why='save',free=2)
        witness=w.p[w.song_origins[fact].b]
        witness.taboo='truth'
        w.advance(1)
        self.assertTrue(w.spread_song(witness,thief,fact))
        w.advance(2)
        with patch.object(w.voices,'random',return_value=.01):
            w.spread_song(thief,listener,fact)
        return thief,listener,fact,w.law_bells[thief.id]

    def public(self,x,y,n):
        w=self.w
        w.advance(2+SEASON)
        with patch.object(w,'targets',return_value=[x.id]):
            w.confess_theft(x,n)
        self.assertIn(x.id,w.law_bells)
        w.confess_theft(x,n)
        self.assertNotIn(x.id,w.law_bells)
        e = next(e for e in w.log[1:] if e.kind=='law_confess')
        self.assertIn(n,e.refs)
        self.assertEqual(len(set(e.affected)),2)
        self.assertTrue(all(i not in (x.id,y.id) and w.local(w.p[i],x.home) for i in e.affected))
        self.assertGreater(w.persuasion(x,w.p[e.affected[0]],'ask',.8),0)
        laws.audit(w)

    def test_public_confession_after_death(self):
        w=self.w
        x,y,_,n=self.steal()
        death=w.record('natural',y.id,why='age',dead=y.id)
        w.die(y,death)
        self.public(x,y,n)
        event=next(e for e in w.log[1:] if e.kind=='law_confess')
        self.assertEqual(event.refs[death],'dead')

    def test_public_confession_after_forgetting(self):
        x,y,fact,n=self.steal()
        self.w.forget_version(y.id,fact)
        self.public(x,y,n)

    def test_new_loved_ones_spared_even_after_first_mercy(self):
        w=self.w
        x=w.add(11,32,False)
        start=w.record('organ_graft',x.id,why='power')
        w.first_sign(x,'troll',start)
        m=w.morphs[x.id]
        loved=w.add(11,31,True)
        spouse=w.add(11,30,True)
        child=w.add(11,19,True,(x.id,))
        w.fall(x,loved,'courtship')
        x.spouse,spouse.spouse=spouse.id,x.id
        for z,relation in [(loved,'beloved'),(spouse,'spouse'),(child,'child')]:
            self.assertNotIn(z.id,m.past['family']+m.past['friends'])
            with patch.object(w,'targets',return_value=[x.id,z.id]):
                m.spared=False
                before=z.money
                w.instinct(x,m)
                self.assertEqual(w.log[m.last].delta['relation'],relation)
                w.instinct(x,m)
                self.assertEqual(z.money,before)
                self.assertNotIn(x.id,z.enemies)

    def test_named_items_unique_across_owners_and_when_names_exhausted(self):
        w=self.w
        for _ in range(15):
            x=w.add(1,33,False)
            x.hero.quirk=''
            x.equipment['armor']=Item('латы',1)
            w.record('release',x.id,1,why='save',free=2)
        self.assertEqual(len(w.relics),15)
        self.assertEqual(len({r.name for r in w.relics.values()}),15)
        relics.audit(w)
