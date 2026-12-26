"""Проверки по журналу, без отбора историй для полки."""
import unittest
from packs.fantasy.courage21 import world
from types import SimpleNamespace

from packs.fantasy.chapters import world_type
from packs.fantasy.gear import Item
from packs.fantasy.relics import RelicMixin, audit, line


class Relics(unittest.TestCase):
    def setUp(self):
        w=self.w=world(1,1)
        self.x=w.add(1,30,False)
        self.y=w.add(1,29,True)
        self.z=w.add(1,28,False)
        for x in (self.x,self.y,self.z):
            x.hero.quirk=''
            x.equipment['weapon']=Item('топор',1,'physical')
            x.equipment['armor']=Item('латы',1)

    def blow(self,x,y):
        w=self.w
        n=w.record('win',x.id,y.id,why='hunt',winner=x.id)
        return w.log[w.kill_or_save(x,y,n,'hunt')]

    def kill_beast(self,kind):
        victim=next(self.w.p[i] for i in self.w.dangers if self.w.p[i].beast==kind)
        death=self.blow(self.x,victim)
        self.assertFalse(victim.alive)
        return death

    def death(self,x):
        w=self.w
        n=w.record('natural',x.id,why='age',dead=x.id)
        w.die(x,n)
        return n

    def test_dragon_awakens_ordinary_axe_which_intervenes_once(self):
        w,x,y=self.w,self.x,self.y
        before=w.strike(x,y)['attack']
        death=self.kill_beast('hoard')
        r=w.relics[x.equipment['weapon'].source]
        self.assertEqual((r.will,r.power,r.charge),('parry',3,1))
        self.assertIn(death.id,w.log[r.history[0]].refs)
        self.assertIn(r.history[-1],w.power_refs(x))
        hit=w.strike(x,y)
        self.assertGreater(hit['attack'],before)
        self.assertEqual(hit['relic_attack'],r.item.source)
        first=self.blow(y,x)
        self.assertTrue(x.alive)
        self.assertEqual(first.kind,'relic_will')
        self.assertEqual(r.charge,0)
        self.assertEqual(self.blow(y,x).kind,'kill')
        self.assertFalse(x.alive)
        audit(w)

    def test_gear_keeps_its_past_and_protects_the_rescued(self):
        w,x,y,z=self.w,self.x,self.y,self.z
        x.spouse,y.spouse=y.id,x.id
        saved=w.record('release',x.id,y.id,z.id,why='save',free=z.id)
        r=w.relics[x.equipment['armor'].source]
        self.assertEqual((r.power,r.will),(1,''))
        self.assertEqual(w.strike(z,x)['relic_guard'],r.item.source)
        self.death(x)
        self.assertIs(y.equipment['armor'],r.item)
        self.assertEqual(w.log[r.history[-1]].kind,'relic_pass')
        w.record('sacrifice',w.add(1,32,True).id,y.id,why='save',will=150)
        self.assertEqual((r.owner,r.power,r.will),(y.id,2,'guard'))
        self.assertIn(saved,w.log[r.history[0]].refs)
        e=self.blow(y,z)
        self.assertEqual((e.kind,e.why),('relic_will','refuse'))
        self.assertTrue(z.alive)
        self.assertIn(r.history[0],e.refs)
        audit(w)

    def test_old_legendary_blade_is_never_duplicated(self):
        w,x=self.w,self.x
        self.kill_beast('troll')
        r=w.relics[x.equipment['weapon'].source]
        w.equip_blade(x,SimpleNamespace(id=777),r.item.source)
        self.assertIs(x.reserve_weapon,r.item)
        blade=x.equipment['weapon']
        # Победа с клинком гильдии может дать силу доспеху, но не запасному оружию.
        w.record('epic_win',x.id,w.wyrm,why='epic',feat='tribute')
        self.assertIs(x.equipment['weapon'],blade)
        self.assertEqual((blade.lot,r.power),(777,1))
        self.assertEqual(w.armed[x.id],777)
        self.assertEqual(w.relics[x.equipment['armor'].source].power,3)
        w.remove_blade(x)
        self.assertIs(x.equipment['weapon'],r.item)
        audit(w)

    def test_distant_relative_cannot_inherit_over_distance(self):
        w,x=self.w,self.x
        far=w.add(2,38,False)
        x.spouse,far.spouse=far.id,x.id
        self.kill_beast('troll')
        r=w.relics[x.equipment['weapon'].source]
        self.death(x)
        self.assertEqual((r.owner,r.place),(0,x.home))
        self.assertIn(r.item.source,w.lost_gear)
        audit(w)
        w.life_month()
        self.assertNotIn(r.item.source,w.lost_gear)
        self.assertEqual(w.p[r.owner].home,x.home)
        self.assertIs(w.p[r.owner].equipment['weapon'],r.item)
        self.assertEqual(w.log[r.history[-1]].kind,'relic_found_gear')
        audit(w)

    def test_two_hunts_and_one_rescue_are_separate_histories(self):
        w,x,y,z=self.w,self.x,self.y,self.z
        self.kill_beast('troll')
        self.kill_beast('spider')
        w.record('pulled_out',x.id,y.id,why='explore',many=[y.id],ruin=1)
        weapon=w.relics[x.equipment['weapon'].source]
        armor=w.relics[x.equipment['armor'].source]
        self.assertEqual((weapon.power,weapon.charge),(2,1))
        self.assertEqual((armor.power,armor.charge),(1,0))
        self.assertEqual(len(w.relics),2)
        self.assertEqual(self.blow(z,x).why,'parry')
        audit(w)

    def test_will_respects_gender_and_word_limit(self):
        w,x,y=self.w,self.x,self.y
        w.record('epic_win',x.id,w.wyrm,why='epic',feat='tribute')
        e=self.blow(y,x)
        reader=SimpleNamespace(name=lambda i,case:'Курта',v=None)
        for gear,word in [('мантия','умолкла'),('латы','умолкли'),('копьё','умолкло'),('лук','умолк')]:
            e.delta['gear']=gear
            phrase=line(reader,e)[1]
            self.assertTrue(phrase.endswith(word),phrase)
            self.assertLessEqual(len(phrase.split()),15)

    def test_human_duel_gives_no_magic(self):
        w,x,y=self.w,self.x,self.y
        death=self.blow(x,y)
        self.assertFalse(w.relics)
        self.assertIsNone(line(None,death))
        audit(w)
        audit(world(1,1))


if __name__=='__main__':
    unittest.main()
