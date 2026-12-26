import re, unittest, json
from types import SimpleNamespace
from rounds.round233 import TRAIN,SAMPLE,FUTURE,OUT,read
from rounds.validate233 import locked
from packs.fantasy.search.wonder233 import Atlas,score,edge,requirement
from collections import Counter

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
    def test_locked(self):
        locked()
        self.assertEqual(len(set(TRAIN)|set(SAMPLE)|set(FUTURE)),len(TRAIN)+len(SAMPLE)+len(FUTURE))
    def test_desk(self):
        html=(OUT/'index.html').read_text('utf8')
        deck=json.loads(re.search('id="data">(.*?)</script>',html)[1])
        key=read(OUT/'key.json')
        audit=read(OUT/'evidence.json')
        self.assertTrue(all(set(s)=={'text','key'} for s in deck))
        self.assertEqual([s['key'] for s in deck],[s['key'] for s in key])
        self.assertEqual([s['key'] for s in deck],[s['key'] for s in audit])
        self.assertEqual(Counter(s['group'] for s in key),{'верх':11,'случайная':4})
        self.assertTrue(all(1<=s['text'].count('.')<=2 for s in deck))
        self.assertEqual(len({s['seed'] for s in key if s['seed'] in SAMPLE}),15)
        self.assertLessEqual(max(Counter(s['kind'] for s in key).values()),3)
        self.assertFalse(any(a['kind']==b['kind'] for a,b in zip(key,key[1:])))
        for a in audit:
            ids={e['id'] for e in a['events']}
            self.assertLessEqual(set(a['used']),ids)
            self.assertIn(a['finish'],a['used'])
            self.assertIn(str(a['witness']),a['evidence'])
            self.assertTrue(all(i in ids for i in a['post']))
        for row in read(OUT/'funnel.json')['worlds']:
            funnel=[row[x] for x in 'wonders linked necessary past act end budget names unique long'.split()]
            self.assertEqual(funnel,sorted(funnel,reverse=True))
    def test_archives(self):
        checks=read(OUT/'journals.json')
        self.assertTrue(all(not a['archive'] or a['archive']==a['checksum'] for a in checks))
        self.assertEqual(len([a for a in checks if a['archive']]),40)
        self.assertEqual({a['seed'] for a in checks if not a['archive']},set(SAMPLE)|set(TRAIN))
if __name__=='__main__':
    unittest.main()
