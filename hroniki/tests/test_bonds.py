"""Детерминированные примеры решений. В проверке нет генерации текста по именам."""
import unittest
from tests.bench import world
from packs.fantasy.base.bonds import SocialWorld, audit_social
from packs.fantasy.base.parties import Member


class SocialTests(unittest.TestCase):
    def setUp(self):
        self.w=w=world(1,1)
        self.x=w.add(0,34,False)
        self.z=w.add(0,31,True)
        self.y=w.add(0,12,False,(self.z.id,))
        self.foe=w.add(0,40,False)
        for p in (self.x,self.z,self.y,self.foe):
            p.simple=False
            p.ambition=2
            p.odd=''
            p.traits=(6,9,2,8)
            p.values['family']=95
            p.values['justice']=90
            p.values['knowledge']=90
            p.receive(200)

    def begin(self,x,key='master'):
        w=self.w
        n=w.record('practice',x.id,why=x.career.trade,rank=x.career.rank)
        w.consider(x,key,n,70)
        return w.current[x.id]

    def test_unequal_attachment_influences_choices(self):
        w,x,z=self.w,self.x,self.z
        event=w.record('treat',z.id,x.id,why='medicine',healed=x.id)
        w.remember()
        self.assertGreater(w.regard(x.id,z.id),w.regard(z.id,x.id))
        self.assertIn(z.id,x.friends)
        self.assertEqual(w.sentiments[x.id,z.id].memory[0][0],event)
        bad=w.record('cheat',z.id,x.id,why='hunt',kept=True)
        w.remember()
        self.assertEqual(x.enemies[z.id],bad)
        self.assertNotIn(z.id,x.friends)

    def test_no_obligation_if_other_person_already_fed_family(self):
        w,x,y=self.w,self.x,self.y
        y.food=n=w.record('hunger',0,why='crop',loc=0,many=[y.id],short=1)
        p=w.promise(x,y,'relief',20,90,n)
        before=x.money
        y.food=0
        w.advance(90)
        self.assertEqual(x.money,before)
        self.assertEqual(w.log[w.promises[p].outcome].kind,'lapsed_word')
        audit_social(w)

    def test_refusal_to_pay_can_start_feud_after_childhood(self):
        w,x,z,y=self.w,self.x,self.z,self.y
        x.traits=(2,1,9,3)
        x.values.update(wealth=100,family=0)
        n=w.record('natural',z.id,why='age',dead=z.id)
        w.die(z,n)
        p=w.promise(x,y,'care',40,180,n,fallen=z.id)
        before=x.money,y.money
        w.advance(180)
        m=w.log[w.promises[p].outcome]
        self.assertTrue(m.delta['deliberate'])
        self.assertEqual((x.money,y.money),before)
        self.assertIn((y.id,'avenge'),w.waiting)
        w.advance(360)
        w.remember()
        a=w.current[y.id]
        self.assertEqual((a.key,a.goal.b),('avenge',x.id))
        self.assertIn(m.id,w.log[a.cause].refs)
        audit_social(w)



if __name__=='__main__':
    unittest.main()
