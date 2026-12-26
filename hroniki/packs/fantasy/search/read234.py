"""Shared two-sentence reader. Only journal pointers enter the renderer."""
from dataclasses import dataclass
from ..telling.russian import form
from ..telling.guild_reader import coins
from ..things.forms import SHAPES
from ..things.anatomy import GIFTS
from ..data.troubles_data import CURSES,LOSSES
from engine.runtime import YEAR

@dataclass(frozen=True)
class Line:
    hero:int
    root:int
    witness:int
    turn:int
    finish:int
    ids:tuple

def project(s):
    # Normalise both search formats. No score, method, side, vote or seed.
    ids={s['root'],s['turn'],s['finish'],s['witness']}
    ids.update(s.get('proof',[]))
    ids.update(s.get('post',[]))
    ids.update(s.get('costs',[]))
    for part in s.get('flags',{}).values():
        ids.update(part)
    return Line(s['hero'],s['root'],s['witness'],s['turn'],s['finish'],tuple(sorted(ids-{0})))

def cap(t):
    return t[:1].upper()+t[1:]

def years(n):
    return str(n)+(' лет' if 11<=n%100<=14 else {1:' год',2:' года',3:' года',4:' года'}.get(n%10,' лет'))

def ref(e,label):
    return next((n for n,t in e.refs.items() if t==label),0)

class Reader:
    def __init__(self,w):
        self.L=w.log
        self.p=w.p
        self.spouses={}
        self.birth={}
        for i,x in w.p.items():
            if len(x.parents)==2 and x.born<0:
                self.spouses[frozenset(x.parents)]=0
        for e in self.L[1:]:
            if e.kind=='marry':
                self.spouses.setdefault(frozenset((e.a,e.b)),e.id)
            if e.kind=='born':
                self.birth[e.c]=e.id
    def pick(self,k,a=None,b=None,c=None,why=None,before=None,latest=False):
        return next((e for e in (reversed(self.events) if latest else self.events) if e.kind==k
                      and (a is None or e.a==a) and (b is None or e.b==b) and (c is None or e.c==c)
                      and (why is None or e.why==why) and (before is None or e.id<before)),None)
    def use(self,*facts):
        for e in facts:
            if e:self.used.add(e if isinstance(e,int) else e.id)
    def sex(self,i,m,f):
        return f if self.p[i].female else m
    def v(self,i,stem):
        if not self.p[i].female:return stem
        if stem in ('смог','помог','обрёл'):return {'смог':'смогла','помог':'помогла','обрёл':'обрела'}[stem]
        if stem.endswith('лся'):return stem[:-2]+'ась'
        if stem.endswith('шёл'):return stem[:-2]+'ла'
        return stem+'а'
    def n(self,i,c='n'):
        self.named.add(i)
        return form(self.p[i].name,c)
    def job(self,i,c='n'):
        s=self.p[i].job
        if s=='певец' and c!='n':return 'певц'+dict(a='а',g='а',d='у',i='ом')[c]
        if s=='боец' and c!='n':return 'бойц'+dict(a='а',g='а',d='у',i='ом')[c]
        return form(s,c)
    def who(self,i,c='n'):
        return self.job(i,c)+' '+self.n(i,c)
    def kin(self,i,h,at=None):
        if not i or not h or i==h:return ''
        x,y=self.p[i],self.p[h]
        if h in x.parents:
            self.use(self.birth.get(i));return self.sex(i,'сын','дочь')
        if i in y.parents:
            self.use(self.birth.get(h));return self.sex(i,'отец','мать')
        if set(x.parents)&set(y.parents):
            self.use(self.birth.get(i),self.birth.get(h));return self.sex(i,'брат','сестра')
        bond=self.spouses.get(frozenset((i,h)))
        if bond is not None and bond<=(at or self.z.id):
            self.use(bond);return self.sex(i,'муж','жена')
        return ''
    def person(self,i,h,c='n',at=None):
        s=self.kin(i,h,at)
        if not s:return self.n(i,c)
        irregular={'отец':['отца','отца','отцу','отцом'],'мать':['мать','матери','матери','матерью'],
                   'дочь':['дочь','дочери','дочери','дочерью'],'муж':['мужа','мужа','мужу','мужем']}
        if c!='n' and s in irregular:return irregular[s]['agdi'.index(c)]
        if c=='i' and s in ('сын','брат'):return s+'ом'
        return form(s,c)
    def owner(self,i,h):
        return self.kin(i,h) or self.sex(i,'некромант','некромантка')
    def old(self,h,other):
        # Only a past interaction of the very same two participants.
        for e in self.events:
            if e.id>=self.r.id: break
            if {e.a,e.b}=={h,other} and e.kind in ('kill','remembered_aid','deny','spare','release','rob'):
                return e
        return None
    def work(self,job,target,h):
        who=self.person(target,h,'g' if job=='forge' else 'a')
        return dict(guard='охранять ',forge='ковать оружие для ',mend='лечить ',feed='кормить ',
                    rescue='спасать ').get(job,'работать на ')+who
    def dead(self):
        r,w,t,z=self.r,self.w,self.t,self.z
        v,n,p=self.v,self.n,self.person
        h=r.b; a=r.a;me=self.who(h);user=self.owner(a,h)
        pro=self.sex(h,'он','она'); obj=self.sex(h,'его','её')
        past=self.old(h,a)
        if r.kind=='soul_return':
            first=f'{cap(p(a,h))} {v(a,"вернул")} из царства мёртвых дух {self.who(h,"g")}'
        elif past and past.kind=='kill' and past.b==h:
            self.use(past)
            first=f'{user} {v(a,"убил")} {self.who(h,"a")}, а потом {v(a,"поднял")} {obj} из могилы'
        elif past and past.kind=='deny' and past.why=='serve' and past.a==h:
            self.use(past)
            first=f'{me} при жизни не {v(h,"смог")} поступить на службу к {n(a,"d")}, зато после смерти {self.sex(a,"тот","та")} {v(a,"поднял")} {obj} из могилы и {v(a,"заставил")} служить'
        else:
            if self.kin(a,h):
                first=f'{self.who(h,"a")} {v(a,"поднял")} из могилы {self.sex(h,"его","её")} {user}'
            else:
                first=f'{user} {n(a)} {v(a,"поднял")} из могилы {self.who(h,"a")}'
        if r.kind=='dead_rise':
            first+=f' и {v(a,"забрал")} в своё войско'
        forced=self.pick('forced_service',h)
        love=self.pick('deathless_love',a,h)
        ask=self.pick('ask_rest',b=h,latest=True)
        keep=self.pick('keep_bound',a,h,latest=True)
        service=next((e for e in self.events if e.kind in ('magic_forge','magic_work','magic_shift')
                    and e.b==h and e.c and ask and e.c==ask.a and e.id<ask.id),None)
        if forced:
            self.use(forced,self.pick('bind_struggle',h))
            if forced.b==a:
                task=self.work(forced.delta['job'],forced.b,h)
                target=n(forced.b,'a')
                task=task.replace(target,self.sex(a,'своего убийцу','свою убийцу'))
                trial=self.pick('bind_struggle',h)
                self.use(trial,self.pick('bind_counter',a,h))
                if z.id==forced.id:
                    return first,f'{n(h)} {v(h,"пытался")} ослушаться, но чары заставили {obj} {task}'
            else:
                task=self.work(forced.delta['job'],forced.b,h)
                if not self.kin(forced.b,h):
                    task=task.replace(n(forced.b,'a'),self.sex(forced.b,'давнего врага','давнюю недругу')).replace(n(forced.b,'g'),self.sex(forced.b,'давнего врага','давней недруги'))
                first+=f' и {v(a,"заставил")} {obj} {task}'
        elif love:
            self.use(love)
            first+=f' и {v(a,"влюбился")} в '+self.sex(h,'него','неё')
        elif service and z.kind!='keep_bound':
            self.use(service)
            job={'guard':'охранял','mend':'лечил','forge':'ковал'}.get(service.why,'работал')
            first+=f', и {pro} '+v(h,job)+(' оружие для ' if job=='ковал' else ' на ' if job=='работал' else ' ')+p(service.c,h,'g' if service.why=='forge' else 'a')
        if z.kind=='forced_service':
            order=self.pick('bind_struggle',h,a)
            counter=self.pick('bind_counter',a,h)
            self.use(order,counter)
            if order and counter and counter.delta.get('held'):
                return first,f'{n(h)} {v(h,"пытался")} воспротивиться, но не {v(h,"смог")} разорвать чары'
            return first,f'Даже после смерти {n(h)} не {v(h,"забыл")} прежней вражды с '+p(z.b,h,'i')
        if z.kind=='cure':
            make=ref(z,'remedy')
            if not make or self.L[make].c!=h or ref(self.L[make],'binding')!=r.id:
                raise ValueError('не установлен изготовитель')
            self.use(make)
            first+=', и '+n(h)+' '+v(h,'приготовил')+' лекарство от чумы'
            saved=[e for e in self.L[make+1:] if e.kind=='cure' and ref(e,'remedy')==make]
            self.use(*saved)
            amount=len({e.a for e in saved})
            return first,'Во время мора лекарство спасло '+(str(amount)+' человек, в том числе ' if amount>1 else '')+p(z.a,h,'a')+' '+n(h,'g')
        if z.kind=='leave_legion':
            price=self.pick('bind_price',b=h,latest=True)
            if not price:raise ValueError('нет цены')
            self.use(price,self.pick('bind_struggle',h))
            j=price.a
            if price.why=='sacrifice':
                paid={'sleep':'навсегда лишился сна','fear':'навсегда утратил страх'}.get(price.delta['loss'])
                if paid:
                    paid=' '.join(v(j,u) if u in ('лишился','утратил') else u for u in paid.split())
                else:
                    paid=v(j,'отдал')+' '+LOSSES[price.delta['loss']].price
            elif price.why=='relic':
                paid=v(j,'уничтожил')+' реликвию'
            else:paid=v(j,'заплатил')+' '+coins(price.delta['paid'])
            failed=[e for e in self.events if e.kind=='bind_counter' and e.b==h and e.c!=j and e.delta.get('held')]
            if failed:
                earlier=failed[0];self.use(earlier)
                first+=', и даже встреча с '+p(earlier.c,h,'i')+' не помогла '+n(h,'d')+' вырваться на волю'
            return first,f'За свободу {n(h,"g")} {self.sex(h,"его","её")} {p(j,h)} {paid}'
        if z.kind=='bind_freed':
            meeting=self.pick('bind_struggle',h,z.b)
            self.use(meeting,ref(z,'dead'))
            other='при встрече с '+p(meeting.c,h,'i')+' ' if meeting and meeting.c else ''
            return first,other+f'{n(h)} {v(h,"попытался")} разорвать чары, но свободу {v(h,"получил")} лишь со смертью '+self.sex(a,'хозяина','хозяйки')
        if z.kind=='reject_aid':
            self.use(self.pick('recoil',h,z.b))
            other=p(z.b,h)
            if a!=z.b and self.kin(z.b,h):
                other+=' '+n(h,'g')
            if a==z.b:other='но '+self.sex(a,'он сам','она сама')
            job=z.delta['job']
            text='от защиты' if job=='guard' else 'от помощи'
            return first,f'{other} {v(z.b,"испугался")} и {v(z.b,"отказался")} {text} '+(n(h,'g') if a==z.b else self.sex(h,'покойного','покойной'))
        if z.kind=='defy_order':
            return first,f'{n(h)} {v(h,"отказался")} '+self.work(z.delta['job'],z.b,h)
        if z.kind in ('keep_bound','rest_granted','unbound') and ask:
            self.use(ask)
            j=ask.a; kin=p(j,h)
            link=self.old(j,a)
            if link and link.kind=='deny' and link.why=='family' and link.a==j:
                self.use(link)
                first=f'{self.who(j)} {v(j,"предложил")} {n(a,"d")} брак, но {v(j,"получил")} отказ'
                return first,f'Позже {n(a)} {v(a,"поднял")} из могилы {p(h,j,"a")} {n(j,"g")}, но на этот раз {v(a,"уступил")} '+self.sex(j,'его','её')+' просьбе и '+v(a,'отпустил')+' '+self.sex(h,'покойного','покойную')
            if z.kind=='rest_granted' or (z.kind=='unbound' and z.why=='rest'):
                self.use(self.pick('rest_granted',a,h))
                return first,f'{kin} {n(h,"g")} {v(j,"уговорил")} '+(n(a,'a') if a in self.named else self.sex(a,'некроманта','некромантку'))+f' вернуть {obj} в могилу'
            if keep:
                self.use(keep)
                opposition=self.pick('village_plea',b=h,c=j,latest=True)
                if z.kind=='keep_bound' and opposition and not love:
                    self.use(opposition)
                    work=self.L[ref(opposition,'evidence')]
                    self.use(work)
                    detail={'guard':'охранял','mend':'лечил','forge':'вооружил','feed':'накормил','rescue':'спас'}.get(work.why)
                    if detail:
                        witness=opposition.a
                        first+=f', и {n(h)} {v(h,detail)} {self.job(witness,"a")}'
                        return first,f'Когда {kin} {n(h,"g")} {v(j,"попросил")} вернуть {obj} в могилу, {self.job(witness)} {v(witness,"воспротивился")}, и {p(a,h) if self.kin(a,h) else n(a)} {v(a,"оставил")} {n(h,"a")} на службе'
                if z.kind=='keep_bound' and love:
                    cost=keep.delta.get('paid')
                    return first,f'{kin} {n(h,"g")} {v(j,"попросил")} вернуть {obj} в могилу, но {n(a)} '+(f'даже {v(a,"заплатил")} {coins(cost)}, чтобы не расставаться с '+n(h,'i') if cost else v(a,'отказал'))
                end=f'{kin} {n(h,"g")} {v(j,"просил")} вернуть {obj} в могилу, но {user} {v(a,"отказал")}'
                if z.kind=='unbound' and z.why=='owner':
                    end+=', и лишь со смертью '+(p(a,h,'g') if self.kin(a,h) else n(a,'g') if a in self.named else self.sex(a,'хозяина','хозяйки'))+f' {n(h)} {v(h,"обрёл") if not self.p[h].female else "обрела"} покой'
                return first,end
        if z.kind in ('magic_work','magic_shift','magic_forge'):
            span=(z.day-r.day)//YEAR
            task=self.work(z.why,z.c,h)
            seen=[e for e in self.events if e.kind in WORKS and e.b==h and e.c and e.why==z.why]
            self.use(*seen)
            if span>1:
                when='даже через '+years(span)+' после поднятия '
            else:when='потом '
            distinct=len({e.c for e in seen})
            if distinct>2:
                task=task.replace(n(z.c,'g'),'других жителей').replace(n(z.c,'a'),'других жителей')
            if keep and ask:
                self.use(keep,ask)
                if ask.a!=z.c and self.kin(ask.a,h) and self.kin(ask.a,h)==self.kin(z.c,h):
                    return first,f'Один из '+obj+' сыновей просил вернуть отца в могилу, но '+n(h)+' остался на службе и охранял другого' if not self.p[h].female and self.kin(ask.a,h)=='сын' and z.why=='guard' else f'{n(ask.a)} {v(ask.a,"просил")} отпустить {n(h,"a")}, но {n(h)} {v(h,"продолжал")} {task}'
                return first,f'{p(ask.a,h)} {n(h,"g")} {v(ask.a,"просил")} вернуть {obj} в могилу, но {when}{n(h)} {v(h,"продолжал")} {task}'
            if distinct>2 and z.why=='forge':
                return first,'За '+years(span)+' мёртв'+self.sex(h,'ый ','ая ')+n(h)+' '+v(h,'выковал')+' оружие для '+str(distinct)+' жителей'
            return first,when+f'{n(h)} {v(h,"продолжал")} {task}'
        if z.kind=='law_wage':
            strike=ref(z,'cause');self.use(strike)
            if w.kind=='magic_forge':
                self.use(w)
                first=first.replace(' и '+v(a,'влюбился'),', '+v(a,'заставил')+' её ковать оружие и '+v(a,'влюбился')) if self.p[h].female else first.replace(' и '+v(a,'влюбился'),', '+v(a,'заставил')+' его ковать оружие и '+v(a,'влюбился'))
            return first,f'{n(h)} {v(h,"бросил")} работу и {v(h,"вернулся")} к ней, лишь когда {n(a)} {v(a,"заплатил")} {p(z.c,h,"d")} {n(h,"g")} {coins(z.delta["amount"])}'
        raise ValueError(z.kind)


    def curse(self):
        r,w,t,z=self.r,self.w,self.t,self.z
        v,p,n=self.v,self.person,self.n
        h=r.a;lead=self.who(h);pro=self.sex(h,'он','она');obj=self.sex(h,'его','её')
        code=r.delta['trouble']
        first=f'{lead} '+v(h,'попал')+' под проклятие «'+CURSES[code].title+'»'
        if w.kind=='harm_effect' and w.why=='convert':
            first=f'Проклятие превратило в репу все деньги {self.who(h,"g")} — {coins(w.delta["amount"])}'
        if z.kind=='settle':
            loan=self.pick('borrow',h)
            if not loan:raise ValueError('нет займа')
            self.use(loan,w)
            again=next((e for e in self.L[loan.id+1:z.id] if e.kind=='harm_effect' and e.why=='convert'
                        and e.delta.get('source')==r.id and e.a==h),None)
            self.use(again)
            amount=coins(loan.delta['loan'])
            last=f'{n(h)} {v(h,"занял")} у {p(loan.b,h,"g")} {amount}'
            if again:last+=', в репу превратились ещё '+coins(again.delta['amount'])
            return first,last+', а вернуть пришлось '+coins(z.delta['paid'])
        if w.kind=='harm_choice' and w.why=='beast':
            self.use(w)
            j=w.b;rel=p(j,h,'a',w.id)
            prev=self.old(h,j)
            first=lead+' '+v(h,'стал')+' оборотнем и в полнолуние '+v(h,'напал')+' на '+rel
            if r.why=='curse_pass':
                move=ref(r,'cause')
                origin=ref(self.L[move],'cause') if move else 0
                if origin and self.L[origin].kind=='kill' and self.L[origin].a==h:
                    self.use(move,origin)
                    first=lead+' '+v(h,'убил')+' оборотня, '+v(h,'унаследовал')+' его проклятие и в полнолуние '+v(h,'напал')+' на '+rel
            attacks=[e for e in self.L[w.id:z.id+1] if e.kind=='harm_choice' and e.why=='beast' and e.b==j and e.delta.get('source')==r.id]
            if len(attacks)>1 and z.kind in ('spare','kill'):
                self.use(*attacks)
                first=lead+' '+v(h,'стал')+' оборотнем и в полнолуние раз за разом '+v(h,'нападал')+' на '+rel
            if prev and prev.kind=='deny' and prev.why=='serve' and not self.kin(h,j):
                self.use(prev)
                first=f'{lead} {v(h,"просился")} на службу к {n(j,"d")}, а получив отказ, позднее '+v(h,'стал')+' оборотнем и в полнолуние '+v(h,'напал')+' на '+n(j,'a')
            if prev and prev.kind=='remembered_aid':
                self.use(prev)
                if prev.a==h:
                    first=f'{lead} {v(h,"заплатил")} за снятие проклятия с '+p(j,h,'g')+f', а потом {self.sex(h,"сам","сама")} {v(h,"стал")} оборотнем и в полнолуние {v(h,"напал")} на '+self.sex(j,'него','неё')
            if t.kind=='spare' and t.id<w.id and t.a==j and t.b==h:
                self.use(t)
                first=f'{lead} {v(h,"стал")} оборотнем и в полнолуние {v(h,"напал")} на {rel}, '+self.sex(j,'который','которая')+' прежде '+v(j,'пощадил')+' '+obj
            if z.kind in ('spare','kill'):
                reply=self.pick('wolf_answer',why='avenge')
                self.use(reply,ref(z,'cause'))
                if z.a==j and z.b==h:
                    if len(attacks)>2 and z.kind=='spare':
                        first=lead+' '+v(h,'стал')+' оборотнем и за время действия проклятия '+str(len(attacks))+' раз '+v(h,'нападал')+' на '+rel
                        return first,f'{p(j,h)} {v(j,"напал")} на {n(h,"a")} в отместку и {v(j,"победил")}, но так и не {v(j,"убил")} '+p(h,j,'a')
                    last=f'{p(j,h)} '+v(j,'решил')+' отомстить, но, одолев '+n(h,'a')+', '+v(j,'пощадил')+' '+obj if z.kind=='spare' else f'{p(j,h)} {v(j,"убил")} {n(h,"a")} в отместку за нападение'
                else:
                    last=f'{p(j,h)} '+self.sex(j,'пришёл','пришла')+' мстить, но '+n(z.a)+' '+v(z.a,'победил')+' и '+v(z.a,'пощадил' if z.kind=='spare' else 'убил')+' '+self.sex(z.b,'его','её')
                return first,last
            if z.kind=='wolf_answer':
                reply=self.pick('wolf_answer',why='avenge')
                self.use(reply)
                if reply and reply.a!=z.a:
                    if t.kind=='wolf_answer':self.use(t)
                    return first,f'{p(reply.a,j)} {n(j,"g")} {v(reply.a,"решил")} отомстить, а {p(z.a,j)} {v(z.a,"решил")} в следующее полнолуние стеречь оборотня'
                return first,f'{p(z.a,h)} {n(h,"g") if self.kin(z.a,h) else ""} {v(z.a,"решил")} в следующее полнолуние не спускать с '+self.sex(h,'него','неё')+' глаз'
        if z.kind=='curse_pass':
            cause=ref(z,'cause');self.use(cause)
            if not cause or self.L[cause].kind!='kill' or self.L[cause].a!=z.a or self.L[cause].b!=z.b:
                raise ValueError('не подтверждено наследование')
            if w.why=='quarrel':
                self.use(w)
                first=lead+' '+v(h,'попал')+' под проклятие, которое не позволяло прощать обидчиков, и '+v(h,'поссорился')+' с '+p(w.b,h,'i')
            last=f'Когда {self.who(z.a)} {v(z.a,"убил")} {n(h,"a")}, проклятие перешло к '+self.sex(z.a,'нему','ней')
            if w.why=='beast':
                caught=self.pick('harm_choice',h,w.b,why='restrained')
                if caught:
                    self.use(caught,self.pick('wolf_answer',w.b,h,why='guard'))
                    first+=', но в одно из следующих полнолуний '+p(w.b,h)+' '+v(w.b,'сумел')+' удержать '+obj
            if t.kind=='keep_bound':
                plea=self.pick('ask_rest',h,t.b)
                if plea:
                    self.use(plea,t)
                    last=f'{n(h)} не '+v(h,'смог')+' выпросить покой для поднятого из могилы '+p(t.b,h,'g')+', а после '+self.sex(h,'его','её')+' гибели проклятие досталось '+self.sex(h,'его','её')+' убийце'
            return first,last
        if z.kind=='harm_choice':
            j=z.b
            past=self.old(h,j)
            if past and past.kind=='remembered_aid' and past.a==j:
                self.use(past)
                first=f'Когда {self.who(h,"a")} прокляли, {p(j,h)} {v(j,"заплатил")} за снятие чар'
            elif self.kin(j,h)=='муж' or self.kin(j,h)=='жена':
                first=f'{lead} '+v(h,'заключил')+' брак с '+n(j,'i') if self.p[j].female==self.p[h].female else f'{lead} '+self.sex(h,'взял в жёны '+n(j,'a'),'вышла замуж за '+n(j,'a'))
            if z.why=='forget':
                cause='после путешествия' if code=='wax' else 'стоило '+n(h,'d')+' выйти за дверь'
                if code=='wax':
                    return first,f'Но новые чары меняли черты {n(h,"g")} после каждой поездки, и однажды {p(j,h)} не {v(j,"узнал")} '+obj
                return first,f'Проклятие действовало безотказно — {cause}, и {p(j,h)} тут же '+v(j,'забывал')+' '+obj
            if z.why=='reject':
                return first,f'Новые чары внушали страх каждому, кого {n(h)} '+v(h,'любил')+', и теперь '+p(j,h)+' '+v(j,'боялся')+' '+obj
            if z.why=='quarrel':
                return first,f'Новое проклятие обращало приветствия в оскорбления, и {n(h)} '+v(h,'поссорился')+' с '+p(j,h,'i')
        if z.kind=='cleanse':
            if t.kind=='remembered_aid':
                self.use(t)
                if w.why=='gift':
                    self.use(w)
                    first=f'Проклятие грозило каждую зиму сжигать половину сбережений {self.who(h,"g")}, и {pro} {v(h,"отдал")} часть денег '+p(w.b,h,'d')
                return first,p(t.a,h)+' '+n(h,'g')+' '+v(t.a,'заплатил')+' за снятие чар, и проклятие отступило'
            if t.kind=='redirect':
                self.use(t,w)
                before=GOAL.get(t.delta['former']);after=GOAL.get(t.why)
                if before and after:
                    first=f'{lead} '+v(h,'хотел')+' '+before+', но после проклятия '+('все, кого '+pro+' '+v(h,'любил')+', начинали '+obj+' бояться' if code=='dread' else CURSES[code].effect)
                    return first,f'{n(h)} '+v(h,'решил')+' '+after+', а позднее '+self.sex(h,'сумел','сумела')+' снять проклятие'
        raise ValueError(z.kind)
    def shape(self):
        r,z=self.r,self.z
        h=r.a;n,v,p=self.n,self.v,self.person
        graft=self.pick('organ_graft',h)
        if graft:
            self.use(graft)
            j=graft.b
            first=f'{self.who(j)} '+v(j,'пересадил')+' '+self.who(h,'d')+' '+GIFTS[graft.delta['species']].name
            loss=LOSSES.get(graft.delta.get('price'))
            first+=', и '+n(h)+' '+(v(h,'потерял')+' '+loss.price+' и ' if loss else '')+v(h,'стал')+' '+SHAPES[r.why].title
        else:first=self.who(h)+' '+v(h,'стал')+' '+SHAPES[r.why].title
        if z.kind=='form_mercy':
            other=self.t
            if other.kind in ('form_take','form_still'):
                self.use(other)
                op=v(h,'отнял')+' у '+n(other.b,'g')+' деньги' if other.kind=='form_take' else v(h,'опутал')+' паутиной '+n(other.b,'a') if other.why=='spider' else v(h,'обратил')+' в камень '+n(other.b,'a')
                first+=', а позже '+op
            person={'friend':self.sex(z.b,'друга','подругу'),'helper':self.sex(z.b,'благодетеля','благодетельницу'),
                    'beloved':self.sex(z.b,'возлюбленного','возлюбленную')}.get(z.delta.get('relation')) or p(z.b,h,'a')
            return first,'Но однажды '+n(h)+' '+v(h,'узнал')+' '+person+' и не '+v(h,'тронул')+' '+self.sex(z.b,'его','её')
        if z.kind=='form_life':
            raised=ref(z,'proof')
            if raised:
                self.use(raised)
                first=self.who(h)+' '+v(h,'поднял')+' из могилы '+self.who(z.b,'a')+', а потом '+v(h,'стал')+' личом'
            return first,'Когда '+n(h)+' '+v(h,'должен' if not self.p[h].female else 'должн')+' '+self.sex(h,'был','была')+' погибнуть, вместо '+self.sex(h,'него','неё')+' рассыпался в прах '+n(z.b)
        op=self.w
        self.use(op)
        if op.kind=='form_still':
            last=n(h)+' '+(v(h,'опутал')+' паутиной '+n(op.b,'a') if op.why=='spider' else v(h,'обратил')+' в камень '+n(op.b,'a')+' на полгода')
        elif op.kind=='form_take':
            last=n(h)+' '+v(h,'отнял')+' у '+n(op.b,'g')+' '+coins(op.delta['stolen'])
        else:raise ValueError(op.kind)
        if z.kind in ('kill','spare'):
            if z.a==op.b and z.b==h:
                return first,last+', но впоследствии '+self.sex(z.a,'тот','та')+' '+v(z.a,'убил' if z.kind=='kill' else 'пощадил')+' '+self.sex(h,'его','её')
            return first,last+', а позже '+n(z.a)+' '+v(z.a,'убил' if z.kind=='kill' else 'пощадил')+' '+n(z.b,'a')
        return first,last
    def song(self):
        e=self.z
        if e.kind!='legend_rescue' or self.r.delta['fact']!=e.delta['fact']:
            raise ValueError('не подтверждено спасение песней')
        deed=self.L[e.delta['fact']]
        self.use(deed)
        hero=self.who(e.a)
        last='Когда '+self.n(e.a)+' '+self.sex(e.a,'должен был','должна была')+' умереть, память об этом подвиге '+('единственного слушателя ' if e.delta['count']==1 else '')+'спасла '+self.sex(e.a,'его','её')
        if deed.kind=='release':
            first=hero+' '+self.v(e.a,'освободил')+' из плена '+self.person(deed.delta.get('free',deed.b),e.a,'a')+', и об этом сложили песню'
        else:
            first='О подвиге '+self.who(e.a,'g')+' сложили песню'
        return first,last

    def relic(self):
        z=self.z
        mark=self.L[ref(z,'memory')]
        origin=self.L[ref(mark,'cause')]
        h=origin.a;j=origin.delta.get('free',origin.b)
        if origin.kind!='release' or j!=z.b:raise ValueError('нет подтверждения спасения')
        self.use(mark,origin)
        first=self.who(h)+' '+self.v(h,'освободил')+' из плена '+self.person(j,h,'a')+', и '+self.sex(h,'его','её')+' '+z.delta['gear']+' запомнили это спасение'
        contest=self.L[ref(self.L[ref(z,'blow')],'contest')]
        prisoner=ref(contest,'motive')
        self.use(contest)
        if prisoner and self.L[prisoner].kind=='capture' and self.L[prisoner].a==h and self.L[prisoner].b==j:
            self.use(prisoner)
            first+=', а позже '+self.n(h)+' '+self.sex(h,'сам','сама')+' '+self.v(h,'взял')+' '+self.sex(j,'его','её')+' в плен'
        last='Когда '+self.person(j,h)+' '+self.v(j,'попытался')+' бежать, '+z.delta['gear']+' не дали '+self.n(z.a,'d')+' убить '+self.sex(j,'его','её')
        return first,last
    def read(self,s):
        self.plan=s
        self.used=set()
        self.named=set()
        self.r,self.w,self.t,self.z=(self.L[n] for n in (s.root,s.witness,s.turn,s.finish))
        self.events=[self.L[n] for n in s.ids]
        self.use(self.r,self.z)
        handler={'bind_body':self.dead,'soul_return':self.dead,'dead_rise':self.dead,'hex':self.curse,
                 'form_change':self.shape,'relic_awake':self.relic,'legend_origin':self.song}[self.r.kind]
        a,b=handler()
        text=' '.join((cap(a)+'. '+cap(b)+'.').split())
        import re
        visible=[i for i in self.named if any(re.search(r'\b'+form(self.p[i].name,c)+r'\b',text) for c in 'ngadi')]
        return dict(text=text,used=sorted(self.used),names=sorted(visible))

WORKS={'magic_forge','magic_work','magic_shift','magic_rescue'}
GOAL={'family':'создать семью','rich':'разбогатеть','serve':'поступить на службу','learn':'выучиться ремеслу',
      'hunt':'одолеть чудовище','avenge':'отомстить'}

