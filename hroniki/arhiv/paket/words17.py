"""One Russian vocabulary per event kind. Takes facts and visible context only."""
import re
from .incidents import who as N, verb
from .anatomy import GIFTS
from .forms import SHAPES
from .russian import years,form
from .compress16 import inflect,interval,TOKEN

KIN={'мать':'матери','дочь':'дочери','жену':'жены','сестру':'сестры'}
NOM={'отца':'отец','мать':'мать','сына':'сын','дочь':'дочь','жену':'жена',
     'мужа':'муж','брата':'брат','сестру':'сестра'}
ORD=['','впервые','во второй раз','в третий раз','в четвёртый раз','в пятый раз']
LOSS={'sight':'зрение','hand':'руку','magic':'дар колдовать'}


class Voice:
    def __init__(self,editor,ids,hero,cast):
        self.ed=editor
        self.j=editor.j
        self.g=editor.graph
        self.p=self.j.w.p
        self.h=hero
        self.visible=set(ids)
        self.events=[self.j.log[i] for i in ids]
        self.cast=set(cast)
        self.extra=set()
        self.scars={}
        self.conditions=set()

    def cite(self,e):
        if e:
            self.extra.add(e.id)
        return e

    def before(self,e,*roles):
        return self.cite(self.g.before(e,*roles))

    def sex(self,i,m,f):
        return f if self.p[i].female else m

    def v(self,i,s):
        if self.p[i].female:
            irr={'умер':'умерла','погиб':'погибла','нашёл':'нашла','вышел':'вышла',
                 'спас':'спасла','перешёл':'перешла','увидел':'увидела','поклялся':'поклялась',
                 'смог':'смогла','вырос':'выросла','привёл':'привела'}
            if s in irr:
                return irr[s]
        return verb(self.j.w,i,s)

    def kin(self,i,j,e):
        return self.j.kin(i,j,e)

    def name(self,i,case='n',of=None):
        if i in self.cast or self.p[i].beast:
            return N(i,case)
        k=self.kin(i,of or self.h,self.e)
        if k and case in ('a','n','g'):
            return {'n':NOM[k],'a':k,'g':KIN.get(k,k)}[case]
        return form(self.j.roles[i],case)

    def relative(self,i,j,e):
        k=self.kin(i,j,e)
        return (k+' ' if k and i in self.cast else '')+self.name(i,'a',j)

    def prior(self,k,*actors):
        return next((x for x in reversed(self.events) if x.id<self.e.id and x.kind==k
                     and (x.a,x.b,x.c)[:len(actors)]==actors),None)

    def gear(self,e):
        name=e.delta['gear']
        title=e.delta['title']
        if e.delta['slot']=='weapon' and title and not title[-1].isdigit():
            name+=' «'+title+'»'
        return name

    def line(self,e):
        self.e=e
        a,b,c,k,d,q,h=e.a,e.b,e.c,e.kind,e.delta,e.why,self.h
        n,v,s=self.name,self.v,self.sex
        x=n(a) if a else ''
        y=n(b) if b else ''
        V=lambda word:v(a,word)
        if k=='natural':
            role=self.kin(a,h,e)
            why={'age':'от старости','plague':'от чумы','hunger':'от голода'}.get(q,'')
            if role:
                return f'У {n(h,"g")} {V("умер")} {NOM[role]} — {x}'
            return f'{x} {V("умер")} {why}'
        if k=='vow':
            feat=d.get('feat')
            if q=='avenge':
                news=self.before(e,'cause')
                if news and news.why=='letter':
                    return f'Получив письмо о гибели {KIN.get(self.kin(c,a,e),self.kin(c,a,e)) or n(c,"g")}, {x} {V("поклялся")} отомстить {n(b,"d")}'
                return f'{x} {V("поклялся")} отомстить {n(b,"d")} за {self.relative(c,a,e)}'
            if q=='save':
                return f'{x} {V("поклялся")} вернуть домой {self.relative(c,a,e)}'
            if feat=='underworld':
                return f'{x} {V("решился")} спуститься в царство мёртвых за душой {n(b,"g")}'
            if feat=='seal':
                own=self.prior('gate_open',a)
                return f'{x} {V("решил")} запечатать врата'+(f', которые {s(a,"сам","сама")} {V("открыл")}' if own else ' изнутри')
            if q=='explore':
                return f'{x} {V("отправился")} на поиски сокровищ в древние руины'
            if q=='revolt':
                return f'{x} {V("решил")} свергнуть {n(b,"a")}'
            if q=='hunt':
                return f'{x} {V("поклялся")} убить чудовище'
        if k=='soul_return':
            if d['feat']=='souls':
                vow=self.before(e,'vow')
                win=self.cite(self.ed.child(vow,'epic_win','vow'))
                count=win.delta['count'] if win else 0
                if count>1:
                    return f'{x} {V("вырвал")} из рук дьявола {count} пленённых душ. Среди них была и душа {n(b,"g")}'
                return f'{x} {V("освободил")} душу {n(b,"g")} из рук дьявола'
            return f'{x} {V("вернул")} душу {n(b,"g")} в мир живых'
        if k=='maim':
            key=d['loss']
            self.scars.setdefault(a,set()).add(key)
            cause=self.before(e,'cause')
            if 'trouble' in d:
                return self.trouble(e)
            if cause and cause.kind=='wound':
                act=self.before(self.before(cause,'result'),'contest')
                count=len(self.ed.attempts(act)) if act else 1
                fight='во второй схватке' if count==2 else 'в бою'
                return f'После ранения {fight} с {n(cause.b,"i")} {x} {V("потерял")} {LOSS[key]}'
            when='Ценой возвращения души' if cause and cause.kind=='epic_oath' else ''
            if when:
                return f'За это {x} {V("отдал")} {LOSS[key]}'
            if cause and cause.kind=='collect_sight':
                return f'Когда истёк год, дьявол забрал у {n(a,"g")} {LOSS[key]}'
            return f'{x} {V("потерял")} {LOSS[key]}'
        if k=='vault_open':
            return f'В сокровищнице {x} {V("нашёл")} реликвию «{d["artifact"]}»'
        if k=='gate_open':
            return (f'Вскрыв сокровищницу, {x} {V("открыл")}' if not self.prior('vault_open',a)
                    else 'Вслед за дверью сокровищницы открылись')+' врата в царство мёртвых'
        if k=='fiend':
            return 'Через врата в мир живых хлынули бесы'
        if k=='soul_taken':
            return f'Дьявол завладел душой {n(b,"g")}'
        if k=='epic_oath':
            return f'{x} всё же {V("переступил")} порог царства мёртвых'
        if k=='sealed_inside':
            return f'{x} {V("запечатал")} врата изнутри и {V("погиб")} по ту сторону'
        if k=='seed_riot':
            return 'В краю вспыхнул голодный бунт'
        if k=='birthright':
            return f'{x} {V("считал")} престол своим по праву рождения'
        if k=='crown':
            return f'Престол достался {n(a,"d")}'
        if k=='pact':
            price=d.get('price_name','зрение')
            return f'За год нечеловеческой силы {x} {V("пообещал")} дьяволу {price}'
        if k=='drink':
            return f'{x} {V("выпил")} приворотное зелье'
        if k=='spellbound':
            return f'Первым {x} {V("встретил")} {n(b,"a")} и тут же {V("влюбился")}'
        if k=='organ_taken':
            return f'{x} {V("добыл")} {GIFTS[d["species"]].name}'
        if k=='organ_sale':
            gift=GIFTS[d['species']]
            taken=self.before(e,'origin')
            first=self.prior('kill',b)
            if taken and first and taken.b!=first.b and d['species']=='spider' and self.p[first.b].beast=='spider':
                return f'{y} {v(b,"купил")} у {n(a,"g")} железу другого паука'
            if h==a:
                return f'{x} {V("продал")} {n(b,"d")} {gift.name}'
            return f'{y} {v(b,"купил")} у {n(a,"g")} {gift.name}'
        if k=='organ_graft':
            part=GIFTS[d['species']].name
            sale=self.before(e,'origin')
            if sale and sale.kind=='organ_sale' and sale.id in self.visible:
                part={'spider':'эту железу','troll':'костный мозг','basilisk':'этот глаз'}.get(d['species'],'это сердце')
            return f'{y} {v(b,"пересадил")} {n(a,"d")} {part}'
        if k=='organ_price':
            return f'Пересадка дала {n(a,"d")} {GIFTS[d["species"]].effect}, но стоила части знаний о ремесле'
        if k=='form_change':
            return f'{x} {V("превратился")} в '+dict(spider='гигантского паука',basilisk='василиска',troll='тролля',hoard='дракона',firebird='жар-птицу',lich='лича')[q]
        if k=='form_mercy':
            return f'Узнав {n(b,"a")}, {x} {V("отказался")} от нападения'
        if k in ('form_still','form_take'):
            epithet='' if self.prior('form_change',a) else f', {s(a,"ставший","ставшая")} {SHAPES[q].title},'
            if q=='spider':
                return f'{x}{epithet} {V("опутал")} {n(b,"a")} паутиной на три месяца'
            if q=='basilisk':
                return f'{x}{epithet} одним взглядом {V("обратил")} {n(b,"a")} в камень на полгода'
            return f'{x}{epithet} {V("ограбил")} {n(b,"a")}'
        if k=='attack':
            tries=self.ed.attempts(e)
            self.extra.update(x.id for x in tries)
            motive=self.before(e,'motive')
            attempt=ORD[len(tries)] if 1<len(tries)<len(ORD) else 'снова' if len(tries)>1 else ''
            blind=s(a,'слепой ','слепая ') if 'sight' in self.scars.get(a,()) else ''
            start=blind+x+(' '+attempt if attempt else '')
            if q=='save':
                return f'{start} {V("пошёл") if not self.p[a].female else "пошла"} спасать {self.relative(c,a,e)}'
            if q=='avenge':
                obj=self.kin(c,a,e) or n(c,"a")
                return f'Чтобы отомстить за {obj}, {start} {V("напал")} на {n(b,"a")}'
            if q in ('hunt','recover'):
                vow=self.before(e,'vow')
                if not motive and vow and vow.delta.get('feat')=='necromancer':
                    call=self.before(vow,'cause')
                    origin=self.before(call,'origin')
                    if origin and origin.kind=='dead_rise' and origin.a==b:
                        return f'Чтобы остановить войско мёртвых, {start} {V("вызвал")} {n(b,"a")} на бой'
                if motive and motive.kind=='form_still' and not attempt and e.t==motive.delta['until']:
                    start='Освободившись, '+start
                return f'{start} {V("вышел")} на охоту за {n(b,"i")}'
            return f'{start} {V("напал")} на {n(b,"a")}'
        if k=='aid':
            graft=self.prior('organ_graft',c,a)
            if graft:
                return f'Против {n(c,"g")} {V("выступил")} и {x}, {s(a,"сделавший","сделавшая")} пересадку'
            return f'{x} {V("пришёл") if not self.p[a].female else "пришла"} на помощь {n(b,"d")}'
        if k=='turn':
            return f'Когда {y} {v(b,"вступил")} в бой, {x} {V("перешёл")} на сторону противника'
        if k=='win':
            spirit=self.before(e,'spirit')
            if spirit and spirit.a==h and spirit.id in self.visible:
                dead=self.before(spirit,'dead')
                kin=self.kin(spirit.b,h,dead) if dead else ''
                role=KIN.get(kin,kin) or n(spirit.b,'g')
                help_=any(self.j.log[i].b==h and self.j.log[i].kind=='aid' for i,t in e.refs.items() if t=='support')
                line=f'В бою {n(h,"d")} '+('помогли спутники и ' if help_ and sum(t=="support" and self.j.log[i].b==h for i,t in e.refs.items())>1 else
                    'помогли '+s(next(self.j.log[i].a for i,t in e.refs.items() if t=='support' and self.j.log[i].b==h and self.j.log[i].kind=='aid'),'спутник','спутница')+' и ' if help_ else 'помог ')+f'дух {role}'
                return line+(f', но верх {V("взял")} {x}' if b==h else '')
            if self.prior('pact',h) and 'pact' in e.refs.values():
                if b==h:
                    return f'Даже с силой дьявола {y} не {v(b,"смог")} одолеть {n(a,"a")}'
                return f'С дьявольской силой {x} {V("одолел")} {n(b,"a")}'
            return f'{x} {V("одолел")} {n(b,"a")}'
        if k=='capture':
            act=self.before(self.before(e,'result'),'contest')
            if act and act.a==b and act.why=='save' and act.c in self.cast:
                return f'{y} {v(b,"попытался")} спасти {n(act.c,"a")} и {s(b,"сам","сама")} {v(b,"попал")} в плен к {n(a,"d")}'
            if act and act.a==b and act.why=='hunt':
                return f'На охоте за {n(a,"i")} {y} {v(b,"попал")} к {s(a,"нему","ней")} в плен'
            return f'{x} {V("взял")} в плен {n(b,"a")}' if a in self.cast else f'{y} {v(b,"попал")} в плен'
        if k=='wound':
            return f'В бою {y} {v(b,"ранил")} {n(a,"a")}'
        if k=='spare':
            return f'В следующей схватке {x} {V("пощадил")} {n(b,"a")}'
        if k in ('ransom','release','free'):
            i=d['free']
            free=self.relative(i,a,e) if a in self.cast else n(i,'a')
            if a not in self.cast and not self.kin(a,i,e):
                return f'За {n(i,"a")} внесли выкуп' if k=='ransom' else f'{n(i)} вновь на свободе'
            prefix=''
            if self.prior('pact',h) and a!=h:
                prefix='А '
            return f'{prefix}{x} {V("выкупил" if k=="ransom" else "освободил")} {free} из плена'
        if k=='kill':
            if q=='shield':
                return f'Удар, предназначенный предводителю, стоил {n(b,"d")} жизни'
            graft=self.prior('organ_graft',b,a)
            if graft:
                return f'{x} {V("убил")} {n(b,"a")} — {s(b,"того, кого","ту, кого")} {s(a,"сам","сама")} {V("превратил")} в чудовище'
            sale=self.prior('organ_sale',b,a)
            if sale:
                return f'{x} {V("убил")} {n(b,"a")} — {s(b,"того, кто","ту, что")} {v(b,"продал")} {s(a,"ему","ей")} {GIFTS[sale.delta["species"]].name}'
            sale=self.prior('organ_sale',a,b)
            if sale:
                return f'{x} {V("убил")} {n(b,"a")} — {s(b,"того, кому","ту, которой")} {V("продал")} {GIFTS[sale.delta["species"]].name}'
            return f'{x} {V("убил")} {n(b,"a")}'
        if k=='news':
            if q=='witness':
                self.before(e,'report')
                obj=self.kin(c,a,e)
                family=f'{s(a,"его","её")} {obj} {n(c,"a")}' if obj else n(c,"a")
                return f'{x} {s(a,"сам","сама")} {V("увидел")}, как {y} {v(b,"убил")} {family}'
            return f'{x} {V("узнал")} о гибели {n(c,"g")}'
        if k=='hex':
            if 'trouble' in d:
                return self.trouble(e)
            return f'На {n(a,"a")} '+('и всю округу ' if q=='cursed_land' else '')+'легло проклятие'
        if k=='curse_pass':
            if self.prior('curse_pass',b):
                return f'Проклятие вернулось в семью. Теперь оно легло на {n(a,"a")}'
            return f'Вместе с победой {x} {V("унаследовал")} проклятие {n(b,"g")}'

        if k=='relic_mark':
            gear=self.gear(e)
            return f'За этот подвиг {gear} {n(a,"g")} '+('окрепла' if gear in ('кольчуга','мантия') else 'окрепли' if gear=='латы' else 'стало сильнее' if gear.startswith('копьё') else 'стал сильнее')
        if k=='relic_will':
            mark=self.before(e,'previous')
            cause=self.before(mark,'cause')
            if cause and cause.kind=='release':
                kin=self.kin(cause.delta['free'],a,cause)
                gear=self.gear(mark)
                return f'Смертельный удар приняли на себя латы' if gear=='латы' else f'Удар приняла на себя та самая {gear}, что окрепла после спасения {KIN.get(kin,kin) or n(cause.delta["free"],"g")}'
            gear=self.gear(e)
            return f'Жизнь {n(a,"d")} {"спасло" if gear.startswith("копьё") else "спас"} {gear}. Силу оружию дала победа над первым чудовищем'
        if k=='legend_origin':
            deed=self.before(e,'origin')
            if deed.kind=='kill':
                return 'Об этой победе сложили песню'
            return f'О подвиге {n(a,"g")} сложили песню'
        if k=='legend_rescue':
            deed=self.cite(self.j.log[d['fact']])
            memory=f'о том, как {s(a,"он сам","она сама")} {V("убил")} {n(deed.b,"a")}' if deed.kind=='kill' else f'о возвращении души {n(deed.b,"g")}'
            return f'От смерти {n(a,"a")} спасла песня {memory}. Её всё ещё помнили'
        if k=='join':
            return f'{y} {v(b,"вступил")} в отряд {n(a,"g")}'
        if k=='sacrifice':
            return f'В бою {y} {v(b,"закрыл")} {n(a,"a")} собой'
        if k in ('dead_rise','bind_body'):
            title=s(a,'Некромант','Некромантка')
            for_whom=n(b,'a') if b in self.cast else 'ещё одного бойца'
            return f'{title} {x} {V("поднял")} из могилы {for_whom}'+(' для своего войска' if k=='dead_rise' else f' и {V("заставил")} служить себе')
        if k in ('recognition','recoil'):
            dead=self.before(self.before(e,'identity'),'dead')
            who=self.kin(a,b,dead or e)
            if q=='legion':
                return f'Среди живых {x} {V("узнал")} {self.relative(b,a,dead or e)}. {s(b,"Тот","Та")} в ужасе {v(b,"отшатнулся")}'
            line=f'{y} {v(b,"узнал")} в {s(a,"мертвеце","покойнице")} {who or n(a,"a")}'
            return line+(f' и в ужасе {v(b,"отшатнулся")}' if k=='recoil' else '')
        if k=='leave_legion':
            return f'После этой встречи {x} {V("покинул")} войско мёртвых'
        if k in ('magic_work','magic_shift','magic_forge','old_help'):
            work=self.before(e,'evidence') if k=='old_help' else e
            i,t=(a,b) if k=='old_help' else (b,c)
            need=self.before(work,'need')
            if work.why=='mend':
                return f'{n(i)} {v(i,"вылечил")} {n(t,"a")}'
            if work.why=='dispel':
                return f'{n(i)} {v(i,"снял")} порчу с {n(t,"g")}'
            if work.why=='forge':
                return f'{n(i)} {v(i,"выковал")} меч для {n(t,"g")}'
            when='Во время войны ' if need and need.kind=='war' else ''
            if self.prior('reject_aid',i,t):
                return f'Но {when.lower()}на защиту {n(t,"g")} {v(i,"встал")} именно {n(i)}'
            return f'{when}{n(i)} {v(i,"взял")} под защиту {n(t,"a")}'
        if k=='ask_rest':
            dead=self.before(self.before(e,'identity'),'dead')
            return f'{x} {V("попросил")} {n(c,"a")} отпустить {self.kin(b,a,dead or e) or n(b,"a")} на покой'
        if k=='village_plea':
            work=self.before(e,'evidence')
            debt={'guard':'за защиту','mend':'за исцеление','forge':'за меч','dispel':'за снятую порчу'}[work.why]
            return f'А {x} в благодарность {debt} {V("попросил")} оставить {n(b,"a")} в деревне'
        if k=='rest_granted':
            return f'{x} {V("уступил")} {n(c,"d")} и {V("снял")} заклятие'
        if k=='unbound':
            if q=='rest':
                return f'{n(b,"a")} похоронили. Так {n(h)} {v(h,"лишился")} {s(b,"своего защитника","своей защитницы")}'
            return f'Со смертью {n(a,"g")} кончилась и посмертная служба {n(b,"g")}'
        if k=='keep_bound':
            return f'{x} {V("отказал")} {n(c,"d")}. {y} {v(b,"остался")} на службе'
        if k=='reject_aid':
            return f'{y} {v(b,"отказался")} от '+('лечения' if d['job']=='mend' else 'защиты')+f'. Даже теперь {s(b,"он","она")} {v(b,"боялся")} {n(a,"g")}'
        if k=='law_strike':
            return f'{y} {v(b,"отказался")} работать дальше, пока за труд не заплатят {n(c,"d")}'
        if k=='law_wage':
            return f'{n(c)} {v(c,"просил")} вернуть {n(b,"a")} в могилу. Вместо этого {x} {V("отдал")} {n(c,"d")} заработок {n(b,"g")}'
        if k=='peril' and q=='stone':
            return f'Взгляд василиска обратил {n(b,"a")} в камень'
        return self.more(e)

    def more(self,e):
        raise ValueError((e.id,e.kind,e.why))


def tell(editor,ids,hero,cast,voice=Voice):
    t=voice(editor,ids,hero,cast)
    seen=set()
    cards=[]
    for e in t.events:
        t.extra=set()
        raw=t.line(e)
        if cards:
            prev=t.j.log[cards[-1]['id']]
            gap=(e.day-prev.day)//360
            if gap>=2 and not re.search(r'^(Через |Спустя |Когда |После |За год |Вместе |На |От |В бою |В следующей |Среди |Даже |Лишь |А )',raw):
                if not raw.startswith('@'):
                    raw=raw[:1].lower()+raw[1:]
                raw=f'{years(gap)} спустя '+raw
            if 0<e.day-prev.day<=7 and prev.kind=='win' and e.kind=='release' and e.a!=prev.a:
                days=e.day-prev.day
                raw=f'Через {days} '+('день' if days==1 else 'дня' if days<5 else 'дней')+' '+raw.removeprefix('А ')
        raw=re.sub(r'\b(\d{1,2}) (года|год|лет|день|дня|дней|душ|пленённых)\b',interval,raw)
        text,mentions=inflect(t.j,raw,seen)
        cards.append(dict(id=e.id,year=e.day//360+1,text=text,mentions=mentions,
                          sources=sorted({e.id,*t.extra})))
    assert 1<=len(cards)<=12 and len(seen)<=4 and hero in seen,(hero,seen,ids)
    cards[0]['frame']='opening'
    cards[-1]['frame']='epilogue'
    return dict(hero=hero,hero_name=t.j.names[hero],cards=cards,people=sorted(seen),
                plot=ids,closing=ids[-1:],intro=cards[0]['text'],opening_card=True)

