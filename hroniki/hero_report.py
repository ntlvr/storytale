"""Сверка двух кругов по одним и тем же зернам без повторной симуляции."""
from collections import Counter
import json
from cycles import SEEDS,FATES
from person_history import load_archive


def measure(stage,seed):
    root=FATES/f'round-{stage}'
    data=load_archive(root/f'{seed}-life.js')
    records=data['log']
    books=json.loads((root/f'{seed}-stories.json').read_text(encoding='utf8'))
    assert data['sha256']==books['info']['sha256']
    goals=books['stories']
    out=Counter(goals=len(goals),peaceful=books['info']['peaceful'],bloodless=books['info']['bloodless'])
    out.update('goal_'+b['dream'] for b in goals)
    out.update('quest_'+b['feat'] for b in goals if b.get('feat'))
    grain=[b['hero'] for b in goals if b['dream']=='grain']
    out['repeat_grain']=len(grain)-len(set(grain))
    quests=[(b['hero'],b['feat']) for b in goals if b.get('feat')]
    out['repeat_quest']=len(quests)-len(set(quests))
    if stage>=10:
        assert not out['repeat_grain'] and not out['repeat_quest']
    hungry=set()
    for text,e in records[1:]:
        k,d=e['kind'],e['delta']
        out['event_'+k]+=1
        if k=='hunger':
            out['shortage']+=d['short']
            hungry.update(e['affected'])
        if k=='natural' and e['why']=='hunger':
            refs={records[int(n)][1]['kind'] for n in e['refs']}
            out['starved_'+('village' if 'hunger' in refs else 'buried' if 'buried' in refs else 'other')]+=1
        if k=='hero_promotion' and d['rank']==3:
            out['dragon_slayer']+=1
        if k=='hero_quirk':
            out['quirk_'+e['why']]+=1
        if k=='epic_win':
            out['won_'+d['feat']]+=1
    out['named_hungry']=len(hungry)
    return out


if __name__=='__main__':
    summary={}
    for stage in (9,10):
        rows={seed:measure(stage,seed) for seed in SEEDS}
        total=sum(rows.values(),Counter())
        rows['total']=total
        summary[stage]=rows
        print(stage,{k:total[k] for k in (
            'goals','goal_epic','goal_family','goal_grain','repeat_grain','repeat_quest','goal_master',
            'shortage','event_hunger','named_hungry','starved_village','starved_buried','starved_other',
            'event_winter_food','event_soup','event_family_loaf','event_epic_win','event_epic_fail',
            'event_dead_plough','event_sow_spell','event_legend_rescue','event_legend_stolen',
            'event_legend_reclaimed','event_legend_inspire','dragon_slayer','bloodless','peaceful')})
        print({k:v for k,v in total.items() if k.startswith(('quest_','won_','quirk_'))})
    (FATES/'round-10'/'comparison.json').write_text(
        json.dumps(summary,ensure_ascii=False,indent=2,sort_keys=False)+'\n',encoding='utf8')
