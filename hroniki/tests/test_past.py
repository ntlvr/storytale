"""Изолированные проверки. Контрольные миры и статистику не затрагивают."""
from tests.bench import be
from unittest import TestCase
from tests.bench import world
from unittest.mock import patch
from packs.fantasy.data.arts import Need,Offer,GIFTS,potential
from packs.fantasy.chapters import world_type
from packs.fantasy.base.gear import Item
from packs.fantasy.telling.past_words import audit_past
from packs.fantasy.telling.arcane_words import audit_arts


class PastTests(TestCase):
    def setUp(self):
        w=self.w=world(1,1)
        self.s=w.s[11]
        x=self.owner=w.add(11,30,False)
        be(w,x,'necromancer',95)
        x.receive(1000)
        x.traits=(5,4,5,5)
        x.values['justice']=50
        a=self.healer=w.add(11,55,True)
        a.career.trade='medicine'
        a.career.rank=86
        self.child=w.add(11,25,True,(a.id,))
        self.child.traits=(0,0,5,1)
        self.child.values['family']=90
        self.other=w.add(11,25,False)
        self.other.traits=(9,9,5,4)
        self.other.receive(1000)

    def raise_worker(self,killer=None):
        w,y=self.w,self.healer
        if killer:
            death=w.record('kill',killer.id,y.id,why='hunt',dead=y.id)
        else:
            death=w.record('natural',y.id,why='age',dead=y.id)
        w.die(y,death,killer)
        n=w.bind(self.owner,y.id)
        self.assertTrue(n)
        self.offer=Offer(y.id,self.owner.id,'dead',w.bodily(y),n)
        return w.risen[y.id]

    def job(self,need):
        p=potential([self.offer],{'heat':2} if need.job=='forge' else {})
        return self.w.execute_work(self.s,need,[self.offer],p,80,{need.job:80})

    def wound(self,x):
        x.hurt=self.w.record('wound',self.other.id,x.id,why='hunt',wounded=x.id)
        return Need('mend',70,x.id,x.hurt)

    def test_daughter_fears_mother_then_accepts_care(self):
        w,y,z=self.w,self.healer,self.child
        self.raise_worker()
        need=self.wound(z)
        self.assertGreater(w.memory_score(need,[self.offer]),w.memory_score(Need('mine',80),[self.offer]))
        self.assertFalse(self.job(need))
        self.assertEqual(z.hurt,need.cause)
        self.assertEqual(w.hits['recoil'],1)
        self.assertEqual(w.hits['reject_aid'],1)
        self.assertTrue(w.service_ready(y.id))
        w.day=180
        w.t=2
        self.assertTrue(self.job(need))
        self.assertFalse(z.hurt)
        self.assertIn(y.id,w.aided[z.id])
        audit_past(w)
        audit_arts(w)

    def test_strong_master_arms_the_killer(self):
        w,y,client=self.w,self.healer,self.other
        be(w,y,'smith',86)
        be(w,client,'guard')     # клинок куют только тому, кому он нужен по делу
        y.traits=(4,4,3,6)
        client.equipment['weapon']=Item('копьё',0,'physical')
        self.raise_worker(client)
        order=Need('forge',60,client.id,reward=40)
        balance=client.money
        # Отказ без платы живой родни невозможен: см. test_binding21.
        self.owner.traits=(4,4,9,9)
        self.assertTrue(self.job(order))
        self.assertEqual(w.hits['forced_service'],1)
        self.assertEqual(client.equipment['weapon'].name,'меч')
        self.assertEqual(client.money,balance-40)
        audit_past(w)
        audit_arts(w)

    def test_village_opposition_can_reverse_decision(self):
        w=self.w
        self.owner.traits=(6,0,2,0)
        self.owner.values['justice']=30
        z=self.raise_worker()
        n=self.job(self.wound(self.other))
        self.assertTrue(n)
        w.day=720
        w.t=8
        w.burial_request(z)
        decision=w.log[w.petitions[z.body][0]]
        self.assertEqual(decision.kind,'keep_bound')
        opposition=next(w.log[i] for i,tag in decision.refs.items() if tag=='opposition')
        self.assertIn(n,opposition.refs)
        self.assertEqual(opposition.a,self.other.id)
        self.assertGreaterEqual(decision.delta['mercy'],40+2*6)
        self.assertIn(z.body,w.risen)
        audit_past(w)

    def test_family_can_end_service(self):
        w=self.w
        z=self.raise_worker()
        self.job(Need('farm',70))
        self.owner.traits=(5,9,0,0)
        w.day=720
        w.t=8
        w.burial_request(z)
        self.assertEqual(w.hits['rest_granted'],1)
        self.assertNotIn(z.body,w.risen)
        self.assertFalse(w.bind(self.owner,z.body))
        audit_past(w)
        audit_arts(w)

    def test_falling_in_love_costs_money_without_marriage(self):
        x,w=self.owner,self.w
        x.traits=(5,9,0,0)
        x.values['family']=100
        z=self.raise_worker()
        self.job(Need('farm',70))
        for t in range(9):
            w.t=t
            w.day=t*90
            w.share_time(z)
        self.assertIn(z.body,w.devotion)
        self.assertFalse(x.spouse)
        before=x.money
        w.burial_request(z)
        self.assertIn(z.body,w.risen)
        self.assertEqual(before-x.money,2*w.d.JOB_PAY)
        self.assertEqual(w.hits['keep_bound'],1)
        audit_past(w)

    def test_one_vow_survives_without_rewriting_death(self):
        w,y=self.w,self.healer
        y.simple=False
        y.ambition=3
        y.career.trade='food'
        hunger=w.record('hunger',0,loc=11,many=[y.id],why='crop',short=1)
        w.consider(y,'grain',hunger,100)
        arc=w.current[y.id]
        z=self.raise_worker()
        self.assertEqual(w.imprints[z.source]['vow'],arc.vow)
        w.close(arc,'dead',y.death)
        farm=Need('farm',70,cause=hunger)
        self.assertGreater(w.memory_score(farm,[self.offer]),0)
        self.job(farm)
        self.assertEqual(arc.status,'dead')
        self.assertEqual(w.hits['old_vow'],1)
        audit_past(w)

    def test_previous_patient_pays_to_break_curse(self):
        w,x,y=self.w,self.other,self.healer
        # Снять чары может только мастер ранга 75 и выше, за восемь смен
        # или четверть кошелька (burdens39.treat39).
        master=be(w,w.add(11,50,True),'healer',90)
        w.record('treat',y.id,x.id,why='medicine',healed=x.id)
        cause=w.record('wish',self.owner.id,why='hunt')
        source=w.hex_person(y,cause)
        self.assertTrue(source)
        self.assertEqual(w.imprints[source]['rank'],86)
        w.observations[source]=(12,0)       # чары изучили, иначе их никто не снимет
        before=x.money
        with patch.object(w,'targets',return_value=[x.id,self.owner.id,y.id,master.id]):
            w.visit_changed(y.id,source)
        self.assertNotIn(y.id,w.hexes)
        self.assertEqual(before-x.money,max(8*w.d.JOB_PAY,before//4))
        audit_past(w)

    def test_creature_remembers_an_attack(self):
        w=self.w
        creature=next(w.p[i] for i in w.wild if w.p[i].beast=='herd')
        loc=creature.home
        attacker=w.add(loc,22,False)
        w.record('attack',attacker.id,creature.id,why='hunt')
        offer=Offer(creature.id,creature.id,'herd',GIFTS['herd'])
        need=self.wound(attacker)
        self.assertFalse(w.execute_work(w.s[loc],need,[offer],offer.powers,70,{'mend':70}))
        self.assertTrue(attacker.hurt)
        self.assertEqual(w.hits['beast_refusal'],1)
