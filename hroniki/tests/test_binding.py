"""Isolated worlds for the cost of breaking service and for responses to harm."""
from tests.bench import be,hexed
from unittest import TestCase
from tests.bench import world
from unittest.mock import patch

from packs.fantasy.data.arts import Need,Offer,potential
from packs.fantasy.base.binding import audit_binding
from packs.fantasy.chapters import world_type
from packs.fantasy.base.gear import Item
from packs.fantasy.telling.past_words import audit_past
from packs.fantasy.things.relics import audit as audit_relics


class BindingTests(TestCase):
    def setUp(self):
        w=self.w=world(1,1)
        x=self.owner=w.add(11,40,False)
        be(w,x,'necromancer',30)
        x.receive(1000)
        x.traits=(5,4,0,0)
        a=self.body=w.add(11,55,True)
        a.traits=(9,9,0,9)
        a.career.trade='forging'
        a.career.rank=86
        z=self.child=w.add(11,25,True,(a.id,))
        z.traits=(9,9,1,1)
        z.values['family']=95
        z.receive(500)
        self.enemy=w.add(11,25,False)
        self.enemy.receive(1000)

    def tearDown(self):
        audit_binding(self.w)

    def events(self,kind):
        return [e for e in self.w.log[1:] if e.kind==kind]

    def soldier(self):
        w,y,x=self.w,self.body,self.owner
        death=w.record('natural',y.id,why='age',dead=y.id)
        w.die(y,death)
        w.lord=x.id
        w.dark_origin=w.record('necromancer',x.id,why='dark')
        w.legion[y.id]=w.record('dead_rise',x.id,y.id,why='necromancer',
                                refs={death:'dead',w.dark_origin:'origin'},army=1)
        w.life_month()

    def test_meeting_insufficient_and_no_reroll(self):
        w=self.w
        self.child.values['family']=0
        self.soldier()
        self.assertIn(self.body.id,w.legion)
        self.assertTrue(self.events('bind_counter')[0].delta['held'])
        w.life_month()
        self.assertEqual(len(self.events('bind_struggle')),1)
        self.assertFalse(self.events('leave_legion'))
        death=w.record('natural',self.owner.id,why='age',dead=self.owner.id)
        w.die(self.owner,death)
        self.assertNotIn(self.body.id,w.legion)
        freed=self.events('bind_freed')[0]
        self.assertEqual(freed.refs[death],'dead')
        self.assertEqual(freed.refs[self.events('bind_struggle')[0].id],'contest')

    def test_live_relative_loses_something(self):
        w=self.w
        self.soldier()
        self.assertNotIn(self.body.id,w.legion)
        price=self.events('bind_price')[0]
        self.assertEqual(price.why,'sacrifice')
        self.assertEqual(self.events('leave_legion')[0].refs[price.id],'price')
        injury=w.log[w.scars[self.child.id][price.delta['loss']]]
        self.assertEqual(injury.refs[price.id],'cause')
        audit_past(w)

    def test_relic_is_gone(self):
        w,z=self.w,self.child
        z.equipment['weapon']=Item('меч',1,'physical')
        source=w.record('practice',z.id,why='forging',rank=50)
        w._relic_deed(z.id,source,'hunt')
        relic=z.equipment['weapon'].source
        self.assertIn(relic,w.relics)
        self.soldier()
        self.assertIsNone(z.equipment['weapon'])
        self.assertNotIn(relic,w.relics)
        self.assertEqual(self.events('bind_price')[0].delta['relic_id'],relic)
        audit_relics(w)

    def service(self):
        w,x,y,v=self.w,self.owner,self.body,self.enemy
        death=w.record('kill',v.id,y.id,why='hunt',dead=y.id)
        w.die(y,death,v)
        be(w,v,'guard')
        v.equipment['weapon']=Item('копьё',0,'physical')     # клинок куют только тому, кому он нужен по делу
        n=w.bind(x,y.id)
        offer=Offer(y.id,x.id,'dead',w.bodily(y),n)
        need=Need('forge',60,v.id,reward=40)
        return w.execute_work(w.s[11],need,[offer],potential([offer],{'heat':2}),80,{'forge':80})

    def test_disobedience_requires_real_payment(self):
        self.owner.traits=(4,4,6,0)
        self.assertFalse(self.service())
        price=self.events('bind_price')[0]
        self.assertEqual(price.why,'bargain')
        self.assertEqual(price.delta['before'][0]-self.child.money,price.delta['paid'])
        self.assertEqual(self.owner.money-price.delta['before'][1],price.delta['paid'])
        self.assertEqual(self.events('defy_order')[0].refs[price.id],'price')
        self.assertFalse(self.events('forced_service'))

    def test_powerful_master_can_hold_servant(self):
        self.owner.traits=(9,9,9,9)
        self.owner.career.rank=95
        self.body.traits=(2,7,0,2)
        self.assertTrue(self.service())
        self.assertFalse(self.events('defy_order'))
        self.assertFalse(self.events('bind_price'))
        self.assertIn('opposition',self.events('forced_service')[0].refs.values())
        self.assertEqual(self.enemy.equipment['weapon'].name,'меч')

    def hex(self,key):
        w,x=self.w,self.enemy
        m=w.record('cursed_land',x.id,why='magic')
        return hexed(w,x,key,m)

    def test_no_private_cure_including_kin(self):
        w,x=self.w,self.enemy
        self.child.career.trade='medicine'
        self.child.career.rank=95
        self.child.values['family']=99
        x.friends[self.child.id]=1
        n=self.hex('moon')
        w.day=720
        w.aided[self.child.id][x.id]=1
        self.assertIsNone(w.lift_hex(x))
        w.visit_changed(x.id,n)
        self.assertEqual(w.hexes[x.id],n)
        self.assertFalse(self.events('remembered_aid'))

    def test_family_guards_next_moon_and_victim_seeks_revenge(self):
        w,x,y=self.w,self.enemy,self.body
        self.child.traits=(2,9,1,2)
        y.odd=''
        n=self.hex('moon')
        with patch.object(w,'peers',return_value=[y]):
            w.pulse(x,n,'moon')
            w.pulse(x,n,'dawn')
            first=y.hurt
            self.assertTrue(any(g.key=='avenge' and g.b==x.id for g in y.goals))
            self.assertEqual(w.log[w.wolf_watch[x.id]].a,self.child.id)
            w.pulse(x,n,'moon')
            self.assertEqual(y.hurt,first)
            self.assertEqual(w.log[w.journal_tail[n]].why,'restrained')
            w.pulse(x,n,'dawn')
            self.assertFalse(x.beast)
            self.assertGreater(self.child.blocked,w.t)

    def test_broken_goal_becomes_actionable_alternative(self):
        w,x=self.w,self.enemy
        m=w.record('wish',x.id,why='family',goal='family')
        g=w.aim(x,'family',0,0,m,50)
        n=self.hex('widow')
        w.pulse(x,n,'start')
        self.assertTrue(g.cancelled)
        replacement=self.events('redirect')[0]
        self.assertEqual(replacement.refs[m],'abandoned')
        self.assertTrue(any(a.start==replacement.id and w.valid(x,a) for a in x.goals))
