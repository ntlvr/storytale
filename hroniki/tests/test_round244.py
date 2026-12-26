"""Проверки круга 24.3. Кэш миров не нужен: выпуск `checks244` и выдуманные главы.

Правила см. `packs/fantasy/weave244.py`, справки о причинах — `search/chapters244.py`."""
import unittest
from types import SimpleNamespace as N

from packs.fantasy.search.chapters243 import Chapter
from packs.fantasy.search.weave243 import SHORT, shelf
from packs.fantasy.search.weave244 import HEART, MAGIC, WILL, direct, fits, prune
from rounds.round244 import OUT, read


def ch(key, n, end='', epic=False, **d):
    return Chapter(key, n, n, {n}, set(), epic=epic, end=end, d=d)


SAME = (3, ['тот же человек'])
CAUSE = (3, ['причина'])


class Round244(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.every = read(OUT/'admitted.json')
        cls.shelf = read(OUT/'evidence.json')

    def test_no_reroll(self):
        rows = [dict(b, cards=[None]*b['cards']) for b in self.every]
        self.assertEqual([(b['seed'], b['hero']) for b in shelf(rows)], [(b['seed'], b['hero']) for b in self.shelf])

    def test_shelf(self):
        self.assertEqual((len(self.shelf), sum(b['epic'] for b in self.shelf)), (10, 5))
        self.assertEqual(len({b['seed'] for b in self.shelf}), 10)
        for b in self.shelf:
            self.assertGreaterEqual(len(b['cards']), SHORT)
            for c in b['cards']:
                self.assertTrue(c['events'] and c['text'][0].isupper() and c['text'].endswith('.'))
                for bad in ('None', '{', '..', '  ', 'нёса'):
                    self.assertNotIn(bad, c['text'])

    def test_every_book_has_magic(self):
        # Требование PV: фэнтези в каждой книге, и в бытовой тоже.
        for b in self.every:
            self.assertTrue(any(t.split(':')[0] in MAGIC for t in b['tags']), b['name'])

    def test_plain_drama_is_out(self):
        # Желара: увечье, свадьба, измена, плен, убийство — всё это могло быть и в драме.
        book = [ch('увечье', 1), ch('свадьба', 2), ch('предан', 3), ch('плен', 4), ch('убит', 5, 'убит')]
        self.assertFalse(fits(book, {(1, 2): SAME, (2, 4): SAME, (3, 4): SAME}))

    def test_list_of_troubles_is_out(self):
        # Лисора: чудовище, превращение, камень, проклятие, смерть. Сама ничего не решала.
        book = [ch('чудовище', 1), ch('стал чудовищем', 2), ch('камень', 3), ch('проклятие', 4), ch('убит', 5, 'убит')]
        self.assertFalse(fits(book, {(0, 1): (9, ['причина', 'перевёртыш']), (1, 4): (7, ['причина', 'перевёртыш'])}))

    def test_decision_leads_to_finale(self):
        # Одолел дьявола, полез на некромантку, погиб: решение, рост, расплата.
        turn = (5, ['перевёртыш'])
        book = [ch('своя душа', 1), ch('подвиг', 2, epic=True, feat='souls', won=True),
                ch('подвиг', 3, 'гибнет на подвиге', epic=True, feat='necromancer', won=False)]
        book.insert(0, ch('открыл врата ада', 0, epic=True))
        self.assertTrue(fits(book, {(0, 1): turn, (1, 2): turn, (2, 3): turn}))
        self.assertFalse(fits(book, {(0, 1): turn, (1, 2): turn, (2, 3): CAUSE}))

    def test_help_is_direct_cause(self):
        # Ника: облик тролля (2) стоит среди причин победы (4), а победа дала корону (5).
        log = [None]+[N(kind=k, refs=r) for k, r in (('hunt', {}), ('form_change', {}), ('kit', {}), ('win', {2: 'body', 3: 'kit'}), ('crown', {4: 'vacant'}))]
        life = N(L=log)
        self.assertTrue(direct(life, ch('стал чудовищем', 2), ch('трон', 5)))
        self.assertFalse(direct(life, ch('чудовище', 3), ch('трон', 5)))

    def test_monster_takes_throne(self):
        # Поступок ведёт к поступку — арка есть. Тот же герой, просто убитый охотником, — нет (Лисора).
        helped = (3, ['прямая причина'])
        way = {(0, 1): (6, ['перевёртыш']), (1, 2): helped}
        start = [ch('чудовище', 1, epic=True), ch('стал чудовищем', 2)]
        self.assertTrue(fits(start+[ch('трон', 3, 'трон', epic=True)], way))
        self.assertFalse(fits(start+[ch('убит', 3, 'убит')], way))

    def test_same_loss_twice(self):
        scar = N(delta=dict(loss='sight'))
        book = [ch('открыл врата ада', 0, epic=True), ch('подвиг', 1, epic=True, feat='souls', scar=scar, won=False),
                ch('подвиг', 2, 'гибнет на подвиге', epic=True, feat='necromancer', scar=scar, won=False)]
        turn = (5, ['перевёртыш'])
        self.assertFalse(fits(book, {(0, 1): turn, (1, 2): turn}))

    def test_prune_drops_strangers(self):
        self.assertEqual(prune([0, 1, 2, 3], {(0, 3): SAME, (1, 3): CAUSE, (2, 3): (5, ['перевёртыш'])}), [0, 2, 3])

    def test_love_is_not_will(self):
        self.assertFalse(HEART & WILL)


if __name__ == '__main__':
    unittest.main()
