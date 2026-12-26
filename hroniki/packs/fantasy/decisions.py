"""Возможности и их полезность. Все оценки — условные очки одного хода,
а не вероятности. Типичная цель стоит 40–85, черта способна изменить
оценку на 0–36, странность — на 25–46. За риск отвечает оценка сил.
Возвращаем только реально выполненное действие и его последствия в мир.
"""
from engine.model import because, chance


class Choices:
    def price(self,x,kind,y=None):
        """В первой пробе цены фиксированы. Расширенный мир переопределяет
        этот расчёт, общий для проверки доступности и реального платежа."""
        return dict(land=14,buy=3,ransom=5,bribe=4,trade=8)[kind]

    def known_war(self,x):
        return self.g[x.clan].war

    def war_target(self,x,war):
        return self.g[self.g[x.clan].enemy].ruler

    def offer(self,x):
        """Мечта даёт одну долгую цель. Нужда, войны и знакомства создают
        краткосрочные альтернативы. Состоявшийся факт не повторяем каждый ход."""
        i=x.id
        group=self.g[x.clan]
        lord=group.ruler
        if x.prisoner:
            return
        if not any(self.log[g.start].kind=='wish' for g in x.goals):
            k=x.dream
            b=0
            if k=='rule':
                b=lord
            elif k=='relic':
                if self.items:
                    b=self.r.choice(list(self.items.values()))
                else:
                    k='rich'
            elif k=='serve':
                b=lord
            if (k=='family' and x.spouse) or b==i:
                k,b='rich',0
            n=self.record('wish',i,b,why=k,goal=k)
            self.aim(x,k,b,0,n,46)
        war=self.known_war(x)
        if war and not any(g.start==war for g in x.goals):
            enemy=self.war_target(x,war)
            if enemy and lord!=i:
                self.aim(x,'raid',enemy,0,war,31+3*x.traits[0])
        if x.food and not any(g.start==x.food for g in x.goals):
            self.aim(x,'survive',0,0,x.food,70)
        if x.money<3 and not x.debts and self.r.random()<.48:
            self.aim(x,'borrow',0,0,self.record('need',i,why='ruin',coins=x.money),55)
        if not x.service and lord and i!=lord and (war or x.odd=='crowd'):
            if not any(g.key=='serve' and g.b==lord for g in x.goals):
                self.aim(x,'serve',lord,0,war or self.record('need',i,why='alone',coins=x.money),38)

    def valid(self,x,g):
        k=g.key
        y=self.p.get(g.b)
        if g.end or g.cancelled:
            return False
        ok=not y or y.alive
        if k=='save':
            ok=ok and self.p[g.c].alive and self.p[g.c].prisoner==g.b
        if k=='escape':
            ok=ok and x.prisoner==g.b
        if k in ('rule','claim','revolt','serve'):
            realm=(self.service_realm(x,g.b) if k=='serve' and hasattr(self,'service_realm') else self.g[x.clan])
            ok=ok and realm and realm.ruler==g.b and g.b
            if k=='serve':
                ok=ok and not x.service
        if k=='relic':
            ok=ok and bool(y.goods)
        if k=='recover' and self.log[g.start].kind=='crown':
            ok=ok and self.g[x.clan].ruler==g.b
        if k=='raid':
            ok=ok and self.known_war(x)==g.start and self.war_target(x,g.start)==g.b
        if k=='family':
            ok=not x.spouse
        if k=='survive':
            ok=bool(x.food)
        if k=='repay':
            ok=ok and g.b in x.debts
        if k=='borrow':
            ok=x.money<3 and not x.debts
        if not ok:
            g.cancelled=True
        return ok and (not x.prisoner or k=='escape')

    def options(self,x,g,near):
        """Каждая запись — полезность, способ, адресат. Невозможность
        способа (нет выкупа, наставника и т.д.) не отменяет саму цель."""
        r=self.r
        brave,loyal,greedy,vengeful=x.traits
        k,b,odd=g.key,g.b,x.odd
        base=g.value
        if k in ('save','repay','raid'):
            base+=loyal*2+26*(odd=='oath')
        if k in ('save','family','serve'):
            base+=30*(odd=='crowd')-20*(odd=='lone')+12*(x.fear=='alone')
        if k in ('avenge','recover'):
            base+=25*(odd=='feud')
        if k in ('rich','relic','borrow'):
            base+=2*greedy+27*(odd=='gold')
        if k in ('hunt','relic','learn'):
            base+=28*(odd=='beast')
        if k in ('rule','revolt','claim'):
            base+=32*(odd=='rebel')+25*(odd=='fame')
        if k=='serve':
            base-=38*(odd=='rebel')
            if odd=='crowd':
                base+=min(16,len(self.s[self.p[b].home].people))
        if k=='survive':
            base+=25*(x.fear=='hunger')
        if k=='escape':
            base+=30*(x.fear=='cell')
        if k=='glory':
            base+=32*(odd=='fame')
        if k=='avenge':
            base-=32*(odd=='mercy')
        if k in ('borrow','repay'):
            base+=20*(x.fear=='ruin')
        kin=set(self.kin(x)) if k in ('family','rich','repay','glory') else ()
        def option(score,action,dst=b):
            return base+score+r.randrange(14),action,dst,g
        if k=='family':
            # Супруги и близкая родня исключены. Смотрим и соседние места.
            candidates=[y for y in near if y.female!=x.female and not y.spouse
                        and y.id not in kin and self.t-y.born>=64
                        and abs(x.born-y.born)<72 and not set(x.parents).intersection(y.parents)]
            if candidates:
                yield option(5,'marry',max(candidates,key=lambda y:y.money*greedy+10*y.skills[2]).id)
        elif k=='learn':
            tutors=[y for y in near if y.born<x.born-36 and max(y.skills)>max(x.skills)]
            if tutors:
                yield option(0,'study',max(tutors,key=lambda y:max(y.skills)).id)
        elif k=='serve':
            yield option(0,k)
        elif k=='borrow':
            rich=[y for y in near if y.money>=6 and x.id not in y.debts]
            if rich:
                yield option(0,k,max(rich,key=lambda y:y.money).id)
        elif k=='survive':
            if x.money>=self.price(x,'buy'):
                yield option(14-greedy,'buy')
            sites=[s for s in self.s.values() if s.id!=x.home and s.crop>len(s.people)
                   and self.path(x,s.id)[0]<=3]
            if sites:
                dest=max(sites,key=lambda s:len(s.people) if odd=='crowd' else s.crop-len(s.people))
                yield option(10-45*(odd=='home')+20*(odd=='crowd'),'move',dest.id)
            lord=self.g[x.clan].ruler
            if lord and lord!=x.id and not g.tries:
                yield option(9+loyal,'ask',lord)
        elif k in ('rich','repay'):
            # Недостающую сумму
            # можно заработать, взять силой или попросить отсрочку.
            cost=self.price(x,'land') if k=='rich' else x.debts[b][0]
            if x.money>=cost:
                yield option(25,'settle' if k=='repay' else 'land')
            else:
                yield option(8-brave,'work')
                victims=[y for y in near if y.money>=4 and y.id not in kin and y.id!=b]
                if victims:
                    victim=max(victims,key=lambda y:y.money)
                    yield option(2*brave+greedy-loyal*2-16*(x.fear=='death')-15*(odd=='mercy'),'rob',victim.id)
                if k=='repay' and b in x.enemies:
                    yield option(vengeful*3-loyal,'betray')
        elif k=='glory':
            foes=[y for y in near if y.id not in kin]
            if foes:
                yield option(brave,'duel',max(foes,key=lambda y:y.skills[2]).id)
        else:
            y=self.p[b]
            if k=='save' and x.money>=self.price(x,'ransom',y) and not y.beast:
                yield option(23-3*greedy-2*brave,'ransom')
            if k=='escape' and x.money>=self.price(x,'bribe',y) and not y.beast:
                yield option(15-2*greedy,'bribe')
            if k=='relic' and x.money>=self.price(x,'trade',y):
                yield option(16-2*greedy,'trade')
            risk=1-chance(self.strength(x),self.strength(y))
            score=brave*3-risk*(32+18*(x.fear=='death')+12*(x.fear=='cell'))
            if k=='save':
                score+=13*(odd=='mercy')
            if x.service==b:
                score-=2*loyal+20*(odd=='oath')
            if not y.prisoner:
                yield option(score,k)

    def begin(self,x,g,n):
        if not g.first:
            g.first=n
        g.tries+=1

    def decide(self,x):
        self.offer(x)
        # В пределах одного перехода доступны люди из дома и соседних селений.
        near=[]
        if getattr(self,'stage',0)>=40:
            # Не строим весь список соседей ради пустого набора целей.
            opts=[]
            ready=False
            for g in x.goals:
                if not self.valid(x,g):
                    continue
                if not ready and g.key in ('family','learn','borrow','rich','repay','glory'):
                    people,old,me=self.p,self.t-56,x.id
                    for site in [x.home,*self.s[x.home].links]:
                        near.extend([z for i in self.s[site].people if i!=me and
                                     (z:=people[i]).born<=old and not z.prisoner])
                    ready=True
                opts.extend(self.options(x,g,near))
        else:
            for site in [x.home,*self.s[x.home].links]:
                near.extend(self.p[i] for i in self.s[site].people if i!=x.id and self.t-self.p[i].born>=56
                            and not self.p[i].prisoner)
            opts=[o for g in x.goals if self.valid(x,g) for o in self.options(x,g,near)]
        if not opts:
            return
        score,act,b,g=(self.preferred34(x,opts) if self.stage>=34 else max(opts,key=lambda z:z[0]))
        if score<24:
            return
        self.hits['choice_'+act]+=1
        y=self.p.get(b)
        refs=because((g.start,'motive'))
        if g.last and self.log[g.last].kind=='capture' and x.freed:
            # Отсутствие стражи разрешает именно эту повторную попытку.
            refs[x.freed]='freedom'
        if g.last and self.log[g.last].kind in ('deny','work','rob','wound','spare','survive','refuse'):
            refs[g.last]='retry'
        self.undertake(x,y,g,act,b,refs)

    def undertake(self,x,y,g,act,b,refs):
        if act in ('avenge','rule','hunt','save','escape','raid','recover','revolt',
                   'claim','relic','duel','rob','betray'):
            self.fight(x,y,g,act,refs)
        else:
            self.civil(x,y,g,act,b,refs)
        self.after_action(x,g)

    def after_action(self,x,g):
        if x.alive and not g.end and g.tries<4:
            x.blocked=self.t+self.r.randint(4,16)
            self.wakeup(x)
        elif x.alive and self.r.random()<.25:
            self.wakeup(x)

    def civil(self,x,y,g,act,b,refs):
        i=x.id
        group=self.g[x.clan]
        k=g.key
        skill=2
        a=b if act not in ('move','buy','land','work') else 0
        c=g.c if act=='ransom' else 0
        def emit(kind,**delta):
            return self.record(kind,i,a,c,why=k,refs=refs,**delta)
        # Другая сторона решает, отвечать ли на просьбу. Отказ не исчезает:
        # он меняет отношения, иногда переводит нужду в политический конфликт.
        if act in ('ask','borrow','serve','trade','marry','ransom','study','bribe'):
            accept= .5+.04*y.traits[1]+.15*(i in y.friends)-.35*(i in y.enemies)
            if act in ('trade','bribe','ransom'):
                accept=.25+.07*y.traits[2]
            if act=='ask':
                refs.update(because((group.office,'title')))
                accept=(.85-.07*y.traits[2]) if group.treasury>=3 else 0
            if hasattr(self,'persuasion'):
                accept=self.persuasion(x,y,act,accept)
            if self.r.random()>accept:
                n=emit('deny',request=act,refused=i)
                self.begin(x,g,n)
                g.last=n
                x.enemies[b]=n
                if b==group.ruler:
                    self.aim(x,'revolt',b,0,n,42+4*x.traits[3])
                if g.tries>=2:
                    g.cancelled=True
                return
            if hasattr(self,'retract31') and self.retract31(x,y,g,act,refs):
                return
        if act=='marry':
            n=emit(act,union=[i,b])
            x.spouse,y.spouse=b,i
            self.move(x,y.home,n)
            x.friends[b]=y.friends[i]=n
        elif act=='study':
            best=max(range(4),key=lambda j:y.skills[j])
            n=emit(act,skill=best,gain=2)
            x.skills[best]+=2
            x.master,x.school=b,n
            x.friends[b]=y.friends[i]=n
            y.learn(2,'teach',True)
            skill=best
        elif act=='serve':
            if hasattr(self,'service_realm'):
                group=self.service_realm(x,b)
            refs.update(because((group.office,'title')))
            n=emit(act,service=b)
            x.service,x.oath=b,n
            x.skills[0]+=1
            skill=0
        elif act=='borrow':
            n=emit(act,loan=4,owed=5)
            x.receive(4,n)
            y.spend(4)
            x.debts[b]=(5,n)
            self.aim(x,'repay',b,0,n,48)
        elif act=='work':
            gain=self.r.randint(2,5)
            n=emit(act,gain=gain,total=x.money+gain)
            x.receive(gain,n)
            self.begin(x,g,n)
            g.last=n
            x.learn(3,act)
            return
        elif act=='land':
            price=self.price(x,'land')
            sources=x.spend(price)
            refs.update({u:'funds' for u in sources if u and refs.get(u)!='motive'})
            n=emit(act,spent=price,estate=i,funds=sources)
            x.estate=n
            x.skills[3]+=2
            skill=3
        elif act=='settle':
            amount,_=x.debts.pop(b)
            sources=x.spend(amount)
            refs.update({u:'funds' for u in sources if u and refs.get(u)!='motive'})
            n=emit(act,paid=amount,funds=sources)
            y.receive(amount,n)
            x.friends[b]=y.friends[i]=n
        elif act=='buy':
            price=self.price(x,'buy')
            n=emit(act,spent=price)
            x.spend(price)
            x.food=0
        elif act=='ask':
            n=emit(act,relief=3)
            group.treasury-=3
            x.food=0
            x.friends[b]=n
        elif act=='move':
            n=emit(act,dest=b)
            self.move(x,b,n)
            x.food=0
        elif act in ('bribe','ransom'):
            who=self.p[c or i]
            cost=self.price(x,act,y)
            refs[who.capture]='cell'
            n=emit(act,free=who.id,paid=cost)
            x.spend(cost)
            y.receive(cost,n)
            self.release(who,n)
            who.friends[i]=n
        elif act=='trade':
            item=next(iter(y.goods))
            refs.update(because((y.goods[item],'held')))
            price=self.price(x,act,y)
            n=emit(act,item=item,spent=price)
            x.spend(price)
            y.receive(price,n)
            self.give(item,x,n)
        else:
            raise ValueError(act)
        x.learn(skill,act,hard=act in ('study','trade','ransom','land','settle'))
        self.begin(x,g,n)
        self.finish(x,g,n)
