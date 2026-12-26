"""Проверки специализаций независимо от выбора читателя."""
import unittest
from tests.bench import world
from unittest.mock import patch
from packs.fantasy.chapters import world_type
from packs.fantasy.deeds.heroes import HeroMixin,hero_profile,audit_heroes
from packs.fantasy.base.gear import Item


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

    def test_barbarian_gives_up_armour(self):
        w,x,y=self.w,self.x,self.y
        x.equipment['armor']=Item('латы',4)
        y.equipment['weapon']=Item('топор',2,'physical')
        self.assertGreater(w.strike(y,x)['resist'],0)
        x.hero.quirk='bare'
        w.hero_prepare(x)
        self.assertEqual(w.strike(y,x)['resist'],0)
        self.assertEqual(x.equipment['armor'].quality,4)
