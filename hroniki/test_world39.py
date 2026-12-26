"""Проверяем возможности, а не частоты удачных исходов."""
import unittest
from unittest.mock import patch
from packs.fantasy.courage21 import world
from packs.fantasy.desires37 import Need
from packs.fantasy.vocations26 import JOBS
from packs.fantasy.people27 import link
from verify39 import measure


class Changes(unittest.TestCase):
    def setUp(self):
        self.w=w=world(12,1,39)
        self.x=x=w.add(0,35,False)
        self.y=y=w.add(0,40,True)
        x.receive(700)
        x.odd='home'
        x.values['justice']=100
        y.career.job=JOBS['mage']
        y.career.trade=w.d.TRADES[y.job]
        y.career.rank=80

    def curse(self,key):
        w,x=self.w,self.x
        with patch.object(w,'curse_for',return_value=key):
            n=w.hex_person(x,w.record('cursed_land',x.id,why='cleanse'))
        w.observations[n]=(12,w.record('observe_hex',self.y.id,x.id,why=key,refs={n:'hex'}))
        w.stance39[n]='cure'
        return n

    def test_old_world(self):
        self.assertFalse(hasattr(world(12,1,38),'pending39'))

    def test_ward_does_not_replace_master_or_patient(self):
        w,x,y=self.w,self.x,self.y
        n=self.curse('beer')
        x.goods['ward']=n
        with patch.object(w,'targets',return_value=[x.id,y.id]):
            y.career.rank=74
            self.assertFalse(w.lift_hex(x))
            self.assertEqual(w.hexes[x.id],n)
            y.career.rank=80
            w.stance39[n]='use'
            self.assertFalse(w.lift_hex(x))
            self.assertFalse(w.cleanse_region(x.id,n))
            w.stance39[n]='cure'
            before=x.money,y.money
            m=w.lift_hex(x)
        self.assertNotIn(x.id,w.hexes)
        self.assertEqual(w.log[m].delta['price'],max(80,before[0]//4))
        self.assertEqual(before[0]-x.money,y.money-before[1])

    def test_sponsor_pays_and_cannot_bypass_consent(self):
        w,x,y=self.w,self.x,self.y
        n=self.curse('beer')
        z=w.add(0,42,False)
        z.receive(400)
        with patch.object(w,'targets',return_value=[x.id,y.id,z.id]):
            w.stance39[n]='endure'
            self.assertFalse(w.treat39(x,n,z,n))
            w.stance39[n]='cure'
            before=x.money,z.money
            m=w.treat39(x,n,z,n)
        self.assertEqual(before[0],x.money)
        self.assertEqual(before[1]-z.money,w.log[m].delta['price'])
        self.assertEqual(w.log[link(w.log[m],'support')].a,z.id)

    def test_wolf_power_is_an_option(self):
        w,x=self.w,self.x
        n=self.curse('moon')
        before=w.strength(x)
        w.stance39[n]='use'
        wolf=w.strength(x)
        self.assertGreater(wolf,before)
        self.assertFalse(w.lift_hex(x))
        w.hexes.pop(x.id)
        self.assertGreater(wolf,w.strength(x))

    def test_voice_needs_a_listener(self):
        w,x,y=self.w,self.x,self.y
        n=self.curse('honest')
        normal=w.regard(y.id,x.id)
        w.stance39[n]='use'
        self.assertGreater(w.regard(y.id,x.id),normal)
        y.enemies[x.id]=n
        self.assertEqual(w.regard(y.id,x.id),normal)

    def test_one_soul_not_the_whole_kingdom(self):
        w,x,y=self.w,self.x,self.y
        i=w.record('soul_taken',w.devil.id,x.id,why='souls')
        j=w.record('soul_taken',w.devil.id,y.id,why='souls')
        w.souls.update({x.id:i,y.id:j})
        p=w.record('pact',x.id,w.devil.id,why='redeem',refs={j:'cause'})
        m=w.grant39(Need(x,'redeem',y.id,y.id,j,90,'captured_soul'),p)
        self.assertEqual(w.souls,{x.id:i})
        self.assertEqual(w.saved_souls[y.id],m)
        self.assertEqual(link(w.log[m],'origin'),j)

    def test_court_needs_an_actual_history(self):
        w,x=self.w,self.x
        ruler=w.p[w.g[0].ruler]
        self.assertEqual(w.grounds39(ruler,x),('',0))
        m=w.record('pulled_out',x.id,ruler.id,why='rescue')
        self.assertEqual(w.grounds39(ruler,x),('rescue',m))
        w.aided[ruler.id].pop(x.id)
        n=w.record('spellbound',ruler.id,x.id,why='spellbound')
        w.loves[ruler.id]=(x.id,n)
        self.assertEqual(w.grounds39(ruler,x),('spell',n))

    def test_records_without_action_do_not_count(self):
        w,x=self.w,self.x
        n=self.curse('beer')
        m=w.record('burden_choice',x.id,why='endure',refs={n:'burden'})
        w.record('cleanse',x.id,self.y.id,why='hex',refs={n:'cause',m:'choice'})
        self.assertEqual(measure(w.log)[n][2:],[(),()])
        w.record('move',x.id,why='refuge',refs={m:'reason'},dest=0)
        self.assertTrue(all(measure(w.log)[n][2:]))
