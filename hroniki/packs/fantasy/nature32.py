"""Мир 32. Нрав задаёт предпочтения, строение тела и умения — возможности.

Шкала совпадает со шкалой человеческих черт, от нуля до девяти. Первые
значения — предложения для опыта. Индивидуальное различие в один-два
пункта берём из уже имеющихся черт. Отдельного жребия на доброту нет.
"""
from dataclasses import dataclass
from engine.model import because, chance
from engine.runtime import YEAR, SEASON


@dataclass(frozen=True)
class Nature:
    pride: int
    territory: int
    hunger: int
    greed: int
    cruelty: int
    possess: int
    empathy: int
    methods: frozenset


# Гордыня, территориальность, хищность, жадность, жестокость,
# собственничество, понимание людей. Ноль в хищности оставляем нулём.
KINDS={
    'hoard':       (9,7,7,9,7,8,4,'speech coin force fire flight claw'),
    'frost':       (8,8,3,3,7,6,2,'speech ice force'),
    'troll':       (4,9,6,8,6,6,4,'speech coin force'),
    'wood_spirit': (5,9,1,2,5,7,3,'speech path magic'),
    'spider':      (1,8,9,0,7,9,0,'web venom'),
    'basilisk':    (6,7,7,0,7,8,1,'stone venom'),
    'ghoul':       (1,3,9,0,9,6,1,'claw'),
    'skeleton':    (3,3,0,0,6,8,5,'force'),
    'firebird':    (8,4,0,6,2,4,3,'flight fire'),
    'herd':        (8,5,0,0,2,4,4,'life dispel'),
    'guardian':    (7,5,0,3,3,5,6,'flight magic speech dispel'),
    'dryad':       (4,9,0,0,2,7,4,'speech growth'),
    'spirit':      (8,2,0,8,5,2,7,'speech magic coin'),
    'ember':       (6,4,0,0,3,4,3,'life fire flight'),
    'ogre':        (2,5,5,2,4,6,3,'speech force'),
    'devil':       (9,1,0,9,9,8,9,'speech magic coin'),
    'wolf':        (2,6,8,0,5,7,2,'claw force'),
}


class Natures:
    def __init__(self,*args,**kwargs):
        self.attempts32={}
        self.breath32={}
        super().__init__(*args,**kwargs)

    def nature32(self,x):
        # Перечитываем текущий облик и черты. У оборотня они могут
        # измениться. Склонность к щедрости уменьшает любовь к золоту.
        *base,abilities=KINDS[x.beast]
        courage,loyalty,greed,anger=x.traits
        values=(courage,loyalty,anger,greed,anger,loyalty,getattr(x,'intellect',loyalty))
        traits=[min(9,max(0,b+(v-4)//3)) if b else 0 for b,v in zip(base,values)]
        if x.hero.quirk=='lavish':
            traits[3]=max(0,traits[3]-3)
        return Nature(*traits,frozenset(abilities.split()))

    def pressure32(self,x,z):
        # Оценка видимого превосходства до ответа. Союзники ещё не
        # вступили в бой. Стена защищает хозяина у крепости, не в пути.
        a=self.strength(x)
        b=self.strength(z)+(self.s[z.home].wall if self.present(z.id) else 0)
        return round(100*a/max(1,a+b))

    def strike(self,x,target,spare=False):
        hit=super().strike(x,target,spare)
        method=self.breath32.get(x.id)
        if not spare and method and method in ('fire','ice','magic'):
            # Огонь и холод встречает обычная защита от магии. Не
            # увеличиваем силу существа и не отменяем защитных чар.
            from .gear import protection
            resist,block=protection(target,'magic') if target.hero.quirk!='bare' else (0,0)
            hit.update(damage='magic',method=method,resist=resist,block=block,
                       net=max(.25,hit['attack']*(1-resist)-block))
        return hit

    def assault32(self,x,z,n,method='force',road=False,band=()):
        """Ответ на сопротивление. Та же схватка, помощники, броня, риск
        ранения и спасение от смерти, что при нападении на дороге.
        road — встреча в пути (together там всегда ложно), band — кто встал
        рядом с z сам (threats32.allies32)."""
        if (not (road or self.together(x,z)) or self.peace(x) or method not in self.nature32(x).methods
                or x.id==z.id or x.id in self.stone or not n):
            return 0
        attack=self.record('attack',x.id,z.id,why='enforce',refs={n:'motive'},
            route=0,goal='enforce',treason=False,item=None,species=x.beast,method=method)
        left,right=[x],[z,*band]
        links={attack:'contest',**self.power_refs(x),**self.power_refs(z)}
        for h in band:
            links[self.record('aid',h.id,z.id,x.id,why='band',refs={attack:'contest'},side=z.id)]='support'
        self.reinforce(left,right,attack,links)
        self.breath32[x.id]=method
        try:
            a,b,details=self.sides(left,right)
        finally:
            self.breath32.pop(x.id)
        p,roll=chance(a,b),self.woods.random()
        winner,loser=(x,z) if roll<p else (z,x)
        win=self.record('win',winner.id,loser.id,why='enforce',refs=links,
            left=a,right=b,probability=p,roll=roll,attacker=x.id,winner=winner.id,
            method=method,**details)
        loser.enemies[winner.id]=win
        if not z.beast:
            z.learn(self.battle_skill(z),'ambush',loss=winner is x)
        if (winner is z or self.woods.random()<.32 or
                loser.hurt and self.t-self.log[loser.hurt].t<4):
            self.kill_or_save(winner,loser,win,'enforce')
        else:
            loser.hurt=self.record('wound',loser.id,winner.id,why='enforce',
                                  refs={win:'result'},injured=loser.id,method=method)
        return win

    def guard_motive32(self,x,victim,foe,h):
        # Знакомое место само по себе не превращает зверя в стража.
        # Дружба с жертвой не заставляет вступаться за её обидчика.
        nature=self.nature32(x)
        if not nature.methods.intersection(('force','claw','fire','stone','web','ice')):
            return False
        if (x.beast=='frost' and self.t%4!=3 or self.peace(x) and not foe.beast
                or x.id in self.stone or not self.present(foe.id) or foe.home!=x.home):
            return False
        return (nature.possess+x.traits[0]+min(h.people[victim.id],4)
                +self.pressure32(x,foe)//15>=14)

    def rescue32(self,x,y,memory):
        """Сравниваем только доступные действия. Пленник рядом с тем,
        кто его держит. Связь с любимцем даёт мотив, но не право
        распоряжаться ни пленником, ни решением его хозяина."""
        if (not y.alive or not y.prisoner or y.prisoner==x.id or not y.capture
            or x.home!=y.home or not self.present(y.id) or not self.local(x,x.home)
            or not self.service_ready(x.id) or self.transformed(y)):
            return False
        z=self.p[y.prisoner]
        if (not (road or self.together(x,z)) or self.transformed(z) or not z.beast and not self.adult(z)):
            return False
        if not memory or self.habits30[x.id].personal.get(y.id)!=memory:
            return False
        capture=y.capture
        key=x.id,capture
        last=self.attempts32.get(key,0)
        if last and self.day-self.log[last].day<YEAR:
            return False
        nature=self.nature32(x)
        skills=nature.methods
        # Риск для пленника при грубой силе выше, если он уже ранен.
        # Перед лицом слабого тюремщика угрозе обычно хватает одного вида.
        power=self.pressure32(x,z)
        danger=100-power+15*bool(y.hurt)
        bond=min(10,self.habits30[x.id].people[y.id]+x.traits[1])
        can_talk=('speech' in skills and not z.beast and not self.ban(z.id,'hear')
                  and 'voice' not in self.scars.get(x.id,{}))
        quiet=self.peace(x)
        fee=self.price(x,'ransom',z) if can_talk else 0
        options={'withdraw':33-2*bond}
        relative=None
        if y.id in self.stone and 'dispel' in skills:
            # Те же чары, что при встрече со статуей в healing_visit.
            # Живого узника они не освобождают.
            options['dispel']=70+nature.empathy+bond
        if can_talk:
            relative=next((self.p[i] for i in self.kin(z) if self.p[i].prisoner==x.id
                and self.p[i].home==x.home and self.present(i) and self.p[i].capture),None)
            if relative and (x.beast in ('devil','guardian','lich')):
                options['exchange']=64+nature.empathy+z.traits[1]
            if 'coin' in skills and fee>0 and x.money>=fee and (x.beast in ('devil','guardian','lich')):
                # Цена в долях кошелька, цена гордости и опасность
                # для друга. Золото не тратится при одном расчёте.
                options['ransom']=danger+3*nature.empathy-2*nature.pride-3*nature.greed-25*fee//x.money
            if 'fire' in skills and x.home in self.ice:
                options['thaw']=58+nature.empathy
        methods=skills.intersection(('fire','force','stone','web','path','claw','ice','magic'))
        if not quiet and methods:
            if can_talk:
                options['demand']=power+2*nature.pride+nature.possess-15*bool(last)
            # Окаменение, паутина и ложный путь обезвреживают стража.
            # Удар, напротив, может закончиться гибелью самого зверя.
            for action in sorted(methods):
                if action=='web' and self.lit(x.home) or action=='ice' and self.t%4!=3:
                    continue
                if action=='stone' and z.beast:
                    continue
                if action in ('stone','web','path'):
                    bonus=nature.territory
                elif action in ('fire','ice','magic'):
                    bonus=nature.pride
                elif action=='claw':
                    bonus=nature.hunger
                else:
                    bonus=x.traits[0]
                options[action]=power//2+2*nature.cruelty+bonus+bond-danger//3
        action=max(options,key=options.get)
        n=self.record('rescue_choice',x.id,z.id,y.id,why=action,
            refs=because((memory,'memory'),(capture,'cell'),(quiet,'peace'),(last,'earlier'),
                         (self.interest32(x,y),'claim')),
            power=power,danger=danger,price=fee,cash=x.money,scores=options,
            species=x.beast,pride=nature.pride,greed=nature.greed)
        self.attempts32[key]=n
        if action=='withdraw':
            return True
        if action=='dispel':
            m=self.record('dispel',x.id,y.id,why=x.beast,refs={capture:'cell',n:'attempt'},free=y.id)
            self.release(y,m)
            self.leases[x.id]=self.day+SEASON
            return True
        if action in ('ransom','thaw','exchange'):
            # Цену предлагает сам спаситель. Пленитель вправе не принять
            # деньги за личного врага, даже если у него пустой кошелёк.
            value={'thaw':50+z.values['justice']//4,'exchange':50+z.values['family']//3,
                   'ransom':25+3*z.traits[2]+min(30,30*fee//max(1,z.money))}[action]
            resistance=30+4*z.traits[3]+25*(y.id in z.enemies)
            reply=self.record('captor_terms',z.id,x.id,y.id,why=action,refs={n:'offer'},
                accepted=value>=resistance,value=value,resistance=resistance)
            if value<resistance:
                return True
            if action=='exchange':
                m=self.record('exchange_free',x.id,relative.id,z.id,why=action,
                    refs={reply:'consent',relative.capture:'cell'},free=relative.id)
                self.release(relative,m)
            elif action=='thaw':
                self.thaw(x.home,reply)
            return self.free32(x,y,z,reply,action,fee if action=='ransom' else 0)
        if action=='demand':
            reply=self.reply32(x,z,n,power,ward=y.id)
            if self.log[reply].why=='pay':
                return self.free32(x,y,z,reply,action)
            # Отказ меняет выбор. Нельзя требовать повторно в той же
            # встрече или покупать пленника без его хозяина.
            action=max((k for k in options if k in methods or k=='withdraw'),key=options.get)
            n=self.record('rescue_answer',x.id,z.id,y.id,why=action,refs={reply:'refusal',n:'plan'})
            if action=='withdraw':
                return True
        if action=='stone':
            if self.thing_for(z,'reflect'):
                self.reflect(z,x,n)
                return True
            protection=self.means(z,'death') or self.means(z,'curse')
            if protection:
                self.record('rescue_blocked',z.id,x.id,y.id,why=action,
                    refs={n:'attempt',protection:'item'})
                return True
            self.petrify(x,z,n)
            return self.free32(x,y,z,z.capture,action)
        if action in ('web','path'):
            if trick:=self.means(z,'guile'):
                self.record('rescue_blocked',z.id,x.id,y.id,why=action,
                    refs=because((n,'attempt'),(trick,'item')))
                return True
            z.blocked=max(z.blocked,self.t+1)
            m=self.record('captor_bound',x.id,z.id,y.id,why=action,refs={n:'attempt'},until=z.blocked)
            self.wronged[z.id][x.id]=m
            return self.free32(x,y,z,m,action)
        win=self.assault32(x,z,n,method=action)
        # При гибели тюремщика движок уже освободил всех его пленников.
        if win and self.log[win].a==x.id and y.prisoner==z.id:
            return self.free32(x,y,z,win,action)
        return True

    def free32(self,x,y,z,proof,method,price=0):
        if not y.alive or y.prisoner!=z.id or not x.alive or not z.alive:
            return False
        n=self.record('beast_ransom' if price else 'beast_free',x.id,y.id,z.id,
            why=method,free=y.id,paid=price,refs={proof:'result',y.capture:'need'})
        if price:
            self._move_cash(x,z,n,price)
        self.release(y,n)
        return True

    def can_ambush(self,beast):
        # Занятое или оставшееся отдыхать существо не получает вторую
        # вылазку в тот же сезон через обработчик работников у дороги.
        return self.service_ready(beast.id) and super().can_ambush(beast)

    def ambush(self,beast,x,activity,source):
        h=self.habits30.get(beast.id)
        if h and self.choose_favourite(beast,h)==x.id:
            nature=self.nature32(beast)
            if nature.possess+h.people[x.id]>=nature.hunger:
                self.record('beast_spare',beast.id,x.id,why='recognition',
                            refs={source:'activity',h.personal[x.id]:'memory'})
                return
        return super().ambush(beast,x,activity,source)

    def follow31(self,x,y,memory):
        # Любовь к месту соперничает с привязанностью к человеку.
        # На знакомой земле обитатель логова реже бросает гнездо.
        trail=self.trails31.get(x.id)
        if not trail:
            return
        n=self.nature32(x)
        if self.lairs.get(x.home)==x.id and n.territory>n.possess+self.habits30[x.id].people[y.id]:
            return
        return super().follow31(x,y,memory)

    def judge_offer(self,x,human,offer,willing,demand):
        value,proof=super().judge_offer(x,human,offer,willing,demand)
        e=self.log[offer]
        if x.id not in self.dangers or e.why=='trick':
            return value,proof
        # Многолетнее перемирие и судьба заложника не должны зависеть
        # только от усердия дарителя. Издержки сопоставимы с дружбой
        # (+20 при выборе) и с третью мастерства хорошего ремесленника.
        n=self.nature32(x)
        holding=self.guarding(x)
        shift=max(0,n.pride+n.hunger+n.cruelty-2*n.empathy)
        if holding:
            shift+=n.possess+n.greed
        if not shift:
            return value,proof
        adjusted=value-shift
        reason=self.record('beast_terms',x.id,human.id,why='captive' if holding else 'nature',
            refs=because((offer,'offer'),(proof,'earlier')),before=value,value=adjusted,
            demand=demand,changed=value>=demand>adjusted)
        return adjusted,reason
