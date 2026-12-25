"""Карточки девятого круга. Только события с записью в журнале."""
from .guild_reader import coins

THEMES={
    'Странности': 'birthright dark night_guard stay_home confess testify',
    'Нелепая магия': 'wish_crown tin_crown turnip drink spellbound curse_pass',
    'Любовь и семья': 'courtship spellbound rival parent_veto obey runaway marriage_offer calculated defy jilted unwed_heir recognized',
    'Тайны и самозванцы': 'alias blackmail silence expose testify',
    'Суд и вера': 'petition verdict sacred order_stop poaching',
    'Живая природа': 'plague_ward'
}
THEMES={k:set(v.split()) for k,v in THEMES.items()}
TALES=set.union(*THEMES.values())


def audit_tales(w):
    protected=set()
    pending=set()
    for e in w.log[1:]:
        k,d=e.kind,e.delta
        if k=='plague':
            assert (e.loc,e.day) not in protected
        if k not in TALES:
            continue
        x=w.p[e.a]
        if d.get('paid'):
            assert d['before'][0]-d['after'][0]==d['paid']==d['after'][1]-d['before'][1]
            assert 0<=min(d['after']) and {d['payer'],d['payee']}=={e.a,e.b}
        if k=='plague_ward':
            assert x.beast=='herd' and (not x.death or x.death>e.id)
            protected.add((e.loc,e.day))
        if k=='drink':
            pending.add(e.id)
        if k=='spellbound':
            pending.remove(d['origin'])
            assert w.log[d['origin']].a==e.a
        if k in ('dark','stay_home','night_guard'):
            assert x.taboo=='alone'
        if k in ('testify','confess'):
            assert x.taboo=='truth'
        if k=='tin_crown':
            assert w.p[e.b].beast=='spirit' and w.log[d['origin']].kind=='wish_crown'
        if k=='alias':
            assert e.a!=e.b and w.log[d['origin']].kind=='kill'
        if k=='curse_pass':
            hit=w.log[d['origin']]
            assert hit.kind=='kill' and (hit.a,hit.b)==(e.a,e.b)
        if k=='unwed_heir':
            assert x.parents==(e.b,e.c)
        if k=='verdict':
            assert w.p[e.c].order and (d['proven'] or not d['paid'])
        if k=='poaching':
            assert w.p[e.b].order and x.faith=='market'


def tale_line(book,e):
    k,d,i,j,c=e.kind,e.delta,e.a,e.b,e.c
    if k not in TALES:
        return
    N=book.name
    x=N(i)
    female=book.w.p[i].female
    def v(m,f=None):
        return (f or m+'а') if female else m
    if k=='drink':
        s=f'{x} {v("выпил")} любовное зелье. Оставалось встретить хоть кого-нибудь'
    elif k=='spellbound':
        s=f'Первой после зелья была встреча с {N(j,"i")}. {x} {v("влюбился","влюбилась")}'
    elif k=='courtship':
        s=f'{x} {v("предложил")} {N(j,"d")} сыграть свадьбу'
    elif k=='rival':
        s=f'{x} и {N(j)} стали соперниками из-за {N(c,"g")}'
    elif k=='parent_veto':
        s=f'{x} {v("запретил")} свадьбу {N(j,"g")} и {N(c,"g")}'
    elif k=='obey':
        s=f'Из-за запрета {N(c,"g")} свадьбу отменили'
    elif k=='runaway':
        s=f'{x} {v("сбежал")} со свадьбы с {N(j,"i")} ради {N(c,"g")}'
    elif k=='marriage_offer':
        s=f'{x} {v("сосчитал")} деньги {N(j,"g")} ещё до свадьбы'
    elif k=='calculated':
        s=f'Для {N(i,"g")} это был брак по расчёту'
    elif k=='defy':
        s=f'{x} и {N(j)} сыграли свадьбу вопреки запрету {N(c,"g")}'
    elif k=='jilted':
        s=f'После свадьбы {x} {v("возненавидел")} {N(j,"a")}'
    elif k=='unwed_heir':
        s=f'{x} {v("родился","родилась")} вне брака. Родители — {N(j)} и {N(c)}'
    elif k=='recognized':
        s=f'Хотя родители не поженились к рождению, {x} {v("получил")} наследство от {N(j,"g")}'
    elif k=='birthright':
        s=f'{x} {v("решил")}, что трон {N(j,"g")} по праву рождения принадлежит именно '+('ей' if female else 'ему')
    elif k=='wish_crown':
        s=f'За все сбережения {x} {v("попросил")} у джинна корону'
    elif k=='tin_crown':
        s=f'Джинн дал {N(i,"d")} жестяную корону. Про королевство разговора не было'
    elif k=='turnip':
        s=f'В короне {x} {v("принял")} репу за скипетр и {v("заплатил")} {coins(d["paid"])}'
    elif k=='dark':
        s=f'{x} {v("отложил")} поход. Ночевать в одиночку было страшнее, чем сражаться'
    elif k=='night_guard':
        s=f'Теперь можно было идти в поход. Рядом будет спать {N(j)}'
    elif k=='stay_home':
        s=f'Спутника не нашлось. {x} {v("отказался","отказалась")} от похода'
    elif k=='plague_ward':
        s=f'Чума обошла край «{book.w.d.PLACES[e.loc]}». Там жил единорог'
    elif k=='sacred':
        s=f'{x} {v("опустил")} оружие. Единорог священен'
    elif k=='order_stop':
        s=f'Орден Белого Рога остановил охоту {N(j,"g")} на единорога'
    elif k=='poaching':
        s=(f'По приговору ордена {x} {v("заплатил")} за охоту {coins(d["paid"])}' if d['paid']
           else f'Орден запретил охоту. Взыскивать с {N(i,"g")} было нечего')
    elif k=='petition':
        s=f'Вместо поединка {x} {v("потребовал")} суда над {N(j,"i")}'
    elif k=='verdict':
        s=(f'Суд обязал {N(j,"a")} выплатить {N(i,"d")} {coins(d["paid"])}' if d['paid']
           else f'Суд признал вину {N(j,"g")}. Взыскивать было нечего' if d['proven']
           else f'Суд оправдал {N(j,"a")}. Одного слуха было мало')
    elif k=='curse_pass':
        s=f'Вместе с победой над {N(j,"i")} {x} {v("получил")} и проклятие жертвы'
    elif k=='confess':
        s=f'{x} не {v("умел")} лгать и {v("признался","призналась")} в убийстве {N(j,"g")}'
    elif k=='alias':
        s=f'Убив {N(c,"a")}, {x} {v("выдал")} себя за {N(j,"a")}'
    elif k=='testify':
        s=f'{x} не {v("умел")} лгать и {v("назвал")} убийцу {N(c,"g")} — {N(j,"a")}'
    elif k=='blackmail':
        s=f'За молчание об убийстве {N(c,"g")} {x} {v("потребовал")} с {N(j,"g")} {coins(d["price"])}'
    elif k=='silence':
        s=f'{x} {v("купил")} молчание {N(j,"g")} за {coins(d["paid"])}'
    elif k=='expose':
        s=f'Не получив денег, {x} {v("выдал")} настоящее имя убийцы — {N(j)}'
    else:
        raise ValueError(k)
    return 12,s


def family_end(book):
    h,N,v,e=book.h,book.name,book.v,book.proof
    if book.a.status=='done':
        return f'{h} и {N(book.foe)} поженились'
    if book.a.status=='lost':
        if book.c.delta.get('married'):
            return f'Но у {N(book.foe,"g")} уже '+('была жена' if book.w.p[book.c.delta['married']].female else 'был муж')
        return f'Свадьба состоялась, но {h} и {N(book.foe)} парой не стали'
    if book.a.status=='gone':
        return f'{N(book.foe)} {v("умер",book.foe)} до свадьбы'
    if book.a.status=='cancelled':
        if e.kind in ('runaway','obey'):
            return tale_line(book,e)[1]
        return f'До свадьбы {h} и {N(book.foe)} так и не дошли'


def family_after(book):
    d=book.tail.delta
    if not d['alive']:
        return
    if d['together']:
        return (f'У супругов родился ребёнок' if d['shared']==1 else f'У супругов теперь детей — {d["shared"]}' if d['shared']
                else f'{book.h} и {book.name(book.foe)} остались вместе')
    if not d['partner_alive']:
        return f'К концу наблюдения {book.name(book.foe,"g")} уже нет в живых'
    if d['partner']:
        return f'К тому времени {book.name(book.foe)} и {book.name(d["partner"])} состояли в браке'
    return f'К тому времени {book.name(book.foe)} '+('была свободна' if book.w.p[book.foe].female else 'был свободен')
