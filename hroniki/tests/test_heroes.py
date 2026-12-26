"""Проверки специализаций независимо от выбора читателя."""
import unittest
from packs.fantasy.courage21 import world
from unittest.mock import patch
from packs.fantasy.chapters import world_type
from packs.fantasy.heroes import HeroMixin,hero_profile,audit_heroes
from packs.fantasy.gear import Item


class Heroes(unittest.TestCase):
    def setUp(self):
        w=self.w=world(1,1)
        self.x=x=w.add(1,30,False)
        self.y=y=w.add(1,30,True)
        x.hero.quirk=''
        x.skills=[6,1,2,1]
        x.traits=(5,5,5,4)
        x.career.trade='food'
        x.simple=False
        y.hero.quirk=''

    def test_knight_and_dragonslayer(self):
        w,x,y=self.w,self.x,self.y
        job=x.job
        self.assertEqual(w.hero_power(x),0)
        w.record('serve',x.id,y.id,why='serve',service=y.id)
        self.assertEqual(x.hero.rank,1)
        w.record('win',x.id,y.id,why='duel',winner=x.id)
        w.record('win',x.id,y.id,why='duel',winner=x.id)
        self.assertEqual((x.hero.rank,w.hero_path(x)),(2,'knight'))
        dragon=next(z for z in w.p.values() if z.beast=='hoard')
        w.record('kill',x.id,dragon.id,why='hunt',dead=dragon.id)
        self.assertIn('Драконоборец',hero_profile(x))
        self.assertEqual(x.hero.rank,3)
        self.assertEqual(x.job,job)
        self.assertEqual(x.career.trade,'food')
        audit_heroes(w)

    def test_no_hero_from_work_only(self):
        w,x=self.w,self.x
        x.career.trade='hunting'
        for rank in (50,75,80,100):
            w.record('practice',x.id,why='hunting',rank=rank)
        self.assertEqual((x.hero.rank,x.hero.path),(1,'hunter'))

    def test_oath_prevents_execution(self):
        w,x,y=self.w,self.x,self.y
        x.traits=(5,9,5,5)
        w.record('serve',x.id,y.id,why='serve',service=y.id)
        w.record('ransom',x.id,y.id,why='save',paid=1)
        self.assertEqual(x.hero.path,'paladin')
        n=w.record('win',x.id,y.id,why='avenge',winner=x.id)
        m=w.kill_or_save(x,y,n,'avenge')
        self.assertTrue(y.alive)
        self.assertEqual(w.log[m].delta['spared'],y.id)
        self.assertIn(x.hero.oath,w.log[m].refs)

    def test_mage_cannot_buy_wine_twice(self):
        w,x,y=self.w,self.x,self.y
        x.career.trade='magic'
        x.equipment['weapon']=Item('посох',1,'magic')
        w.record('practice',x.id,why='magic',rank=50)
        w.record('epic_win',x.id,y.id,why='magic',feat='tribute')
        w.record('epic_win',x.id,y.id,why='magic',feat='tribute')
        w.record('win',x.id,y.id,why='hunt',winner=x.id)
        self.assertEqual(x.hero.quirk,'wine')
        x.receive(3)
        wealth=x.money
        n=w.hero_prepare(x)
        self.assertEqual(w.hero_prepare(x),n)
        self.assertEqual(wealth-x.money,2*w.d.LOAF)
        full=w.strength(x)
        x.spend(x.money)
        w.day+=1
        w.hero_prepare(x)
        self.assertLess(w.strength(x),full)
        self.assertEqual(w.strike(x,y)['damage'],'physical')

    def test_barbarian_gives_up_armour(self):
        w,x,y=self.w,self.x,self.y
        x.equipment['armor']=Item('латы',4)
        y.equipment['weapon']=Item('топор',2,'physical')
        self.assertGreater(w.strike(y,x)['resist'],0)
        x.hero.quirk='bare'
        w.hero_prepare(x)
        self.assertEqual(w.strike(y,x)['resist'],0)
        self.assertEqual(x.equipment['armor'].quality,4)

    def test_ogre_heals_actual_wound(self):
        w,x=self.w,self.x
        ogre=w.fairy_ogre
        ogre.home=x.home
        x.hurt=w.record('wound',x.id,self.y.id,why='duel',injured=x.id)
        with patch.object(world_type(),'wilderness',return_value=None):
            w.wilderness([])
        self.assertEqual(x.hurt,0)
        self.assertTrue(any(e.kind=='hero_quirk' and e.a==ogre.id and
                            e.delta.get('healed')==x.id for e in w.log[1:]))

    def test_dragon_gives_only_existing_gold(self):
        w,x=self.w,self.x
        dragon=next(z for z in w.p.values() if z.beast=='hoard')
        dragon.home=x.home
        dragon.hero.quirk='lavish'
        dragon.receive(100)
        x.spend(x.money)
        before=sum(z.money for z in w.p.values())
        with patch.object(w,'targets',return_value=[x.id,self.y.id]):
            w.tribute(dragon)
        self.assertGreater(x.money,0)
        self.assertEqual(before,sum(z.money for z in w.p.values()))
        audit_heroes(w)
