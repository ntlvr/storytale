"""Мир 31. У обычая есть носители, у каждого своя память.

Поступок и два объяснения передаются отдельно. Очевидцы видели случай
и его исход. Ученик может усвоить только способ, забыв, откуда он взялся,
либо помнить опасность, но не знать, помогло ли средство. Единой памяти
села нет. Запись в старом журнале остаётся и после смерти очевидцев.
"""
from engine.model import because
from engine.runtime import YEAR
from .people27 import link


class Legacy:
    def __init__(self,seed,**kw):
        self.last_rite={}
        super().__init__(seed,**kw)

    record_kinds={'custom_learn','custom_choice','custom_share','apprenticeship'}

    def after_record(self,e):
        if e.kind=='custom_learn':
            self.pass_story(e)
            return
        rule=link(e,'custom')
        if not rule:
            return
        # За выбором мастера стоит его собственный пример. Ученик ещё
        # не прошёл обучение и не обязан помнить историю поселения.
        holder=e.b if e.kind=='apprenticeship' else e.delta.get('observer',e.a)
        lesson=self.bearers[rule].get(holder)
        if lesson:
            self.note_story(e,rule,lesson)

    def note_story(self,e,rule,lesson):
        if rule!=lesson:
            e.refs.setdefault(lesson,'lesson')
        source=self.log[lesson]
        e.delta.update(origin_known=source.delta.get('origin_known',True),
                       outcome_known=source.delta.get('outcome_known',True))

    def pass_story(self,e):
        rule=link(e,'custom')
        teacher=self.bearers[rule][e.b]
        x,y=self.p[e.a],self.p[e.b]
        if rule!=teacher:
            e.refs[teacher]='teacher_memory'
        old=self.log[teacher].delta
        # Осведомлённость зависит от интереса ученика и умения учителя
        # объяснять. На шкале ценностей 0–100 порог 70 достижим даже
        # при среднем интересе. Новых подробностей из воздуха не берём.
        origin=old.get('origin_known',True) and x.values['knowledge']+4*y.intellect>=70
        outcome=old.get('outcome_known',True) and x.values['justice']+4*y.traits[1]>=65
        e.delta.update(origin_known=origin,outcome_known=outcome,
                       generation=old.get('generation',0)+1)
        # Новый учитель не может восстановить рассказ, который до него
        # не дошёл. Источник должен быть именно его собственным уроком.
        if teacher!=rule:
            e.delta['parent_lesson']=teacher

    def teach_custom(self,e):
        super().teach_custom(e)
        # При окончании учёбы родные тоже могут передать домашний обычай.
        # Для такой беседы надо вернуться домой и встретиться лично.
        # Пример другого ремесла от родителей перенять можно, получить
        # заодно профессию или умение родителя нельзя.
        x=self.p[e.a]
        if (not self.supports_custom(x) or x.domicile!=x.home or self.ban(x.id,'hear')
                or self.transformed(x)):
            return
        for i in x.parents:
            if not i or i==e.b or (x.id,i) in self.forgotten:
                continue
            y=self.p[i]
            if (not self.resident(y,x.home) or not self.together(x,y)
                    or 'voice' in self.scars.get(i,{})):
                continue
            for (loc,method,_),n in self.local_rules.items():
                if (loc!=x.home or method=='school' or i not in self.bearers[n]
                        or x.id in self.bearers[n]):
                    continue
                self.bearers[n][x.id]=self.record('custom_learn',x.id,i,why=method,
                    refs={n:'custom',e.id:'graduation'},family=True)
                return

    def life_month(self):
        super().life_month()
        if self.day and self.day%YEAR==0:
            self.review_traditions()

    def review_traditions(self):
        # Одна местная инициатива за год по каждому обычаю. Тот, кто
        # требует объяснений, может оставить обычай. Остальные сохраняют
        # право следовать ему и дальше.
        for (loc,method,need),rule in list(self.local_rules.items()):
            for i,lesson in list(self.bearers[rule].items()):
                if lesson==rule or self.day-self.log[lesson].day<YEAR:
                    continue
                x=self.p[i]
                if not self.resident(x,loc) or x.blocked>self.t:
                    continue
                info=self.log[lesson].delta
                origin,outcome=info['origin_known'],info['outcome_known']
                if origin and outcome:
                    continue
                # Возможность переспросить местного свидетеля. Достаточно
                # одного, при личной встрече недостающее можно восполнить.
                if x.values['knowledge']>=55:
                    witness=next((j for j,n in self.bearers[rule].items() if n==rule
                        and self.resident(self.p[j],loc) and self.together(x,self.p[j])
                        and (i,j) not in self.forgotten and 'voice' not in self.scars.get(j,{})
                        and not self.ban(i,'hear') and j not in x.enemies),0)
                    if witness:
                        self.bearers[rule][i]=self.record('custom_explain',i,witness,why=method,
                            refs={rule:'custom',lesson:'lesson'},origin_known=True,
                            outcome_known=True,generation=info['generation'])
                    else:
                        self.bearers[rule].pop(i)
                        self.record('custom_reject',i,why='doubt',refs={rule:'custom',lesson:'lesson'},
                            origin_known=origin,outcome_known=outcome,
                            last=not any(self.p[j].alive for j in self.bearers[rule]))
                    break
                # Из съедобного подношения может остаться обычай оставлять
                # еду. Нет получателя — нет договора и нет выдуманной пользы.
                # Цена та же, что у обычного дара. Голод и долги важнее.
                if (method not in ('gift','craft') or need!='meal' or origin or
                        x.food or not self.supports_custom(x) or not self.service_ready(i)
                        or self.budget(x)<3*self.d.LOAF):
                    continue
                proof=self.log[link(self.log[rule],'example')]
                accord=link(proof,'accord') or link(proof,'cause')
                if not accord or self.log[accord].kind!='accord':
                    continue
                old=self.p[self.log[accord].b]
                if self.local(old,loc):
                    continue
                price=3*self.d.LOAF
                x.spend(price)
                n=self.record('custom_rite',i,why=method,refs=because((rule,'custom'),
                    (lesson,'lesson'),(self.last_rite.get(rule,0),'previous_rite')),
                    paid=price,origin_known=False,outcome_known=outcome,need=need)
                self.last_rite[rule]=n
                break
