"""Проверки перехода от одиночного чтения к переплетённым судьбам."""
import json
import unittest
from collections import Counter
from cycles import FATES,SEEDS
from fate_report import TITLES,read


class FateTests(unittest.TestCase):
    def test_unfiltered(self):
        for stage in TITLES:
            folder=FATES/f'round-{stage}'
            for seed in SEEDS:
                with self.subTest(stage=stage,seed=seed):
                    raw=read(folder/f'{seed}.json')
                    info=raw['info']
                    stories=read(folder/f'{seed}-stories.json')['stories']
                    index=(folder/f'{seed}-all.tsv').read_text(encoding='utf8').splitlines()[1:]
                    self.assertEqual([b['vow'] for b in stories],[int(row.split()[0]) for row in index])
                    self.assertEqual([b['cards'] for b in raw['books']],[b['cards'] for b in stories[:10]])
                    self.assertEqual(10,len(raw['books']))
                    for b in stories:
                        self.assertEqual(b['dates'],sorted(b['dates']))
                        self.assertGreaterEqual(len(b['cards']),3)
                        self.assertEqual(len(b['cards']),len({t for n,t in b['cards']}))
                        self.assertLessEqual(len(b['names']),4)
                        self.assertEqual(b['cards'][0][0],b['vow'])
                        self.assertIn('мечтал',b['cards'][0][1])
                        self.assertTrue(all(0<len(t.split())<=15 and n in b['proof'] for n,t in b['cards']))
                    for b in raw['books']:
                        kinds={e['kind'] for e in b['evidence']}
                        self.assertEqual(b['bloodless'],'kill' not in kinds)
                        self.assertEqual(b['peaceful'],not kinds.intersection({'attack','win','pursuit'}))
                    for flag in ('peaceful','bloodless'):
                        self.assertEqual(info[flag],sum(b[flag] for b in stories[:10]))

    def test_variable_length(self):
        lengths=set()
        for seed in SEEDS:
            data=read(FATES/'round-7'/f'{seed}-stories.json')
            counts=Counter(str(len(b['cards'])) for b in data['stories'])
            self.assertEqual(data['info']['lengths'],counts)
            lengths.update(map(int,counts))
        self.assertTrue(any(n%2 and n>8 for n in lengths))
        self.assertTrue(lengths.intersection({10,11,12}))
        self.assertGreater(max(lengths),12)

    def test_same_world(self):
        for seed in SEEDS:
            old,new=(read(FATES/f'round-{stage}'/f'{seed}-stories.json') for stage in (6,7))
            self.assertEqual(old['info']['sha256'],new['info']['sha256'])
            self.assertEqual(old['info']['events'],new['info']['events'])
            self.assertEqual([r['vow'] for r in old['stories']],[r['vow'] for r in new['stories']])
            self.assertEqual(old['info']['woven'],0)
            self.assertGreater(new['info']['woven'],0)

    def test_paths(self):
        for seed in SEEDS:
            folder=FATES/'round-7'
            rows=read(folder/f'{seed}-stories.json')['stories']
            stories={row['vow']:row for row in rows}
            log={e['id']:e for e in map(json.loads,(folder/f'{seed}-facts.jsonl').read_text(encoding='utf8').splitlines())}
            for vow,b in stories.items():
                self.assertEqual(log[vow]['refs'][str(b['cause'])],'cause')
                for link in b['related']:
                    self.assertLess(vow,link['other'])
                    self.assertNotEqual(b['hero'],stories[link['other']]['hero'])
                    self.assertTrue(all(str(i) in log[j]['refs'] for i,j in zip(link['path'],link['path'][1:])))
                cross=b['cross']
                if not cross:
                    continue
                self.assertIn(cross,b['related'])
                self.assertIn(cross['other'],[n for n,t in b['cards']])
                self.assertIn(cross['witness'],b['proof'])
                self.assertEqual(len({t for n,t in b['cards']}),len(b['cards']))
                self.assertLessEqual(sum(log[n]['kind']=='pulled_out' for n,t in b['cards']),1)

    def test_new_mechanics_observed(self):
        events=Counter()
        for seed in SEEDS:
            events.update(read(FATES/'round-7'/f'{seed}.json')['info']['events'])
        for kind in ('renounce','kept_word','broken_word','foster','maim','hex','cleanse',
                     'exile','lien','sell_charm','guardian_wakes','buried','pulled_out','vault_open'):
            self.assertGreater(events[kind],0,kind)
