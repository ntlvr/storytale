import unittest
from tests.bench import world

from packs.fantasy.chapters import world_type
from packs.fantasy.telling.guild_reader import TradeReader
from packs.fantasy.telling.biography import Book
from reports.roads import inspect_roads
from packs.fantasy.deeds.ruins import audit_adventures


class Excavations(unittest.TestCase):
    def setUp(self):
        self.w=world(31,3)

    def site(self,kind):
        # Какие руины достались миру, решает зерно, поэтому нужный вид назначаем сами.
        found=[s for s in self.w.ruins.values() if s.kind==kind]
        site=found[0] if found else next(s for s in self.w.ruins.values() if not s.opened)
        site.kind=kind
        return site

    def explorer(self,site,rescue=0):
        w=self.w
        x=w.add(site.place,28,False)
        x.ambition=2
        x.simple=False
        x.values['adventure']=100
        x.receive(1000)
        w.find_map(x,site,rescue)
        return x,w.current[x.id]

    def test_single_hoard_and_succession(self):
        w=self.w
        site=self.site('развалины')
        item=w.antiques[site.place]
        x,a=self.explorer(site)
        rival,r=self.explorer(site)
        child=w.add(x.home,8,True,parents=(x.id,))
        old=x.money
        gold=site.treasure
        w._take_vault(a,site,[x],a.cause)
        self.assertEqual(x.money,old+gold)
        self.assertEqual(item.owner,x.id)
        self.assertEqual(site.treasure,0)
        r.plan='descend'
        w.pursue(r)
        self.assertEqual(r.status,'emptied')
        self.assertEqual(w.hits['vault_open'],1)
        death=w.record('natural',x.id,why='age',dead=x.id)
        w.die(x,death)
        self.assertEqual(item.owner,child.id)
        self.assertIn(death,w.log[item.last].refs)
        audit_adventures(w)

    def test_key_and_gate(self):
        w=self.w
        site=self.site('подземелье')
        x,a=self.explorer(site)
        wallet=x.money
        self.assertTrue(w._unlock(a,site,[x]))
        key=next(e for e in w.log[1:] if e.kind=='make_key')
        self.assertEqual(wallet-x.money,key.delta['cost'])
        self.assertIn(key.id,w.log[site.lock].refs)
        self.assertTrue(w._unlock(a,site,[x]))
        self.assertEqual(w.hits['make_key'],1)

    def test_knowledge_opens_temple(self):
        w=self.w
        site=self.site('храм')
        x,a=self.explorer(site)
        x.skills[1]=0
        x.values['knowledge']=0
        x.career.trade='food'
        self.assertFalse(w._unlock(a,site,[x]))
        self.assertFalse(site.lock)
        sage=w.add(x.home,65,True)
        sage.career.trade='letters'
        sage.career.rank=100
        self.assertTrue(w._unlock(a,site,[x,sage]))
        e=next(e for e in w.log[1:] if e.kind=='read_runes' and e.delta['solved'])
        self.assertEqual(e.b,sage.id)
        self.assertTrue(e.delta['answer'])
        self.assertIn(e.id,w.log[site.lock].refs)

    def test_lost_party_and_shared_rescue(self):
        w=self.w
        site=self.site('развалины')
        x,a=self.explorer(site)
        other=w.add(x.home,25,False)
        n=w.step_of(a,'descent',ruin=site.place,many=[x.id,other.id],cost=10)
        w._bury(a,site,[x,other],n)
        buried=site.buried
        for i in (x.id,other.id):
            self.assertFalse(w.present(i))
            self.assertNotIn(i,w.targets(site.place))
        w.advance(60)
        z,b=self.explorer(site,buried)
        self.assertIn(buried,w.log[b.cause].refs)
        for _ in range(6):
            w._dig(b,site,[z],buried)
            if b.end:
                break
        self.assertEqual((a.status,b.status),('missing','done'))
        self.assertEqual(w.hits['pulled_out'],1)
        rescue=next(e for e in w.log[1:] if e.kind=='pulled_out')
        self.assertIn(rescue.id,w.log[a.end].refs)
        self.assertIn(rescue.id,w.log[b.end].refs)
        self.assertEqual(rescue.affected,[x.id,other.id])
        w.advance(500)
        self.assertFalse(w.below)
        self.assertTrue(w.present(x.id) and w.present(other.id))
        self.assertEqual(w.hits['pulled_out'],1)
        for arc in (a,b):
            w.follow(arc)
            book=Book(TradeReader(w),arc).render()
            self.assertEqual(book.proof.id,rescue.id)
            self.assertGreaterEqual(len(book.cards),3)
        audit_adventures(w)
        inspect_roads(w)

    def test_guardian_uses_bestiary(self):
        w=self.w
        site=next(s for s in w.ruins.values() if s.place not in w.lairs)
        x,a=self.explorer(site)
        w.ready['spider']=0
        w._warden(a,site,a.cause)
        self.assertIn(site.guardian,w.dangers)
        self.assertEqual(w.p[site.guardian].home,site.place)
        self.assertIn(a.cause,w.log[w.dangers[site.guardian].last].refs)
        w._warden(a,site,a.cause)
        self.assertEqual(w.hits['guardian_wakes'],1)
        audit_adventures(w)
