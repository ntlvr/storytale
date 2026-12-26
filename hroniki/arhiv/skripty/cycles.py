"""Воспроизводимый срез. Условия отбора отсутствуют даже при неудаче."""
from pathlib import Path
from collections import Counter
import argparse
import json
from functools import partial
from engine.batch import run_worlds
import re
from chapters import world_type,extensions
from dataclasses import asdict
from fates import FateIndex
from biography import Book
from guild_reader import TradeReader
from craft_run import inspect
from checks import audit
from run import digest,shelf
from sieve import search

DEST=Path(__file__).parent/'chronicles_market'
FATES=DEST.parent/'chronicles_fates'
SEEDS=(1,314159)


def save(w,r,old,root=None):
    root=root or (FATES if w.stage>=4 else DEST)/f'round-{w.stage}'
    root.mkdir(parents=True,exist_ok=True)
    def write(ext,content):
        (root/f'{w.seed}{ext}').write_text(content+'\n',encoding='utf8')
    assert len(w.arcs)>=10
    assert [a.vow for a in w.arcs]==[e.id for e in w.log[1:] if e.kind=='vow']
    for a in w.arcs:
        assert a.cause<a.vow<a.end<a.after and w.log[a.vow].refs[a.cause]=='cause'
        assert a.status and all(j<=a.after for j in a.history)
    books=[]
    rows=[]
    lines=[]
    index=FateIndex(r) if w.stage>=4 else None
    for no,a in enumerate(w.arcs if index else w.arcs[:10],1):
        b=index.read(a) if index else Book(r,a).render()
        assert len(b.named)<=4 and len(b.cards)>=3 and a.cause<a.vow
        ids={e.id for e in b.events}
        assert all(n in ids and 0<len(line.split())<=15 for n,line in b.cards),(w.seed,a.vow,b.cards)
        if index:
            assert [n for n,t in b.cards]==sorted(n for n,t in b.cards)
        assert b.cards[0][0]==a.vow and 'мечтал' in b.cards[0][1],(w.seed,a.vow,b.cards)
        kinds={e.kind for e in b.events}
        visible=' '.join(line for n,line in b.cards).lower()
        murder=bool(re.search(r'\b(?:убил[аи]?|убийц\w*)\b',visible))
        battle=bool(re.search(r'\b(?:бой|бою|боя|битве|схватке|ранил[аи]?|удар\w*|заслонил[аи]?)\b',visible))
        battle=battle or any(w.log[n].kind=='kill' and any(w.log[j].kind=='win' for j in w.log[n].refs)
                             for n,_ in b.cards) or b.proof.kind=='kill' and any(w.log[j].kind=='win' for j in b.proof.refs)
        row=dict(number=no,vow=a.vow,cause=a.cause,hero=a.owner,dream=a.key,
                          names=b.named,status=a.status,cards=b.cards,
                          text_no_kill=not murder,text_no_battle=not battle,
                          peaceful=not kinds.intersection({'win','attack','pursuit'}),
                          bloodless='kill' not in kinds,
                          year=b.vow.day//360+1)
        if index:
            row.update(tags=b.tags,feat=b.vow.delta.get('feat',''),cross=asdict(b.cross) if b.cross else None,
                       related=[asdict(x) for x in index.links.get(a.vow,[])],
                       dates=[w.log[n].day for n,_ in b.cards],
                       proof=[e.id for e in b.events])
            rows.append(row)
        if no>10:
            continue
        books.append(dict(**row,evidence=[vars(e) for e in b.events]))
        lines.append(f'Хроника {no}')
        lines.extend(f'{j}. {s}' for j,(_,s) in enumerate(b.cards,1))
        lines.append('')
    peaceful=sum(b['peaceful'] for b in books)
    bloodless=sum(b['bloodless'] for b in books)
    info=dict(seed=w.seed,stage=w.stage,sha256=digest(w),arcs=len(w.arcs),
              goals=Counter(a.key for a in w.arcs),types=Counter(x.ambition for x in w.p.values() if not x.beast),
              peaceful=peaceful,bloodless=bloodless,events=Counter(e.kind for e in w.log[1:]))
    info['lengths']=Counter(len(b['cards']) for b in (rows or books))
    info['text_no_kill']=sum(b['text_no_kill'] for b in books)
    info['text_no_battle']=sum(b['text_no_battle'] for b in books)
    if index:
        if root.parent==FATES:
            from person_history import archive,write_archive
            write_archive(root/f'{w.seed}-life.js',archive(w,r,info['sha256']))
        info.update(motifs=Counter(tag for b in rows for tag in b['tags']),
                    pairs=sum(len(b['related']) for b in rows),woven=sum(bool(b['cross']) for b in rows))
        write('-stories.json',json.dumps(dict(info=info,stories=rows),ensure_ascii=False))
        # Публикуем только использованные факты с исходными номерами.
        references={n for b in rows for n in b['proof']}
        if w.stage>=12:
            from past_cases import cases
            extra=cases(w,r)
            write('-memory.json',json.dumps(dict(sha256=info['sha256'],stories=extra),ensure_ascii=False))
            references.update(n for b in extra for n,_ in b['cards'])
        if w.stage>=13:
            from packs.fantasy.wonders import cases
            extra=cases(w,r)
            write('-wonders.json',json.dumps(dict(sha256=info['sha256'],stories=extra),ensure_ascii=False))
            references.update(n for b in extra for n,_ in b['cards'])
        references=sorted(references)
        write('-facts.jsonl','\n'.join(json.dumps(vars(w.log[n]),ensure_ascii=False) for n in references))
    write('.txt','\n'.join([f'Круг {w.stage} · Зерно {w.seed} · Первые 10 целей жизни','',*lines,
                    f'По цепочкам событий без убийств — {bloodless} из 10. Без боя — {peaceful} из 10.']))
    write('.json',json.dumps(dict(info=info,books=books),ensure_ascii=False,indent=2))
    write('-secondary.txt','\n'.join(shelf(old[0])))
    write('-all.tsv','\n'.join(['Клятва\tГерой\tПричина\tЦель\tИтог\tИсход\tСлед']+
          [f'{a.vow}\t{a.owner}\t{a.cause}\t{a.key}\t{a.end}\t{a.status}\t{a.after}' for a in w.arcs]))
    print(w.stage,w.seed,info['arcs'],info['goals'],bloodless,peaceful,info['sha256'])


def simulate(cls,seed):
    w=cls(seed).run()
    r=TradeReader(w)
    old=search(w,r)
    audit(w,old)
    inspect(w,r)
    save(w,r,old)


def run_seed(seed, *, stage):
    # Класс круга создаётся динамически и не передаётся между процессами.
    simulate(world_type(stage),seed)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('round',type=int,choices=range(1,14))
    cli.add_argument('--jobs',type=int,default=2)
    args=cli.parse_args()
    run_worlds(partial(run_seed,stage=args.round),SEEDS,jobs=args.jobs)
