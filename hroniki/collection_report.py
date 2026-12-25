"""Сборник из уже сохранённых срезов. Не вызывает генератор и не меняет тексты."""
import json
from collections import Counter
from cycles import DEST,SEEDS


def collect():
    whole=[]
    rows=[]
    stages=[]
    for stage in (1,2,3):
        part=[]
        totals=Counter()
        for seed in SEEDS:
            path=DEST/f'round-{stage}'/str(seed)
            original=path.with_suffix('.txt').read_text(encoding='utf8')
            data=json.loads(path.with_suffix('.json').read_text(encoding='utf8'))
            info=data['info']
            books=data['books']
            assert len(books)==10 and (info['stage'],info['seed'])==(stage,seed)
            assert [b['vow'] for b in books]==[int(s.split()[0]) for s in
                path.with_name(str(seed)+'-all.tsv').read_text(encoding='utf8').splitlines()[1:11]]
            for b in books:
                assert all(line in original for _,line in b['cards'])
            counts=Counter({k:sum(b[k] for b in books) for k in
                            ('bloodless','peaceful','text_no_kill','text_no_battle')})
            assert all(info[k]==v for k,v in counts.items())
            totals.update(counts)
            rows.append(dict(stage=stage,seed=seed,**counts,sha256=info['sha256'],
                             dreams=Counter(b['dream'] for b in books),
                             length=Counter(len(b['cards']) for b in books)))
            part.append(original)
        volume='\n'.join(part)
        (DEST/f'round-{stage}'/'20.txt').write_text(volume,encoding='utf8')
        whole.append(volume)
        stages.append(totals)
    (DEST/'60.txt').write_text('\n'.join(whole),encoding='utf8')
    (DEST/'counts.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    for i,c in enumerate(stages,1):
        print(i,c)


if __name__=='__main__':
    collect()
