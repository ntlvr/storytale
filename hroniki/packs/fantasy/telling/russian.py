"""Сухая запись одного факта. Строки ниже соответствуют операциям мира,
а не фигурам поиска. Одна и та же операция читается одинаково в случайной
жизни и в выбранной. Никакого сочинения связок между несвязанными фактами.
"""
from random import Random
from itertools import combinations
import re
from ..data.dictionary import JOBS, ITEMS, BEASTS, PLACES, NAMES, ROOTS, ENDS, LANDS, SKILLS

FIG=dict(hunt='Охота на чудовище',false='Месть невиновному',legacy='Дело родителя',refusal='Мятеж после отказа',
         payback='Расплата за измену',reversal='Спасатель в плену',loot='Долги за чужой счёт',
         debt='Помощь по старой связи',betrayal='Измена своему',cost='Гибель помощника',
         **{'return':'Отобрал своё обратно'})
GOALS=dict(avenge='месть',save='спасение',raid='поход',rule='власть',revolt='мятеж',
           hunt='охота',recover='возврат',escape='побег',claim='наследование',glory='слава',
           repay='расчёт с долгом',rich='земля',relic='чудесная вещь',serve='служба',family='семья',
           learn='учение',borrow='заём',survive='пропитание')
REASONS=dict(motive='породило цель',retry='прошлая попытка',funds='накопленная сумма',
             result='результат схватки',contest='начало боя',support='выбор стороны',
             blow='смертельный удар',bond='давняя связь',report='весть о смерти',enemy='общий враг',
             dead='смерть',task='начатое дело',cell='плен',vacant='смена власти',oath='присяга',
             training='навык',title='должность',held='владение',wound='ранение',weapon='оружие',
             burden='проклятие',access='проход',war='война',check='проверка',hostile='обида',
             affliction='бедствие',freedom='выход из плена')

from engine.ru import form as regular_form


def form(s,case):
    """Словарь ограничен склоняемыми именами и профессиями пакета.
    n — именительный, g — родительный, d — дательный, a — винительный,
    i — творительный. Все лица одушевлённые."""
    if case=='n':
        return s
    if s=='леший':
        return dict(a='лешего',g='лешего',d='лешему',i='лешим')[case]
    if s=='жар-птица':
        return dict(a='жар-птицу',g='жар-птицы',d='жар-птице',i='жар-птицей')[case]
    if s=='портной':
        return dict(a='портного',g='портного',d='портному',i='портным')[case]
    if s=='кузнец':
        return 'кузнец'+dict(g='а',a='а',d='у',i='ом')[case]
    return regular_form(s,case)


def coins(n):
    return str(n)+' '+('монету' if n==1 else 'монеты' if n in (2,3,4) else 'монет')


def years(n):
    return str(n)+' '+('лет' if 10<=n%100<=20 else
                        {1:'год',2:'года',3:'года',4:'года'}.get(n%10,'лет'))


class Reader:
    def __init__(self,w):
        self.w=w
        r=Random(w.seed+901)
        self.names={}
        # Должность проверяем именно на момент записи. Ремесло остаётся
        # у жителя и после ухода с должности. Восстановление идёт по сменам.
        self.reigns={}
        for e in w.log[1:]:
            if e.kind=='crown':
                self.reigns.setdefault(e.b,[]).append((e.id,False))
                self.reigns.setdefault(e.a,[]).append((e.id,True))
        pools=[]
        for sex in [0,1]:
            more=list(dict.fromkeys(a+b for a in ROOTS for b in ENDS[sex]))
            r.shuffle(more)
            # В разных поколениях имена встречаются снова. Отдельно
            # проверяем, что внутри одной хроники нет тёзок.
            usable=[v for v in more if len(v)<=6 and len(set(v.lower()))>=len(v)-1
                    and not re.search(r'([а-я])\\1|[аеёиоуыэюя]{2}|[бвгджзклмнпрстфхцчшщ]{3}',v.lower())]
            ordinary=list(dict.fromkeys(NAMES[sex]+usable[:80]))
            pools.append(iter(ordinary*32))
        for i,x in w.p.items():
            if i in getattr(w,'turned35',{}):
                self.names[i]=next(pools[x.female])
                continue
            self.names[i]=w.d.BEASTS[x.beast][1] if x.beast else next(pools[x.female])
            if hasattr(x,'epithet'):
                self.names[i]=self.names[x.former] if hasattr(x,'former') else x.epithet

    def role(self,i,hero,at=None):
        z=self.w.p[i]
        if z.beast and (at is None or at>=getattr(self.w,'turned35',{}).get(i,0)):
            return self.w.d.BEASTS[z.beast][0]
        if hero and i!=hero:
            h=self.w.p[hero]
            if i in h.parents:
                return ('отец','мать')[z.female]
            if hero in z.parents:
                return ('сын','дочь')[z.female]
            if set(h.parents)&set(z.parents):
                return ('брат','сестра')[z.female]
        job=self.w.job_at(z,at) if hasattr(self.w,'job_at') else z.job
        return self.w.d.JOBS[job][int(z.female)]

    def event(self,n,hero,known,short=False):
        w=self.w
        e=w.log[n]
        k,a,b,c,q,v=e.kind,e.a,e.b,e.c,e.why,e.delta
        def person(i,case='n',role=''):
            if not i:
                return 'никто'
            intro=''
            if i not in known:
                title=role or self.role(i,hero,n)
                if k=='born':
                    title=self.role(i,0,n)
                terms=self.reigns.get(i,[])
                office=next((status for step,status in reversed(terms) if step<n),
                            bool(terms and not terms[0][1]))
                if office and title==self.role(i,0,n):
                    title=ruler(i)
                if title in ('мать','дочь','отец'):
                    intro={'мать':dict(n='мать',a='мать',d='матери',g='матери',i='матерью'),
                           'дочь':dict(n='дочь',a='дочь',d='дочери',g='дочери',i='дочерью'),
                           'отец':dict(n='отец',a='отца',g='отца',d='отцу',i='отцом')}[title][case]
                else:
                    intro=form(title,case)
                if title in ('мать','дочь','отец','брат','сын','сестра'):
                    # Вводим опорное лицо тут же, чтобы не гадать, чей это сын.
                    role_h=self.role(hero,hero,n)
                    # Имя родственника понадобится позже. Ставим его
                    # в позицию приложения, когда герой ещё не назван.
                    label=("" if hero in known else form(role_h,'g')+' ')+form(self.names[hero],'g')
                    known.add(hero)
                    known.add(i)
                    return form(self.names[i],case)+', '+intro+' '+label+'§'
                intro+=' '
                known.add(i)
            return intro+form(self.names[i],case)
        def act(m,f=None,i=a):
            return (f or m+'а') if i and w.p[i].female else m
        def A(t='n',role=''): return person(a,t,role)
        def B(t='n',role=''): return person(b,t,role)
        def C(t='n',role=''): return person(c,t,role)
        def ruler(i):
            return 'правительница' if w.p[i].female else 'правитель'
        def item():
            return ITEMS[v['item']][1]
        if k=='wish':
            text={'rich':'купить землю','learn':'найти наставника','serve':'поступить на службу',
                  'glory':'прославиться на поединках','family':'завести семью',
                  'relic':'раздобыть волшебную вещь','rule':'занять престол'}[q]
            s=f"{A()} {act('мечтал')} {text}"
        elif k=='attack':
            who=A()
            if q=='claim':
                s=f"{who} {act('оспорил')} право {B('g')} на престол"
            elif short and q in ('avenge','recover','save','rob','revolt','claim','rule'):
                s=f"{who} снова {act('напал')} на {B('a')}"
            elif q=='save':
                s=f"{who} {act('напал')} на {B('a')}, чтобы освободить {C('a')}"
            elif q=='avenge':
                if c==a:
                    s=f"{who} {act('решил')} отомстить {B('d')} за измену"
                else:
                    s=f"{who} {act('напал')} на {B('a')}, чтобы отомстить за {C('a')}"
            elif q in ('rule','claim','revolt'):
                s=f"{who} {act('поднял')} восстание против {B('g',ruler(b))}"
            elif q=='escape':
                s=f"{who} {act('попытался','попыталась')} сбежать от {B('g')}"
            elif q=='hunt':
                s=f"{who} {act('вышел','вышла')} на охоту за {B('i')}"
            elif q=='duel':
                s=f"{who} {act('вызвал')} {B('a')} на поединок"
            elif q=='raid':
                s=f"{who} {act('повёл','повела')} отряд против {B('g',ruler(b))}"
            elif q=='recover':
                src=next((w.log[j] for j,r in e.refs.items() if r=='motive'),None)
                while src and src.kind=='legacy':
                    src=w.log[src.delta['parent_goal']]
                thing=('престол' if src and src.kind=='crown' else
                       ITEMS[src.delta['item']][1] if src and src.delta.get('item') else 'деньги')
                s=f"{who} {act('напал')} на {B('a')}, чтобы вернуть {thing}"
            elif q=='relic':
                s=f"{who} {act('решил')} отобрать у {B('g')} {item()}"
            elif q=='betray':
                s=f"{who} {act('напал')} на {B('a')}, чтобы не платить долг"
            elif q=='rob':
                s=f"{who} {act('решил')} ограбить {B('a')}"
            else:
                raise ValueError(q)
        elif k=='news':
            s=f"До {A('g')} дошёл слух, что {B()} {act('убил',i=b)} {C('a')}"
        elif k=='legacy':
            s=f"{A()} {act('решил')} продолжить дело {B('g')}"
        elif k=='crown':
            s=f"{A()} {act('занял')} престол "+('после смерти ' if q=='inheritance' else 'вместо ')+B('g',ruler(b))
            if q=='inheritance' and hero and hero not in (a,b) and hero in w.p[b].children:
                s=f"Престол {B('g')} {act('получил')} {A()}, а не {person(hero)}"
        elif k=='aid':
            if b==hero and hero in known:
                s=f"{A()} {act('пришёл','пришла')} {'ей' if w.p[b].female else 'ему'} на помощь"
            else:
                s=f"{A()} {act('встал')} на сторону {B('g')} в бою против {C('g')}"
        elif k=='turn':
            if b==hero and b in known:
                s=f"{A()} {act('предал')} {'её' if w.p[b].female else 'его'} и {act('перешёл','перешла')} на сторону {C('g')}"
            else:
                s=f"{A()} {act('предал')} {B('a')} и {act('перешёл','перешла')} на сторону {C('g')}"
        elif k=='win':
            s=f"{A()} {act('победил')} {B('a')}"
        elif k=='kill':
            s=f"{A()} {act('убил')} {B('a')}"
        elif k=='capture':
            s=f"{A()} {act('взял')} в плен {B('a')}"
        elif k=='spare':
            s=f"{A()} {act('пощадил')} {B('a')}"
        elif k=='wound':
            s=f"{B()} {act('ранил',i=b)} {A('a')}"
        elif k=='release':
            s=(f"{A()} {act('освободил')} {C('a')} из плена" if c else
               f"{A()} {act('вырвался','вырвалась')} из плена")
        elif k=='free':
            s=f"После смерти {B('g')} {A()} {act('вышел','вышла')} на свободу"
        elif k=='ransom':
            if a==hero and self.role(c,hero) in ('брат','сестра','сын','дочь','мать','отец'):
                known.add(c)
                rel={'брат':'брата','сестра':'сестру','сын':'сына','дочь':'дочь','мать':'мать','отец':'отца'}
                s=f"{A()} {act('выкупил')} у {B('g')} {rel[self.role(c,hero)]} {C('a')}"
            else:
                s=f"{A()} {act('выкупил')} {C('a')} у {B('g')}"
        elif k=='bribe':
            s=f"{A()} {act('заплатил')} {B('d')} за свою свободу"
        elif k=='serve':
            s=f"{A()} {act('присягнул')} {B('d',ruler(b))}"
        elif k=='need':
            s=f"У {A('g')} кончались деньги" if q=='ruin' else f"{A()} {act('боялся','боялась')} одиночества"
        elif k=='deny':
            actn=v['request']
            request=dict(ask='дать зерна',serve='принять на службу',borrow='одолжить денег',
                         trade='продать волшебную вещь',marry='заключить брак',
                         ransom='принять выкуп',study='взять в ученики',bribe='отпустить за деньги')[actn]
            s=f"{B('n',ruler(b) if actn in ('ask','serve') else '')} {act('отказался','отказалась',b)} {request}"
            s+=f" для {A('g')}" if actn in ('ransom','marry') else f" {A('a' if actn in ('serve','study','bribe') else 'd')}"
            if actn=='ransom':
                s=f"{B()} {act('отверг','отвергла',b)} выкуп за {C('a')}, предложенный {A('i')}"
            if actn=='marry':
                s=f"{B()} {act('отверг',i=b)} предложение {A('g')} о браке"
        elif k=='rob':
            s=f"{A()} {act('отнял')} у {B('g')} "+coins(v['stolen'])
        elif k=='refund':
            s=f"{A()} {act('отобрал')} у {B('g')} "+coins(v['coins'])
        elif k=='work':
            s=f"{A()} {act('заработал')} ещё "+coins(v['gain'])
        elif k=='borrow':
            s=f"{A()} {act('занял')} у {B('g')} четыре монеты под проценты"
        elif k=='settle':
            s=f"{A()} {act('вернул')} {B('d')} пять монет вместо четырёх"
        elif k=='default':
            s=f"{A()} {act('вынудил')} {B('a')} простить долг"
        elif k=='land':
            s=f"{A()} {act('купил')} землю за "+coins(v['spent'])
        elif k=='trade':
            s=f"{A()} {act('купил')} у {B('g')} {item()}"
        elif k=='take':
            s=f"{A()} {act('отобрал')} у {B('g')} {item()}"
        elif k=='pass':
            s=f"После гибели {B('g')} {A()} {act('получил')} {item()}"
        elif k=='survive':
            s=f"Меч бессмертия спас {A('a')} от гибели"
        elif k=='fame':
            s=f"Поединок принёс славу {A('d')}"
        elif k=='ask':
            s=f"{B('n',ruler(b))} {act('дал',i=b)} {A('d')} зерно из запасов"
        elif k=='buy':
            s=f"{A()} {act('купил')} зерно, чтобы пережить голод"
        elif k=='move':
            s=f"{A()} {act('переселился','переселилась')} туда, где хватало хлеба"
        elif k=='study':
            s=f"{B()} {act('взял',i=b)} {A('a')} в ученики"
        elif k=='marry':
            s=f"{A()} и {B()} поженились"
        elif k=='hunger':
            s=f"В краю «{PLACES[e.loc]}» начался голод"
        elif k=='plague':
            s=f"В краю «{PLACES[e.loc]}» началась чума"
        elif k=='war':
            s=f"{A('n',ruler(a))} {act('объявил')} войну {B('d',ruler(b))} за земли «{PLACES[e.loc]}»"
        elif k=='peace':
            s=f"{A()} и {B()} заключили перемирие"
        elif k=='raid':
            s=f"{A()} {act('напал')} на земли «{PLACES[e.loc]}» и {act('ограбил')} {B('a')}"
        elif k=='conquer':
            s=f"{A()} {act('захватил')} земли «{PLACES[v['site']]}»"
        elif k=='breach':
            s=f"{A()} {act('разрушил')} укрепления и {act('открыл')} проход"
        elif k=='born':
            known.add(c)
            s=f"У {A('g')} и {B('g')} "+act('родился сын','родилась дочь',c)+' '+C()
        elif k=='natural':
            s=f"{A()} {act('умер','умерла')} от "+dict(age='старости',hunger='голода',plague='чумы')[q]
        elif k=='inherit':
            s=f"{A()} {act('получил')} в наследство "+coins(v['coins'])+f" от {B('g')}"
        else:
            raise ValueError(k)
        s=s.rstrip('§').replace('§,',',').replace('§',',')
        return s[0].upper()+s[1:]+'.'

    def render(self,hero,ids,dated=False):
        known=set()
        prev=None
        attempts=set()
        for n in sorted(ids):
            e=self.w.log[n]
            key=e.kind,e.a,e.b,e.c,e.why
            text=self.event(n,hero,known,key in attempts)
            attempts.add(key)
            year=self.w.log[n].t//4
            if not dated and prev is not None and year-prev>=2:
                prefix='Через '+years(year-prev)+' '
                # Сохраняем прописную букву у личного имени.
                first=text.split()[0]
                if first.rstrip(',') not in self.names.values():
                    text=text[0].lower()+text[1:]
                if len(text.split())<=12:
                    text=prefix+text
            prev=year
            yield (n,text)

    def fit(self,c):
        """Держим обе границы, обязательные свидетельства и реальные причины.
        Соседние короткие записи можно объединить. Недостающие не сочиняем."""
        core,optional=c.core,c.optional
        if len(core)>12:
            return ()
        for m in range(min(len(optional),max(0,4-len(core))),len(optional)+1):
            for extra in combinations(optional,m):
                ids=sorted(core+list(extra))
                if len(ids)<4:
                    continue
                cards=[([n],t) for n,t in self.render(c.goal.owner,ids)]
                if any(len(t.split())>15 for ns,t in cards):
                    continue
                while len(cards)>8 or len(cards)%2:
                    merges=[(len((a+' '+b).split()),i) for i,((ns,a),(ms,b))
                            in enumerate(zip(cards,cards[1:])) if len(ns+ms)==2]
                    if not merges:
                        break
                    size,i=min(merges)
                    if size>15:
                        break
                    (ns,a),(ms,b)=cards[i:i+2]
                    cards[i:i+2]=[(ns+ms,a+' '+b)]
                if len(cards) in (4,6,8):
                    ids={i for n in ids for i in (self.w.log[n].a,self.w.log[n].b,self.w.log[n].c) if i}
                    if len(ids)!=len({self.names[i] for i in ids}):
                        return ()
                    return cards
        return ()
