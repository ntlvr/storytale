"""Мир 41. Щит и зеркало против настоящих чудовищ.

Зачем модуль. Засада, сон на дороге, взгляд василиска, укус и дань написаны
до словаря свойств (creatures/bestiary.py, creatures/wild.py, creatures/threats.py) и защит Мира 40 не
видели. Здесь каждый такой удар получает ПРИРОДУ, а природа решает, что её
останавливает. Имя чудовища в решении не участвует.

Кто зовёт: переопределённые ambush, petrify, feed, crossing, demand32, hex_person,
fight. Все спрашивают shield до удара. Итог: событие `blow_stopped`
либо удар идёт прежним путём, и тогда after_record сверяет его с надеждами
из wits41.hopes (`hope_failed`, «думал, что зеркало спасёт от паука»).
"""
from ..creatures.kinds import has
from engine.model import because
from engine.runtime import SEASON

# Природа удара → что его останавливает, по порядку предпочтения.
GUARDS = dict(
    gaze=('mirror','ward','veil'),        # взгляд отражают или прячутся от него
    web=('light','sharp','flight','ward'),# паутину видно на свету, её режут
    bite=('light','ward','warm','veil'),  # кровопийцы боятся света и огня
    claws=('ward','veil'),                # когти и дубину держит только щит
    toll=('veil',),                       # сборщика можно лишь миновать
    maze=('truth','flight'),              # морок снимает правда
    frost=('warm',),
    curse=('ward',),
    blade=('ward','veil'))
# Повод записанного `peril` → природа.
NATURE = dict(sleep='web',web='web',stone='gaze',bite='bite',ambush='claws',toll='toll',
              detour='toll',lost_path='maze',hide='maze',freeze='frost',frost='frost')
SPECIES_BLOW = dict(basilisk='gaze',spider='web',ghoul='bite',wood_spirit='maze',frost='frost')
# Состояния, при которых чудовище пропускает вылазку.
DISABLED = ('sleep','fear','sticky','cold','poison')


class Guard:
    def disabled(self,i):
        """Событие, из-за которого существо сейчас не может напасть, или 0."""
        return next((n for k in DISABLED if (n:=self.active40(i,k))),0)

    def shield(self,z,foe,nature,source):
        """Остановит ли что-нибудь удар природы nature по человеку z.
        Считаются действующее состояние и вещь, которая у z при себе и не
        спрятана. Знать о её силе не обязательно: зеркало на шее отразит
        взгляд и у того, кто носил его для красоты. Так люди и узнают новое.
        Оберег после удара восстанавливается сезон (Thing.ready). Выход: событие или 0."""
        if z.beast or z.id in self.stone:
            return 0
        for k in GUARDS[nature]:
            if k in self.without40:
                continue
            thing=None
            proof=self.active40(z.id,k)
            if not proof:
                thing=next((t for t in self.held.get(z.id,{}).values() if k in t.props and not t.hidden
                            and t.kind not in ('hex','body','purse') and (k!='ward' or t.ready<=self.day) and self.usable(t)),None)
                if not thing:
                    continue
                proof=thing.last
            hope=self.hope41(z.id,k,nature)
            n=self.record('blow_stopped',z.id,foe.id if foe else 0,why=k,
                          refs=because((proof,'defence'),(source,'trigger'),(hope,'hope')),nature=nature,
                          carrier=thing.origin if thing else self.log[proof].delta.get('carrier',0))
            if thing:
                if k=='ward':
                    # Выдыхаются только чары. Меч, зеркало и огонь годятся
                    # каждый раз: «перезарядка» меча читалась бы нелепо.
                    thing.ready=self.day+SEASON
            else:
                self.status40.pop((z.id,k),None)
            if k=='mirror' and foe:
                # Отражённый взгляд бьёт по самому чудовищу.
                self.affected40.add(foe.id)
                self.status40[foe.id,'fear']=self.day+SEASON,n
            self.lesson41(z,k,nature,True,n)
            return n
        return 0

    def hope41(self,i,k,nature):
        return next((m for a,b,m,until in self.hopes.get(i,()) if a==k and b==nature and until>self.day),0)

    record_kinds={'peril'}

    def after_record(self,e):
        """Удар состоялся. Если человек надеялся на бесполезную вещь, он
        узнаёт правду, и свидетели вместе с ним."""
        if e.b and e.why in NATURE and e.b in self.hopes:
            self.dashed(self.p[e.b],e.id,NATURE[e.why])

    def dashed(self,z,n,nature):
        """Проверить надежды z после состоявшегося удара n."""
        keep=[]
        for k,b,m,until in self.hopes.get(z.id,()):
            if b==nature and until>self.day and k not in GUARDS[nature]:
                h=self.record('hope_failed',z.id,self.log[n].a,why=k,refs={m:'hope',n:'blow'},nature=nature)
                self.lesson41(z,k,nature,False,h)
            elif until>self.day:
                keep.append((k,b,m,until))
        self.hopes[z.id]=keep

    def resist(self,x,y,source):
        """Активная оборона в миг нападения: усыпить, ослепить, уколоть.
        x — тот, на кого напали СЕЙЧАС. В Мире 40 обороняться мог любой житель
        из-за чужой давней беды. Выход: True, если зверю уже не до удара."""
        if (x.beast or not self.adult(x) or x.id in self.stone or self.active40(x.id,'sleep')
                or x.blocked>self.t or x.home!=y.home):
            return False
        topic=y.beast
        for t in list(self.held.get(x.id,{}).values()):
            if t.kind in ('hex','purse','beast','price') or self.day<t.ready or not self.usable(t):
                continue
            for k in t.props:
                if k in self.without40 or k not in ('sleep','light','noise','mirror','sticky','sharp','fear','poison','cold'):
                    continue
                truth=self.works41(y,k)
                sure,basis,proof,teller=self.belief(x,k,topic,truth,'fear')
                if not sure:
                    continue
                c=dict(plan='stop',k=k,topic=topic,truth=truth,basis=basis,proof=proof,teller=teller)
                m=self.decide41(x,t,'fear',y.id,source,c,x.values['freedom'])
                t.ready=self.day+SEASON
                n=self.record('property_use',x.id,y.id,why='defend',refs={m:'purpose'},carrier=t.origin,
                              property=k,kind40=t.kind,until=t.ready,blocked=x.blocked,plan='stop')
                effect=self.apply(x,y,k,n,'defend',t)
                ok=bool(effect and self.log[effect].kind=='property_effect' and truth)
                if not ok:
                    effect=self.wasted(x,y,k,n,effect)
                if ok or self.log[effect].delta['stopped']!='intercept':
                    self.lesson41(x,k,topic,ok,effect)
                if t.kind in ('portion','organ') and not t.spent:
                    self.spend40(t,n)
                return ok
        return False

    # ---------- Старые удары ----------
    def ambush(self,beast,x,activity,source):
        # Purpose.ambush сам зовёт resist, поэтому здесь только щит.
        if self.disabled(beast.id) or self.shield(x,beast,'claws',source):
            return
        return super().ambush(beast,x,activity,source)

    def petrify(self,x,y,source):
        # Вызывается и из боя (guilds.kill_or_save), где нужен номер исхода.
        # Поэтому при удачной защите отдаём событие, которое её описывает.
        if n:=self.disabled(x.id) or self.shield(y,x,'gaze',source):
            return n
        if self.resist(y,x,source or self.dangers[x.id].last):
            return len(self.log)-1
        return super().petrify(x,y,source)

    def feed(self,x):
        # Жертву выбирает bestiary.feed: самый недавно раненный в селении.
        if self.lit(x.home) or x.home not in self.blood:
            return
        ids=self.targets(x.home)
        if ids:
            y=max((self.p[i] for i in ids),key=lambda z:z.hurt)
            trace=self.blood[x.home]
            if self.disabled(x.id) or self.shield(y,x,'bite',trace) or self.resist(y,x,trace):
                return
        return super().feed(x)

    def crossing(self,a,b,mode,y=None):
        """Путник y выходит из a в b. Условия засады повторяют
        bestiary.crossing, чтобы щит не тратился там, где удара не было бы."""
        i=self.lairs.get(a)
        if y and i and mode!='flight' and not y.beast:
            x=self.p[i]
            d=self.dangers[i]
            block=self.hindrance(x,y,b)
            nature=block[0] if block and block[0]!='toll' else ''
            if nature and not self.safe_route(x,y,b,d,self.log[d.last]):
                trip=self.trips.get(y.id)
                source=trip.last if trip else d.last
                if (self.disabled(i) or self.shield(y,x,nature,source)
                               or self.resist(y,x,source)):
                    # Остальные сборы и законы дороги остаются в силе.
                    lair=self.lairs.pop(a)
                    try:
                        return super().crossing(a,b,mode,y)
                    finally:
                        # Вложенное событие в пути могло убить хозяина.
                        if lair in self.dangers:
                            self.lairs.setdefault(a,lair)
        return super().crossing(a,b,mode,y)

    def toll32(self,x,z,dest):
        if self.disabled(x.id) or self.shield(z,x,'toll',self.dangers[x.id].last):
            return 0
        return super().toll32(x,z,dest)

    def hex_person(self,x,source):
        if not x.beast and x.alive and x.id not in self.hexes and self.log[source].a!=x.id:
            caster=self.p.get(self.log[source].a)
            if self.shield(x,caster,'curse',source):
                return
        return super().hex_person(x,source)

    def fight(self,x,y,g,act,refs):
        """Личная месть натыкается на щит один раз. Война и охота идут по-старому."""
        if act=='avenge' and not y.beast:
            if self.shield(y,x,'blade',g.start if g else 0):
                return
            before=len(self.log)
            result=super().fight(x,y,g,act,refs)
            blow=next((e.id for e in self.log[before:] if e.kind=='attack' and e.b==y.id),0)
            if blow and y.alive and y.id in self.hopes:
                self.dashed(y,blow,'blade')
            return result
        return super().fight(x,y,g,act,refs)

    def strength(self,x):
        # Спящий, связанный или замёрзший дерётся как узник: те же 0,6, что в
        # conflict.strength. Поэтому подготовка к охоте приносит пользу.
        value=super().strength(x)
        return value*.6 if x.id in self.affected40 and any(
            self.active40(x.id,k) for k in ('sleep','sticky','cold')) else value

    def can_ambush(self,beast):
        return not self.disabled(beast.id) and super().can_ambush(beast)

    def honour(self,x):
        """Ход чудовища. Обезвреженное пропускает его. Коллективной обороны
        из purpose40.honour больше нет: защищается тот, на кого напали."""
        if self.disabled(x.id) or self.active40(x.id,'lure'):
            return True
        from .purpose import Purpose
        return super(Purpose,self).honour(x)

    def expose(self,x,y,k,source,how='contact',*,reflected=False):
        """«На меня подействовало» отделено от «я этим владею»: раненный мечом
        не становится острым, освобождённый силой не получает силу."""
        n=super().expose(x,y,k,source,how,reflected=reflected)
        if n and k in ('sharp','force') and self.log[n].kind=='property_effect':
            for i in (x.id,self.log[n].b):
                self.status40.pop((i,k),None)
        return n
