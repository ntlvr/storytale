"""Обычаи поселений в мире 30.

На входе — уже исполненные договоры и работы. Два жителя должны своими
глазами видеть, что один способ выручил их дважды. Предлагают и принимают
обычай сами свидетели. Они могут показать его ученикам, оплатить часть
подношения и предпочесть проверенный способ. Уверенность жителей не
меняет ни цену, ни готовность существа принять дар.

Все числа — предложения для опыта. Сезон разделяет независимые случаи,
пара свидетелей отличает обычай от личной памяти. Денег у поселения
из воздуха не появляется.
"""
from collections import defaultdict
from engine.model import because
from engine.runtime import SEASON
from .people27 import link


class Customs:
    def __init__(self,seed,**kw):
        self.precedents={}
        self.local_rules={}
        self.bearers=defaultdict(dict)
        self.witnessed_grants=set()
        self.local_preferences={}
        super().__init__(seed,**kw)

    def neighbours(self,loc):
        # Поселение — место постоянного жительства. Прохожий в дороге,
        # узник и житель, ушедший в логово, не голосуют за деревню.
        return [i for i in self.targets(loc) if self.resident(self.p[i],loc)]

    def resident(self,x,loc):
        return (self.adult(x) and x.domicile==loc and self.local(x,loc)
                and not self.transformed(x) and x.id not in self.stone)

    def example(self,loc,practice,need,proof,profession=''):
        key=loc,practice,need
        if key in self.local_rules:
            n=self.local_rules[key]
            if any(self.p[i].alive for i in self.bearers[n]):
                return
            # Если умер последний носитель, у новой общины нет оснований
            # помнить обычай. Старое свидетельство остаётся в журнале.
            del self.local_rules[key]
            self.precedents.pop(key,None)
        first=self.precedents.get(key)
        if first and self.day-self.log[first[0]].day<SEASON:
            return
        here=[i for i in self.neighbours(loc) if 'sight' not in self.scars.get(i,())]
        if len(here)<2:
            return
        # Участники могли не дожить или уехать. В таком случае новым
        # свидетелям придётся накопить собственный опыт.
        self.precedents[key]=(proof,set(here))
        if not first:
            return
        previous,seen=first
        # Участие в общем деле требует верности или чувства справедливости.
        # Жадность и неприязнь могут помешать даже после двух успехов.
        voters=[i for i in here if i in seen and self.supports_custom(self.p[i])]
        if len(voters)<2:
            return
        speaker=max((i for i in voters if 'voice' not in self.scars.get(i,{})),
                    key=lambda i:self.p[i].values['authority'],default=0)
        if not speaker:
            return
        listeners=[i for i in voters if i!=speaker and speaker not in self.p[i].enemies
                   and i not in self.p[speaker].enemies and (i,speaker) not in self.forgotten
                   and not self.ban(i,'hear')]
        if not listeners:
            return
        n=self.record('custom_adopt',speaker,listeners[0],loc=loc,why=practice,
            refs={previous:'precedent',proof:'example'},need=need,profession=profession,
            supporters=[speaker,*listeners],many=listeners[1:])
        self.local_rules[key]=n
        self.bearers[n]={i:n for i in [speaker,*listeners]}

    @staticmethod
    def supports_custom(x):
        return x.values['justice']+5*x.traits[1]>=45+3*x.traits[2]

    record_kinds={'pardon_captive','thaw','safe_road','beast_offer','beast_refusal',
                  'accord','graduation','magic_work','magic_shift','magic_forge','magic_rescue'}

    def after_record(self,e):
        if e.kind in ('pardon_captive','thaw','safe_road'):
            n=link(e,'cause' if e.kind=='thaw' else 'accord')
            if not n or n in self.witnessed_grants:
                return
            gift=self.log[n]
            if gift.kind!='accord' or gift.why=='trick' or not link(gift,'threat'):
                return
            # Повторные проходы по одному договору — одно доказательство.
            self.witnessed_grants.add(n)
            self.example(gift.loc,gift.why,gift.delta['need'],e.id,
                         gift.delta['trade'] if gift.why=='craft' else '')
        elif e.kind.startswith('magic_'):
            # Два настоящих заказа с участием мага или поднятого работника.
            # Принимаем только работу, за которую уже взялись и которая
            # попала в журнал. Неисполненные заявки сюда не доходят.
            for member in e.delta['team']:
                x=self.p[member['owner']]
                if x.beast or not self.local(x,e.loc):
                    continue
                key=self.profession(x)
                if (key=='necromancer' and member['kind']=='dead'
                        or key=='mage' and member['spent']):
                    self.example(e.loc,'school',key,e.id,key)
        elif e.kind=='graduation':
            self.teach_custom(e)
        elif e.kind=='beast_offer':
            changed=self.local_preferences.pop(e.b,None)
            if changed:
                e.refs[changed]='custom_choice'
        elif e.kind=='accord':
            self.share_expense(e)
        elif e.kind=='beast_refusal' and e.why=='offer':
            self.dispute(e)

    def local_bid(self,x,want,bids):
        """Вместо подмены броска сравниваем два выбора из одного списка.
        Участник может опереться на известный ему местный способ. До 15
        пунктов, что сопоставимо с разницей в мастерстве двух ремесленников.
        Судить принятую заявку зверь будет по её исходной ценности.
        """
        ordinary=max(bids,key=lambda b:b[0])
        need=self.log[want].why

        def preference(bid):
            score,i,method,_,_=bid
            person=self.p[i]
            prefer=self.local_rules.get((x.home,method,need))
            avoid=self.local_rules.get((x.home,'avoid',method))
            # При столкновении двух обычаев помнят более свежий пример.
            rule=max((n for n in (prefer,avoid) if n and i in self.bearers[n]),default=0)
            if not rule or not self.resident(person,x.home):
                return score,0
            shift=max(0,6+person.traits[1]-person.traits[2])
            return score+(-shift if rule==avoid else shift),rule

        best=max(bids,key=lambda bid:preference(bid)[0])
        if best!=ordinary:
            value,reason=preference(best)
            previous,warning=preference(ordinary)
            # При отрицательном примере выбор меняет отказ первого
            # претендента. Не выдаём его убеждение за память победителя.
            if previous<ordinary[0]:
                reason,owner=warning,ordinary[1]
            else:
                owner=best[1]
            known=self.bearers[reason][owner]
            self.local_preferences[x.id]=self.record('custom_choice',best[1],x.id,ordinary[1],
                why=best[2],refs=because((reason,'custom'),(known if known!=reason else 0,'lesson'),
                (want,'wish')),previous=ordinary[2],original=ordinary[0],score=best[0],local_score=value,
                former_score=previous,observer=owner)
        return best

    def share_expense(self,e):
        # Соседи видят принятое подношение. Платит один доброволец из
        # собственных денег. Выделяем до половины цены с округлением вверх.
        if not link(e,'threat'):
            return
        rule=self.local_rules.get((e.loc,e.why,e.delta['need']))
        if not rule:
            return
        giver=self.p[e.a]
        offer=self.log[link(e,'offer')]
        amount=(offer.delta['paid']+1)//2
        if not amount:
            return
        # Очевидец, сочтя плату напрасной, не возмещает её заодно
        # с упрёком. Его мнение может измениться после видимого результата.
        belief=self.log[self.onlookers30.get(e.id,0)]
        for i,lesson in self.bearers[rule].items():
            if belief and belief.a==i and not belief.delta['claimed_win']:
                continue
            helper=self.p[i]
            if (not self.resident(helper,e.loc) or not self.together(helper,giver)
                or helper.food or self.budget(helper)<amount or e.a in helper.enemies
                or (i,e.a) in self.forgotten or not self.supports_custom(helper)):
                continue
            n=self.record('custom_share',i,e.a,e.b,why=e.why,refs=because((rule,'custom'),
                (lesson if lesson!=rule else 0,'lesson'),(e.id,'accord')),paid=amount)
            self._move_cash(helper,giver,n,amount)
            self.feel(e.a,i,'gratitude',20,n)
            return

    def dispute(self,e):
        # Неудача не отменяет обычай по календарю. У него остаются
        # сторонники, но сам участник вправе публично отказаться от него.
        offer=self.log[link(e,'offer')]
        if not offer:
            return
        key=(e.loc,offer.why,offer.delta['need'])
        rule=self.local_rules.get(key)
        x=self.p[offer.a]
        # Отдельный отрицательный опыт. Неудача двух переговоров может
        # породить местное недоверие к этому способу.
        if link(offer,'threat'):
            self.example(e.loc,'avoid',offer.why,e.id)
        if not rule or x.id not in self.bearers[rule] or x.traits[1]>=x.traits[3]:
            return
        self.bearers[rule].pop(x.id)
        left=any(self.p[i].alive for i in self.bearers[rule])
        self.record('custom_reject',x.id,e.a,why=offer.why,
                    refs={rule:'custom',e.id:'refusal'},last=not left)
        if not left:
            self.local_rules.pop(key)
            self.precedents.pop(key,None)

    def teach_custom(self,e):
        x,y=self.p[e.a],self.p[e.b]
        if not self.together(x,y):
            return
        for (loc,_,_),n in self.local_rules.items():
            if loc!=x.home or y.id not in self.bearers[n] or x.id in self.bearers[n]:
                continue
            if self.log[n].delta['profession'] not in ('',e.delta['key']):
                continue
            # Учитель передаёт местный обычай вместе с мастерством. Ученик
            # ещё может не принять его или не быть достаточно взрослым.
            if (self.supports_custom(x) and (x.id,y.id) not in self.forgotten
                    and not self.ban(x.id,'hear') and 'voice' not in self.scars.get(y.id,{})):
                self.bearers[n][x.id]=self.record('custom_learn',x.id,y.id,why=self.log[n].why,
                    refs={n:'custom',e.id:'graduation'})

    def apprentice(self,x,y,reason,cause=0):
        # Ученик при первом выборе может последовать примеру соседей.
        # Сохраняем исходный выбор родителя и все проверки начала учёбы.
        if (reason!='first' or y.id in x.parents or not self.local(x,x.home)
            or x.domicile!=x.home or not self.supports_custom(x)):
            return super().apprentice(x,y,reason,cause)
        blocked={k for _,d in self.active_harms(x.id) for k in d.trade}
        for (loc,_,_),rule in self.local_rules.items():
            job=self.log[rule].delta['profession']
            if (loc!=x.home or not job or job==self.profession(y)
                    or x.values['knowledge']+4*x.traits[1]<75):
                continue
            for i in self.bearers[rule]:
                z=self.p[i]
                if (self.profession(z)!=job or z.career.trade in blocked or not self.resident(z,loc)
                        or not self.teacher_ready(x,z) or (x.id,i) in self.forgotten):
                    continue
                n=super().apprentice(x,z,reason,cause)
                if n:
                    self.log[n].refs[rule]='custom'
                    self.log[n].delta.update(other_teacher=y.id,other_job=self.profession(y))
                    if self.stage>=31:
                        self.note_story(self.log[n],rule,self.bearers[rule][i])
                    return n
        return super().apprentice(x,y,reason,cause)
