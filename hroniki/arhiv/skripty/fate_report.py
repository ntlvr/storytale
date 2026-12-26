"""Сводка срезов и автономная читалка. Мир не запускается повторно."""
import json
from collections import Counter
from pathlib import Path
from cycles import FATES,SEEDS
from russian import form
from person_history import FOCUS,load_archive

TITLES={4:'Отношения и обещания',5:'Цена решений',6:'Экспедиции',7:'Переплетённые судьбы',
        8:'Сделки и чудеса',9:'Странности и законы',10:'Век героев',11:'Магия и ремёсла',12:'Память после смерти',13:'Цена чудес'}


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def published(seed,b):
    return [f'Зерно {seed} · Хроника {b["number"]} · Герой ID {b["hero"]}',
            *(f'{j}. {t}' for j,(_,t) in enumerate(b['cards'],1)),'']


def landmark_examples(root,seed,stories,info,examples):
    """Только показанные на карточках события, включая итог у цели."""
    world=load_archive(root/f'{seed}-life.js')
    assert world['sha256']==info['sha256']
    full=[]
    for b in stories:
        full.extend(published(seed,b))
        for n,line in b['cards']:
            e=world['log'][n][1]
            if e['kind']=='reckoning':
                cause=next((int(i) for i,why in e['refs'].items() if why=='result'),None)
                if cause:
                    e=world['log'][cause][1]
            if e['kind'] in FOCUS:
                examples.setdefault(e['kind'],(seed,b))
    (root/f'{seed}-full.txt').write_text('\n'.join(full),encoding='utf8')


def collect():
    complete=[]
    totals=[]
    catalogue=[]
    simulations={}
    for stage,title in TITLES.items():
        root=FATES/f'round-{stage}'
        volume=[]
        examples={}
        past=[]
        disputes=[]
        wonders=[]
        quests=['Первые десять героических целей каждого мира в порядке появления. Исход любой.','']
        for seed in SEEDS:
            prefix=root/str(seed)
            sample=read(prefix.with_suffix('.json'))
            info=sample['info']
            stories=read(root/f'{seed}-stories.json')['stories']
            if stage>=10:
                for b in [s for s in stories if s['dream']=='epic'][:10]:
                    quests.extend(published(seed,b))
            if stage>=9:
                landmark_examples(root,seed,stories,info,examples)
            snapshot=FATES.parent/'chronicles_short'/root.name/f'{seed}-stories.json'
            if snapshot.exists():
                short=read(snapshot)
                if short['info']['sha256']==info['sha256']:
                    old={s['vow']:s for s in short['stories']}
                    for story in stories:
                        prev=old.get(story['vow'])
                        if prev:
                            story['short']={k:prev[k] for k in ('cards','dates')}
            text=prefix.with_suffix('.txt').read_text(encoding='utf8')
            vows=[int(line.split()[0]) for line in
                  (root/f'{seed}-all.tsv').read_text(encoding='utf8').splitlines()[1:]]
            assert [s['vow'] for s in stories]==vows==sorted(vows)
            assert [s['cards'] for s in stories[:10]]==[s['cards'] for s in sample['books']]
            assert all(t in text for s in sample['books'] for n,t in s['cards'])
            if stage==6:
                simulations[seed]=info['sha256'],vows
            if stage==7:
                assert simulations[seed]==(info['sha256'],vows)
            for row in stories:
                assert len(row['names'])<=4 and len(row['cards'])>=3
                assert all(n in row['proof'] and len(t.split())<=15 for n,t in row['cards'])
                assert 'мечтал' in row['cards'][0][1] and row['vow']==row['cards'][0][0]
            volume.append(text)
            extra=[]
            if stage>=12:
                attached=read(root/f'{seed}-memory.json')
                assert info['sha256']==attached['sha256']
                extra=attached['stories']
                for row in extra:
                    assert len(row['names'])<=4
                    assert row['dates']==sorted(row['dates'])
                    assert len(row['dates'])==len(row['cards'])
                    assert all(len(t.split())<=15 for _,t in row['cards'])
                    entry=published(seed,row)
                    past.extend(entry)
                    if 'Родня просит погребения' in row['tags']:
                        disputes.extend(entry)
            magic=[]
            if stage>=13:
                attached=read(root/f'{seed}-wonders.json')
                assert info['sha256']==attached['sha256']
                magic=attached['stories']
                for row in magic:
                    assert len(row['names'])<=4 and len(row['cards'])>=3
                    assert row['dates']==sorted(row['dates'])
                    assert len(row['dates'])==len(row['cards'])
                    assert all(len(t.split())<=15 for _,t in row['cards'])
                    wonders.extend(published(seed,row))
            names={i:name for row in stories+extra+magic for i,name in row['names'].items()}
            forms={i:list(dict.fromkeys(form(name,c) for c in 'ngdai')) for i,name in names.items()}
            for row in stories+extra+magic:
                row['cast']=list(row['names'])
            catalogue.append(dict(stage=stage,title=title,seed=seed,sha256=info['sha256'],forms=forms,memories=extra,wonders=magic,stories=[
                {k:v for k,v in row.items() if k not in ('names','proof','related')} for row in stories]))
            totals.append({k:info[k] for k in ('stage','seed','arcs','pairs','woven','bloodless','peaceful',
                                                 'sha256','motifs','goals','lengths')})
            print(stage,seed,info['arcs'],info['pairs'],info['woven'],info['bloodless'],info['peaceful'])
        (root/'20.txt').write_text('\n'.join(volume),encoding='utf8')
        if stage>=13:
            (root/'wonders.txt').write_text('\n'.join(wonders),encoding='utf8')
        if stage>=12:
            (root/'memory.txt').write_text('\n'.join(past),encoding='utf8')
            (root/'burial.txt').write_text('\n'.join(disputes),encoding='utf8')
        if stage>=10:
            (root/'epic-first.txt').write_text('\n'.join(quests),encoding='utf8')
        if stage>=9:
            lines=[{9:'Девятый',10:'Десятый',11:'Одиннадцатый',12:'Двенадцатый',13:'Тринадцатый'}[stage]+' круг · Первые появления событий в карточках',
                   'Сначала зерно 1, затем 314159. Внутри мира порядок по номеру цели.',
                   'Если несколько событий впервые появились вместе, хроника напечатана один раз.','']
            distinct={}
            for code,label in FOCUS.items():
                if code in examples:
                    seed,b=examples[code]
                    key=seed,b['number']
                    distinct.setdefault(key,([],b))[0].append(label)
            for (seed,no),(labels,b) in sorted(distinct.items()):
                lines.append(' / '.join(labels))
                lines.extend(published(seed,b))
            (root/'examples.txt').write_text('\n'.join(lines),encoding='utf8')
        complete.extend(volume)
    (FATES/'80.txt').write_text('\n'.join(complete[:8]),encoding='utf8')
    (FATES/'100.txt').write_text('\n'.join(complete[:10]),encoding='utf8')
    (FATES/'120.txt').write_text('\n'.join(complete[:12]),encoding='utf8')
    (FATES/'140.txt').write_text('\n'.join(complete[:14]),encoding='utf8')
    (FATES/'160.txt').write_text('\n'.join(complete[:16]),encoding='utf8')
    (FATES/'180.txt').write_text('\n'.join(complete[:18]),encoding='utf8')
    (FATES/'200.txt').write_text('\n'.join(complete),encoding='utf8')
    (FATES/'counts.json').write_text(json.dumps(totals,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    template=Path(__file__).with_name('reader.html').read_text(encoding='utf8')
    template=template.replace('/*PERSON_READER*/',Path(__file__).with_name('person_reader.js').read_text(encoding='utf8'))
    payload=json.dumps(catalogue,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    (FATES/'index.html').write_text(template.replace('/*LIBRARY*/[]',payload),encoding='utf8')


if __name__=='__main__':
    collect()
