"""Первый сквозной опыт. Налёт, решение родни, исход и поиск по ссылкам."""
from random import Random

r = Random(1)
names = 'Курт Ганс Олаф Гарольд Рольф Яков Лев Том Гык Ург Влас Мирон'.split()
jobs = 'пекарь свинопас рыбак лекарь ткач охотник'.split()
log, aims, alive, prison = [], {}, set(range(12)), {}

def event(actor, action, other, cause=0):
    log.append((actor,action,other,cause))
    return len(log)

for season in range(40):
    free = sorted(alive - prison.keys())
    if len(free)<3:
        break
    a,b = r.sample(free,2)
    a = next((p for p in free if p in aims),a)
    if a not in aims:
        goal = event(a,'взял в плен',b)
        prison[b] = a
        if b^1 in alive and b^1 != a:
            aims[b^1] = (a,b,goal)
    else:
        enemy, kin, old = aims.pop(a)
        if enemy not in free or prison.get(kin) != enemy:
            continue
        x = event(a,'вызвал на бой',enemy,old)
        if r.random() < 0.5:
            y = event(enemy,'убил',a,x)
            alive.remove(a)
        else:
            del prison[kin]
            y = event(a,'освободил',kin,x)
        ids=[i for i in [old,x,y]]
        print(jobs[a//2],names[a],'решил спасти брата',ids)
        for i in ids:
            who,did,whom,_=log[i-1]
            print(names[who],did,names[whom]+'а')
