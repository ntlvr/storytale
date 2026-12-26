"""Проверка четырёх правок этапа 1. Старые миры можно пересчитать из отдельной копии."""
import argparse
import csv
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from wars_audit26 import audit as war_audit, observe

HERE=Path(__file__).resolve().parent


def counts(w,checksum,failures,*,strict=None):
    if strict is None:
        strict=hasattr(w,"spell_motive")
    from engine.runtime import YEAR
    from packs.fantasy.audit23 import replay
    from packs.fantasy.work26 import work_metrics
    from packs.fantasy.heroes import audit_heroes
    from packs.fantasy.harvest import audit_harvest
    from packs.fantasy.civic26 import civic_metrics
    from packs.fantasy.custody26 import custody_metrics
    from round26 import vocations
    replay(w)
    row=dict(seed=w.seed,stage=w.stage,duels=w.hits['win'],battles=w.hits['field_battle'],
             invasions=w.hits['invasion'],occupations=w.hits['occupation'],events=len(w.log)-1,
             named=w.rolls[-1]['named'],digest=checksum)
    war=war_audit(w,failures)
    row.update(wars=war['wars'],war_battles=war['with_battle'],empty=war['no_battle'])
    for key in ('no_battle_failed','fought_after_failure','attacker_first','defender_first',
                'lost_seat','lost_to_conquer','lost_to_annex','under_400','cannot_reach_140',
                'draw_under_140','only_seat','no_field','shared_ruler','other'):
        row[key]=war.get(key,0)
    if w.stage!=26:
        return row
    audit_heroes(w)
    audit_harvest(w)
    for data,fields in [
        (vocations(w),'dual wrong_raises first_without_school borrowed_rank no_dubbing no_necro_lesson paladin_no_oath changes changers'),
        (work_metrics(w),'arms_orders arms_without_need orders_unexplained paid_child outside_specialty'),
        (civic_metrics(w),'kin_weddings lost_plots captive_judges unproven_won plot_tax_wrong_land tax_wrong_land'),
        (custody_metrics(w),'wrong_holder sealed_raised remote_rise active_orphans')]:
        for k in fields.split():
            row[k]=data.get(k,0)
    returns=Counter()
    left_magic={}
    m=Counter(dict.fromkeys(('mage_returns mage_same_day mage_before_3y mage_after_local '
                             'mage_next_year mage_after_10y mage_local_exits paid_shares missed_despite_pay '
                             'mage_order mage_kin mage_friend mage_self unexplained_casts '
                             'paladin_raises paladin_same_day logged_breaks').split(),0))
    last_paid={}
    violations={}
    for e in w.log[1:]:
        d=e.delta
        if e.kind in ('magic_forge','magic_work','magic_shift','magic_rescue'):
            for v in d['team']:
                if v.get('paid',0)>0 and not w.p[v['owner']].beast:
                    m['paid_shares']+=1
                    last_paid[v['owner']]=e.id
        elif e.kind=='apprenticeship' and e.why=='local':
            prior,=(n for n,label in e.refs.items() if label=='earlier')
            m['missed_despite_pay']+=last_paid.get(e.a,0)>prior
        elif e.kind=='profession':
            if d['old']=='mage':
                left_magic[e.a]=e
            if e.why=='local' and d['old']=='mage':
                m['mage_local_exits']+=1
            if e.why!='return':
                continue
            if d['new']=='mage':
                prev,=(w.log[n] for n,label in e.refs.items() if label=='former')
                lapse=e.day-prev.day
                returns[e.a]+=1
                m['mage_returns']+=1
                m['mage_after_local']+=left_magic[e.a].why=='local'
                m['mage_same_day']+=lapse==0
                m['mage_before_3y']+=lapse<3*YEAR
                m['mage_next_year']+=3*YEAR<=lapse<4*YEAR
                m['mage_after_10y']+=lapse>=10*YEAR
                if 'motive' in d:
                    m['mage_'+d['motive']]+=1
                else:
                    m['unexplained_casts']+=1
            if d['old']=='paladin' and d['new']=='necromancer':
                prior,=(w.log[n] for n,label in e.refs.items() if label=='former')
                m['paladin_raises']+=1
                m['paladin_same_day']+=prior.day==e.day
                violations[e.id]=d['effective']
        elif e.kind=='oath_broken':
            refs={label:w.log[n] for n,label in e.refs.items()}
            act=refs['binding']
            assert refs['oath'].a==act.a==e.a and act.b==e.b
            assert refs['oath'].day<refs['need'].day<=act.day
            assert violations.pop(refs['consequence'].id)==act.id
            assert d['consequence']=='lost_paladin' and e.c and d['relation'] in ('kin','friend')
            m['logged_breaks']+=1
    if strict:
        assert not (violations or row['empty'] or m['mage_before_3y'] or m['unexplained_casts']
                    or m['missed_despite_pay'] or m['paladin_same_day'] or row['arms_without_need'])
        for cause,n in w.campaigns.items():
            war,battle=w.log[cause],w.log[n]
            assert (war.loc,war.day)==(battle.loc,battle.day) and min(battle.delta['counts'])>0
    return dict(row,**m,mages=len(returns),mages_3plus=sum(v>=3 for v in returns.values()),
                max_returns=max(returns.values(),default=0),unlogged=len(violations))


def simulate(task):
    # Resolve simulation packages before loading the current reporting code.
    engine,s,i,output,first=task
    sys.path.insert(0,str(engine))
    import engine as runtime
    import packs
    from packs.fantasy.courage21 import world
    sys.path.pop(0)
    assert Path(packs.__file__).resolve().parents[1]==engine and Path(runtime.__file__).resolve().parents[1]==engine
    from packs.fantasy.work26 import watch_work
    from packs.fantasy.custody26 import watch_custody
    from run import digest
    w,failures=observe(watch_work(watch_custody(world(i,100,s))))
    if i==first and s==26:
        from lives26 import biographies
        (output/'lives.md').write_text(biographies(w)+"\n",encoding='utf-8')
    return counts(w,digest(w),failures)


def write(rows,path):
    rows=sorted(rows,key=lambda r:(r['seed'],r['stage']))
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with Path(path).open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fields,lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--world-dir',type=Path,default=HERE)
    parser.add_argument('--out',type=Path,default=HERE/'recheck26b')
    parser.add_argument('--workers',type=int,default=5)
    args=parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    with (HERE/'checks26/worlds.csv').open(encoding='utf-8') as f:
        old=list(csv.DictReader(f))
    first=min(int(r['seed']) for r in old)
    tasks=[(args.world_dir.resolve(),int(r['stage']),int(r['seed']),args.out,first) for r in old]
    with ProcessPoolExecutor(args.workers,max_tasks_per_child=1) as pool:
        rows=list(pool.map(simulate,tasks))
    assert all(r['digest']==ref['digest'] for r,ref in zip(rows,old) if r['stage']==23)
    write(rows,args.out/'worlds.csv')
