"""За что человек берётся после беды.

Гибель, разорение и недород происходят внутри других действий. Делаем
выбор позже, когда уже известны наследник, уцелевшие и остаток денег.
Не перебираем население каждый месяц. Следующую встречу назначаем только
при конкретной причине: прошёл урок, вернулась весть, отказал помощник.
"""
from engine.model import because
from engine.runtime import SEASON, YEAR, MONTH
from modules.grief import Loss, impact, motives, threshold


class Grief:
    def __init__(self,*args,**kw):
        self.awakened_by={}      # первый перелом, не стирается вместе с целью
        self.personal_losses={}           # (житель, исходное событие) -> личное знание
        self.grief_rest={}       # до какого дня горе помешает работе
        self.grief_refusal={}    # только собственная просьба или виденное предательство
        self.lean_year={}
        self.grief_search={}
        super().__init__(*args,**kw)

    def can_work(self,x):
        return self.grief_rest.get(x.id,0)<=self.day and super().can_work(x)

    record_kinds={'vow','inherit','roof_lost','hunger','betrayal32','broken_word','inquiry'}

    def after_record(self,e):
        if e.kind=='vow':
            shock=self.awakened_by.get(e.a)
            if shock:
                # Это причина снятия ограничения, не обязательно мотив
                # конкретной клятвы. Его прежняя ссылка cause остаётся.
                e.refs.setdefault(shock,'turning_point')
                e.delta['grief_cause']=self.log[shock].why
        elif e.kind=='hunger':
            # Сначала дать месяц на обычную торговлю и помощь. До зимней
            # проверки harvest.hunger_check (120 дней) останется сезон.
            self.schedule(MONTH,self.family_shortage,e.id)
        elif e.kind=='roof_lost':
            self.schedule(1,self.home_lost,e.id)
        elif e.kind=='inherit':
            case=next((n for n in e.refs if self.log[n].kind=='kill'),0)
            if case:
                # Наследник знает о смерти, но не обязательно видел убийцу.
                self.schedule(SEASON,self.loss_notice,e.a,case,e.id)
        elif e.kind=='inquiry':
            case=next((n for n in e.refs if self.log[n].kind=='kill'),0)
            if case:
                decision=self.grief_search.pop((e.a,case),0)
                if decision:
                    e.refs[decision]='decision'
                    loss=self.personal_losses[e.a,case]
                    self.schedule(1,self.grieve,e.a,loss,decision,e.id)
                elif e.why=='unknown':
                    self.schedule(1,self.loss_notice,e.a,case,e.id)
        elif e.kind=='betrayal32':
            self.grief_refusal[e.b]=e.id
        elif e.kind=='broken_word' and e.delta.get('deliberate'):
            self.grief_refusal[e.b]=e.id

    def report_fall(self,y,killer,n):
        """Быть убитым в бою и стать жертвой преступления — разные вещи.
        Очевидец сообщает семье только о гибели. Письмо проходит обычный
        путь, со всеми ограничениями на автора, адресата и срок доставки."""
        from ..telling.tidings import Message
        loc=self.log[n].loc
        writers=[i for i in self.targets(loc) if i!=killer.id and self.adult(self.p[i])
                 and self.can_write(self.p[i],loc) and not self.ban(i,'truth')]
        for i in self.kin(y):
            z=self.p[i]
            if i==killer.id or z.beast or self.t-z.born<52 or (i,y.id) in self.forgotten:
                continue
            if self.local(z,loc) and i not in self.stone:
                source=self.record('fall_notice',i,y.id,why='witness',refs={n:'loss'})
                self.loss_notice(i,n,source)
            elif writers:
                writer=max(writers,key=lambda j:(j in self.kin(z),self.regard(j,i)))
                source=self.record('fall_notice',writer,y.id,why='letter',refs={n:'loss'})
                self.send(Message(source,'letter',loc,i,z.clan,0,writer),1)

    def weighing_loss(self,x,n):
        """Уже есть личный выбор вместо двух автоматических целей из
        tidings и bonds. Память о враге и отмена ложного обвинения остаются."""
        return (x.id,self.log[n].delta.get('fact')) in self.personal_losses

    def believe_murder(self,x,victim,claim,n,previous):
        case=self.log[n].delta['fact']
        self.loss_notice(x.id,case,n)
        super().believe_murder(x,victim,claim,n,previous)

    def loss_notice(self,i,case,n):
        x=self.p[i]
        fact,e=self.log[case],self.log[n]
        if (not x.alive or x.beast or fact.kind!='kill' or self.p[fact.b].alive or self.p[fact.b].beast
                or fact.delta.get('liability') not in ('murder','defence','war') or i==fact.a
                or self.p[fact.b].death!=case or (i,fact.b) in self.forgotten
                or fact.t-x.born<52 or fact.b in x.enemies):
            return
        suspect=e.b if e.kind=='news' else 0
        confidence=e.delta.get('confidence',0) if suspect else 0
        old=self.personal_losses.get((i,case))
        if old:
            confirmed=(old.confidence<90<=confidence and old.previous
                       and self.log[old.previous].why=='seek')
            if (old.learn(n,suspect,confidence) or confirmed) and old.previous:
                # Обвинение могло измениться в пути. Даже крайне мстительный
                # не наследует право преследовать прежнего подозреваемого.
                if self.log[old.previous].why in ('seek','train','avenge','ask','accept'):
                    old.tried.discard('avenge')
                    self.schedule(1,self.grieve,i,old,old.previous,n)
            return
        loss=Loss(case,'killed',fact.b,n,suspect,confidence)
        self.personal_losses[i,case]=loss
        # Не подменяем ответ заранее начатым расследованием.
        self.inquiries.discard((i,case))
        self.schedule(1,self.grieve,i,loss,0,n)

    def home_lost(self,n):
        e=self.log[n]
        ruin=next((self.log[j] for j in e.refs if self.log[j].kind=='devastation'),None)
        for i in e.affected:
            x=self.p[i]
            if (self.displaced.get(i)!=n or x.beast or not self.local(x,e.loc)
                    or self.t-x.born<52 or i in self.stone):
                continue
            # Лишь тот, кто был на месте, может узнать нападавшего.
            attacker=ruin.a if ruin and ruin.id not in self.unseen and not self.active40(ruin.a,'veil') else 0
            loss=Loss(n,'home',0,n,attacker,100 if attacker else 0)
            self.grieve(i,loss,0,n)

    def family_shortage(self,n):
        e=self.log[n]
        parents={}
        for i in e.affected:
            y=self.p[i]
            if (y.food!=n or not self.local(y,e.loc) or y.beast or self.adult(y)
                    or self.means(y,'food') or y.money>=self.price(y,'buy')):
                continue
            for j in (*y.parents,*self.guards_of.get(i,())):
                x=self.p[j]
                if (self.adult(x) and self.together(x,y) and (j,i) not in self.forgotten
                        and i not in x.enemies):
                    parents.setdefault(j,[]).append(y)
        for i,children in parents.items():
            x=self.p[i]
            hungry=[y for y in children if y.food==n]
            if not hungry:
                continue
            # Обычная покупка хлеба — дело семьи. Беда, требующая
            # пересмотреть всю жизнь, — денег не хватает на всех детей
            # либо ребёнок снова остался без еды следующей зимой.
            child=max(hungry,key=lambda y:y.born)
            repeated=self.day-self.lean_year.get((i,child.id),-2*YEAR)<=YEAR
            self.lean_year[i,child.id]=self.day
            cost=sum(self.price(y,'buy') for y in hungry)
            # Если покупка не съест даже последнюю смену, это всё ещё
            # повседневный расход. Помощь остаётся в harvest.hunger_check.
            if self.budget(x)>=cost+(self.d.JOB_PAY if repeated else 0):
                continue
            self.grieve(i,Loss(n,'hunger',child.id,n),0,n,repeated)

    def shaken(self,x,loss,repeated):
        """Считаем один раз. Смерть необратимее потери крова, недород
        может закончиться ближайшим обозом. Разница между ступенями
        равна 10 — вкладу уровня честолюбия в lives.consider."""
        y=self.p.get(loss.person)
        hardship=10*(self.budget(x)<self.price(x,'buy'))+10*int(repeated)
        if loss.kind=='killed':
            base=46 if y.id in (*x.parents,*x.children) or y.id==x.spouse else 36
            past=self.departed.get(y.id)
            if past and past['spouse']==x.id:
                base=46
        elif loss.kind=='home':
            base=36+10*(x.odd=='home' or x.fear=='ruin')
        else:
            base=26+10*(x.fear=='hunger' or bool(x.food))
        attachment=self.regard(x.id,y.id) if y else 0
        value=x.values['family'] if y else max(x.values['family'],x.values['wealth'])
        loss.impact=impact(base,x.traits[1],value,hardship,attachment)
        limit=threshold(x.ambition)
        if loss.impact>=limit and x.simple:
            n=self.record('turning_point',x.id,loss.person,why=loss.kind,
                          refs=because((loss.source,'loss'),(loss.evidence,'notice')),
                          impact=loss.impact,threshold=limit,ambition=x.ambition,
                          hardship=hardship,attachment=attachment,value=value)
            # Это единственное изменение статуса. Его видят и бой против
            # правителя, и набор в отряд, и клятвы. Навыка боя оно не даёт.
            x.simple=False
            self.awakened_by[x.id]=n
            return n
        return 0

    def grieve(self,i,loss,previous,proof,repeated=False):
        x=self.p[i]
        y=self.p.get(loss.person)
        if (not x.alive or x.beast or previous!=loss.previous or i in self.stone
                or (i,loss.person) in self.forgotten or self.active40(i,'sleep')):
            return
        if loss.kind=='killed' and (y.alive or y.id in self.returned or y.death!=loss.source):
            return
        if loss.kind=='hunger' and (not y.alive or y.food!=loss.source or not self.together(x,y)):
            return
        if loss.kind=='home' and self.displaced.get(i)!=loss.source:
            return
        turning=self.shaken(x,loss,repeated) if not previous else 0
        free=self.local(x,x.home) and not self.guarding(x)
        talk=free and not self.ban(i,'speech') and 'voice' not in self.scars.get(i,{})
        foe=self.p.get(loss.suspect)
        if (not foe or not foe.alive or foe is x or (i,foe.id) in self.forgotten
                or foe.id in x.friends or foe.beast and self.peace(foe)):
            foe=None
        if previous and loss.suspect and not foe:
            # Месть отменяется, когда противника уже нет. Не начинаем
            # новую войну с его наследниками.
            self.record('grief_end',i,loss.suspect,loss.person,why='no_target',
                        refs=because((previous,'decision'),(self.p[loss.suspect].death,'dead')))
            return
        danger=bool(foe and self.strength(x)<self.strength(foe))
        fee=self.d.JOB_PAY
        money=self.budget(x) if not self.ban(i,'money') else 0
        kin=[self.p[j] for j in self.kin(x) if self.together(x,self.p[j])
             and (i,j) not in self.forgotten and j not in x.enemies and not self.p[j].beast]
        # Младшему нужен живой кормилец. Учитываем тех, кто разделил
        # потерю, а не всех детей в селе. Второго опекуна не назначаем.
        young=[z for z in kin if z.born>x.born and not self.adult(z)
               and not self.guards_of.get(z.id) and
               ((loss.kind=='killed' and loss.person in z.parents) or
                (loss.kind=='home' and self.displaced.get(z.id)==loss.source))]
        ward=y if loss.kind=='hunger' else max(young,key=lambda z:z.born,default=None)
        poor=money<self.price(x,'buy')
        # Отказ «не справлюсь» виден по пустому доводу help: помощник
        # взвесил бой и счёл его безнадёжным (см. ask_after).
        answer_to=self.log[proof]
        excused=(answer_to.kind=='grief_help' and answer_to.why=='refused'
                 and answer_to.delta['reasons']['help'] is None)
        if previous and answer_to.kind=='grief_lesson':
            # Урок пройден, следующая ступень — уже другой урок. Без этого
            # ученик после одного года оставался слабее врага навсегда.
            # Предел в четыре урока на жизнь общий (training21).
            loss.lessons+=1
            loss.tried.discard('train')
        scores=motives(x,loss,danger=danger,dependent=bool(ward),
                       alone=not kin and not x.friends,poor=poor,excused=excused)
        # Когда некого обвинить и некуда ехать, «смирился» не должно
        # получаться автоматически. Даже тихий человек может не справиться.
        # За каждый недостающий до перелома балл убираем один довод
        # за срыв. При нищете в одиночку этой опоры нет.
        gap=0 if poor and not kin else max(0,threshold(x.ambition)-loss.impact)
        reasons={'accept':scores['accept'],'break_down':scores['break_down']-gap}
        if (ward and not self.ban(i,'money') and (money>=self.price(ward,'buy')
                or self.adult(x) and self.station(x)==x.home and self.can_work(x))):
            reasons['care']=scores['care']

        # Уйти можно туда, где есть близкие или избыток хлеба на
        # знакомой дороге. С той же семьёй, что при обычном переезде.
        dest=None
        if (free and self.adult(x) and self.free43(x) and not self.ruler(i) and not x.service
                and not self.ban(i,'flight') and (loss.kind!='killed' or danger or x.fear=='death')):
            hosts={self.p[j].home for j in (*self.kin(x),*x.friends)
                   if self.p[j].alive and not self.p[j].beast and (i,j) not in self.forgotten}
            roads=[self.s[j] for j in self.s[x.home].links if self.s[j].people
                   and j not in self.damage33 and (j in hosts or self.s[j].crop>len(self.s[j].people))
                   and (not foe or foe.home!=j)]
            if roads:
                dest=max(roads,key=lambda s:(s.id in hosts,s.crop-len(s.people)))
                reasons['leave']=scores['leave']

        violent=bool(foe and free and x.odd!='mercy' and not self.ban(i,'attack')
                     and not (x.simple and self.ruler(foe.id)))
        tutor=None
        if violent:
            # Тихий человек может защищать себя, но не начинает
            # многолетнюю вендетту без потрясения. Учиться можно и раньше.
            if not x.simple or not danger:
                reasons['avenge']=scores['avenge']
            if talk and money>=fee and self.training21[i]<4:
                skill=self.battle_skill(x)
                tutors=[self.p[j] for j in self.targets(x.home) if j not in (i,foe.id)
                        and j not in x.enemies and self.p[j].skills[skill]>x.skills[skill]
                        and self.qualified(self.p[j]) and self.paid_escort(self.p[j])
                        and self.together(x,self.p[j])]
                tutor=max(tutors,key=lambda z:z.skills[skill],default=None)
                if tutor:
                    reasons['train']=scores['train']

        # Для суда нужно известие с именем. На зверя просят охоту,
        # за хлебом идут к тому, у кого есть деньги на него.
        helper=None
        if talk and foe and not foe.beast and loss.kind=='killed' and not self.ban(i,'trial'):
            judge=self.court_officer(x,foe)
            if judge and self.together(x,foe):
                helper=self.p[judge]
        elif talk and ((foe and foe.beast) or ward):
            def useful(h):
                if foe and foe.beast:
                    return (self.strength(h)>self.strength(x) and not self.ban(h.id,'attack')
                            and foe.id not in h.friends and not self.guarding(h))
                return self.budget(h)>=self.price(ward,'buy') and not h.food and not self.ban(h.id,'money')
            helpers=[self.p[j] for j in self.targets(x.home) if j!=i and j!=loss.suspect
                     and self.adult(self.p[j]) and j not in x.enemies and i not in self.p[j].enemies
                     and self.together(x,self.p[j]) and useful(self.p[j])]
            helper=max(helpers,key=lambda h:(bool(self.debt34(h.id,i)),h in kin or h.id in x.friends,
                       self.ruler(h.id),self.strength(h)),default=None)
        if helper and (foe or ward and ward.food) and not (not foe and helper is ward):
            reasons['ask']=scores['ask']

        if (talk and loss.kind=='killed' and self.log[loss.source].delta.get('liability')=='murder'
                and (not loss.suspect or self.log[loss.evidence].why=='rumor')):
            reasons['seek']=scores['seek']
        site=self.log[loss.source].loc
        if (talk and loss.kind=='killed' and self.adult(x) and self.departed.get(y.id)
                and not hasattr(y,'former') and self.day-self.log[loss.source].day<=YEAR
                and self.t-y.born>=72 and (i,y.id) not in self.requests_dead
                and i in self.departed[y.id]['family']):
            # Адрес известен из сообщения о гибели. На расстоянии нельзя
            # узнать, свободна ли могила или есть ли там мастер. Человек
            # вправе рискнуть деньгами и временем, а приехать слишком поздно.
            if site!=x.home:
                days,path=self.itinerary(x,x.home,site,self.mode(x,'visit_grave'))
                if (path and not self.ruler(i) and not self.guarding(x) and not x.service
                        and self.provisions(x,days)<=money and self.free43(x)):
                    reasons['restore']=scores['restore']
            elif self.available_grave(y.id,site):
                # На месте уже видно, есть ли к кому обращаться. Проверка
                # доступности не означает согласия на цену или услугу.
                if (self.local_binder(x) or self.devil and self._surgeon(self.devil) and self.can_ask(x)
                        and any(r[0] is x and r[1]=='return_dead' and r[2]==y.id for r in self.personal37())):
                    reasons['restore']=scores['restore']

        blame=self.grief_refusal.get(loss.person) or self.grief_refusal.get(i)
        if previous and self.log[proof].kind=='grief_help' and self.log[proof].why=='refused':
            blame=proof
        if blame:
            # Только документированный отказ или донос, связанный с
            # этой бедой. Никого не обвиняем за отсутствие в журнале.
            b=self.log[blame]
            refused=blame==proof and b.kind=='grief_help'
            betrayal=(b.kind=='betrayal32' and b.b==i and b.c==loss.suspect
                      and b.loc==self.log[loss.source].loc and 0<=self.log[loss.source].day-b.day<=SEASON)
            broken=(b.kind=='broken_word' and b.b==i and b.c==loss.person and b.c
                    and loss.source in self.log[b.delta['promise']].refs)
            if ((refused or betrayal or broken) and b.a!=i and self.p[b.a].alive
                    and (i,b.a) not in self.forgotten):
                reasons['blame']=scores['blame']
        answer,options=loss.choose(lambda rows:self.answer(x,'grief',rows),reasons)
        if not answer:
            return
        refs=because((loss.source,'loss'),(loss.evidence,'notice'),(turning,'turning_point'),
                     (proof,'change' if previous else 'notice'),(previous,'previous'),
                     (blame if answer=='blame' else 0,'refusal'))
        n=self.record('grief_turn' if previous else 'grief',i,loss.suspect,loss.person,
                      why=answer,refs=refs,loss=loss.kind,source=loss.source,impact=loss.impact,
                      threshold=threshold(x.ambition),confidence=loss.confidence,
                      reasons=options,scores={k:v+self.bent(x,'grief',k) for k,v in options.items()},
                      money=money,alone=not kin,danger=danger,ward=ward.id if ward else 0)
        loss.previous=n
        if answer in ('accept','break_down','train','care','leave','restore'):
            # Не призывать того же человека на охоту вопреки только что
            # принятому решению. Новая личная беда даст новый повод.
            if self.personal.get(loss.suspect,{}).get(i)==loss.evidence:
                self.personal[loss.suspect].pop(i)
        if answer=='accept':
            # Это решение о конкретном обвинении. Не мешает отреагировать
            # на новую беду. Старую месть по той же вести прекращаем.
            self.inquiries.discard((i,loss.source))
            for g in x.goals:
                if g.key=='avenge' and g.b==loss.suspect and g.c==loss.person and not g.end:
                    g.cancelled=True
            if x.enemies.get(loss.suspect)==loss.evidence:
                x.enemies.pop(loss.suspect)
        elif answer=='break_down':
            # Один сезон пропущенной работы и обычных дел.
            self.grief_rest[i]=self.day+SEASON
            x.blocked=max(x.blocked,self.t+1)
            self.log[n].delta['until']=self.grief_rest[i]
            # Придя в себя, человек решает заново: смириться, мстить,
            # уехать. Сломаться второй раз от той же беды нельзя (tried).
            self.schedule(SEASON+1,self.grieve,i,loss,n,n)
        elif answer=='leave':
            self.relocate(x,dest.id,'loss',n)
        elif answer=='blame':
            x.enemies[b.a]=n
            self.feel(i,b.a,'hatred',75,n)
            self.grievances[i][b.a]=n
            self.log[n].delta['blamed']=b.a
        elif answer=='care':
            self.care_after(x,ward,n)
        elif answer=='seek':
            self.grief_search[i,loss.source]=n
            if (x.home!=site and self.free43(x) and not x.service and not self.ruler(i)
                    and self.log[loss.evidence].kind=='news'):
                # Из слуха известно место, но не то, остался ли там
                # очевидец. При недоступной дороге можно расспросить дома.
                if self.depart(x,site,'seek_witness',loss.person,refs={n:'decision'}):
                    return
            self.inquiries.add((i,loss.source))
        elif answer=='train':
            m=self.record('grief_lesson',i,tutor.id,loss.suspect,why='train',refs={n:'cause'},
                          paid=fee,skill=skill,level=x.skills[skill]+1)
            self.pay_lesson(x,tutor,skill,m)
            # Год на обучение, как на первое ремесло. Вернувшись,
            # проверяем, кто ещё жив, что стало известно и хватит ли сил.
            self.schedule(YEAR,self.grieve,i,loss,n,m)
        elif answer=='avenge':
            if loss.kind=='killed' and not x.simple:
                self.feud(x,foe.id,y.id,n,self.legacy_index.get(y.id,0))
            else:
                key='hunt' if foe.beast and not loss.person else 'avenge'
                g=self.aim(x,key,foe.id,loss.person,n,77)
                if g:
                    self.consider(x,key,n,loss.impact,g)
        elif answer=='ask':
            self.ask_after(x,loss,foe,ward,helper,n)
        elif answer=='restore':
            if site!=x.home:
                self.depart(x,site,'visit_grave',y.id,refs={n:'decision'})
            else:
                self.restore_after(x,loss,n)

    def local_binder(self,x):
        return next((self.p[j] for j in self.targets(x.home) if j!=x.id and j not in x.enemies
                     and self.can_bind(self.p[j]) and self.together(x,self.p[j])),None)

    def restore_after(self,x,loss,n,arrival=0):
        """По приходе к могиле прежние условия могли исчезнуть. У занятого
        тела нет второго владельца. Отказ не даёт повторного броска."""
        y=self.p[loss.person]
        if not self.local(x,x.home) or x.id in self.stone or y.id in self.returned:
            return
        m=self.record('grave_visit',x.id,y.id,why='restore',
                      refs=because((n,'decision'),(arrival,'journey'),(loss.source,'dead')))
        if (self.available_grave(y.id,x.home) and self.day-self.log[loss.source].day<=YEAR
                and (x.id,y.id) not in self.forgotten and not self.ban(x.id,'speech')
                and 'voice' not in self.scars.get(x.id,())):
            master=self.local_binder(x)
            if master and (x.id,y.id) not in self.requests_dead:
                if self.raise_for(master,x,y,self.departed[y.id],m):
                    return
            elif self.devil and self._surgeon(self.devil) and self.can_ask(x):
                # Общие ограничения личной просьбы. Путешествие к могиле
                # не создаёт права обойти очерёдность сделок.
                for args in self.personal37():
                    if args[0] is x and args[1]=='return_dead' and args[2]==y.id:
                        from .desires import Need
                        if self.bargain37(Need(*args,proof=m)):
                            return
                        break
        if not self.available_grave(y.id,x.home):
            obstacle='unavailable'
        elif self.day-self.log[loss.source].day>YEAR:
            obstacle='late'
        elif (x.id,y.id) in self.requests_dead:
            obstacle='refused'
        else:
            obstacle='no_offer'
        failure=self.record('grave_failure',x.id,y.id,why=obstacle,refs={m:'attempt'})
        self.schedule(1,self.grieve,x.id,loss,n,failure)

    def land(self,trip,reason=''):
        if trip.action not in ('visit_grave','seek_witness'):
            return super().land(trip,reason)
        # Как у выезда на восстановление села. Сначала закончить дорогу,
        # потом решать дело и оплачивать обратный путь.
        from dataclasses import replace
        super().land(replace(trip,origin=trip.dest),reason)
        x=self.p[trip.actor]
        if reason or not self.local(x,trip.dest):
            return
        n=next(j for j,role in trip.refs.items() if role=='decision')
        loss=self.personal_losses[x.id,self.log[n].delta['source']]
        if loss.previous==n:
            if trip.action=='visit_grave':
                self.restore_after(x,loss,n,trip.last)
            else:
                self.question_witness(x.id,loss.source,trip.last)
        if self.local(x,trip.dest):
            self.depart(x,trip.origin,'return',refs={trip.start:'visit'})

    def care_after(self,x,y,n):
        # Близкий не создаёт деньги из воздуха. Ради хлеба можно
        # отработать настоящую смену; выручка облагается обычным налогом.
        fee=self.price(y,'buy')
        if self.budget(x)<fee and self.station(x)==x.home and self.can_work(x):
            self._sale(x,x.home,'care',{n:'motive'})
        if not self.together(x,y) or self.budget(x)<fee or self.ban(x.id,'money'):
            self.record('grief_aid',x.id,y.id,why='short',refs={n:'decision'},paid=0)
            return
        if y.food:
            m=self.buy_for(x,y,y.food,fee,n)
        else:
            # Обычный размер содержания из bonds, но не больше остатка
            # после собственных обязательств. Опека меняет круг kin.
            amount=min(self.budget(x),self.d.SERVICE_PAY)
            m=self.record('grief_aid',x.id,y.id,why='support',refs={n:'decision'},paid=amount)
            self._move_cash(x,y,m,amount)
        if (self.log[n].kind in ('grief','grief_turn') and self.log[n].delta['loss']!='hunger'
                and y.id not in x.children and not self.guards_of.get(y.id)):
            self.guards_of[y.id][x.id]=self.dependents[x.id][y.id]=m
        self.feel(y.id,x.id,'gratitude',45,m)

    def ask_after(self,x,loss,foe,ward,h,n):
        if foe and not foe.beast:
            g=self.aim(x,'avenge',foe.id,loss.person,n,60)
            if g:
                self.trial(x,foe,g,h,loss.evidence)
            return
        proof=self.debt34(h.id,x.id)
        # Помощник принимает собственное решение. Для боя остаётся
        # обычная оценка риска, для хлеба учитываем цену и свой достаток.
        risk=0
        if foe:
            risk=self.weigh(h,foe,'hunt',n)
            able=self.log[risk].delta['accept']
        else:
            able=self.budget(h)>=self.price(ward,'buy')
        reasons={'help':(3*h.traits[1]+h.values['justice']//5+12*(x.id in h.friends)
                         +12*(x.id in self.kin(h))+24*bool(proof)) if able else None,
                 'refuse':2*h.traits[2]+h.values['freedom']//5}
        yes=self.answer(h,'aid',reasons)=='help'
        m=self.record('grief_help',h.id,x.id,foe.id if foe else ward.id,
                      why='agreed' if yes else 'refused',
                      refs=because((n,'request'),(risk,'risk'),(proof,'obligation')),reasons=reasons)
        if not yes:
            self.schedule(1,self.grieve,x.id,loss,n,m)
        elif foe:
            self.aim(h,'hunt',foe.id,0,m,78)
        else:
            self.care_after(h,ward,m)
