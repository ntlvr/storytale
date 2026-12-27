"""Люди и причины поступков, мир 27.

Вход — живые жители и события прежних правил. Выход — изменения характера,
связей и намерений, записанные в тот же журнал. Обработчики видят только
прошлое. Все пороги ниже — предложения для проверки, не требования PV.
"""
from ..creatures.kinds import has
from collections import defaultdict
from engine.model import because
from engine.runtime import YEAR
from ..telling.tidings import Message


def link(e, role):
    return next((n for n, tag in e.refs.items() if tag == role), 0)


class People:
    def __init__(self, seed, **kw):
        self.turns = {}
        self.byname = {}
        self.grievances = defaultdict(dict)
        self.motives = {}
        self.debates = {}
        self.clues = {}
        self.inquiries = set()
        self.personal = defaultdict(dict)
        self.boss_orders = {}
        super().__init__(seed, **kw)

    def together(self, x, y):
        """Для разговора нужны двое в одном месте. Визит к узнику
        оформляется отдельно, одно и то же место жительства не визит."""
        return (x.id != y.id and self.local(x,x.home) and self.local(y,x.home)
                and x.id not in self.stone and y.id not in self.stone)

    def shock(self, x, who, event, good):
        # Не чаще раза за десятилетие. Меняется одна из четырёх черт на
        # две ступени из девяти. Одинаковый опыт действует по-разному:
        # лояльный сильнее переживает потерю, храбрый может ожесточиться.
        if not self.adult(x) or x.beast or not x.alive:
            return
        last = self.turns.get(x.id)
        if last and self.day-self.log[last].day < 10*YEAR:
            return
        courage, loyalty, greed, wrath = x.traits
        if good:
            index, step = (0,2) if courage < 6 else (3,-2)
            impact = loyalty + x.values['family']//15
        else:
            index, step = (0,-2) if courage < 5 else (3,2)
            impact = loyalty + x.values['justice']//15
        if impact < 11:
            return
        old = x.traits[index]
        new = min(9,max(0,old+step))
        if new == old:
            return
        traits = list(x.traits)
        traits[index] = new
        x.traits = tuple(traits)
        self.turns[x.id] = self.record('character_change',x.id,who,
            why='help' if good else 'shock',refs={event:'cause'},
            trait=index,before=old,after=new,impact=impact)

    record_kinds = {'legend_told','release','ransom','pulled_out','spare','turn','capture',
                    'rob','news','peril','win','hero_oath','aid','verdict','kill',
                    'dark_lord','exaction','invasion','occupation','raise_host',
                    'ambition','attack','rethink','dead_rise','pact_due','maim'}

    def after_record(self,e):
        k,i,j = e.kind,e.a,e.b
        if k=='legend_told':
            hero=e.delta['credit']
            titles={'kill':'Гроза чудовищ','release':'Ключ от темницы',
                    'epic_win':'Живая легенда','make':'Золотые руки'}
            if (e.why in titles and e.delta['win'] and not e.delta['distorted']
                    and hero not in self.byname and not self.p[hero].beast):
                self.byname[hero]=self.record('byname',hero,i,why=e.why,
                    refs={e.id:'song'},title=titles[e.why])
            return
        if k in ('dark_lord','exaction','invasion','occupation','raise_host','ambition','dead_rise'):
            if i in self.motives:
                e.refs.setdefault(self.motives[i],'intent')
            return
        if k=='maim' and e.delta.get('origin_type')=='pact':
            # Срок старой сделки мог наступить посреди совсем другой клятвы.
            due = self.log[link(e,'cause')]
            if due and due.kind=='pact_due':
                original = link(self.log[link(due,'cause')],'vow')
                for step in (due,e):
                    for n,t in list(step.refs.items()):
                        if t=='vow' and n!=original:
                            step.refs[n]='during'
                    if original:
                        step.refs[original]='vow'
            return
        if k=='kill':
            e.delta['liability']=self.liability(e)
            return
        if k=='win':
            attack=self.log[link(e,'contest')]
            if attack and 'approach' in attack.delta:
                e.delta['approach']=attack.delta['approach']
                e.refs[attack.delta['plan27']]='approach'
            return
        if k=='attack' and (i,j) in self.boss_orders:
            plan=self.boss_orders[i,j]
            e.delta.update(plan27=plan,approach=self.log[plan].why)
            e.refs[plan]='approach'
        if k=='verdict' and e.delta['proven']:
            self.feel(i,j,'hatred',-35,e.id)
        if k=='news':
            if self.log[e.delta['fact']].delta.get('liability') in ('war','defence'):
                return
            if e.c in self.p and i!=j:
                self.grievances[i][j]=e.id
                self.personal[j][i]=e.id
                if not e.delta.get('changed') and 'previous' not in e.refs.values():
                    self.shock(self.p[i],e.c,e.id,False)
        if k in ('capture','rob','turn') and j in self.p and not self.p[j].beast:
            self.grievances[j][i]=e.id
            self.personal[i][j]=e.id
            self.feel(j,i,'hatred',45,e.id)
            # Лишившийся денег может добиваться возмездия. Пленник
            # принимает такое решение только после освобождения.
            if k=='rob' and self.p[j].traits[3]>=5 and self.adult(self.p[j]):
                self.aim(self.p[j],'avenge',i,0,e.id,40+4*self.p[j].traits[3])
            if k=='turn':
                self.shock(self.p[j],i,e.id,False)
        if k=='peril' and j in self.p and not self.p[j].beast:
            self.personal[i][j]=e.id
        if k in ('release','ransom','pulled_out','spare','aid') or k=='hero_oath' and e.why=='spare':
            beneficiary=e.delta.get('free',j)
            if not beneficiary or beneficiary==i or beneficiary not in self.p or i not in self.p:
                return
            a,b=self.p[beneficiary],self.p[i]
            if a.beast or b.beast:
                return
            if k!='aid':
                self.shock(a,i,e.id,True)
            # Принять помощь и простить прежнего обидчика — разные решения.
            self.feel(a.id,i,'gratitude',25 if k=='aid' else 55,e.id)
            if i in a.enemies and a.traits[1]+a.values['family']//20 > a.traits[3]+3:
                prior=a.enemies.pop(i)
                m=self.record('forgive',a.id,i,why=k,refs=because((prior,'offence'),(e.id,'cause')))
                self.feel(a.id,i,'hatred',-80,m)
                self.personal[i].pop(a.id,None)
                self.grievances[a.id].pop(i,None)
                for g in a.goals:
                    if g.key=='avenge' and g.b==i and not g.end:
                        g.cancelled=True

    def release(self,y,n):
        captor,cell=y.prisoner,y.capture
        super().release(y,n)
        if (cell and self.adult(y) and y.alive and not y.beast and self.p[captor].alive
                and y.traits[3]>=6 and self.regard(y.id,captor)<0):
            plan=self.record('grudge',y.id,captor,why='captivity',refs=because(
                (cell,'prison'),(n,'freedom')))
            self.aim(y,'avenge',captor,0,plan,50+3*y.traits[3])

    def resolve_limit(self,x,y,act,ward,limit,data):
        # Мера влияния — сдвиг личного порога, никогда не шанс победы.
        # 2,5 пункта за ступень мстительности именно при мести, до 12 за долг.
        if act=='avenge':
            limit-=.025*x.traits[3]
        if act in ('join','aid','save') and ward in self.p:
            relation=self.sentiments.get((x.id,ward))
            if relation and relation.memory:
                shift=max(-.12,min(.12,self.regard(x.id,ward)/200))
                if shift:
                    limit-=shift
                    data.update(relation_source=relation.memory[-1][0],trust_shift=shift)
        return max(.025,limit)

    def mercy_scores(self,x,y,scores):
        # Старая обида влияет на выбор после победы, а не на сам бой.
        value=self.regard(x.id,y.id)
        if 'spare' in scores:
            scores['spare']+=value//8 + 7*bool(x.hero.oath)
        scores['kill']-=value//10

    def liability(self,e):
        """Решает конкретная схватка, а не служба в армии сама по себе."""
        blow=self.log[link(e,'blow')]
        if not blow:
            return 'unknown'
        if blow.kind=='field_battle' or e.why=='campaign':
            return 'war'
        if blow.kind=='win':
            attack=self.log[link(blow,'contest')]
            if attack and attack.kind=='attack':
                if attack.why=='raid' and ('war' in attack.refs.values() or self.g[self.p[attack.a].clan].war):
                    return 'war'
                if e.a==attack.b or attack.why in ('save','escape') and e.a==attack.a:
                    return 'defence'
        return 'murder'

    def murder_news(self,y,killer,n):
        event=self.log[n]
        if event.delta.get('liability') in ('defence','war'):
            self.report_fall(y,killer,n)
            return
        # Запоминаем присутствовавших при убийстве, не будущих соседей.
        self.clues[n]=tuple(i for i in self.targets(event.loc) if i!=killer.id and self.adult(self.p[i]))
        super().murder_news(y,killer,n)
        # Пока нет известия, родственник не знает даже о смерти.
        # Поиски запускаются в grief после вести или наследства.

    def believe_murder(self,x,victim,claim,n,previous):
        report=self.log[n]
        case=report.delta['fact']
        if self.log[case].delta.get('liability') in ('war','defence'):
            return
        if previous and previous.b!=claim:
            self.personal[previous.b].pop(x.id,None)
            self.grievances[x.id].pop(previous.b,None)
        super().believe_murder(x,victim,claim,n,previous)
        if not claim or not self.adult(x) or self.weighing_loss(x,n):
            return
        conjecture=report.why=='rumor' and not report.delta.get('mirror')
        if conjecture:
            self.inquiries.add((x.id,case))
        # У осторожного человека тоже есть путь — подать жалобу.
        if not self.p[claim].beast and claim!=x.id:
            self.aim(x,'avenge',claim,victim,n,48+x.traits[3]*4)
            self.record('accusation',x.id,claim,victim,why='seek' if conjecture else 'evidence',
                refs={case:'fact',n:'belief'},actual=self.log[case].a,suspect=claim)

    def investigate(self):
        for i,case in sorted(self.inquiries):
            x,e=self.p[i],self.log[case]
            if not x.alive:
                self.inquiries.discard((i,case))
                continue
            if not self.local(x,x.home):
                continue
            self.question_witness(i,case)
            self.inquiries.discard((i,case))

    def question_witness(self,i,case,road=0):
        """Один опрос дома или после поездки к месту гибели. Кто-то
        мог умереть или уехать, а верное письмо — обогнать путника."""
        x,e=self.p[i],self.log[case]
        report=x.reports.get(('murder',e.b))
        if report and self.log[report].why!='rumor':
            self.grief_search.pop((i,case),None)
            return
        witnesses=[j for j in self.clues.get(case,()) if j!=i and self.together(x,self.p[j])
                   and not self.ban(j,'speech') and not self.ban(j,'truth')]
        witness=max(witnesses,key=lambda j:self.regard(i,j),default=0)
        n=self.record('inquiry',i,witness,e.b,why='witness' if witness else 'unknown',
            refs=because((case,'fact'),(report,'belief'),(road,'arrival')),
            suspect=self.log[report].b if report else 0,actual=e.a)
        if witness:
            self.hear(x,Message(case,'letter',x.home,i,x.clan,e.a,witness,n))

    def life_month(self):
        if self.day%90==0:
            self.investigate()
        super().life_month()

    def fight(self,x,y,g,act,refs):
        if act=='avenge' and not y.beast and g.c and self.together(x,y):
            evidence=x.reports.get(('murder',g.c))
            if evidence and self.log[evidence].b==y.id:
                judge=self.court_officer(x,y)
                if judge and (self.wants_court(x,y)):
                    return self.trial(x,y,g,self.p[judge],evidence)
        if act in ('hunt','avenge','save') and (y.beast or y.id==self.lord or y.id in self.motives):
            plan=self.approach(x,y,g)
            self.boss_orders[x.id,y.id]=plan
            try:
                return super().fight(x,y,g,act,dict(refs)|{plan:'approach'})
            finally:
                self.boss_orders.pop((x.id,y.id),None)
        return super().fight(x,y,g,act,refs)

    def approach(self,x,y,g):
        # Сеть требует времени и материалов. Зеркало уже работает в bestiary.
        method,fee='strength',0
        if has(y,'gaze') and self.thing_for(x,'reflect'):
            method='mirror'
        elif self.together(x,y) and self.budget(x)>=self.d.JOB_PAY:
            if self.profession(x) in ('hunter','tracker','fisher','weaver') and x.career.rank>=15:
                method='snare'
            elif x.intellect>=7 and x.traits[2]<6:
                method='decoy'
            if method!='strength':
                fee=self.d.JOB_PAY
                x.spend(fee)
        return self.record('approach',x.id,y.id,why=method,refs=because((g.start,'motive'),
            (x.career.last,'practice'),(self.means(x,'reflect') if method=='mirror' else 0,'tool')),
            paid=fee,skill=x.career.rank)

    def sides(self,left,right):
        # Ложная цель отвлекает одного помощника, сеть стесняет движение
        # крупного зверя. Разыгрывается обычная схватка с обычным броском.
        a,b,details=super().sides(left,right)
        n=self.boss_orders.get((left[0].id,right[0].id))
        if n:
            plan=self.log[n]
            effect=0
            if plan.why=='decoy' and len(right)>1:
                effect=min(b*.25,self.strength(right[-1]))
            if plan.why=='snare' and right[0].beast:
                effect=min(b*.25,plan.delta['skill']/10)
            plan.delta.update(effect=effect,opposition=b)
            b-=effect
        return a,b,details

    def personal_turn(self, volunteer, foe, site, cause, epic=False):
        # Свидетельство обиды + известие об угрозе. До предложения
        # проверяем путь. Конкретный человек может отказаться по риску.
        refused=set()
        for i,proof in list(self.personal[foe.id].items()):
            x=self.p[i]
            if (not self.adult(x) or not self.local(x,x.home) or self.guarding(x)
                or i in self.captain or self.ban(i,'attack')
                or (x.home!=site and not self.itinerary(x,x.home,site,'foot')[1])):
                continue
            if epic and (not self._ready_epic(x) or (i,'necromancer') in self.epic_attempts):
                continue
            if not epic and (x.home!=site or self.ruler(i) or any(g.key=='hunt' and g.b==foe.id
                       and not (g.end or g.cancelled) for g in x.goals)):
                continue
            if not self.fresh_claim(x,foe,proof,site,epic):
                refused.add(i)
                continue
            n=self.weigh(x,foe,'hunt',proof)
            accepted=self.log[n].delta['accept']
            choice=self.record('first_claim',i,foe.id,why='accept' if accepted else 'decline',
                refs=because((proof,'personal'),(n,'risk'),(cause,'notice')))
            if accepted:
                return x,choice
            self.prepare_claim(x,foe,choice,n)
            refused.add(i)
        return (None,cause) if volunteer and volunteer.id in refused else (volunteer,cause)

    def oath_restraint(self,x,act):
        return (12 if act=='avenge' else 38)+x.traits[1]

    def keep_oath(self,x,y,n,why):
        # Обет весит больше одного обычного мотива. Только серьёзная
        # угроза с подтверждением, месть или защита близкого дают перевес.
        oath=x.hero.oath
        event=self.log[n]
        attack=self.log[link(event,'contest')] if event.kind=='win' else None
        ward=attack.c if attack and attack.kind=='attack' else 0
        danger=bool(attack and attack.b==x.id and attack.a==y.id)
        scores={'mercy':14+x.traits[1]}
        if (why=='avenge' or y.id in self.grievances[x.id]) and (y.id in x.enemies or y.id in self.grievances[x.id]):
            scores['revenge']=7+2*x.traits[3]
        if danger and (x.fear=='death' or x.fear=='cell' and y.id in self.grievances[x.id] and self.log[self.grievances[x.id][y.id]].kind=='capture'):
            scores['fear']=25-x.traits[0]
        if ward and (ward in self.kin(x) or ward in x.friends) and attack.a==x.id and attack.why=='save' and (attack.b==y.id):
            scores['kin']=12+x.values['family']//10
        decision=max(scores,key=scores.get)
        m=self.record('oath_choice',x.id,y.id,ward,why=decision,
                      refs={n:'danger',oath:'promise'},scores=scores)
        if decision=='mercy':
            return True
        # Срыв в момент решения отнимает сан даже если жертву потом
        # спасёт другой человек. Возвращаем реальное прежнее мастерство.
        old=next((key for key in reversed(x.learned) if key not in ('paladin','knight','necromancer')), 'novice')
        change=self._change(x,old,'fall',m)
        self.record('oath_broken',x.id,y.id,ward,why=decision,
                    refs={oath:'oath',m:'choice',change:'consequence'},new=old)
        return False

    def intent(self,x,e,kind):
        """Отдельное решение о насилии до поборов. Обида имеет адресата.
        По шкале ценностей 0–100 высокий запрос власти может сам по себе
        перевесить верность, но посредственного без личной беды не хватит."""
        if x.id in self.motives:
            return True
        if not self.local(x,x.home) or not self.adult(x):
            return False
        hurts=self.grievances[x.id]
        foe=next((j for j in reversed(hurts) if self.p[j].alive and j!=x.id),0)
        hurt=hurts.get(foe,0)
        ambition=x.values['authority']+3*x.traits[2]
        grievance=(60+5*x.traits[3]) if hurt else 0
        cost=70+3*x.traits[1]+x.values['justice']//10
        why='power' if ambition>=grievance else 'loss' if self.log[hurt].kind=='news' else 'grudge'
        if why=='power' and x.values['authority']<60:
            return False
        if max(ambition,grievance)<=cost:
            return False
        enemy=foe if why!='power' else 0
        m=self.record('resolve_power',x.id,enemy,why=why,refs=because(
            (hurt if enemy else 0,'cause'),(e.id,'opportunity')),
            authority=x.values['authority'],greed=x.traits[2],anger=x.traits[3],
            pressure=max(ambition,grievance),restraint=cost,means=kind)
        self.motives[x.id]=m
        return True

    def claim_command(self):
        # Подготовка занимает минимум год. Через год снова должны быть
        # и ремесло, и свободная могила, и желание пойти на этот шаг.
        if self.lord or self.day<self.next_lord or len(self.fallen)<3:
            return
        for x in self.p.values():
            if (x.beast or not x.alive or x.prisoner or x.id in self.current
                or self.t-x.born<72 or self.ruler(x.id) or not self.present(x.id)
                or not self.lord_candidate(x)):
                continue
            first=self.local_fallen(x)[0]
            grave=self.fallen[first]
            if not self.intent(x,self.log[grave],'necromancer'):
                continue
            cause=self.motives[x.id]
            if x.id not in self.debates:
                self.debates[x.id]=self.record('grave_plan',x.id,first,why='seek_army',
                    refs={cause:'intent',grave:'dead'},place=x.home)
                continue
            plan=self.debates[x.id]
            if self.day-self.log[plan].day<YEAR:
                continue
            self.lord=x.id
            self.dark_origin=self.record('dark_lord',x.id,first,why='necromancer',
                refs=because((plan,'plan'),(grave,'dead'),(cause,'intent')),place=x.home)
            return

    def collect_dues(self,d):
        x=self.p[d.who]
        if not x.beast:
            if x.id not in self.motives or not self.local(x,x.home):
                return
            choice=self.log[self.motives[x.id]]
            target=self.p.get(choice.b)
            if target and target.alive and target.home!=x.home and target.home not in self.s[x.home].links:
                # Обидчик недоступен. На чужой земле ищем посредников.
                if d.wealth>=8 and len(d.clients)<5:
                    self.recruit_client(d,self.provinces[x.home])
                return
        return super().collect_dues(d)

    def last_stand(self,d,w,n,party,ruler):
        # Разгром войска не убивает командира. За ним ещё надо погнаться,
        # настичь его и победить в обычном бою. Без свидетелей нет погони.
        foe=self.p[d.who]
        traitor,proof=self.opponents.get(foe.id,(0,0))
        self.settle_front(d,'split' if w.taken else 'routed',n)
        for i in sorted(dict.fromkeys([traitor,*party]),key=lambda j:j not in self.personal[foe.id]):
            if not i or i==foe.id:
                continue
            x=self.p[i]
            if x.beast or not self.local(x,x.home) or self.guarding(x):
                continue
            risk=self.weigh(x,foe,'hunt',n)
            if self.log[risk].delta['accept']:
                order=self.record('pursuit_order',i,foe.id,why='breach',refs=because(
                    (n,'battle'),(risk,'risk'),(proof if i==traitor else 0,'betrayal')))
                if self.aim(x,'hunt',foe.id,0,order,85):
                    break

    def invasion_council(self,x,d,lands,preferred):
        """До списания денег считаем доступный набор по той же норме 19%,
        что в volunteers. Для противника берём видимую армию или оценку
        ополчения (середина диапазона набора). Бой остаётся в front23."""
        host=self.undead.get(x.id)
        access={d.base,x.home,*(self.p[i].home for i in d.clients)}
        realms={self.provinces[k].realm for k in access}
        available=sum(int(p.people*.19) for p in self.provinces.values()
                      if p.realm in realms and not p.master)
        own=host.size if host and host.size else min(available,d.wealth*2,1200+420*len(d.clients))
        def defence(p):
            u=self.field_hosts.get(p.realm)
            return u.size if u and u.size else sum(int(q.people*.14) for q in self.provinces.values()
                                                  if q.realm==p.realm and not q.master)
        floor=max(.45,1.16-.065*x.traits[0])
        target=preferred if own>=floor*defence(preferred) else min(lands,key=defence)
        enemy=defence(target)
        proceed=own>=floor*enemy and (bool(host and host.size) or own>=250)
        why=('wait' if not proceed else 'reckless' if own<.7*enemy else
             'weaker' if target!=preferred else 'ready')
        d.remember(self.record('war_council',x.id,self.g[target.realm].ruler,
            loc=target.loc,why=why,refs=because((d.last,'power'),(self.alert_event,'unrest')),
            own=own,enemy=enemy,bravery=x.traits[0],floor=floor,proceed=proceed))
        return target if proceed else None
