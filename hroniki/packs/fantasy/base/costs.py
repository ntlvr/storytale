"""Стоимость обучения, труда и договора. Только для мира 40."""
import gc
from ..data.arts import Offer
from ..people.desires import FORCE
from ..data.troubles_data import LOSSES


class Balance40:
    def run(self):
        # The log stays live for the entire century. Do not rescan all old
        # generations as every few hundred small records are appended.
        saved=gc.get_threshold()
        if not saved[0] or saved[0]>=90000:
            return super().run()
        try:
            gc.set_threshold(90000,*saved[1:])
            return super().run()
        finally:
            gc.set_threshold(*saved)

    def devil_lesson(self, x, pact):
        e = self.log[pact]
        if e.why not in FORCE:
            # Выгода от самой сделки не доказывает желания сменить профессию.
            # Уже состоявшийся мастер сравнивает занятие со своим ремеслом.
            study = x.values['knowledge'] + 3*x.traits[3]
            if e.why in ('redeem', 'return_dead'):
                study += x.values['family']//3
            # При малом умении даже корыстному ученику мало что терять.
            # У мастера цена смены занятия растёт вместе с ценностью заработка.
            keep = x.career.rank * x.values['wealth']//100 if x.career.shifts else 0
            e.delta.update(curiosity=study, livelihood=keep)
            if keep >= study:
                return
        return super().devil_lesson(x,pact)

    def grave_offers(self, loc, people):
        # Сначала ищем свободных исполнителей. Знать кладбище целиком
        # недостаточно, чтобы поручиться за ремесло каждого покойника.
        owners = [x for x in people if self.service_ready(x.id) and self.can_bind(x)]
        if not owners:
            return
        # Доступен рассказ знавшего покойного жителя, если он присутствует
        # при распределении работ, помнит покойного и способен говорить.
        locals_here = {z.id for z in people if self.adult(z) and 'voice' not in self.scars.get(z.id,())}
        graves = []
        for i,death in self.burials[loc].items():
            if not self.available_grave(i,loc):
                continue
            y = self.p[i]
            past = self.departed.get(i,{})
            # Кто может засвидетельствовать прижизненное умение.
            witnesses = set(past.get('family',())) | set(past.get('friends',()))
            if not witnesses:
                continue
            testimony = any((j,i) not in self.forgotten for j in witnesses & locals_here)
            graves.append((i,death,self.bodily(y),witnesses,testimony))
        for x in owners:
            trusted = {x.id, *x.friends, *self.kin(x)}
            for i,death,powers,witnesses,testimony in graves:
                if not testimony and witnesses.isdisjoint(trusted):
                    continue
                yield Offer(i,x.id,'grave',powers,death,self.d.JOB_PAY)

    def choose_price37(self,x,wish,target,ward,organ=None):
        if organ:
            return super().choose_price37(x,wish,target,ward,organ)
        # Ставки только на то, чем человек добивается своей цели или пользуется
        # после её исполнения. Нет квот и штрафов за частую цену.
        v=x.values
        t=x.career.trade
        scars=self.scars.get(x.id,{})
        bids={}
        def bid(key, stake):
            if key in scars or self.promised.get(x.id)==key:
                return
            if key=='eye' and 'sight' in scars or key=='craft' and self.profession(x)=='novice':
                return
            bids[key]=max(stake,bids.get(key,0))

        if ward and ward!=x.id:
            y=self.p[ward]
            past=self.departed.get(ward,{})
            if (ward in self.kin(x) or ward in x.friends or x.id in past.get('family',())
                    or x.id in past.get('friends',()) or self.loves.get(x.id,(0,))[0]==ward):
                if (x.id,ward) not in self.excluded:
                    bid('memory',v['family']+x.traits[1]*2)
                if (ward,x.id) not in self.excluded and (y.alive or wish=='return_dead'):
                    bid('estrangement',v['fame']+x.traits[1]*3)
                if (wish in ('redeem','heal','affection','return_dead') and x.spouse
                        and (not x.female or self.age_years(x)<=41)):
                    bid('lineage',v['family']+14-6*len(x.children))
        if wish in ('glory','affection','influence','revolt','revelation'):
            bid('voice',x.leadership+v['authority']//2)
            if wish in ('glory','influence'):
                bid('hearing',v['fame']//2+3*x.intellect+2*len(x.friends))
                bid('craft',x.career.rank+v['knowledge']//5)
            if wish in ('glory','affection'):
                bid('laugh',x.charm+v['family']//2)
                if self.loves.get(x.id) or x.spouse:
                    bid('shadow',x.charm+v['family']//3+2*len(x.friends))
            if wish in ('influence','revelation'):
                bid('gullible',v['knowledge']//2+4*x.traits[3])
        if wish in ('hunt','save','avenge','revolt','revelation'):
            bid('hand',40+6*x.traits[0])
            bid('sight',43+v['justice']//2)
            if target and self.p[target].home!=x.home:
                bid('leg',42+v['adventure']//2)
        if wish in ('youth','redeem'):
            if self.person37(x,'child_years',0) and wish=='youth':
                bid('child_years',v['family']+25)
            bid('sleep',v['freedom']+8)
            if x.fear=='death':
                bid('fear',v['immortality']+5)
            if wish=='youth':
                bid('laugh',x.charm+v['fame']//3)
        if wish in ('restore','wealth','ransom','cleanse','heal'):
            bid('craft',x.career.rank//2+v['knowledge']//2)
            for key,loss in LOSSES.items():
                if t in loss.trade:
                    bid(key,60+x.career.rank//3)
            if wish in ('wealth','ransom') and (x.debts or t=='trade'):
                bid('gullible',v['wealth'])
            if wish in ('cleanse','heal'):
                bid('sleep',v['freedom']//2+v['immortality']//3)
        return max(bids,key=bids.get,default=None)
