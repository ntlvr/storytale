"""Проверки круга 24.1б. Кэш миров не нужен: берутся выпуск `checks242` и маленькие
выдуманные журналы. Правила см. `packs/fantasy/arcs242.py`, сборка `round242.py`."""
import unittest
from collections import Counter
from types import SimpleNamespace

from packs.fantasy.search.arcs241 import ranked
from packs.fantasy.search.arcs242 import ADMITTED, LIMIT, forced, healed, select, themes, weakness
from rounds.round242 import OUT, read


def event(id, kind, a=0, b=0, c=0, refs=None, **delta):
    return SimpleNamespace(id=id, kind=kind, a=a, b=b, c=c, why='', refs=refs or {}, delta=delta)


def hospital(patients):
    """Журнал: хозяин 1 поднял лекаря 2, тот по приказу сварил лекарство для patients."""
    log = [None, event(1, 'bind_body', 1, 2), event(2, 'make', 1, 0, 2, {1: 'binding'})]
    log += [event(n, 'cure', who, refs={2: 'remedy'}) for n, who in enumerate(patients, 3)]
    return SimpleNamespace(log=log)


class Round242(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.admitted = read(OUT/'admitted.json')
        cls.shelf = read(OUT/'evidence.json')
        cls.stats = read(OUT/'stats.json')

    def test_no_reroll(self):
        chosen = select(list(reversed(self.admitted)))
        self.assertEqual([ranked(s) for s in chosen], [ranked(s) for s in self.shelf])
        self.assertEqual(len(chosen), 10)

    def test_limits(self):
        self.assertEqual(len({s['seed'] for s in self.shelf}), 10)
        self.assertLessEqual(max(Counter(t for s in self.shelf for t in themes(s)).values()), LIMIT)
        self.assertLessEqual(max(Counter(s['line'] for s in self.shelf).values()), LIMIT)
        self.assertFalse(any(s['namesakes'] for s in self.shelf))

    def test_cards(self):
        text = (OUT/'stories.txt').read_text('utf8')
        for s in self.shelf:
            self.assertIn(len(s['cards']), range(4, 13))
            for c in s['cards']:
                self.assertIn(c['text'], text)
                self.assertRegex(c['text'], r'^[А-ЯЁ].*\.$')
                self.assertNotRegex(c['text'], r'None|  |\.\.|монет|[«"].*[!?][»"]')
            shown = {n for c in s['cards'] for n in c['events']}
            self.assertTrue({s['root'], s['finish']} <= shown)

    def test_controls(self):
        rows = {r[0]: r[3] for r in self.stats['controls']}
        for name in ('Ронина', 'Рикон', 'Норвит', 'Ника и Верела', 'Диана и Миран'):
            self.assertRegex(rows[name], r'^\d+ из \d+$')

    def test_forced_deed(self):
        def ask(patients, kin):
            w = hospital(patients)
            s = dict(root=1, witness=3, finish=3)
            return forced(w, s, 2, lambda a, b, at: kin, healed(w))
        self.assertIsNone(ask([10], False))              # один чужой: приказ и есть приказ
        self.assertIsNotNone(ask([10], True))            # вылечил родного
        self.assertIsNotNone(ask(range(10, 15), False))  # вылечил пятерых

    def test_escape_is_not_an_ending(self):
        log = [None, event(1, 'relic_guard', 5), event(2, 'relic_will', 5, 6), event(3, 'sacrifice', 7)]
        w = SimpleNamespace(log=log)
        s = dict(witness=1, finish=2, hero=5, reason='maker')
        def ask(evidence, end='избегает смерти'):
            return weakness(w, s, dict(end=end, evidence=evidence), lambda a, b, at: False)
        self.assertEqual(ask([1, 2]), 'просто избежал смерти')
        self.assertEqual(ask([1, 2, 3]), '')             # спасение оплачено жертвой
        self.assertEqual(ask([1, 2], 'погибает'), '')

    def test_petty_theft(self):
        log = [None, event(1, 'form_take', 5, 6), event(2, 'kill', 6, 5)]
        w = SimpleNamespace(log=log)
        for reason, weak in (('effect', True), ('maker', False)):   # maker — случай Норвита
            s = dict(witness=1, finish=2, hero=5, reason=reason)
            got = weakness(w, s, dict(end='погибает', evidence=[1, 2]), lambda a, b, at: False)
            self.assertEqual(bool(got), weak)


if __name__ == '__main__':
    unittest.main()
