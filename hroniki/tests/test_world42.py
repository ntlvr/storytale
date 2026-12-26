"""Мир 42: чудо меняет место, место меняет людей. Правила — places/place.py.

Каждая проверка ставит пару «есть причина / нет причины» на маленьком мире и
вызывает настоящие методы. Готовых сюжетов здесь нет, проверяются рычаги.
"""
from unittest import TestCase
from tests.bench import world
from packs.fantasy.places.place import BREAD
from engine.runtime import YEAR, SEASON

SEED=270405


def village(n=12):
    """Мир и селение 0, куда добавлено n взрослых без долгов и вражды."""
    w=world(SEED,1)
    w.wanted40.clear(); w.contacts40.clear()
    folk=[w.add(0,30,i%2==0) for i in range(n)]
    for z in folk:
        z.odd='bold'; z.receive(200); z.traits=[5,5,5,5]; z.intellect=5
        z.enemies.clear(); z.friends.clear(); z.domicile=0
    return w,folk


def hold(w,x,*props,hidden=False):
    for u in w.things40.values():       # дары, с которыми мир начался, здесь не нужны
        u.spent=u.spent or not u.key.startswith('sample')
    m=w.record('held',x.id,why='sample')
    key=f'sample{m}'
    w.items[key]=x.id
    x.goods[key]=m
    t=w.goods40[key]=w.register40(x,m,'item',key,props)
    w.might43[t.origin]=2       # средняя сила, см. things43.power43
    t.hidden=hidden
    w.contacts40.clear()
    return t


class Fields(TestCase):
    def crop(self,hosts):
        w,folk=village()
        w.hosts42[0]={x.id for x in w.adults42(0)[:hosts]}
        s=w.s[0]; s.crop=100
        w.stores[0]=0
        w.settle_harvest(s,list(s.people))
        return w.log[w.last_harvest[0]].delta['fresh']

    def test_fewer_hands_smaller_harvest(self):
        self.assertGreater(self.crop(0),self.crop(14))

    def test_bread_price_follows_shortage(self):
        w,folk=village()
        s=w.s[0]; w.stores[0]=0
        s.crop=len(s.people); calm=w.bread_price42(0)
        s.crop-=10; dear=w.bread_price42(0)
        self.assertEqual(calm,BREAD)
        self.assertGreater(dear,calm)

    def test_guest_money_calls_people_from_field_and_dear_bread_calls_back(self):
        w,folk=village()
        s=w.s[0]; w.stores[0]=0; s.crop=len(s.people)
        w.takings42[w.day//YEAR][0]=1000
        w.works42(s)
        many=len(w.hosts42[0])
        self.assertGreater(many,2)
        s.crop=len(s.people)-20           # хлеб дорожает, поле снова выгодно
        w.works42(s)
        self.assertLess(len(w.hosts42[0]),many)


class Wonders(TestCase):
    def test_lure_brings_paying_guests_only_when_open(self):
        for hidden in (False,True):
            w,folk=village()
            for t in list(w.things40.values()):
                t.hidden=True             # прочие приманки мира молчат
            hold(w,folk[0],'lure',hidden=hidden)
            for b in w.s[0].links:
                for x in w.adults42(b):
                    x.receive(300)
            for _ in range(4):
                w.crowd42(); w.day+=SEASON
            went=[e for e in w.log[1:] if e.kind=='depart' and e.why=='visit42' and e.delta['dest']==0]
            self.assertEqual(bool(went),not hidden)

    def test_chest_does_not_hold_cold(self):
        w,folk=village()
        t=hold(w,folk[0],'cold',hidden=True)
        w.radiate42()
        self.assertEqual(w.state42[0,'cold'][2],t.origin)
        self.assertTrue(w.spoilt42[0] and w.chilled.get(0))

    def test_secret_cause_is_blamed_on_someone_else_more_often(self):
        w,folk=village()
        t=hold(w,folk[0],'cold')
        def right():
            return sum(w.blame42(w.p[i],0,'cold',t)[0]=='thing' for i in w.p if w.adult(w.p[i]))
        seen=right(); t.hidden=True; secret=right()
        self.assertGreater(seen,secret*2)

    def test_smart_find_true_cause_more_often(self):
        w,folk=village()
        t=hold(w,folk[0],'cold')
        def right(wits):
            for x in w.p.values():
                x.intellect=wits
            return sum(w.blame42(w.p[i],0,'cold',t)[0]=='thing' for i in w.p if w.adult(w.p[i]))
        self.assertGreater(right(9),right(1)*2)


class Pact(TestCase):
    def test_no_departure_in_the_middle_of_a_pact(self):
        w,folk=village()
        x=folk[0]; dest=w.s[0].links[0]
        w.pacting41=True
        self.assertFalse(w.depart(x,dest,'return_price',folk[1].id))
        self.assertTrue(w.local(x,0))
        w.pacting41=False
        w.life_month()
        self.assertIn(x.id,w.trips)


class Together(TestCase):
    def angry(self,traits):
        """Селение год терпит холод от вещи у первого жителя."""
        w,folk=village()
        t=hold(w,folk[0],'cold'); folk[0].traits=traits
        for _ in range(5):                # холод без перерыва дольше FELT дней
            w.radiate42(); w.day+=SEASON
        for x in w.adults42(0):
            x.intellect=10
        start=len(w.log); w.assembly42(w.s[0])
        return w,t,[e.kind for e in w.log[start:]]

    def test_loyal_owner_yields_greedy_one_fights(self):
        w,t,kinds=self.angry([2,9,2,5])
        self.assertIn('assembly',kinds); self.assertIn('yield42',kinds)
        w,t,kinds=self.angry([9,1,9,5])
        self.assertIn('brawl42',kinds)

    def test_no_trouble_no_assembly(self):
        w,folk=village()
        w.news42[0].clear(); w.left42[0].clear(); w.s[0].famine=0
        self.assertFalse(w.state42)
        n=len(w.log); w.assembly42(w.s[0])
        self.assertEqual(len(w.log),n)

    def test_robbed_neighbour_keeps_loot_hidden_until_thief_leaves(self):
        w,folk=village()
        for u in list(w.things40.values()):
            u.spent=u.spent or 1
        a,b=folk[:2]
        t=hold(w,a,'lure'); b.traits=[5,5,9,5]
        n=w.record('item_change',b.id,a.id,why='steal',loc=0,refs={t.origin:'custody'},carrier=t.origin,previous=a.id,owner=b.id)
        w.handoff40(t,b,n); w.items[t.key]=b.id; t.hidden=True
        w.show42()
        self.assertFalse(t.hidden)
        self.assertNotEqual(b.home,a.home)

    def test_exile_changes_home_and_lord_protects_servant(self):
        w,folk=village()
        a,b,c=folk[:3]
        n=w.record('held',a.id,why='sample')
        w.banish42(a,b,'carrier',n)
        self.assertNotEqual(b.domicile,0); self.assertNotIn(b.id,w.trips)
        c.service=w.g[0].ruler
        w.banish42(a,c,'carrier',n)
        self.assertEqual(c.home,0)
        self.assertIn((0,c.id),w.guarded42)
