"""Проверки механики и каждой опубликованной полки. Запускаются и из run.py.
Тесты проверяют логику мира и рёбра доказательств. Они не оценивают прозу.
"""
from engine.model import chance
from packs.fantasy.base.entities import Person
from sieve import via
from packs.fantasy.base.world import World
from packs.fantasy.data import dictionary as fantasy


def mechanics():
    assert chance(1,100)==.002 and chance(100,1)==.95 and chance(1,2)==.2
    w=World(1,fantasy)
    assert len(w.p)==502 and len(w.s)==25 and len(w.g)==5
    x=w.p[1]
    before=x.level
    for _ in range(100):
        x.learn(1,'trial',True,True)
    assert x.level==before+1
    a,b=w.p[5],w.p[6]
    w.give('life',a,0)
    w.give('curse',a,0)
    m=w.record('attack',b.id,a.id,why='duel',route=1)
    w.kill_or_save(b,a,m,'duel')
    assert a.alive
    w.give('life',b,0)
    w.kill_or_save(b,a,m,'duel')
    assert not a.alive and 'curse' in b.goods
    assert 'life' in b.goods
    assert len(w.items)+len(w.beasts)==10
    # Краткость пути меняется, если общий для всех мест заслон пал.
    z=w.p[w.beasts[0]]
    z.home=4
    assert w.path(z,5)[0]>1
    w.s[4].wall=0
    assert w.path(z,5)[0]==1


def audit(w,result):
    out,one,two,counts,allc=result
    assert len(out)==20 and len({c.goal.owner for c in out})==20
    assert len(one)>=len(two)>=len(out)
    assert len(two)==len({id(c.goal) for c in allc})
    assert sum(counts.values())==len(allc)
    for i,e in enumerate(w.log[1:],1):
        assert i==e.id and e.loc in w.s and 0<=e.t<w.d.YEARS*4
        assert e.why and e.delta and all(0<j<i and w.log[j].t<=e.t for j in e.refs)
        if e.kind=='win':
            d=e.delta
            assert chance(d['left'],d['right'])==d['probability']
            assert (d['roll']<d['probability'])==(d['attacker']==e.a)
        if e.kind in ('attack','win','aid','turn','kill','marry','serve','borrow','release'):
            for j in (e.a,e.b):
                assert j and (not w.p[j].death or w.p[j].death>=i),(e,j)
            assert e.a!=e.b
        if e.kind=='kill':
            assert w.p[e.b].death==i
        if 'funds' in e.delta:
            assert sum(e.delta['funds'].values())==e.delta.get('paid',e.delta.get('spent',e.delta.get('price')))
            assert all((not n or n in e.refs) for n in e.delta['funds'])
    for x in w.p.values():
        assert x.money>=0 and x.money==sum(t[0] for t in x.purse)
        if not x.beast:
            assert x.alive==(x.id in w.s[x.home].people)
        if x.alive and x.prisoner:
            assert w.p[x.prisoner].alive and x.id in w.captives
    for item,owner in w.items.items():
        assert item in w.p[owner].goods and w.p[owner].alive
    for c in allc:
        assert len(c.path)>=2 and all(a in w.log[b].refs for a,b in zip(c.path,c.path[1:]))
        g=c.goal
        assert g.final>=g.level and g.start<=g.first<=g.end
        if g.lost:
            assert w.p[g.owner].death==g.end
        assert via(w,g.start,g.first,g.end)
    for c in out:
        assert len(c.cards) in (4,6,8)
        assert all(len(t.split())<=15 and 1<=t.count('.')<=2 for ns,t in c.cards)
        ids=[j for ns,_ in c.cards for j in ns]
        assert sorted(set(ids))==ids and c.goal.start in ids and c.goal.end in ids
        # Повторные действия пленника требуют освобождения либо побега.
        prisoners=set()
        for i in ids:
            e=w.log[i]
            if e.kind=='capture':
                prisoners.add(e.b)
            prisoners.discard(e.delta.get('free'))
            if e.kind=='attack' and e.why!='escape':
                assert e.a not in prisoners,(c,e)
    for left,right in zip(out,out[1:]):
        a,b=left.goal,right.goal
        assert a.key!=b.key and left.figure!=right.figure and w.p[a.owner].job!=w.p[b.owner].job
