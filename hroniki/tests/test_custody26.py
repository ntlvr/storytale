"""Stage 26, physical possession, access to remains and the limits of an oath."""
from unittest import TestCase

from packs.fantasy.base.audit import replay
from packs.fantasy.data.arts import Offer,Need
from tests.bench import world
from packs.fantasy.things.custody import custody_metrics,watch_custody
from packs.fantasy.base.gear import Item
from packs.fantasy.things.relics import audit as audit_relics


class CustodyTests(TestCase):
    def setUp(self):
        self.w=w=watch_custody(world(31,1))
        self.x=w.add(1,39,False)
        self.y=w.add(1,25,True)
        for x in (self.x,self.y):
            x.hero.quirk=''
            x.equipment['armor']=Item('мантия',1)
            x.equipment['weapon']=Item('меч',1,'physical')

    def death(self,x,kind='natural'):
        n=self.w.record(kind,x.id,why='age' if kind=='natural' else 'seal',dead=x.id)
        self.w.die(x,n)
        return n

    def armor(self):
        w,x=self.w,self.x
        w.record('release',x.id,self.y.id,why='save',free=self.y.id)
        return w.relics[x.equipment['armor'].source]

    def antique(self):
        w,x=self.w,self.x
        site,r=next(iter(w.antiques.items()))
        r.owner=x.id
        w.ruins[site].opened=r.last=w.record('vault_open',x.id,why='explore',ruin=site,artifact=r.name)
        return site,r

    def test_curse_sheds_armor_and_a_neighbour_can_find_it(self):
        w,x,y=self.w,self.x,self.y
        relic=self.armor()
        source=w.hexes[x.id]=w.record('hex',x.id,why='magic',trouble='silk')
        w.pulse(x,source,'start')
        self.assertIsNone(x.equipment['armor'])
        self.assertEqual((relic.owner,relic.place),(0,x.home))
        self.assertIs(w.lost_gear[relic.item.source],relic)
        self.assertNotIn(relic.history[-1],w.power_refs(x))
        self.assertFalse(w._can_receive(x,relic,x.home))
        self.assertTrue(w._can_receive(y,relic,x.home))
        audit_relics(w)
        w.life_month()
        self.assertTrue(relic.owner)
        self.assertNotEqual(relic.owner,x.id)
        self.assertIs(w.p[relic.owner].equipment['armor'],relic.item)
        self.assertEqual(custody_metrics(w)['wrong_holder'],0)
        audit_relics(w)

    def test_far_heir_cannot_use_an_antique_until_pickup(self):
        w,x=self.w,self.x
        heir=w.add(2,21,True,(x.id,))
        origin,r=self.antique()
        w.give('wing',x,0)
        self.death(x)
        self.assertEqual((r.owner,r.place),(0,x.home))
        self.assertEqual(w.log[r.last].delta['claim'],heir.id)
        self.assertFalse(w.antique_power(heir.id,r.effect))
        w.recover_blades([heir])
        self.assertNotIn('wing',heir.goods)
        w.move(heir,r.place,r.last)
        w.recover_antique(origin,r)
        w.recover_blades([heir])
        self.assertEqual(r.owner,heir.id)
        self.assertTrue(w.antique_power(heir.id,r.effect))
        self.assertIn('wing',heir.goods)

    def test_sealed_body_and_gear_do_not_reappear_in_village(self):
        w,x,y=self.w,self.x,self.y
        x.spouse,y.spouse=y.id,x.id
        origin,r=self.antique()
        armor=self.armor()
        w.give('wing',x,0)
        n=w.record('make',x.id,why='blade')
        lot=w.issue('blade',x,n)
        w.transfer(lot,x,n)
        self.death(x,'sealed_inside')
        self.assertFalse(w.available_grave(x.id,x.home))
        self.assertNotIn(x.id,w.burials[x.home])
        self.assertNotIn(x.id,w.local_fallen(y))
        self.assertNotIn('wing',w.items)
        self.assertNotIn(x.id,w.armed)
        self.assertTrue(lot.used)
        self.assertFalse(lot.equipped)
        w.recover_antique(origin,r)
        w.recover_blades([y])
        w.life_month()
        self.assertFalse(r.owner)
        self.assertFalse(armor.owner)
        self.assertNotIn('wing',y.goods)
        audit_relics(w)

    def test_same_village_heir_does_receive_gear(self):
        w,x,y=self.w,self.x,self.y
        x.spouse,y.spouse=y.id,x.id
        _,r=self.antique()
        armor=self.armor()
        w.give('gold',x,0)
        self.death(x)
        self.assertEqual((r.owner,armor.owner,w.items['gold']),(y.id,y.id,y.id))
        stats=custody_metrics(w)
        self.assertEqual((stats['heirloom'],stats['relic_pass'],stats['pass']),(1,1,1))
        self.assertEqual(stats['wrong_holder'],0)
        audit_relics(w)

    def master(self):
        w=self.w
        x=w.add(1,42,False)
        x.receive(800)
        pact=w.record('pact',x.id,w.devil.id,why='test')
        w.devil_lesson(x,pact)
        self.assertEqual(w.profession(x),'necromancer')
        return x

    def raise_all(self):
        w=self.w
        x=self.master()
        worker=w.add(x.home,52,False)
        soldier=w.add(x.home,30,False)
        far=w.add((x.home+1)%len(w.s),25,True)
        self.death(worker)
        self.assertTrue(w.bind(x,worker.id))
        for victim in (far,soldier):
            w.fallen[victim.id]=self.death(victim)
        self.assertEqual(w.local_fallen(x),[soldier.id])
        w.lord=x.id
        w.dark_origin=w.record('dark_lord',x.id,soldier.id,why='necromancer',refs={soldier.death:'dead'})
        w._epic_year()
        self.assertEqual(list(w.legion),[soldier.id])
        w.raise_host()
        self.assertGreater(w.undead[x.id].size,0)
        return x,worker,soldier

    def check_release(self,x,worker,soldier,size):
        w=self.w
        self.assertFalse(w.lord or w.legion or w.risen or w.undead)
        self.assertEqual(w.reconcile()['free_dead'],size)
        self.assertEqual(w.flows['dust'],0)
        replay(w)
        for person in (worker,soldier):
            past=w.departed[person.id]
            self.assertEqual(past['raised_by'],x.id)
            self.assertIn(past['raised_at'],w.log[w.free_dead[person.id]].refs)
            self.assertFalse(w.available_grave(person.id,person.home))
        counts=custody_metrics(w)
        self.assertEqual(counts['remembered_raiser'],2)
        self.assertEqual(counts['active_orphans'],0)
        self.assertEqual(counts['freed_host'],size)
        self.assertEqual(counts['freed_workers'],1)
        self.assertEqual(counts['freed_legion'],1)

    def test_master_dies(self):
        x,worker,soldier=self.raise_all()
        size=self.w.undead[x.id].size
        self.death(x)
        self.check_release(x,worker,soldier,size)

    def test_master_leaves(self):
        w=self.w
        x,worker,soldier=self.raise_all()
        size=w.undead[x.id].size
        d=w.powers[x.id]
        province=w.provinces[d.base]
        d.wealth=17
        before=province.money
        n=w.record('graduation',x.id,w.add(x.home,50,False).id,why='study',key='potter')
        changed=w._change(x,'potter','study',n)
        self.assertEqual(w.log[d.end].why,'career')
        self.assertEqual((province.money,d.wealth),(before+17,0))
        self.assertFalse(w.risen or w.lord)
        w.leave_necromancy(x,changed)
        self.assertEqual(w.profession(x),'potter')
        self.check_release(x,worker,soldier,size)

    def test_relapse_does_not_rebind_the_freed(self):
        w=self.w
        x,worker,soldier=self.raise_all()
        w._change(x,'potter','study',w.record('graduation',x.id,w.add(x.home,50,False).id,why='study',key='potter'))
        new=w.add(x.home,29,True)
        self.death(new)
        n=w.bind(x,new.id)
        self.assertTrue(n)
        self.assertEqual(w.profession(x),'necromancer')
        self.assertEqual(w.job_at(x,n),x.job)
        self.assertIn(worker.id,w.free_dead)
        self.assertIn(soldier.id,w.free_dead)
        self.assertEqual(list(w.risen),[new.id])
        self.assertFalse(w.legion or w.undead)
        self.assertFalse(w.bind(x,worker.id))

    def test_service_cannot_outlive_or_coincide_with_switch_to_mage(self):
        w=self.w
        x,worker,_=self.raise_all()
        start=w.risen[worker.id].source
        dead=Offer(worker.id,x.id,'dead',w.bodily(worker),start)
        spell=Offer(x.id,x.id,'flame',{'heat':4},x.career.entry,cost=w.d.JOB_PAY)
        def assign(team):
            return w.execute_work(w.s[x.home],Need('guard',60),team,{},70,{})
        self.assertIs(assign((dead,spell)),False)
        w._change(x,'potter','study',w.record('graduation',x.id,w.add(x.home,50,False).id,why='study',key='potter'))
        self.assertIs(assign((dead,)),False)

    def test_rust_is_permanent_and_keeps_the_record(self):
        w,x=self.w,self.x
        w.record('epic_win',x.id,w.wyrm,why='epic',feat='tribute')
        key=x.equipment['weapon'].source
        before=w.relics[key].history[-1]
        n=w.hexes[x.id]=w.record('hex',x.id,why='magic',trouble='rust')
        w.pulse(x,n,'start')
        self.assertNotIn(key,w.relics)
        self.assertNotIn(key,w.lost_gear)
        self.assertIsNone(x.equipment['weapon'])
        destroyed=w.log[w.retired_relics[key]]
        self.assertTrue(destroyed.delta['destroyed'])
        self.assertIn(before,destroyed.refs)
        audit_relics(w)

    def test_lost_magic_blocks_both_armies(self):
        w=self.w
        x=self.master()
        w.lord=x.id
        w.dark_origin=w.record('dark_lord',x.id,why='necromancer')
        w.scars[x.id]={'magic':w.record('maim',x.id,why='pact',loss='magic')}
        self.assertFalse(w.can_bind_named(x))
        w.raise_host()
        self.assertFalse(w.undead)
