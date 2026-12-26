import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from engine.packages import catalog, create, manifest
from engine.runtime import Simulation


class Packages(unittest.TestCase):
    def test_detective_imports_no_fantasy(self):
        subprocess.run([sys.executable, "-c", """
import sys
from engine.packages import create
assert list(create("detective").run().stories())
assert not any(n.startswith("packs.fantasy") for n in sys.modules)
assert not set(sys.modules).intersection({"guilds", "world", "gear", "fantasy", "bestiary"})
"""], cwd=Path(__file__).parent.parent, check=True)

    def test_worlds_use_common_engine_and_different_entities(self):
        city = create("detective").world
        realm = create("fantasy").world
        for w in (city, realm):
            self.assertIsInstance(w, Simulation)
            self.assertTrue(w.p)
        self.assertFalse(hasattr(city.p[1], "beast"))
        self.assertFalse(hasattr(city.d, "BEASTS"))
        self.assertEqual(len(city.p[1].skills), 3)
        self.assertEqual(len(realm.p[1].skills), 4)
        self.assertEqual(sum(x.beast == "hoard" for x in realm.p.values()), 1)
        self.assertFalse(realm.systems)

    def test_data_only_package_from_another_folder(self):
        data = manifest("detective")
        pop = data["population"]
        pop["PLACES"] = ["Лунный порт"]
        pop["JOBS"]["analyst"] = pop["JOBS"].pop("detective")
        pop["JOBS"]["analyst"]["titles"] = ["аналитик", "аналитик"]
        data["modules"]["investigation"]["trades"] = ["analyst"]
        data["modules"]["theft"].update(rate=1, traces=["отчёт шлюза"])
        with TemporaryDirectory() as tmp, patch("engine.packages.ROOT", Path(tmp)):
            folder = Path(tmp) / "station"
            folder.mkdir()
            (folder / "pack.json").write_text(json.dumps(data), encoding="utf8")
            self.assertEqual(catalog(), ["station"])
            session = create("station").run()
            self.assertTrue(list(session.stories()))
            for b in session.stories():
                self.assertEqual(session.world.p[b.hero].career.trade, "analyst")
            self.assertEqual(set(session.world.systems["theft"].traces.counts), {"отчёт шлюза"})

    def test_independent_modules(self):
        empty = create("detective", modules=[]).run()
        theft = create("detective", modules=["theft"]).run()
        self.assertEqual(len(empty.world.log), 1)
        self.assertGreater(theft.world.hits["theft.take"], 0)
        self.assertFalse(list(theft.stories()))
        self.assertEqual(set(theft.world.hits), {"theft.take", "theft.trace"})

    def test_reject_bad_combinations(self):
        for options in (dict(modules=["investigation"]), dict(modules=["theft","theft"]),
                        dict(modules=["unknown"]), dict(without=["devil"]), dict(years=0),
                        dict(without=["inspector", "detective"])):
            with self.subTest(options=options), self.assertRaises(ValueError):
                create("detective", **options)
        with self.assertRaises(ValueError):
            create("../fantasy")

    def test_no_leaks_between_sessions(self):
        first = create("detective", 314159).run()
        create("detective", 3, without=["inspector"]).run()
        second = create("detective", 314159).run()
        self.assertEqual(list(first.stories()), list(second.stories()))
        self.assertEqual([vars(e) for e in first.world.log[1:]],
                         [vars(e) for e in second.world.log[1:]])
        self.assertIsNot(first.world.p[1], second.world.p[1])

    def test_disable_entities_and_consequences(self):
        disabled = manifest("fantasy")["optional_entities"]
        w = create("fantasy", without=disabled, years=2).run().world
        self.assertFalse(set(disabled).intersection(x.beast for x in w.p.values()))
        self.assertFalse(set(w.hits).intersection(
            {"gate_open","soul_taken","hell_tithe","restore","grove","pact","foal"}))
        self.assertIsNone(w.fairy_ogre)
        fresh = create("fantasy").world
        self.assertTrue(fresh.devil)
        self.assertTrue(fresh.fairy_ogre)
        self.assertTrue(set(disabled).issubset(x.beast for x in fresh.p.values()))

    def test_same_investigation_in_both_settings(self):
        for key in ("detective", "fantasy"):
            session = create(key, modules=["theft","investigation"], years=1).run()
            w = session.world
            books = list(session.stories())
            self.assertTrue(any(b.source == "investigation" for b in books))
            for b in books:
                self.assertTrue(all(0 < n < len(w.log) and line for n,line in b.cards))
                self.assertEqual(sorted(b.cards), b.cards)
            self.assertTrue(w.hits["case.found"])
            self.assertTrue(set(w.systems["theft"].traces.counts).issubset(
                manifest(key)["modules"]["theft"]["traces"]))

    def test_evidence_goal_money_and_false_accusation(self):
        outcomes = set()
        for seed in range(1, 11):
            w = create("detective", seed).run().world
            for e in w.log[1:]:
                self.assertTrue(all(j < e.id and w.log[j].day <= e.day for j in e.refs))
                if e.kind == "case.found":
                    lot = w.systems["theft"].traces.goods[e.delta["exhibit"]]
                    self.assertEqual((e.a, e.id), (lot.owner, lot.last))
                    self.assertEqual(e.refs[lot.source], "sample")
                    self.assertEqual(e.b, w.log[lot.source].a)
            for x in w.p.values():
                self.assertEqual(x.money, sum(value for value,_ in x.purse))
                self.assertGreaterEqual(x.money, 0)
            for case in w.systems["investigation"].cases:
                outcomes.add(case.status)
                self.assertTrue(case.goal.end)
                crime = w.log[case.crime]
                verdict = w.log[case.goal.end]
                self.assertGreater(verdict.day, crime.day)
                if verdict.b:
                    basis, = [j for j,reason in verdict.refs.items() if reason == "basis"]
                    fact = w.log[basis]
                    self.assertIn(fact.kind, {"case.found", "case.statement"})
                    self.assertEqual(verdict.b, fact.c if fact.kind=="case.statement" else fact.b)
                    self.assertEqual(verdict.b == crime.a, case.status == "solved")
                    self.assertEqual(w.log[case.facts[-1]].a, verdict.b)
        self.assertEqual(outcomes, {"open","wrong","solved"})
