"""Проверки круга 24.2. Кэш миров не нужен: берутся выпуск `checks243` и маленькие
выдуманные главы. Правила см. `packs/fantasy/weave243.py`, сборка `round243.py`."""
import unittest
from types import SimpleNamespace

from packs.fantasy.search.chapters243 import Chapter
from packs.fantasy.search.tell243 import HEX
from packs.fantasy.data.troubles_data import CURSES
from packs.fantasy.search.weave243 import FINAL, SHORT, alike, clash, links, shelf
from rounds.round243 import OUT, read


def life(log=(), unions=()):
    """Заглушка Life: журнал, браки и причины, которых у выдуманных глав нет."""
    return SimpleNamespace(L=log, unions={frozenset(p): 1 for p in unions}, roots=lambda ids: set())


class Round243(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.every = read(OUT/'admitted.json')
        cls.shelf = read(OUT/'evidence.json')

    def test_no_reroll(self):
        rows = [dict(b, cards=[None]*b['cards']) for b in self.every]
        chosen = shelf(rows)
        self.assertEqual([(b['seed'], b['hero'], b['tags']) for b in chosen],
                         [(b['seed'], b['hero'], b['tags']) for b in self.shelf])

    def test_half_epic(self):
        self.assertEqual(sum(b['epic'] for b in self.shelf), 5)
        self.assertEqual(len(self.shelf), 10)
        self.assertEqual(len({b['seed'] for b in self.shelf}), 10)
        self.assertEqual(len({b['name'] for b in self.shelf}), 10)

    def test_no_twins(self):
        for i, x in enumerate(self.shelf):
            for y in self.shelf[:i]:
                self.assertLess(alike(x, y), .7)

    def test_finale_answers_beginning(self):
        # Последняя глава связана с одной из ранних: смерть «ни к месту» не финал.
        for b in self.shelf:
            last = len(b['tags'])-1
            self.assertTrue(any(j == last for _, j, *_ in b['bonds']), b['name'])
            self.assertIn(b['end'], FINAL)

    def test_cards(self):
        for b in self.shelf:
            self.assertGreaterEqual(len(b['cards']), SHORT)
            self.assertNotIn('gap', b)
            self.assertFalse(b['namesakes'])
            for c in b['cards']:
                self.assertTrue(c['events'])
                self.assertTrue(c['text'][0].isupper() and c['text'].endswith('.'))
                for bad in ('None', '{', '«', '..', '  '):
                    self.assertNotIn(bad, c['text'])

    def test_stolen_glory_needs_its_feat(self):
        lie = Chapter('украли славу', 9, 9, {9}, {5}, end='слава досталась другому', d=dict(fact=SimpleNamespace(id=3)))
        feat = Chapter('подвиг', 1, 3, {1, 3}, {5}, d=dict(feat='souls'))
        other = Chapter('подвиг', 1, 4, {1, 4}, {5}, d=dict(feat='cleanse'))
        self.assertIn((0, 1), links(life(), [feat, lie]))
        self.assertNotIn((0, 1), links(life(), [other, lie]))

    def test_stone_does_nothing(self):
        log = [None]+[SimpleNamespace(a=1, kind=k) for k in ('peril', 'vow', 'hex', 'revive')]
        stone = Chapter('камень', 1, 4, {1, 4}, set())
        self.assertTrue(clash(life(log), 1, stone, Chapter('сделка', 2, 2, {2}, set())))
        self.assertFalse(clash(life(log), 1, stone, Chapter('проклятие', 3, 3, {3}, set())))

    def test_one_marriage(self):
        x, y = Chapter('зелье', 1, 1, {1}, {2}), Chapter('свадьба', 2, 2, {2}, {3})
        self.assertTrue(clash(life(unions=[(1, 2), (1, 3)]), 1, x, y))
        self.assertFalse(clash(life(unions=[(1, 2)]), 1, x, y))

    def test_every_curse_has_words(self):
        self.assertEqual(set(HEX), set(CURSES))


if __name__ == '__main__':
    unittest.main()
