import unittest

from packs.fantasy.base.courage import world
from packs.fantasy.telling.tidings import Message
from packs.fantasy.data.troubles_data import CURSES, INJURIES, LOSSES


class Prices37(unittest.TestCase):
    def setUp(self):
        self.w=w=world(7,2)
        self.x=x=w.add(0,51,True)
        self.child=w.add(0,27,False,(x.id,))
        self.other=w.add(0,21,True,(x.id,))

    def pay(self,key,ward=0,wish='save'):
        w,x=self.w,self.x
        cause=w.record('wish',x.id,why=wish)
        terms=w.offer_price(x,0,ward,wish,{cause:'cause'},key,w.day)
        person=w.log[terms].delta['person']
        source=w.record('pact_due',x.id,w.devil.id,why=wish,refs={terms:'cause'})
        n=w.maim(x,source,key)
        w.log[n].delta['person']=person
        w.activate_pending()
        return n

    def test_prices_are_not_ordinary_wounds(self):
        self.assertFalse(CURSES.keys() & LOSSES.keys())
        before=world(7,2)
        self.assertEqual(self.w.loss_pool,before.loss_pool)
        self.assertTrue(set(self.w.loss_pool)<=set(INJURIES))
        for key in ('estrangement','lineage','gullible','child_years'):
            self.assertNotIn(key,INJURIES)
            self.assertGreater(self.w.price_cost(self.x,key),0)

    def test_reverse_forgetting(self):
        w,x,y=self.w,self.x,self.child
        n=self.pay('estrangement',y.id)
        self.assertEqual(w.know_person(y,x.id),'forgotten')
        self.assertEqual(w.know_person(x,y.id),'known')
        self.assertEqual(w.know_person(self.other,x.id),'known')
        self.assertEqual(w.log[w.forgotten[y.id,x.id]].delta['source'],n)
        x.values['wealth']=0
        w.restore(w.devil,x)
        self.assertNotIn((y.id,x.id),w.forgotten)

    def test_new_identity(self):
        w,x,y=self.w,self.x,self.child
        z=w.add(0,27,False,(x.id,))
        w.returned37[y.id]=z.id
        self.pay('memory',y.id,'return_dead')
        self.assertIn((x.id,z.id),w.forgotten)
        self.assertNotIn((x.id,y.id),w.forgotten)
        self.pay('estrangement',y.id,'return_dead')
        self.assertIn((z.id,x.id),w.forgotten)
        self.assertNotIn((y.id,x.id),w.forgotten)

    def test_personal_choice_and_years(self):
        w,x,y=self.w,self.x,self.child
        x.values['family']=100
        self.assertEqual(w.choose_price37(x,'youth',x.id,0),'child_years')
        n=self.pay('child_years',wish='youth')
        self.assertEqual(w.log[n].delta['aged'],y.id)
        self.assertEqual(w.age_years(y),37)
        self.assertEqual(w.age_years(self.other),21)
        x.values['wealth']=0
        w.restore(w.devil,x)
        self.assertEqual(w.age_years(y),27)

    def test_no_substitute_child_after_death(self):
        w,x,y=self.w,self.x,self.child
        offer=w.offer_price(x,x.id,0,'youth',{},'child_years',w.day+360)
        named=w.log[offer].delta['person']
        self.assertEqual(named,y.id)
        death=w.record('natural',y.id,why='age',dead=y.id)
        w.die(y,death)
        due=w.record('pact_due',x.id,w.devil.id,why='youth',refs={offer:'cause'})
        n=w.maim(x,due,'child_years')
        w.log[n].delta['person']=named
        w.activate_pending()
        self.assertEqual(w.log[n].delta['aged'],x.id)
        self.assertEqual(w.age_years(x),61)
        self.assertEqual(w.age_years(self.other),21)

    def test_barren_either_parent(self):
        w,x,y=self.w,self.x,self.child
        z=w.add(0,34,True)
        self.assertFalse(w.barren37(z,y))
        self.x=y
        self.pay('lineage')
        self.assertTrue(w.barren37(z,y))
        self.assertTrue(w.barren37(y,z))
        self.assertFalse(w.barren37(x,z))

    def test_gullible_believes_enemy(self):
        w,x,y=self.w,self.x,self.child
        source=self.pay('gullible')
        x.enemies[self.other.id]=source
        fact=w.record('capture',self.other.id,y.id,why='raid')
        w.hear(x,Message(fact,'rumor',0,x.id,x.clan,self.other.id,self.other.id,last=fact))
        report=w.log[x.reports['cell',y.id]]
        self.assertGreater(report.delta['confidence'],90)
        self.assertEqual(report.refs[source],'price')

    def test_choice_is_personal(self):
        w,x,y=self.w,self.x,self.child
        x.values.update(family=100,fame=0)
        self.assertEqual(w.choose_price37(x,'save',self.other.id,y.id),'memory')
        x.values.update(family=10,fame=100)
        self.assertEqual(w.choose_price37(x,'save',self.other.id,y.id),'estrangement')
        w.excluded.add((x.id,y.id))
        w.excluded.add((y.id,x.id))
        self.assertNotIn(w.choose_price37(x,'save',self.other.id,y.id),('memory','estrangement'))
