"""Восьмой круг и проверка полного архива без отбора героев."""
import unittest
import json
from chapters import world_type
from consequences import audit_consequences
from cycles import FATES
from lives import Life
from miracles import audit_magic
from person_history import extract,load_archive
from travel import YEAR


class Miracles(unittest.TestCase):
    def setUp(self):
        w=self.w=world_type(8)(73)
        x=self.x=w.add(0,22,False)
        x.values.update(freedom=0,wealth=0)
        self.n=w.record('vow',x.id,why='hunt',intensity=100)
        self.a=w.current[x.id]=Life(x.id,'hunt',self.n,self.n,100,failures=3)
        self.spirit=next(w.p[i] for i in w.wild if w.p[i].beast=='spirit')

    def tearDown(self):
        audit_magic(self.w)
        audit_consequences(self.w)

    def test_power_and_exact_due_date(self):
        w,x=self.w,self.x
        base=w.strength(x)
        n=w.tempt(x,self.a)
        self.assertEqual(w.power_refs(x)[n],'pact')
        self.assertEqual(base+8,w.strength(x))
        w.advance(YEAR-1)
        self.assertNotIn('sight',w.scars.get(x.id,{}))
        w.advance(YEAR)
        self.assertNotIn(n,w.power_refs(x))
        self.assertLess(w.strength(x),base)
        self.assertEqual(w.log[w.scars[x.id]['sight']].day,YEAR)
        x.receive(100)
        total=x.money+self.spirit.money
        w.restore(self.spirit,x)
        self.assertEqual(x.money,0)
        self.assertEqual(total,self.spirit.money)
        self.assertEqual(w.strength(x),base)
        self.assertTrue(w.maim(x,self.n,'sight'))

    def test_refusal_and_death(self):
        w,x=self.w,self.x
        self.a.intensity=self.a.failures=0
        self.assertEqual(w.log[w.tempt(x,self.a)].kind,'refuse_pact')
        self.assertNotIn(x.id,w.pacts)
        w.maim(x,self.n,'hand')
        x.values['wealth']=100
        before=x.money
        self.assertEqual(w.log[w.restore(self.spirit,x)].kind,'refuse_wish')
        self.assertEqual(before,x.money)
        self.assertIn('hand',w.scars[x.id])
        other=w.add(0,24,False)
        v=w.record('vow',other.id,why='hunt',intensity=100)
        w.tempt(other,Life(other.id,'hunt',v,v,100,failures=5))
        other.alive=False
        w.advance(YEAR)
        self.assertNotIn(other.id,w.pacts)
        self.assertNotIn(other.id,w.scars)

    def test_dryad(self):
        w=self.w
        tree=w.groves[0]
        s=w.s[tree.home]
        p=w.add(s.id,30,False)
        s.famine=p.food=w.record('hunger',0,loc=s.id,why='crop',many=[p.id],short=1)
        w.meals[s.id]=4
        w.grove_help(tree,p,s)
        self.assertFalse(p.food)
        self.assertEqual(w.meals[s.id],5)
        self.assertEqual(tree.wake,w.day+3*YEAR)


class PersonArchive(unittest.TestCase):
    def test_known_life(self):
        data=load_archive(FATES/'round-7'/'1-life.js')
        p=data['people']['184']
        self.assertEqual(p['name'],'Русора')
        self.assertEqual(len(p['all']),196)
        self.assertEqual(sum(q['name']=='Русора' for q in data['people'].values()),5)
        self.assertTrue({2264,12069,28161,28167}.issubset(p['bio']))
        self.assertIn(29091,p['all'])
        self.assertEqual(len(list(extract(data,184,'all'))),197)

    def test_all_roles_and_evidence(self):
        path=FATES/'round-8'
        data=load_archive(path/'1-life.js')
        sample=json.loads((path/'1-stories.json').read_text(encoding='utf8'))
        self.assertEqual(data['sha256'],sample['info']['sha256'])
        indexed={int(i):[] for i in data['people']}
        prev=-1
        for j,(line,e) in enumerate(data['log'][1:],1):
            self.assertEqual(e['id'],j)
            self.assertGreaterEqual(e['day'],prev)
            prev=e['day']
            self.assertTrue(line.strip() and line.strip()==line and '  ' not in line,(j,line))
            for i in set([e['a'],e['b'],e['c'],*e['affected']])-{0}:
                indexed[i].append(j)
        for i,ids in indexed.items():
            p=data['people'][str(i)]
            self.assertEqual(ids,p['all'])
            self.assertEqual(sorted(set(p['bio'])&set(ids)),p['bio'])
            if p['death']:
                self.assertIn(p['death'],ids)
        self.assertTrue(any('дьявол забрал зрение' in t for b in sample['stories'] for _,t in b['cards']))
