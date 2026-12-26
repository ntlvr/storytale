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
Что меняет: seat() → palace43.reside43 (новый едет во дворец, старый домой),
waived43 (десятина прощена), banned43 (откуда человека уже гнали).
Замеры и пояснения к порогам — в README ветки и test_world43.py.
"""
from collections import Counter, defaultdict
from engine.model import because
from engine.runtime import YEAR

PATIENCE = 6*YEAR    # столько помнят просьбу и столько молчат после разгрома
LEARN = .15          # прибавка к догадке за каждое средство, которое не помогло


class Council43:
    def __init__(self,*a,**kw):
        self.failed43=Counter()          # (село, беда) -> сколько средств не помогло
        self.told43=set()                # (село, вещь): сосед уже предупреждал
        self.pleas43={}                  # (село, правитель) -> (событие ответа, день)
        self.quelled43={}                # держава -> до какого дня боятся после разгрома
        self.brawls43={}                 # (село, вещь) -> сколько людей вышло в прошлый раз
        self.exorcised43=Counter()       # хозяин мертвецов -> скольких толпа уже отняла
        self.banned43=defaultdict(set)   # житель -> сёла, откуда его гнали
        super().__init__(*a,**kw)

    # ---------- Кто в чём виноват ----------
    def culprit42(self,loc,k):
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
            t=super().culprit42(loc,k)
        return t if t and not t.spent and self.p[t.owner].alive else None

    def insight42(self,x,loc,k,true):
        """Догадка: ум, прошлые неудачи и рассказ соседа (ways43.warn43)."""
        return (super().insight42(x,loc,k,true)+LEARN*min(4,self.failed43[loc,k])
                +.35*((loc,true.origin) in self.told43))

    def grief42(self,x,loc):
        """К бедам Мира 42 добавлены гнилой хлеб из амбара и пустой амбар."""
        pain,k,n=super().grief42(x,loc)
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
        true=self.culprit42(loc,k)
        side=self.blame42(x,loc,k,true)
        kind,who=side
        if not who:
            return None
        blamed=self.things40[who].owner if kind=='thing' else who
        return None if blamed==x.id or not self.p[blamed].alive else side

    # ---------- Сход ----------
    def assembly42(self,s):
        loc=s.id
        if self.day-self.assembled42.get(loc,-9*YEAR)<2*YEAR:
            return
        folk=self.adults42(loc)
        cries,sides,pleased=Counter(),defaultdict(list),[]
        pains={}
        for x in folk:
            pain,k,n=self.grief42(x,loc)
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
        self.assembled42[loc]=self.day
        side=[x for x in pleased if x is not target]
        lead=max(angry,key=lambda x:(x.leadership,x.id))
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
            self.brawls43[loc,who]=len(angry)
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
            if t.kind=='body' and self.exorcised43[h.id]>=2 and not self.shelter43(h):
                return 'banish'     # дважды отняли мертвеца, он поднял третьего: гонят самого
            if t.kind in ('hex','graft') and self.shelter43(h):
                return ''
            return 'demand' if len(angry)>self.brawls43.get((loc,t.origin),0) else ''
        # Виноват правитель: сам по себе или потому, что беда ходит за ним.
        if self.quelled43.get(g.id,0)>self.day:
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
        true=self.culprit42(loc,k)
        knows=true and true.owner!=king.id and self.guess41(king.id,'why',true.origin)<self.insight42(king,loc,k,true)
        if knows and self.s[self.p[true.owner].home].group==g.id:
            h=self.p[true.owner]
            n=self.record('crown_answer',king.id,lead.id,why='edict',loc=loc,refs=because((m,'plea'),(true.last,'custody')),
                          carrier=true.origin,owner=h.id)
            self.pleas43[loc,king.id]=n,self.day
            self.dispose42(king if self.together(king,h) else lead,h,true,n)
            return
        famine=self.s[loc].famine
        queue=self.relief_queue(famine) if famine else []
        cost=len(queue)*self.bread_price42(loc)
        soft=king.traits[1]>=king.traits[2]
        if soft and k in ('hunger','dear','barn','foul','empty') and (not queue or g.treasury>=cost):
            n=self.record('crown_answer',king.id,lead.id,why='grant',loc=loc,refs={m:'plea'},spent=cost,fed=len(queue),
                          until=self.day+3*YEAR,many=[y.id for y in queue])
            g.treasury-=cost
            for y in queue:
                y.food=0
            self.waived43[loc]=self.day+3*YEAR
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
    def rebels43(self,g,king):
        """Кто ещё в державе винит правителя. Село само себе не страна: чем
        шире беда, тем больше людей придёт."""
        for s in self.s.values():
            if s.group!=g.id:
                continue
            for x in self.adults42(s.id):
                if x.id==king.id or x.service==king.id or x.id in self.current or self.guarding(x):
                    continue
                pain,k,_=self.grief42(x,s.id)
                if pain>0 and self.charge43(x,s.id,k) in (('ruler',king.id),)+tuple(
                        ('thing',c) for c,t in self.held40.get(king.id,{}).items()):
                    yield x

    def uprising43(self,loc,lead,angry,king,k,m):
        """Народ против правителя. Сила стороны — сумма обычной силы людей
        (conflict.strength). Обученный слуга стоит полутора, казна
        нанимает гарнизон (garrison 0..8, каждый как три крестьянина),
        верные из довольных жителей столицы встают за правителя, прочие сидят дома. Удача дня ±25%."""
        g=self.g[self.s[loc].group]
        crowd={x.id:x for x in [*angry,*self.rebels43(g,king)] if x is not king and not self.p[x.id].service}
        guard={x.id:x for x in self.p.values() if x.alive and not x.beast and x.service==king.id and self.local(x,x.home)}
        for x in self.adults42(g.seat):
            if x.id not in crowd and x is not king and x.traits[1]>=7 and self.grief42(x,g.seat)[0]<0:
                guard[x.id]=x
        if self.local(king,king.home):
            guard[king.id]=king
        luck=.75+.5*self.roll42(king.id,'uprising')
        force=sum(self.strength(x) for x in crowd.values())*luck
        hold=sum(self.strength(x)*(1.5 if x.service==king.id else 1) for x in guard.values())+3*self.garrison(g)
        won=force>hold
        chiefs=[x for x in crowd.values() if x.clan==g.id and not self.ruler(x.id) and self.free43(x)]
        heir=max(chiefs,key=lambda x:(x.leadership+x.values['authority']//4,x.id),default=None)
        won=won and heir is not None
        n=self.record('uprising43',(heir if won else lead).id,king.id,why='won' if won else 'lost',loc=g.seat,
            refs=because((m,'verdict'),(g.office,'title')),realm=g.id,grievance=k,crowd=len(crowd),guard=len(guard),
            force=round(force,1),hold=round(hold,1),places=sorted({x.home for x in crowd.values()}),many=list(crowd))
        for b in {x.home for x in crowd.values()}:
            self.assembled42[b]=self.day
            self.failed43[b,k]+=1
        if won:
            for b in {x.home for x in crowd.values()}:
                self.cleared42[b].add(king.id)
            king.enemies.setdefault(heir.id,n)
            self.seat(g,heir,king,n,'uprising')
            return
        # Разгром. Жестокий (traits[3]>=6) бросает вожака в темницу, прочие
        # изгоняют; остальные шесть лет молчат.
        self.quelled43[g.id]=self.day+PATIENCE
        lead.enemies.setdefault(king.id,n)
        if king.traits[3]>=6 and self.local(king,king.home) and not lead.prisoner and lead.id not in self.trips and self.local(lead,lead.home):
            c=self.record('capture',king.id,lead.id,why='uprising',refs={n:'result'},prisoner=lead.id)
            self.captive(king,lead,c)
        else:
            self.banish42(lead if lead is king else king,lead,'uprising',n)

    # ---------- Изгнание ----------
    def dispose42(self,lead,h,t,n):
        if t.kind=='body':
            self.exorcised43[h.id]+=1
        super().dispose42(lead,h,t,n)

    def banish42(self,lead,h,why,n):
        if not h.alive or lead is h:
            return
        if not self.shelter43(h):
            self.banned43[h.id].add(h.home)
        super().banish42(lead,h,why,n)

    def expel42(self,x,m):
        """Изгнанник идёт в ближайшее село, откуда его ещё не гнали ни сходом,
        ни судом (consequences: outcasts). В Мире 42 он выбирал самое пустое из
        соседних и возвращался туда, где его уже осудили, без конца."""
        if not self.local(x,x.home) or not self.travel41(x):
            return
        shut=set(self.banned43[x.id])|{x.home}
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
