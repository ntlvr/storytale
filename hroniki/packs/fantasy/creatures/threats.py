"""Угроза, ответ и исполнение — три разных факта.

Дракон собирает дань с богатейшего двора, тролль берёт плату у моста. Само
чудовище не торгуется, не врёт и не берёт заложников заранее (правило PV
2026-12-26): называет цену и исполняет угрозу. Разнообразие здесь у ЛЮДЕЙ:
каждый отвечает по кошельку, отваге, уму, ремеслу, вещам при себе и опыту.

Цикл: tribute32 / toll32 -> demand32 (угроза) -> reasons32 (доводы) ->
answers.answer (выбор) -> событие threat_reply -> исполнение ответа ->
answers.lesson (чему научился). Бой — nature32.assault, переезд —
palace43.relocate, действие вещи — matter.apply.
"""
from ..people.skills import skilled
from engine.model import because
from engine.runtime import YEAR, SEASON
from ..things.shields import DISABLED

# Свет, зеркало и шум пугают только уязвимых. Итог, как у щита,
# проверяем по состоянию зверя, а не по факту применения.
REPEL = DISABLED + ('light','noise','mirror')

SCENT = 14         # нюх на спрятанное золото: ум + хитрость против этой черты и жадности зверя


class Threats:
    def __init__(self,seed,**kw):
        self.paid_tribute = {}
        self.bridge_dues = {}  # отдельная память путника, не повышает дань
        super().__init__(seed,**kw)

    def collect_dues(self,d):
        """Обычные подати. Существо с кладом (hoard) и сборщик у моста берут
        своё при встрече, заочно деньги к ним не приходят."""
        x = self.p[d.who]
        if not x.beast or 'coin' not in self.nature32(x).methods:
            return super().collect_dues(d)

    def contributor(self,z,short):
        """Кто из близких добавит недостающее. Самому помощнику остаются еда
        и средства на выплату долгов."""
        for i in dict.fromkeys([*self.kin(z),*z.friends]):
            h = self.p[i]
            if (self.adult(h) and self.together(z,h) and not self.transformed(h)
                    and z.id not in h.enemies and (i,z.id) not in self.forgotten
                    and (z.id,i) not in self.forgotten and h.traits[1] >= h.traits[2]
                    and self.budget(h) >= short and not h.food):
                return i
        return 0

    # ---------- Что человек может ответить ----------
    def weapon(self,x,z):
        """Чем z может пронять зверя: вещь при себе, чьё свойство обезвреживает
        (guard41.DISABLED) и в чью силу z верит. Выход: (вещь, свойство) или None."""
        for t in self.held.get(z.id,{}).values():
            if t.kind in ('body','hex','purse','graft') or t.hidden or t.ready>self.day or not self.usable(t):
                continue
            for k in t.props:
                if k in REPEL and k not in self.without40 and self.belief(z,k,'threat',self.works41(x,k),'fear')[0]:
                    return t,k

    def allies32(self,x,z):
        """Кто встанет рядом: свои и смелые соседи, у кого есть что терять.
        Не больше четырёх: дальше в драке только мешают друг другу."""
        rows=[]
        for i in self.targets(z.home):
            h=self.p[i]
            if (i==z.id or not self.adult(h) or not self.together(z,h) or self.transformed(h) or i in self.stone
                    or z.id in h.enemies or i in z.enemies or self.ban(i,'attack')):
                continue
            close=i in self.kin(z) or i in z.friends
            will=2*h.traits[0]+6*close+z.leadership//12+3*(i in self.prey(x))
            if will>=16:
                rows.append((will,i))
        return [self.p[i] for _,i in sorted(rows,reverse=True)[:4]]

    def prey(self,x):
        """Кто уже платил этому зверю за последние восемь лет."""
        return {i for (b,i),rows in self.paid_tribute.items() if b==x.id and self.day-self.log[rows[-1]].day<=8*YEAR}

    def refuge32(self,z):
        """Куда бежать от дани: соседнее село без своего чудовища."""
        if not self.free43(z) or self.ruler(z.id) or z.service or z.odd=='home' or self.guarding(z):
            return 0
        lairs={self.p[i].home for i in self.dangers if self.p[i].alive}
        return max((b for b in self.s[z.home].links if self.s[b].people and b not in lairs and b not in self.banned[z.id]),
                   key=lambda b:(self.living(b),-b),default=0)

    def scapegoat(self,x,z):
        """На кого показать вместо себя: личный враг с деньгами, а бессовестный
        покажет на любого чужого."""
        rows=[self.p[i] for i in self.targets(z.home) if i!=z.id and self.adult(self.p[i])
              and self.together(x,self.p[i]) and not self.transformed(self.p[i])
              and i not in self.kin(z) and i not in z.friends and self.p[i].money>=self.d.JOB_PAY
              and (i in z.enemies or z.traits[1]<=3)]
        return max(rows,key=lambda h:(h.id in z.enemies,h.money),default=None)

    def guide32(self,z):
        """У самого моста можно позвать знакомого, который знает тропу.
        Путник уже числится в пути, поэтому проверяем присутствие проводника
        в месте выхода. Память о долге и родстве — как при просьбе о вещи."""
        for i in dict.fromkeys([*self.kin(z),*z.friends,*self.targets(z.home)]):
            h=self.p[i]
            if (h is not z and self.local(h,z.home) and self.adult(h) and skilled(h,'path')
                    and i not in self.stone and not self.active40(i,'sleep') and h.blocked<=self.t
                    and i not in z.enemies and z.id not in h.enemies
                    and (i,z.id) not in self.forgotten and (z.id,i) not in self.forgotten
                    and (self.debt34(i,z.id) or h.traits[1]>=h.traits[2] and (i in self.kin(z) or i in z.friends))):
                return h

    def hide32(self,x,z,r):
        """Спрятаться самому. В отличие от обмана зверю не нужно ничего
        говорить. За ожидание платят днями, за провал у двора — нападением."""
        nature=self.nature32(x)
        # Ум и знание троп против чутья и охраны территории.
        skill=z.intellect+z.career.rank//12*skilled(z,'path')+z.traits[1]//2
        watch=nature.territory+nature.greed//2
        delay=max(1,watch-z.intellect//2)
        ok=skill>=watch
        cause=self.record('threat_hide',z.id,x.id,why='passed' if ok else 'caught',
                          refs={r.id:'reply'},skill=skill,watch=watch,days=delay)
        demand=next(n for n,role in r.refs.items() if role=='demand')
        self.lesson(z,self.log[demand].why,'hide',ok)
        return ok,cause,delay

    def reasons32(self,x,z,pressure,price,kind,past):
        """Доводы за каждый ответ. Очки сравнимы между собой: 40 — обычная охота
        к делу, 34 — размах нрава (answers.SWAY). Недоступный ответ — None.
        pressure 0..100 — насколько зверь сильнее на вид."""
        brave,loyal,greed,_ = z.traits
        road = kind=='toll'
        trip = self.trips.get(z.id)
        hurry = bool(trip and trip.action in ('save','evacuate','ransom'))
        # Отдать последние деньги труднее, чем мелочь: до 30 очков.
        # Незаметная в кошельке пошлина может стоить половины смены.
        # Сравниваем с остатком после обязательств и недавними платежами
        # именно у этого моста. Для дани уже растёт сама цена.
        spent=sum(self.log[n].delta.get('amount',0) for n in past) if road else 0
        burden=min(30,30*price//max(1,self.budget(z)))
        if road:
            burden+=min(30,30*(price+spent)//self.d.JOB_PAY)
        dread = (pressure-50)//3+8*(z.fear in ('cell','death','creature'))
        speaks = 'voice' not in self.scars.get(z.id,{}) and not self.ban(x.id,'hear')
        liar = speaks and z.taboo!='truth' and not self.ban(z.id,'lie')
        fights = not self.ban(z.id,'attack') and not z.simple
        wise = z.intellect
        tool = self.weapon(x,z)
        rows = dict(
            # Каждая прошлая уплата злит: терпение тает.
            pay=40+dread-burden-3*greed-5*len(past)+10*hurry if z.money>=price else None,
            fight=6+5*brave-dread+12*(z.odd in ('gold','rebel')) if fights else None,
            use=30+2*wise if tool else None,
            lie=10+3*wise+z.charm//12 if liar and not self.wronged.get(x.id,{}).get(z.id) else None)
        scout=skilled(z,'path')
        # Нетерпеливому спасателю нельзя ждать. За двор прячутся
        # опасливые, а у дороги ещё и те, кто знает лес.
        if not hurry and not self.ban(z.id,'stealth') and not self.guarding(z):
            rows['hide']=12+2*wise+2*(9-brave)+8*scout+dread//2
        if road:
            guide=self.guide32(z) if speaks else None
            if guide:
                rows['guide']=38+2*loyal+guide.career.rank//12-14*hurry
            # Не опаснее идти в обход оттого, что потребовали больше.
            # Страх и дорогая пошлина прибавляют доводов за обход.
            # Время обхода — прежние 5 дней плюс уровень заставы.
            # Умелый идёт вдвое быстрее. Цену времени сравниваем с
            # ценой денег в тех же очках, что и прежняя спешка (14).
            days=5+price
            rows.update(detour=30+burden//2-14*hurry-(days if scout else 2*days)+dread//2,
                        sneak=14+2*wise+14*scout+2*greed if not self.ban(z.id,'stealth') else None)
        else:
            h = self.contributor(z,price-z.money) if z.money<price else 0
            rows.update(help=48+dread+2*loyal if h and speaks else None,
                        flee=26+z.values['freedom']//5+dread+4*len(past) if self.refuge32(z) else None,
                        band=8+z.leadership//4+3*brave+6*len(self.allies32(x,z)) if speaks and fights and self.allies32(x,z) else None,
                        betray=20+2*greed-4*loyal+dread if speaks and self.scapegoat(x,z) else None)
        return rows

    def reply32(self,x,z,n,pressure,price=0,ward=0,past=()):
        """Ответ человека. Выход: номер события threat_reply; его исполняют
        toll32, tribute32 и nature32.rescue (ward — чужой пленник, за
        которого просит само чудовище: там только «отдать» или «нет»)."""
        if ward:
            brave,loyal,greed,_ = z.traits
            resolve = 17+4*brave+3*greed+min(30,30*price//max(1,z.money))
            if ward in self.kin(z) or ward in z.friends:
                resolve -= 2*loyal+z.values['family']//5
            why = 'pay' if z.money>=price and pressure>=resolve else 'fight'
            rows,kind = {},'ward'
        else:
            kind = self.log[n].why
            rows = self.reasons32(x,z,pressure,price,kind,past)
            why = self.answer(z,kind,rows) or 'refuse'
        tool = self.weapon(x,z) if why=='use' else None
        return self.record('threat_reply',z.id,x.id,ward,why=why,
            refs=because((n,'demand'),(tool[0].last if tool else 0,'item'),*((i,'paid') for i in past)),
            pressure=pressure,price=price,cash=z.money,affordable=z.money>=price,
            helper=self.contributor(z,price-z.money) if why=='help' else 0,
            values={k:v for k,v in rows.items() if v is not None})

    # ---------- Требование и уплата ----------
    def spare_friend(self,x,z):
        """Любимца зверь пропускает даром. Важны его прежние услуги и
        способность зверя к привязанности. Выход: событие-услуга или 0."""
        h = self.habits30.get(x.id)
        if not h or self.choose_favourite(x,h) != z.id:
            return 0
        nature = self.nature32(x)
        if nature.empathy + x.traits[1] + 2*h.people[z.id] >= nature.greed:
            return h.personal.get(z.id,0)
        return 0

    def demand32(self,x,z,price,kind,dest=None,exempt=0,past=(),named=0):
        """Угроза и ответ. named — кто показал на z (ответ betray)."""
        nature = self.nature32(x)
        old = self.dangers[x.id].last
        pressure = self.pressure32(x,z)
        # Чем зверь накажет: огнём, если дышит им и жестокости в нём больше,
        # чем желания обладать (сгоревшее уже не заберёшь).
        method = 'fire' if kind=='tribute' and 'fire' in nature.methods and nature.cruelty>nature.possess else 'force'
        trip = self.trips.get(z.id)
        n = self.record('threat_demand',x.id,z.id,why=kind,
            refs=because((old,'history'),(trip.last if trip else 0,'road'),(exempt,'exemption'),(named,'pointed' if named and self.log[named].kind=='betrayal32' else 'passed_by'),
                         *((i,'paid') for i in past)),
            pressure=pressure,price=price,method=method,dest=dest,cash=z.money)
        return n,self.log[self.reply32(x,z,n,pressure,price,past=past)]

    def take32(self,x,z,n,cause,price):
        """Деньги переходят к зверю. Выход: событие уплаты."""
        kind = self.log[n].why
        m = self.danger(x,kind,z.id,source=cause,amount=price,doubled=False)
        self.log[m].refs.setdefault(n,'demand')
        self._move_cash(z,x,m,price)
        if kind=='tribute':
            self.paid_tribute[x.id,z.id] = self.recent_dues(x,z)+[m]
        elif kind=='toll':
            self.bridge_dues[x.id,z.id]=self.recent_bridge(x,z)+[m]
        return m

    def accuse_betrayer(self,h,z,m):
        """h узнал, что z навёл на него зверя (событие m). Обида 75 — та же,
        что за грабёж и обман (bonds.remember), она делает z врагом. Раньше
        стояло 60, ниже порога вражды 70, и донос ничего доносчику не стоил.
        Гневный и смелый идёт дальше: цель мстить, условие как у жертвы
        оборотня (binding._wolf_answers), сила желания 37+5*гнев как за
        убийство близкого (tidings). Дальше общие правила: поединок,
        жалоба правителю или отказ от мести. Зовёт levy."""
        self.feel(h.id,z.id,'hatred',75,m)
        if (h.traits[3]+h.traits[0]>=11 and h.odd!='mercy'
                and not any(g.key=='avenge' and g.b==z.id and not (g.end or g.cancelled) for g in h.goals)):
            self.aim(h,'avenge',z.id,h.id,m,37+5*h.traits[3])

    def recent_bridge(self,x,z):
        # За год одной и той же дорогой ездят на работу и обратно.
        # Дань и плата за проход — разные счета даже у одного хозяина.
        return [i for i in self.bridge_dues.get((x.id,z.id),()) if self.day-self.log[i].day<=YEAR]

    def recent_dues(self,x,z):
        return [i for i in self.paid_tribute.get((x.id,z.id),())
                if self.day-self.log[i].day <= 8*YEAR][-3:]

    def wield(self,x,z,r):
        """z пускает вещь в ход. Выход: (подействовало, событие)."""
        t,k = self.weapon(x,z)
        m = self.record('item_use',z.id,x.id,why='defend',refs={r.id:'reply',t.last:'custody'},
                        carrier=t.origin,property=k)
        t.ready=self.day+SEASON
        hit = self.apply(z,x,k,m,'touch',t)
        ok = bool(hit and self.disabled(x.id))
        self.lesson41(z,k,'threat',ok,hit or m)
        return ok,hit or m

    # ---------- У моста ----------
    def toll32(self,x,z,dest):
        """Плата за проход. Выход: сколько дней пути потеряно (их прибавит
        Travel.next_leg). together здесь неверен: путник уже в дороге."""
        if (not self.local(x,z.home) or not z.alive or z.prisoner
                or x.id in self.stone or z.id in self.stone or self.peace(x)):
            return 0
        toll = self.dangers[x.id].level
        if proof := self.spare_friend(x,z):
            self.record('threat_spared',x.id,z.id,why='toll',refs={proof:'memory'},dest=dest,price=toll)
            return 0
        n,r = self.demand32(x,z,toll,'toll',dest,past=self.recent_bridge(x,z))
        delay = 5+toll                # обход без разведчика
        m = r.id
        if r.why=='pay':
            self.take32(x,z,n,r.id,toll)
            return 0
        if r.why=='guide':
            h=self.guide32(z)
            debt=self.debt34(h.id,z.id)
            # По знакомой тропе тот же половинный обход, что у разведчика.
            delay=(delay+1)//2
            m=self.record('toll_guide',h.id,z.id,x.id,why='debt' if debt else 'friend',
                          refs=because((r.id,'reply'),(debt,'obligation')),days=delay,dest=dest)
            if debt:
                self.debts29[h.id].pop(z.id,None)
            h.blocked=self.t+1
            self.lesson(z,'toll','guide',True)
            return delay
        if r.why=='hide':
            ok,m,wait=self.hide32(x,z,r)
            if ok:
                return wait
            delay+=wait
        elif r.why=='use':
            ok,m = self.wield(x,z,r)
            self.lesson(z,'toll','use',ok)
            if ok:
                return 0
        elif r.why in ('lie','sneak'):
            # Соврать помогают ум, обаяние и придворные манеры, а прокрасться —
            # ум и знание местности. Против них чутьё и привязанность к месту.
            nature = self.nature32(x)
            if r.why=='lie':
                skill,doubt = z.intellect+z.charm//4+min(5,z.skills[2]),nature.empathy+nature.territory+3
            else:
                skill = z.intellect+z.traits[0]//2+z.career.rank//12*(skilled(z,'path'))
                doubt = nature.territory
            passed = skill>=doubt
            m = self.record('toll_lie' if r.why=='lie' else 'toll_sneak',z.id,x.id,why='passed' if passed else 'caught',
                            refs={r.id:'reply'},skill=skill,doubt=doubt,dest=dest)
            self.lesson(z,'toll',r.why,passed)
            if passed:
                return 0
            delay += 1
            if r.why=='lie':
                self.wronged[x.id][z.id] = m
        elif r.why=='fight':
            win = self.assault(x,z,m,road=True)
            if win:
                won = self.log[win].a==z.id
                self.lesson(z,'toll','fight',won)
                if won:
                    return 0
                m = win
                if not z.alive:
                    return delay
        elif skilled(z,'path'):
            delay = (delay+1)//2      # знает тропу
        a = self.danger(x,'detour',z.id,source=m,days=delay)
        self.log[a].refs.setdefault(n,'demand')
        return delay

    # ---------- Дань ----------
    def tribute32(self,x):
        """Раз в свой срок зверь идёт к самому богатому двору села."""
        if (not self.local(x,x.home) or x.id not in self.dangers
                or x.home in self.tribute_free or self.peace(x)):
            return
        residents = [self.p[i] for i in self.targets(x.home) if self.adult(self.p[i])
                     and self.together(x,self.p[i]) and not self.transformed(self.p[i])]
        z = max(residents,key=lambda h:h.money,default=None)
        if not z:
            return
        exempt = 0
        if proof := self.spare_friend(x,z):
            other = max((h for h in residents if h.id != z.id),key=lambda h:h.money,default=None)
            exempt = self.record('threat_spared',x.id,z.id,other.id if other else 0,
                                 why='tribute',refs={proof:'memory'})
            if not other:
                return
            z = other
        nature = self.nature32(x)
        # Просит больше по мере роста собственной силы и жадности.
        price = self.d.JOB_PAY*(4+4*self.dangers[x.id].level+nature.greed)
        named,asked = 0,set()
        while z:
            asked.add(z.id)
            z,named = self.levy(x,z,price,exempt,named,asked)
            exempt = 0

    def next_yard(self,x,price,asked):
        """Двор пуст или хозяин провёл зверя: тот идёт к следующему богатому
        двору, а не улетает ни с чем. Поэтому прятаться, бежать и врать
        можно, но расплачивается за это сосед. Берём только тех, кому дань
        по карману (богатый двор зверь чует, см. SCENT), и каждого
        один раз за приход. Зовёт levy. Выход: житель или None."""
        if not self.local(x,x.home) or x.id not in self.dangers or self.peace(x):
            return None
        rows=[self.p[i] for i in self.targets(x.home) if i not in asked and self.p[i].money>=price
              and self.adult(self.p[i]) and self.together(x,self.p[i]) and not self.transformed(self.p[i])
              and not self.spare_friend(x,self.p[i])]
        return max(rows,key=lambda h:(h.money,h.id),default=None)

    def levy(self,x,z,price,exempt,named,asked):
        """Одно требование к одному двору. named — почему пришли именно сюда:
        донос (betrayal32) или сосед, который ушёл от дани. Выход: (следующий
        двор, событие) или (None, 0), если зверь получил своё либо дрался."""
        base = price
        past = self.recent_dues(x,z)
        # Раз уже отдавали без боя, можно потребовать больше.
        price += len(past)*price//2
        n,r = self.demand32(x,z,price,'tribute',exempt=exempt,past=past,named=named)
        cause,method,band = r.id,self.log[n].delta['method'],[]
        if r.why=='pay':
            self.take32(x,z,n,r.id,price)
            return None,0
        if r.why=='help':
            h = self.p[r.delta['helper']]
            amount = price-z.money
            a = self.record('tribute_help',h.id,z.id,x.id,why='shortage',refs={r.id:'reply'},
                            amount=amount,available=self.budget(h))
            self._move_cash(h,z,a,amount)
            self.debts29[z.id][h.id] = a
            self.feel(z.id,h.id,'gratitude',30,a)
            self.take32(x,z,n,a,price)
            return None,0
        if r.why=='flee':
            loc,dest = z.home,self.refuge32(z)
            self.left[loc].append((self.day,dest,self.relocate(z,dest,'dread',r.id)))
            self.lesson(z,'tribute','flee',True)
            return self.next_yard(x,base,asked),r.id
        if r.why=='hide':
            ok,cause,_=self.hide32(x,z,r)
            if ok:
                z.blocked=max(z.blocked,self.t+1)
                return self.next_yard(x,base,asked),cause
        elif r.why=='use':
            ok,cause = self.wield(x,z,r)
            self.lesson(z,'tribute','use',ok)
            if ok:
                return None,0
        elif r.why=='lie':
            # Дракон чует богатый двор, но точного остатка не знает.
            nature = self.nature32(x)
            skill,doubt = z.intellect+z.charm//6,SCENT+nature.greed//2
            passed = skill>=doubt
            cause = self.record('hoard_lie',z.id,x.id,why='passed' if passed else 'caught',
                                refs={r.id:'reply'},skill=skill,doubt=doubt)
            self.lesson(z,'tribute','lie',passed)
            if passed:
                return self.next_yard(x,base,asked),cause
            self.wronged[x.id][z.id] = cause
        elif r.why=='betray':
            h = self.scapegoat(x,z)
            m = self.record('betrayal32',z.id,h.id,x.id,why='tribute',refs={r.id:'reply'})
            self.accuse_betrayer(h,z,m)
            if named and self.log[named].kind=='betrayal32':
                # Второй подряд донос зверь слушать не станет.
                cause = m
            else:
                return h,m
        elif r.why=='band':
            band = self.allies32(x,z)
        self.last_tithe = a = self.record('threat_carried',x.id,z.id,why=method,refs={n:'demand',cause:'refusal'})
        win = self.assault(x,z,a,method=method,band=band)
        if win:
            if r.why not in ('hide','use','lie'):
                self.lesson(z,'tribute',r.why,self.log[win].a!=x.id)
        if (not win or method!='force' or self.log[win].a!=x.id or not self.together(x,z)
                or self.ruler(z.id) or self.guarding(z) or self.guarding(x)
                or self.peace(x) or x.home in self.tribute_free):
            return None,0
        # Это плен после выигранного боя над самим противником.
        # Ни третьего лица, ни требования за его освобождение нет.
        b = self.record('blood_demand',x.id,z.id,why='tribute',
                        refs={n:'origin',win:'result'},place=x.home)
        c = self.record('capture',x.id,z.id,why='tribute',refs={b:'cause'},prisoner=z.id)
        self.captive(x,z,c)
        return None,0
