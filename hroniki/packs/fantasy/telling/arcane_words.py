"""Язык карточек и проверка первичных фактов о магической работе."""
from collections import Counter
from ..data.arts import JOBS, fits, potential, Offer

WORK={'magic_shift','magic_work','magic_forge','magic_rescue'}
EVENTS=WORK|{'unbound','bind_body'}
TOOLS=dict(flame='огнём',rime='холодом',runes='рунами',wind='ветром',spring='чарами жизни',
           force='чарами силы',pact='силой дьявола',dragon='с помощью дракончика',ghost='с помощью духа',
           wing='на ковре',power='молотом грома',bread='скатертью изобилия',truth='зеркалом правды',
           ward='амулетом',curse='холодом проклятия',gold='с помощью золотого гуся',life='мечом бессмертия',
           blade='легендарным мечом',lore='с помощью реликвии',path='с помощью реликвии',
           might='силой реликвии',blessing='с помощью святыни')
FROM=dict(remedy='из лечебницы',key='из мастерской',farm='с пашни',mine='из шахты',forge='из кузницы',guard='из караула',mend='из лазарета',
          dispel='после снятия порчи',thaw='после оттепели',preserve='из амбара',repair='со стройки',
          rescue='с разборки завала',supply='из обоза',feed='с раздачи еды')


def arcane_line(book,e):
    if e.kind not in EVENTS:
        return
    d,N,v=e.delta,book.name,book.v
    if e.kind=='bind_body':
        return 11,f'{N(e.a)} {v("поднял",e.a)} из могилы {N(e.b,"a")}. Ремесло осталось в памяти'
    if e.kind=='unbound':
        if d.get('freed'):
            return 10,f'{N(e.b)} больше не служит некроманту'
        if e.why=='rest':
            return 10,f'Останки {N(e.b,"g")} вернули в могилу'
        return 10,(f'Душа {N(e.b,"g")} обрела свободу, тело обратилось в прах' if e.why=='soul'
                   else f'Со смертью {N(e.a,"g")} тело {N(e.b,"g")} рассыпалось в прах')
    team=d['team']
    lead=team[0]
    i=lead['worker']
    target=e.c
    kind=lead['kind']
    if kind=='ice':
        return 7,'Лёд великана помог сохранить зерно в амбаре'
    a=N(i)
    if kind=='dead':
        a=('Покойная ' if book.w.p[i].female else 'Покойный ')+a
    if len(team)==2:
        other=team[1]
        a+=' и '+N(other['worker'])
    elif kind in TOOLS:
        a+=' '+TOOLS[kind]
    def action(word):
        return word+'и' if len(team)>1 else v(word,i)
    obj=N(target,'a') if target else ''
    phrase=dict(farm=('вспахал','поле'),mine=('добыл','руду для кузницы'),
                forge=('выковал',f'меч для {N(target,"g")}' if target else 'меч'),
                guard=('взял',f'под защиту {obj}'),mend=('вылечил',obj),
                dispel=('снял',f'порчу с {N(target,"g")}' if target else 'порчу'),
                thaw=('растопил','вечный лёд'),preserve=('спас','зерно от порчи'),
                repair=('восстановил','стены'),rescue=('разобрал','завал'),
                supply=('снарядил','обоз с зерном'),feed=('накормил',obj))
    verb,tail=phrase[e.why]
    if e.why=='preserve' and len(team)>1:
        word='спасли'
    elif e.why=='preserve' and book.w.p[i].female:
        word='спасла'
    else:
        word=action(verb)
    if lead['old'] and lead['old']!=e.why and len(team)==1:
        previous=FROM[lead['old']]
        if previous.startswith('после'):
            return 10,f'{previous.capitalize()} {a.lower().split()[0]} {N(i)} {word} {tail}'
        return 10,f'{a} {v("вернулся",i) if not book.w.p[i].female else "вернулась"} {previous} и {word} {tail}'
    if e.why=='forge' and len(team)==2:
        smith,heat=sorted(team,key=lambda t:-t['powers'].get('forging',0))
        i=smith['worker']
        name=N(i)
        if smith['kind']=='dead':
            name=('Покойная ' if book.w.p[i].female else 'Покойный ')+name
        return 10,f'{N(heat["worker"])} {v("дал",heat["worker"])} жар. {name} {v("выковал",i)} {tail}'
    return 9,f'{a} {word} {tail}'


def audit_arts(w):
    raised={}
    used=set()
    until=Counter()
    crops=Counter()
    rows={}
    for e in w.log[1:]:
        d=e.delta
        if e.kind=='bind_body':
            x=w.p[e.b]
            assert e.b not in used and x.death in e.refs and w.log[x.death].loc==e.loc
            assert d['trade']==x.career.trade and d['rank']==x.career.rank
            assert d['cost']==w.d.JOB_PAY
            raised[e.b]=e
            used.add(e.b)
        if e.kind=='dead_rise':
            assert e.b not in used
            used.add(e.b)
        if e.kind=='unbound':
            assert raised.pop(e.b).id in e.refs
        if e.kind=='harvest_balance':
            assert d['magic']==crops.pop(e.loc,0)
            assert d['spoil']==d['brought']//(10 if 'storage' in e.refs.values() else 5)
        if e.kind=='make' and e.c:
            assert raised[e.c].a==e.a and until[e.c]<=e.day
            rows[e.c]='forge' if e.why=='blade' else e.why
            until[e.c]=d['until']
        if e.kind not in WORK:
            continue
        assert e.why in JOBS and e.why in d['alternatives']
        assert fits(e.why,d['powers'])
        if e.why=='farm':
            crops[e.loc]+=d['gain']
        team=d['team']
        assert 1<=len(team)<=2
        assert sum(z.get('paid',0) for z in team)+d.get('supplies',0)==d['price']
        base={'heat':2} if e.why=='forge' and e.loc in w.d.STATIONS['forging'] else {}
        assert potential([Offer(z['worker'],z['owner'],z['kind'],z['powers']) for z in team],base)==d['powers']
        for z in team:
            i=z['worker']
            assert until[i]<=e.day
            until[i]=e.day+(90 if z['kind'] in ('dead','hand') else 360)
            if z['kind']=='dead':
                start=raised[i]
                assert start.a==z['owner'] and start.id==z['source'] and start.loc==e.loc
                assert not z['wage'] and (not w.p[start.a].death or w.p[start.a].death>e.id)
                assert z['old']==rows.get(i,'')
                rows[i]=e.why
                assert z['powers']=={'force':start.delta['force'],start.delta['trade']:start.delta['rank']}
    assert set(raised)==set(w.risen)
    assert not set(raised).intersection(w.legion) and not set(raised).intersection(w.saved_souls)
    assert crops==w.fertility and not w.hits['dead_plough'] and not w.hits['sow_spell']
