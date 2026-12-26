"""Запуск из любой папки. Обычная полка и материалы живут в одном журнале.
Ничего из out первой пробы не читаем и не перезаписываем."""
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from time import perf_counter
import json
import sys
from guilds import GuildWorld
from guild_reader import TradeReader
from sieve import search
from run import raw,digest,shelf
from checks import audit
from model import chance
from market_report import measures, report
from gear_report import outfitted, crowns, battles
from gear import SLOTS, QUALITY
import beast_report
from news_report import information, audit_post, dispatches, consequences
from road_report import inspect_roads, roads, rescues, summary, shipments

OUT=Path(__file__).resolve().parent/'craft_out'


def write(name,lines):
    (OUT/name).write_text('\n'.join(lines)+'\n',encoding='utf-8')


def encode(record):
    return json.dumps(record,ensure_ascii=False)


def inspect(w,r):
    """Маршрут каждого предмета проверяется от возникновения до расхода.
    На цене, покупке, результате боя и факте применения стоят разные ссылки."""
    if getattr(w,'stage',0)>=4:
        from chapters import extensions
        for check in extensions(w.stage)[2]:
            check(w)
    inspect_roads(w)
    audit_post(w)
    beast_report.audit_beasts(w)
    assert sum(p.beast=='hoard' for p in w.p.values())==1
    originals=set()
    ore=set()
    spent=set()
    for e in w.log[1:]:
        d=e.delta
        if e.kind in ('join','decline') and 'quote' in d:
            assert d['quote']==sum(d['terms'].values())
            assert d['blocked']==(d['fee']>d['available'])
            if e.kind=='join':
                assert not d['blocked']
                assert d['leader_before']-d['leader_after']==d['fee']==d['member_after']-d['member_before']
                if d['share']:
                    assert (d['volunteer'] and d['bond'] and d['fee']==0) or (not d['volunteer'] and d['fee']==d['quote']>0)
        if e.kind=='tax':
            assert sum(d['payments'].values())==d['after']-d['before']==d['total']
            assert e.a not in d['payments']
        if e.kind=='win':
            for hit in d['hits']:
                assert hit['net']==max(.25,hit['attack']*(1-hit['resist'])-hit['block'])
        if e.kind=='pursuit':
            assert d['rank']>=w.d.LICENSE[d['trade']]
            assert d['success']==(d['roll']<d['probability'])
        if e.kind=='drop' and d['material']=='horn':
            assert e.b not in originals and w.p[e.b].beast=='herd'
            assert w.p[e.b].death in e.refs
            death=w.log[w.p[e.b].death]
            assert death.kind=='kill' and death.a==e.a
            assert any(w.log[j].kind=='pursuit' and w.log[j].delta['success'] for j in death.refs)
            originals.add(e.b)
        if e.kind=='sale':
            assert d['ask']<=d['price']<=d['limit'] and e.a!=e.b
            assert d['before']+d['royal']-d['price']==d['after']>=0
            assert min(d['limit'],max(d['ask'],d['second']+1))==d['price']
            if d['costs']:
                assert d['material']=='blade' and sum(d['costs'].values())==d['ask']
                assert w.goods[d['lot']].source in e.refs
                material=w.goods[w.goods[d['lot']].parent]
                if w.log[material.last].kind=='sale':
                    assert w.log[material.last].delta['price']==d['costs']['raw']
            assert d['lot'] not in spent
            for j in e.refs:
                if w.log[j].kind=='outbid':
                    assert d['price']>=w.log[j].delta['price']
        if e.kind=='make':
            item=w.goods[d['lot']]
            trade,minimum,metal,allowed=w.d.RECIPES[e.why]
            maker=w.p[e.c or e.a]
            assert maker.career.trade==trade and d['rank']>=minimum
            if e.c:
                assert any(w.log[j].kind=='bind_body' and w.log[j].b==e.c and w.log[j].a==e.a
                           for j in e.refs)
                assert maker.death<e.id and maker.career.rank==d['rank']
            assert item.kind in allowed and item.last in e.refs and item.used==e.id
            assert item.owner==e.a and item.id not in spent
            spent.add(item.id)
            if metal:
                assert d['metal'] not in ore and w.log[d['metal']].kind=='smelt'
                assert e.loc in w.d.STATIONS[trade]
                assert any(w.log[j].kind=='practice' and w.log[j].delta['rank']==100 for j in e.refs)
                ore.add(d['metal'])
    for x in w.p.values():
        assert set(x.equipment)==set(SLOTS)
        weapon=x.equipment['weapon']
        assert (weapon.lot if weapon else 0)==w.armed.get(x.id,0)
        for item in x.equipment.values():
            if item:
                assert 0<=item.quality<len(QUALITY)
    assert len(originals)==w.counts['horn']
    for lot in w.goods.values():
        if lot.kind=='blade':
            assert not lot.used
            assert (lot.id in w.vault)==(lot.owner==0)
            assert lot.equipped==(w.armed.get(lot.owner)==lot.id)
            assert w.log[lot.source].delta['result']==lot.id
            assert w.log[lot.last].delta.get('lot')==lot.id
        if not lot.used and lot.owner:
            assert w.p[lot.owner].alive
    assert w.hits['cache']-w.hits['find']==len(w.vault)
    assert w.counts['made_blade']==sum(l.kind=='blade' for l in w.goods.values())
    for n,edge,user,side,p in w.duel_effects():
        e=w.log[n]
        assert edge in e.refs and side==e.a
        assert (e.delta['roll']<p)!=(e.delta['roll']<e.delta['probability'])
    for lot,cards in r.conflicts():
        assert len(cards) in (4,6,8)
        assert all(len(t.split())<=15 and 1<=t.count('.')<=2 for _,t in cards)


def units():
    w=GuildWorld(1)
    master=next(x for x in w.p.values() if not x.beast and x.career.trade=='forging' and x.born<=-60)
    rank=master.career.rank
    for _ in range(100):
        master.learn(0,'fight',True)
    assert master.career.rank==rank
    victim=next(x for x in w.p.values() if x.beast=='herd')
    assert w.hunt(master,victim,None) is None and victim.alive
    place=w.station(master)
    assert place is not None
    w.practice(master,place)
    assert master.career.rank>rank
    # Граница доступа к охоте для каждой специализации.
    for trade,minimum in w.d.LICENSE.items():
        master.career.trade=trade
        master.career.rank=minimum-1
        assert not w.eligible(master)
        master.career.rank=minimum
        assert w.eligible(master)
    master.career.trade='forging'
    master.career.rank=99
    horn=w.issue('horn',master,0)
    w.iron.append(1)
    assert w.use_for(master,horn) is None
    master.career.rank=100
    assert w.use_for(master,horn)[1]=='blade'
    w.iron.clear()
    assert w.use_for(master,horn) is None


def books(r):
    for i,(lot,cards) in enumerate(r.conflicts(),1):
        yield f'Хроника {i}. Предмет №{lot.id}'
        for j,(ns,t) in enumerate(cards,1):
            yield f'{j}. {t}'
        yield ''


def proof(w,r):
    for lot,ids in r.lineages():
        yield f'Материал №{lot.id} ({lot.kind}). Изготовление №{lot.used}'
        sources=set(ids)
        for n in ids:
            e=w.log[n]
            sources.update(j for j,k in e.refs.items() if k in ('practice','metal','dead','blow','veil','need','support'))
        for n in sorted(sources):
            e=w.log[n]
            text=r.event(n,0,set())
            yield f'  №{n} · год {1+e.t//4} · {text}  {e.refs}'
            if e.kind in ('make','practice','pursuit'):
                yield '    '+encode(e.delta)
            if e.kind=='win':
                for j in e.refs:
                    for battle,who,p in r.effects.get(j,[]):
                        if battle==n:
                            yield (f"    Шанс нападающего с текущим вооружением {e.delta['probability']:.4%}, "
                                   f"без меча участника №{who} {p:.4%}, жребий {e.delta['roll']:.4f}")
        yield ''


def stats(w,r,elapsed):
    people=[x for x in w.p.values() if not x.beast]
    horns=[w.log[a.used].why if a.used else 'held' for a in w.goods.values() if a.kind=='horn']
    return dict(seed=w.seed,seconds=round(elapsed,3),events=len(w.log)-1,
                people=len(people),races=Counter(p.career.folk for p in people),
                workers=Counter(p.career.trade for p in people if p.career.shifts),
                masters=Counter(p.career.trade for p in people if p.career.rank==100),
                horns=Counter(horns),all_production=dict(w.counts),cards=len(list(r.conflicts())),
                changes=len(set(n for n,*_ in w.duel_effects())),
                plague_saves=w.hits['cure'],keys=w.hits['unlock'],
                djinn_deals=sum(e.kind=='bargain' and e.delta['accepted'] for e in w.log[1:]),
                fairy_interventions=w.hits['veil'],
                herd=sum(x.alive and x.beast=='herd' for x in w.p.values()),sha256=digest(w))


def run_seed(seed):
    from chapters import world_type
    from cycles import save
    if hasattr(sys.stdout,'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    start=perf_counter()
    w=world_type(13)(seed).run()
    elapsed=perf_counter()-start
    r=TradeReader(w)
    normal=search(w,r)
    audit(w,normal)
    inspect(w,r)
    save(w,r,normal,OUT/"biographies")
    result=stats(w,r,elapsed)
    result['market']=measures(w)
    result['travel']=summary(w)
    result['information']=information(w)
    result['beasts']=beast_report.stats(w)
    write(f'adventures-{seed}.txt',beast_report.books(w,r))
    write(f'beasts-{seed}.tsv',beast_report.ledger(w,r))
    write(f'news-{seed}.txt',consequences(w,r))
    write(f'post-{seed}.tsv',dispatches(w,r))
    write(f'roads-{seed}.tsv',roads(w,r))
    write(f'shipments-{seed}.tsv',shipments(w,r))
    write(f'rescues-{seed}.txt',rescues(w,r))
    write(f'market-{seed}.txt',report(w,r,result['market']))
    write(f'equipment-{seed}.tsv',outfitted(w,r))
    write(f'crowns-{seed}.tsv',crowns(w,r))
    write(f'battles-{seed}.txt',battles(w,r))
    if seed!=1:
        write(f'conflicts-{seed}.txt',books(r))
    print(seed,result['events'],result['horns'],result['changes'])
    if seed==1:
        write('20.txt',shelf(normal[0]))
        write('conflicts.txt',books(r))
        write('lineages.txt',proof(w,r))
        write('journal.jsonl',raw(w))
        write('lots.jsonl',(encode(asdict(t)) for t in w.goods.values()))
        write('people.tsv',['ID\tИмя\tРемесло\tНарод\tМастерство\tНавык\tСмены\tСмерть']+[
            f'{i}\t{r.names[i]}\t{r.role(i,0)}\t{w.d.PEOPLES[x.career.folk][0]}\t{x.career.rank}\t'
            f'{w.d.LABELS[x.career.trade]}\t{x.career.shifts}\t{x.death}' for i,x in w.p.items() if not x.beast])
    return result


def main():
    import argparse
    from chapters import world_type
    from engine.batch import run_worlds
    parser=argparse.ArgumentParser()
    parser.add_argument('--jobs',type=int,default=3)
    args=parser.parse_args()
    if hasattr(sys.stdout,'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    OUT.mkdir(exist_ok=True)
    units()
    summaries=run_worlds(run_seed,(1,2,3),jobs=args.jobs)
    write('stats.json',[json.dumps(summaries,ensure_ascii=False,indent=2)])
    repeat=world_type(13)(1).run()
    assert digest(repeat)==summaries[0]['sha256']
    assert (OUT/'conflicts.txt').read_text(encoding='utf-8')=='\n'.join(books(TradeReader(repeat)))+'\n'
    print('Проверки прошли. Журнал и карточки споров при повторе совпали.')


if __name__=='__main__':
    main()
