"""Законы магии проверяются по деньгам, дороге, памяти и доступности работы."""
from unittest import TestCase
from packs.fantasy.courage21 import world
from unittest.mock import patch
from packs.fantasy.arcane_words import audit_arts
from packs.fantasy.arts import Need,Offer,potential
from packs.fantasy.chapters import world_type
from packs.fantasy.laws import LawMixin,audit
from packs.fantasy.legends import audit_legends
from packs.fantasy.travel import SEASON


class LawTests(TestCase):
    def setUp(self):
        w=self.w=world(1,1)
        self.s=w.s[11]
        self.x=x=w.add(11,35,True)
        self.mother=w.add(11,65,True)
        self.heir=w.add(11,26,False,(self.mother.id,))
        self.z=w.add(11,33,False)
        x.receive(1000)
        x.values.update(wealth=100,family=0,fame=100)
        x.traits=(4,1,9,3)
        x.taboo=''
        x.odd=''

    def tearDown(self):
        audit(self.w)

    def break_word(self):
        w,x,y,z=self.w,self.x,self.heir,self.mother
        cause=w.record('natural',z.id,why='age',dead=z.id)
        w.die(z,cause)
        w.promise(x,y,'care',40,180,cause,fallen=z.id)
        w.advance(180)
        return w.law_weights[x.id][0]

    def test_iron_ball_and_repayment(self):
        w,x,y=self.w,self.x,self.heir
        x.career.trade='horses'
        self.assertEqual(w.mode(x,'move'),'horse')
        n=self.break_word()
        self.assertEqual(w.mode(x,'move'),'foot')
        dest=next(iter(self.s.links))
        self.assertEqual(w.crossing(11,dest,'foot',x),2+w.crossing(11,dest,'foot',self.z))
        before=x.money,y.money
        w.repay_word(x,n)
        self.assertEqual((x.money,y.money),before)
        w.advance(270)
        w.repay_word(x,n)
        self.assertEqual((x.money,y.money),(before[0]-40,before[1]+40))
        self.assertEqual(w.mode(x,'move'),'horse')

    def test_stolen_song_and_broken_word_stack(self):
        w,x,y=self.w,self.x,self.heir
        self.break_word()
        hero=w.add(11,28,False)
        fact=w.record('release',hero.id,1,why='save',free=2)
        witness=w.p[w.song_origins[fact].b]
        witness.taboo='truth'
        w.advance(181)
        self.assertTrue(w.spread_song(witness,x,fact))
        listener=w.add(11,25,False)
        w.advance(182)
        with patch.object(w.voices,'random',return_value=.01):
            w.spread_song(x,listener,fact)
        bell=w.law_bells[x.id]
        self.assertEqual(w.renown(x),1)
        self.assertEqual(w.persuasion(x,y,'ask',.8),0)
        self.assertFalse(w.spread_song(x,w.add(11,25,True),fact))
        self.assertEqual(w.hits['law_clang'],1)
        w.advance(272)
        w.confess_theft(x,bell)
        self.assertGreater(w.persuasion(x,y,'ask',.8),0)
        self.assertEqual(w.renown(x),0)
        self.assertIn(x.id,w.law_weights)
        audit_legends(w)

    def test_three_shifts_then_strike_and_payment(self):
        w,x,y,z=self.w,self.x,self.mother,self.heir
        x.hero.path='necromancer'
        x.career.trade='magic'
        x.career.rank=95
        death=w.record('natural',y.id,why='age',dead=y.id)
        w.die(y,death)
        source=w.bind(x,y.id)
        self.assertTrue(source)
        body=Offer(y.id,x.id,'dead',w.bodily(y),source)
        task=Need('farm',50)
        for turn in range(3):
            w.advance(turn*SEASON)
            self.assertTrue(w.service_ready(y.id))
            self.assertTrue(w.execute_work(self.s,task,[body],body.powers,50,{'farm':50}))
        w.advance(3*SEASON)
        self.assertFalse(w.service_ready(y.id))
        self.assertFalse(any(o.worker==y.id for o in w.offers(11,[x],[task])))
        before=x.money,z.money
        n=w.law_strikes[y.id]
        w.pay_wage(y.id,n)
        self.assertEqual((x.money,z.money),before)
        w.advance(4*SEASON)
        w.pay_wage(y.id,n)
        self.assertEqual((x.money,z.money),(before[0]-w.d.JOB_PAY,before[1]+w.d.JOB_PAY))
        self.assertTrue(w.service_ready(y.id))
        audit_arts(w)

    def test_cold_yields_one_portable_fire(self):
        w,x,y,z=self.w,self.x,self.heir,self.z
        ice=Offer(x.id,x.id,'rime',{'cold':4})
        w.execute_work(self.s,Need('preserve',40),[ice],ice.powers,40,{'preserve':40})
        stored=w.law_heat[11]
        task=Need('guard',60,z.id)
        carriers=[o for o in w.offers(11,[y],[task]) if o.source==stored]
        self.assertEqual(len(carriers),1)
        args=(self.s,task,carriers,potential(carriers),60,{'guard':60})
        n=w.execute_work(*args)
        self.assertEqual(w.guards[z.id],n)
        self.assertIn(stored,w.log[n].refs)
        self.assertNotIn(11,w.law_heat)
        self.assertFalse(w.execute_work(*args))
        audit_arts(w)

    def test_disabled_module(self):
        audit(world(1,1))
