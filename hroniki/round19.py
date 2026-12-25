"""Generate the first complete edition in chronological order on a declared seed."""
from collections import Counter
from balance19 import ROOT,measure
from packs.fantasy.troubles import world
from packs.fantasy.books19 import Editor,consecutive
from round17 import entry,publish,write
from run import digest

SEED=19001

def build(seed=SEED):
    w=world(seed).run()
    stats=measure(w)
    ed=Editor(w)
    rows=list(consecutive(ed))
    assert len(rows)==20,len(rows)
    assert max(Counter(r['trouble'] for r in rows).values())<=2
    books=[entry(ed,i,row) for i,row in enumerate(rows,1)]
    assert stats['checksum']==digest(w)
    assert stats['largest']<=.25
    return books,stats


if __name__=='__main__':
    books,stats=build()
    publish(ROOT,19,'Проклятия и увечья',books)
    write(ROOT/'edition.json',stats)

