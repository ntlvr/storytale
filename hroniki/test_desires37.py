import unittest
from unittest.mock import patch
from engine.model import Life
from engine.runtime import YEAR

from packs.fantasy.courage21 import world
from packs.fantasy.desires37 import Need
from packs.fantasy.people27 import link


class Bargains(unittest.TestCase):
    def setUp(self):
        self.w=w=world(12,2,37)
        self.x=x=w.add(0,39,False)
        self.y=w.add(0,34,True)
        self.z=w.add(0,18,True,(x.id,))
        x.traits=(8,8,7,7)
        x.odd='mercy'
        x.values.update(family=95, freedom=0, authority=95, justice=100)
        x.spend(x.money)

    def captive(self):
        w,x,y,z=self.w,self.x,self.y,self.z
        n=w.record('capture',y.id,z.id,why='raid')
        z.prisoner=y.id
        z.capture=n
        w.captives[z.id]=n
        w.direct(x,n,y.id)
        return n

    def test_ransom_names_a_relative_and_only_supplies_gold(self):
        w,x,y,z=self.w,self.x,self.y,self.z
        self.captive()
        before=w.strength(x)
        need=next(r for r in w.needs37() if r.x is x and r.wish=='ransom')
        self.assertEqual(need.coins,w.price(x,'ransom',y))
        n=w.bargain37(need)
        self.assertEqual(w.log[n].kind,'pact')
        self.assertEqual(x.money,need.coins)
        self.assertEqual(w.strength(x),before)
        self.assertNotIn(x.id,w.pacts)
        self.assertEqual(z.prisoner,y.id)
        self.assertFalse(w.bargain37(need))
        self.assertEqual(w.devil.wake,YEAR)
        self.assertEqual(w.log[link(w.log[n],'terms')].delta['person'],z.id)
        w.advance(YEAR)
        self.assertNotIn(x.id,w.promised)
        self.assertIn((x.id,z.id),w.forgotten)
        self.assertFalse(w.bargain37(need))

    def test_no_gold_for_someone_who_cannot_keep_coins(self):
        w,x=self.w,self.x
        cause=self.captive()
        need=next(r for r in w.needs37() if r.x is x and r.wish=='ransom')
        with patch.object(w,'curse_for',return_value='turnips'):
            w.hex_person(x,cause)
        self.assertTrue(w.ban(x.id,'money'))
        self.assertFalse(any(r.x is x and r.wish=='ransom' for r in w.needs37()))
        self.assertFalse(w.bargain37(need))
        self.assertFalse(w.bargain37(Need(x,'wealth',0,0,cause,100,'famine',coins=50)))
        self.assertNotIn(x.id,w.offered)

    def test_no_departure_while_following_another_captain(self):
        w,x=self.w,self.x
        self.captive()
        w.captain[x.id]=self.y.id
        self.assertFalse(any(r.x is x and r.wish=='ransom' for r in w.needs37()))

    def test_cannot_sell_an_affordable_ransom(self):
        w,x,y,z=self.w,self.x,self.y,self.z
        self.captive()
        x.receive(w.price(x,'ransom',y))
        self.assertFalse(any(r.x is x and r.wish=='ransom' for r in w.needs37()))

    def test_refusal_pays_nothing_and_does_not_repeat(self):
        w,x=self.w,self.x
        self.captive()
        need=next(r for r in w.needs37() if r.x is x and r.wish=='ransom')
        x.traits=(0,0,0,0)
        x.values['freedom']=100
        n=w.bargain37(need)
        self.assertEqual(w.log[n].kind,'refuse_pact')
        self.assertEqual(x.money,0)
        self.assertNotIn(x.id,w.promised)
        self.assertNotIn(x.id,w.gifts37)
        self.assertFalse(w._surgeon(w.devil))
        w.advance(YEAR)
        self.assertFalse(w.bargain37(need))

    def test_no_casual_hunt(self):
        w,x,y=self.w,self.x,self.y
        n=w.record('vow',x.id,y.id,why='hunt')
        a=Life(x.id,'hunt',n,n,100,failures=2)
        self.assertFalse(w.tempt(x,a))
        self.assertNotIn(x.id,w.offered)
        x.enemies[y.id]=n
        self.assertEqual(w.log[w.tempt(x,a)].kind,'pact')
        self.assertIn(x.id,w.pacts)
        self.assertEqual(w.power_refs(x)[w.pacts[x.id]],'pact')

    def test_voice_expires_and_does_not_give_strength(self):
        w,x,y=self.w,self.x,self.y
        n=w.record('vow',x.id,y.id,why='revolt')
        a=Life(x.id,'revolt',n,n,100)
        strength=w.strength(x)
        need=Need(x,'influence',y.id,0,n,115,'alone',a)
        pact=w.bargain37(need)
        self.assertEqual(w.log[pact].kind,'pact')
        self.assertEqual(w.strength(x),strength)
        self.assertEqual(w.log[w.influence37[x.id]].delta['authority'],18)
        w.advance(YEAR)
        self.assertNotIn(x.id,w.influence37)

    def test_revelation_leaves_real_evidence(self):
        w,x,y,z=self.w,self.x,self.y,self.z
        visit=w.record('depart',z.id,why='move',dest=1)
        w.move(y,1,visit)
        w.move(z,1,visit)
        n=w.record('kill',y.id,z.id,why='rob',dead=z.id)
        w.log[n].delta['liability']='murder'
        w.die(z,n,y)
        w.record('inquiry',x.id,0,z.id,why='unknown',refs={n:'fact'},actual=y.id,suspect=0)
        need=next(r for r in w.truth37() if r.x is x)
        self.assertEqual(need.target,0)
        pact=w.bargain37(need)
        self.assertEqual(w.log[pact].kind,'pact')
        news=w.log[x.reports['murder',z.id]]
        self.assertEqual(news.b,y.id)
        self.assertEqual(news.delta['speaker'],w.devil.id)
        self.assertEqual(link(news,'chain'),w.gifts37[x.id])

    def test_a_purchase_is_not_a_disaster(self):
        w,x=self.w,self.x
        cause=w.record('attack',x.id,why='hunt')
        curse=w.hex_person(x,cause)
        w.action(x,curse,'buy',item='beer',paid=3)
        self.assertEqual(w.hardship37(x,curse),0)
        missed=w.action(x,curse,'miss_work')
        w.action(x,curse,'buy',item='beer',paid=3)
        self.assertEqual(w.hardship37(x,curse),missed)

    def test_only_matching_rescue_gets_the_ransom_motive(self):
        w,x=self.w,self.x
        self.captive()
        need=next(r for r in w.needs37() if r.x is x and r.wish=='ransom')
        n=w.bargain37(need)
        g=next(g for g in x.goals if g.key=='save')
        state=w.r.getstate()
        scores={act:s for s,act,b,goal in w.options(x,g,[])}
        w.contracts37.pop(x.id)
        w.r.setstate(state)
        before={act:s for s,act,b,goal in w.options(x,g,[])}
        self.assertGreater(scores.pop('ransom'),before.pop('ransom'))
        self.assertEqual(scores,before)
        w.contracts37[x.id]=n
