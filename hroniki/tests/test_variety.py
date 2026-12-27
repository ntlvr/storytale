"""Контроль причин. Учебные миры tests.bench не входят в замеры и истории."""
from unittest import TestCase
from unittest.mock import patch

from tests.bench import be, beast, chooses, world
from packs.fantasy.data.arts import craftable
from packs.fantasy.people.skills import SKILLS


class Variety(TestCase):
    def setUp(self):
        self.w=w=world(7,1)
        self.x=be(w,w.add(0,31,False),'miller')
        self.y=be(w,w.add(0,26,True),'healer')
        for a in (self.x,self.y):
            a.traits=(5,5,5,5)
            a.receive(500)
            a.intellect=10
            a.enemies.clear()
            a.blocked=w.t
        self.folk=patch.object(w,'targets',return_value=[self.x.id,self.y.id])
        self.folk.start()
        self.addCleanup(self.folk.stop)

    def test_skill_and_material_are_both_required(self):
        # Результат следует за умением даже у неизвестного ремесла.
        with patch.dict(SKILLS,smith={'новое'}):
            self.assertIn('blade',list(craftable('новое',100,('sharp',),True)))
            for rank,props,ore in [(99,('sharp',),True),(100,('cold',),True),(100,('sharp',),False)]:
                self.assertNotIn('blade',list(craftable('новое',rank,props,ore)))

    def test_client_recovers_before_delivery(self):
        w,x,y=self.w,self.x,self.y
        source=w.record('drop',y.id,why='harvest',material='horn',lot=1)
        lot=w.issue('horn',y,source)
        self.assertIsNone(w.use_for(y,lot))
        x.hurt=w.record('wound',x.id,why='attack',injured=x.id)
        w.gather_orders([x,y])
        use=w.use_for(y,lot)
        self.assertEqual(use[1:],('heal',x.id,x.hurt))
        x.hurt=0
        self.assertIsNone(w.make(y,lot,use))
        self.assertFalse(lot.used)
        x.hurt=use[3]
        w.make(y,lot,use)
        self.assertTrue(lot.used)
        self.assertEqual(w.log[lot.used].refs[use[3]],'need')
        self.assertTrue(w.means(x,'wound'))
        self.assertFalse(w.means(x,'food'))
        self.assertFalse(x.hurt)

    def test_debt_requires_help_and_memory(self):
        w,x,y=self.w,self.x,self.y
        proof=w.record('aid_old',y.id,x.id,why='rescue')
        w.debts29[x.id][y.id]=proof
        y.hurt=w.record('wound',y.id,why='attack',injured=y.id)
        w.help_at_hand(y,y.hurt,'wound')
        self.assertEqual(w.debt34(x.id,y.id),proof)
        x.values['justice']=100
        y.values['freedom']=0
        w.wonder43(x,('heal',),'find',0)
        w.forgotten[x.id,y.id]=proof
        with patch.object(w,'targets',return_value=[x.id]):
            self.assertFalse(w.help_at_hand(y,y.hurt,'wound'))
            w.forgotten.pop((x.id,y.id))
            self.assertTrue(w.help_at_hand(y,y.hurt,'wound'))
        self.assertFalse(y.hurt)
        self.assertFalse(w.debt34(x.id,y.id))
        decision=next(e for e in w.log[1:] if e.kind=='seek_property')
        self.assertEqual((decision.why,decision.refs[proof]),('debt','obligation'))

    def test_barter_moves_both_things_and_no_money(self):
        w,x,y=self.w,self.x,self.y
        a=w.wonder43(x,('gold',),'find',0)
        b=w.wonder43(y,('noise',),'find',0)
        w.might43[a.origin]=3
        cash=(x.money,y.money)
        n=w.record('seek_property',x.id,y.id,why='envy')
        self.assertEqual(w.deal(x,y,b,'take','rob'),'swap')
        w.obtain41(x,b,'envy',n,dict(plan='take',way='rob'))
        self.assertEqual((a.owner,b.owner),(y.id,x.id))
        self.assertEqual(cash,(x.money,y.money))

    def test_starving_guard_with_family_in_crowd(self):
        w,x,y=self.w,self.x,self.y
        king=w.p[w.g[w.s[0].group].ruler]
        y.service=king.id
        x.leadership=king.leadership=20
        y.traits=(5,4,4,6)
        y.oath=w.record('serve',y.id,king.id,why='duty')
        self.assertEqual(w.guard_choice(y,king,x,{x.id}),'guard')
        y.food=w.record('hunger',0,loc=0,why='crop',many=[y.id])
        y.friends[x.id]=y.food
        y.enemies[king.id]=y.food
        self.assertEqual(w.guard_choice(y,king,x,{x.id}),'rebel')

    def test_bread_counts_only_for_the_family_that_received_it(self):
        w,x,y=self.w,self.x,self.y
        king=w.p[w.g[w.s[0].group].ruler]
        child=w.add(0,8,False,(y.id,))
        n=w.record('crown_bread',king.id,loc=0,why='relief',many=[child.id],quantity=1)
        w.news42[0]['fed']=n
        self.assertEqual(w.bread_witness(y,king),n)
        self.assertFalse(w.bread_witness(x,king))
        y.traits=(5,1,1,1)
        king.leadership=x.leadership
        self.assertEqual(w.guard_choice(y,king,x,{x.id}),'stay')
        self.assertEqual(w.guard_choice(y,king,x,{x.id},n),'guard')
        w.forgotten[y.id,king.id]=n
        self.assertFalse(w.bread_witness(y,king))

    def test_bridge_payment_is_not_tribute(self):
        w=self.w
        b=beast(w,'troll')
        z=be(w,w.add(b.home,29,True),'miller')
        z.receive(200)
        dest=w.s[b.home].links[0]
        before=w.reasons32(b,z,50,2,'toll',())['pay']
        with chooses(w,'pay'):
            w.toll32(b,z,dest)
        self.assertFalse(w.recent_dues(b,z))
        self.assertLess(w.reasons32(b,z,50,2,'toll',w.recent_bridge(b,z))['pay'],before)
        cash=z.money
        with chooses(w,'hide'):
            self.assertGreater(w.toll32(b,z,dest),0)
        self.assertEqual(z.money,cash)

    def test_dead_owner_does_not_keep_a_distant_den(self):
        w=self.w
        b=beast(w,'troll')
        remote=next(i for i in w.s if i!=b.home and i not in w.lairs)
        w.lairs[remote]=b.id
        n=w.record('natural',b.id,why='age',dead=b.id)
        w.die(b,n)
        self.assertNotIn(b.id,w.lairs.values())

    # ---------- Ревью Claude, 2026-12-27 ----------
    def jail(self,site):
        """x сидит в темнице места site, y — мастер в другом селе. Выход: (make, пленение)."""
        w,x,y=self.w,self.x,self.y
        w.move(x,site,0)
        king=w.p[w.g[w.s[site].group].ruler]
        cell=w.record('capture',king.id,x.id,why='uprising',loc=site,prisoner=x.id)
        x.prisoner,x.capture=king.id,cell
        w.captives[x.id]=cell
        return w.record('make',y.id,x.id,why='key'),cell

    def test_key_travels_to_the_cell(self):
        # Замок открывается у темницы и не раньше, чем туда доехал гонец.
        w,x,y=self.w,self.x,self.y
        site=w.s[0].links[0]
        made,cell=self.jail(site)
        w.carry_key(y,x,made,cell,0,made)
        self.assertTrue(x.prisoner)
        steps=[]
        with patch.object(w,'schedule',side_effect=lambda d,f,*a:steps.append((d,f,a))):
            w.carry_key(y,x,made,cell,0,made)
            while steps:
                days,call,args=steps.pop(0)
                self.assertGreater(days,0)
                call(*args)
        self.assertFalse(x.prisoner)
        opened=[e for e in w.log[1:] if e.kind=='unlock'][-1]
        self.assertEqual((opened.loc,opened.refs[made],opened.refs[cell]),(site,'key','cell'))

    def test_late_key_opens_nothing(self):
        # Узника уже отпустили и схватили снова: старый ключ не подходит.
        w,x,y=self.w,self.x,self.y
        made,cell=self.jail(0)
        x.capture=cell+1
        w.carry_key(y,x,made,cell,0,made)
        self.assertTrue(x.prisoner)
        self.assertEqual(w.log[-1].kind,'key_late')

    def test_hidden_yard_sends_the_beast_next_door(self):
        w=self.w
        b=beast(w,'dragon') if 'dragon' in w.d.BEASTS else beast(w,'hoard')
        a,c=(be(w,w.add(b.home,30,True),'miller') for _ in range(2))
        a.receive(9000)
        c.receive(8000)
        a.intellect=c.intellect=99
        with patch.object(w,'targets',return_value=[a.id,c.id]),chooses(w,'hide'):
            w.tribute32(b)
        rows=[e for e in w.log[1:] if e.kind=='threat_demand' and e.why=='tribute' and e.a==b.id][-2:]
        self.assertEqual([e.b for e in rows],[a.id,c.id])
        self.assertIn('passed_by',rows[1].refs.values())

    def test_betrayed_neighbour_becomes_an_enemy(self):
        w,x,y=self.w,self.x,self.y
        m=w.record('betrayal32',y.id,x.id,why='tribute')
        x.traits,x.odd=(7,3,3,7),''
        w.accuse_betrayer(x,y,m)
        self.assertEqual(x.enemies.get(y.id),m)
        self.assertTrue(any(g.key=='avenge' and g.b==y.id for g in x.goals))
