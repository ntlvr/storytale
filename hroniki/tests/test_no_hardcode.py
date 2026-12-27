"""Мир не расписан заранее: правила держатся на свойствах, повадках и умениях.

Каждая проверка здесь отвечает на вопрос «а если появится новое?»: новая вещь,
новое чудовище, новое ремесло должны жить по общим правилам без правок в коде.
Связано: things/means.py, people/answers.py, creatures/kinds.py, people/skills.py, deeds/feats.py, base/land.py.
"""
import re
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from packs.fantasy.deeds import feats; from packs.fantasy.creatures import kinds; from packs.fantasy.people import skills
from packs.fantasy.base.courage import world as living_world
from tests.bench import be,beast,chooses,world

PACK=Path(__file__).parent.parent/'packs'/'fantasy'


class Things(unittest.TestCase):
    """Помогает свойство вещи, а не её имя."""
    def setUp(self):
        self.w=world(5,1)
        self.x=self.w.add(0,30,False)

    def strong(self,*props):
        """Вещь силы 3: сила — жребий, поэтому берём первую такую."""
        for _ in range(60):
            t=self.w.wonder43(self.x,props,'find',0)
            if self.w.power43(t)==3:
                return t
            t.spent=True

    def test_any_mirror_reflects(self):
        self.assertIsNone(self.w.thing_for(self.x,'reflect'))
        t=self.w.wonder43(self.x,('mirror',),'find',0)
        self.assertIs(self.w.thing_for(self.x,'reflect'),t)

    def test_only_strong_healing_returns_from_death(self):
        t=self.strong('heal')
        self.assertIs(self.w.thing_for(self.x,'death'),t)
        self.w.might43[t.origin]=2
        self.assertIsNone(self.w.thing_for(self.x,'death'))
        self.assertIs(self.w.thing_for(self.x,'wound'),t)
        self.assertIsNone(self.w.thing_for(self.x,'food'))
        food=self.strong('nourish')
        self.assertIs(self.w.thing_for(self.x,'food'),food)
        self.assertIsNone(self.w.thing_for(self.x,'death'))

    def test_buried_thing_does_not_help(self):
        t=self.w.wonder43(self.x,('truth',),'find',0)
        t.hidden=True
        self.assertIsNone(self.w.thing_for(self.x,'lie'))


class Answers(unittest.TestCase):
    """Один повод, разные люди, разные ответы. Опыт меняет выбор."""
    def test_people_differ_and_choice_is_repeatable(self):
        w=world(5,1)
        rows=dict(a=50,b=50,c=50)
        first=[w.answer(w.p[i],'test',rows) for i in w.p]
        self.assertGreater(min(Counter(first).values()),len(first)//6)
        self.assertEqual(first,[w.answer(w.p[i],'test',rows) for i in w.p])

    def test_impossible_answer_is_never_chosen(self):
        w=world(5,1)
        self.assertEqual({w.answer(w.p[i],'test',dict(a=None,b=0)) for i in w.p},{'b'})

    def test_failure_teaches(self):
        w=world(5,1)
        x=w.add(0,30,False)
        rows=dict(a=60,b=50)
        old=w.answer(x,'test',rows)
        for _ in range(4):
            w.lesson(x,'test',old,False)
            w.lesson(x,'test','b' if old=='a' else 'a',True)
        self.assertNotEqual(w.answer(x,'test',rows),old)


class Kinds(unittest.TestCase):
    def test_unknown_creature_lives_by_its_traits(self):
        """Вид, которого нет в правилах: достаточно строки с повадками."""
        w=world(5,1)
        x=beast(w,'spider')
        y=w.add(x.home,30,False)
        be(w,y,'miller')
        dest=w.s[x.home].links[0]
        x.beast='выдуманный'
        self.assertIsNone(w.hindrance(x,y,dest))
        with patch.dict(kinds.KIND,{'выдуманный':frozenset(('toll',))}):
            self.assertEqual(w.hindrance(x,y,dest)[0],'toll')
        with patch.dict(kinds.KIND,{'выдуманный':frozenset(('web',))}):
            self.assertEqual(kinds.habit(x),'web')

    def test_every_habit_has_a_rule(self):
        w=world(5,1)
        for h in kinds.HABITS:
            self.assertTrue(callable(getattr(w,'act_'+h)),h)

    def test_rules_do_not_name_species(self):
        """Правило вида x.beast=='troll' возвращает хардкод. Вид законен только
        в словах рассказа, каталогах и там, где он и создаётся."""
        words={'hoard','frost','troll','wood_spirit','spider','basilisk','ghoul','skeleton','firebird'}
        found=[]
        for f in PACK.rglob('*.py'):
            for n,line in enumerate(f.read_text(encoding='utf8').splitlines(),1):
                m=re.search(r"\.beast\s*(?:==|!=)\s*'(\w+)'",line)
                if m and m[1] in words and 'assert' not in line and f.name not in TELLERS:
                    found.append(f'{f.name}:{n}')
        self.assertFalse(found)


# Рассказчики подбирают слова под вид («дракон улетел»), им его знать положено.
TELLERS={"tell244.py","guild_reader.py"}


class Skills(unittest.TestCase):
    def test_new_trade_gets_rules_by_one_word(self):
        w=world(5,1)
        x=be(w,w.add(0,30,False),'miller')
        x.career.trade='выдуманное'
        self.assertFalse(skills.skilled(x,'path'))
        with patch.dict(skills.SKILLS,{'path':frozenset(('выдуманное',))}):
            self.assertTrue(skills.skilled(x,'path'))


class Feats(unittest.TestCase):
    def test_every_trouble_has_choice(self):
        """У беды не меньше двух путей. Исключение одно: людей из опасной
        долины можно только увести."""
        for k,t in feats.TROUBLES.items():
            ways=sum(bool(v) for v in (t.force,t.slay,t.cures,t.guile,t.gift,t.labour))
            self.assertTrue(ways>=2 or k=='evacuate',k)

    def test_words_exist_for_every_way(self):
        for way in feats.WAYS:
            for k in feats.WON:
                k=k[0] if isinstance(k,tuple) else k
                self.assertTrue(feats.victory(k,way,False) and feats.victory(k,way,True))


class Land(unittest.TestCase):
    def test_worlds_start_different_and_connected(self):
        maps,starts=set(),set()
        for seed in range(6):
            w=living_world(4400+seed,1)
            maps.add(tuple(sorted(w.d.EDGES)))
            starts.add(tuple(sorted(w.items)))
            seen,todo={0},[0]
            while todo:
                for b in w.s[todo.pop()].links:
                    if b not in seen:
                        seen.add(b)
                        todo.append(b)
            self.assertEqual(seen,set(w.s))
            self.assertTrue(all(len(set(s.links))==len(s.links) for s in w.s.values()))
        self.assertEqual(len(maps),6)
        self.assertGreater(len(starts),3)

    def test_same_seed_same_world(self):
        a,b=(living_world(4411,2).run() for _ in range(2))
        self.assertEqual(a.log,b.log)


class Toll(unittest.TestCase):
    def test_each_answer_has_its_own_consequence(self):
        """Заплатил — расстался с монетой, обошёл — потерял дни."""
        for way in ('pay','detour'):
            w=world(5,1)
            x=beast(w,'troll')
            y=be(w,w.add(x.home,30,False),'miller')
            y.receive(100)
            cash=y.money
            with chooses(w,way):
                days=w.toll32(x,y,w.s[x.home].links[0])
            self.assertEqual((y.money<cash,days>0),(way=='pay',way=='detour'))


class Reading(unittest.TestCase):
    """Читатель понимает всё, что мир умеет сделать."""
    def test_every_loss_has_words(self):
        """Утрату называет таблица LOSSES. Раньше чтение знало только руку, зрение и магию."""
        from packs.fantasy.data.troubles_data import LOSSES
        from packs.fantasy.deeds.consequences import consequence_line
        from types import SimpleNamespace as S
        book=S(name=lambda i,c='n':'Ада',v=lambda word,i:word)
        for key,loss in LOSSES.items():
            e=S(kind='maim',delta=dict(loss=key),a=1,b=0,why='')
            self.assertIn(loss.price,consequence_line(book,e)[1])


if __name__=='__main__':
    unittest.main()
