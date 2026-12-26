"""Ошибаться, менять своё мнение и отвечать за ущерб могут разные люди."""
import unittest
from engine.runtime import SEASON
from packs.fantasy.base.courage import world
from packs.fantasy.people.reasons import link


class RumoursTests(unittest.TestCase):
    def setUp(self):
        w = self.w = world(7,1)
        x, y, z, bard = [w.add(0, 32, False) for _ in range(4)]
        self.x, self.y, self.z, self.bard = x, y, z, bard
        for h in (x, y, z):
            h.receive(100)
            h.traits = (4, 7, 2, 8)
            h.values.update(fame=30, justice=90)
            h.taboo = h.odd = ''
        fact = self.fact = w.record('make', y.id, why='blade', result='blade')
        self.first = w.song_origins[fact]
        self.witness = w.p[self.first.b]
        self.witness.taboo = 'truth'
        x.friends[z.id] = 0

    def accuse(self):
        # Очевидец пока недоступен для быстрого опровержения из мира 30.
        w, x, y = self.w, self.x, self.y
        self.witness.prisoner = self.bard.id
        w.verse('legend_told', self.bard.id, self.fact, x.id, y.id, prev=self.first.id,
                credit=y.id, win=False, distorted=True, depth=1, bard=False, posthumous=False)
        return w.opinions30[x.id, self.fact]

    def test_friend_acts_then_gets_the_correction_in_person(self):
        w, x, y, z = self.w, self.x, self.y, self.z
        y.values['justice'] = 0
        belief = self.accuse()
        w.advance(3)
        view = w.opinions30[z.id, self.fact]
        msg = w.log[link(w.log[view], 'evidence')]
        self.assertEqual((msg.kind, msg.why, link(msg, 'belief')), ('deed_retold', 'friend', belief))
        self.assertEqual(w.wronged[y.id][z.id], w.actions30[view])
        self.witness.prisoner = 0
        w.ask_witness30(belief)
        w.advance(4)
        answer = w.log[w.opinions30[z.id, self.fact]]
        self.assertEqual(w.log[link(answer, 'evidence')].kind, 'rumour_retract')
        self.assertTrue(answer.delta['corrected'])
        self.assertNotIn(z.id, w.wronged[y.id])

    def test_no_contact_no_proof_then_claimant_obtains_compensation(self):
        w, x, y, z = self.w, self.x, self.y, self.z
        z.prisoner = self.bard.id
        belief = self.accuse()
        w.advance(7)
        self.assertFalse(w.hits['present_proof'])
        self.assertFalse(w.hits['deed_retold'])
        self.witness.prisoner = 0
        funds = y.money
        w.advance(7+SEASON)
        answer = w.log[w.opinions30[x.id, self.fact]]
        proof = w.log[link(answer, 'evidence')]
        self.assertEqual((proof.kind, link(proof, 'testimony')), ('present_proof', self.first.id))
        self.assertEqual(link(w.log[link(proof, 'inquiry')], 'belief'), belief)
        self.assertEqual(answer.why, 'repay')
        self.assertEqual(y.money, funds+w.d.LOAF)
        self.assertFalse(w.hits['request_hearing'])

    def test_relative_can_pass_an_error_to_a_pupil(self):
        w, x, z = self.w, self.x, self.z
        pupil = w.add(0, 22, False)
        pupil.traits = (4, 7, 2, 8)
        x.friends.clear()
        x.children.append(z.id)
        z.parents = [x.id]
        lesson = w.record('graduation', pupil.id, z.id, why='first',
                          key=w.profession(pupil), duration=360, family=False, teacher_rank=1)
        self.accuse()
        w.advance(5)
        messages = [e for e in w.log[1:] if e.kind == 'deed_retold']
        self.assertEqual([e.why for e in messages], ['kin', 'pupil'])
        self.assertEqual(link(messages[-1], 'connection'), lesson)
        view = w.opinions30[pupil.id, self.fact]
        self.assertEqual(w.log[view].delta['depth31'], 2)
        self.assertTrue(w.log[w.actions30[view]].delta['mistaken'])

    def test_only_publicity_tips_the_balance_and_judge_can_order_payment(self):
        w, x, y = self.w, self.x, self.y
        x.values.update(justice=10, fame=70)
        self.accuse()
        w.advance(3)
        self.witness.prisoner = 0
        funds = x.money
        w.advance(7)
        answer = w.log[w.opinions30[x.id, self.fact]]
        self.assertEqual((answer.why, answer.delta['public_count']), ('deny', 1))
        self.assertTrue(answer.delta['loss_changed'])
        self.assertEqual(w.log[link(answer, 'audience')].kind, 'deed_retold')
        verdict = next(e for e in w.log[1:] if e.kind == 'defamation_verdict')
        self.assertEqual((verdict.b, verdict.c, verdict.delta['paid']), (y.id, x.id, w.d.LOAF))
        self.assertEqual(x.money, funds-w.d.LOAF)
        self.assertEqual(link(w.log[link(verdict, 'petition')], 'reply'), answer.id)

    def test_wrong_gift_counts_as_a_loss(self):
        w, x, bard = self.w, self.x, self.bard
        x.values.update(fame=60, justice=5)
        w.verse('legend_stolen', bard.id, self.fact, x.id, self.y.id, prev=self.first.id,
                credit=bard.id, win=True, distorted=True, depth=1, bard=False, posthumous=False)
        w.advance(1)
        answer = w.log[w.opinions30[x.id, self.fact]]
        self.assertEqual((answer.why, answer.delta['sunk']), ('deny', w.d.LOAF))
        self.assertTrue(answer.delta['loss_changed'])
