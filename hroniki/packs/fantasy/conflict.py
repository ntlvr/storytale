"""Конфликты на один сезон. Обе стороны могут позвать по одному союзнику.
Журнал отделяет замысел, решение союзника, результат и переход имущества.
В этой части нет проверки, интересно ли потом будет читать запись.
"""
from engine.model import chance,because


class Conflict:
    def strength(self,x):
        # Преимущество лучшего боевого навыка, небольшой вклад второго.
        a,b,c,d=x.skills
        if getattr(self,'stage',0)>=26 and not x.beast and self.profession(x) not in ('mage','necromancer'):
            b=0
        total=max(a,b)+min(a,b)*.35+.35*d+.15*c
        total+=6*('power' in x.goods)-2*('curse' in x.goods)
        if x.beast=='hoard':
            total+=x.money/7
        if x.beast=='frost':
            total+=6*(self.t%4==3)
        if x.prisoner:
            total*=.6
        if x.hurt and self.t-self.log[x.hurt].t<8:
            total*=.65
        return max(.5,total)

    def power_refs(self,x):
        refs=because((x.school,'training'),(x.oath,'training'),(x.reign,'title'),
                     (x.goods.get('power'),'weapon'),(x.goods.get('curse'),'burden'),
                     (x.capture,'cell'))
        if x.hurt and self.t-self.log[x.hurt].t<8:
            refs[x.hurt]='wound'
        return refs

    def can_help(self,z,x):
        return self.path(z,x.home)[0]<=4

    def ally(self,x,y,attack,excluded):
        if x.beast or x.odd=='lone' or self.log[attack].why=='duel':
            return 0,0
        # Помощников ищут среди друзей, родни и кредиторов. Сначала тех,
        # кого связывает личное обязательство. Нельзя помочь из заточения.
        candidates=[]
        helpers=[*x.friends,*self.kin(x),*x.debts]
        if getattr(self,'stage',0)>=34:
            # Обратиться можно к присутствующему должнику. Он оценивает
            # опасность наравне с остальными и может отказать.
            helpers.extend(i for i in self.targets(x.home) if self.debt34(i,x.id)
                           and self.together(self.p[i],x) and self.adult(self.p[i]))
        for i in dict.fromkeys(helpers):
            z=self.p[i]
            if (i in (x.id,y.id,excluded) or z.prisoner or not z.alive or i==x.id
                or self.t-z.born<60 or not self.can_help(z,x)):
                continue
            if hasattr(self,'allow_support') and not self.allow_support(z,x,y,attack):
                continue
            link=x.friends.get(i) or z.friends.get(x.id) or x.debts.get(i,(0,0))[1]
            if getattr(self,'stage',0)>=34:
                link=link or self.debt34(i,x.id)
            preference=20*bool(link)+z.traits[1]+self.strength(z)+self.r.randrange(14)
            candidates.append((preference,i,link))
        if not candidates or self.r.random()<.22:
            return 0,0
        _,i,link=max(candidates)
        z=self.p[i]
        refs=because((attack,'contest'),(link,'bond'))
        # Цена неверности растёт вместе с преданностью. Вражда с одним
        # из участников имеет смысл только когда она учтена в решении.
        bad=z.enemies.get(x.id)
        good=z.enemies.get(y.id)
        refs.update(because((bad,'hostile'),(good,'enemy')))
        loyalty=z.traits[1]+2*bool(link)+4*bool(good)-6*bool(bad)+5*(z.odd=='oath')
        if loyalty+self.r.randint(-3,3)<1 and not y.beast:
            n=self.record('turn',i,x.id,y.id,why='profit',refs=refs,side=y.id)
            x.friends.pop(i,None)
            z.friends.pop(x.id,None)
            x.enemies[i]=n
            self.aim(x,'avenge',i,x.id,n,40+5*x.traits[3])
            return -i,n
        if loyalty+self.r.randrange(6)<5:
            return 0,0
        n=self.record('aid',i,x.id,y.id,why='bond',refs=refs,side=x.id)
        z.learn(2,'aid',self.strength(z)<self.strength(y))
        return i,n

    def kill_or_save(self,x,y,n,why):
        """Бессмертие отменяет гибель независимо от профессии и роли."""
        if 'life' in y.goods:
            m=self.record('survive',y.id,x.id,why=why,refs=because((n,'blow'),(y.goods['life'],'held')),
                          saved=y.id,item='life')
            y.hurt=m
            return m
        m=self.record('kill',x.id,y.id,why=why,refs={n:'blow'},dead=y.id)
        self.die(y,m,x)
        return m

    def sides(self,left,right):
        def total(team):
            value=self.strength(team[0])
            for helper in team[1:]:
                value+=self.strength(helper)
            return value
        return total(left),total(right),{}

    def garrison(self,group):
        return group.treasury**.5

    def battle_skill(self,x):
        return int(x.skills[1]>x.skills[0])

    def fight(self,x,y,g,act,refs):
        i,j=x.id,y.id
        distance,roads=self.path(x,y.home)
        if distance>=99 or (distance>6 and x.odd=='home'):
            return
        for road in roads:
            if road:
                refs[road]='access'
        if x.service==j:
            refs.update(because((x.oath,'oath')))
        if act in ('claim','rule','revolt'):
            refs.update(because((self.g[x.clan].office,'title')))
        if act=='relic':
            refs.update(because((next(iter(y.goods.values())),'held')))
        a=self.record('attack',i,j,g.c,why=act,loc=y.home,refs=refs,route=distance,
                      goal=g.key,treason=x.service==j,item=next(iter(y.goods)) if act=='relic' else None)
        if x.service==j:
            x.service=x.oath=0
            y.enemies[i]=a
        self.begin(x,g,a)
        u,m=self.ally(x,y,a,0)
        v,n=self.ally(y,x,a,abs(u))
        links=because((a,'contest'),(m,'support'),(n,'support'))
        attackers,defenders=[x],[y]
        for person in (x,y):
            links.update(self.power_refs(person))
        for helper,side in ((u,1),(v,-1)):
            if helper:
                h=self.p[abs(helper)]
                links.update(self.power_refs(h))
                (attackers if helper*side>0 else defenders).append(h)
        escorts=[]
        if hasattr(self,'reinforce'):
            escorts=self.reinforce(attackers,defenders,a,links)
        left,right,details=self.sides(attackers,defenders)
        if act in ('rule','claim','revolt'):
            right+=self.garrison(self.g[x.clan])
        if act=='raid':
            right+=self.s[y.home].wall
        p=chance(left,right)
        roll=self.r.random()
        success=roll<p
        winner,loser=(x,y) if success else (y,x)
        w,l=winner.id,loser.id
        win=self.record('win',w,l,why=act,refs=links,loc=y.home,left=left,right=right,
                        probability=p,roll=roll,attacker=i,winner=w,**details)
        winner.learn(self.battle_skill(winner),act,hard=(p<.65 if success else p>.35))
        loser.learn(0,act,loss=True)
        loser.enemies[w]=win
        # У соратников риск ниже, чем у главных участников. Если человек
        # прикрывал отступление, его гибель тоже меняет положение всей семьи.
        for helper,side in ((u,1),(v,-1),*escorts):
            if helper and self.r.random()<(.025 if (helper*side>0)==success else .09):
                enemy = y if helper*side>0 else x
                self.kill_or_save(enemy,self.p[abs(helper)],win,'aid')
        if success:
            end=self.reward(x,y,g,act,win)
            if end:
                self.finish(x,g,end)
                return
        else:
            if (winner.beast or self.r.random()<.16+winner.traits[3]*.017) and winner.odd!='mercy':
                end=self.kill_or_save(winner,loser,win,act)
                if not x.alive and act!='rob':
                    self.finish(x,g,end,lost=True)
                else:
                    g.last=end
                return
            if winner.odd=='mercy' or self.r.random()<.35:
                end=self.record('spare',w,l,why=act,refs={win:'result'},spared=l)
                loser.friends[w]=winner.friends[l]=end
                loser.enemies.pop(w,None)
            elif not loser.prisoner and not winner.beast and self.r.random()<.55:
                end=self.record('capture',w,l,why=act,refs={win:'result'},prisoner=l)
                self.captive(winner,loser,end)
            else:
                end=self.record('wound',l,w,why=act,refs={win:'result'},injured=l)
                loser.hurt=end
            g.last=end
        if g.tries>=3:
            g.cancelled=True

    def battlefield(self,x,y,g):
        return self.s[self.log[g.start].loc]

    def reward(self,x,y,g,act,n):
        i,j=x.id,y.id
        refs={n:'result'}
        def event(k,**delta):
            return self.record(k,i,j,g.c,why=act,refs=refs,loc=y.home,**delta)
        if act in ('avenge','hunt'):
            m=self.kill_or_save(x,y,n,act)
            if y.alive:
                g.last=m
                return
            return m
        if act in ('save','escape'):
            z=self.p[g.c or i]
            refs[z.capture]='cell'
            m=event('release',free=z.id)
            self.release(z,m)
            if z.id!=x.id:
                x.friends[z.id]=z.friends[i]=m
            return m
        if act in ('rule','revolt','claim'):
            group=self.g[x.clan]
            m=self.seat(group,x,y,n,'victory')
            self.aim(y,'recover',i,0,m,75)
            return m
        if act=='relic':
            item=next(iter(y.goods))
            refs.update(because((y.goods[item],'held')))
            m=event('take',item=item)
            self.give(item,x,m)
            self.aim(y,'recover',i,0,m,55+y.traits[2]*3)
            return m
        if act=='recover':
            old=self.log[g.start]
            while old.kind=='legacy':
                old=self.log[old.delta['parent_goal']]
            if old.kind=='crown' and self.g[x.clan].ruler==j:
                return self.seat(self.g[x.clan],x,y,n,'victory')
            item=old.delta.get('item')
            if item and item in y.goods:
                m=event('take',item=item)
                self.give(item,x,m)
                return m
            if old.kind=='crown' or item or not y.money:
                return
            amount=min(y.money,old.delta.get('stolen',4))
            m=event('refund',coins=amount)
            x.receive(amount,m)
            y.spend(amount)
            return m
        if act=='betray':
            x.debts.pop(j)
            return event('default',forgiven=i)
        if act=='duel':
            x.skills[2]+=2
            return event('fame',fame=2)
        if act=='raid':
            fort=self.s[y.home]
            if fort.wall:
                fort.wall=0
                fort.breach=event('breach',opened=fort.id)
                return fort.breach
            if self.r.random()<.54:
                m=event('capture',prisoner=j)
                self.captive(x,y,m)
                return m
            origin=self.g[x.clan]
            land=self.battlefield(x,y,g)
            if land is None:
                return
            land.group=origin.id
            origin.treasury+=4
            return event('conquer',site=land.id,realm=origin.id)
        if act=='rob':
            amount=min(7,y.money)
            m=event('rob',stolen=amount)
            x.receive(amount,m)
            y.spend(amount)
            self.aim(y,'recover',i,0,m,56)
            g.last=m
            if x.money >= (self.price(x,'land') if g.key=='rich' else x.debts[g.b][0]):
                # Решение о расходе ещё не принято, но сумма теперь доступна.
                self.wakeup(x)
            return

    def targets(self,loc):
        return list(self.s[loc].people)

    def ravage(self,x):
        """Существа получают цели из состояния карты. Одно ищет деньги,
        второе — густонаселённое место. Для обоих действуют те же дороги."""
        x.wake=self.t+self.r.randint(4,10)
        if x.prisoner:
            return
        pool=[]
        for s in self.s.values():
            ids=self.targets(s.id)
            if not ids:
                continue
            cost,links=self.path(x,s.id)
            if cost<=3:
                rich=max(ids,key=lambda i:self.p[i].money)
                score=self.p[rich].money if x.beast=='hoard' else len(s.people)
                pool.append((score-2*cost+self.r.randrange(7),s.id,links))
        if not pool:
            return
        _,loc,links=max(pool)
        self.raid_site(x,loc,links)

    def raid_site(self,x,loc,links):
        ids=self.targets(loc)
        if not ids:
            return
        target=self.p[max(ids,key=lambda i:self.p[i].money) if x.beast=='hoard' else self.r.choice(ids)]
        amount=min(6,target.money)
        n=self.record('raid',x.id,target.id,loc=loc,why=x.beast,refs=because(*[(l,'access') for l in links]),
                      many=ids,stolen=amount)
        self.move(x,loc,n)
        target.spend(amount)
        x.receive(amount,n)
        if self.r.random()<.28:
            self.kill_or_save(x,target,n,'raid')
        elif not target.prisoner:
            m=self.record('capture',x.id,target.id,why='raid',refs={n:'result'},prisoner=target.id)
            self.captive(x,target,m)
        for i in self.r.sample(ids,min(len(ids),5)):
            self.aim(self.p[i],'hunt',x.id,0,n,50)
