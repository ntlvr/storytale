"""Проверяем реальные развилки и деньги. Набор жителей не подбирается."""
import unittest
from unittest.mock import patch

from engine.runtime import YEAR, SEASON
from packs.fantasy.courage21 import world
from packs.fantasy.vocations26 import JOBS


class QuirkTests(unittest.TestCase):
    def setUp(self):
        self.w = w = world(7,3,30)
        with patch.object(w,'entry_job',return_value=JOBS['cook']):
            self.x = w.add(0,35,False)
        with patch.object(w,'entry_job',return_value=JOBS['smith']):
            self.y = w.add(0,34,True)
        self.x.traits = (5,4,8,4)
        self.x.fear = 'hunger'
        self.cause = w.record('wish',self.x.id,why='glory')

    def test_crowd_changes_a_borderline_decision_only(self):
        w,x,y = self.w,self.x,self.y
        x.odd = 'fame'
        # Убираем погрешность оценки. Самого боя и его броска здесь нет.
        with patch.object(w,'uncertainty',return_value=0):
            n = w.weigh(x,y,'duel',self.cause,base=.41)
            e = w.log[n]
            self.assertTrue(e.delta['accept'])
            self.assertFalse(e.delta['without_quirk'])
            self.assertTrue(w.together(x,w.p[e.delta['audience']]))
            again = w.weigh(x,y,'duel',self.cause,base=.41)
            self.assertEqual(w.log[again].refs[n],'same_quirk')
            sure = w.weigh(x,y,'duel',self.cause,base=.90)
            self.assertNotIn('quirk_changed',w.log[sure].delta)
            with patch.object(w,'targets',return_value=[x.id,y.id]):
                alone = w.weigh(x,y,'duel',self.cause,base=.41)
            self.assertFalse(w.log[alone].delta['accept'])

    def test_no_payment_without_opportunity(self):
        w,x,y = self.w,self.x,self.y
        x.odd = 'oath'
        x.values.update(wealth=90,family=30,justice=90)
        x.receive(30)
        funds = x.money,y.money
        n = w.promise(x,y,'care',10,90,self.cause)
        w.resolve_word(n)
        outcome = w.log[w.promises[n].outcome]
        self.assertEqual((outcome.kind,outcome.delta['without_quirk']),('kept_word','broken_word'))
        self.assertEqual((x.money,y.money),(funds[0]-10,funds[1]+10))
        x.prisoner = y.id
        n = w.promise(x,y,'care',10,90,self.cause)
        w.resolve_word(n)
        outcome = w.log[w.promises[n].outcome]
        self.assertEqual(outcome.kind,'broken_word')
        self.assertNotIn('quirk_changed',outcome.delta)
        self.assertEqual(x.money,funds[0]-10)

    def test_hoarder_declines_affordable_improvement(self):
        w,x,y = self.w,self.x,self.y
        x.odd = 'gold'
        y.career.rank = 65
        x.spend(x.money)
        x.receive(w.price(x,'buy') + 2*w.price(x,'ordinary'))
        funds = x.money
        self.assertIsNone(w.commission(x,y))
        self.assertEqual(w.log[-1].kind,'defer_order')
        self.assertEqual(x.money,funds)
        x.receive(50*w.d.JOB_PAY)
        self.assertEqual(w.commission(x,y)[0],'tool')

    def test_season_of_the_defeat_becomes_an_omen(self):
        w,x,y = self.w,self.x,self.y
        x.odd = 'home'
        x.values['knowledge'] = 10
        defeat = w.record('win',y.id,x.id,why='duel')
        w.day += YEAR
        d = {}
        self.assertGreater(w.resolve_limit(x,y,'hunt',0,.55,d),.55)
        self.assertEqual((d['quirk'],d['quirk_reason']),('omen',defeat))
        w.day += SEASON
        self.assertEqual(w.resolve_limit(x,y,'hunt',0,.55,{}),.55)

    def test_need_a_judge_for_order_and_a_debtor_for_gratitude(self):
        w,x,y = self.w,self.x,self.y
        x.odd = 'home'
        x.values['justice'] = 90
        x.traits = (5,8,8,4)
        scores = dict(kill=12,spare=2)
        w.mercy_scores(x,y,scores)
        self.assertNotIn('court',scores)
        n = w.record('family_loaf',y.id,x.id,why='relief')
        d = {}
        limit = w.resolve_limit(x,None,'join',y.id,.60,d)
        self.assertLess(limit,d['quirk_limit'])
        self.assertEqual(d['quirk_reason'],n)
        w.forgotten[x.id,y.id] = n
        self.assertEqual(w.resolve_limit(x,None,'join',y.id,.60,{}),.60)

    def test_grudge_only_counts_when_the_verdict_changed(self):
        w,x,y = self.w,self.x,self.y
        x.odd = 'feud'
        for kill,changed in [(10,True),(20,False)]:
            scores = dict(kill=kill,spare=13)
            w.mercy_scores(x,y,scores)
            verdict = max(scores,key=scores.get)
            m = w.record('judgement',x.id,y.id,why=verdict,scores=scores)
            d = w.log[m].delta
            self.assertEqual(verdict,'kill')
            self.assertEqual(bool(d.get('quirk_changed')),changed)
            if changed:
                self.assertEqual(d['without_quirk'],'spare')
