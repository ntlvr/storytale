"""Таблицы и примеры из двух сохранённых выборок. Для примеров меняем
вид и исход, если это возможно. На мир и выбор жителей это не влияет."""
from collections import Counter,defaultdict
from pathlib import Path
from evidence import read,CONTROL,FRESH
from packs.fantasy.courage21 import world
from packs.fantasy.vocations26 import JOBS
from packs.fantasy.bestiary import SPECIES

ANIMAL={k:v['title'] for k,v in SPECIES.items()}
ANIMAL.update(dryad='дриада',spirit='джинн',ogre='огр',devil='дьявол',ember='феникс')
GOODS=dict(quiet='покой',meal='еда',music='музыка',company='компания',fame='слава',
           shelter='укрытие',nest='гнездо',track='ложный след',dummy='чучело',echo='эхо',
           rumour='слух',bait='приманка',strength='бой',decoy='отвлечение',snare='сеть',
           reflect='отражение взгляда',win='бой')
INCIDENT=dict(bite='укус',stone='окаменение',ambush='засада',sleep='сон в пути',
              toll='пошлина',freeze='мороз',web='паутина',tribute='дань',
              lost_path='блуждание',hide='скрытая дорога',detour='обход')
RESULT=dict(kill='противник погиб',thaw='растаял лёд',safe_road='путник прошёл без помех',
            pardon_captive='пленник на свободе',keep_peace='пропущена вылазка')
METHOD=dict(force='Сила',accord='Договор или дар',trick='Хитрость',craft='Ремесло')


def examples():
    d=world(1,1,29).d
    jobs={k:d.JOBS[j][0] for k,j in JOBS.items()}
    lines=['# Как это произошло','',
        'Для каждого способа приведены пять разных случаев. Сначала номер мира, затем номера событий '
        'по порядку. Выбраны разные виды, приёмы и последствия. У соглашений учтено только первое '
        'подтверждение. Пауза не означает, что зверь больше никогда не вернётся.','']
    for label,seeds in [('Контроль',CONTROL),('Новые миры',FRESH[29])]:
        lines+=[f'## {label}','']
        all_data={i:read(29,i)['details'] for i in seeds}
        wishes=Counter()
        got=defaultdict(Counter)
        helped=defaultdict(Counter)
        pool=defaultdict(list)
        late=defaultdict(list)
        for seed,data in all_data.items():
            for n,i,species,wish in data['wishes']:
                wishes[species,wish]+=1
            for n,i,species,source,wish,gift,*_ in data['contacts']:
                got[species,wish][gift]+=1
            for t in data['solved'].values():
                key=t['method']
                if key=='craft':
                    helped[t['trade']][t['species']]+=1
                pool[key].append((seed,t))
            for n,(kind,end,years,path) in data['old'].items():
                late[kind].append((seed,path,years,end))
        for key,title in METHOD.items():
            lines+=[f'### {title}','']
            cases=pool[key]
            used=set()
            worlds=set()
            for num in range(5):
                def variety(item):
                    seed,t=item
                    return 3*(seed not in worlds)+sum(weight for k,weight in [('species',5),('outcome',4),('gift',3),
                               ('trade',1),('incident',2)] if (k,t[k]) not in used)
                seed,t=max(cases,key=variety)
                worlds.add(seed)
                cases.remove((seed,t))
                used.update((k,v) for k,v in t.items() if k!='chain')
                ids=' → '.join(str(n) for n in t['chain'])
                animal=ANIMAL[t['species']]
                person=jobs.get(t['trade'],'участник')
                gift=GOODS.get(t['gift'],t['gift'])
                wish=('Желание — '+GOODS[t['need']]+'. ') if t['need'] else ''
                if key=='force':
                    gift='обычный бой'
                lines.append(f"{num+1}. **{seed}** · {ids}. {animal.capitalize()} №{t['monster']}, "
                    f"{INCIDENT.get(t['incident'],t['incident'])}. {wish}{person.capitalize()} №{t['person']}, "
                    f"{gift}. {RESULT[t['outcome']].capitalize()}.")
            lines.append('')
        lines+=['### Через двадцать лет и позже','']
        for key in sorted(late,key=lambda k:len(late[k]))[:5]:
            seed,path,years,end=late[key][0]
            desc=dict(profession='Человек передал освоенную профессию ученику',
                      graduation='Старое ремесло помогло договориться с существом',
                      land='Купленный участок перешёл наследнику',
                      plot_inherit='Унаследованный участок передан дальше').get(key,
                      'Прежнее событие изменило решение о помощи или пощаде')
            lines.append(f"- **{seed}** · {' → '.join(map(str,path))}. {desc}. Прошло полных лет — {years} ({key} → {end}).")
        lines+=['','### Кто помог ремеслом','','Профессия | Существа и число случаев','---|---']
        for name,group in sorted(helped.items()):
            lines.append(jobs[name]+' | '+', '.join(f'{ANIMAL[k]} — {v}' for k,v in group.most_common()))
        lines+=['','### Желания и принятые дары','','Вид | Желание | Всего | Получено','---|---|---:|---']
        for (species,need),num in sorted(wishes.items()):
            gifts=', '.join(f'{GOODS[k]} — {v}' for k,v in got[species,need].most_common())
            lines.append(f'{ANIMAL[species]} | {GOODS[need]} | {num} | {gifts or "—"}')
        lines.append('')
    Path('checks29/chains.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    examples()
