import unittest,re,json
from types import SimpleNamespace
from contest234 import retrieve,layout,OUT,read,WORLDS,BASE
from round233 import TRAIN,SAMPLE,FUTURE
from packs.fantasy.drama234 import Index,links,role,frequencies,order
from packs.fantasy.read234 import project
from publish234 import mode,tally

def event(n,k,a,b=0,c=0,why='',refs=None,**delta):
    return SimpleNamespace(id=n,kind=k,a=a,b=b,c=c,t=120,day=10800,
                     refs=refs or {},why=why,delta=delta,affected=[])

def fixture(log):
    p={i:SimpleNamespace(id=i,name=str(i),job='ремесло',beast='',parents=(),born=-90,female=False) for i in range(1,9)}
    return SimpleNamespace(p=p,log=[None]+log)

class Mechanics234(unittest.TestCase):
    def test_product_source(self):
        a=event(1,'bind_body',1,2)
        b=event(2,'make',1,0,2,'remedy',{1:'binding'})
        c=event(3,'cure',4,why='plague',refs={2:'remedy'})
        world=fixture([a,b,c])
        self.assertEqual(Index(world).proof(c),(1,'afterlife'))
        b.c=5
        self.assertIsNone(Index(world).proof(c))
    def test_irrelevant_branch(self):
        a=event(1,'bind_body',1,2)
        b=event(2,'ask_rest',3,2,1,refs={1:'identity'})
        c=event(3,'rest_granted',1,2,3,refs={1:'identity',2:'evidence'})
        d=event(4,'unbound',1,2,why='rest',refs={1:'binding',3:'cause'})
        e=event(5,'law_wage',1,2,3,refs={1:'binding',3:'previous'})
        idx=Index(fixture([a,b,c,d,e]))
        self.assertIn((3,4),list(idx.endpoints(3)))
        self.assertNotIn(5,{v for p in idx.endpoints(3) for v in p})
        self.assertFalse(links(e,c,'previous'))
    def test_same_object(self):
        log=[event(1,'bequest',1,2,lot=10),event(2,'win',1,4,hits=[dict(actor=1,target=4,lot=10)]),
             event(3,'magic_work',1,1,4,'guard',{1:'source'},team=[dict(kind='blade',source=1,worker=1)])]
        self.assertEqual(Index(fixture(log)).returns,{(2,3):(10,1,4)})
        log[0].delta['lot']=11
        self.assertFalse(Index(fixture(log)).returns)
        log[0].delta['lot']=10
        log[2].c=5
        self.assertFalse(Index(fixture(log)).returns)
    def test_competing_endings(self):
        rows=[dict(kind='a',signature=['a','b','c','d'],hero=1,root=1,finish=f,weight=dict(turn=k))
              for f,k in [(3,1),(4,5),(4,3)]]
        out=order(rows,frequencies([rows]))
        self.assertEqual([s['finish'] for s in out],[4,3])
        self.assertEqual(out[0]['weight']['turn'],5)
    def test_decline_or_outcome(self):
        a=event(1,'relic_awake',1,relic_id=22)
        b=event(2,'relic_will',2,3,refs={1:'previous'},relic_id=22,saved=3)
        self.assertEqual(Index(fixture([a,b])).proof(b),(1,'own_will'))
        b.delta['relic_id']=23
        self.assertIsNone(Index(fixture([a,b])).proof(b))

class Ballot234(unittest.TestCase):
    def test_blindness_and_facts(self):
        rows=retrieve()
        self.assertEqual(set(WORLDS),{r['seed'] for r in rows})
        self.assertEqual(len(set(r['checksum'] for r in rows)),20)
        self.assertFalse(set(WORLDS)&set([*TRAIN,*SAMPLE,*FUTURE]))
        self.assertEqual(sum(index for _,index in layout()),10)
        src=(OUT/'index.html').read_text('utf8')
        page=json.loads(re.search('id="data">(.*?)</script>',src)[1])
        log=read(OUT/'evidence.json')
        key=read(OUT/'key.json')
        self.assertEqual((len(page),len(log),len(key['pairs'])),(20,20,20))
        for secret in ('experimentSide','key.json','selection.json','oldCount','newCount','score','seed'):
            self.assertNotIn(secret,src)
        for d,p,e,k in zip(rows,page,log,key['pairs']):
            self.assertEqual(set(p),{'mode','key','left','right'})
            self.assertEqual(p['mode'],'pair')
            self.assertEqual(e['checksum'],d['checksum'])
            self.assertEqual(e['key'],p['key'])
            self.assertEqual(k['key'],p['key'])
            for idx,side in enumerate(('left','right')):
                a=e[side]
                s=d['new' if idx==d['experimentSide'] else 'old']
                self.assertEqual(k['experiment']==side,idx==d['experimentSide'])
                self.assertEqual(a['text'],p[side])
                self.assertEqual(a['text'].count('.'),2)
                self.assertLessEqual(len(a['names']),3)
                self.assertTrue(set(a['used'])<={f['id'] for f in a['facts']})
                for role in ['root','turn','witness','finish']:
                    self.assertEqual(a[role],s[role])
                    self.assertIn(a[role],a['used'])
                self.assertFalse(hasattr(project(s),'score'))
    def test_duplicates(self):
        base=dict(text='a',root=1,witness=3,finish=5)
        self.assertEqual(mode(base,dict(base,text='b')),'same')
        self.assertEqual(mode(base,dict(base,text='b',finish=6)),'pair')
        self.assertEqual(mode(None,base),'single')
        self.assertEqual(mode(None,None),'empty')
    def test_key(self):
        key=read(OUT/'key.json')
        test=dict(round='23.3-tournament',version=key['version'],pairs=[
                    dict(key=p['key'],vote=p['experiment']) for p in key['pairs']])
        self.assertEqual(tally(test)['новый'],20)
        for p,v in zip(test['pairs'],['both','neither',None]):p['vote']=v
        result=tally(test)
        self.assertEqual([result[k] for k in ('новый','обе','ни одна','без ответа')],[17,1,1,1])
        self.assertEqual(result['новый с учётом обеих'],18)
        with self.assertRaises(ValueError):tally(dict(test,version='wrong'))

if __name__=='__main__':unittest.main()
