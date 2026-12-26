"""A short preview of a selected proof. No candidate scoring, seeds or casting."""
from collections import defaultdict
from .read234 import Reader,cap,years,ref,coins,SHAPES,GIFTS,LOSSES,project
from ..deeds.epics import FEATS

class Pitch(Reader):
    def __init__(self,w):
        super().__init__(w)
        self.effects=defaultdict(list)
        for e in self.L[1:]:
            if e.kind in ('maim','harm_choice','unbound','attack'):
                for i in e.refs:self.effects[i].append(e)

    def v(self,i,stem):
        if self.p[i].female and stem in ('вышел','поклялся','спас','погиб'):
            return {'вышел':'вышла','поклялся':'поклялась','спас':'спасла','погиб':'погибла'}[stem]
        return super().v(i,stem)

    def via(self,e,*tags):
        for tag in tags:
            if not e:return
            n=ref(e,tag)
            if not n:return
            self.use(n);e=self.L[n]
        return e

    def obj(self,i):
        return self.sex(i,'его','её')

    def span(self,x,y):
        d=(y.day-x.day)//360
        return 'Через '+years(d) if d>0 else 'Вскоре'

    def brief(self,s):
        self.used=set();self.named=set()
        self.h=s['hero']
        self.r,self.w,self.t,self.z=(self.L[s[k]] for k in ('root','witness','turn','finish'))
        self.events=[self.L[n] for n in sorted(set(s['proof']+s['arc']['evidence']))]
        self.use(self.r,self.w,self.z,s['arc']['actor'])
        method=dict(bind_body=self.burial,dead_rise=self.freedom,form_change=self.body,
                    hex=self.beast,legend_origin=self.verse,relic_awake=self.item)
        lines=method[self.r.kind]()
        lines=[cap(' '.join(x.split()))+'.' for x in lines if x]
        if not 3<=len(lines)<=5:raise ValueError('длина')
        return dict(lines=lines,used=sorted(self.used))

    def beast(self):
        r,u,z,n,v=self.r,self.w,self.z,self.n,self.v
        a,b=u.a,u.b
        spouse=self.kin(a,b,u.id)
        if u.why!='beast':raise KeyError(u.why)
        death=self.via(r,'cause','cause') if r.why=='curse_pass' else None
        previous=self.via(death,'decision','motive','cause') if death else None
        if death and death.kind=='kill' and death.a==a:
            first=self.who(a)+' '+v(a,'убил')+' оборотня'
            if previous and previous.kind=='harm_choice' and previous.why=='beast':
                first+=', отомстив за нападение на '+self.person(previous.b,a,'a',death.id)
            first+=', и проклятие перешло на '+self.sex(a,'него','неё') if previous and previous.kind=='harm_choice' and previous.why=='beast' else ' и унаследовал'+self.sex(a,'','а')+' проклятие'
            second='В полнолуние '+n(a)+' '+v(a,'обернулся')+' волком и '+v(a,'набросился')+' на '+self.person(b,a,'a',u.id)+' '+(n(b,'a') if spouse else '')
        else:
            bond=self.pick('marry')
            if bond and {bond.a,bond.b}=={a,b}:
                self.use(bond)
                first=self.who(b)+' и '+self.who(a)+' поженились'
                second=('Ещё до свадьбы ' if r.id<bond.id else 'После свадьбы ')+n(a,'a')+' прокляли, и в полнолуние '+self.sex(a,'он стал','она стала')+' обращаться в волка'
                first=[first,second]
            else:
                first=self.who(a)+' из-за проклятия в полнолуние '+v(a,'обращался')+' в волка'
            second='В волчьем обличье '+n(a)+' '+v(a,'напал')+' на '+self.person(b,a,'a',u.id)
            if spouse:second+=' '+n(b,'a')
        lines=first if isinstance(first,list) else [first]
        lines.append(second)
        verdict=self.pick('judgement',a=z.a,b=z.b,latest=True)
        self.use(verdict)
        if z.kind=='spare' and verdict:
            lines.append(n(b)+' '+v(b,'решил')+' отомстить, но, одолев '+self.person(a,b,'a',z.id)+', '+v(b,'пощадил')+' '+self.obj(a))
            if not verdict.delta['former_friend'] and not spouse:lines.append('Вчерашние враги стали друзьями')
        elif z.a==a:
            lines.append(n(b)+' '+v(b,'попытался')+' отомстить, но в схватке '+n(a)+' '+v(a,'убил')+' '+self.obj(b))
        else:
            lines.append(n(z.a)+' '+v(z.a,'отомстил')+' за нападение и '+v(z.a,'убил' if z.kind=='kill' else 'пощадил')+' '+n(z.b,'a'))
        return lines

    def body(self):
        r,u,z,n,v=self.r,self.w,self.z,self.n,self.v
        a,b=r.a,u.b
        if u.kind=='form_life':
            pawn=self.via(u,'proof')
            death=self.via(pawn,'dead')
            first=self.sex(a,'Некромант ','Некромантка ')+n(a)
            if death and death.kind=='kill' and death.a==a and death.b==b:
                first+=' '+v(a,'убил')+' '+self.who(b,'a')+', а потом '+v(a,'поднял')+' '+self.obj(b)+' из могилы'
            else:first+=' '+v(a,'поднял')+' из могилы '+n(b,'a')
            return [first,n(a)+' '+v(a,'стал')+' личом и '+v(a,'связал')+' свою жизнь с мертвецами первого войска',
                    self.span(r,z)+(' за '+n(a,'i')+' пришла старость' if z.delta['cause']=='age' else ' пришёл смертный час'),
                    'Вместо '+n(a,'g')+' в прах '+v(b,'рассыпался')+' '+n(b)+(' — последний из тех, кто хранил её жизнь' if not z.delta['left'] and self.p[a].female and not self.p[b].female else '')]
        g=self.pick('organ_graft',a=a)
        if not g:raise KeyError('organ_graft')
        self.use(g)
        gift=GIFTS[g.delta['species']]
        first=self.who(a)+' '+v(a,'решился')+' испытать на себе силу чудовища, и '+self.who(g.b)+' '+v(g.b,'пересадил')+' '+self.sex(a,'ему','ей')+' '+gift.name
        if g.b!=b:
            first=self.who(a)+' '+v(a,'согласился')+' на пересадку, и '+self.job(g.b)+' '+v(g.b,'пересадил')+' '+self.sex(a,'ему','ей')+' '+gift.name
        loss=next((e for e in self.effects[g.id] if e.kind=='maim' and e.a==a),None)
        price=''
        if loss:
            self.use(loss)
            price=v(a,'потерял')+' '+LOSSES[loss.delta['loss']].price
            forget=next((e for e in self.effects[loss.id] if e.why=='forget' and e.b),None)
            if forget:
                self.use(forget)
                price=v(a,'забыл')+' '+self.person(forget.b,a,'a',forget.id)
                if self.kin(forget.b,a,forget.id):price+=' '+n(forget.b,'a')
        second=('В уплату за это ' if price else '')+n(a)+' '+(price+', а вскоре ' if price else '')+v(a,'стал')+' '+SHAPES[r.why].title
        past=self.pick('spare',a,b,before=u.id)
        intro=''
        if past:
            self.use(past)
            intro='Однажды '+n(a)+' '+v(a,'пощадил')+' '+self.who(b,'a')
        action=v(a,'отнял')+' у '+n(b,'g')+' '+coins(u.delta['stolen']) if u.kind=='form_take' else (
            v(a,'опутал')+' паутиной '+n(b,'a') if u.why=='spider' else v(a,'обратил')+' в камень '+n(b,'a'))
        attack=self.pick('attack',b,a,latest=True)
        if not attack:raise KeyError('attack')
        self.use(attack)
        last=n(b)+' '+v(b,'вышел')+' на охоту за '+self.sex(a,'ним','ней')
        if past and u.kind=='form_still':
            action=action.replace('паутиной '+n(b,'a'),self.obj(b)+' паутиной').replace(n(b,'a'),self.obj(b))
            intro+=', но вскоре '+action
            action=''
        if g.b==b:last='Тот самый '+self.job(b)+', что сделал пересадку, вышел на охоту за '+self.sex(a,'ним','ней') if not self.p[b].female else 'Та самая '+self.job(b)+', что сделала пересадку, вышла на охоту за '+self.sex(a,'ним','ней')
        result=v(z.a,'убил' if z.kind=='kill' else 'пощадил')
        if z.a==b:last+=' и '+result+' '+n(a,'a')
        else:last+=', но '+n(a)+' '+result+' '+self.obj(b)
        return [first,second,intro,self.span(past or r,u)+' '+n(a)+' '+action if action else '',last]

    def burial(self):
        r,n,v=self.r,self.n,self.v
        owner,b=r.a,r.b
        z=self.via(self.z,'cause') if self.z.kind=='unbound' else self.z
        ask=self.via(z,'evidence')
        if not ask or ask.kind!='ask_rest':raise KeyError('ask_rest')
        j=ask.a
        lines=[]
        nec=self.sex(owner,'некромант','некромантка')
        refusal=self.pick('deny',j,owner,why='serve',before=r.id)
        if refusal:
            self.use(refusal)
            lines.append(self.who(j)+' '+v(j,'просился')+' на службу к '+n(owner,'d')+', но '+self.obj(j)+' не взяли')
        who=self.person(b,j,'a',r.id) if self.h==j else self.who(b,'a')
        if self.h==j and self.kin(b,j,r.id):who+=' '+n(j,'g')
        intro=nec+' '+n(owner)+' '+v(owner,'поднял')+' из могилы '+who+' и '+v(owner,'заставил')+' служить себе'
        if refusal:intro=self.span(refusal,r)+' '+intro
        lines.append(intro)
        love=self.via(z,'love')
        if love:
            work=self.via(love,'evidence')
            if work and work.kind in ('magic_work','magic_shift') and work.why=='guard' and work.c==j:
                lines.append('По приказу '+n(owner,'g')+' мёртв'+self.sex(b,'ый ','ая ')+n(b)+' '+v(b,'охранял')+' свою '+self.person(j,b,'a',work.id) if self.kin(j,b,work.id)=='дочь' else n(b)+' '+v(b,'охранял')+' '+self.person(j,b,'a',work.id))
            lines.append(n(owner)+' '+v(owner,'полюбил')+' '+self.sex(b,'мертвеца','умершую'))
        petitioner=self.kin(j,b,ask.id)
        lead=(petitioner+' '+n(b,'g')+' '+n(j)) if petitioner else n(j)
        if self.h==j:lead=n(j) if refusal else self.who(j)
        if refusal:
            lines.append('Теперь '+n(j)+' '+v(j,'пришёл')+' к '+self.sex(owner,'нему','ней')+' с другой просьбой — отпустить '+self.person(b,j,'a')+' на покой')
        else:lines.append(lead+' '+v(j,'попросил')+' '+n(owner,'a')+' вернуть '+n(b,'a')+' в могилу')
        if z.kind=='keep_bound':
            lines.append(n(owner)+' '+v(owner,'отказал')+' и '+v(owner,'заплатил')+' '+coins(z.delta['paid'])+', чтобы не расставаться с '+n(b,'i'))
        else:
            opp=self.via(z,'opposition')
            prefix='Соседи просили оставить '+self.obj(b)+' у них, но ' if opp else ''
            lines.append(prefix+n(owner)+(' на этот раз ' if refusal else ' ')+v(owner,'согласился')+('' if refusal else ', и '+n(b)+' '+v(b,'обрёл')+' покой'))
        return lines


    def freedom(self):
        r,z,n,v=self.r,self.z,self.n,self.v
        h,j=z.a,z.b
        death=self.via(r,'dead')
        price=self.via(z,'price')
        prior=self.pick('marry')
        lines=[]
        if prior and h in (prior.a,prior.b) and j in (prior.a,prior.b):
            self.use(prior);lines.append(self.who(h)+' и '+n(j)+' поженились')
        if death and death.kind=='kill' and death.a==j:
            lines.append(n(j)+' '+v(j,'убил')+' '+self.who(h,'a'))
        lines.append(n(h,'a')+' после смерти подняли из могилы и забрали в войско мёртвых')
        lines.append('При встрече с '+n(j,'i')+' '+n(h)+' '+v(h,'восстал')+' против воли некроманта')
        cost={'relic':'уничтожить реликвию','bargain':'заплатить выкуп'}.get(price.why,'принести жертву')
        lines.append('Чтобы '+n(h)+' '+v(h,'вышел')+' из войска, '+n(j,'d')+' пришлось '+cost)
        return lines

    def verse(self):
        r,z,n,v=self.r,self.z,self.n,self.v
        fact=self.L[z.delta['fact']]
        self.use(fact)
        h=z.a
        if fact.kind=='release':
            freed=fact.delta.get('free',fact.c or fact.b)
            deed=v(h,'вызволил')+' из плена '+self.person(freed,h,'a',fact.id)
        elif fact.kind=='epic_win':deed=v(h,'сумел')+' '+FEATS[fact.delta['feat']]
        elif fact.kind=='kill':deed=v(h,'убил')+' '+n(fact.b,'a')
        elif fact.kind=='vault_open':deed=v(h,'открыл')+' сокровищницу'
        elif fact.kind=='pulled_out':deed=v(h,'спас')+' '+n(fact.b,'a')+' из-под завала' if fact.b else v(h,'выбрался')+' из-под завала'
        elif fact.kind=='make':deed=v(h,'выковал')+' оружие'
        else:raise KeyError(fact.kind)
        lines=[self.who(h)+' '+deed]
        singer=self.kin(r.b,h,r.id)
        if singer and r.b==z.b:
            lines.append('Среди первых, кто узнал о подвиге, была '+singer+' '+n(h,'g')+' '+n(r.b) if self.p[r.b].female else 'О подвиге сразу узнал '+singer+' '+n(h,'g'))
        alive=self.pick('legend_lives')
        self.use(alive)
        blow=self.via(z,'blow')
        lines.append(('О подвиге сложили песню, способную отвести смертельный удар' if blow and blow.kind=='win'
                      else 'Пока жила песня об этом подвиге, даже старость могла отступить' if z.delta.get('cause')=='age'
                      else 'Память о подвиге могла спасти жизнь '+n(h,'g')))
        if blow and blow.kind=='win':
            lines.append(self.span(r,z)+' '+n(h)+' '+v(h,'проиграл')+' бой'+(' во время набега' if blow.why=='raid' else '')+', и '+self.sex(h,'ему','ей')+' грозила смерть')
        else:
            lines.append(self.span(r,z)+' '+n(h)+' '+v(h,'умирал')+(' от старости' if z.delta.get('cause')=='age' else ' от чумы' if z.delta.get('cause')=='plague' else ''))
        if singer and r.b==z.b:lines.append(n(r.b)+' всё ещё помнил'+self.sex(r.b,'','а')+' песню, и это спасло '+n(h,'a'))
        else:
            who=self.kin(z.b,h,z.id)
            if who:
                lines.append('Среди тех, кто всё ещё помнил песню, '+self.sex(z.b,'был','была')+' '+self.obj(h)+' '+who+' '+n(z.b)+', и '+n(h)+' '+v(h,'остался')+' в живых')
            elif z.delta['count']==1:lines.append('Песню помнил всего один человек, но и этого хватило, чтобы спасти '+n(h,'a'))
            else:
                count=z.delta['count']
                how='ещё '+str(count)+' человек' if count%10 not in (1,2,3,4) or 10<=count%100<=14 else 'несколько человек'
                lines.append('Но песню помнили '+how+', и теперь уже она спасла '+n(h,'a'))
        return lines

    def item(self):
        z,n,v=self.z,self.n,self.v
        hit=self.via(z,'blow')
        attack=self.via(hit,'contest')
        a,b=attack.a,attack.b
        vow=self.via(attack,'vow')
        lines=[]
        if self.t.kind=='marry':
            self.use(self.t)
            lines.append(self.who(a)+' '+'вышла замуж за'+' '+self.who(b,'a') if self.p[a].female else self.who(a)+' и '+self.who(b)+' поженились')
        if self.t.kind=='form_still':
            self.use(self.t)
            lines.append(n(self.t.a)+' '+v(self.t.a,'опутал' if self.t.why=='spider' else 'обратил')+' '+self.who(self.t.b,'a')+(' паутиной' if self.t.why=='spider' else ' в камень'))
        if vow and vow.delta.get('feat')=='necromancer':
            source=self.via(self.via(vow,'cause'),'origin')
            if source and source.kind=='dead_rise' and source.a==b:
                lines.append('Когда '+n(b)+' '+v(b,'начал')+' поднимать мертвецов, '+n(a)+' '+v(a,'поклялся')+' остановить '+self.obj(b))
        if self.t.kind=='spare':
            self.use(self.t)
            lines.append(n(self.t.a)+' однажды '+v(self.t.a,'пощадил')+' '+n(self.t.b,'a'))
        mark=self.via(z,'memory')
        if mark:
            deed=self.via(mark,'cause')
            if deed.kind=='release':
                lines.append(self.who(deed.a)+' '+v(deed.a,'освободил')+' из плена '+self.person(z.b,deed.a,'a')+' '+(n(z.b,'a') if self.kin(z.b,deed.a) else ''))
        subject=n(a) if lines else self.who(a)
        lines.append(subject+' '+v(a,'одолел')+' '+self.person(b,a,'a') if hit.a==a else subject+' '+v(a,'напал')+' на '+self.person(b,a,'a')+' и '+v(a,'проиграл'))
        saved=z.delta['saved']
        title=z.delta['title']
        gear=z.delta['gear']
        if mark:
            lines.append('Доспех помнил это спасение и не дал '+n(z.a,'d')+' убить '+n(saved,'a'))
        else:
            ending=self.aux(gear)[3:]
            lines.append('Но '+gear+' «'+title+'» сам'+ending+' '+('отбил' if z.why=='parry' else 'принял')+ending+(' на себя' if z.why!='parry' else '')+' смертельный удар и умолк'+ending)
            lines.append(n(saved)+' '+v(saved,'остался')+' в живых')
        return lines

    def aux(self,gear):
        if gear in ('латы','доспехи'):return 'были'
        if gear.endswith(('а','я')) or gear=='цепь':return 'была'
        if gear.endswith(('о','ё','е')):return 'было'
        return 'был'

