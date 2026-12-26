import json
from packs.fantasy.base.courage import world
import unittest
from collections import Counter
from types import SimpleNamespace
from packs.fantasy.base.lives import LifeWorld,Life,level
from packs.fantasy.base.parties import Expedition,capacity,Member
from packs.fantasy.base.loyalty import Fellowship
from engine.model import Goal


class Personal(unittest.TestCase):
    def test_motives(self):
        w=world(1,1)
        self.assertEqual(Counter(x.ambition for x in w.p.values() if not x.beast),
                         {0:350,1:100,2:40,3:10})
        self.assertEqual([level(i) for i in (29,30,59,60,79,80,94,95,100)],[0,1,1,2,2,3,3,4,4])
        self.assertEqual([capacity(SimpleNamespace(leadership=i)) for i in (0,19,20,40,60,80,99,100)],
                         [1,1,2,3,4,5,5,7])

    def test_no_coup_at_arrival(self):
        w=world(1,1)
        king=w.p[w.g[0].ruler]
        x=next(x for x in w.p.values() if x.id!=king.id and x.simple)
        g=Goal(x.id,'revolt',king.id,0,0,1,200)
        w.fight(x,king,g,'revolt',{})
        self.assertTrue(g.cancelled)
        self.assertFalse(w.hits['attack'])

    def test_charm_veto(self):
        w=world(1,1)
        x,z=w.p[1],w.p[2]
        z.enemies[x.id]=1
        x.charm=100
        a=Life(1,'grain',0,0,83)
        self.assertFalse(w.propose(x,z,a,0,500)[0])

    def test_walking(self):
        w=world(1,1)
        x,z=w.p[2],w.p[3]
        w.move(z,x.home,0)
        for p in (x,z):
            p.receive(100)
        join=w.record('join',x.id,z.id,why='hunt',fee=0)
        w.teams[x.id][z.id]=Member(z.id,join,0,60,60)
        w.captain[z.id]=x.id
        dest=w.s[x.home].links[0]
        self.assertTrue(w.depart(x,dest,'return'))
        self.assertIn(z.id,w.trips)
        w.advance(80)
        self.assertEqual((x.home,z.home),(dest,dest))
        self.assertNotIn(z.id,w.trips)
        self.assertEqual(w.hits['arrive'],2)

    def test_voluntary_shield(self):
        w=world(1,1)
        x,z,y=w.p[2],w.p[3],w.p[4]
        z.odd=z.fear=''
        z.goods.pop('life',None)
        x.goods.pop('life',None)
        n=w.record('vow',2,4,why='hunt',intensity=85)
        a=w.current[2]=Life(2,'hunt',n,n,85)
        join=w.step_of(a,'join',3,fee=0)
        w.teams[2][3]=Member(3,join,0,100,100)
        w.captain[3]=2
        attack=w.record('attack',2,4,why='hunt',goal='hunt')
        aid=w.record('aid',3,2,4,why='company',refs={attack:'contest'},side=2)
        win=w.record('win',4,2,why='hunt',refs={aid:'support'},winner=4)
        w.kill_or_save(y,x,win,'hunt')
        self.assertTrue(x.alive)
        self.assertFalse(z.alive)
        self.assertEqual(w.log[x.hurt].kind,'shelter')
        self.assertEqual(w.hits['sacrifice'],1)
