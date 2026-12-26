"""У одного и того же поступка в двух селениях могут быть разные последствия."""
import unittest
from engine.runtime import SEASON
from packs.fantasy.base.courage import world
from packs.fantasy.people.reasons import link


class CustomsTests(unittest.TestCase):
    def setUp(self):
        self.w=w=world(3,1)
        self.a,self.b=[w.add(0,35,False) for _ in range(2)]
        self.beast=w.add(0,30,False,beast='troll')
        for x in (self.a,self.b):
            x.values['justice']=95
            x.traits=(7,9,0,4)
            x.receive(200)
        self.want=w.record('creature_wish',self.beast.id,why='meal',species='troll')

    def observe(self,practice='gift',need='meal'):
        w=self.w
        proof=w.record('safe_road',self.a.id,self.beast.id,why='troll')
        w.example(0,practice,need,proof)
        return proof

    def test_cannot_vote_twice_in_one_season(self):
        w=self.w
        n=self.observe()
        self.observe()
        self.assertFalse(w.local_rules)
        w.day+=SEASON
        m=self.observe()
        rule=w.log[w.local_rules[0,'gift','meal']]
        self.assertEqual(rule.refs,{n:'precedent',m:'example'})
        self.assertNotIn((1,'gift','meal'),w.local_rules)

    def test_bid_keeps_actual_value(self):
        w=self.w
        default=(55,self.b.id,'trick','bait',1)
        prior=(53,self.a.id,'gift','meal',3)
        self.assertEqual(w.local_bid(self.beast,self.want,[default,prior]),default)
        self.observe()
        w.day+=SEASON
        self.observe()
        self.assertEqual(w.local_bid(self.beast,self.want,[default,prior]),prior)
        self.assertEqual(w.log[-1].delta['score'],53)
        self.assertEqual(w.log[-1].delta['original'],55)
        self.assertEqual(w.log[-1].kind,'custom_choice')
        # Даже принятый обычай не устраняет большого разрыва в умениях.
        best=(98,self.b.id,'craft','meal',1)
        self.assertEqual(w.local_bid(self.beast,self.want,[best,prior]),best)

    def test_captives_miss_the_vote_and_cannot_pay(self):
        w=self.w
        self.b.prisoner=self.beast.id
        self.observe()
        w.day+=SEASON
        self.observe()
        rule=w.local_rules[0,'gift','meal']
        self.assertNotIn(self.b.id,w.bearers[rule])
        w.bearers[rule]={self.b.id:rule}
        offer=w.record('beast_offer',self.a.id,self.beast.id,why='gift',paid=3,trade='cook')
        n=w.record('accord',self.a.id,self.beast.id,why='gift',gift='meal',need='meal',trade='cook',
                   refs={offer:'offer',self.want:'threat'})
        self.assertFalse(w.hits['custom_share'])
        self.b.prisoner=0
        funds=self.a.money+self.b.money
        w.share_expense(w.log[n])
        self.assertEqual(self.a.money+self.b.money,funds)
        self.assertEqual(w.log[-1].delta['paid'],2)
        self.assertEqual(link(w.log[-1],'custom'),rule)

    def test_prejudice_is_not_a_ban(self):
        w=self.w
        self.observe('avoid','gift')
        w.day+=SEASON
        self.observe('avoid','gift')
        bad=(55,self.a.id,'gift','meal',3)
        other=(53,self.b.id,'craft','meal',1)
        self.assertEqual(w.local_bid(self.beast,self.want,[bad,other]),other)
        self.assertEqual(w.local_bid(self.beast,self.want,[bad]),bad)
