"""Census and provisional reading for stages 23.1 and 23.2."""
from pathlib import Path
import json, sys, gc
from time import perf_counter
from concurrent.futures import ProcessPoolExecutor
from statistics import median,mean
from collections import Counter
from run import digest
from packs.fantasy.courage21 import world

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'checks23'
BASE=range(19012,19044)
OTHER=range(23601,23617)
NEW=range(23701,23706)
VERIFY=range(23801,23833)

def save(file,obj):
    file.write_text(obj if isinstance(obj,str) else json.dumps(obj,ensure_ascii=False,indent=1),encoding='utf8')

def execute(args):
    stage,seed=args
    gc.collect()
    start=perf_counter()
    w=world(seed,stage=stage)
    if stage==22 and sys.argv[1:2]==['time']:
        decide=w.decide
        w.decision_seconds=0
        def timed(x):
            t=perf_counter()
            try:
                return decide(x)
            finally:
                w.decision_seconds+=perf_counter()-t
        w.decide=timed
    w.run()
    elapsed=perf_counter()-start
    result=dict(stage=stage,seed=seed,seconds=round(elapsed,4),checksum=digest(w),fights=w.hits['attack'],kills=w.hits['kill'])
    if stage==22 and hasattr(w,'decision_seconds'):
        result['decisions']=round(w.decision_seconds,4)
    if stage in (19,21,22) and seed in BASE:
        control=json.loads((ROOT/f'checks{20 if stage==19 else stage}/stats.json').read_bytes())['worlds']
        assert result['checksum']==next(r['checksum'] for r in control if r['seed']==seed),result
    if stage==23:
        from packs.fantasy.audit23 import measure
        result.update(measure(w))
        if seed in NEW:
            from packs.fantasy.preview23 import preview
            result['reading']=preview(w)
    return result

def generate(pairs,workers,out):
    out.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(workers) as pool:
        from concurrent.futures import as_completed
        tasks={pool.submit(execute,p):p for p in pairs}
        errors=[]
        for f in as_completed(tasks):
            s,i=tasks[f]
            try:
                r=f.result()
                save(out/f'{s}-{i}.json',r)
                print(s,i,r['seconds'],r.get('short',''),flush=True)
            except Exception as err:
                import traceback
                errors.append((s,i))
                print(s,i,traceback.format_exc(),flush=True)
        if errors:
            raise RuntimeError(errors)

if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    action=sys.argv[1]
    folder=OUT/'worlds'
    if action=='controls':
        generate([(s,i) for s in (19,21,22) for i in BASE],6,folder)
    elif action=='run':
        start,end,workers=map(int,sys.argv[2:5])
        generate([(23,i) for i in range(start,end+1)],workers,folder)
    elif action=='panel':
        generate([(23,i) for group in (NEW,BASE,OTHER,VERIFY) for i in group],6,folder)
    elif action=='time':
        results=[]
        for i in list(BASE)[:4]:
            for s in (22,23):
                r=execute((s,i))
                assert json.loads((folder/f'{s}-{i}.json').read_bytes())['checksum']==r['checksum']
                results.append({k:r[k] for k in ('stage','seed','seconds','shadow_seconds','decisions') if k in r})
                print(results[-1],flush=True)
        save(OUT/'timings.json',results)
    elif action=='report':
        from packs.fantasy.preview23 import publish
        publish(OUT,BASE,OTHER,NEW)

