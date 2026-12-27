"""Мир 43, вторая часть: сход, который что-то решает.

Зачем модуль. В Мире 42 за три столетия было 397 сходов. Больше половины
винили правителя, и почти всегда без толку: завтра собирались снова с теми же
словами. К тому же человек мог вести сход против самого себя, судили мёртвых, а
изгнанного гоняли по кругу между двумя сёлами.

Правило одно: сход собирается, только если ему ЕСТЬ что ещё попробовать.
Ступени против правителя: просьба → (отказ или не помогло) → восстание →
победа (новый правитель, но беда могла остаться) или разгром (шесть лет тишины).
Ступени против вещи и человека: потребовать → драка → идти за ней в чужое село
→ изгнать хозяина. Каждая неудачная ступень учит (failed43): в следующий раз
настоящую причину угадать легче. Поэтому могут скинуть невиновного, а через
несколько лет понять, в чём было дело.

Кто зовёт: place42.life_month в 90-й день года → assembly42(село).
Что меняет: seat() → palace43.reside (новый едет во дворец, старый домой),
waived (десятина прощена), banned (откуда человека уже гнали).
Замеры и пояснения к порогам — в README ветки и test_world43.py.
"""
from collections import Counter, defaultdict
from engine.model import because
from engine.runtime import YEAR
from ..people.skills import skilled

PATIENCE = 6*YEAR    # столько помнят просьбу и столько молчат после разгрома
LEARN = .15          # прибавка к догадке за каждое средство, которое не помогло


class Council:
    def __init__(self,*a,**kw):
        self.failed43=Counter()          # (село, беда) -> сколько средств не помогло
        self.told=set()                # (село, вещь): сосед уже предупреждал
        self.pleas43={}                  # (село, правитель) -> (событие ответа, день)
        self.quelled={}                # держава -> до какого дня боятся после разгрома
        self.brawls={}                 # (село, вещь) -> сколько людей вышло в прошлый раз
        self.exorcised=Counter()       # хозяин мертвецов -> скольких толпа уже отняла
        self.banned=defaultdict(set)   # житель -> сёла, откуда его гнали
        super().__init__(*a,**kw)

    # ---------- Кто в чём виноват ----------
    def culprit(self,loc,k):
        """Настоящая вещь-причина. Новое: гнилой хлеб и пустой амбар ведут ко
        дворцу; хозяин должен быть жив, а вещь цела."""
        t=None
        if k in ('hunger','dear','foul','barn'):
            g=self.g[self.s[loc].group]
            bad=self.state42.get((g.seat,'rot'),(0,0,0))
            if k in ('foul','barn') or bad[1]>self.day:
                source=bad[2] if bad[1]>self.day else 0
                t=self.things40.get(source)
        if not t and k not in ('foul','barn'):
            t=super().culprit(loc,k)
        return t if t and not t.spent and self.p[t.owner].alive else None

    def insight42(self,x,loc,k,true):
        """Догадка: ум, прошлые неудачи и рассказ соседа (ways.warn)."""
        return (super().insight42(x,loc,k,true)+LEARN*min(4,self.failed43[loc,k])
                +.35*((loc,true.origin) in self.told))

    def grief(self,x,loc):
        """К бедам Мира 42 добавлены гнилой хлеб из амбара и пустой амбар."""
        pain,k,n=super().grief(x,loc)
        news=self.news42[loc]
        for key,harm in (('foul',3),('barn',2)):
            m=news.get(key)
            if m and self.day-self.log[m].day<YEAR and not self.lost42(x,loc) and (key=='foul' or x.food):
                if pain<=0:
                    pain,k,n=pain+harm,key,m
                else:
                    pain+=harm
        return pain,k,n

    def charge43(self,x,loc,k):
        """На кого x укажет вслух. Выход: ('thing'|'person'|'ruler', кто) или
        None. На себя и на свою вещь никто не укажет: про свою молчат."""
        true=self.culprit(loc,k)
        side=self.blame(x,loc,k,true)
        kind,who=side
        if not who:
            return None
        blamed=self.things40[who].owner if kind=='thing' else who
        return None if blamed==x.id or not self.p[blamed].alive else side

    # ---------- Сход ----------
    def assembly42(self,s):
        loc=s.id
        if self.day-self.assembled.get(loc,-9*YEAR)<2*YEAR:
            return
        folk=self.adults42(loc)
        cries,sides,pleased=Counter(),defaultdict(list),[]
        pains={}
        for x in folk:
            pain,k,n=self.grief(x,loc)
            if pain>0:
                side=self.charge43(x,loc,k)
                if side:
                    sides[side].append(x)
                    pains[x.id]=k,n
            elif pain<0:
                pleased.append(x)
        # Самая большая сторона, у которой осталось неиспробованное средство.
        for (kind,who),angry in sorted(sides.items(),key=lambda v:(-len(v[1]),v[0])):
            if len(angry)<max(3,len(folk)/4):
                return
            t=self.things40[who] if kind=='thing' else None
            target=self.p[t.owner if t else who]
            (k,n),_=Counter(pains[x.id] for x in angry).most_common(1)[0]
            step=self.step43(loc,kind,target,t,angry)
            if step:
                break
        else:
            return
        self.assembled[loc]=self.day
        side=[x for x in pleased if x is not target]
        # При штурме ведёт тот, кто сам пойдёт. Слуга ещё должен решить,
        # кому он верен, и не может заочно возглавить обе стороны.
        speakers=[x for x in angry if not x.service] if step=='uprising' else angry
        lead=max(speakers,key=lambda x:(x.leadership,x.id))
        m=self.record('assembly',lead.id,target.id,why=k,loc=loc,
            refs=because((n,'grievance'),(t.last if t else 0,'custody'),(self.pleas43.get((loc,target.id),(0,))[0],'refused')),
            blamed=kind,carrier=who if t else 0,step=step,angry=len(angry),pleased=len(side),adults=len(folk),
            many=[x.id for x in angry])
        if step=='plea':
            self.plea43(loc,lead,target,k,m)
        elif step=='uprising':
            self.uprising43(loc,lead,angry,target,k,m)
        elif step=='banish':
            self.failed43[loc,k]+=1
            if kind=='person':
                self.cleared42[loc].add(target.id)
            self.banish42(lead,target,k,m)
        else:
            self.brawls[loc,who]=len(angry)
            # Кричат все, а дерутся не все: из недовольных на кулаки идут
            # смелые (traits[0]>=5) и сам вожак. За хозяина вещи встают
            # друзья и родня. В Мире 42 толпа выигрывала 310 драк из 325.
            bold=[x for x in angry if x.traits[0]>=5 or x is lead]
            near=[y for y in folk if y is not target and y not in bold and y not in side
                  and (y.id in target.friends or y.id in self.kin(target))]
            self.confront42(loc,lead,bold,side+near,target,t,m)

    def step43(self,loc,kind,h,t,angry):
        """Что ещё не пробовали. Пустая строка — нечего, сходу незачем собираться."""
        g=self.g[self.s[loc].group]
        if kind=='person':
            return 'banish' if not self.shelter43(h) else ''
        if t and h.id!=g.ruler:
            if h.home!=loc:
                movable=t.kind in ('item','price','portion','grain','organ','wonder')
                return 'fetch' if movable and any(self.travel41(x) for x in angry) else ''
            if t.kind=='body' and self.exorcised[h.id]>=2 and not self.shelter43(h):
                return 'banish'     # дважды отняли мертвеца, он поднял третьего: гонят самого
            if t.kind in ('hex','graft') and self.shelter43(h):
                return ''
            return 'demand' if len(angry)>self.brawls.get((loc,t.origin),0) else ''
        # Виноват правитель: сам по себе или потому, что беда ходит за ним.
        if self.quelled.get(g.id,0)>self.day:
            return ''
        old=self.pleas43.get((loc,h.id))
        if old and self.day-old[1]<PATIENCE:
            # Впятером на дворец не ходят: ждут, пока злых станет больше.
            return 'uprising' if sum(not x.service and x is not h for x in angry)>=6 else ''
        return 'plea'

    def shelter43(self,h):
        return bool(h.service or self.ruler(h.id))

    # ---------- Просьба ----------
    def plea43(self,loc,lead,king,k,m):
        """Правитель отвечает по-своему:
          edict — понял умом, в чём дело, и велел убрать вещь (не свою);
          grant — милостивый (верность не ниже жадности) простил десятину на
                  три года или купил хлеба голодным;
          refuse — отказал. Властный вожак тогда сам захочет престола."""
        g=self.g[self.s[loc].group]
        true=self.culprit(loc,k)
        knows=true and true.owner!=king.id and self.guess41(king.id,'why',true.origin)<self.insight42(king,loc,k,true)
        if knows and self.s[self.p[true.owner].home].group==g.id:
            h=self.p[true.owner]
            n=self.record('crown_answer',king.id,lead.id,why='edict',loc=loc,refs=because((m,'plea'),(true.last,'custody')),
                          carrier=true.origin,owner=h.id)
            self.pleas43[loc,king.id]=n,self.day
            self.dispose(king if self.together(king,h) else lead,h,true,n)
            return
        famine=self.s[loc].famine
        queue=self.relief_queue(famine) if famine else []
        cost=len(queue)*self.bread_price(loc)
        soft=king.traits[1]>=king.traits[2]
        if soft and k in ('hunger','dear','barn','foul','empty') and (not queue or g.treasury>=cost):
            n=self.record('crown_answer',king.id,lead.id,why='grant',loc=loc,refs={m:'plea'},spent=cost,fed=len(queue),
                          until=self.day+3*YEAR,many=[y.id for y in queue])
            g.treasury-=cost
            for y in queue:
                y.food=0
            self.waived[loc]=self.day+3*YEAR
        else:
            n=self.record('crown_answer',king.id,lead.id,why='refuse',loc=loc,refs={m:'plea'})
            lead.enemies.setdefault(king.id,n)
            if lead.values['authority']>=60 and lead.id not in self.plotting and lead.clan==g.id and not self.ruler(lead.id):
                # Старое личное желание сместить правителя (harvest.seed_riot).
                self.plotting.add(lead.id)
                aim=self.aim(lead,'revolt',king.id,0,n,85)
                if aim:
                    self.consider(lead,'revolt',n,60,aim)
        self.failed43[loc,k]+=1
        self.pleas43[loc,king.id]=n,self.day

    # ---------- Восстание ----------
    def rebels(self,g,king):
        """Кто ещё в державе винит правителя. Село само себе не страна: чем
        шире беда, тем больше людей придёт."""
        for s in self.s.values():
            if s.group!=g.id:
                continue
            for x in self.adults42(s.id):
                if x.id==king.id or x.service==king.id or x.id in self.current or self.guarding(x):
                    continue
                pain,k,_=self.grief(x,s.id)
                if pain>0 and self.charge43(x,s.id,k) in (('ruler',king.id),)+tuple(
                        ('thing',c) for c,t in self.held.get(king.id,{}).items()):
                    yield x

    def bread_witness(self,x,king):
        """Какой именно обоз правителя накормил стражника или его семью.
        Продовольствие приезжает до схода. До следующей жатвы помнят
        полученный хлеб, но не обещание, пустую телегу или чужую заслугу."""
        n=self.news42[x.home].get('fed')
        if not n:
            return 0
        e=self.log[n]
        if (e.kind!='crown_bread' or e.a!=king.id or self.day-e.day>=YEAR
                or (x.id,king.id) in self.forgotten or self.lost42(x,x.home)):
            return 0
        family=set(self.kin(x)) | {x.id}
        return n if any(i in family and (x.id,i) not in self.forgotten for i in e.affected) else 0

    def guard_choice(self,x,king,lead,crowd,bread=0):
        """У дворца слуга выбирает, за кого стоять. Обе стороны в одной
        шкале нрава 0..9. Голод весит как в grief (4), за своего рискуют
        наравне с половиной шкалы верности. Явная вражда перевешивает
        один такой довод. При равенстве или слабом перевесе остаются дома."""
        close=set(self.kin(x)) | set(x.friends)
        # Присяга сама даёт небольшой перевес (одна ступень у порога
        # решения). Без неё простое знакомство с одним из десятков людей
        # в толпе разворачивало почти весь караул против дворца.
        duty=3*bool(x.oath)+x.traits[1]+5*(king.id in close)+x.traits[3]*(lead.id in x.enemies)
        # Слуга из пострадавшего села тоже помнит отклонённую просьбу.
        # Считаем реальную беду по той же шкале, что и сход. Не даём
        # второй раз четыре очка за голод, уже учтённый в grief.
        pain,kind,_=self.grief(x,x.home)
        blamed=pain>0 and self.charge43(x,x.home,kind)==('ruler',king.id)
        grievance=max(4*bool(x.food),pain if blamed else 0)
        grievance+=5*bool(close.intersection(crowd))+x.traits[3]*(king.id in x.enemies)
        # Каждая ступень командования (20, как в base.parties) даёт один
        # довод. Без личного повода на сторону мятежников не переходят.
        # Помощь компенсирует один довод голода (те же 4 из grief).
        # Стражник всё ещё может перейти к своим или отомстить королю.
        balance=duty+4*bool(bread)-grievance+king.leadership//20-lead.leadership//20
        if balance>=3:
            return 'guard'
        if grievance and balance<=-3:
            return 'rebel'
        return 'stay'

    def uprising43(self,loc,lead,angry,king,k,m):
        """После неудачной просьбы assembly42 зовёт недовольных со всей
        страны. Одна голова учитывается один раз. Сначала решают люди,
        потом считаем силу тех, кто действительно выступил."""
        g=self.g[self.s[loc].group]
        crowd={x.id:x for x in [*angry,*self.rebels(g,king)] if x is not king and not x.service}
        guard,deserted,joined={},[],[]
        # Как и мятежники, слуги собираются со всей своей земли.
        # Уехавший с поручением или стоящий под чужими стенами не поспеет.
        capital=self.adults42(g.seat)
        sworn=[x for x in self.p.values() if x.service==king.id and x is not king
               and self.adult(x) and self.s[x.home].group==g.id and self.local(x,x.home)
               and x.id not in self.stone and not self.guarding(x)]
        relief={}
        for x in sworn:
            bread=self.bread_witness(x,king)
            if bread:
                relief[x.id]=bread
            side=self.guard_choice(x,king,lead,crowd,bread)
            if side=='guard':
                guard[x.id]=x
            elif side=='rebel':
                joined.append(x.id)
            else:
                deserted.append(x.id)
        loyal=len(guard)
        crowd.update((i,self.p[i]) for i in joined)
        for x in capital:
            if x is king or x.id in crowd or x.service or not self.free43(x):
                continue
            # Голоден сам либо кормит голодающего близкого. Под чужим
            # знаменем идёт, только если доверяет вождю больше, чем боится.
            hungry=x.food or any(self.p[i].alive and self.p[i].food for i in self.kin(x))
            if hungry and lead.id not in x.enemies and x.traits[0]+lead.leadership//20>=x.traits[1]:
                crowd[x.id]=x
            elif not hungry and king.id not in x.enemies and x.traits[1]>=7 and self.grief(x,g.seat)[0]<0:
                guard[x.id]=x
        if self.local(king,king.home) and self.s[king.home].group==g.id and king.id not in self.stone:
            guard[king.id]=king
        # Жалованье даёт прежний предел (три силы на место). Уход
        # стражи и нехватка еды оставляют часть постов без защиты.
        # Один начальник остаётся от казны и при пустой именной страже.
        fed=sum(not x.food for x in capital)
        posts=3*self.garrison(g)*(loyal+1)/(len(sworn)+1)*(fed+1)/(len(capital)+1)
        # Присяга сама по себе не учит бою. Прежние полторы силы стража
        # оставляем только тем, кто владеет оружием, даже если сменили
        # сторону. Такой же предел у командования на полном навыке 100.
        def strength(side,command):
            trained=sum(self.strength(x)*(1.5 if x.service==king.id and skilled(x,'arms') else 1)
                        for x in side.values())
            return trained*(1+command/200)
        command=king.leadership if king.id in guard else 0
        hold=strength(guard,command)+posts
        force=strength(crowd,lead.leadership)
        chiefs=[x for x in crowd.values() if x.clan==g.id and not x.service and not self.ruler(x.id) and self.free43(x)]
        heir=max(chiefs,key=lambda x:(x.leadership+x.values['authority']//4,x.id),default=None)
        won=force>hold and heir is not None
        n=self.record('uprising43',(heir if won else lead).id,king.id,why='won' if won else 'lost',loc=g.seat,
            refs=because((m,'verdict'),(g.office,'title')),realm=g.id,grievance=k,crowd=len(crowd),guard=len(guard),
            leader=lead.id,command=lead.leadership,defence=command,hungry=sum(bool(x.food) for x in crowd.values()),
            sworn=len(sworn),loyal=loyal,joined=joined,stood_aside=deserted,posts=round(posts,1),claimant=heir.id if heir else 0,
            force=round(force,1),hold=round(hold,1),places=sorted({x.home for x in crowd.values()}),many=list(crowd))
        if relief:
            self.log[n].delta['relief']=relief
            for bread in relief.values():
                self.log[n].refs.setdefault(bread,'bread')
        # Перебежчик разрывает присягу и при поражении (как при
        # личном нападении на сюзерена в base.conflict).
        for i in joined:
            h=self.p[i]
            if h.oath:
                self.log[n].refs.setdefault(h.oath,'oath')
            h.oath=h.service=0
            king.enemies.setdefault(i,n)
        for b in {x.home for x in crowd.values()}:
            self.assembled[b]=self.day
            self.failed43[b,k]+=1
        if won:
            for b in {x.home for x in crowd.values()}:
                self.cleared42[b].add(king.id)
            king.enemies.setdefault(heir.id,n)
            self.seat(g,heir,king,n,'uprising')
            return
        # Разгром. Жестокий (traits[3]>=6) бросает вожака в темницу, прочие
        # изгоняют; остальные шесть лет молчат.
        self.quelled[g.id]=self.day+PATIENCE
        lead.enemies.setdefault(king.id,n)
        if king.traits[3]>=6 and self.local(king,king.home) and not lead.prisoner and lead.id not in self.trips and self.local(lead,lead.home):
            c=self.record('capture',king.id,lead.id,why='uprising',refs={n:'result'},prisoner=lead.id)
            self.captive(king,lead,c)
        else:
            self.banish42(lead if lead is king else king,lead,'uprising',n)

    # ---------- Изгнание ----------
    def dispose(self,lead,h,t,n):
        if t.kind=='body':
            self.exorcised[h.id]+=1
        super().dispose(lead,h,t,n)

    def banish42(self,lead,h,why,n):
        if not h.alive or lead is h:
            return
        if not self.shelter43(h):
            self.banned[h.id].add(h.home)
        super().banish42(lead,h,why,n)

    def expel(self,x,m):
        """Изгнанник идёт в ближайшее село, откуда его ещё не гнали ни сходом,
        ни судом (consequences: outcasts). В Мире 42 он выбирал самое пустое из
        соседних и возвращался туда, где его уже осудили, без конца."""
        if not self.local(x,x.home) or not self.travel41(x):
            return
        shut=set(self.banned[x.id])|{x.home}
        if x.id in self.outcasts:
            shut.add(self.log[self.outcasts[x.id]].delta['forbidden'])
        seen,front={x.home},[x.home]
        while front:
            front=sorted({b for a in front for b in self.s[a].links}-seen)
            seen.update(front)
            road=[b for b in front if b not in shut and self.s[b].people]
            if road:
                dest=min(road,key=lambda b:(len(self.s[b].people),b))
                k=self.record('move',x.id,why='exile',refs={m:'exile'},dest=dest)
                self.move(x,dest,k)
                return
