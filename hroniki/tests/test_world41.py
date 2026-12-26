"""Мир 41: каждое правило проверяется парой «с вещью и без неё».

Мир берётся маленький, чудовище ставится рядом с человеком руками, удар
наносит НАСТОЯЩИЙ старый метод (petrify, ambush, feed), а не копия.
Правила — в things/wits.py, things/shields.py, things/lasting.py.
"""
from unittest import TestCase
from packs.fantasy.base.courage import world
from packs.fantasy.things.wits import CRAFT_RANK
from engine.runtime import YEAR, SEASON

SEED=270405


def setup(beast=None):
    """Двое взрослых в селении 0 и, если надо, чудовище там же."""
    w=world(SEED,1)
    w.wanted40.clear(); w.contacts40.clear()
    x,y=w.add(0,30,False),w.add(0,28,True)
    for z in (x,y):
        z.odd='home'; z.receive(200); z.traits=[5,5,5,5]; z.intellect=5
        z.enemies.clear(); z.friends.clear()
    n=w.record('held',x.id,why='sample')
    b=None
    if beast:
        b=next(w.p[i] for i in w.dangers if w.p[i].beast==beast) if any(
            w.p[i].beast==beast for i in w.dangers) else None
        if b:
            w.lairs={s:i for s,i in w.lairs.items() if i!=b.id and s!=0}
            w.s[b.home].people.pop(b.id,None)
            b.home=0; w.s[0].people[b.id]=1; w.lairs[0]=b.id
            w.trips.pop(b.id,None)
    return w,x,y,b,n


def hold(w,x,n,*props,kind='item',key='looking_glass'):
    """Дать x вещь с нужными свойствами, минуя мировые запасы."""
    m=w.record('held',x.id,why='sample')
    if kind=='item':
        key=f'{key}{m}'
        w.items[key]=x.id
    t=w.register40(x,m,kind,key,props,expires=w.day+YEAR)
    w.contacts40.clear()
    return t


class Guards(TestCase):
    def kinds(self,w,start):
        return [e.kind for e in w.log[start:]]

    def test_mirror_stops_gaze(self):
        for has in (0,1):
            w,x,y,b,n=setup('basilisk')
            self.assertTrue(b)
            if has:
                hold(w,y,n,'mirror')
            w.petrify(b,y,n)
            self.assertEqual(y.id in w.stone,not has)
            # Отражённый взгляд пугает само чудовище.
            self.assertEqual(bool(w.disabled41(b.id)),bool(has))

    def test_mirror_does_not_stop_claws_but_ward_does(self):
        for prop,stops in (('mirror',False),('ward',True)):
            w,x,y,b,n=setup('basilisk')
            hold(w,y,n,prop)
            start=len(w.log)
            # Природу удара задаёт способ нападения, а не вид чудовища.
            y.blocked=w.t+1       # обороняться занят, работает только щит
            w.ambush(b,y,'road',n)
            self.assertEqual('blow_stopped' in self.kinds(w,start),stops)
            self.assertEqual('attack' in self.kinds(w,start),not stops)

    def test_hidden_thing_does_not_guard_and_guard_recharges(self):
        w,x,y,b,n=setup('basilisk')
        t=hold(w,y,n,'ward'); t.hidden=True
        self.assertFalse(w.shield41(y,b,'claws',n))
        t.hidden=False
        self.assertTrue(w.shield41(y,b,'claws',n))
        self.assertFalse(w.shield41(y,b,'claws',n))
        w.day+=SEASON
        self.assertTrue(w.shield41(y,b,'claws',n))
        hold(w,y,n,'mirror')           # обычная вещь не выдыхается
        self.assertTrue(w.shield41(y,b,'gaze',n))
        self.assertTrue(w.shield41(y,b,'gaze',n))

    def test_failed_hope_teaches(self):
        w,x,y,b,n=setup('basilisk')
        w.hopes41[y.id]=[('mirror','claws',n,w.day+YEAR)]
        w.dashed41(y,n,'claws')
        self.assertEqual(w.lore41[y.id]['mirror','claws'][0],False)
        self.assertEqual(w.belief41(y,'mirror','claws',False,'fear')[:2],(False,'seen'))
        # Свидетель запомнил то же самое.
        self.assertEqual(w.lore41[x.id]['mirror','claws'][0],False)


class Belief(TestCase):
    def share(self,iq,truth):
        """Доля верящих среди 400 разных людей с умом iq, без ремесла."""
        w,x,*_=setup()
        x.intellect=iq; x.career.rank=0
        old=x.id; hits=0
        for i in range(10**6,10**6+400):
            x.id=i
            hits+=w.belief41(x,'mirror','web' if not truth else 'gaze',truth,'fear')[0]
        x.id=old
        return hits/400

    def test_wits_change_knowledge(self):
        self.assertGreater(self.share(10,True),.9)
        self.assertLess(self.share(1,True),.45)
        self.assertEqual(self.share(10,False),0)
        self.assertGreater(self.share(1,False),.4)

    def test_craft_knows(self):
        w,x,*_=setup()
        x.intellect=1; x.career.trade='forging'; x.career.rank=CRAFT_RANK
        self.assertEqual(w.belief41(x,'mirror','gaze',True,'fear')[:2],(True,'craft'))
        self.assertEqual(w.belief41(x,'mirror','web',False,'fear')[:2],(False,'craft'))

    def test_belief_is_stable(self):
        w,x,*_=setup()
        self.assertEqual(*(w.belief41(x,'light','web',True,'fear') for _ in range(2)))


class Aim(TestCase):
    def test_bystander_is_not_robbed(self):
        """Месть одному не даёт повода красть у другого."""
        w,x,y,_,n=setup()
        z=w.add(0,33,False)
        t=hold(w,z,n,'sharp')
        e=w.record('held',y.id,why='sample')
        self.assertEqual(w.reach41(x,t,'revenge',y,w.log[e]),'ask')
        self.assertEqual(w.reach41(x,t,'revenge',z,w.log[e]),'rob')

    def test_honest_envy_does_not_steal(self):
        w,x,y,_,n=setup()
        t=hold(w,y,n,'gold')
        x.spend(x.money); x.intellect=5; y.traits=[5,0,0,0]
        x.traits=[9,9,0,0]
        self.assertEqual(w.deal41(x,y,t,'take','rob'),'')
        x.traits=[9,0,9,0]
        self.assertEqual(w.deal41(x,y,t,'take','rob'),'steal')

    def test_smart_thief_sees_he_will_be_caught(self):
        w,x,y,_,n=setup()
        t=hold(w,y,n,'gold')
        x.spend(x.money); x.traits=[0,0,9,0]; y.traits=[5,9,0,9]
        for iq,path in ((9,''),(3,'steal')):
            x.intellect=iq
            self.assertEqual(w.deal41(x,y,t,'take','rob'),path)


    def test_nobody_steals_back_what_cannot_return(self):
        w,x,y,_,n=setup()
        for key,plans in (('craft',set()),('voice',{'return'})):
            m=w.record('maim',y.id,why='pact',loss=key)
            t=w.register40(x,m,'price',key,('noise',))
            got={p[0] for p in w.plans41(x,'love',y,w.log[n],t)}
            self.assertEqual(got&{'return'},plans)


class Lasting(TestCase):
    def test_lured_beast_strikes_current_holder(self):
        """Кому подкинули приманку, к тому и пришли."""
        for planted in (0,1):
            w,x,y,b,n=setup('basilisk')
            t=hold(w,x,n,'gold',kind='portion',key='bait')
            if planted:
                self.assertTrue(w.change40(t,x,y,'plant',n))
            w.guests41=[(b.id,t.origin,n,w.day+SEASON)]
            w.visit41()
            self.assertEqual(set(w.stone)&{x.id,y.id},{y.id if planted else x.id})

    def test_hidden_lure_is_silent(self):
        for hidden in (0,1):
            w,x,y,b,n=setup('basilisk')
            t=hold(w,x,n,'gold'); t.hidden=bool(hidden)
            w.guests41=[(b.id,t.origin,n,w.day+SEASON)]
            w.visit41()
            self.assertEqual(x.id in w.stone,not hidden)

    def test_beast_gets_used_to_a_trick(self):
        w,x,y,b,n=setup('basilisk')
        self.assertTrue(w.works41(b,'fear'))
        w.tricks41[b.id,'fear']=3,w.day
        self.assertFalse(w.works41(b,'fear'))
        self.assertTrue(w.works41(b,'cold'))
        w.day+=5*YEAR
        self.assertTrue(w.works41(b,'fear'))

    def test_devil_answers_once(self):
        w,x,y,_,n=setup()
        if not w.devil:
            self.skipTest('в этом зерне дьявола нет')
        t=hold(w,x,n,'heal')
        m=w.record('item_change',x.id,w.devil.id,why='steal',refs={n:'motive'},
                   carrier=t.origin,previous=w.devil.id,owner=x.id)
        x.traits=[2,5,5,5]
        w.answer41()
        self.assertEqual(t.owner,x.id)          # пока не заметил
        w.day+=SEASON
        w.answer41()
        self.assertEqual(t.owner,w.devil.id)    # трус отдал
        self.assertFalse(w.owed41)

    def test_third_quarrel_is_settled(self):
        w,x,y,_,n=setup()
        start=len(w.log)
        for i in range(3):
            w.record('item_change',x.id,y.id,why='steal',refs={n:'motive'},carrier=n)
        self.assertEqual([e.kind for e in w.log[start:]].count('feud_end'),1)

    def test_storage_does_not_freeze_the_mage(self):
        w,x,y,_,n=setup()
        w.emissions40.append((x.id,n))
        w.flush40()
        self.assertFalse(w.active40(x.id,'cold'))


class Sharp(TestCase):
    def test_wounded_is_not_sharp(self):
        w,x,y,_,n=setup()
        self.assertTrue(w.expose40(x,y,'sharp',n))
        self.assertFalse(w.active40(y.id,'sharp'))
