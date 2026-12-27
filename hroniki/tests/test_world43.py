"""Мир 43: разные вещи, действие свойств на село, ответы, амбар, сход, дьявол,
мёртвое войско. Большинство проверок ставят маленький опыт в уже ожившем мире
(20 лет), последняя прогоняет век целиком и считает зерно (audit43)."""
import unittest
from copy import deepcopy
from types import SimpleNamespace
from engine.runtime import YEAR, SEASON
from packs.fantasy.base.courage import world
from packs.fantasy.things.properties import P
from packs.fantasy.places.palace import audit43
from packs.fantasy.base.repeats import repeats
from packs.fantasy.things.things import PLACE, FORMS, MAKES

BASE=None


def lived():
    """Копия мира на двадцатом году: каждый опыт портит свою."""
    global BASE
    if BASE is None:
        BASE=world(43000001,20)
        BASE.run()
    return deepcopy(BASE)


def free(w,loc=None,n=1):
    """n взрослых жителей одного села, ничем не занятых."""
    for s in sorted(w.s.values(),key=lambda s:-len(s.people)):
        if loc is not None and s.id!=loc:
            continue
        rows=[x for x in w.adults42(s.id) if w.travel41(x) and not w.ruler(x.id) and not x.service
              and x.id not in w.current and x.id not in w.teams and x.id not in w.captain]
        if len(rows)>=n:
            return rows[:n]
    raise AssertionError('Нет свободных жителей')


def clear(w):
    """Убрать все прежние чудеса, чтобы опыт видел только своё."""
    for t in w.things40.values():
        t.spent=t.spent or 1
    w.state42.clear()
    w.spoilt.clear()


class Things(unittest.TestCase):
    def test_tables_cover_every_property(self):
        self.assertEqual(set(PLACE),set(P))
        self.assertEqual(set(FORMS),set(P))
        for keys in MAKES.values():
            self.assertLessEqual(set(keys.split()),set(P))

    def test_start_differs_between_worlds(self):
        sets=set()
        for seed in range(43000010,43000016):
            w=world(seed,1)
            old=[e for e in w.log[1:] if e.kind=='wonder43']
            self.assertEqual(len(old),7)
            sets.add((tuple(sorted(w.items)),tuple(tuple(e.delta['props']) for e in old)))
        self.assertEqual(len(sets),6)

    def test_strength_of_thing_decides_good_or_bad(self):
        w=lived(); clear(w)
        x,=free(w)
        t=w.wonder43(x,('warm',),'find',0)
        got=[]
        for m in (1,3):
            w.might43[t.origin]=m
            w.radiate()
            got.append(w.climate42('warm',x.home)[1])
        self.assertGreater(got[0],0)
        self.assertLess(got[1],0)

    def test_every_property_reaches_the_village(self):
        for k in P:
            w=lived(); clear(w)
            x,=free(w)
            t=w.wonder43(x,(k,),'find',0)
            w.might43[t.origin]=3
            w.radiate()
            self.assertIn((x.home,k),w.state42,k)

    def test_chest_holds_light_but_not_noise(self):
        for k,passes in (('light',False),('gold',False),('noise',True),('cold',True)):
            w=lived(); clear(w)
            x,=free(w)
            t=w.wonder43(x,(k,),'find',0)
            w.consume(x,t,'hide',t.last)
            w.radiate()
            self.assertEqual((x.home,k) in w.state42,passes,k)

    def test_buried_thing_is_silent_and_can_be_dug_up(self):
        w=lived(); clear(w)
        x,=free(w)
        t=w.wonder43(x,('cold',),'find',0)
        w.act43(x,t,'bury',t.last)
        w.radiate()
        self.assertNotIn((x.home,'cold'),w.state42)
        w.guess41=lambda i,k,topic:0
        w.births43()
        self.assertNotIn(t.origin,w.buried43)
        self.assertNotEqual(t.owner,x.id)

    def test_wonder_passes_on_death(self):
        w=lived()
        x,=free(w)
        t=w.wonder43(x,('noise',),'find',0)
        w.die(x,w.record('natural',x.id,why='age'))
        self.assertTrue(t.spent or w.p[t.owner].alive and t.owner!=x.id)
        self.assertFalse(t.spent)


class Answers(unittest.TestCase):
    def test_many_answers_to_one_harm(self):
        """На одну и ту же холодную вещь люди отвечают по-разному, и сундук не
        забирает и трети."""
        w=lived()
        h,=free(w)
        t=w.wonder43(h,('cold',),'find',0)
        w.might43[t.origin]=2
        answers=[]
        for x in w.p.values():
            if x.alive and not x.beast and w.adult(x) and x is not h:
                rows=list(w.ways_out(x,t))
                answers.append(max(rows,key=lambda r:r[1])[0])
        shares={a:answers.count(a)/len(answers) for a in set(answers)}
        self.assertGreaterEqual(len(shares),7,shares)
        self.assertLess(shares.get('hide',0),.33,shares)

    def test_plant_reaches_the_enemy(self):
        w=lived()
        x,y=free(w,n=2)
        t=w.wonder43(x,('rot',),'find',0)
        x.enemies.clear()
        x.enemies[y.id]=t.last
        self.assertTrue(w.act43(x,t,'plant',t.last))
        self.assertEqual(t.owner,y.id)

    def test_gift_to_ruler_spoils_the_common_barn(self):
        """Вещь во дворце бьёт по амбару всей страны: правил о гнили для
        этого нет, амбар читает состояние места."""
        w=lived(); clear(w)
        g=next(g for g in w.g.values() if g.ruler and w.p[g.ruler].home==g.seat and w.local(w.p[g.ruler],g.seat))
        king=w.p[g.ruler]
        t=w.wonder43(king,('rot',),'find',0)
        w.might43[t.origin]=3
        w.barn[g.id]=30
        w.sick[g.id]=0
        w.radiate()
        w.store()
        self.assertLess(w.barn[g.id],30)


class Court(unittest.TestCase):
    def test_ruler_comes_home(self):
        w=lived()
        homes=[w.p[g.ruler].home==g.seat for g in w.g.values() if g.ruler and w.free43(w.p[g.ruler])]
        self.assertTrue(homes and sum(homes)>=len(homes)-1)

    def test_nobody_accuses_himself(self):
        w=lived(); clear(w)
        x,=free(w)
        t=w.wonder43(x,('cold',),'find',0)
        w.might43[t.origin]=3
        w.radiate()
        w.blame=lambda x,loc,k,true:('thing',t.origin)
        self.assertIsNone(w.charge43(x,x.home,'cold'))
        w.blame=lambda y,loc,k,true:('person',y.id)
        self.assertIsNone(w.charge43(x,x.home,'cold'))

    def test_exile_never_returns_where_he_was_driven_from(self):
        w=lived()
        x,=free(w)
        seen={x.home}
        for _ in range(4):
            w.banned[x.id].add(x.home)
            w.expel(x,1)
            self.assertNotIn(x.home,seen)
            seen.add(x.home)


class Old(unittest.TestCase):
    def test_fearless_prisoner_may_escape(self):
        w=lived()
        x,=free(w)
        w.scars.setdefault(x.id,{})['fear']=1
        w.afflicted.add(x.id) if hasattr(w.afflicted,'add') else w.afflicted.__setitem__(x.id,1)
        self.assertTrue(w.ban(x.id,'flight'))
        x.prisoner=next(y.id for y in w.p.values() if y.alive and y is not x)
        self.assertFalse(w.ban(x.id,'flight'))

    def test_widower_of_daughter_is_still_family(self):
        w=lived()
        x=next(x for x in w.p.values() if x.alive and not x.beast and any(w.wed43.get(j) for j in x.children))
        child=next(j for j in x.children if w.wed43.get(j))
        y=w.p[next(iter(w.wed43[child]))]
        w.p[child].spouse=y.spouse=0
        self.assertFalse(w.unrelated(x,y))
        self.assertFalse(w.unrelated(y,x))


def start():
    """Мир в первый день. Дьявол там жив наверняка: к двадцатому году его
    в чьей-то истории могли и убить, и опыт над ним терял смысл."""
    return world(43000001,1)


class Devil(unittest.TestCase):
    def thief(self,w,money,wits,charm,voice=True):
        x,=free(w)
        x.spend(x.money)
        x.receive(money)
        x.intellect,x.charm=wits,charm
        if not voice:
            w.scars.setdefault(x.id,{})['voice']=1
        n=w.record('wound',w.devil.id,x.id,why='test')
        w.owed=[(n,w.day)]
        w.answer41()
        return x,[e for e in w.log[n+1:] if e.kind in ('devil_wrath','devil_answer')][0]

    def test_talker_pays_half(self):
        x,e=self.thief(start(),400,9,90)
        self.assertEqual((e.kind,e.why,x.money),('devil_answer','talked',200))

    def test_silent_or_foolish_is_punished(self):
        for args in ((400,2,20),(400,9,90,False)):
            _,e=self.thief(start(),*args)
            self.assertEqual(e.kind,'devil_wrath')

    def test_second_offence_is_death(self):
        w=start()
        x,=free(w)
        w.crimes[x.id]=1
        n=w.record('wound',w.devil.id,x.id,why='test')
        w.owed=[(n,w.day)]
        w.answer41()
        self.assertEqual([e.why for e in w.log[n+1:] if e.kind=='devil_wrath'],['death'])


class Dead(unittest.TestCase):
    def test_only_five_hundred_is_an_army(self):
        w=lived()
        x,=free(w)
        w.lord=x.id
        for size,army in ((499,False),(500,True)):
            w.undead[x.id]=SimpleNamespace(size=size)
            self.assertEqual(bool(w.army43()),army)


class Century(unittest.TestCase):
    def test_grain_and_variety(self):
        w=world(43000002,100)
        w.run()
        audit43(w)
        c=repeats(w)
        for group in ('ответ на вредную вещь','чего испугались','что действует на село','повод схода'):
            n=sum(c[group].values())
            self.assertGreater(len(c[group]),6,group)
            self.assertLess(c[group].most_common(1)[0][1]/n,.4,(group,c[group].most_common(3)))
        self.assertTrue(all(e.a!=e.b for e in w.log[1:] if e.kind in ('assembly','brawl42','banish42','uprising43')))


if __name__=='__main__':
    unittest.main()
