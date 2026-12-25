"""Мини-журналы с известными исходами. Не зависят от поиска книг и сохранённых миров."""
import json
from types import SimpleNamespace
from unittest import TestCase

from audit21 import audit, summary
from engine.model import Event


class AuditTest(TestCase):
    def setUp(self):
        people = {i: SimpleNamespace(beast=species, job=0)
                  for i, species in enumerate(['', '', 'troll', '', 'ghoul'], 1)}
        self.world = SimpleNamespace(seed=19012, stage=21, p=people, log=[None], checksum='abc')

    def add(self, kind, a=1, b=3, why='', refs=None, **delta):
        log = self.world.log
        log.append(Event(len(log), 0, 0, kind, a, b, 0, why, refs or {}, delta, []))
        return len(log)-1

    def fight(self, a, b, why, chance, won, refs=None, **extra):
        attack = self.add('attack', a, b, why, refs, **extra)
        winner, loser = (a, b) if won else (b, a)
        return self.add('win', winner, loser, why, {attack: 'contest'},
                        probability=chance, attacker=a)

    def test_ambush_is_not_a_hunt_and_helper_is_not_a_civilian(self):
        win = self.fight(1, 3, 'hunt', .81, False)
        self.add('kill', 3, 1, 'hunt', {win: 'blow'})
        self.add('kill', 3, 2, 'aid', {win: 'blow'})
        self.fight(2, 4, 'hunt', .16, True)
        self.fight(4, 3, 'avenge', .25, False)
        win = self.fight(3, 4, 'ambush', .95, True, species='troll', activity='bridge')
        self.add('kill', 3, 4, 'ambush', {win: 'blow'})
        peril = self.add('peril', 5, 2, 'bite')
        self.add('kill', 5, 2, 'blood', {peril: 'blow'})
        row = audit(self.world)
        self.assertEqual(row['chances'], dict(hunt=[.81], hunt_people=[.16],
                                              beast_other=[.25], ambush=[.95]))
        self.assertEqual(row['wins']['ambush'], 1)
        self.assertEqual(row['totals']['civilians'], 2)
        self.assertEqual(row['beasts']['troll'], dict(killed=3, ambush=1, ambushed=1,
                                                       others=1, hunters=1))
        self.assertEqual(row['activities']['bridge']['killed'], 1)
        self.assertEqual(row['beasts']['ghoul']['peril'], 1)

    def test_repeated_refusal_and_first_result_only(self):
        first = self.add('risk', why='hunt', accept=False)
        arm = self.add('rethink', why='arm', refs={first: 'risk'}, method='arm')
        second = self.add('risk', why='hunt', refs={arm: 'preparation'}, accept=False)
        train = self.add('rethink', why='train', refs={second: 'risk'}, method='train')
        self.fight(1, 5, 'hunt', .88, True, {train: 'preparation'})
        accepted = self.add('risk', why='hunt', accept=True)
        win = self.fight(1, 3, 'hunt', .4, False, {train: 'preparation', accepted: 'risk'})
        self.add('kill', 3, 1, 'hunt', {win: 'blow'})
        self.fight(1, 3, 'hunt', .9, True, {train: 'preparation'})
        self.add('risk', why='duel', accept=False)
        row = audit(self.world)
        self.assertEqual(row['risks']['hunt'], 3)
        self.assertEqual(row['refusals']['hunt'], 2)
        for name in ('arm', 'train'):
            counts = row['methods'][name]
            self.assertEqual((counts['won'], counts['lost'], counts['dead']), (0, 1, 1))
        self.assertEqual(row['methods']['unknown']['unanswered'], 1)

    def test_paid_hunter_and_petition(self):
        risk = self.add('risk', why='hunt', accept=False)
        hire = self.add('rethink', 1, 2, 'hire', {risk: 'risk'})
        win = self.fight(2, 3, 'hunt', .5, False, {hire: 'motive'})
        self.add('kill', 3, 2, 'hunt', {win: 'blow'})
        risk = self.add('risk', why='hunt', accept=False)
        petition = self.add('rethink', 1, 2, 'petition', {risk: 'risk'})
        summons = self.add('summons', 4, 3, 'troll', {petition: 'peril'})
        self.fight(4, 3, 'hunt', .7, True, {summons: 'motive'})
        counts = audit(self.world)['methods']
        self.assertEqual(counts['hire']['lost'], 1)
        self.assertEqual(counts['hire']['dead'], 0)
        self.assertEqual(counts['petition']['won'], 1)
        self.assertEqual(counts['petition']['delegated'], 1)

    def test_payment_after_travel(self):
        risk = self.add('risk', why='save', accept=False)
        answer = self.add('rethink', why='ransom', refs={risk: 'risk'})
        trip = self.add('depart', refs={answer: 'preparation'})
        arrival = self.add('arrive', journey=trip)
        self.add('ransom', refs={arrival: 'arrival'})
        self.assertEqual(audit(self.world)['methods']['ransom']['deal'], 1)

    def test_departures_and_dreams(self):
        self.add('dead_rise')
        self.add('dead_rise')
        self.add('bind_body')
        self.add('leave_legion')
        self.add('bind_freed')
        self.add('harm_trigger', why='restrained')
        self.add('harm_choice', why='restrained')
        proof = self.add('legend_told')
        self.add('wish', why='glory', trade='guard')
        self.add('wish', why='glory', trade='food', inspiration=proof)
        self.add('wish', why='glory')
        r = audit(self.world)
        self.assertEqual(r['totals']['restrained'], 1)
        self.assertEqual(r['totals']['unusual'], 2)
        self.assertEqual(r['totals']['inspired'], 1)
        self.assertEqual(r['totals']['inferred_trade'], 1)
        self.assertIn('1 / 2 / 50.0%', summary([r]))

    def test_pooled_distribution_paired_books_and_json(self):
        self.fight(1, 2, 'duel', .1, True)
        first = dict(audit(self.world), books=7, romance=1)
        self.world.log = [None]
        self.fight(1, 2, 'duel', .8, True)
        self.fight(1, 2, 'duel', .9, False)
        second = dict(audit(self.world), seed=19013, books=3, romance=0)
        before = dict(first, stage=19, books=5)
        last = dict(second, stage=22, books=3)
        rows = [last, second, before, first]
        encoded = json.dumps(rows)
        report = summary(json.loads(encoded))
        self.assertEqual(json.dumps(rows), encoded)
        self.assertIn('Этап 19 | Этап 21 | Этап 22', report)
        self.assertIn('80.0% / 60.0% / 66.7% / 3', report)
        self.assertIn('10 / 5.00 / 5', report)
        self.assertIn('фэнтези +2', report)
        with self.assertRaises(ValueError):
            summary([first, first])
