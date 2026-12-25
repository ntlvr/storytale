"""Intelligence changes planning, never the outcome roll or base resources."""
from unittest import TestCase
from packs.fantasy.courage21 import world
from packs.fantasy.mind22 import forecast,cognition
from run import digest


class MindTests(TestCase):
    def test_choices(self):
        moves=[('arm',20,3,0),('train',10,1,0)]
        args=(0,10,moves,8,10,.52,False)
        self.assertEqual(forecast(1,*args),[])
        self.assertEqual(forecast(10,*args)[0][1],('work','work','arm'))
        self.assertEqual(forecast(10,*args,remaining=2),[])
        self.assertEqual(forecast(9,10,10,[('ransom',10,0,.91)],5,20,.6,True)[0][1],('ransom',))

    def test_no_bonus(self):
        w=world(101,3,22)
        prev=world(101,3,21)
        self.assertEqual(digest(prev),digest(w))
        for i,x in w.p.items():
            if x.beast:
                continue
            self.assertTrue(1<=x.intellect<=10)
            self.assertEqual(x.values,prev.p[i].values)
            self.assertEqual(x.traits,prev.p[i].traits)
            self.assertEqual(x.charm,prev.p[i].charm)
            self.assertEqual(x.leadership,prev.p[i].leadership)
            z=prev.p[i]
            self.assertEqual((x.skills,x.money,w.strength(x),x.dream),(z.skills,z.money,prev.strength(z),z.dream))
        x=next(x for x in w.p.values() if not x.beast)
        x.intellect=1
        old=(w.strength(x),w.job_pay(x),w.uncertainty(x,False))
        x.intellect=10
        self.assertEqual(old[:2],(w.strength(x),w.job_pay(x)))
        self.assertLess(w.uncertainty(x,False),old[2])
        self.assertGreater(w.uncertainty(x,True),w.uncertainty(x,False))

    def test_replay(self):
        w=world(401,4,22).run()
        self.assertEqual(digest(w),digest(world(401,4,22).run()))
        self.assertTrue(sum(r['plans'] for r in cognition(w).values()))
        for e in w.log[1:]:
            if e.kind=='forecast':
                risk=next(w.log[i] for i,t in e.refs.items() if t=='risk')
                self.assertFalse(risk.delta['accept'])
                self.assertTrue(1<=len(e.delta['steps'])<=4)
                self.assertEqual(e.delta['intellect'],w.p[e.a].intellect)

