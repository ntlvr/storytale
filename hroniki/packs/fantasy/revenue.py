"""Доходность хозяйств и казна. Богатство измеряем в ликвидных монетах.
Стартовое имущество и годовой доход распределены по кривой Парето.
Накопленные кошельки не перераспределяются при смене состава жителей.
"""
from math import log
from engine.model import because

ALPHA=log(5)/log(4)
EXPONENT=1-1/ALPHA


def shares(n,total):
    # Интеграл по интервалам ранга, включая весь хвост самого богатого.
    # Округляем накопленное, чтобы сумма долей всегда совпадала с бюджетом.
    prev=0
    for rank in range(1,n+1):
        edge=round(total*(rank/n)**EXPONENT)
        yield edge-prev
        prev=edge


class Revenue:
    def residents(self,g):
        return [x for x in self.p.values() if x.alive and not x.beast and x.clan==g.id]

    def init_fortunes(self):
        self.balances=[]
        self.tax_log={}
        for g in self.g.values():
            subjects=sorted(self.residents(g),key=lambda x:x.endowment)
            capital=self.d.START_CAPITAL*len(subjects)
            for x,amount in zip(subjects,shares(len(subjects),capital)):
                x.receive(amount)
            # Накопленные до начала игры вотчины двора. Далее только
            # действительные поступления и расходы, без доведения до нормы.
            g.treasury=capital*8

    def collect(self,g):
        people=[x for x in self.residents(g) if not x.prisoner and self.t-x.born>=60]
        people.sort(key=lambda x:x.endowment)
        gross=len(people)*(self.d.YEAR_INCOME-self.d.JOB_PAY*bool(g.war))
        payments={}
        for x,rent in zip(people,shares(len(people),gross)):
            x.receive(rent)
            if x.id==g.ruler:
                continue
            # Четверть дохода плюс 2% накоплений сверх двух участков.
            due=rent//4+max(0,x.money-rent-2*self.price(x,'land'))//50
            paid=min(self.budget(x),due)
            if paid:
                x.spend(paid)
                payments[x.id]=paid
        before=g.treasury
        g.treasury+=sum(payments.values())
        self.tax_log[g.id]=self.record('tax',g.ruler,why='levy',loc=g.seat,
            refs=because((g.office,'title')),realm=g.id,gross=gross,payments=payments,
            total=sum(payments.values()),before=before,after=g.treasury)

    def crown(self,x):
        # При наследовании престола у соседей один человек может возглавить
        # две земли. Для заказа используем только одну из их казн.
        return next((g for g in self.g.values() if g.ruler==x.id),None)

    def arm_budget(self,x):
        g=self.crown(x)
        return self.budget(x)+(g.treasury//8 if g else 0)

    def arm_payment(self,x,price):
        g=self.crown(x)
        royal=min(price,g.treasury//8) if g else 0
        sources=x.spend(price-royal)
        if royal:
            g.treasury-=royal
            event=self.record('commission',x.id,why='arm',loc=g.seat,realm=g.id,
                              refs=because((g.office,'title')),amount=royal,balance=g.treasury)
            sources[event]=royal
        return sources,royal

    def census(self):
        heads={g.ruler for g in self.g.values()}
        cash=sorted((x.money for x in self.p.values() if x.alive and not x.beast
                     and x.id not in heads),reverse=True)
        share=sum(cash[:(len(cash)+4)//5])/max(1,sum(cash))
        for g in self.g.values():
            if not g.ruler:
                continue
            tax=self.log[self.tax_log[g.id]].delta if g.id in self.tax_log else {}
            personal=self.p[g.ruler].money
            subjects=sum(x.money for x in self.residents(g) if x.id!=g.ruler)
            self.balances.append(dict(year=1+self.t//4,realm=g.id,ruler=g.ruler,
                tax=tax.get('total',0),treasury=g.treasury,private=personal,subjects=subjects,
                ratio=(g.treasury+personal)/max(1,subjects),top20=share))
