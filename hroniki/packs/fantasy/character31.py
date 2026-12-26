"""Мир 31. Одна привычка может дорого обойтись в разных делах.

Берём склонности живого человека, его опыт и настоящую возможность.
Пороги и величины сдвигов — предложения для проверки. Они влияют на
выбор жителя, не на исход драки, риск превращения или решение собеседника.
"""
from dataclasses import replace

from engine.model import because
from engine.runtime import YEAR, SEASON
from .quirks30 import Quirks


class Character:
    def __init__(self,seed,**kw):
        self.deferred31 = set()
        super().__init__(seed,**kw)

    record_kinds = {'family_call','pact','refuse_pact','graft_choice','legend_stolen',
                    'proud_order','outfit','reconsider_offer','defer_cure'}

    def after_record(self,e):
        if e.kind == 'outfit':
            # В ordinary_orders сразу после выбора покупателя кузнец
            # записывает продажу. Не привязываем последующую покупку
            # другого человека или другого предмета к старому заказу.
            order = self.log[e.id-1]
            if (order and order.kind == 'proud_order' and order.day == e.day
                    and (order.a,order.b,order.why) == (e.b,e.a,e.delta['slot'])
                    and all(order.delta[k] == e.delta[k] for k in ('price','quality','item'))):
                e.refs[order.id] = 'order'
            return
        # Журнал уже знает вес просьбы вместе с чертой и текущую силу
        # мечты. Вычитаем только свой вклад. Выбор другого родственника
        # в очереди помощи сам по себе ещё не отказ от мечты.
        d = e.delta
        if e.kind == 'family_call':
            kind,shift,proof = self.family_bias31(self.p[e.a],e.b)
            old = d['weight'] - shift >= d['threshold']
            if old != (d['weight'] >= d['threshold']):
                d.update(quirk_changed=True,quirk=kind,quirk_reason=proof,
                         without_quirk=old,accept=not old,shift=shift)
        # Для новых видов событий ведём ту же историю, что для решения
        # о бое, заказа, суда и обещания. Их обработчики вызываются движком
        # отдельно. Дважды одно событие в историю привычки не попадает.
        if d.get('quirk_changed'):
            Quirks.after_record(self,e)

    def family_bias31(self,x,j):
        if not self.adult(x) or (x.id,j) in self.forgotten:
            return '',0,0
        # Сдвиг сопоставим с прибавкой 18 за собственного ребёнка.
        if x.odd == 'mercy':
            return 'mercy',16,0
        if x.odd == 'feud':
            injury = self.injury31(x,j)
            if injury:
                return 'grudge',-16,injury
        if x.odd == 'oath':
            for n in self.outstanding:
                p = self.log[n]
                if p.a == x.id and p.b == j:
                    return 'word',18,n
        if x.odd == 'fame' and x.values['fame'] > x.values['family']:
            active = self.current.get(x.id)
            if active and active.key in ('glory','epic','hunt','rule','master'):
                return 'vanity',-14,active.vow
        return '',0,0

    def family_weight(self,x,j):
        return super().family_weight(x,j) + self.family_bias31(x,j)[1]

    def injury31(self,x,j):
        if (x.id,j) in self.forgotten:
            return 0
        injury = max(self.wronged.get(x.id,{}).get(j,0),x.enemies.get(j,0))
        return injury if injury > self.debts29.get(x.id,{}).get(j,0) else 0

    def retain_cash31(self,x,price):
        # Тот же личный запас, что и при заказе у кузнеца в мире 30.
        available = self.budget(x)
        reserve = self.d.JOB_PAY * (2 + x.traits[2] + x.values['wealth']//10)
        if x.odd == 'gold' and price <= available < price + reserve:
            return dict(price=price,available=available,reserve=reserve)
        return {}

    def defer_cure31(self,x,healer,source,price):
        # Здесь уже проверены срок болезни, наблюдения, способ снятия,
        # квалификация лекаря, деньги и отсутствие бесплатного оберега.
        # Одна попытка сэкономить на каждом проклятии. На следующем
        # осмотре больной готов заплатить, если ещё есть кому.
        key = 'cure',x.id,source
        cash = self.retain_cash31(x,price)
        if (cash and key not in self.deferred31 and self.adult(x)
                and self.together(x,healer) and not self.transformed(x)):
            self.deferred31.add(key)
            self.record('defer_cure',x.id,healer.id,why='reserve',
                        refs=because((source,'hex'),(healer.career.last,'practice')),
                        quirk='hoard',quirk_changed=True,without_quirk='cleanse',**cash)
            return True
        return False

    def omen31(self,x,y):
        # О чужих поражениях, проклятиях и мыслях человек знать не обязан.
        # Видимую примету замечает при встрече, свою дату помнит сам.
        if x.values['knowledge'] >= 40:
            return 0
        if 'sight' not in self.scars.get(x.id,{}):
            marks = self.scars.get(y.id,{})
            for mark in ('hand','leg','sight'):
                if mark in marks:
                    return marks[mark]
        n = self.last_defeat30.get(x.id)
        if n:
            old = self.log[n]
            if self.day-old.day >= YEAR and self.day//SEASON%4 == old.day//SEASON%4:
                return n
        return 0

    def retract31(self,x,y,g,act,refs):
        # Согласие уже получено. Сомнения отнимают попытку, но цель
        # сохраняется. Второй раз от того же дела по той же причине
        # житель не отступит. Отказ не делает собеседника врагом.
        if (act not in ('ransom','trade','marry','study','serve','borrow')
                or not self.adult(x) or self.transformed(x) or not self.together(x,y)):
            return False
        key = act,x.id,g.start,y.id
        if key in self.deferred31:
            return False
        proof = ward = 0
        details = {}
        if act in ('ransom','trade'):
            if act == 'ransom':
                ward = g.c
                captive = self.p[ward]
                if not captive.alive or captive.prisoner != y.id:
                    return False
                proof = captive.capture
            elif not y.goods:
                return False
            details = self.retain_cash31(x,self.price(x,act,y))
            if not details:
                return False
            kind = 'hoard'
        elif x.odd == 'feud' and (proof := self.injury31(x,y.id)):
            kind = 'grudge'
        elif (proof := self.omen31(x,y)):
            kind = 'omen'
        else:
            return False
        self.deferred31.add(key)
        n = self.record('reconsider_offer',x.id,y.id,ward,why=act,refs=dict(refs),
                        quirk=kind,quirk_changed=True,without_quirk=act,
                        quirk_reason=proof,**details)
        self.begin(x,g,n)
        g.last = n
        return True

    def commission(self,x,smith):
        order = super().commission(x,smith)
        if (not order or x.odd != 'fame' or not self.together(x,smith)
                or not self.adult(x) or self.transformed(x)):
            return order
        slot,item = order
        # Вещь всё ещё нужна по профессии или для намеченного похода.
        # При свидетеле закажет отделку на одну ступень дороже. Кузнец
        # должен владеть таким мастерством. Оплата и выдача — обычные.
        if item.quality >= min(4,1+smith.career.rank//30):
            return order
        price = self.price(x,'ordinary') * 2**item.quality
        if self.budget(x) < price:
            return order
        audience = next((i for i in self.targets(x.home) if i != smith.id
                         and self.adult(self.p[i]) and self.together(x,self.p[i])
                         and 'sight' not in self.scars.get(i,{})),0)
        if not audience:
            return order
        self.record('proud_order',x.id,smith.id,audience,why=slot,
                    refs=because((smith.career.last,'practice'),(x.career.last,'trade')),
                    quirk='vanity',quirk_changed=True,without_quirk=item.quality,
                    quality=item.quality+1,item=item.name,price=price,ordinary=price//2)
        return slot,replace(item,quality=item.quality+1)

    def steal_song31(self,x,choice):
        # В исходной развилке уже нужны услышанный чужой успех, жадность
        # и тяга к славе. Берём ровно тот же бросок, который был бы без
        # тщеславия. Слушатель ещё может разоблачить самозванца.
        roll = self.voices.random()
        if roll < .35:
            return True
        if x.odd == 'fame' and roll < .65:
            choice.update(quirk='vanity',quirk_changed=True,without_quirk='legend_told',
                          theft_roll=roll)
            return True
        return False

    @staticmethod
    def curious31(x):
        # Интерес к чудовищам или сочетание тяги к знаниям и странствиям.
        return x.odd == 'beast' or min(x.values['knowledge'],x.values['adventure']) >= 65

    @staticmethod
    def magic_choice31(kind,shift,margin,proof=0):
        # Приводим обе целочисленные шкалы к «согласен при нуле и выше».
        old = margin >= 0
        accept = margin + shift >= 0
        if old == accept:
            return accept,{}
        return accept,dict(quirk_changed=True,quirk=kind,without_quirk=old,
                           quirk_reason=proof,shift=shift,margin=margin)

    def pact_choice31(self,x,a,price,urgency,resistance):
        # Плата и сила не меняются. Для привязанного к дому забыть
        # родного человека страшнее увечья. Для любопытного даже
        # договор с дьяволом — возможность попробовать запретную силу.
        margin = urgency-resistance-1
        if price == 'memory' and x.odd == 'home':
            return self.magic_choice31('home',-18,margin)
        if a.key == 'avenge' and x.odd == 'feud':
            proof = self.injury31(x,self.log[a.vow].b)
            if proof:
                return self.magic_choice31('grudge',14,margin,proof)
        if self.curious31(x):
            return self.magic_choice31('curiosity',12,margin)
        return margin >= 0,{}

    def graft_choice31(self,x,healer,benefit,risk):
        margin = benefit-risk-x.values['family']//3
        if risk and self.together(x,healer):
            if self.curious31(x):
                return self.magic_choice31('curiosity',16,margin)
            if proof := self.omen31(x,healer):
                return self.magic_choice31('omen',-16,margin,proof)
        return margin >= 0,{}

    def resolve_limit(self,x,y,act,ward,limit,data):
        before = super().resolve_limit(x,y,act,ward,limit,data)
        # Уже учтённую черту второй раз не прикладываем. Долг, обиду
        # и славу из мира 29 сравнивают с тем же сдвигом в обоих случаях.
        if ('quirk_limit' in data or not self.adult(x) or not self.local(x,x.home)
                or self.transformed(x)):
            return before
        proof = 0
        if (x.odd == 'oath' and x.oath and ward == x.service and ward
                and act in ('join','aid','save') and (x.id,ward) not in self.forgotten):
            kind,shift,proof = 'word',-.13,x.oath
        elif x.odd == 'mercy' and act in ('aid','save','evacuate','convoy','rob'):
            kind,shift = 'mercy',.15 if act == 'rob' else -.13
        elif x.odd == 'feud' and ward and act in ('aid','join','save') and (
                proof := self.injury31(x,ward)):
            kind,shift = 'grudge',.15
        elif self.curious31(x) and (act in ('explore','underworld','epic','seal','souls')
                or y and y.beast and act in ('hunt','join','aid','save')):
            kind,shift = 'curiosity',-.14
        else:
            return before
        def adjust(v):
            return max(.025,min(.99,v+shift))
        if 'prior_limit' in data and not (kind == 'grudge' and proof == data.get('obligation')):
            data['prior_limit'] = adjust(data['prior_limit'])
        data.update(quirk_limit=before,quirk=kind,quirk_reason=proof,audience=0)
        return adjust(before)
