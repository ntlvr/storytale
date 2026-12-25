"""Объявление войны, набор и первая битва происходят за один полевой сбор."""
from unittest import TestCase
from unittest.mock import patch

from packs.fantasy.courage21 import world
from packs.fantasy.audit23 import replay


class WarCouncil(TestCase):
    def setUp(self):
        self.w = world(7, 1, 26)
        self.attacker, self.defender = list(self.w.g.values())[:2]
        self.attacker.rivals = [self.defender.id]
        for group in self.w.g.values():
            group.treasury = 0
        self.attacker.treasury = 6

    def prepare(self, realm, total):
        for p in self.w.recruiting_lands(realm):
            p.people = total if p.loc == realm.seat else 0

    def refuse(self):
        w, a, b = self.w, self.attacker, self.defender
        start = w.inventory()
        with patch.object(w.r, 'random', return_value=0):
            w.war_round()
        self.assertEqual((a.war, b.war, a.treasury), (0, 0, 6))
        self.assertEqual(w.inventory(), start)
        self.assertFalse(w.armies)
        for kind in ('war', 'muster', 'field_battle', 'proclaim'):
            self.assertEqual(w.hits[kind], 0)

    def test_attacker_without_people(self):
        self.prepare(self.attacker, 0)
        self.refuse()

    def test_no_partial_levy_if_defender_cannot_muster(self):
        self.prepare(self.defender, 399)
        self.refuse()

    def test_population_floor_does_not_guarantee_a_levy(self):
        self.prepare(self.defender, 756)
        with patch.object(self.w.field_rng, 'uniform', return_value=.185):
            self.refuse()

    def test_no_free_land_to_fight_over(self):
        for p in self.w.recruiting_lands(self.defender):
            if p.loc != self.defender.seat:
                p.master = self.attacker.ruler
        self.refuse()

    def test_standing_host_needs_no_new_levy(self):
        w, a = self.w, self.attacker
        cause = w.record('wish', a.ruler, why='land')
        host = w.muster(a, cause)
        self.assertTrue(host.size)
        self.prepare(a, 0)
        with patch.object(w.r, 'random', return_value=0):
            w.war_round()
        self.assertTrue(a.war)
        self.assertEqual(w.log[a.war].delta['levies'][0], 0)
        self.assertEqual(w.log[w.campaigns[a.war]].delta['hosts'][0], host.id)
        self.assertEqual(w.hits['muster'], 2)

    def test_single_population_draw_is_binding_for_both_sides(self):
        w, a, b = self.w, self.attacker, self.defender
        self.prepare(a, 1000)
        self.prepare(b, 1000)
        with patch.object(w.r, 'random', return_value=0), \
             patch.object(w.field_rng, 'uniform', wraps=w.field_rng.uniform) as draw:
            draw.side_effect = lambda lo, hi: .15 if lo == .085 else lo
            w.war_round()
            self.assertEqual(sum(c.args == (.085,.185) for c in draw.call_args_list), 2)
        war, battle = w.log[a.war], w.log[w.campaigns[a.war]]
        self.assertEqual((a.war, a.treasury), (b.war, 0))
        self.assertEqual(war.delta['levies'], [150, 150])
        self.assertEqual([e.delta['total'] for e in w.log[1:] if e.kind=='muster'], [150,150])
        self.assertEqual(battle.refs[war.id], 'cause')
        self.assertEqual((war.day, war.loc), (battle.day, battle.loc))

    def test_the_war_keeps_its_target_after_supply_costs(self):
        w=self.w
        select=w.campaign_site
        with patch.object(w.r,'random',return_value=0), \
             patch.object(w,'campaign_site',side_effect=select) as selected:
            w.war_round()
        self.assertEqual(selected.call_count,1)
        war=self.attacker.war
        self.assertEqual(w.log[war].loc,w.log[w.campaigns[war]].loc)

    def test_all_declarations_have_a_battle_and_the_census_balances(self):
        w = world(10, 6, 26).run()
        declared = {e.id for e in w.log[1:] if e.kind == 'war'}
        self.assertTrue(declared)
        self.assertEqual(declared, w.campaigns.keys())
        for n in declared:
            war, battle = w.log[n], w.log[w.campaigns[n]]
            self.assertEqual(war.day % 360, 90)
            self.assertEqual((war.day,war.loc), (battle.day,battle.loc))
            self.assertEqual(battle.refs[n], 'cause')
            self.assertGreater(min(battle.delta['counts']), 0)
        replay(w)
