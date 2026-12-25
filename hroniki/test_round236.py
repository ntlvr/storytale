import unittest,re,json
from publish236 import read,OUT,PRIOR,tally,ROUND

class CardTournament(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key=read(OUT/'key.json')
        cls.source=read(PRIOR/'evidence.json')
        cls.books=read(OUT/'evidence.json')
        cls.deck=json.loads(re.search(r'id="data">(.*?)</script>',(OUT/'index.html').read_text('utf8')).group(1))

    def test_locked(self):
        self.assertEqual(self.key['pairs'],read(PRIOR/'key.json')['pairs'])
        self.assertEqual(len(self.deck),len(self.source))
        self.assertEqual(len(self.books),len(self.source))
        for old,new,visible in zip(self.source,self.books,self.deck):
            self.assertEqual(set(visible),{'key','left','right'})
            self.assertEqual(old['key'],visible['key'])
            self.assertEqual(new['checksum'],old['checksum'])
            for side in ('left','right'):
                for k in ('root','hero','finish'):
                    self.assertEqual(new[side][k],old[side][k])
                self.assertEqual(set(visible[side]),{'title','cards'})
                self.assertEqual(visible[side]['cards'],new[side]['cards'])

    def test_proof(self):
        for book in self.books:
            for side in ('left','right'):
                s=book[side]
                log={e['id']:e for e in s['facts']}
                cards=s['cards']
                self.assertTrue(7<=len(cards)<=12)
                self.assertEqual(len({c['text'] for c in cards}),len(cards))
                self.assertTrue({s['root'],s['finish']}<=set(log))
                self.assertEqual([c['id'] for c in cards],sorted({c['id'] for c in cards}))
                for c in cards:
                    self.assertIn(c['id'],c['events'])
                    self.assertEqual(c['day'],log[c['id']]['day'])
                    self.assertTrue(all(n in log and n<=c['id'] for n in c['events']))
                    self.assertNotRegex(c['text'],r'None|  |\[object|\{')

    def test_ballot(self):
        votes=dict(round=ROUND,version=self.key['version'],pairs=[
            dict(key=k['key'],vote=k['experiment'],rightSeen=True) for k in self.key['pairs']])
        result,hist=tally(votes)
        self.assertEqual(result['новый'],len(self.deck))
        self.assertEqual(sum(bool(s.get('familiar')) for s in hist),len(self.deck))
        self.assertRaises(ValueError,tally,dict(votes,round='23.3-variety'))

