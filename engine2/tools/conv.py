# Пакет жанра для движка e2 из «библии» старого движка (дамп SIMG-таблиц прототипа).
# python3 conv.py genre-dump.json detective > ../detective-pack.json
import json,sys,collections
dump=json.load(open(sys.argv[1])); G=sys.argv[2]; T=dump[G]
FP=json.load(open(__file__.rsplit('/',2)[0]+'/fantasy-pack.json'))
CAT=FP['cat']; WORLD=FP['world']
FAIL={'force':'герой_ранен','cunning':'злодей_насторожен','talk':'слух_пошёл','group':'союзник_потерян','sacrifice':'герой_потерял_многое'}
fails=lambda tags:[FAIL[t] for t in tags if t in FAIL]
hero=[]; seen=collections.Counter()
for cond,lst in T['HSTEPS'].items():
  for x in lst:
    i=x['id']; seen[i]+=1; iid=i if seen[i]==1 else f"{i}.{cond.lower()}"
    need=list(CAT[cond]['need'])+(['есть_попутчик'] if x.get('need')=='comp' else [])
    hero.append({'id':iid,'cond':cond,'need':need,'give':[CAT[cond]['give']],'trace':'шум:'+iid,'tags':x['tags'],'fail':fails(x['tags']),'log':x['log'],'w':1,'ok':x['ok'],'failText':x.get('fail')})
for h,hd in T['HEROES'].items():
  for k,s in enumerate(hd.get('sig') or []):
    c=s['cond']; hero.append({'id':f'{h}.sig{k}','hero':h,'cond':c,'need':list(CAT[c]['need']),'give':[CAT[c]['give']],'trace':f'шум:{h}{k}','tags':s['tags'],'fail':fails(s['tags']),'log':s['log'],'w':1,'ok':s['ok'],'failText':s.get('fail')})
means=[]
for v,vd in T['VILLAINS'].items():
  for w,wd in vd['weak'].items():
    for k,s in enumerate(wd.get('steps') or []):
      means.append({'id':f'{v}.{w}.{k}','villain':v,'weak':w,'cond':'MEANS','need':[f'знает_слабость:{w}'],'give':[f'есть_средство:{w}'],'trace':None if 'sacrifice' in s['tags'] else 'шум','tags':s['tags'],'fail':fails(s['tags']),'ok':s['ok'],'failText':s.get('fail')})
vill=[]
for v,vd in T['VILLAINS'].items():
  for g,gd in vd['goals'].items():
    for c in gd['conds']:
      for k,m in enumerate(c['m']):
        give=[f'злодей_{g}.{c["c"]}']+(['слуги_рядом'] if 'force' in m['tags'] else [])
        vill.append({'id':f'{v}.{g}.{c["c"]}.{k}','villain':v,'goal':g,'cond':c['c'],'need':[],'give':give,'trace':f'след:{v}.{g}.{c["c"]}','traceText':m.get('trace'),'reveal':m.get('reveal'),'tags':m['tags'],'fail':['злодей_задержан'],'log':m['log']})
      if c.get('take'):
        vill.append({'id':f'{v}.{g}.{c["c"]}.take','villain':v,'goal':g,'cond':c['c'],'need':[],'give':[f'злодей_{g}.{c["c"]}','близкий_похищен','слуги_рядом'],'trace':'след:похищение','traceText':gd.get('takeTrace'),'reveal':gd.get('takeReveal'),'tags':['force'],'fail':[],'log':gd.get('takeLog','')})
goals={k:{'name':d['name'],'hook':d['hook'],'need':[('есть_средство' if c=='MEANS' else CAT[c]['give']) for c in d['conds']]} for k,d in T['DESIRE'].items()}
# ручные связи (как hand.py у Фэнтези): кто на что опирается
H={'tail':(['заметил_след'],[],[]),'grab':(['слуги_рядом'],[],['есть_пленный']),'sweat':(['есть_пленный'],[],[]),'confess':(['есть_пленный'],[],[]),
 'prisoner':(['есть_пленный'],[],[]),'surrender':([],['знает_логово'],['герой_в_плену']),'bribe':(['есть_деньги'],[],[]),'ledger':(['знает_логово'],[],[]),
 'morgue':(['старший_погиб'],[],[]),'scene':(['старший_погиб'],[],[]),'window':(['старший_погиб'],[],[]),'letter':(['старший_погиб'],[],[]),
 'notebooks':(['старший_погиб'],[],[]),'oldfriends':(['старший_погиб'],[],[]),'locker':(['старший_погиб'],[],[]),'duty':(['старший_погиб'],[],[]),
 'sister':(['старший_погиб'],[],[]),'boxes':(['старший_погиб'],[],[]),'threads':(['заметил_след'],[],[]),'bait':(['слуги_рядом'],[],[]),
 'docks':(['слуги_рядом'],[],['люди_верят_герою']),'pawn':([],[],['герой_всё_продал']),'shark':([],[],['герой_в_долгу']),'plans':([],['знает_логово'],['есть_план_логова'])}
for x in hero:
  if x['cond']=='PRICE' and 'есть_деньги' not in x['give']: x['give'].append('есть_деньги')
  b=x['id'].split('.')[0]
  if b in H and '.sig' not in x['id']:
    a,r,g=H[b]; x['need']=[n for n in x['need'] if n not in r]+[n for n in a if n not in x['need']]; x['give']+=[n for n in g if n not in x['give']]; x['hand']=True
pack={'genre':G,'hero':hero,'means':means,'vill':vill,'goals':goals,'cat':CAT,'world':WORLD,'minions':['guard','mob','lt'],
 'comps':[k[len('comp-'+G+'-'):] for k in dump['nouns'] if k.startswith('comp-'+G+'-')]}
print(json.dumps(pack,ensure_ascii=False,indent=1))
