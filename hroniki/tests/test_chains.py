"""Проверки второго круга. Из настоящих миров используем только настройку."""
import pickle
import unittest
from dataclasses import replace
from random import Random
from types import SimpleNamespace

from modules.chains import choose, compatible, responses, routes
from modules.endings import Fact
from packs.fantasy.base.courage import world
from packs.fantasy.search.endings.history import initial
from packs.fantasy.search.chains.facts import Journal, roles
from packs.fantasy.search.chains.calibration import read
from packs.fantasy.search.chains.search import Story, search


class SearchTests(unittest.TestCase):
    def test_reply_requires_direct_reference_and_decision(self):
        facts={1:Fact('','loss',1),2:Fact('','change',2),3:Fact('','ask',2,'danger','ask')}
        g=SimpleNamespace(facts=facts,parents={1:[],2:[1],3:[2],4:[3]},children={2:[3],3:[4],4:[]})
        log=[None,SimpleNamespace(refs={}),SimpleNamespace(refs={1:'loss'}),
             SimpleNamespace(refs={2:'witness'})]
        def answers():
            return list(responses((1,2,3),log,g,lambda *_:['loss']))
        self.assertFalse(answers())
        log[3].refs={2:'loss'}
        self.assertEqual([(r.event,r.reason,r.actor) for r in answers()],[(3,2,2)])
        # Ранний возможный конец не блокирует дальнейшие последствия.
        self.assertIn((1,2,(1,2,3,4)),list(routes(g,{1},[2])))

    def test_issue_excludes_repeats_even_among_random(self):
        pool=[]
        # Два допустимых рассказа на полку плюс клоны из других миров.
        for i in range(8):
            s=Story(i,(1,2),2,1,(),(),str(i),(str(i),)*4,
                    frozenset({('cause',i)}),bool(i%2),(5,2,0,-4))
            pool.extend([s,replace(s,seed=100+i,title='copy'+str(i)),
                         replace(s,seed=200+i,title='x'+str(i),pattern=('other',str(i)))])
        a=choose(pool[:12],pool[12:],Random(1))
        self.assertEqual(a,choose(pool[:12],pool[12:],Random(1)))
        chosen,good=a
        self.assertEqual(len(chosen),8)
        self.assertEqual(len(good),4)
        self.assertEqual(len(set(s.pattern for s in chosen)),len(chosen))
        for i,s in enumerate(chosen):
            self.assertTrue(compatible(s,chosen[:i]))
            self.assertFalse(compatible(replace(s,seed=-1,title='different',locks=frozenset()),[s]))

    def test_log_repeatability_and_evidence(self):
        # Сорок лет включают несколько поколений и оставляют тест
        # заметно дешевле полномасштабной симуляции века.
        previous=None
        for _ in range(2):
            w=world(45010001,40)
            start=initial(w)
            w.run()
            before=pickle.dumps(w.log)
            result=search(w,read(),start)
            self.assertEqual(before,pickle.dumps(w.log))
            if previous is not None:
                self.assertEqual(previous,result)
            previous=result
            stories,stats,patterns=result
            self.assertTrue(stats['long'])
            self.assertTrue(stats['short'])
            journal=Journal(w,start)
            for s in stories:
                self.assertTrue(patterns[s.pattern])
                self.assertEqual(bool(s.replies),s.long)
                self.assertIn(len(s.cards),range(7,11) if s.long else range(4,6))
                self.assertEqual(s.ids[-1],s.cards[-1][0][-1])
                evidence=set()
                for ids,text in s.cards:
                    self.assertTrue(ids)
                    self.assertNotIn('@',text)
                    self.assertNotIn('?',text)
                    for j in ids:
                        self.assertEqual(w.log[j].id,j)
                        evidence.add(j)
                self.assertTrue(set(s.ids)<=evidence)
                hero=journal.fact(w.log[s.decision]).actor
                for r in s.replies:
                    decision=w.log[r.event]
                    f=journal.fact(decision)
                    self.assertNotEqual(hero,r.actor)
                    self.assertTrue(f.action)
                    self.assertEqual(f.actor,r.actor)
                    self.assertIn(r.reason,evidence)
                    self.assertIn(r.event,evidence)
                    self.assertTrue(s.pivot<=r.reason<r.event<s.ids[-1])
                    self.assertEqual(decision.refs[r.reason],r.role)
                    self.assertIn(r.role,roles(decision,w.log[r.reason]))
