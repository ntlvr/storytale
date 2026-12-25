"""Пересечения биографий. На входе завершённый мир. На выходе ссылки на факты."""
from collections import defaultdict
from dataclasses import dataclass

from .biography import Book


# Общей локации, фамилии или профессии недостаточно. Обе биографии должны
# указывать на один и тот же факт или на цепочку с направленными ссылками.
HANDOFF={'legacy','succession','apprentice_heir','bequest_vow','blood_feud','search_party'}
COST={'sacrifice','sell_estate','sell_charm','last_coin','renounce','maim','exile','lien','ruin'}
TURN={'cheat','broken_word','turn','disgrace'}
END_FAILURE={'lost','dead','victim','quit','changed','cancelled','gone','open','renounced',
             'emptied','vanished','baffled','missing','withdrawn'}
EFFECT={'kill','capture','release','free','ransom','bribe','pulled_out','buried','foster',
        'kept_word','broken_word','renounce','natural','peril','succession','bond_promise'}
CAUSE_REFS={'cause','report','task','dead','rescue','origin','result','promise','cell','peril','vow',
            'sacrifice','victory','bounty','blow','contest','battle','release','family','motive'}


@dataclass(frozen=True)
class Cross:
    label: str
    other: int
    witness: int
    path: tuple
    priority: int


def ancestors(w,n):
    """От события к причинам. Храним короткий путь в порядке чтения журнала."""
    todo=[(n,)]
    seen=set()
    for path in todo:
        if path[0] in seen:
            continue
        seen.add(path[0])
        yield path
        if len(path)<7:
            for i,edge in w.log[path[0]].refs.items():
                if edge in CAUSE_REFS:
                    todo.append((i,*path))


def motifs(book):
    a=book.a
    involved=[e for e in book.events if a.vow<e.id<=a.after]
    kinds={e.kind for e in involved}
    tags=[]
    if book.w.stage>=13:
        from .wonders import EVENTS, TITLES
        for key,label in TITLES.items():
            if any(EVENTS.get(k)==key for k in kinds):
                tags.append(label)
    if book.w.stage>=11:
        from .arcane_words import EVENTS
        if kinds & EVENTS:
            tags.append('Применение магии')
        if 'bind_body' in kinds or 'magic_shift' in kinds:
            tags.append('Вторая служба')
    if book.w.stage>=10:
        if a.key=='epic':
            tags.append('Героический подвиг')
            if book.k=='epic':
                from .epics import FEATS
                tags.append(FEATS[book.vow.delta["feat"]].capitalize())
        if 'hero_promotion' in kinds:
            tags.append('Путь героя')
        if kinds & {'hero_quirk','hero_oath'}:
            tags.append('Характер решает')
        if any(k.startswith('legend_') for k in kinds):
            tags.append('Песни и легенды')
    if book.w.stage>=9:
        from .tales import THEMES
        tags.extend(label for label,events in THEMES.items() if events & (kinds|{book.c.kind}))
    if kinds & {'pact','collect_sight'}:
        tags.append('Сделка с дьяволом')
    if kinds & {'restore','refuse_wish','bargain'}:
        tags.append('Желание джинну')
    if 'grove' in kinds:
        tags.append('Помощь дриады')
    if a.status in END_FAILURE:
        tags.append('Несбывшаяся мечта')
    if (a.status=='done' and kinds&COST) or 'sacrifice' in kinds:
        tags.append('Цена победы' if a.status=='done' else 'Самопожертвование')
    if kinds&TURN:
        tags.append('Предательство')
    if a.status=='renounced' or 'renounce' in kinds:
        tags.append('Отказ ради близкого')
    if 'kept_word' in kinds or 'foster' in kinds:
        tags.append('Сдержанное слово')
    if book.c.kind in HANDOFF:
        tags.append('Чужое дело')
    if book.k=='explore':
        tags.append('Экспедиция')
    if kinds&{'maim','exile','hex','lien','ruin'}:
        tags.append('Последствия')
    # Ирония требует конкретного противоречия исходу, а не просто поражения.
    tail=book.tail.delta
    if book.k=='avenge' and book.c.kind=='news' and book.c.delta['true']!=book.foe:
        tags.append('Ложное обвинение')
    if (a.status=='done' and (
        book.k in ('save','escape') and (tail['captive'] or not tail['alive'])
        or book.k=='grain' and tail['hungry']
        or book.k=='revolt' and not tail['ruler']
        or book.k=='avenge' and 'Ложное обвинение' in tags)):
        tags.append('Ирония судьбы')
    if book.w.log[a.end].day-book.vow.day>=3600:
        tags.append('Десять лет пути')
    return tags


class FateIndex:
    def __init__(self,r):
        self.w=w=r.w
        self.r=r
        self.arcs={a.vow:a for a in w.arcs}
        self.links=defaultdict(list)
        self.tags={}
        self.echo={}
        self.by_event=defaultdict(list)
        self.promises=defaultdict(list)
        self.by_victim=defaultdict(list)
        self.by_vow={}
        # Сохраняем первоначальный поиск по мечте в каждом круге.
        for a in w.arcs:
            b=Book(r,a)
            self.by_vow[a.vow]=b.events
            self.tags[a.vow]=motifs(b)
            for e in b.events:
                if e.kind in EFFECT and a.vow<e.id<=a.end:
                    self.by_event[e.id].append(a.vow)
        for e in w.log[1:]:
            if e.kind in ('kept_word','broken_word','foster','blood_feud','apprentice_heir',
                          'bequest_vow','succession','renounce','pulled_out','legacy'):
                origin=e.delta.get('origin_vow')
                if origin in self.arcs:
                    self.promises[origin].append(e)
            if e.kind in ('kill','capture','release','ransom','pulled_out','inherit','sacrifice'):
                subject=e.delta.get('free') or e.b
                self.by_victim[subject].append(e)
        self.find_connections()
        for a in w.arcs:
            self.find_echo(a)

    def connect(self,u,v,label,n,path,priority):
        if u>=v or self.arcs[u].owner==self.arcs[v].owner:
            return
        assert all(i in self.w.log[j].refs for i,j in zip(path,path[1:]))
        self.links[u].append(Cross(label,v,n,tuple(path),priority))
        if label not in self.tags[u]:
            self.tags[u].append(label)

    def find_connections(self):
        w=self.w
        releases=defaultdict(list)
        for v,b in self.arcs.items():
            c=w.log[b.cause]
            # Общая камера, один и тот же выкуп или спасение. Номер пленения
            # защищает от склейки двух разных похищений одного человека.
            if b.key in ('save','escape'):
                cell=b.goal.start
                if w.log[cell].kind in ('capture','peril'):
                    for u in releases[cell]:
                        a=self.arcs[u]
                        if a.key==b.key:
                            continue
                        if (a.goal.c or a.owner)!=(b.goal.c or b.owner):
                            continue
                        common={e.id for e in self.by_vow[u]} & {e.id for e in self.by_vow[v]}
                        free=next((i for i in sorted(common) if i>v and
                                   w.log[i].delta.get('free')==(a.goal.c or a.owner)),0)
                        if free:
                            path=next((p for p in ancestors(w,free) if p[0]==cell),(cell,))
                            self.connect(u,v,'Две стороны спасения',free,path,65)
                    releases[cell].append(v)
            for path in ancestors(w,v):
                n=path[0]
                if n in self.arcs and n<v and c.kind in ('legacy','succession','apprentice_heir','bequest_vow'):
                    self.connect(n,v,'Преемник',b.cause,path,110)
                for u in self.by_event.get(n,()):
                    if v<=u:
                        continue
                    fact=w.log[n]
                    if self.arcs[u].owner not in (fact.a,fact.b,fact.c) and self.arcs[u].owner not in fact.affected:
                        continue
                    if c.kind in HANDOFF-{'blood_feud'}:
                        self.connect(u,v,'По следам пропавших' if c.kind=='search_party'
                                     else 'Преемник',n,path,105)
                    elif fact.kind=='kill' and b.key=='avenge' and fact.b==b.goal.c:
                        self.connect(u,v,'Расплата за убийство',n,path,100)
                    elif fact.kind in ('capture','peril') and b.key in ('escape','save') and (
                            fact.b==(b.goal.c or b.owner) and self.arcs[u].owner in (fact.a,fact.b)):
                        self.connect(u,v,'Новый плен',n,path,85)
                    elif fact.kind in ('renounce','broken_word','kept_word','foster','buried'):
                        self.connect(u,v,'Чужой выбор',n,path,95)
            # Конкретное последствие первой клятвы (в т. ч. после её закрытия)
            # создало вторую. В источнике хранится ID клятвы, не имя героя.
            origin=c.delta.get('origin_vow')
            if origin in self.arcs and c.kind in HANDOFF:
                label='Расплата за убийство' if c.kind=='blood_feud' else 'Преемник'
                if c.kind=='blood_feud' and c.why=='broken':
                    label='Чужой выбор'
                self.connect(origin,v,label,c.id,(c.id,v),115)
        for u,choices in self.links.items():
            # Упорядочиваем конкурирующие объяснения одной связи. Одинаковая
            # пара может встретиться через смерть, письмо и наследство.
            best={}
            for x in sorted(choices,key=lambda x:(-x.priority,len(x.path),x.other,x.witness)):
                best.setdefault(x.other,x)
            self.links[u]=list(best.values())

    def find_echo(self,a):
        """Ищем отложенный результат за пределами обычного годового среза."""
        w=self.w
        outcomes=[]
        for e in self.promises[a.vow]:
            if e.id>a.after and e.kind not in ('legacy','succession'):
                outcomes.append((80,e.id,'Отложенное последствие'))
        if a.key=='save' and a.status=='done':
            person=a.goal.c
            for e in self.by_victim[a.owner]:
                if e.id>a.end and e.a==person and e.kind in ('ransom','release','kill','capture'):
                    outcomes.append((120,e.id,'Ирония судьбы' if e.kind in ('kill','capture') else 'Возвращённый долг'))
            # Второе пленение тем же противником, а не любая случайная
            # смерть десятилетия спустя.
            for e in self.by_victim[person]:
                if e.id>a.after and e.a==a.goal.b and e.kind in ('capture','kill'):
                    outcomes.append((90,e.id,'Ирония судьбы'))
        if a.key=='avenge' and a.status=='done' and w.log[a.cause].kind=='news':
            news=w.log[a.cause]
            if news.b!=news.delta['true']:
                outcomes.append((130,news.id,'Ирония судьбы'))
        if outcomes:
            _,n,label=max(outcomes,key=lambda row:(row[0],-row[1]))
            self.echo[a.vow]=n
            for tag in (label,'Отложенное последствие' if n>a.after else ''):
                if tag and tag not in self.tags[a.vow]:
                    self.tags[a.vow].append(tag)

    def echo_line(self,b,e):
        N,v=b.name,b.v
        if e.kind in ('capture','kill','ransom','release'):
            who=e.delta.get('free') or e.b
            if e.kind=='capture':
                return f'{N(e.a)} {v("взял",e.a)} {N(who,"a")} в плен'
            if e.kind=='kill':
                return f'{N(e.a)} {v("убил",e.a)} {N(who,"a")}'
            return f'{N(e.a)} {v("выкупил" if e.kind=="ransom" else "освободил",e.a)} {N(who,"a")}'
        if e.kind=='news':
            return f'Обвинение было ложным. Настоящий убийца — {N(e.delta["true"])}'
        pair=b.middle(e)
        return pair[1] if pair else None

    def read(self,a):
        book=self._read(a)
        if self.w.stage>=8:
            # Плата может наступить после исполнения мечты, в том числе в парном рассказе.
            shown={n for n,_ in book.cards}
            for n in sorted(shown):
                if self.w.log[n].kind!='pact':
                    continue
                for debt in self.r.by_origin[n]:
                    if debt.kind!='collect_sight' or debt.refs[n]!='cause':
                        continue
                    for wound in self.r.by_origin[debt.id]:
                        if wound.kind!='maim' or wound.refs[debt.id]!='cause':
                            continue
                        if wound.id not in shown:
                            name=book.name(wound.a,'g')
                            book.cards.append((wound.id,f'Через год дьявол забрал зрение у {name}.'))
                            book.events.extend([debt,wound])
                            # Остаток монет в кошельке не должен заслонять цену сделки.
                            book.cards=[(i,t) for i,t in book.cards if not (
                                i==book.tail.id and wound.a==book.hero and 'в кошельке' in t)]
                        for heal in self.r.by_origin[wound.id]:
                            if (heal.kind=='restore' and heal.refs[wound.id]=='cause' and
                                    heal.id not in shown and heal.id<=book.tail.id):
                                book.cards.append((heal.id,book.middle(heal)[1]+'.'))
                                book.events.append(heal)
            book.cards.sort(key=lambda item:item[0])
            book.events=sorted({e.id:e for e in book.events}.values(),key=lambda e:e.id)
        if self.w.stage>=10:
            from .legends import legend_echoes
            for n,s in legend_echoes(book):
                line=s[:1].upper()+s[1:]+'.'
                if any(t==line for _,t in book.cards):
                    continue
                book.cards.append((n,line))
                book.events.append(self.w.log[n])
                if 'Песни и легенды' not in book.tags:
                    book.tags.append('Песни и легенды')
            book.events=sorted({e.id:e for e in book.events}.values(),key=lambda e:e.id)
        if self.w.stage>=12:
            from .past_words import add_memories
            add_memories(book)
        return book

    def _read(self,a):
        b=Book(self.r,a)
        b.cross=None
        b.tags=self.tags[a.vow]
        if self.w.stage<7:
            return b.render()
        for crossing in self.links.get(a.vow,[]):
            joined=self.weave(a,crossing)
            if joined:
                return joined
        b.render()
        n=self.echo.get(a.vow)
        if n:
            e=self.w.log[n]
            line=self.echo_line(b,e)
            if line:
                date=(e.day-self.w.log[a.end].day)//360
                prefix=f'На {date+1}-й год ' if date>=1 and len(line.split())<=12 else ''
                line=prefix+line
                card=(max(n,b.tail.id),line[0].upper()+line[1:]+'.')
                if n>b.tail.id:
                    b.cards.append(card)
                else:
                    b.cards[-1]=card
                b.events=sorted({o.id:o for o in [*b.events,e]}.values(),key=lambda e:e.id)
        return b

    def weave(self,a,link):
        w=self.w
        other=self.arcs[link.other]
        left,right=Book(self.r,a),Book(self.r,other)
        if left.h==right.h:
            return
        # Обоим героям гарантируем место в лимите. Они используют один словарь.
        left.named.update(right.named)
        right.named=left.named
        left.render()
        right.render()
        # Вступление каждой жизни и её исход обязательны. В развязке
        # оставляем более позднее наблюдение. Один результат не повторяем.
        required={a.vow:left.cards[0][1],other.vow:right.cards[0][1]}
        def result(book):
            e=book.proof
            if e.kind in ('kill','natural','bribe','ransom','free','release','crown','land',
                         'pulled_out','vault_open','renounce') and e.id>book.a.vow:
                return e.id
            return book.a.end
        joint_rescue=left.proof.kind=='pulled_out' and left.proof.id==right.proof.id
        # Один акт освобождения может закрыть сразу две клятвы.
        if (w.stage>=12 and left.proof.id==right.proof.id and
                left.cards[-2][1]==right.cards[-2][1] and {left.k,right.k}=={'save','escape'}):
            joint_rescue=True
        for book in (left,right):
            if joint_rescue and book is left:
                continue
            n=result(book)
            if n not in required or book.a.status=='done':
                required[n]=book.cards[-2][1]
        final=right if other.after>=a.after else left
        if joint_rescue and (right.tail.delta.get('victim_dead') or right.tail.delta.get('victim_cell')):
            final=right
        required[final.a.after]=final.cards[-1][1]
        # Все неповторяющиеся эпизоды обеих биографий. Один факт может
        # быть одновременно причиной второй клятвы и исходом первой.
        candidates={}
        for book in (left,right):
            for n,t in book.cards[1:-2]:
                if n not in required and n>a.vow and n!=other.cause:
                    candidates.setdefault(n,t)
        n=link.witness
        if n not in required and n>a.vow and n!=other.cause and n not in candidates:
            pair=left.middle(w.log[n])
            if pair:
                line=pair[1]
                candidates[n]=line[0].upper()+line[1:]+'.'
        used=set(required.values())
        for n,t in sorted(candidates.items()):
            if t not in used:
                required[n]=t
                used.add(t)
        if any(len(t.split())>15 for t in required.values()):
            return
        if missing_witness(link,required,w):
            return
        left.cards=sorted(required.items())
        left.events=sorted({e.id:e for e in [*left.events,*right.events,
                        *(w.log[i] for i in link.path),w.log[link.witness]]}.values(),key=lambda e:e.id)
        left.cross=link
        left.tags=list(dict.fromkeys(self.tags[a.vow]+self.tags[other.vow]))
        return left


def missing_witness(link,cards,w):
    """Скрытый от читателя ключевой поступок не годится как переход."""
    return (link.witness not in cards and w.log[link.witness].kind in
            ('kill','capture','renounce','buried','broken_word','kept_word','foster'))
