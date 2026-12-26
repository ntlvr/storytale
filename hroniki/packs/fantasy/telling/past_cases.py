"""Дополнительный поиск по смене облика или состояния, отдельно от целей жизни."""
from .biography import Book
from .past_words import FOCUS,FORMS,memory_line,turning_points,describe_dream
from .arcane_words import arcane_line,WORK


class PastBook:
    name=Book.name
    v=Book.v

    def __init__(self,r,n):
        self.r,self.w=r,r.w
        self.origin=r.w.log[n]
        self.past=self.origin.delta['past']
        self.hero=self.past['person']
        self.named={}
        self.h=self.name(self.hero)

    def change(self):
        N=self.name
        e=self.origin
        x=self.h
        role=self.r.role(self.hero,0)
        kind=e.delta['form']
        if kind=='risen':
            return f'{N(e.a)} {self.v("поднял",e.a)} из могилы {N(self.hero,"a")}. Прежнее ремесло сохранилось'
        if kind=='legion':
            return f'{N(e.a)} {self.v("призвал",e.a)} {N(self.hero,"a")} в войско мёртвых'
        if kind=='skeleton':
            return f'{x} после смерти снова на службе у {N(e.c,"g")}'
        if kind=='ghost':
            return f'Дух {N(self.hero,"g")} вернулся, чтобы оберегать {N(e.a,"a")}'
        if kind=='stone':
            return f'Василиск обратил в камень {N(self.hero,"a")}'
        if kind=='brand':
            return f'Клеймо убийцы теперь носит {role} {x}'
        return f'На {N(self.hero,"a")} пало проклятие'

    def cards(self,work,end):
        w=self.w
        p=self.past
        n=self.origin.id
        events=w.past_events[n]
        form=self.origin.delta['form']
        points=turning_points(w,n)
        if not points:
            return
        # Приоритет участников конфликта, затем остальные по роли.
        for e in (w.log[k] for k in points):
            if e.kind in ('ask_rest','village_plea','deathless_love'):
                self.name(e.a)
                self.name(e.b)
                self.name(e.c)
        lines={n:self.change()}
        if p['vow']:
            lines[p['vow']]=f'{self.h} {self.v("мечтал")} '+describe_dream(w,p['vow'])
        if p['death']:
            cause=w.log[p['death']]
            if p['killer']:
                line=f'{self.name(p["killer"])} {self.v("убил",p["killer"])} {self.name(self.hero,"a")}'
            else:
                why=dict(age=' от старости',plague=' от чумы',hunger=' от голода').get(cause.why,'')
                line=f'{self.r.role(self.hero,0)} {self.h} {self.v("умер")}{why}'
            lines[p['death']]=line
        if work:
            lines[work]=arcane_line(self,w.log[work])[1]
        seen=set()
        for j in events:
            e=w.log[j]
            if e.kind=='recoil' and e.delta['relation']=='child' and 'child' not in seen:
                points.append(j)
                seen.add('child')
        for j in sorted(set(points)):
            e=w.log[j]
            if e.kind=='old_help' and e.delta['job']=='forge' and work in e.refs:
                continue
            if e.kind=='old_vow':
                cause=next((k for k,t in e.refs.items() if t=='evidence'),0)
                if cause and w.log[cause].kind in WORK:
                    lines[cause]=arcane_line(self,w.log[cause])[1]
            lines[j]=memory_line(self,e)[1]
        if end:
            e=w.log[end]
            if e.kind=='unbound':
                lines[end]=arcane_line(self,e)[1]
            elif e.kind=='revive':
                lines[end]=f'{self.h} снова может двигаться'
            elif e.kind=='cleanse':
                lines[end]=f'Проклятие больше не мучает {self.name(self.hero,"a")}'
        cards=[]
        seen=set()
        for j,line in sorted(lines.items()):
            line=line[0].upper()+line[1:]+'.'
            assert len(line.split())<=15,(j,line)
            if line not in seen:
                cards.append([j,line])
                seen.add(line)
        tags=list(dict.fromkeys([FORMS[form].capitalize()]+[FOCUS[w.log[q].kind] for q in sorted(points)]))
        return dict(memory=True,hero=self.hero,source=n,names=self.named,cards=cards,
                    tags=tags,dates=[w.log[j].day for j,_ in cards],year=w.log[cards[0][0]].day//360+1)


def cases(w,r):
    first={}
    ends={}
    for e in w.log[1:]:
        if e.kind in WORK:
            for offer in e.delta['team']:
                if offer['kind']=='dead':
                    first.setdefault(offer['source'],e.id)
        if e.kind in ('unbound','revive','cleanse'):
            for source in e.refs:
                if source in w.imprints:
                    ends[source]=e.id
    rows=[]
    for n in sorted(w.past_events):
        row=PastBook(r,n).cards(first.get(n),ends.get(n))
        if row:
            row['number']=len(rows)+1
            rows.append(row)
    return rows
