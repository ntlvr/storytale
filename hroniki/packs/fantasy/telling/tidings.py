"""Почта и молва. Память жителя указывает на услышанную версию. Номер
исходного события нужен журналу для проверки и порядка датировок.
"""
from dataclasses import dataclass
from random import Random
from types import SimpleNamespace
from ..base.travel import YEAR, SEASON
from engine.model import because

# Устойчивые идентификаторы FantasyPack и FantasyV-Lab. Внешние каталоги
# для запуска не нужны. Правила движения и доверия принадлежат Хроникам.
COURIER='hero.road.courier'
LETTER='paper.letter.family_letter'
MIRROR='relic.mirror.witness'
HERALD='ch_herald'
ECHO='cr_echo'
ECHO_SITE=18  # Пещеры
LIFETIME=180


@dataclass
class Message:
    fact: int
    channel: str
    node: int
    recipient: int
    clan: int
    claim: int
    speaker: int
    last: int=0
    address: int=-1
    task: object=None
    suspect: tuple=()


class Tidings:
    def init_post(self,seed):
        self.post=Random(531277+seed)
        self.boards={}
        self.truces={}
        self.corrections={}
        self.postboxes={}

    def can_write(self,x,loc):
        # Пленный может передать записку, если сохранил такую возможность.
        return (x and x.alive and not x.beast and x.id not in self.stone
                and self.present(x.id) and x.home==loc and not self.transformed(x)
                and self.t-x.born>=36 and not self.ban(x.id,'letter'))

    def send(self,msg,delay=0,reason='notice'):
        if (msg.channel=='letter'
                and not self.can_write(self.p.get(msg.speaker),msg.node)):
            self.record('undelivered_news',0,msg.recipient,why='no_writer',loc=msg.node,
                        refs={msg.fact:'report'},fact=msg.fact,writer=msg.speaker)
            return msg
        messenger=msg.channel!='rumor'
        msg.last=self.record('send',msg.speaker,msg.recipient,why=reason,loc=msg.node,
            refs={msg.fact:'report'},fact=msg.fact,channel=msg.channel,claim=msg.claim,
            receiver=msg.recipient,clan=msg.clan,address=msg.address,delay=delay,
            carrier=COURIER if messenger else 'word',letter=LETTER if msg.channel=='letter' else '')
        if delay:
            self.schedule(delay,self.post_step,msg)
        else:
            self.post_step(msg)
        return msg

    def post_step(self,m,next_node=None):
        source=self.log[m.fact]
        if next_node is not None:
            before=m.node
            m.node=next_node
            m.last=self.record('post_leg',m.speaker,m.recipient,why=m.channel,loc=m.node,
                refs={m.last:'chain'},fact=m.fact,origin=before,claim=m.claim)
        recipient=self.p.get(m.recipient)
        if self.day-source.day>=LIFETIME or (recipient and not recipient.alive):
            self.record('undelivered_news',m.speaker,m.recipient,why='dead' if recipient and
                        not recipient.alive else 'expired',loc=m.node,refs={m.last:'chain'},fact=m.fact)
            return
        dest=recipient.home if recipient else m.address
        if recipient and recipient.id in self.trips:
            # Если гонец догнал путника, они встретятся на следующей станции.
            trip=self.trips[recipient.id]
            if m.node in trip.route[:2]:
                dest=trip.route[1]
                if m.node==dest:
                    self.postboxes.setdefault(recipient.id,[]).append(m)
                    return
        if m.node==dest:
            if recipient:
                self.hear(recipient,m)
            else:
                self.proclaim(m)
            return
        person=recipient or SimpleNamespace(clan=m.clan,beast=False)
        mode='foot' if m.channel=='rumor' else 'horse'
        _,route=self.itinerary(person,m.node,dest,mode)
        if not route:
            self.schedule(15,self.post_step,m)
            return
        if m.channel=='rumor' and next_node is not None:
            self.relay(m)
        days=self.days(m.node,route[1],mode,self.day)+self.crossing(m.node,route[1],mode)
        self.schedule(days,self.post_step,m,route[1])

    def pickup(self,x):
        for m in self.postboxes.pop(x.id,[]):
            if x.alive and self.day-self.log[m.fact].day<LIFETIME:
                self.hear(x,m)
            else:
                self.post_step(m)

    def stop_travel(self,x,n):
        super().stop_travel(x,n)
        self.pickup(x)

    def relay(self,m):
        """В каждом месте есть конкретный рассказчик. Нимфа передаёт
        слова буквально, эхо сохраняет происхождение исходной версии."""
        available=[i for i in self.targets(m.node) if i!=m.recipient and self.t-self.p[i].born>=48]
        if m.node==ECHO_SITE:
            why='echo'
            m.speaker=0
        elif available:
            narrator=self.post.choice(available)
            if getattr(self.p[narrator],'taboo','')=='truth':
                # Не выдаёт пересказ за увиденное своими глазами.
                return
            m.speaker=narrator
            why='repeat'
            if m.suspect and self.post.random()<.065:
                guesses=[i for i in m.suspect if i not in (m.claim,m.recipient,m.speaker)]
                if guesses:
                    m.claim=self.post.choice(guesses)
                    why='mistake'
        else:
            return
        m.last=self.record('relay',m.speaker,m.recipient,why=why,loc=m.node,
                           refs={m.last:'chain'},fact=m.fact,claim=m.claim,
                           entity=ECHO if why=='echo' else 'resident')

    def direct(self,z,event,who):
        self.hear(z,Message(event,'witness',z.home,z.id,z.clan,who,z.id,event))

    def murder_news(self,y,killer,n):
        loc=self.log[n].loc
        witnesses=[i for i in self.targets(loc) if i!=killer.id and self.t-self.p[i].born>=48]
        for i in self.kin(y):
            z=self.p[i]
            if i==killer.id or self.t-z.born<36:
                continue
            if self.present(i) and z.home==loc:
                self.direct(z,n,killer.id)
                continue
            nearby=[j for j in witnesses if j!=i]
            if not nearby:
                # Без очевидцев нет и вести с именем настоящего убийцы.
                continue
            claim=killer.id
            speaker=self.post.choice(nearby) if nearby else killer.id
            others=[j for j in nearby if j!=speaker]
            reason='notice'
            # Убийца пытается свалить вину на свидетеля, в первую очередь
            # на своего врага. Видевшие убийство могут перепутать лица.
            if nearby and not killer.beast and self.post.random()<.18:
                speaker=killer.id
                claim=self.post.choice([j for j in nearby if j in killer.enemies] or nearby)
                reason='slander'
            elif others and self.post.random()<.12:
                claim=self.post.choice(others)
                reason='mistake'
            self.send(Message(n,'rumor',loc,i,z.clan,claim,speaker,
                              suspect=tuple(nearby+[killer.id])),reason=reason)
            # Письмо — независимое показание, а не автоматическая поправка
            # к ложной версии. Решение писать не зависит от содержания слуха.
            writers=[j for j in nearby if j!=speaker]
            if writers:
                writer=max(writers,key=lambda j:(j in z.friends or j in y.friends,self.p[j].traits[1]))
                if self.post.random()<.25+.045*self.p[writer].traits[1]:
                    self.send(Message(n,'letter',loc,i,z.clan,killer.id,writer),self.post.randint(8,80))

    def notify_capture(self,x,y,n):
        self.family_notice(y,n,x.id)

    def release(self,y,n):
        super().release(y,n)
        if y.id in self.stone:
            return  # Сначала Bestiary.release вернёт человека к жизни.
        self.family_notice(y,n,0)

    def family_notice(self,y,n,captor):
        loc=y.home
        family=self.kin(y)
        writer=y.id
        modern=True
        if modern and not self.can_write(y,loc):
            # Нет письма от статуи. Сообщить может близкий или спутник,
            # который узнал пострадавшего и сам видел происшествие.
            people=dict.fromkeys([*family,*y.friends,*self.teams.get(y.id,()),
                                  self.captain.get(y.id)])
            writer=next((j for j in people if j and j not in (y.id,captor)
                         and self.adult(self.p[j]) and self.can_write(self.p[j],loc)
                         and self.saw_deed(self.p[j],self.log[n],y.id)),0)
        for i in family:
            z=self.p[i]
            if i==captor or self.t-z.born<36:
                continue
            if self.present(i) and z.home==loc:
                if not modern or self.saw_deed(z,self.log[n],y.id):
                    self.direct(z,n,captor)
            elif writer:
                self.send(Message(n,'letter',loc,i,z.clan,captor,writer),self.post.randint(1,6),
                          reason='witness' if writer!=y.id else 'notice')
            else:
                self.record('undelivered_news',0,i,why='no_witness',loc=loc,
                            refs={n:'report'},fact=n)

    def notify_legacy(self,child,y,a,n):
        # Унаследованное дело приходит с бумагами умершего.
        self.send(Message(n,'legacy',self.log[n].loc,child.id,child.clan,a.b,y.id,task=a),1)

    def hear(self,x,m):
        fact=self.log[m.fact]
        if fact.kind=='fall_notice':
            case=next(iter(fact.refs))
            n=self.record('bereaved',x.id,fact.b,why=m.channel,
                          refs={case:'loss',m.last:'chain'},speaker=m.speaker)
            self.loss_notice(x.id,case,n)
            return
        if m.task:
            task=m.task
            if not self.p[task.b].alive or task.cancelled or task.end:
                return
            if task.key=='save' and not self.knows_capture(x,self.p[task.c]):
                return
            prior=x.reports.get(('murder',task.c))
            if task.key=='avenge' and prior and self.log[prior].b!=task.b:
                return
            delivered=self.record('legacy',x.id,fact.delta['dead'],task.b,why=task.key,
                refs=because((m.fact,'dead'),(task.first,'task'),(m.last,'chain')),
                subject=task.c,parent_goal=task.start)
            self.aim(x,task.key,task.b,task.c,delivered,45+x.traits[1]*4)
            return
        murder=fact.kind=='kill'
        person=fact.b if murder else fact.delta.get('free') or fact.b
        topic=('murder' if murder else 'cell',person)
        old=x.reports.get(topic)
        previous=self.log[old] if old else None
        refs={m.fact:'report'}
        if m.last!=m.fact:
            refs[m.last]='chain'
        if old:
            refs[old]='previous'
        level={'witness':100,'letter':90,'rumor':55}[m.channel]
        claim=m.claim
        checked=murder and m.channel=='rumor' and self.means(x,'lie')
        if checked:
            level=100
            claim=fact.a
            refs.update(because((self.means(x,'lie'),'check')))
        if m.channel=='rumor' and not checked:
            level+=10*(m.speaker in x.friends)-35*(m.speaker in x.enemies)
            if (loss:=self.scars.get(x.id,{}).get('gullible')):
                refs[loss]='price'
                level=95
        rank=(m.fact,level)
        outdated=previous and rank<=(previous.delta['fact'],previous.delta['confidence'])
        accepted=not outdated and level>=40
        kind=('news' if murder else 'letter') if accepted else 'doubt'
        changed=bool(accepted and previous and previous.b!=claim)
        n=self.record(kind,x.id,claim,person,why=m.channel,refs=refs,
            fact=m.fact,true=fact.a if murder else m.claim,belief=claim,original=m.claim,
            speaker=m.speaker,confidence=level,accepted=accepted,changed=changed,
            age=self.day-fact.day,mirror=MIRROR if checked else '',place=fact.loc)
        if not accepted:
            return
        x.reports[topic]=n
        if murder:
            self.believe_murder(x,person,claim,n,previous)
        else:
            for g in x.goals:
                if g.key=='save' and g.c==person and not g.end and not g.cancelled and g.start!=m.fact:
                    g.cancelled=True
            if claim:
                self.aim(x,'save',claim,person,m.fact,66)
            self.wakeup(x)

    def believe_murder(self,x,victim,claim,n,previous):
        x.known[victim]=(claim,n)
        if previous and previous.b==claim:
            return
        if previous:
            wrong=previous.b
            if x.enemies.get(wrong)==previous.id:
                x.enemies.pop(wrong)
            for g in x.goals:
                if g.key=='avenge' and g.b==wrong and g.c==victim and not g.end:
                    g.cancelled=True
            self.corrections[previous.id]=n
        else:
            x.learn(2,'loss',loss=True)
        x.enemies.setdefault(claim,n)
        if not self.weighing_loss(x,n) and x.traits[3]+x.traits[0]+3*(x.odd=='feud')>=13 and x.odd!='mercy':
            self.aim(x,'avenge',claim,victim,n,37+5*x.traits[3])

    def knows_capture(self,x,y):
        old=x.reports.get(('cell',y.id))
        return bool(old and y.prisoner and self.log[old].delta['fact']==y.capture)

    def valid(self,x,g):
        if g.key=='save' and not (g.end or g.cancelled):
            current=x.reports.get(('cell',g.c))
            if current and self.log[current].b==g.b:
                return not x.prisoner
        return super().valid(x,g)

    def informed_destination(self,x,y,g):
        if g.key=='avenge' and self.log[g.start].kind=='news':
            return self.log[g.start].delta['place']
        if g.key=='save':
            known=x.reports.get(('cell',g.c))
            if known:
                return self.log[known].delta['place']
        return y.home

    def obstacle(self,x,y,g,act,b):
        if g.key=='save':
            victim=self.p[g.c]
            if not victim.alive or victim.prisoner!=g.b or (g.start!=victim.capture and
                    self.log[g.start].kind=='capture'):
                g.cancelled=True
                return 'freed' if victim.alive and not victim.prisoner else 'changed'
        result=super().obstacle(x,y,g,act,b)
        if result=='gone' and g.key=='avenge' and self.log[g.start].kind=='news':
            # След на месте происшествия оборвался.
            g.cancelled=True
        return result

    def undertake(self,x,y,g,act,b,refs):
        if g.key=='save':
            refs.update(because((x.reports.get(('cell',g.c)),'heard')))
        if g.key in ('raid','serve') and x.bulletin:
            refs[x.bulletin]='heard'
        return super().undertake(x,y,g,act,b,refs)

    def announce(self,group,other,n):
        event=self.log[n]
        war=n if event.kind=='war' else next(j for j,r in event.refs.items() if r=='war')
        if event.kind=='peace':
            if war in self.truces:
                return
            self.truces[war]=n
        for realm in (group,other):
            if not realm.ruler:
                continue
            # Оригинал приказа известен двору. Копии везут в поселения
            # и к местам, где стоят служащие этого двора.
            node=realm.seat
            sites={s.id for s in self.s.values() if s.group==realm.id}
            sites.update(x.home for x in self.p.values() if x.alive and not x.beast
                         and x.clan==realm.id and x.service)
            if event.kind=='peace':
                # Об отзыве узнают и зарубежные посты. Вчерашние приказы
                # снимаются также там, где войска уже покинули гарнизон.
                sites.update(self.s)
            sites.add(node)
            for dest in sorted(sites):
                m=Message(n,'decree',node,0,realm.id,war,realm.ruler,address=dest)
                if dest==node:
                    m.last=n
                    self.proclaim(m)
                else:
                    self.send(m)

    def proclaim(self,m):
        key=(m.clan,m.node)
        old=self.boards.get(key)
        fact=self.log[m.fact]
        if old and self.log[old].delta['fact']>=m.fact:
            self.record('undelivered_news',m.speaker,why='obsolete',loc=m.node,
                        refs={m.last:'chain',old:'newer'},fact=m.fact)
            return
        refs={m.fact:'report'}
        if m.last!=m.fact:
            refs[m.last]='chain'
        n=self.record('proclaim',m.speaker,why=fact.kind,loc=m.node,refs=refs,
                      fact=m.fact,war=m.claim,clan=m.clan,herald=HERALD,age=self.day-fact.day)
        self.boards[key]=n
        for i in list(self.s[m.node].people):
            x=self.p[i]
            if x.clan==m.clan and self.present(i):
                self.read_board(x)
        if m.node==self.g[m.clan].seat:
            self.learn_order(self.p[m.speaker],n)

    def read_board(self,x):
        if x.beast or not x.alive or x.prisoner or self.t-x.born<52:
            return
        n=self.boards.get((x.clan,x.home))
        if n:
            self.learn_order(x,n)

    def learn_order(self,x,n):
        d=self.log[n].delta
        if x.clan!=d['clan'] or (x.bulletin and self.log[x.bulletin].delta['fact']>=d['fact']):
            return
        x.bulletin=n
        for g in x.goals:
            if (g.key=='raid' and not g.end and not g.cancelled and g.start!=self.known_war(x)):
                g.cancelled=True
        if self.log[n].why=='war' and (x.service or self.post.random()<.13):
            self.wakeup(x)

    def known_war(self,x):
        order=self.log[x.bulletin] if x.bulletin else None
        if not order or order.why!='war':
            return 0
        war=self.log[order.delta['war']]
        # Приказ действует до первого сбора двора после назначенного срока
        # войны плюс один сезон на возвращение. Фактический мир может опередить гонца.
        term=war.delta['term']*SEASON
        deadline=war.day+((term+YEAR-1)//YEAR)*YEAR+SEASON
        return war.id if self.day<deadline else 0

    def war_target(self,x,war):
        # Приказ указывает конкретного противника, даже когда при дворе уже смена.
        event=self.log[war]
        return event.b if x.clan==event.delta['realm'] else event.a

    def decide(self,x):
        self.read_board(x)
        super().decide(x)
