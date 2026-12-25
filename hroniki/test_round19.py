"""Regression checks for choices, measured balance and the published edition."""
import json
from collections import Counter
from unittest import TestCase

from balance19 import ROOT, SEEDS, measure
from packs.fantasy.troubles import world, ALL, CURSES, LOSSES
from packs.fantasy.books19 import Editor, consecutive
from run import digest


def load(name):
    return json.loads((ROOT/name).read_bytes())


class Troubles(TestCase):
    def test_review(self):
        from review_pv import build
        html=(ROOT.parent/'checks16/index.html').read_text('utf8')
        self.assertEqual(html,build())
        rows=json.loads(html.split('id="data">',1)[1].split('</script>',1)[0])
        self.assertEqual(len(rows),20)
        self.assertEqual(len({r['key'] for r in rows}),20)
        for r in rows:
            self.assertTrue(8<=len(r['events'])<=12)
            self.assertEqual(r['events'],sorted(set(r['events'])))
        self.assertEqual(html.count('<article>'),20)

    def test_census(self):
        rows=load('stats.json')
        self.assertEqual([r['seed'] for r in rows],list(SEEDS))
        self.assertGreaterEqual(len(CURSES),30)
        self.assertGreaterEqual(len(LOSSES),15)
        self.assertEqual(len({tuple(sorted(r['pool'])) for r in rows}),len(rows))
        for r in rows:
            _,affected,people=r['population_peak']
            self.assertLess(affected/people,.12)
            self.assertEqual(set(r['pool'])-CURSES.keys(),set())
            self.assertEqual(set(r['loss_pool'])-LOSSES.keys(),set())
            self.assertEqual(len(r['pool']),11)
            self.assertEqual(len(r['loss_pool']),6)
            self.assertEqual(r['injuries'],sum(r['sources'].values()))
            self.assertLessEqual(max(r['cases'].get(k,0) for k in LOSSES)*4,r['injuries'])
            for k,v in r['changed_cases'].items():
                self.assertLessEqual(v,r['cases'][k])
                self.assertLessEqual(v,r['changes'][k])
        for k,harm in ALL.items():
            self.assertTrue(harm.effect)
            self.assertGreater(sum(r['changed_cases'].get(k,0) for r in rows),0,k)
        self.assertEqual(set.union(*(set(r['justice']) for r in rows)),{'kill','spare','payment','court'})
        self.assertEqual(set.union(*(set(r['sources']) for r in rows)),{'work','magic','cold','combat','graft','pact'})

    def test_replay(self):
        stats=load('edition.json')
        w=world(stats['seed']).run()
        self.assertEqual(json.loads(json.dumps(measure(w))),stats)
        rows=list(consecutive(Editor(w)))
        self.assertEqual(len(rows),20)
        self.assertLessEqual(max(Counter(r['trouble'] for r in rows).values()),2)
        self.assertEqual(json.loads(json.dumps(rows)),[item['versions'][0] for item in load('evidence.json')])
        for row in rows:
            anchors=[w.log[i] for i in row['plot'] if w.log[i].kind in ('maim','hex')]
            self.assertGreaterEqual(len(row['cards']),8)
            self.assertLessEqual(len(row['cards']),12)
            self.assertIn(row['anchor'],[a.id for a in anchors])
            self.assertEqual({a.delta['trouble'] for a in anchors},{row['trouble']})
            for a in anchors:
                if a.id!=row['anchor']:
                    handover=w.log[next(i for i,t in w.log[row['anchor']].refs.items() if t=='cause')]
                    self.assertEqual(handover.kind,'curse_pass')
                    self.assertEqual(handover.refs.get(a.id),'burden')
            self.assertTrue(any(w.log[i].kind=='harm_choice' and
                                w.log[i].delta['source']==row['anchor'] for i in row['plot']))
        for e in w.log[1:]:
            if e.kind in ('harm_choice','harm_effect'):
                source=e.delta['source']
                self.assertLess(source,e.id)
                self.assertEqual(w.log[source].a,e.a)
                self.assertTrue(any(w.log[j].kind=='harm_trigger' and w.log[j].why==e.why
                                    for j in e.refs))
        self.assertEqual(digest(w),stats['checksum'])

