"""One blind renderer for both contestants. Semantic tags never enter the ballot."""
from .echo235 import Archive
from .read234 import Reader,cap,years,ref,coins,SHAPES,GIFTS,LOSSES,CURSES,YEAR
from .wonder_data233 import GOALS
from .epics import FEATS

AFTERLIFE={'dead_rise','bind_body','soul_taken','soul_return','law_strike','law_wage',
           'form_life','leave_legion','forced_service','ask_rest','rest_granted',
           'bind_struggle','bind_counter','keep_bound','unbound','deathless_love'}
TRADES=dict(guard='охранять людей',forging='ковать оружие',medicine='лечить людей',
            timber='рубить лес',trade='торговать',food='готовить еду',magic='колдовать',
            song='петь',grain='растить хлеб')
EFFECT={'echo':'оскорбление','grudge':'обида','wax':'неузнавание','door':'забвение',
        'widow':'отказ','dread':'страх любви','moon':'оборотень','turnips':'репа','debt':'долг'}

class Reader235(Reader):
    def __init__(self,w):
        super().__init__(w)
        self.index=Archive(w)

    def v(self,i,stem):
        if stem=='погиб':return self.sex(i,'погиб','погибла')
        return super().v(i,stem)

    def job(self,i,c='n'):
        s=self.p[i].job
        if c=='i' and s.endswith('ица'):return s[:-1]+'ей'
        return super().job(i,c)

    def present(self,line):
        self.plan=line
        self.events=[self.L[n] for n in line.ids]
        self.r,self.w,self.t,self.z=(self.L[n] for n in (line.root,line.witness,line.turn,line.finish))
        self.used={line.root,line.finish}
        self.named=set()
        self.bonus=0
        r,z=self.r,self.z
        if any(e.kind in AFTERLIFE or e.why=='lich' or e.delta.get('feat') in
               ('souls','underworld','necromancer') for e in self.events):return
        if z.kind in ('epic_win','epic_fail'):result=self.trial()
        elif z.kind=='organ_heal':result=self.remedy()
        elif r.kind=='hex':result=self.incident() or self.burden()
        elif r.kind=='peril' and r.why=='stone':result=self.stone()
        elif r.kind in ('organ_graft','form_change'):result=self.changed()
        elif r.kind=='pact':result=self.deal()
        elif r.kind=='law_bell':result=self.bell()
        elif r.kind=='drink':result=self.love()
        elif r.kind=='egg_hatch':result=self.dragon()
        elif r.kind=='legend_origin':result=self.ballad()
        elif r.kind=='relic_awake' and z.kind=='relic_will' and z.why=='refuse' and ref(z,'memory'):
            result=(*self.relic(),'память вещи','отказ убить','реликвия')
        else:return
        if not result:return
        first,last,topic,end,family=result
        if not first or not last or len(self.named)>3:return
        text=' '.join((cap(first)+'. '+cap(last)+'.').split())
        if len(text)>330:return
        return dict(text=text,trade=self.p[line.hero].job,aim=r.why if r.kind=='pact' else '',lead=self.p[r.a].name if r.a in self.p and not self.p[r.a].beast else self.p[line.hero].name,topic=topic,end=end,family=family,bonus=self.bonus,
                    names=sorted(self.named),used=sorted(self.used),hero=line.hero,
                    root=r.id,finish=z.id,witness=line.witness,turn=line.turn)

    def burden(self):
        r,w,t,z=self.r,self.w,self.t,self.z
        h=r.a
        code=r.delta['trouble']
        if code not in CURSES or h!=z.a and z.kind!='remembered_aid':return
        n,v,p=self.n,self.v,self.person
        lead=self.who(h)
        pro=self.sex(h,'он','она')
        obj=self.sex(h,'его','её')
        topic=EFFECT.get(code,code)
        if z.kind=='settle' and code=='turnips' and w.why=='convert':
            return (*self.curse(),topic,'заём','деньги')
        if z.why=='reprieve' and code=='debt':
            loan=self.pick('harm_choice',h,why='borrow')
            if not loan or not loan.b:return
            self.use(loan)
            times=[e for e in self.index.effects[r.id] if e.why=='reprieve' and e.kind=='harm_effect']
            if times[-1]!=z:return
            self.use(*times)
            amount=coins(loan.delta['owed'])
            a=f'{lead} {v(h,"попал")} под проклятие, которое не давало умереть, пока есть долги'
            b=f'{pro} {v(h,"занял")} денег у {p(loan.b,h,"g",loan.id)}, и долг в {amount} '+('не раз ' if len(times)>1 else '')+f'спас {obj} от смерти'
            return a,b,topic,'отсрочка смерти','деньги'
        if z.kind=='redirect' and w.delta.get('source')==r.id:
            old=GOALS.get(z.delta['former']);new=GOALS.get(z.why)
            if code in ('widow','dread') and z.delta['former']!='family':return
            if code=='bell' and z.delta['former'] not in ('hunt','revolt','avenge','save'):return
            if not old or not new or old==new or code not in ('chain','bell','widow','dread','threshold'):return
            self.use(w,ref(z,'cause'),ref(z,'abandoned'))
            fact={'chain':'чары не выпускали из родного селения','bell':'перед каждым боем звон в ушах гнал прочь от противника',
                  'dread':'каждый, кого '+pro+' '+v(h,'любил')+', начинал '+obj+' бояться',
                  'widow':'из-за проклятия каждое сватовство кончалось отказом',
                  'threshold':'чары не пускали в чужой дом без приглашения'}[code]
            return (f'{lead} {v(h,"хотел")} {old}, но {fact}',f'{n(h)} {v(h,"отказался")} от этой затеи и {v(h,"решил")} {new}',
                    topic,'смена цели','мечта')
        if z.kind=='harm_choice' and z.why in ('reject','forget','quarrel') and z.delta.get('source')==r.id:
            j=z.b
            if not j or j==h:return
            kin=self.kin(j,h,z.id)
            prior=r.delta.get('past',{}).get('benefactors',{}).get(j)
            first=None
            if prior and self.L[prior].kind=='remembered_aid' and self.L[prior].b==h:
                self.use(prior)
                first=f'{p(j,h,"n",r.id)} {n(h,"g")}' if kin else n(j)
                first+=f' {v(j,"заплатил")} за снятие прежнего проклятия с '+(self.sex(h,'него','неё') if kin else self.who(h,'g'))
                self.bonus+=9
            elif kin in ('муж','жена'):
                first=f'{lead} '+self.sex(h,'взял в жёны ','вышла замуж за ')+n(j,'a')
            who=p(j,h,'n',z.id)
            if code=='wax':
                a=first or f'После каждого путешествия у {self.who(h,"g")} менялось лицо'
                b=('После очередной поездки лицо '+n(h,'g')+' изменилось, и ' if first else 'Однажды даже ')+who+' не '+v(j,'узнал')+' '+obj
            elif code=='door':
                a=first or f'Стоило {self.who(h,"d")} выйти за дверь, и все тут же забывали {obj}'
                b=(f'Но стоило {n(h,"d")} выйти за дверь, и ' if first else 'Однажды и ')+who+' '+v(j,'забыл')+' '+obj
            elif code=='dread':
                a=first or f'Проклятие внушало страх каждому, кого {lead} {v(h,"любил")}'
                b=(f'После проклятия все, кого {n(h)} {v(h,"любил")}, начинали {obj} бояться, даже '+who if first else who+' тоже '+v(j,'стал')+' бояться '+n(h,'g'))
            elif code=='echo':
                a=first or f'Друзья {self.who(h,"g")} слышали оскорбление в каждом приветствии'
                b=(f'Из-за новых чар даже приветствие звучало как оскорбление, и ' if first else 'Так ')+n(h)+' '+v(h,'поссорился')+' с '+p(j,h,'i',z.id)
            else:return
            if not kin and not first:return
            return a,b,topic,{'forget':'потеря памяти','reject':'страх','quarrel':'ссора'}[z.why],'близкие'
        if z.kind=='cleanse' and t.kind=='remembered_aid' and t.b==h and t.delta.get('identity')==r.id:
            if not w.b or w.b!=t.a or w.kind!='harm_choice' or w.why!='gift':return
            self.use(w,t)
            a=self.gift(w)
            b=f'Позже {n(t.a)} {v(t.a,"заплатил")} за снятие с {n(h,"g")} того самого проклятия'
            self.bonus+=10
            return a,b,topic,'ответная помощь','выкуп'
        if z.kind=='remembered_aid' and t.kind=='remembered_aid' and t.b==h and t.a==z.b and z.a==h:
            self.use(t)
            return (f'Когда {lead} '+v(h,'попал')+' под чары, '+n(t.a)+' '+v(t.a,'заплатил')+' за их снятие',
                    'А когда прокляли '+n(t.a,'a')+', за избавление '+v(h,'заплатил')+' уже '+n(h),topic,'взаимность','выкуп')


    def changed(self):
        r,z=self.r,self.z
        h=r.a
        n,v,p=self.n,self.v,self.person
        change=self.pick('form_change',h)
        if not change or change.why not in GIFTS:return
        species=change.why
        sign=self.L[change.delta['sign']]
        graft=self.L[ref(sign,'trigger')]
        if not graft or graft.kind!='organ_graft' or graft.a!=h:return
        if r.kind=='organ_graft' and graft.id!=r.id:return
        self.use(graft,change,sign)
        shape=SHAPES[species]
        gift=GIFTS[species].name
        a=f'{self.who(h,"d")} пересадили {gift}, и {self.sex(h,"он","она")} {v(h,"стал")} {shape.title}'
        ops=[e for e in self.events if e.a==h and e.delta.get('sign')==sign.id
             and e.kind in ('form_take','form_still','form_burn','form_mercy')]
        if not ops:return
        def act(e):
            j=e.b
            self.use(e)
            if e.kind=='form_mercy':
                relation={'friend':self.sex(j,'друга','подругу'),'helper':self.sex(j,'благодетеля','благодетельницу'),
                        'beloved':self.sex(j,'любимого','любимую')}.get(e.delta['relation']) or p(j,h,'a',e.id)
                return v(h,'узнал')+' '+relation+' и не '+v(h,'тронул')+' '+self.sex(j,'его','её')
            if e.kind=='form_burn':
                return v(h,'исцелил')+' '+p(j,h,'a',e.id)+', спалив '+coins(e.delta['cost'])
            if e.kind=='form_take':
                return v(h,'отнял')+' у '+p(j,h,'g',e.id)+' '+coins(e.delta['stolen'])
            target=p(j,h,'a',e.id)
            if j==graft.b:
                target=self.sex(j,'того, кто делал пересадку','ту, кто делала пересадку')
                self.bonus+=15
            if species=='spider':return 'на три месяца '+v(h,'опутал')+' паутиной '+target
            return 'на полгода '+v(h,'обратил')+' в камень '+target
        if z in ops:
            prev=next((e for e in ops if e.id<z.id and e.kind!=z.kind),None)
            if prev and prev.b==z.b:self.bonus+=7
            if z.kind=='form_take' and z.b==graft.b:return
            if z.kind=='form_burn':
                a=f'После пересадки сердца жар-птицы у {self.who(h,"g")} {shape.sign}, и '+self.sex(h,'он','она')+' '+v(h,'стал')+' '+shape.title
            if prev and prev.kind=='form_mercy' and z.kind!='form_burn':
                if z.b!=graft.b and z.b!=prev.b:return
                b=n(h)+' '+act(prev)+', а позже '+act(z)
            elif prev and z.kind=='form_mercy':
                b=n(h)+' '+act(prev)+', но однажды '+act(z)
            elif z.kind=='form_burn':b=n(h)+' '+act(z)
            elif z.b==graft.b:b=n(h)+' '+act(z)
            else:return
            end={'form_still':'плен','form_take':'кража','form_mercy':'узнавание','form_burn':'исцеление'}[z.kind]
        elif z.kind in ('kill','spare'):
            op=next((e for e in ops if {e.a,e.b}=={z.a,z.b} and e.kind!='form_mercy'),None)
            if not op or z.a!=op.b:return
            b=n(h)+' '+act(op)+', но позже '+self.sex(z.a,'тот','та')+' '+v(z.a,'убил' if z.kind=='kill' else 'пощадил')+' '+self.sex(h,'его','её')
            end='расплата' if z.kind=='kill' else 'пощада'
        else:return
        return a,b,species,end,'превращение'

    def deal(self):
        r,z=self.r,self.z
        h=r.a
        if h not in (z.a,z.b):return
        due=next((e for e in self.index.effects[r.id] if e.kind=='pact_due'),None)
        if not due:return
        loss=next((e for e in self.index.effects[due.id] if e.kind=='maim'),None)
        if not loss or loss.id>=z.id:return
        self.use(due,loss)
        v,n=self.v,self.n
        what=LOSSES[loss.delta['loss']].price
        goal=GOALS.get(r.why)
        if not goal:return
        a=f'Чтобы {goal}, {self.who(h)} {v(h,"заключил")} сделку с дьяволом и {v(h,"отдал")} ему {what}'
        if z.kind=='kill' and self.t.why=='challenge' and self.t.delta.get('source')==loss.id:
            j=self.t.b
            if {h,j}!={z.a,z.b}:return
            from .craft_data import WILD
            if self.p[j].beast not in WILD:return
            self.use(self.t,ref(z,'blow'))
            target=WILD[self.p[j].beast][0]
            b='Лишившись страха, '+n(h)+' '+v(h,'вызвал')+' на бой '+self.job_beast(target)
            b+=(' и '+v(h,'погиб') if h==z.b else ' и '+v(h,'убил')+' '+self.sex(j,'его','её'))
            end='безрассудство'
        elif z.kind=='restore' and loss.id in z.refs:
            price=z.delta['paid']
            if z.delta['after'][0]!=0 or not price:return
            b=f'А чтобы вернуть {what}, {n(h)} '+v(h,'отдал')+' все свои сбережения — '+coins(price)
            a=f'{self.who(h)} {v(h,"отдал")} дьяволу {what}, чтобы {goal}'
            end='выкуп'
        elif z.kind=='harm_choice' and z.delta.get('source')==loss.id:
            if z.why=='retrain' and z.delta['trade'] in TRADES:
                b='Прежнее ремесло пришлось бросить, и '+n(h)+' '+v(h,'начал')+' '+TRADES[z.delta['trade']]
                end='новое ремесло'
            elif z.why=='wood' and z.b:
                b='Теперь '+self.person(z.b,h)+' '+v(z.b,'сделал')+' для '+n(h,'g')+' деревянную руку'
                end='протез'
            else:return
        elif z.kind=='redirect' and ref(z,'cause') and self.L[ref(z,'cause')].delta.get('source')==loss.id:
            if z.delta['former']!=r.why or z.why not in GOALS:return
            b='После этой потери '+n(h)+' '+v(h,'отказался')+' от прежней цели и '+v(h,'решил')+' '+GOALS[z.why]
            end='смена цели'
        else:return
        return a,b,'сделка/'+loss.delta['loss'],end,'дьявол'

    def bell(self):
        r,z=self.r,self.z
        h=r.a
        if z.kind!='law_confess' or z.a!=h or r.id not in z.refs:return
        fact=self.L[r.delta['fact']]
        self.use(fact,ref(r,'cause'))
        v,n=self.v,self.n
        a=f'{self.who(h)} {v(h,"присвоил")} чужую славу, и язык у '+self.sex(h,'него','неё')+' превратился в колокол'
        ring=next((e for e in self.index.effects[r.id] if e.kind=='law_clang' and e.id<z.id),None)
        if ring:self.use(ring);self.bonus+=6
        b=('Вместо слов раздавался звон, и голос' if ring else 'Голос')+' вернулся, только когда '+n(h)+' '+('при всех ' if z.affected else '')+v(h,'признался')+' в обмане'
        return a,b,'колокол','признание','слава'

    def love(self):
        r,z=self.r,self.z
        h=r.a
        love=self.pick('spellbound',h)
        if not love or r.id not in love.refs:return
        j=love.b
        self.use(love)
        n,v=self.n,self.v
        a=f'{self.who(h)} {v(h,"выпил")} приворотное зелье и {v(h,"влюбился")} в {n(j,"a")}'
        if j==r.b:
            a=f'{self.who(h)} {v(h,"купил")} приворотное зелье у {n(j,"g")} и {v(h,"влюбился")} в '+self.sex(j,'самого продавца','саму продавщицу')
            self.bonus+=12
        if z.kind=='form_mercy' and love.id in z.refs and z.a==h and z.b==j:
            self.use(z.delta['sign'])
            rejection=self.pick('deny',h,j,why='family')
            if rejection:
                self.use(rejection)
                a+=', но '+self.sex(j,'тот','та')+' '+v(j,'отказал')+' '+self.sex(h,'ему','ей')
            b='Даже став '+SHAPES[z.why].title+', '+n(h)+' '+v(h,'узнал')+' '+n(j,'a')+' и не '+v(h,'тронул')+' '+self.sex(j,'его','её')
            self.bonus+=15
            return a,b,'приворот','узнавание','любовь'
        if z.kind in ('defy','obey') and z.a==h and z.b==j:
            kin=self.kin(z.c,h,z.id)
            other=h if kin else j
            if self.kin(z.c,other,z.id) not in ('отец','мать'):return
            b=self.person(z.c,other)+' '+n(other,'g')+' '+v(z.c,'запретил')+' свадьбу, '+('но они всё равно поженились' if z.kind=='defy' else 'и оба подчинились')
            self.use(ref(z,'cause'),z.delta.get('origin'))
        elif z.kind=='marry' and z.a==h and z.b==j and j==r.b:
            b='Дело кончилось свадьбой'
        else:return
        return a,b,'приворот','отказ' if z.kind=='obey' else 'свадьба','любовь'

    def dragon(self):
        r,z=self.r,self.z
        if z.kind not in ('magic_work','magic_forge'):return
        if not any(x.get('source')==r.id and x['kind']=='dragon' for x in z.delta.get('team',())):return
        self.use(ref(r,'origin'))
        h=r.a
        a=self.who(h)+' '+self.v(h,'вырастил')+' дракона из яйца'
        job={'supply':'снабжать людей припасами','guard':'нести караул','farm':'работать в поле','forge':'ковать оружие','mend':'лечить раненых'}.get(z.why)
        if not job:return
        b='Теперь они вдвоём '+{'guard':'несут караул','farm':'работают в поле','forge':'куют оружие','mend':'лечат раненых','supply':'доставляют припасы'}[z.why]
        return a,b,'hoard','ремесло','спутник'


    def remedy(self):
        z=self.z
        made=self.L[ref(z,'rescue')]
        if not made or made.kind not in ('organ_brew','organ_graft'):return
        h=z.a
        species=made.delta['species']
        gift=GIFTS[species].name
        self.use(made,ref(z,'affliction'),ref(made,'origin'))
        n,v=self.n,self.v
        if made.kind=='organ_graft':
            loss=next((e for e in self.index.effects[made.id] if e.kind=='maim'),None)
            if not loss or made.a!=h or z.why!='plague':return
            self.use(loss)
            a=f'{self.who(h,"d")} пересадили {gift}, и за это пришлось отдать '+LOSSES[loss.delta['loss']].price
            b='Зато '+('во время мора чужой орган уберёг '+n(h,'a')+' от чумы' if z.why=='plague' else 'благодаря пересадке раны '+n(h,'g')+' затянулись')
            return a,b,species,'исцеление','пересадка'
        if made.a!=h:return
        a=self.who(h)+' '+v(h,'пустил')+' '+gift+' на снадобье от чумы для всего селения'
        b='Снадобье '+('исцелило раны '+self.sex(h,'самого','самой')+' '+n(h,'g') if z.why=='brew' else 'спасло от чумы '+self.sex(h,'самого','саму')+' '+n(h,'a'))
        return a,b,species,'лекарство','зелье'

    def ballad(self):
        r,z=self.r,self.z
        if z.kind!='legend_rescue' or r.delta['fact']!=z.delta['fact']:return
        h=z.a
        deed=self.L[z.delta['fact']]
        if deed.a!=h or deed.delta.get('feat') in ('souls','underworld','necromancer'):return
        self.use(deed)
        v,n=self.v,self.n
        if deed.kind=='release':act=v(h,'освободил')+' из плена '+self.person(deed.delta.get('free',deed.b),h,'a',deed.id)
        elif deed.kind=='pulled_out' and deed.b:act=v(h,'вытащил')+' из-под завала '+self.person(deed.b,h,'a',deed.id)
        elif deed.kind=='epic_win':
            feat=deed.delta['feat']
            act=dict(bridge='построил мост в обход тролля',frost='растопил вечный лёд',
                     evacuate='вывел людей из проклятой долины',egg='вырастил дракона',
                     tribute='избавил край от дани дракону',undying='открыл тайну вечной молодости').get(feat)
            if not act:return
            verb,rest=act.split(' ',1)
            act=v(h,verb)+' '+rest
        elif deed.kind=='kill' and self.p[deed.b].beast in ('hoard','troll','spider','basilisk'):
            act=v(h,'убил')+' '+{'hoard':'дракона','troll':'тролля','spider':'гигантского паука','basilisk':'василиска'}[self.p[deed.b].beast]
        else:return
        a=f'{self.who(h)} {act}, и об этом сложили песню'
        times=self.index.songs[h,deed.id]
        if times[-1]!=z:return
        self.use(*times)
        if len(times)>1:
            b='Пока песню помнили, она снова и снова спасала '+n(h,'a')+' от смерти'
            end='смерть отступает'
        elif z.delta['count']==1:
            b='Когда '+n(h,'d')+' грозила смерть, хватило одного человека, который ещё помнил песню, чтобы спасти '+self.sex(h,'его','её')
            end='последний слушатель'
        else:return
        return a,b,'песня',end,'песня'

    def trial(self):
        z=self.z
        h=z.a
        k=z.delta['feat']
        if k not in FEATS or k in ('souls','underworld','necromancer'):return
        vow=self.L[ref(z,'vow')]
        origin=self.L[ref(z,'origin')]
        if not vow or not origin or vow.a!=h or vow.delta.get('feat')!=k:return
        self.use(vow,origin,ref(z,'result'),ref(z,'previous'))
        n,v,p=self.n,self.v,self.person
        pro=self.sex(h,'он','она')
        me=self.who(h)
        goal=FEATS[k]
        a=me+' '+v(h,'поклялся')+' '+goal
        topic={'tribute':'hoard','egg':'hoard','bridge':'troll'}.get(k,k)
        prev=[e for e in self.index.attempts[h,k] if e.id<z.id and e.kind=='epic_fail']
        losses=[e for e in self.index.losses[h] if vow.id in e.refs and e.id<z.id]
        if z.kind=='epic_fail':
            if not losses or not ref(z,'result') or losses[-1].id!=ref(z,'result'):return
            loss=losses[-1]
            if loss.kind!='maim' or loss.delta['loss'] not in ('craft','magic','fear','face','shadow','voice','sleep'):return
            if any(e.id>z.id for e in self.index.attempts[h,k]):return
            if self.p[h].job not in ('маг','колдунья','волшебница','чародей','певец','певица') or loss.delta['loss'] not in ('magic','voice','craft'):return
            b='Испытания '+pro+' не '+v(h,'выдержал')+' и '+v(h,'потерял')+' '+LOSSES[loss.delta['loss']].price
            return a,b,topic,'утрата','испытание'
        if prev:
            old=self.L[ref(prev[-1],'result')]
            if old and old.kind=='maim':
                self.use(prev[-1],old)
                a=f'Пытаясь {goal}, {me} {v(h,"потерял")} '+LOSSES[old.delta['loss']].price
                self.bonus+=11
            else:prev=[]
        if k=='seal' and origin.kind=='gate_open' and z.delta['reason']=='life':
            relic=origin.delta.get('artifact')
            if not relic:return
            who=n(origin.a)
            self.use(ref(origin,'origin'))
            a=f'Когда {who} {self.sex(origin.a,"нашёл","нашла")} реликвию «{relic}», в руинах открылись врата'
            b=me+' '+v(h,'запечатал')+' их изнутри и '+v(h,'погиб')
            if origin.a==h:
                a=f'{me} {self.sex(h,"нашёл","нашла")} реликвию «{relic}» и тем самым {v(h,"открыл")} в руинах врата'
                b='Запечатать их пришлось изнутри, и '+n(h)+' '+v(h,'погиб')
                self.bonus+=14
            return a,b,topic,'жертва','врата'
        if k=='undying' and losses and losses[-1].kind=='maim':
            loss=losses[-1]
            self.use(loss)
            if not prev:
                age=vow.delta.get('age')
                if not age or age<60:return
                a='В '+years(age)+' '+me+' '+v(h,'решил')+' победить старость'
            price={'sight':'зрения','magic':'дара колдовать','memory':'памяти о близком','craft':'памяти о ремесле','fear':'чувства страха','voice':'голоса','sleep':'сна','laugh':'смеха','shadow':'тени'}.get(loss.delta['loss'])
            if not price:return
            b='Тайна вечной молодости стоила '+n(h,'d')+' '+price
            return a,b,topic,'цена желания','вечная молодость'
        if k=='tribute' and z.delta['count']:
            frees=[e for e in self.index.effects[ref(z,'result')] if e.kind=='free']
            relative=next((e for e in frees if self.kin(e.a,h,z.id)),None)
            if not relative and not prev:return
            self.use(*frees)
            if relative:
                self.use(ref(relative,'cell'))
                a='В плену у дракона '+v(relative.a,'оказался')+' '+p(relative.a,h)+' '+self.who(h,'g')
                b=n(h)+' '+v(h,'избавил')+' край от дани и '+v(h,'вернул')+' '+p(relative.a,h,'d')+' свободу'
                self.bonus+=12
            else:b=f'Всё же {n(h)} {v(h,"избавил")} край от дани, и дракон отпустил пленников'
            return a,b,topic,'освобождение','плен'
        if k=='evacuate':
            stand=self.L[ref(z,'previous')]
            if not stand or stand.kind!='hold_pass':return
            crowd=self.L[ref(stand,'rescue')]
            if not crowd:return
            j=next((i for i in crowd.affected if self.kin(i,h,z.id)),None)
            if not j:return
            self.use(crowd)
            a='Среди людей, которых '+me+' '+v(h,'вывел')+' из проклятой долины, '+v(j,'был')+' и '+self.sex(h,'его','её')+' '+p(j,h)
            b='Пока они уходили, '+n(h)+' '+v(h,'держал')+' перевал'
            return a,b,topic,'спасение близкого','семья'
        if not prev:return
        last={'frost':'растопить вечный лёд','bridge':'открыть переправу в обход тролля',
              'egg':'вырастить дракона','convoy':'доставить святыню и защитить край'}.get(k)
        if not last:return
        return a,'Но '+n(h)+' '+v(h,'попробовал')+' снова, и на этот раз удалось '+last,topic,'вторая попытка','испытание'


    def job_beast(self,target):
        from .russian import form
        return form(target,'a')

    def stone(self):
        r,w,z=self.r,self.w,self.z
        if w.kind!='remembered_aid' or w.b!=r.b or w.delta['identity']!=r.id:return
        h=w.a;j=r.b
        self.use(w)
        a='Василиск обратил в камень '+self.who(j,'a')
        b=self.sex(j,'Его ','Её ')+self.person(h,j,'n',w.id)+' '+self.n(h) if self.kin(h,j,w.id) else self.who(h)
        b+=' '+self.v(h,'заплатил')+' целителю '+coins(w.delta['paid'])+', чтобы снять чары'
        if z.kind=='reject_aid' and z.a==j and z.b==h:
            self.use(z.delta['identity'],ref(z,'evidence'))
            b+=', а потом '+self.n(j)+' '+self.v(j,'отказался')+' помочь '+self.n(h,'d')
            self.bonus+=20
            return a,b,'basilisk','отказ помочь','неблагодарность'
        if z==w:return a,b,'basilisk','выкуп','выкуп'

    def incident(self):
        r,w,z=self.r,self.w,self.z
        h=r.a
        code=r.delta['trouble']
        n,v,p=self.n,self.v,self.person
        if z.kind=='curse_pass' and z.b==h and r.id in z.refs:
            blow=self.L[ref(z,'cause')]
            if not blow or blow.kind!='kill' or blow.a!=z.a or blow.b!=h:return
            self.use(w,blow)
            if w.why=='gift' and code in ('ashes','silver','guest'):
                a=self.gift(w)
                if code=='ashes':
                    a='Проклятие каждую зиму сжигало половину сбережений '+self.who(h,'g')
            elif w.why=='quarrel' and code=='grudge':
                a=f'{self.who(h)} {v(h,"поссорился")} с {p(w.b,h,"i")} и из-за чар не мог'+self.sex(h,'','ла')+' простить обиду'
            else:return
            b=f'Когда {n(z.a)} {v(z.a,"убил")} {n(h,"a")}, проклятие перешло к '+self.sex(z.a,'нему','ней')
            return a,b,EFFECT.get(code,code),'наследство','наследство'
        if code=='moon' and z.kind=='judgement' and z.why in ('court','payment') and z.b==h and w.b==z.a:
            self.use(w)
            a=f'{self.who(h)} в полнолуние '+self.sex(h,'обернулся','обернулась')+' волком и '+v(h,'напал')+' на '+p(w.b,h,'a')
            self.use(ref(z,'result'),ref(z,'motive'))
            b=p(w.b,h)+' '+v(w.b,'победил')+' оборотня, но вместо мести '+(v(w.b,'передал')+' дело в суд' if z.why=='court' else v(w.b,'взял')+' с '+n(h,'g')+' отступные')
            outcome=next((e for e in self.index.effects[z.id] if e.kind in ('verdict','compensation')),None)
            if not outcome:return
            self.use(outcome)
            if outcome.kind=='verdict':
                b+=', и суд '+('присудил '+coins(outcome.delta['paid']) if outcome.delta['paid'] else 'не нашёл доказательств')
            else:b+=' — '+coins(outcome.delta['paid'])
            return a,b,'оборотень','суд','месть'
        if z.a!=h or z.kind!='harm_choice' or z.delta.get('source')!=r.id:return
        if code not in ('third','herd','hiccup','guest'):return
        seq=[e for e in self.index.effects[r.id] if e.kind=='harm_choice' and e.why==z.why]
        if not seq or seq[-1]!=z or len(seq)<2:return
        self.use(*seq)
        if code=='third' and z.why=='consent' and z.b:
            seq=[e for e in seq if e.b==z.b]
            if len(seq)<5:return
            asks=[e for e in self.index.effects[r.id] if e.kind=='harm_effect' and e.why=='ask' and e.b==z.b and e.id<=z.id]
            if not asks:return
            self.use(*asks)
            a=f'{self.who(h)} из-за чар не '+self.sex(h,'мог','могла')+' отказать тому, кто попросит трижды'
            times=len(asks)
            if not times or times!=3*len(seq):return
            if self.kin(z.b,h):self.bonus+=8
            word='раза' if times%10 in (2,3,4) and times%100 not in (12,13,14) else 'раз'
            b=p(z.b,h)+' '+v(z.b,'попросил')+f' денег {times} {word} и '+v(z.b,'получил')+' '+coins(len(seq))
            return a,b,code,'три просьбы','просьба'
        if code=='hiccup' and z.why=='miss_work' and z.delta.get('trade')=='song':
            seq=[e for e in seq if e.delta['trade']=='song']
            silent=[e for e in self.index.effects[r.id] if e.kind=='harm_choice' and e.why=='silent' and e.id<z.id]
            if not silent:return
            self.use(*silent)
            a=self.who(h)+' '+self.sex(h,'начал','начала')+' икать без передышки'
            # Only song bans have no initiating trial.
            silent=[e for e in silent if not ref(self.L[ref(e,'response')],'cause')]
            if not silent:return
            listeners=len({e.b for e in silent})
            if listeners<2:return
            b='Из-за проклятия '+n(h)+' '+v(h,'пропускал')+' работу и не '+v(h,'смог')+' спеть ни для одного из '+{2:'двух',3:'трёх',4:'четырёх',5:'пяти',6:'шести',7:'семи',8:'восьми',9:'девяти'}.get(listeners,str(listeners))+' слушателей'
            return a,b,code,'утрата ремесла','голос'
        if code=='herd' and z.why=='follow':
            count=len({e.b for e in seq})
            if count<3:return
            a=f'Чары влекли зверей по следам {self.who(h,"g")}'
            count_word={3:'три единорога',4:'четыре единорога',5:'пять единорогов',6:'шесть единорогов',7:'семь единорогов'}.get(count,str(count)+' единорогов')
            b='Вслед за '+self.sex(h,'ним','ней')+' отправились даже '+count_word
            return a,b,code,'свита','единороги'

    def gift(self,e):
        h=e.a
        verb=self.v(h,'отдал')
        lead=self.who(h)
        who=self.person(e.b,h,'d',e.id)
        if e.delta['trouble']=='ashes':
            return 'По зимам у '+self.who(h,'g')+' сгорала половина сбережений, и однажды '+self.sex(h,'он','она')+' '+verb+' часть денег '+who
        if e.delta['trouble']=='silver':
            return f'По воле чар {lead} {verb} десятую часть денег чужому ребёнку'
        return f'Проклятие заставляло {self.who(h,"a")} кормить первого встречного, и однажды им '+self.v(e.b,'оказался')+' '+self.n(e.b)

