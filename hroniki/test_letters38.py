"""Василиск, свидетели и весть родным."""
import unittest
from unittest.mock import patch

from news_report import audit_post
from packs.fantasy.courage21 import world
from packs.fantasy.tidings import Message


class StoneMailTests(unittest.TestCase):
    def scene(self,stage=38):
        w=world(12,1,stage)
        father=w.add(0,47,False)
        daughter=w.add(1,24,True,(father.id,))
        beast=next(w.p[i] for i in w.dangers if w.p[i].beast=='basilisk')
        w.move(beast,1,0)
        return w,father,daughter,beast

    def sent(self,w,fact):
        return [e for e in w.log[1:] if e.kind=='send' and e.delta['fact']==fact]

    def test_no_source_no_letter(self):
        w,x,y,z=self.scene()
        n=w.petrify(z,y,w.dangers[z.id].last)
        self.assertFalse(self.sent(w,n))
        self.assertFalse(any(e.a==y.id and e.kind in ('risk','first_claim','summons')
                             for e in w.log[n:]))
        self.assertFalse(any(g.key=='escape' for g in y.goals))
        self.assertTrue(any(e.kind=='undelivered_news' and e.why=='no_witness'
                            and e.b==x.id and e.delta['fact']==n for e in w.log[1:]))
        w.advance(20)
        self.assertNotIn(('cell',y.id),x.reports)
        self.assertFalse(any(g.key=='save' and g.c==y.id for g in x.goals))

    def test_witness_rescue_and_release(self):
        w,x,y,z=self.scene()
        brother=w.add(1,22,False,(x.id,))
        n=w.petrify(z,y,w.dangers[z.id].last)
        self.assertEqual([(e.a,e.b) for e in self.sent(w,n)],[(brother.id,x.id)])
        self.assertTrue(w.knows_capture(brother,y))
        self.assertFalse(w.knows_capture(x,y))
        w.advance(20)
        self.assertTrue(w.knows_capture(x,y))
        rescue=next(g for g in x.goals if g.key=='save' and g.c==y.id)
        guardian=next(w.p[i] for i in w.wild if w.p[i].beast=='guardian')
        w.move(guardian,1,0)
        free=w.record('dispel',guardian.id,y.id,why='guardian',loc=1,refs={n:'cell'},free=y.id)
        w.release(y,free)
        revival=next(e for e in w.log[free:] if e.kind=='revive' and e.a==y.id)
        letter,=self.sent(w,free)
        self.assertLess(revival.id,letter.id)
        self.assertEqual((letter.a,letter.b),(y.id,x.id))
        w.advance(40)
        self.assertTrue(rescue.cancelled)
        audit_post(w)

    def test_blind_relative_did_not_see(self):
        w,x,y,z=self.scene()
        brother=w.add(1,22,False,(x.id,))
        w.scars.setdefault(brother.id,{})['sight']=w.dangers[z.id].last
        n=w.petrify(z,y,w.dangers[z.id].last)
        self.assertFalse(self.sent(w,n))
        self.assertFalse(w.knows_capture(brother,y))

    def test_statue_cannot_read_or_write(self):
        w,x,y,z=self.scene()
        fact=w.record('capture',z.id,x.id,why='raid',loc=0,prisoner=x.id)
        w.send(Message(fact,'letter',0,y.id,y.clan,z.id,x.id),1)
        n=w.petrify(z,y,w.dangers[z.id].last)
        w.send(Message(n,'letter',1,x.id,x.clan,z.id,y.id))
        self.assertFalse(self.sent(w,n))
        w.advance(20)
        self.assertNotIn(('cell',x.id),y.reports)
        self.assertTrue(any(e.kind=='undelivered_news' and e.why=='stone'
                            and e.delta['fact']==fact for e in w.log[1:]))

    def test_stage37_preserves_old_sender(self):
        w,x,y,z=self.scene(37)
        n=w.petrify(z,y,w.dangers[z.id].last)
        self.assertEqual([(e.a,e.b) for e in self.sent(w,n)],[(y.id,x.id)])

    def test_statue_does_not_decide_to_start_family(self):
        w,x,y,z=self.scene()
        brother=w.add(1,22,False,(x.id,))
        n=w.petrify(z,y,w.dangers[z.id].last)
        with patch.object(w.r,'random',return_value=.15):
            w.year()
        wishes={e.a for e in w.log[n:] if e.kind=='wish' and e.why=='family'}
        self.assertIn(brother.id,wishes)
        self.assertNotIn(y.id,wishes)

    def test_conscious_prisoner_can_write(self):
        w,x,y,z=self.scene()
        jailer=w.add(1,33,True)
        n=w.record('capture',jailer.id,y.id,why='raid',loc=1,prisoner=y.id)
        w.captive(jailer,y,n)
        self.assertEqual([(e.a,e.b) for e in self.sent(w,n)],[(y.id,x.id)])
        self.assertTrue(any(g.key=='escape' for g in y.goals))

    def test_friend_who_saw_it_can_write(self):
        w,x,y,z=self.scene()
        friend=w.add(1,24,True)
        y.friends[friend.id]=friend.friends[y.id]=w.dangers[z.id].last
        n=w.petrify(z,y,w.dangers[z.id].last)
        self.assertEqual([(e.a,e.b) for e in self.sent(w,n)],[(friend.id,x.id)])
