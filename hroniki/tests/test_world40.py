"""Two equal situations. Only the tested action is disabled in the first."""
from unittest import TestCase
from packs.fantasy.base.courage import world
from packs.fantasy.things.properties import P, WANTS, AURA, FLESH, ENDOW, PRICE, NATIVE, DRAW, OTHER
from engine.runtime import SEASON

SEED=270405

def setup():
    w=world(SEED,1)
    x=w.add(0,30,False)
    y=w.add(0,28,True)
    x.receive(170)
    y.receive(150)
    x.odd=y.odd='home'
    n=w.record('held',x.id,why='sample')
    return w,x,y,n


def probe(k,enabled):
    w,x,y,n=setup()
    if not enabled:
        w.without40.add(k)
    loc=x.home
    site=w.s[loc]
    site.crop=16
    w.stores[loc]=12
    y.friends[x.id]=n
    y.enemies[x.id]=n
    y.debts[x.id]=(10,n)
    if k in ('force','sharp'):
        w.status40[y.id,'sticky']=SEASON,n
    if k in ('noise','warm'):
        w.affected40.add(y.id)
        w.status40[y.id,'sleep']=SEASON,n
    if k=='nourish':
        y.food=n
    if k=='heal':
        y.hurt=n
    if k=='truth':
        w.forgotten[y.id,x.id]=n
        w.meetings[y.id,x.id]=0
        w.excluded.add((y.id,x.id))
    if k in DRAW:
        # The same neighbours and weather on both sides of the comparison.
        site.links=[1]
        b=w.add(1,30,False,beast='ghoul')
        w.beasts.append(b.id)
        w.dangers[b.id]=None
        b.receive(190)
        if k!='blood':
            b=w.add(1,33,False)
            b.traits=[5,5,9,9]
            b.values['wealth']=99
            b.receive(200)
        w.s[1].people={b.id:1} if not b.beast else {}
        w.beasts=[i for i in w.beasts if w.p[i].home not in (0,1) or i==b.id]
    w.expose(x,y,k,n)
    if k in DRAW:
        return (int(b.id in w.trips),int(b.blocked>0))
    if k in ('mirror','ward'):
        w.expose(x,y,'poison',n)
        return (int(bool(x.hurt)),int(bool(y.hurt)))
    if k=='cold':
        return site.crop, int(loc in w.chilled), w.days(0,1,'foot',0)
    if k=='rot':
        return w.stores[loc]
    if k=='sticky':
        return int(w.depart(y,1,'visit'))
    if k=='flight':
        return w.itinerary(y,0,1,w.mode(y,'visit'))[0]
    if k in ('force','sharp'):
        return int(w.depart(y,1,'visit'))
    if k in ('noise','warm','sleep'):
        return int(bool(w.ban(y.id,'attack'))),int(w.depart(y,1,'visit'))
    if k=='veil':
        w.murder_news(x,y,n)
        return int(n in w.unseen)
    if k=='fear':
        return int(bool(w.ban(y.id,'attack')))
    if k=='nourish':
        return int(bool(y.food))
    if k in ('heal','poison'):
        return int(bool(y.hurt))
    if k=='truth':
        return int((y.id,x.id) in w.forgotten),int(bool(w.ban(y.id,'lie')))
    if k=='forget':
        return int(x.id in y.friends),int(x.id in y.enemies),int((y.id,x.id) in w.forgotten)
    if k=='light':
        return int(w.lit(loc))
    raise ValueError(k)


class Effects(TestCase):
    def test_coverage(self):
        self.assertTrue(all(len(v)>=3 for v in WANTS.values()))
        for key,row in P.items():
            self.assertGreaterEqual(len(row.wants),2)
            self.assertTrue(row.stops and all(s in P for s in row.stops))
            self.assertGreaterEqual(sum(key in props for d in (NATIVE,AURA,ENDOW,PRICE,FLESH,OTHER)
                                        for props in d.values()),3,key)

    def test_flight_and_storm(self):
        w,x,y,n=setup()
        w.day=3*SEASON
        w.expose(x,y,'flight',n)
        self.assertEqual(w.mode(y,'visit'),'flight')
        w.frozen[y.home]=w.day+SEASON
        self.assertNotEqual(w.mode(y,'visit'),'flight')

    def test_an_unrequested_freeze(self):
        w,x,y,n=setup()
        w.s[0].crop=17
        t=w.register(x,n,'portion','grain',('cold',))
        w.contact40(t,n)
        self.assertLess(w.s[0].crop,17)
        self.assertIn(0,w.chilled)
        w.expose(x,x,'warm',n)
        self.assertNotIn(0,w.frozen)

    def test_one_owner(self):
        w,x,y,n=setup()
        t=w.register(x,n,'portion','wing',('flight',))
        w.contact40(t,n)
        total=x.money+y.money
        move=w.change40(t,x,y,'sell',n,12)
        self.assertTrue(move)
        w.contact40(t,move)
        self.assertNotEqual(w.mode(x,'visit'),'flight')
        self.assertEqual(w.mode(y,'visit'),'flight')
        self.assertEqual(x.money+y.money,total)
        self.assertFalse(w.change40(t,x,y,'give',n))
        w.consume(y,t,'eat',move)
        self.assertFalse(w.usable(t))
        self.assertFalse(w.consume(y,t,'eat',move))

    def test_voice(self):
        w,x,y,n=setup()
        payment=w.record('maim',y.id,why='pact_due',loss='voice',trouble='voice',origin_type='pact')
        w.scars[y.id]={'voice':payment}
        voice=w.fees[payment]
        self.assertFalse(w.change40(voice,w.devil,x,'steal',n))
        visit=w.record('offer_price',w.devil.id,x.id,why='voice',price_name='голос',person=0,due=1)
        steal=w.change40(voice,w.devil,x,'steal',visit)
        self.assertTrue(steal)
        w.return40(x,voice,steal)
        self.assertNotIn('voice',w.scars[y.id])
        self.assertFalse(w.usable(voice))

    def test_memory_blocks_an_existing_promise(self):
        w,x,y,n=setup()
        x.traits=x.traits[:2]+(2,)+x.traits[3:]
        m=w.promise(x,y,'gift',10,10,n)
        w.expose(y,x,'forget',n)
        w.resolve_word(m)
        self.assertEqual(w.log[w.promises[m].outcome].kind,'broken_word')
        self.assertIn((x.id,y.id),w.forgotten)
        w.expose(y,x,'truth',n)
        self.assertNotIn((x.id,y.id),w.forgotten)
        m=w.promise(x,y,'gift',10,10,n)
        w.resolve_word(m)
        self.assertEqual(w.log[w.promises[m].outcome].kind,'kept_word')

    def test_real_need_and_local_information(self):
        w,x,y,n=setup()
        y.values['family']=98
        y.values['wealth']=10
        y.friends[x.id]=n
        x.blocked=0
        t=w.register(y,n,'portion','food',('heal',))
        x.hurt=n
        w.want40(x,'fear',y.id,n)
        for u in w.things40.values():       # другие вещи мира в эту историю не вмешиваются
            u.hidden=u is not t
        w.knows[x.id].clear()
        w.resolve40(x.id)
        self.assertEqual(t.owner,y.id)
        w.knows[x.id][n]=n
        w.resolve40(x.id)
        self.assertEqual(t.owner,x.id)
        self.assertFalse(x.hurt)
        self.assertTrue(t.spent)

    def test_known_danger_only_once(self):
        w,x,y,n=setup()
        z=w.add(0,30,False,beast='troll')
        x.blocked=0
        t=w.register(x,n,'portion','sample',('sleep',))
        self.assertTrue(w.resist(x,z,n))
        self.assertGreater(t.ready,w.day)
        w.day=SEASON
        w.t=1
        self.assertFalse(w.resist(x,z,n))

    def test_hidden_murder_has_no_identified_witness(self):
        w,x,y,n=setup()
        w.expose(x,x,'veil',n)
        m=w.record('deed_belief',x.id,y.id,why='test')
        w.murder_news(y,x,m)
        self.assertFalse(w.saw_deed(y,w.log[m],x.id))
        self.assertNotIn(m,w.clues)

    def test_same_cold_from_two_carriers(self):
        results=[]
        for kind in ('portion','grain'):
            w,x,y,n=setup()
            w.s[0].crop=27
            t=w.register(x,n,kind,'cold',('cold',))
            w.contact40(t,n)
            results.append((w.s[0].crop,w.frozen[0],w.days(0,1,'foot',w.day)))
        self.assertEqual(results[0],results[1])

    def test_inheritance_acts_on_the_heir(self):
        w,x,y,n=setup()
        x.spouse,y.spouse=y.id,x.id
        w.s[0].crop=18
        t=w.register(x,n,'grain','grain',('cold',))
        w.die(x,w.record('death',x.id,why='age'))
        self.assertEqual(y.id,t.owner)
        self.assertEqual('inherit',w.log[t.last].why)
        w.flush()
        self.assertLess(w.s[0].crop,18)
        self.assertTrue(w.active40(y.id,'cold'))
        self.assertNotIn(n,w.held[x.id])

    def test_debt_on_the_road(self):
        w,x,y,n=setup()
        x.debts[y.id]=(13,n)
        w.expose(y,x,'forget',n)
        self.assertEqual(w.obstacle(x,y,None,'settle',y.id),'changed')
        self.assertEqual(x.debts[y.id],(13,n))

    def test_reflecting_a_real_attack_spends_the_mirror(self):
        w,x,y,n=setup()
        t=w.register(x,n,'portion','polished',('mirror',))
        w.contact40(t,n)
        self.assertTrue(w.active40(x.id,'mirror'))
        w.expose(y,x,'poison',n)
        self.assertTrue(y.hurt)
        self.assertFalse(x.hurt)
        w.expose(y,x,'poison',n)
        self.assertTrue(x.hurt)

    def test_a_hidden_cold_object_still_freezes_the_crop(self):
        w,x,y,n=setup()
        w.s[0].crop=21
        t=w.register(x,n,'grain','grain',('cold',))
        self.assertTrue(w.consume(x,t,'hide',n))
        w.flush()
        self.assertLess(w.s[0].crop,21)
        self.assertNotIn(n,w.knows[y.id])

    def test_division(self):
        w,x,y,n=setup()
        t=w.register(x,n,'grain','grain',('cold',))
        w.consume(x,t,'split',n)
        self.assertEqual(len(w.held[x.id]),2)
        self.assertFalse(w.consume(x,t,'split',n))
        self.assertFalse(any(w.consume(x,u,'split',n) for u in w.held[x.id].values()))


def contrast(prop):
    def check(self):
        self.assertNotEqual(probe(prop,False),probe(prop,True))
    return check


for property_name in P:
    setattr(Effects,'test_effect_'+property_name,contrast(property_name))
