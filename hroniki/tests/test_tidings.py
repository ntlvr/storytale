"""Время получения и происхождение сведений проверяем на малых сценах."""
import unittest
from tests.bench import world
from packs.fantasy.base.guilds import GuildWorld
from packs.fantasy.telling.tidings import Message, ECHO_SITE
from reports.news import audit_post


class PostTests(unittest.TestCase):
    def setUp(self):
        w=self.w=world(1,1)
        self.reader=w.add(0,35,False)
        self.reader.traits=(9,7,6,9)
        self.reader.odd='feud'
        self.reader.career.trade='food'
        self.reader.receive(40)
        self.victim=w.add(1,17,False,(self.reader.id,))
        self.killer=w.add(1,33,True)
        self.innocent=w.add(1,31,True)
        self.writer=w.add(1,33,False)

    def report(self):
        return self.w.record('kill',self.killer.id,self.victim.id,why='rob',dead=self.victim.id)

    def message(self,fact,channel,claim,speaker):
        return Message(fact,channel,1,self.reader.id,0,claim.id,speaker.id)

    def test_retraction(self):
        w,x=self.w,self.reader
        fact=self.report()
        w.send(self.message(fact,'rumor',self.innocent,self.killer),reason='slander')
        w.send(self.message(fact,'letter',self.killer,self.writer),delay=9)
        w.advance(5)
        self.assertFalse(x.goals)
        w.advance(6)
        wrong=x.goals[-1]
        self.assertEqual(wrong.b,self.innocent.id)
        w.advance(13)
        self.assertTrue(wrong.cancelled)
        self.assertEqual(x.goals[-1].b,self.killer.id)
        self.assertNotIn(self.innocent.id,x.enemies)
        self.assertEqual(x.known[self.victim.id][0],self.killer.id)
        audit_post(w)

    def test_faster_witness_and_weaker_rumor(self):
        w,x=self.w,self.reader
        fact=self.report()
        w.send(self.message(fact,'rumor',self.innocent,self.killer))
        w.send(self.message(fact,'letter',self.killer,self.writer))
        w.advance(6)
        self.assertEqual(len(x.goals),1)
        self.assertEqual(x.goals[0].b,self.killer.id)
        self.assertEqual(w.hits['doubt'],1)
        audit_post(w)

    def test_mirror(self):
        w,x=self.w,self.reader
        for _ in range(3):              # вещь, при которой ложь слышна
            w.wonder43(x,('truth',),'find',0)
        w.send(self.message(self.report(),'rumor',self.innocent,self.killer))
        w.advance(6)
        self.assertEqual(x.goals[-1].b,self.killer.id)
        heard=w.log[x.goals[-1].start]
        self.assertEqual(heard.delta['original'],self.innocent.id)
        self.assertTrue(heard.delta['mirror'])

    def test_echo_preserves_lie(self):
        w=self.w
        message=self.message(self.report(),'rumor',self.innocent,self.killer)
        message.node=ECHO_SITE
        message.last=message.fact
        w.relay(message)
        self.assertEqual(w.log[message.last].why,'echo')
        self.assertEqual(message.claim,self.innocent.id)

    def test_family_waits_for_letter(self):
        w,x,y=self.w,self.reader,self.victim
        n=w.record('capture',self.killer.id,y.id,why='raid',prisoner=y.id)
        w.captive(self.killer,y,n)
        self.assertFalse(x.goals)
        self.assertFalse(w.knows_capture(x,y))
        w.advance(12)
        self.assertTrue(w.knows_capture(x,y))
        goal=x.goals[-1]
        self.assertEqual(goal.key,'save')
        release=w.record('free',y.id,self.killer.id,why='vacant',free=y.id,refs={n:'cell'})
        w.release(y,release)
        self.assertTrue(w.valid(x,goal))
        w.advance(25)
        self.assertTrue(goal.cancelled)
        audit_post(w)

    def test_closed_case_stays_closed(self):
        w,x,y=self.w,self.reader,self.victim
        n=w.record('capture',self.killer.id,y.id,why='raid',prisoner=y.id)
        w.send(self.message(n,'letter',self.killer,y),delay=20)
        free=w.record('release',y.id,self.killer.id,why='escape',free=y.id)
        w.send(Message(free,'letter',1,x.id,x.clan,0,y.id))
        w.advance(30)
        self.assertFalse(x.goals)
        self.assertEqual(w.hits['doubt'],1)
        audit_post(w)

    def test_courier_intercepts_trip(self):
        w,x=self.w,self.reader
        self.assertTrue(w.depart(x,2,'return'))
        fact=self.report()
        w.send(self.message(fact,'letter',self.killer,self.writer))
        self.assertNotIn(self.victim.id,x.known)
        w.advance(6)
        self.assertIn(x.id,w.trips)
        self.assertEqual(x.home,1)
        self.assertIn(self.victim.id,x.known)
        audit_post(w)

    def test_orders_propagate_and_expire(self):
        w=self.w
        a,b=w.g[0],w.g[1]
        x=w.add(1,22,True)
        war=w.record('war',a.ruler,b.ruler,why='land',loc=5,term=8,realm=0)
        a.war=b.war=war
        a.enemy,b.enemy=1,0
        w.announce(a,b,war)
        self.assertEqual(w.known_war(x),0)
        w.advance(4)
        self.assertEqual(w.known_war(x),war)
        w.offer(x)
        raid=next(g for g in x.goals if g.key=='raid')
        old=x.bulletin
        peace=w.record('peace',a.ruler,b.ruler,why='truce',refs={war:'war'},realm=0)
        a.war=b.war=0
        w.announce(a,b,peace)
        self.assertTrue(w.valid(x,raid))
        w.advance(8)
        self.assertEqual(w.known_war(x),0)
        self.assertTrue(raid.cancelled)
        w.learn_order(x,old)
        self.assertEqual(w.known_war(x),0)
        w.advance(811)
        x.bulletin=old
        self.assertEqual(w.known_war(x),0)
        audit_post(w)


if __name__=='__main__':
    unittest.main()
