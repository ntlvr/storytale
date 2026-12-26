"""Только чтение искусственных журналов, без подбора миров."""
from types import SimpleNamespace as Row
import unittest

from rounds.milestones26 import milestones, oath_text


class Milestones(unittest.TestCase):
    def setUp(self):
        self.log = [None]
        self.hero, self.parent, self.foe, self.friend = people = range(1,5)
        self.names = {j:f'лицо{j}' for j in people}
        self.p = {j:Row(parents=[], children=[], beast='', female=False, goals=[]) for j in people}
        self.p[self.hero].parents.append(self.parent)
        self.p[self.parent].children.append(self.hero)
        self.birth = self.event('born',c=self.hero)

    def event(self,kind,a=0,b=0,c=0,why='',refs=None,**delta):
        event = Row(kind=kind, id=len(self.log), a=a,b=b,c=c,loc=0,why=why,refs=refs or {},delta=delta)
        self.log.append(event)
        return event

    def read(self):
        self.p[self.hero].death = self.event('natural').id
        rows = []
        def add(e,text,*proof,series=None):
            rows.append(text)
        w = Row(log=self.log, p=self.p, d=Row(PLACES=['поле']))
        r = Row(w=w,names=self.names)
        milestones(r,self.birth,{},lambda j,*args:self.names[j],lambda m,f='':m,add)
        return '\n'.join(rows)

    def test_fights_and_fear(self):
        h,f = self.hero,self.foe
        self.event('field_battle',f,h,attacker=f,defender=h,rolls=[[f],[h]])
        self.event('win',h,f)
        self.event('win',f,h)
        self.event('wound',h,f)
        self.event('spare',f,h)
        for accepted in (False,False,True):
            self.event('risk',h,f,self.parent,why='save',afraid=True,accept=accepted,fear='cell')
        s = self.read()
        for fact in ('войско','проиграло','Побед — 1, поражений — 1','Получил ранение',
                     'Его пощадил','Отказов от боя — 2'):
            self.assertIn(fact.lower(),s.lower())
        self.assertEqual(s.count('Побоялся'),1)

    def test_capture_and_escape_with_helper(self):
        h,p,f,j = self.hero,self.parent,self.foe,self.friend
        capture = self.event('capture',f,p,prisoner=p)
        aid = self.event('aid',j,p,f)
        fight = self.event('win',p,f,refs={aid.id:'support'})
        self.event('release',p,f,free=p,refs={capture.id:'cell',fight.id:'result'})
        self.event('capture',j,p,prisoner=p)
        self.event('ransom',h,j,p,free=p,paid=60)
        s = self.read()
        self.assertIn('в плен отца',s)
        self.assertIn('вырвался',s)
        self.assertIn('Помощь в бою — '+self.names[j],s)
        self.assertIn('выкупил '+self.names[p]+' из плена за 60 монет',s)

    def test_pact_only_from_explicit_vow(self):
        h,p,f = self.hero,self.parent,self.foe
        vow = self.event('vow',p,f,h,why='save')
        self.event('pact',p,f,refs={vow.id:'vow'},price_name='сон')
        self.event('pact',h,f,why='save')
        s = self.read()
        self.assertIn('чтобы спасти сына',s)
        self.assertIn('Цена — сон',s)
        self.assertEqual(s.count('Мотив неизвестен'),1)

    def test_ghost_of_parent(self):
        h,p,j = self.hero,self.parent,self.friend
        origin = self.event('soul_return',j,p)
        self.event('recognition',p,h,why='ghost',identity=origin.id)
        self.event('old_help',p,h,why='ghost',identity=origin.id,job='guard')
        s = self.read()
        self.assertIn('Призрак отца',s)
        self.assertIn('Дух защитил',s)
        self.assertIn('вернул '+self.names[j],s)

    def test_proposal_direction_and_later_marriage(self):
        h,j,f = self.hero,self.friend,self.foe
        for key in ('family','relic'):
            self.p[h].goals.append(Row(key=key,start=self.event('wish',h).id,end=0,lost=False))
        self.event('deny',h,f,request='marry')
        self.event('deny',j,h,request='marry')
        self.event('marry',j,h)
        s = self.read()
        self.assertIn('Предложил брак '+self.names[f],s)
        self.assertIn('Отказал в браке '+self.names[j],s)
        self.assertNotIn('Мечтал вступить в брак',s)
        self.assertIn('Мечтал раздобыть волшебную вещь',s)

    def test_oath_has_only_recorded_terms(self):
        oath = self.event('hero_oath',self.hero)
        self.assertNotIn('мёртвых',oath_text(oath))
        oath.delta['forbid_binding'] = True
        self.assertIn('мёртвых',oath_text(oath))
        self.event('oath_broken',self.hero,self.foe,self.parent,why='rescue')
        self.assertIn('лишился сана паладина. Причина — спасение из завала',self.read())
