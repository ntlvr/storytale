"""На кого зовут охотников, кто идёт в лес и кого в нём встречают."""
from collections import defaultdict
from random import Random

from engine.model import because, chance
from .bestiary import BRIDGES, HEROES, SPECIES


# Деятельность на открытом воздухе. Ремесло food объединяет мельника
# и пастуха, поэтому одного ключа ремесла здесь недостаточно.
OUTDOORS = {
    'травница':'herbs', 'травник':'herbs', 'лесник':'timber', 'лесничая':'timber',
    'пастух':'flock', 'пастушка':'flock', 'свинопас':'flock', 'конюх':'herd',
    'шахтёр':'ore', 'рудокопка':'ore', 'рыбак':'fish', 'рыбачка':'fish',
}
HABITATS = {
    'spider': {'herbs','timber','flock','ore'},
    'wood_spirit': {'herbs','timber','flock','herd'},
    'troll': {'bridge','fish'},
    'hoard': {'flock','herd'},
    'frost': {'flock','herd','ore'},
    'basilisk': {'ore','flock','herbs'},
}
HUNTERS = set(HEROES)


class Wild:
    def init_wild(self):
        self.inspiration = defaultdict(dict)
        self.ambushed = {}
        self.day_jobs = defaultdict(dict)
        self.veterans = {}
        self.wish_drawn = set()
        self.aspirations = None

    def ready_wild(self):
        self.woods = Random(f'wild/{self.seed}')

    def add(self,*args,**kw):
        x = super().add(*args,**kw)
        if not x.beast:
            # До первых решений это лишь склонность. На первом выборе
            # вновь оцениваются семья, обучение и пережитое.
            if self.aspirations is None:
                self.aspirations = Random(f'wish/{self.seed}')
            x.dream = self.pick_dream(x)
        return x

    def wild_training(self,x):
        n = getattr(self,'training21',{}).get(x.id,0)
        if x.school:
            lesson = self.log[x.school]
            if lesson.kind=='study' and lesson.delta.get('skill',0)<2:
                n = max(1,n)
        return n

    def qualified(self,x):
        """Есть проверяемая военная специальность или опыт. Храбрость не заменяет их."""
        if x.beast or not x.alive or self.t-x.born<60:
            return False
        trade = x.career.trade
        if trade=='magic' and 'magic' in self.scars.get(x.id,()):
            return False
        return (trade in HUNTERS and (x.career.rank>=20 or max(x.skills[:2])>=5)
                or x.hero.rank>=2 or x.id in self.veterans
                or self.wild_training(x)>=2 and max(x.skills[:2])>=4)

    def strength(self,x):
        power = super().strength(x)
        if x.beast and x.id in getattr(self,'dangers',{}):
            # Сохраняем уязвимости вида, раны, действие света и рост с возрастом.
            power *= 1.65 + .08*SPECIES[x.beast]['strength']
        return power

    def estimate_wild(self,x,y,team):
        """Множители после учёта брони. Без записей, бросков и оплаты."""
        if y.id not in self.dangers:
            return 1.,1.
        trained = self.wild_training(x)
        factor = 1. if self.qualified(x) else .43
        factor += .14*min(3,trained) + .10*x.hero.rank
        if x.career.trade in HUNTERS:
            factor += x.career.rank/400
        if team:
            # Сами удары помощников уже учтены в sides. Здесь только
            # возможность отвлечь зверя, пока товарищ наносит свой удар.
            factor = max(factor,.80) + .05*min(2,len(team))
        return factor,1.

    def sides(self,left,right):
        a,b,details = super().sides(left,right)
        if bool(left[0].beast)==bool(right[0].beast):
            return a,b,details
        side,monster = (right,left[0]) if left[0].beast else (left,right[0])
        if monster.id not in self.dangers:
            return a,b,details
        leader = side[0]
        scale,_ = self.estimate_wild(leader,monster,side[1:])
        details['wild'] = dict(species=monster.beast,level=self.dangers[monster.id].level,
             qualified=self.qualified(leader),team=[z.id for z in side[1:]],
             training=self.wild_training(leader),multiplier=scale)
        if left[0].beast:
            b *= scale
        else:
            a *= scale
        return a,b,details

    def commission_hunt(self,x,loc,n):
        d = self.dangers[x.id]
        group = self.g[self.s[loc].group]
        if not group.ruler or not self.p[group.ruler].alive or group.treasury<self.d.JOB_PAY*10:
            return
        candidates = [self.p[i] for i in self.targets(loc) if i!=group.ruler
                      and self.qualified(self.p[i]) and not self.ban(i,'attack')
                      and not any(g.key=='hunt' and g.b==x.id and not (g.end or g.cancelled)
                                  for g in self.p[i].goals)]
        if not candidates and (self.stage<27 or not self.personal[x.id]):
            return
        if not d.call:
            d.patron = group.id
            d.reward = self.d.JOB_PAY*(10+3*SPECIES[x.beast]['strength']**2+10*d.level)
            d.call = self.record('bounty',group.ruler,x.id,why=x.beast,loc=loc,
                                 refs={n:'peril'},reward=d.reward,realm=d.patron,patron=group.ruler)
        def score(z):
            return (self.strength(z) + 3*z.hero.rank + z.traits[0]/2
                    + 3*(z.career.trade=='hunting') + self.woods.randrange(5))
        hero = max(candidates,key=score,default=None)
        if self.stage>=27:
            hero,priority=self.personal_turn(hero,x,loc,n)
            if not hero:
                return
        links = because((d.call,'bounty'),(n,'peril'),(hero.hero.title,'training'),
                        (hero.career.last,'practice'),(self.veterans.get(hero.id),'experience'))
        if self.stage>=27 and priority!=n:
            links[priority]='claim'
        m = self.record('summons',hero.id,x.id,why=x.beast,loc=loc,refs=links,
                        trade=hero.career.trade,job=hero.job,rank=hero.career.rank,
                        skills=list(hero.skills),hero_rank=hero.hero.rank,
                        training=self.wild_training(hero),qualified=self.qualified(hero) if self.stage>=27 else True)
        self.aim(hero,'hunt',x.id,0,m,49+4*d.level+hero.traits[2])
        d.next_call = self.t+4

    record_kinds = {'wish','summons','attack','prize','win','hero_promotion','news',
                    'study','practice','need','capture','aid','hunger','legend_told'}

    def after_record(self,e):
        x = self.p.get(e.a)
        if e.kind in ('summons','attack','prize') and e.b in self.p and self.p[e.b].beast:
            danger = self.dangers.get(e.b)
            call = danger.call if danger else next((i for i,t in e.refs.items() if t=='bounty'),0)
            if call:
                e.refs.setdefault(call,'bounty')
                notice = self.log[call]
                e.delta.update(patron=notice.a,bounty=call,promised=notice.delta['reward'])
                # prize.reward остаётся фактически выплаченной суммой.
                e.delta.setdefault('reward',notice.delta['reward'])
        if e.kind=='hunger':
            for i in e.affected:
                self.inspiration[i]['rich'] = e.id
        if not x or x.beast:
            return
        if e.kind=='wish':
            self.note_dream(x,e)
        elif e.kind=='win':
            if e.why not in ('rob','betray') and self.p[e.b].beast:
                self.veterans[x.id] = e.id
            self.inspiration[x.id]['glory'] = e.id
        elif e.kind in ('hero_promotion','aid'):
            self.inspiration[x.id]['glory'] = e.id
        elif e.kind in ('study','practice'):
            self.inspiration[x.id]['learn'] = e.id
        elif e.kind=='legend_told' and e.delta.get('win') and e.why in ('kill','epic_win','sacrifice'):
            self.inspiration[e.b]['glory'] = e.id
        elif e.kind=='news' and e.delta.get('accepted'):
            self.inspiration[x.id]['serve'] = e.id
        elif e.kind=='need' and e.why=='ruin':
            self.inspiration[x.id]['rich'] = e.id
        elif e.kind=='capture':
            self.inspiration[e.b]['serve'] = e.id

    def dream_weights(self,x):
        brave,loyal,greedy,vengeful = x.traits
        trade = x.career.trade
        skill = max(x.skills[:2])
        values = x.values
        can_fight = trade in HUNTERS and skill>=4
        power = (not x.simple and self.g[x.clan].ruler not in (0,x.id))
        weights = {
            'family': 0 if x.spouse else 12+loyal+values['family']//4,
            'rich': 8+2*greedy+values['wealth']//6+18*(trade=='trade')+10*(x.odd=='gold'),
            'learn': 10+values['knowledge']//5+max(0,60-x.career.rank)//4+8*(trade in ('letters','medicine','magic')),
            'serve': (6+2*loyal+values['justice']//8+16*(trade=='guard')) if self.g[x.clan].ruler not in (0,x.id) else 0,
            'rule': (x.leadership//3+values['authority']//5+3*x.skills[3]+8*(x.odd=='rebel')) if power else 0,
            'relic': (4+values['adventure']//7+2*brave) if trade in ('scout','magic','hunting') else 0,
            'glory': (3*brave+3*skill+values['fame']//4+12*(x.odd=='fame')) if can_fight else 0,
        }
        for key in self.inspiration.get(x.id,{}):
            if weights[key] or key=='glory':
                weights[key] += 16
        return weights

    def pick_dream(self,x):
        weights = self.dream_weights(x)
        return self.aspirations.choices(tuple(weights),tuple(weights.values()))[0]

    def offer(self,x):
        if not x.prisoner and x.id not in self.wish_drawn:
            x.dream = self.pick_dream(x)
        return super().offer(x)

    def note_dream(self,x,e):
        if x.id not in self.wish_drawn:
            x.dream = e.why
        self.wish_drawn.add(x.id)
        proof = self.inspiration.get(x.id,{}).get(e.why,0)
        if proof:
            e.refs[proof] = 'inspiration'
        e.delta.update(job=x.job,trade=x.career.trade,rank=x.career.rank,
                       skills=list(x.skills),traits=list(x.traits),inspiration=proof,
                       unusual=e.why=='glory' and (x.career.trade not in HUNTERS or max(x.skills[:2])<4))


    def practice(self,x,place):
        before = x.career.shifts
        super().practice(x,place)
        if x.career.shifts==before or not x.alive or x.home!=place:
            return
        job = self.d.JOBS[x.job][int(x.female)]
        activity = OUTDOORS.get(job)
        if activity:
            self.day_jobs[place][x.id] = (activity,x.job,x.career.shifts,self.day)

    def beast_season(self):
        super().beast_season()
        # Годовые смены только что состоялись. Проверяем, что человек ещё
        # здесь и занят тем же делом. Работник в дороге или плену недоступен.
        jobs,self.day_jobs = self.day_jobs,defaultdict(dict)
        for i in list(self.dangers):
            beast = self.p[i]
            if beast.beast not in HABITATS or not self.can_ambush(beast):
                continue
            for j,(activity,job,shift,day) in jobs.get(beast.home,{}).items():
                x = self.p[j]
                if (day!=self.day or activity not in HABITATS[beast.beast] or x.job!=job or x.home!=beast.home
                        or not x.alive or x.prisoner or not self.present(j)
                        or x.career.shifts!=shift or self.woods.random()>.26):
                    continue
                work = self.record('fieldwork',j,why=activity,loc=x.home,job=job,trade=x.career.trade,
                                   shifts=shift,refs=because((x.career.last,'practice')))
                self.ambush(beast,x,activity,work)
                break

    def can_ambush(self,beast):
        return (beast.alive and not beast.prisoner and self.present(beast.id)
                and self.t>=self.ambushed.get(beast.id,0)
                and not (self.lit(beast.home) and 'fears_light' in SPECIES[beast.beast]['props'])
                and (beast.beast!='frost' or beast.home in self.ice))

    def step(self,trip):
        # В момент реального перехода, а не при оценке маршрута. Гибель
        # путника прерывает поездку обычным механизмом stop_travel.
        if self.trips.get(trip.actor) is not trip:
            return
        x = self.p[trip.actor]
        i = self.lairs.get(x.home)
        if (i and x.home in BRIDGES and not x.beast and self.p[i].beast=='troll'
                and trip.mode not in ('flight','march') and not x.service
                and trip.action not in ('hunt','avenge','save','escape')
                and self.can_ambush(self.p[i]) and self.woods.random()<.045):
            self.ambush(self.p[i],x,'bridge',trip.last)
            if not x.alive:
                return
        return super().step(trip)

    def ambush(self,beast,x,activity,source):
        """Самостоятельное нападение не создаёт человеческой цели задним числом."""
        i,j = beast.id,x.id
        self.ambushed[i] = self.t+3
        peril = self.danger(beast,'ambush',j,source=source,activity=activity)
        attack = self.record('attack',i,j,why='ambush',loc=x.home,
                             refs={peril:'peril',source:'activity'},route=0,goal='ambush',
                             treason=False,item=None,activity=activity,job=x.job,trade=x.career.trade,
                             species=beast.beast,place=x.home)
        links = {attack:'contest'}
        links.update(self.power_refs(beast))
        links.update(self.power_refs(x))
        attackers,defenders = [beast],[x]
        self.reinforce(attackers,defenders,attack,links)
        a,b,details = self.sides(attackers,defenders)
        p,roll = chance(a,b),self.woods.random()
        winner,loser = (beast,x) if roll<p else (x,beast)
        win = self.record('win',winner.id,loser.id,why='ambush',refs=links,loc=x.home,
                          left=a,right=b,probability=p,roll=roll,attacker=i,winner=winner.id,**details)
        loser.enemies[winner.id] = win
        if winner is x:
            x.learn(self.battle_skill(x),'ambush',hard=p>.35)
            return self.kill_or_save(x,beast,win,'ambush')
        x.learn(0,'ambush',loss=True)
        if self.woods.random()<.32 or x.hurt and self.t-self.log[x.hurt].t<4:
            return self.kill_or_save(beast,x,win,'ambush')
        x.hurt = self.record('wound',j,i,why='ambush',refs={win:'result'},injured=j)
        return x.hurt

