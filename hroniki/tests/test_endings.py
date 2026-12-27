"""Контракт обратного поиска. Используем только диапазон настройки."""
import pickle
import unittest
from modules.endings import Graph, Fact, Rates
from packs.fantasy.base.courage import world
from packs.fantasy.search.endings.search import search, shelf
from packs.fantasy.search.endings.history import initial


class Cause(unittest.TestCase):
    def test_branch_keeps_whole_path(self):
        # Доход и неприятность вытекают из одного решения независимо.
        # Между ними по времени есть необходимая причина, её нельзя потерять.
        f = {1: Fact('a','goal',1,'need'),
             2: Fact('b','choice',1,'need','act',target=2),
             3: Fact('c','benefit',1,gains=((1,'result'),),rule='rule'),
             4: Fact('d','change',2), 5: Fact('e','outcome',2,losses=((1,'health'),))}
        links = {1:[], 2:[1], 3:[2], 4:[2], 5:[1,2,4]}
        graph = Graph(f,links,lambda *_: False)
        arcs = list(graph.explain(5))
        self.assertIn((1,2,3,4,5), [arc.ids for arc in arcs])
        for arc in arcs:
            self.assertIn((4,5),arc.edges)
            self.assertIn((2,4),arc.edges)
            self.assertTrue(graph.reaches([5],2,set(arc.ids)))
        links[4],links[5] = [],[4]
        self.assertFalse(list(Graph(f,links,lambda *_: True).explain(5)))

    def test_each_change_is_about_the_same_subject(self):
        first = Fact('a','choice',1,'need','act',target=2,
                     gains=((1,'property'),),losses=((2,'property'),),opposes=('role',))
        def turn(f):
            graph = Graph({1:first,2:f},{1:[],2:[1]}, lambda *_:False)
            return graph.reverse((1,2),1)[0]
        self.assertEqual('identity',turn(Fact('','result',1,becomes=('role',))))
        self.assertEqual('swap',turn(Fact('','result',2,target=1,losses=((1,'property'),))))
        self.assertEqual('undo',turn(Fact('','result',3,losses=((1,'property'),))))
        self.assertFalse(turn(Fact('','result',3,losses=((4,'property'),))))

    def test_rare_uses_decisions_as_denominator(self):
        rates = Rates()
        rates.add([('need','act',[('outcome',)]*3), ('need','avoid',[])])
        self.assertEqual((2,1,1), rates.counts('need','act',('outcome',)))
        self.assertGreater(rates.score((20,2,1)),rates.score((20,18,17)))


class WholeWorld(unittest.TestCase):
    def test_seed_log_and_evidence(self):
        # Короткий отрезок первого зерна настройки оставляет тесту стоимость
        # двух запусков по 12 лет. Результат должен быть непустым.
        first = None
        for _ in range(2):
            w = world(45010001,12)
            before = initial(w)
            w.run()
            snapshot = pickle.dumps(w.log)
            rows = search(w,start=before)
            self.assertEqual(snapshot,pickle.dumps(w.log))
            if first is not None:
                self.assertEqual(rows,first)
            first = rows
            good, missed, funnel, _ = rows
            self.assertTrue(good)
            self.assertTrue(missed)
            self.assertEqual(len(good),funnel['допущено'])
            self.assertEqual(len(missed),funnel['слабый конец'])
            self.assertEqual(1,len(shelf(good)))
            for s in good+missed:
                self.assertEqual(len(s.ids),len(s.cards))
                self.assertTrue(5<=len(s.ids)<=8)
                self.assertEqual(tuple(sorted(set(s.ids))),s.ids)
                self.assertIn(s.choice,s.ids[:-1])
                for j,line in zip(s.ids,s.cards):
                    self.assertEqual(j,w.log[j].id)
                    self.assertNotIn('@',line)
                    self.assertTrue(line.endswith('.'))
                    self.assertNotIn(w.log[j].kind,('leg','depart','arrive','practice','work','plot_rent'))
