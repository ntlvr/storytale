"""Проверки круга 24.4. Кэш миров не нужен: выпуск `checks245` и выдуманные главы.

Правила см. `packs/fantasy/weave244.py`, карточки роста — `tell244.Teller.asides`."""
import re
import unittest
from types import SimpleNamespace as N

from packs.fantasy.search.tell244 import Teller
from packs.fantasy.search.chapters243 import Chapter
from packs.fantasy.search.weave244 import FULL, ONCE, shelf, unfinished
from rounds.round245 import OUT, read


def teller(job, ups):
    """Рассказчик с одной главой-подвигом (события 10–20) и повышениями ups: (номер, ступень, повод)."""
    t = Teller.__new__(Teller)
    t.h, t.named, t.p = 1, {7}, {1: N(job=job, female=True, beast='')}
    t.book = [N(key='подвиг', a=10, z=20, ids=set(range(10, 21)))]
    t.L = {n: N(id=n, kind='practice', a=1, b=0, delta={}) for n in (5, 12, 13)}
    t.life = N(of={1: [N(id=n, kind='hero_promotion', a=1, refs={}, delta=dict(rank=r, origin=o)) for n, r, o in ups]},
               kids={5: [], 12: [], 13: []})
    return t


class Round245(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.every = read(OUT/'admitted.json')
        cls.shelf = read(OUT/'evidence.json')

    def test_no_reroll(self):
        rows = [dict(b, cards=[None]*b['cards']) for b in self.every]
        self.assertEqual([(b['seed'], b['hero']) for b in shelf(rows)], [(b['seed'], b['hero']) for b in self.shelf])

    def test_shelf(self):
        self.assertEqual((len(self.shelf), sum(b['epic'] for b in self.shelf)), (10, 5))
        for t in ONCE:
            self.assertLessEqual(sum(t in b['tags'] for b in self.shelf), 1)
        for b in self.shelf:
            self.assertGreaterEqual(len(b['cards']), FULL)

    def test_text(self):
        for b in self.shelf:
            text = [c['text'] for c in b['cards']]
            for c in text:
                self.assertTrue(c[0].isupper() and c.endswith('.'))
                self.assertIsNone(re.search(r'None|[{}]|\.\.|  |нёса', c), c)
            # PV: приписка о прошлом росте во вступлении «странно читается».
            self.assertNotIn('К тому времени', ' '.join(text))
            self.assertLessEqual(sum(x.startswith('После этого') and y.startswith('После этого') for x, y in zip(text, text[1:])), 0)

    def test_people_are_introduced(self):
        # Имена, задетые при разборе глав, не считаются представленными читателю.
        t = teller('гончар', [])
        list(t.asides([]))
        self.assertEqual(t.named, set())

    def test_growth_is_own_card(self):
        # Обе ступени до боя, поводы разные и вне книги: две карточки на своих местах.
        self.assertEqual(sorted(x[0] for x in teller('гончар', [(6, 1, 5), (14, 2, 13)]).asides([])), [6, 20])

    def test_one_card_per_deed(self):
        # Две ступени за одну главу дали бы «после этого… после этого…».
        self.assertEqual(len(list(teller('гончар', [(14, 1, 12), (15, 2, 13)]).asides([]))), 1)
        self.assertEqual(len(list(teller('гончар', [(6, 1, 5), (7, 2, 5)]).asides([]))), 1)

    def test_revenge_is_told_to_the_end(self):
        # Верман: книга кончалась словами «Альберт так и остался жив», а через семь лет он его убил.
        pact = Chapter('сделка', 10, 12, {10, 12}, set(), d=dict(vow=N(b=2)))
        life = N(later=lambda ids, foes: 2 in foes and 30 not in ids or None)
        self.assertTrue(unfinished(life, [pact]))
        done = Chapter('месть', 5, 30, {5, 30}, set(), d=dict(foe=2))
        self.assertFalse(unfinished(life, [pact, done]))

    def test_loss_is_explained_once(self):
        # PV: «потеряла чувство страха, разве это плохо?»
        t = teller('гончар', [])
        t.harmed = set()
        scar = N(kind='maim', delta=dict(loss='fear'))
        self.assertIn('Теперь она лезла', t.lose(scar))
        self.assertNotIn('Теперь', t.lose(scar))
        self.assertNotIn('.', t.lose(N(kind='maim', delta=dict(loss='hand'))))


if __name__ == '__main__':
    unittest.main()
