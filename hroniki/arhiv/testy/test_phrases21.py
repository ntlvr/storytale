"""Unit tests of evidence-dependent battle cards without simulating a world."""
from types import SimpleNamespace as Obj
from unittest import TestCase

from packs.fantasy.phrases21 import battle,compact,intent
from packs.fantasy.prose20 import Voice
from packs.fantasy.compress16 import inflect


class BattleWords(TestCase):
    def setUp(self):
        self.log=[None]
        people={i:Obj(female=i in (1,2),beast='') for i in range(1,7)}
        people[4].beast='troll'
        names={1:'Дана',2:'Ольга',3:'Макар',4:'Брук',5:'Глеб',6:'Рудольф'}
        roles={1:'лучница',2:'кухарка',3:'лесник',4:'тролль',5:'рыбак',6:'кузнец'}
        self.j=Obj(w=Obj(p=people),log=self.log,names=names,roles=roles,
                   kin=lambda i,j,e:'брата' if (i,j)==(3,1) else '')
        self.ed=Obj(j=self.j,w=self.j.w,graph=None)

    def event(self,k,a,b,why,c=0,links=None,**attrs):
        e=Obj(id=len(self.log),kind=k,a=a,b=b,c=c,why=why,delta=attrs,refs=links or {},loc=3)
        self.log.append(e)
        return e

    def voice(self,*facts):
        voice=Voice(self.ed,[f.id for f in facts],1,[1,2,3,5])
        voice.e=facts[0]
        voice.seen=set()
        return voice

    def text(self,raw):
        text,mentions=inflect(self.j,raw,set())
        for l,r,i in mentions:
            self.assertTrue(text[l].isupper())
        return text

    def test_winner_side_probability_and_challenger(self):
        a=self.event('attack',1,2,'duel')
        win=self.event('win',2,1,'duel',attacker=1,probability=.1)
        end=self.event('capture',2,1,'duel')
        voice=self.voice(a,end)
        for p,phrase in [(0.1,'унизительным разгромом'),(.35,'уверенно'),(.6,'едва'),(.601,'Вопреки')]:
            win.delta['probability']=p
            raw=battle(voice,a,win,end,[])
            self.assertIn(phrase,raw)
            self.assertIn('взяла её в плен',raw)
        a.why='raid'
        win.delta['probability']=.1
        self.assertNotIn('унизительн',battle(voice,a,win,end,[]))
        self.assertIn('без труда',battle(voice,a,win,end,[]))

    def test_choice_and_execution_share_one_card(self):
        a=self.event('attack',1,2,'avenge')
        win=self.event('win',1,2,'avenge',probability=.74)
        judgement=self.event('judgement',1,2,'kill',links={win.id:'result'})
        end=self.event('kill',1,2,'avenge')
        voice=self.voice(a,end)
        s=self.text(battle(voice,a,win,end,[judgement]))
        self.assertNotIn('решила',s)
        self.assertIn('убила',s)
        self.assertIn(judgement.id,voice.extra)

    def test_confidence_is_from_estimate_not_outcome(self):
        r=self.event('risk',1,2,'save',team=[3],support=20,accept=True,expected=.92)
        a=self.event('attack',1,2,'save',5,links={r.id:'risk'})
        aid=self.event('aid',3,1,'company',2,links={a.id:'contest'})
        v=self.voice(a,aid)
        line=self.text(intent(v,a,r,[aid]))
        self.assertIn('брата Макара',line)
        self.assertIn('почти верной',line)
        win=self.event('win',2,1,'save',probability=.92)
        self.assertIn('Вопреки',battle(v,a,win,win,[]))
        self.assertIn(r.id,v.extra)
        r.delta['expected']=.45
        self.assertNotIn('почти верной',intent(v,a,r,[aid]))

    def test_ambush_uses_work_and_place(self):
        a=self.event('attack',4,1,'ambush',activity='bridge',place=3,species='troll')
        line=self.text(intent(self.voice(a),a,None,[]))
        self.assertIn('шла по мосту',line)
        self.assertIn('Трёх Мостов',line)
        self.assertIn('напал тролль',line)

    def test_bounty_is_a_promise_and_not_payment(self):
        bounty=self.event('bounty',5,4,'troll',reward=470)
        order=self.event('summons',1,4,'troll')
        a=self.event('attack',1,4,'hunt',links={bounty.id:'bounty',order.id:'motive'})
        win=self.event('win',1,4,'hunt',probability=.58)
        outcome=self.event('kill',1,4,'hunt')
        v=self.voice(outcome)
        line=self.text(compact(v,a,win,outcome))
        self.assertIn('Правитель Глеб обещал 470 монет',line)
        self.assertIn('убила тролля',line)
        self.assertNotIn('получила',line)
        self.assertTrue({a.id,bounty.id,order.id,win.id,outcome.id}<=v.extra)

    def test_ally_can_be_killed_by_losing_side(self):
        a=self.event('attack',2,1,'raid')
        aid=self.event('aid',3,1,'bond',2,links={a.id:'contest'})
        win=self.event('win',1,2,'raid',probability=.35)
        casualty=self.event('kill',2,3,'aid')
        voice=self.voice(a,casualty)
        line=self.text(battle(voice,a,win,casualty,[aid]))
        self.assertIn('Ольга убила лесника Макара',line)
        self.assertNotIn('Дана убила',line)
        self.assertIn(aid.id,voice.extra)

    def test_refused_risk_cannot_explain_attack(self):
        r=self.event('risk',1,2,'duel',accept=False,expected=.35)
        a=self.event('attack',1,2,'duel')
        with self.assertRaises(ValueError):
            intent(self.voice(a),a,r,[])

    def test_prior_deal_only_when_it_participated(self):
        pact=self.event('pact',1,4,'save')
        a=self.event('attack',1,2,'save',3)
        win=self.event('win',1,2,'save',probability=.93,links={pact.id:'pact'})
        out=self.event('release',1,2,'save',3,free=3)
        voice=self.voice(pact,a,out)
        raw=battle(voice,a,win,out,[])
        self.assertIn('С дьявольской силой',raw)
        self.assertIn('освободила брата',raw)
        win.refs.clear()
        self.assertNotIn('дьявольской',battle(voice,a,win,out,[]))
