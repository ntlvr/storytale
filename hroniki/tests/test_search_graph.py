"""Граф чудес для поиска книг (packs/fantasy/search/wonder233): нужна ли причина и как считается балл."""
import unittest
from types import SimpleNamespace
from packs.fantasy.search.wonder233 import Atlas,score,requirement

def fact(num,k,a=1,b=2,refs=None,**delta):
    return SimpleNamespace(id=num,kind=k,t=100,why='',a=a,b=b,c=0,affected=[],refs=refs or {},delta=delta)

class GraphTest(unittest.TestCase):
    def test_necessity(self):
        r=fact(1,'bind_body')
        target=fact(2,'magic_work',refs={1:'source'},team=[dict(worker=2,source=1,kind='dead')])
        w=SimpleNamespace(p={i:SimpleNamespace(id=i,born=-12,parents=(),job='test',beast='') for i in (1,2)},
                          log=[None,r,target])
        self.assertEqual(Atlas(w).trace(r)[1],{2:'afterlife'})
        target.delta['team'][0]['worker']=1
        self.assertFalse(Atlas(w).trace(r)[1])
        target.delta['team'][0]['worker']=2
        target.refs[1]='previous'
        self.assertFalse(Atlas(w).trace(r)[1])
        target.refs={}
        self.assertFalse(Atlas(w).trace(r)[1])
    def test_bell(self):
        r=fact(1,'law_bell')
        z=fact(3,'law_confess',refs={1:'cause'})
        self.assertFalse(requirement(z,r))
        z.refs[2]='silence'
        self.assertEqual(requirement(z,r),'mute')
    def test_scores(self):
        s=dict(context='x',result='y',kind='kind',flags={},beats=300)
        m=dict(env={},outcomes={},count={'kind':10},total=10)
        self.assertEqual(score(s,m),0)
        m['env']['x']=14
        a=score(s,m)
        self.assertGreater(a,0)
        s['beats']=1
        self.assertEqual(score(s,m),a)
        m['outcomes']['x|y']=14
        self.assertLess(score(s,m),a)


if __name__=='__main__':
    unittest.main()
