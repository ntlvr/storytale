"""Проверяем, что при одинаковом плене ответ зависит от сил и возможностей."""
import unittest
from unittest.mock import patch
from packs.fantasy.courage21 import world
from packs.fantasy.people27 import link
from packs.fantasy.nature32 import KINDS


class NatureTests(unittest.TestCase):
    def setUp(self):
        self.w=w=world(12,2,32)
        self.x=w.p[w.wyrm]
        self.x.traits=(7,5,6,9)
        self.x.receive(1098-self.x.money,0)
        self.y=w.add(self.x.home,34,False)
        self.z=w.add(self.x.home,38,False)
        self.z.traits=(6,2,3,7)
        self.z.odd='home'

    def prison(self,x=None):
        w,y,z=self.w,self.y,self.z
        if x is None:
            x=self.x
        n=w.record('beast_habit',x.id,y.id,why='company',favourite=y.id)
        h=w.habits30[x.id]
        h.personal[y.id]=n
        h.people[y.id]=2
        h.favourite=y.id
        cell=w.record('capture',z.id,y.id,why='avenge',prisoner=y.id)
        w.captive(z,y,cell)
        return n

    def event(self,k):
        return next(e for e in self.w.log[1:] if e.kind==k)

    def test_dragon_demands_release(self):
        w,x,y,z=self.w,self.x,self.y,self.z
        memory=self.prison()
        cash=x.money,z.money
        with patch.object(w,'pressure32',return_value=93):
            self.assertTrue(w.care31(x,y,memory))
        choice=self.event('rescue_choice')
        self.assertEqual(choice.why,'demand')
        self.assertGreater(choice.delta['scores']['demand'],choice.delta['scores']['ransom'])
        self.assertEqual(link(choice,'memory'),memory)
        self.assertEqual(self.event('threat_reply').why,'yield')
        self.assertFalse(y.prisoner)
        self.assertEqual((x.money,z.money),cash)

    def test_fire_is_real_contest_after_refusal(self):
        w,x,y,z=self.w,self.x,self.y,self.z
        memory=self.prison()
        z.odd='rebel'
        z.traits=(9,2,9,7)
        z.fear='defeat'
        with patch.object(w,'pressure32',return_value=68):
            w.care31(x,y,memory)
        self.assertEqual(self.event('threat_reply').why,'refuse')
        self.assertEqual(self.event('rescue_answer').why,'fire')
        win=self.event('win')
        self.assertEqual(win.delta['hits'][0]['method'],'fire')
        self.assertEqual(win.delta['hits'][0]['damage'],'magic')
        self.assertEqual(bool(y.prisoner),win.b==x.id)

    def test_price_requires_a_willing_captor(self):
        w,x,y,z=self.w,self.x,self.y,self.z
        memory=self.prison()
        z.enemies[y.id]=y.capture
        z.traits=(8,1,1,9)
        z.receive(5000)
        with patch.object(w,'pressure32',return_value=7):
            w.care31(x,y,memory)
        self.assertEqual(self.event('rescue_choice').why,'ransom')
        self.assertFalse(self.event('captor_terms').delta['accepted'])
        self.assertEqual(y.prisoner,z.id)
        self.assertEqual(x.money,1098)

    def test_ransom_can_be_rational_against_overwhelming_force(self):
        w,x,y,z=self.w,self.x,self.y,self.z
        memory=self.prison()
        z.traits=(8,1,9,1)
        before=x.money+z.money
        with patch.object(w,'pressure32',return_value=8):
            w.care31(x,y,memory)
        self.assertTrue(self.event('captor_terms').delta['accepted'])
        self.assertTrue(self.event('beast_ransom').delta['paid'])
        self.assertEqual(before,x.money+z.money)
        self.assertFalse(y.prisoner)

    def test_never_pays_or_fights_from_afar(self):
        w,x,y,z=self.w,self.x,self.y,self.z
        memory=self.prison()
        w.move(z,(x.home+1)%len(w.s),0)
        self.assertFalse(w.care31(x,y,memory))
        self.assertTrue(y.prisoner)
        self.assertFalse(w.hits['rescue_choice'])

    def test_spider_uses_web_not_human_currency(self):
        w,x,y,z=self.w,self.x,self.y,self.z
        spider=next(w.p[i] for i in w.dangers if w.p[i].beast=='spider')
        w.move(spider,z.home,0)
        spider.receive(400)
        memory=self.prison(spider)
        with patch.object(w,'pressure32',return_value=85):
            w.care31(spider,y,memory)
        choice=self.event('rescue_choice')
        self.assertEqual(choice.why,'web')
        self.assertNotIn('ransom',choice.delta['scores'])
        self.assertNotIn('demand',choice.delta['scores'])
        self.assertFalse(y.prisoner)

    def test_place_alone_does_not_protect(self):
        w,x,y,z=self.w,self.x,self.y,self.z
        h=w.habits30[x.id]
        n=w.record('beast_habit',x.id,y.id,why='company')
        h.places[x.home]=10
        h.local[x.home]=n
        a=w.record('attack',z.id,y.id,why='ambush',route=0,goal='ambush',treason=False,item=None)
        w.reinforce([z],[y],a,{a:'contest'})
        self.assertFalse(w.hits['beast_guard'])

    def test_species_have_concrete_methods(self):
        w=self.w
        for k in KINDS:
            x=w.add(0,30,False,beast=k)
            p=w.nature32(x)
            self.assertTrue(p.methods)
            self.assertTrue(all(0<=v<=9 for key,v in vars(p).items() if key!='methods'))

    def test_healing_a_statue_uses_the_known_magic(self):
        w,y=self.w,self.y
        x=next(w.p[i] for i in w.wild if w.p[i].beast=='herd')
        z=next(w.p[i] for i in w.dangers if w.p[i].beast=='basilisk')
        w.move(x,y.home,0)
        w.move(z,y.home,0)
        memory=w.record('beast_habit',x.id,y.id,why='quiet')
        w.habits30[x.id].personal[y.id]=memory
        w.petrify(z,y,w.dangers[z.id].last)
        w.care31(x,y,memory)
        choice=self.event('rescue_choice')
        self.assertEqual(choice.why,'dispel')
        self.assertEqual(link(self.event('dispel'),'attempt'),choice.id)
        self.assertFalse(y.prisoner)
        self.assertNotIn(y.id,w.stone)
        self.assertFalse(w.service_ready(x.id))

    def test_devil_needs_a_claim_on_the_client(self):
        w,y=self.w,self.y
        x=w.devil
        w.move(y,x.home,0)
        x.receive(800)
        y.food=w.record('famine',y.id,why='harvest')
        memory=w.record('beast_habit',x.id,y.id,why='company')
        w.habits30[x.id].personal[y.id]=memory
        self.assertFalse(w.care31(x,y,memory))
        self.assertTrue(y.food)
        claim=w.record('soul_taken',x.id,y.id,why='souls',captive=y.id)
        w.souls[y.id]=claim
        x.traits=(6,6,1,5)
        x.intellect=9
        self.assertTrue(w.care31(x,y,memory))
        self.assertEqual(link(self.event('beast_care'),'claim'),claim)
        self.assertFalse(y.food)
