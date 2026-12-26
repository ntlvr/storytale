"""Мир 32. Угроза, ответ и исполнение — три разных факта.

Человек знает цену, видит противника и помнит свои встречи с ним. Решение
чудовища блефовать доступно проверке, но не участнику разговора. Числа
задают относительную силу доводов и пригодны для последующей настройки.
"""
from engine.model import because
from engine.runtime import YEAR


class Threats:
    def __init__(self,seed,**kw):
        self.called_bluff32 = {}
        self.paid_tribute32 = {}
        super().__init__(seed,**kw)

    def collect_dues(self,d):
        # Мир 23 позволял дракону ещё и заочно брать деньги из провинции
        # без встречи с жителями. У него и у тролля теперь один способ
        # взыскать дань. Обычный сбор податей у правителей не меняется.
        if self.p[d.who].beast not in ('hoard','troll'):
            return super().collect_dues(d)

    def contributor32(self,z,short):
        # Близкий может добавить недостающее только из свободных денег.
        # Самому помощнику оставляем еду и средства на выплату долгов.
        for i in dict.fromkeys([*self.kin(z),*z.friends]):
            h = self.p[i]
            if (self.adult(h) and self.together(z,h) and not self.transformed(h)
                    and z.id not in h.enemies and (i,z.id) not in self.forgotten
                    and (z.id,i) not in self.forgotten and h.traits[1] >= h.traits[2]
                    and self.budget(h) >= short and not h.food):
                return i
        return 0

    def reply32(self,x,z,n,pressure,price=0,ward=0):
        """Возвращает номер решения. Ни платёж, ни освобождение не опережают ответ."""
        brave,loyal,greed,_ = z.traits
        memory = self.called_bluff32.get((z.id,x.id),0)
        # Отдать последние деньги труднее, чем мелочь. Четверть кошелька
        # примерно равна двум делениям смелости. После разоблачённого
        # блефа тот же вымогатель должен чем-то подкрепить свои слова.
        burden = min(30,30*price//max(1,z.money))
        resolve = 17 + 4*brave + 3*greed + burden + 20*bool(memory)
        resolve += 12*(z.odd in ('gold','rebel')) - 10*(z.fear in ('cell','death'))
        help_id = offer = 0
        road = not ward and x.beast == 'troll'
        # За отказ на дороге обычно платят временем. У человека есть
        # обход, кроме того, спешащий на выручку дорожит каждым днём.
        trip = self.trips.get(z.id)
        if road and not (trip and trip.action in ('save','evacuate','ransom')):
            resolve += 8 + 2*price
        # Борьба с постоянной данью — отдельный риск. Смелому и
        # скупому тяжелее терпеть повторные поборы даже при достатке.
        past = self.recent_dues32(x,z) if not road and not ward else []
        resolve += (brave + greed)*len(past)
        cash = z.money >= price
        can_speak = 'voice' not in self.scars.get(z.id,{}) and not self.ban(x.id,'hear')
        if ward:
            if ward in self.kin(z) or ward in z.friends:
                resolve -= 2*loyal + z.values['family']//5
            answer = 'yield' if cash and pressure >= resolve else 'refuse'
        elif cash and pressure >= resolve:
            answer = 'yield'
        elif (road and can_speak and z.intellect >= 6 and not z.service
                and z.taboo != 'truth' and not self.ban(z.id,'lie')
                and not self.wronged.get(x.id,{}).get(z.id)):
            # Настоящий служащий правителя уже прошёл бесплатно. Умный
            # путник может выдать себя за гонца, если способен солгать.
            answer = 'lie'
        elif (not road and not cash and can_speak and pressure+15 >= resolve
                and (help_id := self.contributor32(z,price-z.money))):
            answer = 'help'
        elif ((self.stage<40 or x.beast in ('devil','guardian','lich'))
                and can_speak and price >= 2 and z.money >= (price+1)//2
                and (z.intellect >= 6 or z.career.trade == 'trade')
                and pressure+25 >= resolve):
            answer,offer = 'counter',(price+1)//2
        else:
            # На дороге можно обогнуть заставу. В своём доме человек
            # остаётся перед драконом и рискует попасть к нему в плен.
            answer = 'flee' if road else 'refuse'
        return self.record('threat_reply',z.id,x.id,ward,why=answer,
            refs=because((n,'demand'),(memory,'bluff'),*((i,'paid') for i in past)),pressure=pressure,
            resolve=resolve,price=price,cash=z.money,offer=offer,helper=help_id,
            burden=burden,affordable=cash)

    def spare_friend32(self,x,z):
        h = self.habits30.get(x.id)
        if not h or self.choose_favourite(x,h) != z.id:
            return 0
        # Незнакомцу открывает дорогу общий договор. Для одного любимца
        # важны его собственные прежние услуги и способность к привязанности.
        nature = self.nature32(x)
        if nature.empathy + x.traits[1] + 2*h.people[z.id] >= nature.greed:
            return h.personal.get(z.id,0)
        return 0

    def demand32(self,x,z,price,kind,dest=None,exempt=0,past=()):
        nature = self.nature32(x)
        old = self.dangers[x.id].last
        pressure = self.pressure32(x,z)
        # Возможность исполнить угрозу и готовность это сделать различны.
        # Мягкосердечный зверь может надеяться на один свой вид. Дракон,
        # охраняющий пленного, всё ещё способен драться у себя дома.
        resolve = nature.pride + nature.cruelty + nature.greed - nature.empathy
        # Забитый кошель тролля снижает готовность рисковать за монету.
        # Сам путник этого кошелька не видит.
        if kind == 'toll':
            resolve -= min(12,x.money//self.d.JOB_PAY)
        fire = kind == 'tribute' and 'fire' in nature.methods and nature.cruelty > nature.possess
        method = 'fire' if fire else 'force'
        # Сильного противника опаснее трогать даже злому вымогателю.
        bluff = resolve + pressure//5 < (27 if kind == 'tribute' else 22) or method not in nature.methods
        if self.stage>=40 and x.beast not in ('devil','guardian','lich'):
            bluff=False
        trip = self.trips.get(z.id)
        n = self.record('threat_demand',x.id,z.id,why=kind,
            refs=because((old,'history'),(trip.last if trip else 0,'road'),(exempt,'exemption'),
                         *((i,'paid') for i in past)),
            pressure=pressure,price=price,method=method,bluff=bluff,
            resolve=resolve,dest=dest,cash=z.money)
        m = self.reply32(x,z,n,pressure,price)
        return n,self.log[m]

    def paid32(self,x,z,n,reply):
        """Возвращает фактический платёж или причину, по которой его нет."""
        a = reply.id
        price = reply.delta['price']
        if reply.why == 'counter':
            nature = self.nature32(x)
            price = reply.delta['offer']
            # Чем горделивее и жаднее зверь, тем обиднее половина цены.
            accept = nature.greed + nature.pride <= 6 + nature.empathy
            a = self.record('beast_bargain',x.id,z.id,why='accept' if accept else 'reject',
                            refs={a:'reply'},offer=price)
            if not accept:
                return 0,a
        elif reply.why == 'help':
            h = self.p[reply.delta['helper']]
            amount = price-z.money
            a = self.record('tribute_help',h.id,z.id,x.id,why='shortage',
                            refs={a:'reply'},amount=amount,available=self.budget(h))
            self._move_cash(h,z,a,amount)
            self.debts29[z.id][h.id] = a
            self.feel(z.id,h.id,'gratitude',30,a)
        elif reply.why != 'yield':
            return 0,a
        reason = self.log[n].why
        m = self.danger(x,reason,z.id,source=a,amount=price,doubled=False)
        self.log[m].refs.setdefault(n,'demand')
        self._move_cash(z,x,m,price)
        if reason=='tribute':
            self.paid_tribute32[x.id,z.id] = self.recent_dues32(x,z) + [m]
        return price,m

    def recent_dues32(self,x,z):
        return [i for i in self.paid_tribute32.get((x.id,z.id),())
                if self.day-self.log[i].day <= 8*YEAR][-3:]

    def expose32(self,x,z,n,m):
        if not self.log[n].delta['bluff']:
            return False
        self.called_bluff32[z.id,x.id] = self.record('threat_exposed',z.id,x.id,
            why=self.log[n].why,refs={n:'demand',m:'refusal'})
        return True

    def toll32(self,x,z,dest):
        # Путник уже вышел в путь. На первом шаге он ещё в родном месте,
        # на следующих — на той же переправе, что тролль. together здесь
        # неверен, так как намеренно исключает людей на дороге.
        if (not self.local(x,z.home) or not z.alive or z.prisoner
                or x.id in self.stone or z.id in self.stone or self.peace(x)):
            return 0
        toll = self.dangers[x.id].level
        if proof := self.spare_friend32(x,z):
            self.record('threat_spared',x.id,z.id,why='toll',
                        refs={proof:'memory'},dest=dest,price=toll)
            return 0
        n,r = self.demand32(x,z,toll,'toll',dest)
        paid,m = self.paid32(x,z,n,r)
        if paid:
            return 0
        if r.why == 'lie':
            # Знание придворных манер помогает сойти за гонца. Пойманному
            # на лжи тролль перестанет верить и при обычном обмене дарами.
            skill = z.intellect + z.charm//4 + min(5,z.skills[2])
            nature = self.nature32(x)
            doubt = nature.empathy + nature.territory + 3
            passed = skill >= doubt
            m = self.record('toll_lie',z.id,x.id,why='passed' if passed else 'caught',
                            refs={r.id:'reply'},skill=skill,doubt=doubt,dest=dest)
            if passed:
                return 0
            self.wronged[x.id][z.id] = m
        if self.expose32(x,z,n,m):
            return 0
        # Неплательщик действительно теряет дни пути. За спор на заставе
        # после разоблачения — ещё день. Время использует Travel.next_leg.
        delay = 5 + toll + int(r.why == 'lie')
        a = self.danger(x,'detour',z.id,source=m,days=delay)
        self.called_bluff32.pop((z.id,x.id),None)
        self.log[a].refs.setdefault(n,'demand')
        return delay

    def tribute32(self,x):
        if (not self.local(x,x.home) or x.id not in self.dangers
                or x.home in self.tribute_free or self.peace(x)):
            return
        residents = [self.p[i] for i in self.targets(x.home) if self.adult(self.p[i])
                     and self.together(x,self.p[i]) and not self.transformed(self.p[i])]
        z = max(residents,key=lambda h:h.money,default=None)
        if not z:
            return
        exempt = 0
        if proof := self.spare_friend32(x,z):
            other = max((h for h in residents if h.id != z.id),key=lambda h:h.money,default=None)
            exempt = self.record('threat_spared',x.id,z.id,other.id if other else 0,
                                 why='tribute',refs={proof:'memory'})
            if not other:
                return
            z = other
        # Дракон чует богатый двор, но точного остатка в кошельке не знает.
        # Просит больше по мере роста собственной силы и жадности.
        nature = self.nature32(x)
        price = self.d.JOB_PAY * (4 + 4*self.dangers[x.id].level + nature.greed)
        # Раз уже отдавали без боя, можно потребовать больше. Память
        # относится к этому двору, не ко всему селению и не к наследникам.
        past = self.recent_dues32(x,z)
        price += len(past)*price//2
        n,r = self.demand32(x,z,price,'tribute',exempt=exempt,past=past)
        paid,m = self.paid32(x,z,n,r)
        if paid or self.expose32(x,z,n,m):
            return
        # Прежняя эпическая цель освобождения от дани возникает и после
        # нападения. Уплата с нулевой суммой в журнал не попадает.
        method = self.log[n].delta['method']
        a = self.record('threat_carried',x.id,z.id,why=method,refs={n:'demand',m:'refusal'})
        win = self.assault32(x,z,a,method=method)
        if not win:
            return
        self.last_tithe = a
        self.called_bluff32.pop((z.id,x.id),None)
        if (method != 'force' or self.log[win].a != x.id or not self.together(x,z)
                or self.ruler(z.id) or self.guarding(z) or self.guarding(x)
                or self.peace(x) or x.home in self.tribute_free):
            return
        # Забирает проигравшего должника, не произвольного бедняка.
        # Остальная жизнь пленника идёт по общим правилам плена.
        b = self.record('blood_demand',x.id,z.id,why='tribute',
                        refs={n:'origin',win:'result'},place=x.home)
        c = self.record('capture',x.id,z.id,why='tribute',refs={b:'cause'},prisoner=z.id)
        self.captive(x,z,c)
