"""Мир 31. След повторяющихся занятий.

Состояние меняют только законченные поступки. Невыполненный заказ,
поддельная еда и обещанная помощь не считаются. Сроки — предложения
для опыта. Пауза снимает зависимость, обычная работа возвращает сноровку.
"""
from collections import defaultdict
from dataclasses import replace
from engine.model import because
from engine.runtime import YEAR, SEASON

WORK={'magic_work','magic_shift','magic_forge','magic_rescue'}


class Condition:
    def __init__(self,seed,**kw):
        self.habits31=defaultdict(list)
        self.last_shift31={}
        self.alarm31={}
        self.rest31={}
        super().__init__(seed,**kw)

    record_kinds=WORK|{'win','peril','accord','attack','beast_guard','aid','risk','profession'}

    def recent31(self,kind,i,years):
        # Запоминаем не больше пяти последних случаев на одно свойство.
        return [n for n in self.habits31.get((kind,i),())
                if self.day-self.log[n].day<years*YEAR]

    def remember31(self,kind,i,n):
        trail=self.habits31[kind,i]
        if not trail or trail[-1]!=n:
            trail.append(n)
            del trail[:-5]

    def after_record(self,e):
        if e.kind=='accord':
            if e.why!='trick':
                if e.delta['gift']=='meal':
                    self.remember31('meal',e.b,e.id)
                self.remember31('gifts',e.b,e.id)
        elif e.kind in WORK:
            for part in e.delta['team']:
                if part['spent'] and part['kind']!='dead':
                    i=part['owner']
                    if part['spent']>self.d.JOB_PAY:
                        # Только реальная оплата реагентов. Очередное
                        # предложение мага само по себе денег не стоит.
                        e.refs.update({n:'casting' for n in self.recent31('magic',i,6)})
                        part['extra']=part['spent']-self.d.JOB_PAY
                    self.remember31('magic',i,e.id)
        elif e.kind in ('aid','beast_guard'):
            self.remember31('support',e.b,e.id)
        elif e.kind=='profession':
            self.last_shift31.pop(e.a,None)
        elif e.kind=='risk':
            for n in e.delta.get('condition_refs',()):
                e.refs.setdefault(n,'condition')
        else:
            # Учитываем опасность, с которой человек столкнулся лично.
            # Бой без поддержки даёт опыт самостоятельного действия.
            for i in (e.a,e.b):
                if not i:
                    continue
                self.alarm31[i]=e.id
                if e.kind=='win':
                    trail=self.habits31.get(('support',i))
                    if trail and trail[-1] not in e.refs:
                        trail.clear()

    def heavy_rest(self,x):
        # Два больших угощения за восемь лет добавляют один сезон
        # неподвижности. За каждый пир платим этим последствием лишь раз.
        # После восьмилетнего перерыва лишний вес уходит полностью.
        meals=self.recent31('meal',x.id,8)
        if (len(meals)<2 or self.rest31.get(x.id)==meals[-1] or
                not self.local(x,x.home) or not self.service_ready(x.id)):
            return False
        self.rest31[x.id]=meals[-1]
        self.leases[x.id]=self.day+SEASON
        self.record('heavy_rest',x.id,why='meal',refs={n:'meal' for n in meals},
                    weight=len(meals),until=self.leases[x.id])
        return True

    def honour(self,x):
        if super().honour(x):
            return True
        return x.beast in ('hoard','ghoul','troll','ogre','wolf') and self.heavy_rest(x)

    def judge_offer(self,x,human,offer,willing,demand):
        # Привыкнув получать дары, существо становится требовательнее.
        # На одну ступень опасности (три пункта) за каждое повторение.
        past=self.recent31('gifts',x.id,12)
        value,proof=super().judge_offer(x,human,offer,willing,demand)
        if len(past)<2:
            return value,proof
        actual=value-3*(len(past)-1)
        links={n:'generosity' for n in past}
        links[offer]='offer'
        if proof:
            links[proof]='judgement'
        n=self.record('beast_demand',x.id,human.id,why='spoiled',refs=links,
                      before=value,value=actual,demand=demand,changed=actual<demand<=value)
        return actual,n

    def spell_offers(self,x,gift):
        # После трёх оплаченных заклинаний за шесть лет без прежней
        # дозы реагентов чары даются труднее. До трёх цен хлеба сверху.
        count=len(self.recent31('magic',x.id,6))
        for option in super().spell_offers(x,gift):
            if count<3:
                yield option
                continue
            cost=option.cost+(count-2)*self.d.LOAF
            if self.budget(x)>=cost:
                yield replace(option,cost=cost)

    def resume31(self,x):
        # Вызывается лишь после проверки реального выхода на смену.
        # После двух полных пропущенных лет теряется до трёх обычных
        # годовых прибавок. Профессию и саму возможность работать сохраняем.
        c=x.career
        old=self.last_shift31.get(x.id)
        self.last_shift31[x.id]=(self.day,c.key)
        if not old or c.key!=old[1]:
            return
        missed=(self.day-old[0])//YEAR-1
        if missed<2 or c.rank<=5:
            return
        before=c.rank
        c.rank=max(5,c.rank-min(9,missed*2))
        c.last=self.record('rust',x.id,why=c.key,refs=because((c.last,'practice')),
                           last_day=old[0],missed=missed,before=before,rank=c.rank)

    def resolve_limit(self,x,y,act,ward,limit,data):
        limit=super().resolve_limit(x,y,act,ward,limit,data)
        if x.beast or x.prisoner or act=='escape' or not self.adult(x):
            return limit
        aid=self.recent31('support',x.id,8)
        alarm=self.alarm31.get(x.id)
        # Повторная помощь делает одиночный риск менее привлекательным.
        # Шесть спокойных лет после последней беды притупляют осторожность.
        # Это два-три деления шкалы храбрости, без изменения шансов боя.
        if len(aid)>=2 and data.get('alone31'):
            kind,shift,proof='dependence',.08,aid
        elif alarm and self.day-self.log[alarm].day>=6*YEAR:
            kind,shift,proof='careless',-.06,[alarm]
        else:
            return limit
        data.update(condition=kind,condition_limit=limit,condition_refs=proof)
        for key in ('quirk_limit','prior_limit'):
            if key in data:
                data[key]=min(.99,max(.025,data[key]+shift))
        return min(.99,max(.025,limit+shift))

    @staticmethod
    def check_condition(data,estimate,strong,resolve,take):
        data.pop('alone31',None)
        if 'condition_limit' in data:
            limit=data['condition_limit']
            before=estimate>=limit or bool(strong and estimate>=max(.025,limit-.19-.36*resolve))
            data.update(condition_changed=take!=before,without_condition=before)
