"""Четвёртый круг. Память направлена от свидетеля к участнику.
Клятвы внутри семьи действуют наравне с уже начатыми большими целями.
"""
from dataclasses import dataclass,field
from collections import defaultdict
from .loyalty import Fellowship
from engine.model import because
from ..telling.guild_reader import coins

SOCIAL={'attachment','family_call','renounce','bond_promise','kept_word','broken_word',
        'foster','blood_feud','bequest_vow','apprentice_heir','lapsed_word'}
FEELINGS=('love','friendship','rivalry','envy','gratitude','hatred')
NOTICES={'practice','hunger','treat','outbid','aid','marry','born','ransom','release',
         'turn','share','cheat','spare','study','rob','win'}


@dataclass
class Feeling:
    love:int=0
    friendship:int=0
    rivalry:int=0
    envy:int=0
    gratitude:int=0
    hatred:int=0
    memory:list=field(default_factory=list)

    def regard(self):
        return (self.love+self.friendship+self.gratitude-self.hatred-self.envy)//10


@dataclass
class Promise:
    start:int
    arc:object
    outcome:int=0


class SocialWorld(Fellowship):

    def __init__(self,*args,**kwargs):
        self.sentiments={}
        self.promises={}
        self.outstanding={}
        self.guards_of=defaultdict(dict)
        self.dependents=defaultdict(dict)
        self.impressions_due=[]
        self.life_index={}
        self.legacy_index={}
        self.family_calls=set()
        super().__init__(*args,**kwargs)
        for x in self.p.values():
            if x.beast:
                continue
            if x.spouse:
                self.feel(x.id,x.spouse,'love',30+x.values['family']//2,0)
            for i in (*x.parents,*x.children):
                self.feel(x.id,i,'love',30+x.values['family']//2,0)
            for i in x.friends:
                self.feel(x.id,i,'friendship',40,0)

    def kin(self,x):
        family=super().kin(x)
        for table in (self.guards_of,self.dependents):
            extra=table.get(x.id)
            if extra:
                family.extend([i for i in extra if i not in family and self.p[i].alive])
        return family

    def feel(self,i,j,kind,amount,source):
        if not i or not j or i==j or self.p[i].beast or self.p[j].beast:
            return
        relation=self.sentiments.setdefault((i,j),Feeling())
        old=getattr(relation,kind)
        new=max(0,min(100,old+amount))
        setattr(relation,kind,new)
        if source and new!=old:
            relation.memory.append((source,kind,new-old))
        if kind=='hatred' and new>=70:
            self.p[i].friends.pop(j,None)
            self.p[i].enemies[j]=source
        if kind in ('gratitude','friendship') and new>=45 and relation.hatred<35:
            self.p[i].friends[j]=source
        return relation

    def regard(self,i,j):
        r=self.sentiments.get((i,j))
        return r.regard() if r else 0

    def persuasion(self,x,y,act,p):
        chance=super().persuasion(x,y,act,p)
        return min(.96,max(.01,chance+self.regard(y.id,x.id)/100)) if chance else 0

    def propose(self,x,z,a,danger,fee):
        yes,trust,loyalty,score,veto=super().propose(x,z,a,danger,fee)
        opinion=self.regard(z.id,x.id)
        return (not veto and score+opinion>=64,trust+opinion,loyalty+opinion,score+opinion,veto)

    def options(self,x,g,near):
        for score,act,b,goal in super().options(x,g,near):
            if act not in ('move','work','buy','land'):
                feelings=self.sentiments.get((x.id,b))
                if act in ('marry','study','trade','serve'):
                    score+=self.regard(x.id,b)
                if feelings and act in ('avenge','duel','rob','betray','revolt'):
                    score+=feelings.rivalry//6+feelings.envy//8-2*feelings.regard()
                if act in ('save','ransom'):
                    score+=self.regard(x.id,g.c)
            yield score,act,b,goal

    record_kinds = NOTICES

    def after_record(self, e):
        n = e.id
        self.impressions_due.append(n)

    def family_weight(self,x,j):
        return (x.values['family']//2+x.traits[1]*4+3*self.regard(x.id,j)
                +18*(j in x.children or x.spouse==j or j in self.dependents.get(x.id,())))

    def call_home(self,x,a,j,n,purpose):
        """Конфликт целей. Один повод нельзя использовать дважды."""
        if ((a.vow,n) in self.family_calls or x.prisoner or not self.present(x.id)
                or (a.goal and (a.goal.cancelled or a.goal.end)) or a.end):
            return 0
        self.family_calls.add((a.vow,n))
        weight=self.family_weight(x,j)
        threshold=a.intensity+(15 if a.vow in self.passion else 0)
        call=self.step_of(a,'family_call',j,refs={n:'cause'},origin_vow=a.vow,
                          purpose=purpose,weight=weight,threshold=threshold)
        if weight<threshold:
            return 0
        refusal=self.step_of(a,'renounce',j,refs={call:'cause'},origin_vow=a.vow,
                             purpose=purpose,invested=a.spent)
        if a.goal:
            a.goal.cancelled=True
        self.close(a,'renounced',refusal)
        # step_of also labels the latest link 'previous'. Here it is the actual verdict.
        self.log[a.end].refs[refusal]='result'
        return refusal

    def consider(self,x,k,n,impact,g=None):
        old=self.current.get(x.id)
        refusal=0
        if (g and k=='save' and old and old.key not in ('save','escape') and x.alive and
                g.c in self.kin(x) and self.knows_capture(x,self.p[g.c]) and not (g.end or g.cancelled)):
            refusal=self.call_home(x,old,g.c,n,'rescue')
            if refusal:
                impact=max(impact,70)
        super().consider(x,k,n,impact,g)
        a=self.current.get(x.id)
        if a and a is not old:
            self.life_index[a.vow]=a
            if refusal:
                self.log[a.vow].refs[refusal]='task'

    def remember(self):
        events,self.impressions_due=self.impressions_due,[]
        for n in events:
            e=self.log[n]
            i,j,k=e.a,e.b,e.kind
            if k=='hunger':
                self.hungry_family(e)
            elif k=='practice':
                self.compare_skills(e)
            elif k=='marry':
                for a,b in ((i,j),(j,i)):
                    self.feel(a,b,'love',40+self.p[a].values['family']//2,n)
            elif k=='born':
                for p in (i,j):
                    self.feel(p,e.c,'love',55,n)
                    self.feel(e.c,p,'love',55,n)
            elif k in ('ransom','release','aid','treat','spare','share','study'):
                recipient=e.delta.get('free',j)
                if k=='study':
                    i,recipient=j,i
                if i==recipient:
                    continue
                self.feel(recipient,i,'gratitude',55 if k!='aid' else 35,n)
                self.feel(i,recipient,'friendship',25,n)
                self.feel(recipient,i,'friendship',25,n)
            elif k=='outbid':
                self.feel(i,e.c,'envy',45,n)
                self.feel(i,e.c,'rivalry',30,n)
            elif k=='win' and e.why=='duel':
                self.feel(j,i,'rivalry',50,n)
                self.feel(j,i,'envy',20,n)
            elif k in ('turn','rob','cheat'):
                self.feel(j,i,'hatred',75,n)
        super().remember()

    def compare_skills(self,e):
        """Мастерство соседа можно наблюдать только в одной мастерской."""
        x=self.p[e.a]
        if not x.alive or e.delta['rank']<50:
            return
        for i in self.targets(e.loc):
            z=self.p[i]
            if (z.beast or z.id==x.id or self.t-z.born<60 or z.career.trade!=e.why
                    or z.career.rank>=e.delta['rank'] or z.master==x.id):
                continue
            relation=self.feel(i,x.id,'rivalry',25+z.values['fame']//3,e.id)
            self.feel(i,x.id,'envy',z.traits[2]*4,e.id)
            if relation.rivalry<50 or not z.alive or i in self.current or z.simple:
                continue
            n=self.record('attachment',i,x.id,why='rivalry',refs={e.id:'cause'},
                          rank=z.career.rank,other=e.delta['rank'],envy=relation.envy)
            self.consider(z,'master',n,30+relation.rivalry//5)

    def hungry_family(self,e):
        for j in e.affected:
            hungry=self.p[j]
            if not hungry.alive or hungry.food!=e.id or hungry.prisoner:
                continue
            choices=[]
            for i in self.kin(hungry):
                a=self.current.get(i)
                x=self.p[i]
                if (a and a.key not in ('grain','save','escape') and x.home==hungry.home
                        and self.t-x.born>=60 and self.present(i) and not x.prisoner):
                    choices.append((self.family_weight(x,j),i))
            if not choices:
                continue
            weight,i=max(choices)
            if weight<50:
                continue
            a=self.current[i]
            x=self.p[i]
            cost=self.price(hungry,'buy')
            # Одна покупка может съесть весь запас на следующий этап мечты.
            if x.money<cost+self.d.TUITION:
                self.call_home(x,a,j,e.id,'relief')
            self.promise(x,hungry,'relief',cost,90,e.id,a)

    def promise(self,x,y,purpose,amount,days,cause,a=None,fallen=0):
        vow=a.vow if a else 0
        n=self.record('bond_promise',x.id,y.id,fallen,why=purpose,
            refs=because((cause,'dead' if fallen else 'cause'),(vow,'vow')),
            origin_vow=vow,amount=amount,due=self.day+days)
        if a and not a.after:
            a.history.append(n)
        self.promises[n]=self.outstanding[n]=Promise(n,a)
        self.schedule(days,self.resolve_word,n)
        return n

    def resolve_word(self,n):
        obligation=self.outstanding.pop(n)
        e=self.log[n]
        x,y=self.p[e.a],self.p[e.b]
        a=obligation.arc
        amount=e.delta['amount']
        owing=x.alive and y.alive
        if e.why=='relief' and (not y.food or y.food not in e.refs):
            owing=False
        # Если помощь уже пришла от другого человека, обещание теряет смысл.
        intentional=False
        word_choice={}
        if not owing:
            outcome='lapsed_word'
        else:
            can=x.money>=amount and not x.prisoner and self.present(x.id)
            if (x.id,y.id) in self.forgotten:
                can=False
                word_choice['forgot']=self.forgotten[x.id,y.id]
            if e.why=='relief':
                can=can and self.present(y.id) and x.home==y.home
            intentional=can and x.traits[2]>=7 and x.traits[2]>x.traits[1] and (
                x.values['wealth']>x.values['family'] or (a and a.vow in self.passion))
            if a and a.status=='renounced':
                intentional=False
            if intentional and hasattr(self,'word_matters') and self.word_matters(x,y,e):
                # Достаток, доступность и нужду проверили выше. Меняется
                # только желание нарушить слово, никаких бесплатных выплат.
                intentional=False
                word_choice.update(quirk='word',quirk_changed=True,without_quirk='broken_word')
            outcome='kept_word' if can and not intentional else 'broken_word'
        payment=amount if outcome=='kept_word' else 0
        m=self.record(outcome,x.id,y.id,e.c,why=e.why,refs={n:'promise'},
            origin_vow=e.delta['origin_vow'],promise=n,paid=payment,deliberate=bool(intentional),**word_choice)
        obligation.outcome=m
        if a and not a.after:
            a.history.append(m)
        if outcome=='kept_word':
            x.spend(payment)
            if e.why=='relief':
                y.food=0
            else:
                # Семья получает выплату через ту же систему, что и наследство.
                y.receive(payment,m)
            self.feel(y.id,x.id,'gratitude',75,m)
            self.change(x.id,y.id,25,m)
            if (e.why=='care' and self.t-y.born<60 and self.t-x.born>=80 and
                    x.id not in self.kin(y) and not self.guards_of.get(y.id)):
                f=self.record('foster',x.id,y.id,e.c,why='care',refs={m:'promise'},
                              origin_vow=e.delta['origin_vow'],ward=y.id)
                self.guards_of[y.id][x.id]=self.dependents[x.id][y.id]=f
                self.feel(y.id,x.id,'love',55,f)
                self.feel(x.id,y.id,'love',55,f)
                if a and not a.after:
                    a.history.append(f)
        elif outcome=='broken_word':
            self.feel(y.id,x.id,'hatred',75 if intentional else 25,m)
            self.change(y.id,x.id,-50 if intentional else -12,m)
            if e.why=='care' and intentional and y.traits[3]>=5:
                self.feud(y,x.id,e.c,m,e.delta['origin_vow'],True)

    def believe_murder(self,x,victim,claim,n,previous):
        super().believe_murder(x,victim,claim,n,previous)
        if previous and previous.b==claim:
            return
        if previous and previous.b!=claim:
            self.feel(x.id,previous.b,'hatred',-65,n)
        self.feel(x.id,claim,'hatred',65,n)
        if self.weighing_loss(x,n):
            return  # личный ответ выберет grief после получения известия
        if victim not in x.parents and victim not in self.guards_of.get(x.id,()):
            return
        if x.values['justice']+5*x.traits[3]+self.regard(x.id,victim)<78:
            return
        self.feud(x,claim,victim,n,self.legacy_index.get(victim,0))

    def feud(self,x,target,fallen,source,origin,broken=False):
        if (x.simple or x.odd=='mercy' or target==x.id or not self.p[target].alive
                or self.t-x.born<36 or not x.alive):
            return
        victim=x.id if broken else fallen
        g=next((g for g in x.goals if g.key=='avenge' and g.b==target and g.c==victim
                and not (g.cancelled or g.end)),None)
        if g is None:
            g=self.aim(x,'avenge',target,victim,source,77)
        if not g:
            return
        n=self.record('blood_feud',x.id,target,fallen,why='broken' if broken else 'loss',
                      refs=because((source,'cause'),(origin,'task')),origin_vow=origin,goal=g.start)
        self.consider(x,'avenge',n,68,g)
        a=self.current.get(x.id)
        if a and a.goal is g and a.cause!=n:
            a.history.append(n)

    def follow(self,a):
        super().follow(a)
        if a.status=='renounced':
            call=next(self.log[j] for j in a.history if self.log[j].kind=='renounce')
            y=self.p[call.b]
            tail=self.log[a.after]
            tail.delta['loved_one']='dead' if not y.alive else 'captive' if y.prisoner else 'free'
            tail.refs.update(because((y.death,'dead'),(y.freed,'freedom'),(y.capture,'cell')))

    def die(self,y,n,killer=None):
        a=self.current.get(y.id)
        if a:
            self.legacy_index[y.id]=a.vow
        helper=self.captain.get(y.id)
        death=self.log[n]
        if not helper and death.kind=='kill' and death.why in ('shield','aid'):
            battle=next((self.log[j] for j in death.refs if self.log[j].kind=='win'),None)
            if battle:
                helper=next((self.log[j].b for j in battle.refs if self.log[j].kind=='aid'
                             and self.log[j].a==y.id),0)
        kin=self.kin(y) if not y.beast else []
        super().die(y,n,killer)
        if y.beast:
            return
        if helper and self.p[helper].alive and not self.p[helper].beast and killer:
            family=[i for i in kin if i not in (helper,killer.id) and self.p[i].alive]
            if family:
                recipient=min((self.p[i] for i in family),key=lambda z:(z.id not in y.children,-z.born))
                x=self.p[helper]
                leader_arc=self.current.get(helper)
                self.promise(x,recipient,'care',self.d.SERVICE_PAY,180,n,leader_arc,y.id)
        if not a or a.key not in ('grain','master') or a.end:
            return
        for i in y.children:
            z=self.p[i]
            if (not z.alive or z.simple or z.home!=y.home or not self.present(i)
                    or self.t-z.born<36 or z.prisoner):
                continue
            if a.key=='master' and (z.career.trade!=y.career.trade or z.career.rank==100):
                continue
            if a.key=='grain' and self.log[a.cause].loc!=z.home:
                continue
            kind='bequest_vow' if a.key=='grain' else 'apprentice_heir'
            m=self.record(kind,i,y.id,y.id,why=a.key,refs={n:'dead',a.vow:'task'},
                          origin_vow=a.vow,rank=z.career.rank,investment=a.spent)
            a.history.append(m)
            self.consider(z,a.key,m,68)
            break


def social_line(book,e):
    if e.kind not in SOCIAL:
        return None
    N,v=book.name,book.v
    i,j,k,d=e.a,e.b,e.kind,e.delta
    if k=='attachment':
        return 7,f'{N(i)} {v("решил",i)} превзойти {N(j,"a")} в своём ремесле'
    if k=='family_call':
        if d['purpose']=='rescue':
            return 13,f'Пришла весть о пленении {N(j,"g")}'
        return 11,f'У {N(j,"g")} кончилась еда'
    if k=='renounce':
        return 14,f'Ради {N(j,"g")} {N(i)} {v("отказался",i) if not book.w.p[i].female else "отказалась"} от мечты'
    if k=='bond_promise':
        if e.why=='care':
            return 12,f'{N(i)} {v("обещал",i)} семье {N(e.c,"g")} {coins(d["amount"])} в течение полугода'
        return 8,f'{N(i)} {v("обещал",i)} купить хлеб для {N(j,"g")}'
    if k=='kept_word':
        if e.why=='care':
            return 11,f'{N(i)} {v("передал",i)} {N(j,"d")} обещанные деньги — {coins(d["paid"])}'
        return 10,f'{N(i)} {v("купил",i)} хлеб для {N(j,"g")} за {coins(d["paid"])}'
    if k=='broken_word':
        if e.why=='care':
            return 13,f'{N(i)} так и не {v("заплатил",i)} семье {N(e.c,"g")}'
        return 13,f'{N(i)} {v("нарушил",i)} обещание, данное {N(j,"d")}'
    if k=='foster':
        return 14,f'{N(i)} {v("взял",i)} {N(j,"a")} под опеку'
    if k=='blood_feud':
        return 10,f'{N(i)} {v("поклялся",i) if not book.w.p[i].female else "поклялась"} отомстить {N(j,"d")}'
    if k in ('bequest_vow','apprentice_heir'):
        return 12,f'{N(i)} {v("решил",i)} продолжить дело {N(j,"g")}'


def social_intro(book):
    c,h,N,v=book.c,book.h,book.name,book.v
    if c.kind=='attachment':
        return f'Увидев успехи {N(c.b,"g")}, {h} {v("мечтал")} довести своё мастерство до сотни'
    if c.kind=='apprentice_heir':
        return f'В память о {("матери" if book.w.p[c.b].female else "отце")} {h} {v("мечтал")} достичь сотого уровня мастерства'
    if c.kind=='bequest_vow':
        return f'В память о {("матери" if book.w.p[c.b].female else "отце")} {h} {v("мечтал")} запасти зерно для деревни'
    if c.kind=='blood_feud':
        cause='После обмана' if c.why=='broken' else f'Узнав о гибели {N(c.c,"g")},'
        return f'{cause} {h} {v("мечтал")} отомстить {N(c.b,"d")}'


def social_outcome(book):
    if book.a.status=='renounced':
        return social_line(book,book.proof)[1]


def social_after(book):
    for e in reversed(book.events):
        if e.id<=book.proof.id:
            break
        if (e.kind in ('foster','kept_word','broken_word','apprentice_heir','bequest_vow','blood_feud')
                and e.delta.get('origin_vow')==book.a.vow):
            return social_line(book,e)[1]
    if book.a.status=='renounced' and book.proof.delta['purpose']=='rescue':
        summary=book.tail.delta.get('loved_one')
        if summary:
            return (f'{book.name(book.proof.b,"g")} уже нет в живых' if summary=='dead' else
                    f'{book.name(book.proof.b)} '+dict(free='на свободе',captive='всё ещё в плену')[summary])


def audit_social(w):
    assert all(0<=getattr(edge,key)<=100 for edge in w.sentiments.values() for key in FEELINGS)
    for n,p in w.promises.items():
        e=w.log[n]
        assert e.kind=='bond_promise' and e.delta['amount']>0
        if p.outcome:
            m=w.log[p.outcome]
            assert n not in w.outstanding and m.refs[n]=='promise' and e.delta['due']==m.day
            assert m.delta['paid']==(e.delta['amount'] if m.kind=='kept_word' else 0)
        else:
            assert e.delta['due']>w.day and n in w.outstanding
    for a in w.arcs:
        if a.status=='renounced':
            assert a.goal is None or a.goal.cancelled
            assert any(w.log[j].kind=='renounce' for j in a.history)
