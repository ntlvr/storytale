import json,re
inv=json.load(open('detective-inv.json')); pack=json.load(open('detective-pack.json')); dr=json.load(open('dr.json'))
rows=[]
def ok(s): return isinstance(s,str) and re.search('[а-яё]',s,re.I) and len(s.split())>=3
def add(g,grp,k,w,vals,p='A'):
    vals=[v for v in vals if ok(v)]
    if not vals: return
    o=vals[0] if len(vals)==1 else "\n".join(f"{i+1}) {v}" for i,v in enumerate(vals))
    rows.append(dict(s='n',p=p,k=k,g=g,grp=grp,w=w,o=o,raw=1))
SKIP={'look','f','full','arch','ANON','ANON_M','ROOM','L','M'}
def walk(g,grpf,pre,o,path,depth=0):
    if isinstance(o,str): add(g,grpf(path),pre+'.'.join(path),' › '.join(path),[o]); return
    if isinstance(o,list):
        if all(isinstance(x,str) for x in o): add(g,grpf(path),pre+'.'.join(path),' › '.join(path),o); return
        for i,x in enumerate(o): walk(g,grpf,pre,x,path+[str(i)])
        return
    if isinstance(o,dict):
        for k,v in o.items():
            if k in SKIP: continue
            walk(g,grpf,pre,v,path+[k])
DL={'WIT':'Свидетели','CRIME':'Преступление и тело','SUS':'Подозреваемые','SUSLIST':'Подозреваемые','ACCUSE':'Обвинение и сомнение','DOUBT':'Обвинение и сомнение','CLEAR':'Обвинение и сомнение','CLEAR_FREE':'Обвинение и сомнение','BODY2':'Давление на свидетелей','TWIST_O':'Поворот','STEPS':'Шаги расследования','SIG':'Фирменные шаги героя','MOLE_TR':'Крот и кукловод','MOLE_REV':'Крот и кукловод','MOLE_SIDE':'Крот и кукловод','MOLE_MM_B':'Крот и кукловод','MM_PROOF':'Крот и кукловод','MEET':'Финальная встреча','NOPROOF':'Финалы','RES':'Финалы','FALL':'Финалы','EPI_WRONG':'Финалы','FRAME':'Подставили героя','FORCE':'Угрозы и погони','CHASE':'Угрозы и погони','HONEST':'Подкуп полиции','BRIBE':'Подкуп полиции','BOUGHT':'Подкуп полиции','GRILL':'Допрос'}
walk('Детектив',lambda p:'Расследование · '+DL.get(p[0],p[0]),'det.inv.',inv,[])
PL={'hero':'Ходы героя','vill':'Замыслы злодеев','means':'Средства против злодея','comps':'Попутчики','minions':'Миньоны'}
for arr,lab in PL.items():
    for a in pack.get(arr,[]):
        if not isinstance(a,dict): continue
        for f in ['ok','failText','traceText','reveal','text','down','flee','join']:
            if f in a:
                v=a[f]; add('Детектив','Движок · '+lab,f"det.pack.{arr}.{a.get('id','?')}.{f}",f"{lab} › {a.get('id')} › {f}",v if isinstance(v,list) else [v],'B')
for gk,gv in pack['goals'].items(): add('Детектив','Движок · Цели героя',f'det.pack.goals.{gk}.name',f'Цель › {gk}',[gv['name']],'B')
for wk,wv in pack['world'].items(): add('Детектив','Движок · Мир',f'det.pack.world.{wk}',f'Мир › {wk}',[wv],'B')
RL={'HEROES':'Герои','PROF':'Профессии','PROF_X':'Профессии','CLOSE':'Близкие','ROLE':'Близкие','CIRC':'Обстоятельства','WANT':'Желание','WANTW':'Желание','FLAW':'Слабость и потребность','STRANGER':'Зеркало','MIRROR_SEEN':'Зеркало','MIRROR_MISS':'Зеркало','LEAVE':'Уход и возвращение близких','BACK':'Уход и возвращение близких','ALONE':'Одиночество','ALONE2':'Одиночество','BOSS':'Боссы','EPI':'Эпилоги','EPI_START':'Эпилоги','DEUS':'Финалы','HOOK':'Завязки','LINK':'Мостики','SEAS':'Сезоны','SEAK':'Сезоны','SEAI':'Сезоны','BAD':'Безграмотный голос (Стиль 1–4)','ACC':'Профессии','WL':'Профессии','SL':'Профессии','CARE':'Близкие','AGEW':'Близкие'}
walk('Драма',lambda p:'Драма · '+RL.get(p[0],p[0]),'dr.',dr['DR'],[])
walk('Драма',lambda p:'Драма · Голос Стиля (вставки)','dr.STYLE.',dr['DR_STYLE'],[])
walk('Драма',lambda p:'Драма · Итог и вердикты','dr.NOARCH.',dr['DR_NOARCH'],[])
walk('Драма',lambda p:'Драма · Итог и вердикты','dr.VERDICT.',dr['DR_VERDICT'],[])
ks=[r['k'] for r in rows]; assert len(ks)==len(set(ks)), [k for k in ks if ks.count(k)>1][:5]
from collections import Counter
print(len(rows),Counter(r['grp'] for r in rows))
json.dump(rows,open('newrows.json','w'),ensure_ascii=False)
