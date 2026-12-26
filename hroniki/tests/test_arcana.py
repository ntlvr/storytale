"""Контрфактические проверки. Меняется состояние мира, правила остаются общими."""
from tests.bench import be
from unittest import TestCase
from tests.bench import world
from unittest.mock import patch
from packs.fantasy.chapters import world_type
from packs.fantasy.data.arts import Offer,Need,options,GIFTS
from packs.fantasy.telling.arcane_words import audit_arts
from packs.fantasy.base.gear import Item


class Composition(TestCase):
    def test_new_source_and_joint_requirement(self):
        # Ни один вид из этого теста не зарегистрирован в движке.
        smith=Offer(11,11,'ordinary',{'forging':92})
        unknown=Offer(12,12,'meteor',{'heat':4})
        needs=[Need('forge',80),Need('thaw',60),Need('guard',40)]
        works=options(needs,[smith,unknown])
        self.assertEqual({n.job for n,g,p in works},{'forge','guard','thaw'})
        self.assertEqual(next(g for n,g,p in works if n.job=='forge'),(smith,unknown))
        self.assertFalse(options(needs,[smith]))
        self.assertTrue(options(needs,[smith],{'forge':{'heat':2}}))
        self.assertFalse(options([needs[0]],[Offer(12,12,'fire',{'heat':2}),
                                            Offer(12,12,'smith',{'forging':100})]))

    def test_skills_are_not_additive(self):
        self.assertFalse(options([Need('forge',50)],[
            Offer(i,i,'learner',dict(forging=35,heat=2)) for i in (1,2)]))
        self.assertTrue(options([Need('mine',20)],[
            Offer(i,i,'wind',GIFTS['wind']) for i in (1,2)]))


class Service(TestCase):
    def setUp(self):
        w=self.w=world(1,1)
        self.s=s=w.s[11]
        self.x=x=w.add(s.id,30,False)
        be(w,x,'necromancer',25)
        x.receive(1000)
        self.y=y=w.add(s.id,60,False)
        y.career.trade='forging'
        y.career.rank=100
        y.skills[0]=5
        y.career.last=w.record('practice',y.id,why='forging',rank=100,trade='forging',shifts=47)
        n=w.record('natural',y.id,why='age',dead=y.id)
        w.die(y,n)
        self.bond=w.bind(x,y.id)
        self.assertTrue(self.bond)
        self.assertNotIn(y.id,s.people)
        self.assertFalse(y.alive)
        self.assertFalse(w.bind(x,y.id))

    def tick(self):
        w=self.w
        w.day+=90
        w.t+=1

    def test_same_body_switches_as_needs_change(self):
        w,x,y,s=self.w,self.x,self.y,self.s
        z=w.risen[y.id]
        client=w.add(s.id,25,False)
        client.career.trade='guard'
        client.receive(10000)
        client.equipment['weapon']=Item('копьё',0,'physical')
        # Один и тот же набор доступных рук. Убираем только остальных кандидатов.
        with patch.object(w,'targets',return_value=[x.id,client.id]),patch.object(w,'person_gifts',return_value=[]):
            s.famine=w.record('hunger',0,loc=s.id,many=[x.id],why='crop',short=1)
            w.allocate(s)
            self.assertEqual(z.job,'farm')
            self.assertGreater(w.fertility[s.id],0)
            w.allocate(s)
            self.assertEqual(z.shifts,1)
            self.tick()
            w.allocate(s)
            self.assertEqual(z.job,'forge')
            self.assertEqual(client.equipment['weapon'].source,z.last)
            self.assertEqual(client.equipment['weapon'].name,'меч')
            self.tick()
            before=x.money
            w.allocate(s)
            self.assertEqual(z.job,'mine')
            self.assertEqual(x.money-before,2*w.d.JOB_PAY)
            self.assertEqual(w.log[z.last].delta['team'][0]['wage'],0)
            self.tick()
            client.service=w.g[s.group].ruler     # защита нужна тому, кто служит в войну
            w.g[s.group].war=w.record('war',x.id,why='land')
            w.allocate(s)
            self.assertEqual(z.job,'guard')
            protected=w.p[w.log[z.last].c]
            before=w.strength(protected)
            self.assertIn(z.last,w.power_refs(protected))
            self.tick()
            self.assertLess(w.strength(protected),before)
        audit_arts(w)

    def test_legendary_sword_requires_skill_material_and_ore(self):
        w,x,y=self.w,self.x,self.y
        source=w.record('drop',x.id,why='harvest',material='horn',lot=1)
        horn=w.issue('horn',x,source)
        self.assertNotEqual((w.use_for(x,horn) or [0,''])[1],'blade')
        ore=w.record('smelt',x.id,why='mining',rank=90,metal=1)
        w.iron.append(ore)
        use=w.use_for(x,horn)
        self.assertEqual(use[1],'blade')
        sword=w.make(x,horn,use)
        e=w.log[sword.source]
        self.assertEqual((e.a,e.c,e.delta['rank']),(x.id,y.id,100))
        self.assertEqual(sword.owner,x.id)
        self.assertIn(self.bond,e.refs)
        self.assertIn(ore,e.refs)
        self.assertEqual(horn.used,e.id)
        self.assertFalse(w.iron)
        self.assertFalse(w.service_ready(y.id))
        self.assertIsNone(w.make(x,horn,use))
        audit_arts(w)

    def test_presence_soul_and_death(self):
        w,x,y=self.w,self.x,self.y
        x.prisoner=5
        self.assertFalse(w.artisan_for(x,'blade'))
        x.prisoner=0
        w.saved_souls[y.id]=w.record('soul_return',x.id,y.id,why='underworld',refs={y.death:'dead'})
        w.release_body(y.id,w.saved_souls[y.id],'soul')
        self.assertFalse(w.bind(x,y.id))
        self.assertNotIn(y.id,w.risen)
        audit_arts(w)

    def test_owner_death_ends_work(self):
        w,x,y=self.w,self.x,self.y
        n=w.record('natural',x.id,why='age',dead=x.id)
        w.die(x,n)
        self.assertFalse(w.risen)
        self.assertEqual(w.hits['unbound'],1)
        self.assertFalse(w.available_grave(y.id,y.home))
        audit_arts(w)

    def test_site_and_ownership(self):
        w,x,y=self.w,self.x,self.y
        self.assertFalse(w.available_grave(y.id,12))
        self.assertFalse(w.offers(12,[],[Need('farm',80)]))
        w.scars[x.id]={'magic':self.bond}
        self.assertFalse(w.artisan_for(x,'blade'))
        self.assertFalse(w.offers(11,[],[Need('farm',80)]))
