"""Выборка из журналов для ручной сверки, запуск из hroniki после bench40.py 40."""
from pathlib import Path
import sys
import json
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent))
from bench40 import log,read
from bench39 import world,digest
from packs.fantasy.craft_data import JOBS,TRADES,LABELS
from packs.fantasy.vocations26 import configure
from types import SimpleNamespace
pack=SimpleNamespace(JOBS=JOBS,TRADES=TRADES,LABELS=LABELS)
configure(pack)

# Отбор после замера, в симуляции этих номеров нет.
selection = [
    [17,[64754,79446,98042,98255,98257,98258,98259,99728,99729,99753,99754,103150,105471,105472,105473,105474,105475,105476,105477,105478,108180],[640,231,524,229]],
    [15,[45,62474,91757,91821,91828,91829,91830,91980,91982,92024,92029,92259,92260,92261,92262,92263,92264,92265,92266,92684,92685,92686,92687,169528,169531,171942,172454,172455,172456],[207,552,682,1016,814]],
    [8,[4090,4133,4142,4143,4146,4147,4148,4149,4150,4151,4152,4172,4173,4174,4175,4176],[377,378,180,519,379]],
    [18,[125315,125616,126204,126207,126209,126210,126211,126212,126381,126382,126383,126384,126457],[628,541,211,127,595]],
    [15,[1597,1599,1600,1606,1608,1609,1610,1752,1753,1755,1775,1810,1811,1812,1814,1815,1816,1817,1818,2222,3593,3594,3595,3596,5916,7874,8123,10305,12438,12704,12814,14745,14969,14971,17649,20018,20306,20307],[170,169,171,524,97]],
]

def ties(s,at,actor,other,kind):
    # У начальных знакомств бывает нулевой номер основания.
    w=world(s,100,40)
    result={}
    def save(w,e):
        if e.id==at:
            x=w.p[actor]
            result.update(event=at,actor=actor,other=other,spouse=x.spouse,friend=other in x.friends,
                          friend_event=x.friends.get(other),kin=list(w.kin(x)),children=list(x.children))
    w._handlers=w._handlers.copy()
    w._handlers[kind]=(save,*w._handlers.get(kind,()))
    w.run()
    assert result and digest(w)==read(40,s)['digest']
    return result

items=[]
for index,(short,ids,cast) in enumerate(selection,1):
    s=40182600+short
    people,L=log(40,s)
    p={}
    for i in cast:
        name,female,beast,parents,jobs,birth,death=people[i]
        p[i]=dict(name=name,final_species=beast,parents=parents,
                  occupations=[(n,pack.JOBS[key][int(female)]) for n,key in jobs],death=death)
    items.append(dict(number=index,seed=s,digest=read(40,s)['digest'],persons=p,
                      events=[dict(vars(L[n]),day=L[n].day) for n in ids]))
    del L
items[2]['relationship']=ties(40182608,4133,377,378,'magic_work')
items[4]['relationship']=ties(40182615,1609,170,169,'property_effect')
(root/'evidence.json').write_text(json.dumps(items,indent=1,ensure_ascii=False,default=list)+'\n',encoding='utf8')
