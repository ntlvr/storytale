"""Снимок на конец века и разборы по фактам боя в момент события."""
from travel import date
from gear import QUALITY,SLOTS,SLOT_NAMES,DAMAGE,protection


def describe(item):
    if not item:
        return '—'
    mark=f' №{item.lot}' if item.lot else ''
    return f'{item.name}{mark} ({QUALITY[item.quality]})'


def outfitted(w,r):
    yield '\t'.join(('ID','Имя','Профессия','Земли','Личные деньги','Казна под управлением',
                     *SLOT_NAMES,'Урон','Сила до защиты','Защита от удара 10','Защита от магии 10'))
    for x in w.p.values():
        if x.beast or not x.alive:
            continue
        treasury=sum(g.treasury for g in w.g.values() if g.ruler==x.id)
        items=[describe(x.equipment[s]) for s in SLOTS]
        saved=[]
        for kind in DAMAGE:
            resist,block=protection(x,kind)
            saved.append(round(10-max(.25,10*(1-resist)-block),2))
        yield '\t'.join(map(str,(x.id,r.names[x.id],r.role(x.id,0),w.d.LANDS[x.clan],
                      x.money,treasury,*items,DAMAGE[w.damage_type(x)],round(w.strength(x),2),*saved)))


def crowns(w,r):
    yield '\t'.join(('Год','Держава','Правитель','ID','Налог','Казна','Личные деньги','У подданных',
                     'Во сколько раз богаче','Доля верхних 20% по миру без правителей'))
    for row in w.balances:
        i=row['ruler']
        yield '\t'.join(map(str,(row['year'],w.d.LANDS[row['realm']],r.names[i],i,row['tax'],
                  row['treasury'],row['private'],row['subjects'],round(row['ratio'],2),f"{row['top20']:.2%}")))


def battles(w,r):
    yield 'Все сражения по порядку. Урон определяет вклад в силу стороны. Указан шанс нападающего.'
    yield 'В итоговую силу защиты также входят укрепления или гарнизон, если они участвовали.'
    decisive={(n,user):p for n,edge,user,side,p in w.duel_effects()}
    for e in w.log[1:]:
        if e.kind!='win':
            continue
        d=e.delta
        yield ''
        yield f"{date(e.day)}, бой №{e.id}. Нападает {r.names[d['attacker']]}, победитель — {r.names[e.a]}."
        for h in d['hits']:
            def grade(k):
                return f" ({QUALITY[h[k]]})" if h[k] is not None else ''
            weapon=f"меч №{h['lot']}" if h['lot'] else h['weapon']
            yield (f"  {r.names[h['actor']]} → {r.names[h['target']]}, {weapon}{grade('quality')}, "
                   f"{DAMAGE[h['damage']]} урон {h['attack']:.2f}. "
                   f"Защита — {h['armor']}{grade('defense')}, поглощение {h['resist']:.1%}, "
                   f"блок {h['block']:.2f}. Прошло {h['net']:.2f}."
                   + (f" С прежним оружием прошло бы {h['spare']:.2f}." if 'spare' in h else ''))
            if (e.id,h['actor']) in decisive:
                p=decisive[e.id,h['actor']]
                yield f"  Меч №{h['lot']} изменил исход боя. С прежним оружием шанс нападающего был бы {p:.2%}."
        yield f"  Силы {d['left']:.2f} против {d['right']:.2f}. Шанс {d['probability']:.2%}, жребий {d['roll']:.2%}."
