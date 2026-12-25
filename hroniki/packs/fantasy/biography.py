"""Поиск от клятвы. Идём только по её решениям, результатам и свидетельствам."""
from .russian import form
from .guild_reader import coins
from .lives import VIOLENT
from .chapters import extensions

PERIL=dict(tribute='После поборов',freeze='Когда вымерзли посевы',web='Когда паутина закрыла дорогу',
           hide='После исчезновения тропы',stone='После окаменения земляка',bite='После укуса упыря',
           toll='После поборов на мосту',detour='После объезда моста',sleep='После сонных чар',
           lost_path='Когда путники сбились с дороги')
LINKS={'decision','vow','road','arrival','contest','support','blow','result','release','dead','cause',
       'report','peril','rescue','sacrifice','escort','battle','victory','split','company','promise',
       'cell','chain','bounty','task','visit','origin'}
FOLLOW={'attack','aid','turn','win','kill','prize','thaw','survive','capture','release','wound','spare',
        'free','bribe','ransom','deny','work','land','crown','depart','miss','no_trip','arrive','leg',
        'inherit','pass','revive','dispel','rest','reflect','peril','shelter','share','sacrifice','succession'}


def trace(r,a):
    w=r.w
    extra=extensions(w.stage)[0]
    ids=set([a.vow,a.cause,*a.history])
    g=a.goal
    if g:
        ids.update(n for n in [g.start,g.first,g.last,g.end] if n and n<=a.end)
    # Причины включают и реальное преступление за слухом, и бой, приведший в плен.
    stack=list(ids)
    while stack:
        e=w.log[stack.pop()]
        for n,why in e.refs.items():
            if (why in LINKS or e.kind=='reckoning') and n not in ids:
                ids.add(n)
                stack.append(n)
    stack=[n for n in ids if a.vow<=n<a.after]
    while stack:
        n=stack.pop()
        for e in r.by_origin[n]:
            if (e.id not in ids and e.id<=a.after and (e.kind in FOLLOW or e.kind in extra) and
                    e.refs[n] in LINKS and e.refs[n] not in ('cause','cell','task','report','chain','visit','company','promise')):
                ids.add(e.id)
                stack.append(e.id)
    return [w.log[n] for n in sorted(ids)]


def purse(n):
    return coins(n).replace(' монету',' монета')


def duration(days):
    number=days%100
    word='дней' if 11<=number<=14 else {1:'день',2:'дня',3:'дня',4:'дня'}.get(days%10,'дней')
    return f'{days} {word}'


class Book:
    def __init__(self,r,a):
        self.r,self.a,self.w=r,a,r.w
        self.events=trace(r,a)
        self.named={}
        self.hero=a.owner
        self.h=self.name(a.owner)
        self.vow=self.w.log[a.vow]
        self.c=self.w.log[a.cause]
        self.k=a.key
        self.g=a.goal
        self.foe=self.g.b if self.g else 0
        self.z=self.g.c if self.g else 0
        self.proof=self.w.log[next((i for i,t in self.w.log[a.end].refs.items() if t=='result'),a.end)]
        self.tail=self.w.log[a.after]
        self.cards=[]

    def name(self,i,case='n'):
        if not i:
            return 'кто-то'
        w=self.w
        role=self.r.role(i,0)
        if w.p[i].beast:
            return form(role,case)
        s=self.r.names[i]
        if i not in self.named and len(self.named)<4 and s not in self.named.values():
            self.named[i]=s
        return form(self.named.get(i,role),case)

    def v(self,word,i=None):
        if not self.w.p[i or self.hero].female:
            return word
        return {'достиг':'достигла','спас':'спасла','погиб':'погибла','умер':'умерла',
                'ушёл':'ушла','провёл':'провела','привёл':'привела','перешёл':'перешла',
                'нашёл':'нашла','смог':'смогла','отказался':'отказалась'}.get(word,word+'а')

    def intro(self):
        c,h,v,N,k=self.c,self.h,self.v,self.name,self.k
        if k=='epic':
            from .epics import epic_intro
            return epic_intro(self)
        if c.kind=='seed_riot':
            return f'Обвинив правителя в голоде, {h} {v("мечтал")} свергнуть {N(self.foe,"a")}'
        if k=='family':
            if c.kind=='spellbound':
                first='первой встретилась' if self.w.p[self.foe].female else 'первым встретился'
                return f'После любовного зелья {first} {N(self.foe)}. С тех пор {h} {v("мечтал")} о свадьбе'
            cause='Прельстившись богатством,' if c.delta.get('calculation') else 'Влюбившись,'
            return f'{cause} {h} {v("мечтал")} сыграть свадьбу с {N(self.foe,"i")}'
        if c.kind=='birthright':
            return f'Веря в своё право на трон, {h} {v("мечтал")} свергнуть {N(self.foe,"a")}'
        if self.w.stage>=4:
            from .bonds import social_intro
            social=social_intro(self)
            if social:
                return social
        if k=='explore':
            from .ruins import adventure_intro
            return adventure_intro(self)
        if k=='hunt':
            bad=next((e for e in reversed(self.events) if e.kind=='peril' and e.id<=c.id),c)
            cause=PERIL.get(bad.why,'После нападения')
            if c.kind=='form_challenge':
                cause={'hoard':'Лишившись золота,','troll':'После поборов','basilisk':'После проклятия',
                       'spider':'Запутавшись в паутине,'}.get(c.why,cause)
            want='одолеть '+N(self.foe,'a')
        elif k=='save':
            kin=self.r.role(self.z,self.hero)
            label=kin+' ' if kin in ('сын','дочь','брат','сестра','отец','мать') else ''
            cause=f'{label}{N(self.z)} в плену у {N(self.foe,"g")}.'
            want='освободить '+N(self.z,'a')
        elif k=='escape':
            cause=f'{N(self.foe)} {v("взял",self.foe)} {N(self.hero,"a")} в плен.'
            want='вернуть свободу'
        elif k=='avenge':
            cause='После предательства' if self.z==self.hero else f'Узнав о гибели {N(self.z,"g")},'
            want='отомстить '+N(self.foe,'d')
        elif k=='revolt':
            cause='После отказа в службе' if c.delta.get('request')=='serve' else 'После отказа правителя'
            want='свергнуть '+N(self.foe,'a')
        elif k=='rich':
            cause,want='Оставшись с пустым кошельком,','купить землю'
        elif k=='grain':
            cause={'plague':'После мора','treat':'После исцеления'}.get(c.kind,'Пережив неурожай,')
            want='запасти зерно на голодный год'
        else:
            cause=f'Достигнув {c.delta["rank"]}-го уровня,'
            want='довести мастерство до сотни'
        if cause.startswith('Когда'):
            cause+=','
        if c.kind=='legacy' or c.kind=='succession':
            cause='В память о погибшем предшественнике'
        title=self.r.role(self.hero,0)
        lead=f'{title} {h}' if not cause.endswith('.') else h
        return f'{cause} {lead} {v("мечтал")} {want}'

    def middle(self,e):
        for line in extensions(self.w.stage)[1]:
            pair=line(self,e)
            if pair:
                return pair
        d,k,i,j=e.delta,e.kind,e.a,e.b
        N,v,h=self.name,self.v,self.h
        if k=='choice':
            act=d['action']
            if act=='marry':
                return
            if act in VIOLENT:
                return 2,f'{h} {v("решил")} сразиться с {N(j,"i")}'
            return 3,f'{h} {v("выбрал")} '+dict(ransom='выкуп',bribe='подкуп стражи',work='заработок ремеслом',land='покупку земли').get(act,act)
        if k=='depart' and i==self.hero and self.vow.id in e.refs:
            return 6,f'На дорогу {h} {v("потратил")} {coins(d["paid"])}' if d['paid'] else f'{h} {v("отправился") if not self.w.p[i].female else "отправилась"} в путь'
        if k in ('miss','no_trip') and i==self.hero and d['reason']!='death':
            return 6,dict(supplies='На дорожные припасы не хватило денег',closed='Проход оказался закрыт',
                    recalled='В пути пришли новые вести',guard='Узников некому было охранять',
                    gone='На месте уже никого не было',death='Путник погиб в дороге').get(d['reason'],'Поездка сорвалась')
        if k=='aid':
            return 9,f'{N(i)} {v("вступил",i)} в бой за {N(j,"a")}'
        if k=='turn':
            return 10,f'{N(i)} {v("предал",i)} {N(j,"a")} и {v("перешёл",i) if not self.w.p[i].female else "перешла"} к врагу'
        if k=='win':
            return 5,f'{N(i)} {v("победил",i)} {N(j,"a")} в бою'
        if k=='kill':
            return 12,f'{N(i)} {v("убил",i)} {N(j,"a")}'
        if k=='survive':
            return 8,f'Смертельный удар не убил {N(i,"a")}'
        if k=='wound':
            return 8,f'{N(j)} {v("ранил",j)} {N(i,"a")}'
        if k=='spare':
            return 7,f'{N(i)} {v("пощадил",i)} {N(j,"a")}'
        if k=='capture':
            return 8,f'{N(i)} {v("захватил",i)} {N(j,"a")} в плен'
        if k=='deny':
            return 7,f'{N(j)} {v("отказал",j)} {N(i,"d")}'
        if k=='work':
            return 6,f'{N(i)} {v("заработал",i)} {coins(d["gain"])}'
        if k in ('tuition','granary'):
            if k=='granary':
                return 7,f'{h} {v("закупил")} зерно впрок на {coins(d["total"])}'
            if d['rank']==100:
                return 7,f'За все дополнительные смены {h} {v("заплатил")} {coins(d["total"])}'
            return 7,f'За дополнительные смены {h} {v("заплатил")} {coins(d["total"])}. Мастерство выросло до {d["rank"]}'
        if k=='delay':
            return 8,('Закупку пришлось отложить до возвращения в деревню' if d['reason']=='away' else
                      f'На следующую покупку не хватало денег. Цена — {coins(d["cost"])}')
        return self.company(e)

    def company(self,e):
        N,h,v,d,j,k=self.name,self.h,self.v,e.delta,e.b,e.kind
        if k=='sacrifice':
            return 15,f'{N(j)} {v("заслонил",j)} {N(self.hero,"a")} собой'
        if k=='last_coin':
            return 11,f'На зерно {h} {v("отдал")} всё, что оставалось, — {coins(d["paid"])}'
        if k=='ration':
            return 8,f'{N(j)} {v("отдал",j)} две монеты на еду для {N(d["recipient"],"g")}'
        if k=='cheat':
            return 11,f'{h} {v("отказал")} {N(j,"d")} в обещанной доле добычи'
        if k=='leave' and e.why=='desert':
            if self.k=='master':
                return 10,f'{N(e.a)} {v("перестал",e.a)} учить {N(self.hero,"a")}'
            if self.k=='grain':
                return 10,f'{N(e.a)} {v("перестал",e.a)} помогать с закупками'
            return 10,f'{N(e.a)} {v("бросил",e.a)} отряд'
        if k=='obsession':
            return 6,f'Для {N(self.hero,"g")} мечта стала важнее всего'
        if k=='decline':
            if d.get('blocked'):
                cheapest=min((o for o in self.events if o.kind=='decline' and o.delta.get('blocked')),
                             key=lambda o:o.delta['quote'])
                if e.id!=cheapest.id:
                    return None
                return 7,f'За поход {N(j)} {v("запросил",j)} {coins(d["quote"])}. Денег на наём не хватило'
            refusals=[o for o in self.events if o.kind=='decline' and not o.delta.get('blocked')]
            if len(refusals)>1:
                count={2:'Двое',3:'Трое',4:'Четверо',5:'Пятеро',6:'Шестеро'}.get(len(refusals),str(len(refusals)))
                return 4,f'{count} отказали {N(self.hero,"d")} в помощи'
            return 4,f'{N(j)} {v("отказал",j)} {N(self.hero,"d")} в помощи'
        if k=='join':
            if self.k=='master':
                return 8,f'{N(j)} {v("взял",j)} {N(self.hero,"a")} в ученики'
            if d.get('volunteer'):
                cause=dict(family='ради родни',debt='из благодарности за ссуду',rescue='ради пленного родственника',friend='по дружбе')[d['bond']]
                return 9,f'{N(j)} {v("выступил",j)} без платы {cause}'
            if d['fee']:
                share=' и долю добычи' if self.k=='hunt' else ''
                return 9,f'{h} {v("нанял")} {N(j,"a")} за {coins(d["fee"])}{share}'
            return 8,f'{N(j)} {v("обещал",j)} помочь'
        if k=='share':
            return 10,f'{h} {v("отдал")} {N(j,"d")} долю награды — {coins(d["paid"])}'
        if k=='donate':
            return 9,f'{N(j)} тоже {v("купил",j)} зерно для деревни'
        if k=='hire':
            return 6,f'Подённая работа принесла {N(self.hero,"d")} {coins(d["gain"])}'
        if k=='plan' and d['method']=='passage':
            return 5,'Дорога оказалась закрыта'
        if k=='leave' and e.why=='stranded':
            return 8,f'{N(e.a)} {v("отстал",e.a)} от отряда'
        return None

    def outcome(self):
        e,h,v,N=self.proof,self.h,self.v,self.name
        status=self.a.status
        if self.k=='epic':
            from .epics import epic_outcome
            special=epic_outcome(self)
            if special:
                return special
        if self.w.stage>=9 and status=='open':
            return f'К концу века {h} ещё не {v("осуществил")} мечту'
        if self.w.stage>=9 and self.k=='save' and e.kind in ('kill','natural') and e.id<self.a.vow:
            return f'Весть опоздала. {N(self.z)} {v("умер",self.z)} ещё до клятвы'
        if e.kind=='verdict':
            return self.middle(e)[1]
        if e.kind=='stay_home':
            return self.middle(e)[1]
        if self.k=='family':
            from .tales import family_end
            special=family_end(self)
            if special:
                return special
        if self.w.stage>=4:
            from .bonds import social_outcome
            special=social_outcome(self)
            if special:
                return special
        if self.k=='explore':
            from .ruins import adventure_outcome
            special=adventure_outcome(self)
            if special:
                return special
        if e.kind=='kill':
            return self.middle(e)[1]
        if status=='free':
            who=self.z or self.hero
            if e.kind=='ransom':
                return f'{N(e.a)} {v("заплатил",e.a)} за {N(who,"a")} выкуп — {coins(e.delta["paid"])}'
            if e.kind=='bribe':
                return f'{N(who)} {v("купил",who)} себе свободу за {coins(e.delta["paid"])}'
            if e.kind=='release':
                if e.a==who:
                    return f'{N(who)} {v("вернул",who)} себе свободу'
                return f'{N(e.a)} {v("освободил",e.a)} {N(who,"a")}'
            if e.kind=='free':
                return f'После смерти {N(e.b,"g")} двери темницы открылись'
        if status=='done':
            if self.k=='grain':
                delay=(self.w.log[self.a.end].day-self.vow.day)//360
                if any('впрок' in t for n,t in self.cards):
                    return f'На {delay+1}-й год после клятвы урожая хватило на всю деревню'
                return f'{h} {v("вложил")} в запасы {coins(self.a.spent)}. Урожая хватило на всех'
            if self.k=='master':
                return f'{h} {v("достиг")} сотого уровня мастерства'
            if self.k=='rich':
                return f'{h} {v("купил")} землю за {coins(e.delta["spent"])}'
            if self.k=='revolt':
                return f'{h} {v("занял")} трон'
            if self.k in ('save','escape'):
                who=N(self.z or self.hero,'a')
                if e.kind in ('ransom','bribe'):
                    return f'За {coins(e.delta["paid"])} {who} отпустили на волю'
                return f'{h} {v("освободил")} {who}' if self.z else f'{h} {v("вернул")} себе свободу'
        return dict(gone='Противник умер раньше развязки',free=f'{N(self.z or self.hero,"a")} отпустили на волю',
            dead=f'{h} {"умерла" if self.w.p[self.hero].female else "умер"} до исполнения мечты',victim='Узник умер до освобождения',
            cancelled=f'{h} {v("прекратил")} попытки',changed=f'{h} {v("выбрал")} другую цель',
            quit=f'{h} {v("оставил")} мечту',
            open='К концу века дело осталось незавершённым',lost=f'{h} {v("потерпел")} поражение').get(status,'Дело завершилось')

    def afterwards(self):
        if self.k=='epic':
            from .epics import epic_after
            special=epic_after(self)
            if special:
                return special
        if self.k=='family':
            from .tales import family_after
            family=family_after(self)
            if family:
                return family
        if self.w.stage>=4:
            from .bonds import social_after
            special=social_after(self)
            # В длинной версии исполнение обещания уже могло попасть
            # в рассказ. Тогда показываем состояние мира спустя год.
            if special and all(t.casefold()!=special.casefold()+'.' for _,t in self.cards):
                return special
        if self.k=='explore':
            from .ruins import adventure_after
            special=adventure_after(self)
            if special:
                return special
        d=self.tail.delta
        h,N,v=self.h,self.name,self.v
        who=self.tail.b
        shares=[e for e in self.events if e.kind=='share' and e.id>self.proof.id]
        if shares:
            if len(shares)==1:
                return self.company(shares[0])[1]
            return f'{h} {v("раздал")} спутникам {coins(sum(e.delta["paid"] for e in shares))} из награды'
        for e in self.events:
            if e.kind=='cheat' and e.id>self.proof.id:
                return self.company(e)[1]
            if e.kind=='succession' and e.a==self.hero:
                return f'{N(e.b)} {v("продолжил",e.b)} дело {N(self.hero,"g")}'
            if e.id<=self.proof.id:
                continue
            if e.kind=='inherit' and e.b==self.hero and e.id<=self.a.end:
                if self.w.p[self.hero].death>self.proof.id:
                    continue
                return f'{N(e.a)} {v("унаследовал",e.a)} {coins(e.delta["coins"])}'
            if e.kind=='prize' and e.a==self.hero:
                return f'За победу {h} {v("получил")} {coins(e.delta["reward"]+e.delta["gold"])}'
        if self.k=='avenge' and self.c.kind=='news' and self.c.delta['true']!=self.foe:
            return f'Весть оказалась ложной. Убийцей {"была" if self.w.p[self.c.delta["true"]].female else "был"} {N(self.c.delta["true"])}'
        when='Год спустя' if self.tail.day-self.w.log[self.a.end].day>=360 else 'В конце летописи'
        if self.k=='grain':
            return when+(' в деревне снова голодали' if d['hungry'] else ' в деревне хватало хлеба')
        if not d['alive']:
            if self.w.p[who].death>self.proof.id:
                death=self.w.log[self.w.p[who].death]
                if death.kind=='kill':
                    return f'Вскоре {N(death.a)} {v("убил",death.a)} {N(who,"a")}'
                return f'Вскоре {N(who)} {"умерла" if self.w.p[who].female else "умер"}'
            if d['opponent']:
                return f'{when} {N(self.foe)} всё ещё {"была" if self.w.p[self.foe].female else "был"} {"жива" if self.w.p[self.foe].female else "жив"}'
            return f'{when} в живых осталось детей у {N(who,"g")} — {d["children"]}'
        if d['captive']:
            return f'{when} {N(who)} в плену у {N(d["captive"],"g")}'
        if self.k in ('save','escape'):
            return f'{when} {N(who)} всё ещё на свободе'
        if self.k=='revolt' and d['ruler']:
            return f'{when} {h} по-прежнему на троне'
        if self.k=='master' and d['pupils']:
            return f'{when} у {N(who,"g")} остались ученики'
        if self.k in ('avenge','hunt','revolt') and d['opponent'] and self.a.status!='done':
            return f'{when} {self.name(self.foe)} всё ещё {"жива" if self.w.p[self.foe].female else "жив"}'
        if self.k=='avenge' and self.a.status=='done':
            return f'{when} {h} на свободе. При себе — {purse(d["money"])}'
        return f'{when} у {N(who,"g")} в кошельке — {purse(d["money"])}'

    def episodes(self):
        """Самостоятельные события по времени. Суммы за однотипные смены
        и закупки уже накоплены движком, достаточно последнего платежа."""
        stop=self.a.end
        if self.proof.kind in ('kill','crown','ransom','bribe','release','land','natural','free'):
            stop=min(stop,self.proof.id)
        events=[e for e in self.events if self.a.vow<e.id<stop]
        first_job=next((e.id for e in events if e.kind in ('hire','work')),0)
        totals={e.kind:e.id for e in events if e.kind in ('granary','tuition')}
        for e in events:
            if self.w.stage>=10:
                if e.kind in ('legend_origin','ash_trial') or e.kind=='hero_promotion' and e.delta['rank']==1:
                    continue
                if self.k=='epic' and e.kind in ('hire','work') and e.id!=first_job:
                    continue
            if self.w.stage>=9:
                if e.kind in ('dark','night_guard','stay_home','birthright','turnip','wish_crown',
                              'tin_crown','drink','spellbound','confess','sacred') and e.a!=self.hero:
                    continue
                if e.kind in ('verdict','petition') and self.hero not in (e.a,e.b):
                    continue
                if e.kind in ('parent_veto','obey','defy','runaway','calculated','rival','jilted',
                              'marriage_offer','courtship') and self.k!='family':
                    continue
            if e.kind in totals and e.id!=totals[e.kind]:
                continue
            if e.id==self.proof.id and e.kind!='granary':
                continue
            if e.kind in ('blood_feud','bequest_vow','apprentice_heir') and e.a!=self.hero:
                continue
            if e.kind=='choice' and e.delta['action'] in VIOLENT and any(
                    turn.kind=='attack' and e.id in turn.refs for turn in events):
                # Удар уже будет понятен по самому бою.
                continue
            yield e

    def render(self):
        self.cards.clear()
        def add(n,line):
            line=line[0].upper()+line[1:]+'.'
            assert len(line.split())<=15,line
            self.cards.append((n,line))
        add(self.a.vow,self.intro())
        for n in [self.proof.id,*self.a.history]:
            e=self.w.log[n]
            if e.kind in ('renounce','sacrifice','foster','pulled_out','bond_promise','kept_word') and e.b:
                self.name(e.b)
        # Нет квоты на длину или чётность. Имена резервируются только
        # для событий, которые дошли до читателя, и ключевых участников.
        seen=set()
        saved=False
        for e in self.episodes():
            before=dict(self.named)
            pair=self.middle(e)
            if not pair:
                self.named.clear()
                self.named.update(before)
                continue
            line=pair[1]
            if saved and e.kind=='win' and e.a==self.hero:
                line=f'В следующем бою {self.h} {self.v("победил")} {self.name(e.b,"a")}'
                saved=False
            if line in seen:
                self.named.clear()
                self.named.update(before)
                continue
            seen.add(line)
            add(e.id,line)
            if e.kind=='sacrifice':
                saved=True
        if len(self.cards)==1 and self.c.kind=='letter':
            if self.proof.id<self.a.vow:
                add(self.a.vow,'К тому времени весть о пленении уже устарела')
            elif self.c.delta.get('age'):
                add(self.a.vow,f'Весть о пленении шла {duration(self.c.delta["age"])}')
        outcome=self.outcome()
        if self.w.stage>=10:
            # Сохраняем сам исход. Предыдущий такой же отказ уже виден в решении родителя.
            final=outcome[0].upper()+outcome[1:]+'.'
            self.cards[1:]=[(i,t) for i,t in self.cards[1:] if t!=final]
        add(self.a.end,outcome)
        add(self.tail.id,self.afterwards())
        return self
