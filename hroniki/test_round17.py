"""Regression fixtures are the only place that knows PV's example IDs."""
from pathlib import Path
from unittest import TestCase
from zipfile import ZipFile
from collections import Counter
import json,re
from engine.packages import create
from engine.thread17 import Thread
from packs.fantasy.select17 import Editor
from run import digest
from round17 import ROOT,OUT

def read(path):
    return json.loads(path.read_bytes())


class Comparison(TestCase):
    def test_edition(self):
        for folder,count in [(OUT,14),(OUT/'new',10),(ROOT/'checks19',20)]:
            with ZipFile(folder/'PV.zip') as zipfile:
                self.assertEqual(set(zipfile.namelist()),{'index.html','stories.txt'})
                for name in zipfile.namelist():
                    self.assertEqual(zipfile.read(name),(folder/name).read_bytes())
            rows=read(folder/'evidence.json')
            self.assertEqual(len(rows),count)
            for entry in rows:
                self.assertEqual(len(entry['versions']),2 if folder==OUT else 1)
                for r in entry['versions']:
                    self.assertEqual(r['plot'],sorted(set(c['id'] for c in r['cards'])))
                    self.assertLessEqual(len(r['cards']),12)
                    self.assertLessEqual(len(r['people']),4)
                    self.assertIn(r['hero'],r['people'])
                    for c in r['cards']:
                        self.assertNotIn('@',c['text'])
                        self.assertIn(str(c['id']),entry['evidence']['facts'])
                        for start,end,i in c['mentions']:
                            self.assertIn(i,r['people'])
                            self.assertTrue(c['text'][start:end].isalpha())

    def test_originals(self):
        original=ROOT/'checks16'
        key=(original/'key.txt').read_text('utf8').splitlines()
        positions=(OUT/'key.txt').read_text('utf8').splitlines()
        pairs=read(OUT/'evidence.json')
        printed=[]
        for idx,line in enumerate(key):
            _,seed,rank,*_=map(int,re.findall('[0-9]+',line))
            old=read(original/f'{seed}.json')['stories'][rank-1]
            pair=pairs[idx]['versions']
            new=int(positions[idx][-1])-1
            self.assertEqual(pair[1-new]['cards'],old['cards'])
            self.assertEqual(pair[new]['hero'],old['hero'])
            printed.append(pair[new])
        self.assertEqual(printed[5]['closing'],[52593])
        self.assertTrue({52548,52551}<=set(printed[5]['plot']))
        self.assertEqual(len(printed[11]['plot']),6)
        self.assertTrue({30978,31214,34425,37791}<=set(printed[8]['plot']))
        self.assertIn('сама увидела',' '.join(c['text'] for c in printed[6]['cards']))
        self.assertNotIn('Чтобы уберечься от чумы',' '.join(c['text'] for r in printed for c in r['cards']))

    def test_intersection_from_each_piece(self):
        w=create('fantasy',3454,years=100).run().world
        ed=Editor(w)
        expected={50640,50641,52800,52803,52946,53412,53413,67020,69056,77041,81227,81235,
                  89916,89917,89918,95929,95934,95994,97035,101162,101175,101463,101472}
        for i in sorted(expected):
            with self.subTest(anchor=i):
                events=next(path for people,path in ed.graph.clusters(i) if people=={572,443,725,802})
                self.assertTrue(expected<=set(events),expected-set(events))
                self.assertLess(len(events),200)
        self.assertEqual(digest(w),read(OUT/'stats.json')['3454']['checksum'])

