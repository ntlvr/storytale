import unittest
from collections import Counter
from unittest.mock import patch

from packs.fantasy.courage21 import world
from packs.fantasy.vocations26 import JOBS
from packs.fantasy import forms, anatomy
from packs.fantasy.grafts35 import OUTCOMES, chances, resolve, DISFIGUREMENT
from packs.fantasy.russian import Reader


class Operations(unittest.TestCase):
    def setUp(self):
        self.w = world(12, 1, 35)

    def give_job(self, x, key, rank):
        x.career.job = JOBS[key]
        x.career.trade = self.w.d.TRADES[x.job]
        x.career.rank = rank
        x.occupations = [(0, x.job)]

    def harvest(self, kind='spider'):
        w = self.w
        victim = next(z for z in w.p.values() if z.beast == kind)
        self.x = x = w.add(victim.home, 32, False)
        self.h = h = w.add(victim.home, 45, True)
        self.give_job(x, 'knight', 70)
        self.give_job(h, 'mage', 80)
        x.values.update(adventure=100, family=0)
        attack = w.record('attack', x.id, victim.id, why='hunt', target=victim.id)
        w.kill_or_save(x, victim, attack, 'hunt')
        self.o = w.organs[len(w.organs)]

    def operate(self, roll, surgeon=None):
        # На каждой границе проверяем все последствия одного входного значения.
        with patch.object(self.w.rites, 'randrange', return_value=roll) as draw:
            n = self.w._graft(self.o, surgeon or self.h)
            draw.assert_called_once_with(100)
        self.assertEqual(n, self.o.used)
        self.assertNotIn(self.o.id, self.w._fresh)
        self.assertFalse(self.w._graft(self.o, self.h))
        forms.audit(self.w)
        anatomy.audit(self.w)
        return self.w.log[n]

    def test_distribution(self):
        for rank in range(80, 101):
            weights = chances(rank)
            self.assertTrue(all(a>b>0 for a,b in zip(weights,weights[1:])))
            results = Counter(resolve(weights,r) for r in range(100))
            self.assertEqual(tuple(results[k] for k in OUTCOMES), weights)
        self.assertEqual(chances(80), (60,25,12,3))
        self.assertEqual(chances(100), (70,20,8,2))

    def test_surgeons(self):
        self.harvest()
        for key, rank, allowed in [('mage',79,False),('mage',80,True),
                                   ('healer',89,False),('healer',90,True),
                                   ('alchemist',100,False),('herbalist',100,False),
                                   ('necromancer',100,False),('knight',100,False)]:
            self.give_job(self.h, key, rank)
            self.assertEqual(self.w._surgeon(self.h),allowed,key)
        self.assertFalse(self.w._graft(self.o,self.h))
        self.assertFalse(self.o.used)
        self.give_job(self.h, 'healer',100)
        self.w.scars[self.h.id] = {'magic':1}
        self.assertFalse(self.w._surgeon(self.h))

    def test_consent_before_operation(self):
        self.harvest()
        x,w = self.x,self.w
        x.traits = (0,5,5,0)
        x.values.update(adventure=0, family=100)
        before = w.rites.getstate()
        for _ in range(2):
            self.assertFalse(w._graft(self.o,self.h))
        self.assertEqual(before,w.rites.getstate())
        self.assertFalse(self.o.used)
        self.assertEqual(len(w.consents),1)

    def test_gift(self):
        self.harvest()
        e = self.operate(59)
        self.assertEqual(e.delta['outcome'],'gift')
        self.assertNotIn(self.x.id,self.w.scars)
        self.assertNotIn(self.x.id,self.w.morphs)
        self.assertNotIn(self.x.id,self.w.partial35)
        self.assertTrue(self.w.prevent_plague(self.x,e.id))

    def test_partial(self):
        self.harvest()
        w,x,h = self.w,self.x,self.h
        before = w.regard(h.id,x.id)
        e = self.operate(60)
        self.assertEqual(e.delta['outcome'],'partial')
        self.assertTrue(w.prevent_plague(x,e.id))
        self.assertTrue(w.can_work(x))
        self.assertEqual(w.profession(x),'knight')
        self.assertEqual(w.regard(h.id,x.id),before-DISFIGUREMENT)
        self.assertFalse(w.transformed(x))
        self.assertNotIn(x.id,w.morphs)
        self.assertTrue(w.log[w.partial35[x.id]].delta['sign'])

    def test_troll_is_no_judge_and_hunt_is_no_murder(self):
        self.harvest('troll')
        w,x,h = self.w,self.x,self.h
        child = w.add(x.home,19,True,(x.id,))
        x.order = True
        x.service = h.id
        name = Reader(w).names[x.id]
        self.assertTrue(w.can_judge(x,h,child))
        e = self.operate(85)
        self.assertEqual(e.delta['outcome'],'full')
        self.assertEqual(x.beast,'troll')
        x.learned['mage'] = (None, 0)
        self.assertFalse(w.may_cast(x))
        self.assertIn(x.id,w.dangers)
        self.assertNotIn(x.id,w.s[x.home].people)
        self.assertEqual(Reader(w).names[x.id],name)
        self.assertFalse(w.can_work(x) or w.can_judge(x,h,child) or w.teacher_ready(h,x))
        self.assertFalse(x.order or x.service or x.job is not None)
        self.assertIn(child.id,w.morphs[x.id].past['family'])
        attack = w.record('attack',h.id,x.id,why='hunt',target=x.id)
        w.kill_or_save(h,x,attack,'hunt')
        self.assertEqual(w.log[x.death].delta['liability'],'monster')
        self.assertFalse(any(z.kind=='news' and z.delta.get('fact')==x.death for z in w.log[1:]))
        self.assertNotIn(x.id,w.dangers)

    def test_succession_and_former_king(self):
        self.harvest('troll')
        w,x = self.w,self.x
        group = w.g[x.clan]
        group.ruler = x.id
        heir = w.add(x.home,19,False,(x.id,))
        self.operate(85)
        self.assertEqual(group.ruler,heir.id)
        self.assertFalse(w.ruler(x.id))
        w.succeed(group,heir,x.birth_event,[x.id])
        self.assertNotEqual(group.ruler,x.id)

    def test_death_and_estate(self):
        self.harvest()
        child = self.w.add(self.x.home,20,True,(self.x.id,))
        self.x.receive(47)
        amount = child.money+self.x.money
        e = self.operate(97)
        self.assertEqual(e.delta['outcome'],'death')
        self.assertFalse(self.x.alive)
        self.assertEqual(child.money,amount)
        self.assertNotIn(self.x.id,self.w.grafts)
        self.assertNotIn(self.x.id,self.w.morphs)

    def test_devil_discloses_cost(self):
        self.harvest()
        w = self.w
        e = self.operate(0,w.devil)
        self.assertEqual(e.delta['price'],'laugh')
        choice = w.log[next(k for k,v in e.refs.items() if v=='consent')]
        self.assertEqual(choice.delta['price'],'laugh')
        self.assertLess(choice.id,e.id)
        self.assertIn('laugh',w.scars[self.x.id])
        self.assertFalse(w._surgeon(w.devil))
        w.devil.wake=0
        w._physicians.clear()
        w.devil.alive=False
        self.assertFalse(w._surgeon(w.devil))

    def test_dragon_keeps_single_living_wyrm(self):
        self.harvest('hoard')
        self.operate(96)
        self.assertEqual(self.w.wyrm,self.x.id)
        self.assertEqual([x.id for x in self.w.p.values() if x.alive and x.beast=='hoard'],[self.x.id])
