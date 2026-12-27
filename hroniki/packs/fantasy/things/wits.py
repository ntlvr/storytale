"""Мир 41. Человек выбирает вещь по тому, что он о ней ДУМАЕТ.

Зачем модуль. В Мире 40 средство бралось по списку «чувство → свойства»
(properties40.WANTS), польза от этой беды не проверялась. Маг боялся
тролля из другого селения и морозил собственное поле. Теперь у каждого решения
есть план: что именно изменится, против кого и почему человек в это верит.

Цикл данных:
  событие мира → matter.after_record / notice → want40 (повод и виновник)
  → раз в месяц resolve40 → plans (что вообще можно сделать этой вещью)
  → belief (верит ли в это ИМЕННО этот человек) → choose41 → perform41
  → lesson41 (сработало или нет, человек и свидетели запоминают).

Правда и вера разделены:
  works41 / GUARDS из things/shields.py — как устроен мир, житель её не видит;
  belief — что думает житель. Ошибка возможна и всегда записана: поле
  `basis` говорит, откуда вера, `truth` нужен только проверке (test_world41,
  verify), решения его не читают.

Ум — прежняя шкала Resident.intellect 1..10 (base/mind.py), второй шкалы нет
(просьба PV 2026-12-26: знание свойств вещей привязать к интеллекту).
"""
from collections import Counter, defaultdict
from zlib import crc32
from engine.model import because
from engine.runtime import YEAR, SEASON
from ..creatures.kinds import has
from .properties import WANTS, SELF, NATIVE, DRAW, P
from .shields import GUARDS, NATURE, SPECIES_BLOW

# Чем можно прямо подействовать на противника. Остальные свойства меняют место
# или самого владельца, и «ударить» ими нельзя.
STRIKE = ('sleep','poison','sticky','fear','sharp','cold','force','light','noise','mirror')
# Народные заблуждения при мести: кажется, что ударит по обидчику, а гниёт
# общий амбар (effects40.expose, ветка rot).
FOLK_STRIKE = ('rot','noise','light')
# Вещи, которые нельзя взять в руки и направить. Чары и кошелёк действуют
# сами, целиться собственным проклятием человек не умеет.
NOT_TOOLS = {'hex','purse','beast'}
MOVABLE = {'item','price','portion','grain','organ','gear','wonder'}   # wonder есть только с Мира 43
# Ремесло → свойства, про которые мастер ЗНАЕТ, а не догадывается.
# Порог CRAFT_RANK=25: примерно подмастерье, у новичков такого знания нет.
CRAFT_RANK = 25
CRAFT = dict(
    magic=tuple(P), medicine=('heal','poison','sleep','rot'),
    forging=('sharp','force','warm','cold','mirror'),
    hunting=('sleep','poison','blood','light','noise','sharp','fear','sticky','lure'),
    trade=('gold','lure'), song=('noise','lure'), guard=('sharp','force','ward'),
    scout=('veil','flight','light'), food=('cold','rot','warm','nourish'), letters=('truth','forget','mirror'))
# Плата дьяволу, которую вернуть нельзя (тот же список в purpose40.return40):
# красть её ради близкого бессмысленно.
FOREVER = ('child_years','lineage','craft','estrangement')
# Что исправляет какое несчастье близкого или своё.
MENDS = dict(wound=('heal',), sleep=('noise','warm','heal'), cold=('warm',),
             bound=('sharp','force','ward'), forgotten=('truth',))


class Wits:
    def __init__(self,*a,**kw):
        self.lore41=defaultdict(dict)   # житель -> {(свойство, против чего): (помогает?, событие)}
        self.hopes={}                 # житель -> [(свойство, природа удара, решение, до какого дня)]
        self.cool={}                  # (житель, вещь) -> день, раньше которого не повторяет
        self.tries41=Counter()          # (житель, противник, план) -> сколько раз уже было
        self.errands={}               # путник -> отложенное решение, см. land
        self.tally=Counter()          # счётчики для отчёта, на мир не влияют
        super().__init__(*a,**kw)

    # ---------- Правда мира ----------
    def works41(self,z,k):
        """Подействует ли свойство k на существо z, если направить его прямо.
        Те же условия, что проверит effects40.expose, плюс то, что от эффекта
        z действительно теряет ход (guard41.disabled). Возвращает bool."""
        beast=z.beast
        if k in ('sleep','poison','light','noise','mirror'):
            if k in ('light','noise','mirror') and not beast:
                return False
            return bool(self.weak(z,k))
        if k=='sticky':
            return 'flight' not in NATIVE.get(beast,())
        if k=='fear':
            return not has(z,'fearless')
        if k=='cold':
            return not has(z,'warmless')
        if k=='sharp':
            return not has(z,'bodiless')
        if k=='force':
            weapon=None if beast else z.equipment.get('weapon')
            return bool(weapon and not weapon.lot)
        return False

    # ---------- Вера ----------
    def guess41(self,i,k,topic):
        """Число 0..1, постоянное для человека, свойства и беды. Берётся из
        контрольной суммы, а не из общего генератора, чтобы раздумья одного
        жителя не сдвигали случайность всего остального мира."""
        return crc32(f'{self.seed}/{i}/{k}/{topic}'.encode())/2**32

    def belief(self,x,k,topic,truth,goal):
        """Верит ли x, что k поможет против topic.
        Выход: (верит, откуда, событие-основание, от кого услышал).
        Порядок: своё пережитое, ремесло, рассказ близкого, догадка ума."""
        own=self.lore41[x.id].get((k,topic))
        if own:
            return own[0],'seen',own[1],0
        if x.career.rank>=CRAFT_RANK and k in CRAFT.get(x.career.trade,()):
            return truth,'craft',0,0
        # Спросить можно того, кто рядом, кого помнишь и кто может говорить.
        for j in dict.fromkeys((*x.friends,*self.kin(x))):
            tale=self.lore41[j].get((k,topic)) if j in self.lore41 else None
            if (tale and (x.id,j) not in self.forgotten and 'voice' not in self.scars.get(j,{})
                    and self.together(x,self.p[j])):
                return tale[0],'told',tale[1],j
        q=self.guess41(x.id,k,topic)
        if truth:
            # Догадаться о настоящей пользе: ум 1 — 32%, ум 5 — 60%, ум 10 — 95%.
            return q<.25+.07*x.intellect,'guess',0,0
        # Поверить в бесполезное: ум 1 — 54%, ум 5 — 30%, ум 10 — 0. И только
        # если на слух похоже на правду, то есть стоит в списке WANTS.
        return k in WANTS[goal] and q<.06*(10-x.intellect),'guess',0,0

    def lesson41(self,x,k,topic,ok,n):
        """Итог применения запоминают участник и взрослые свидетели.
        n — событие, которое все видели. Запись `learned` появляется, только
        когда участник ошибался или узнал новое, иначе журнал распухнет."""
        old=self.lore41[x.id].get((k,topic))
        self.lore41[x.id][k,topic]=ok,n
        if not old or old[0]!=ok:
            m=self.record('learned',x.id,self.log[n].b,why=k,refs={n:'outcome'},works=ok,topic=topic)
            self.lore41[x.id][k,topic]=ok,m
        for j in self.targets(self.log[n].loc):
            if j!=x.id and (k,topic) not in self.lore41[j]:
                y=self.p[j]
                if self.adult(y) and self.present(j) and j not in self.stone:
                    self.lore41[j][k,topic]=ok,n

    # ---------- Повод ----------
    def want40(self,x,goal,target,origin,thing=None):
        """Повод приходит из matter/purpose40. Здесь отсекается чувство,
        направленное не туда, и беда, которой нет."""
        if not x or x.beast:
            return
        z=self.p.get(target)
        if goal=='envy' and z and (x.spouse==target or target in x.children or target in x.parents) \
                and z.home==x.home and target not in x.enemies:
            # Кошелёк семьи общий, завидовать ему странно.
            self.tally['семейная зависть']+=1
            return
        if goal=='love' and not thing and z and not self.need41(z,x):
            return
        super().want40(x,goal,target,origin,thing)

    def need41(self,z,x):
        """Какое несчастье у близкого z сейчас. Пустая строка — помощь не нужна."""
        if z.hurt and self.t-self.log[z.hurt].t<8:
            return 'wound'
        if self.active40(z.id,'sleep'):
            return 'sleep'
        if self.active40(z.id,'cold'):
            return 'cold'
        if self.active40(z.id,'sticky'):
            return 'bound'
        if (z.id,x.id) in self.forgotten:
            return 'forgotten'
        return ''

    def blow41(self,e,z):
        """Чего именно боится человек: природа удара (guard41.GUARDS)."""
        if e.kind=='peril' and e.why in NATURE:
            return NATURE[e.why]
        if z and z.beast:
            return SPECIES_BLOW.get(z.beast,'claws')
        return 'blade'

    # ---------- Планы ----------
    def plans(self,x,goal,z,e,t):
        """Что x может сделать вещью t. Отдаёт строки
        (план, свойство, против чего, правда ли поможет, вес).
        План описывает перемену в мире:
          stop/strike — лишить хода виновника, он рядом;
          go     — то же, но сначала дойти до него;
          guard  — закрыться от следующего удара;
          mend   — исправить несчастье;
          take/regain/return — забрать желанное, своё, отнятое у близкого;
          hush/plant — спрятать свою приманку или подкинуть её врагу;
          remove — избавиться от вредной вещи; store/trade — запас и деньги."""
        own=t.owner==x.id
        if goal in ('love','need','debt') and e.kind in ('hunger','plague','wound','place_harm'):
            # Состояние сверяет distress_calls. Семью и кредитора нельзя
            # лечить издалека. Силу защиты от чумы берём там же, где means.
            from .means import USES
            need={'hunger':'food','plague':'plague'}.get(e.kind,'wound')
            if t.kind not in ('wonder','item','organ') or (z and not self.together(x,z)):
                return
            for k,minimum in USES[need]:
                if k in t.props and self.power43(t)>=minimum:
                    yield 'mend',k,need,True,8
            return
        near=bool(z and z.alive and self.together(x,z))
        stolen=e.kind=='item_change' and e.delta['carrier']==t.origin
        if t.kind=='price':
            victim=self.log[t.origin].a
            if goal=='love' and z and victim in (x.id,z.id) and t.key not in FOREVER:
                yield 'return',t.props[0],'loss',True,12
            if own or goal!='greed':
                return
        if goal=='fear' and e.kind=='observe_property':
            if t.origin==e.delta['carrier'] and not own and t.kind in MOVABLE:
                yield 'remove',e.delta['observed'],'thing',True,9
            return
        if not own and z and t.owner==z.id and t.kind in MOVABLE:
            if goal=='revenge' and stolen:
                yield 'regain',t.props[0],'thing',True,10
            elif goal=='envy':
                yield 'take',t.props[0],'thing',True,8
            elif goal=='greed' and t.kind=='price':
                yield 'take',t.props[0],'thing',True,6
        if goal=='greed':
            if (not own and t.kind in ('item','wonder') and 'gold' in t.props
                    and not self.means(x,'income') and self.weak(x,'gold')):
                yield 'earn','gold','income',True,8
            if e.why=='grain' and 'cold' in t.props and self.stores[x.home]>=5 and x.home not in self.chilled:
                yield 'store','cold','grain',True,6
            if own and e.why in ('rich','wealth') and t.kind in MOVABLE and self.buyer41(x,t):
                yield 'trade',t.props[0],'thing',True,6
            return
        if goal=='love':
            state=self.need41(z,x) if near else ''
            if state:
                for k in t.props:
                    if k in MENDS[state] or k in WANTS['love']:
                        yield 'mend',k,state,k in MENDS[state],8
            return
        if not z:
            return
        topic=z.beast or 'man'
        for k in t.props:
            if own and k in DRAW and not t.hidden and t.kind in MOVABLE:
                # Приманка зовёт зверя туда, где лежит (lasting41.visit41).
                if goal=='fear' and z.beast and self.weak(z,k):
                    if self.foe41(x):
                        yield 'plant',k,'beast',True,8
                    yield 'hush',k,'beast',True,7
                elif goal=='revenge' and near and not z.beast and self.called41(x,k):
                    yield 'plant',k,'beast',True,8
            if goal=='fear' and k=='heal' and x.hurt and self.t-self.log[x.hurt].t<8:
                yield 'mend','heal','wound',True,9
            if goal in ('fear','glory') and (k in SELF or k in WANTS['fear'] and k not in STRIKE+('forget','blood')):
                blow=self.blow41(e,z)
                # Беречься имеет смысл от того, кто живёт здесь или по соседству.
                if z.home==x.home or z.home in self.s[x.home].links:
                    yield 'guard',k,blow,k in GUARDS[blow],5
            if k in STRIKE or k in FOLK_STRIKE and goal in ('revenge','envy'):
                if goal=='envy' and (x.traits[3]<6 or e.kind=='observe_property'):
                    # Вред из зависти чинит злопамятный сопернику. Кто просто
                    # увидел чужое добро, хочет само добро, а не крови.
                    continue
                if any(self.active40(z.id,s) for s in ('sleep','sticky','cold','poison')):
                    continue
                if near:
                    yield ('stop' if goal in ('fear','glory') else 'strike'),k,topic,self.works41(z,k),6
                elif goal=='revenge' and not z.prisoner and self.present(z.id) and self.travel41(x):
                    yield 'go',k,topic,self.works41(z,k),4
            if k=='forget' and goal=='fear' and near and not z.beast:
                # Забывший обидчик теряет повод (effects40: месть отменяется).
                yield 'stop','forget','man',(z.id,x.id) not in self.forgotten,5

    def foe41(self,x):
        """Личный враг, который сейчас рядом: ему можно подкинуть приманку."""
        return next((self.p[j] for j in x.enemies if self.p[j].alive and not self.p[j].beast
                     and self.adult(self.p[j]) and self.together(x,self.p[j])),None)

    def called41(self,x,k):
        """Есть ли в селении или по соседству зверь, падкий на приманку k."""
        near=(x.home,*self.s[x.home].links)
        return any(self.p[i].alive and self.p[i].home in near and self.weak(self.p[i],k) for i in self.dangers)

    def travel41(self,x):
        return not (self.pacting or x.service or self.ruler(x.id) or self.guarding(x) or x.id in self.trips)

    def buyer41(self,x,t):
        """Местный, которому хватает денег и который ценит богатство или славу."""
        price=self.d.JOB_PAY*(1+len(t.props))
        return next((self.p[j] for j in self.targets(x.home) if j!=x.id and self.adult(self.p[j])
                     and self.together(x,self.p[j]) and j not in x.enemies and x.id not in self.p[j].enemies
                     and max(self.p[j].values['wealth'],self.p[j].values['fame'])>=65
                     and self.budget(self.p[j])>=price and not (t.kind=='gear' and self.p[j].equipment.get('weapon'))),None)

    def reach(self,x,t,goal,z,e):
        """Можно ли сейчас добраться до вещи и каким путём.
        Выход: '' нельзя, 'own', 'ask' (попросить/купить), 'rob' (ещё и украсть).
        Обокрасть можно виновника или личного врага. Постороннего просят
        или платят ему: чужая беда не повод грабить прохожего (PV)."""
        if t.owner==x.id:
            return 'own' if t.kind not in NOT_TOOLS else ''
        if t.kind not in MOVABLE or t.hidden:
            return ''
        h=self.p[t.owner]
        proof=self.knows[x.id].get(t.origin,0)
        if self.shown(t) and not h.beast:
            # Вещь на виду: последняя её запись и есть то, что видит сосед.
            proof=max(proof,t.last)
        if not proof:
            return ''
        if h.beast:
            return 'rob' if self.devil_access(x,h,proof) else ''
        if not self.together(x,h) or self.log[proof].id<t.last and not (
                e.kind=='item_change' and e.delta['carrier']==t.origin):
            return ''
        if (z and h.id==z.id and goal in ('revenge','envy','fear')
                or h.id in x.enemies or goal=='fear' and e.kind=='observe_property'):
            return 'rob'
        return 'ask'

    def shown(self,t):
        """Носят ли вещь открыто. Зеркало на стене и меч на поясе видит любой
        сосед, а чары, кошелёк, орган или припасы ещё надо разузнать."""
        return t.kind in ('item','gear','wonder') and not t.hidden and not self.active40(t.owner,'veil')

    def around(self,x):
        """Вещи, о которых x сейчас может подумать: свои, известные по
        событиям и открыто носимые соседями. Порядок постоянный."""
        rows=dict.fromkeys([*self.held.get(x.id,{}),*self.knows[x.id]])
        for j in self.targets(x.home):
            if j!=x.id:
                rows.update((key,None) for key,t in self.held.get(j,{}).items() if self.shown(t))
        return rows

    def barter(self,x,h,t):
        """Обмен только двух свободных вещей. Хозяин хочет свойство,
        которого у него нет: доход, защита или лечение. Редкость и
        полезность для работы взяты из общей цены реликвий."""
        if t.kind not in ('wonder','item') or h.beast or h.id in x.enemies or x.id in h.enemies:
            return
        wants=set()
        if h.food:
            wants.add('nourish')
        if h.hurt:
            wants.add('heal')
        if h.traits[2]>=h.traits[1]:
            wants.add('gold')
        if h.enemies:
            wants.update(('ward','veil'))
        if not wants:
            return
        def worth(a):
            return self.power43(a)**2*sum(self.d.WORTH.get(k,0) for k in a.props)
        for u in self.held.get(x.id,{}).values():
            if (u.kind in ('wonder','item') and not u.hidden and u.ready<=self.day and self.usable(u)
                    and wants.intersection(u.props).difference(t.props)
                    and (worth(u)>=worth(t) or h.food and 'nourish' in u.props)
                    and not (x.food and 'nourish' in u.props)):
                return u

    def deal(self,x,h,t,plan,way):
        """Каким путём вещь перейдёт от h к x: 'give', 'sell', 'return', 'seize',
        'steal' или ''. Мира не меняет. Зовут choose41 (чтобы не затевать
        невозможного) и obtain41 (чтобы исполнить то же самое)."""
        if h is x:
            return 'own'
        if t.kind=='gear' and x.equipment.get('weapon'):
            return ''   # Второе оружие носить негде (то же условие в change40).
        soft=h.traits[1]>h.traits[2]+2
        if plan=='regain' and not h.beast and (soft or self.strength(x)>1.5*self.strength(h) and x.traits[0]>=5):
            # Вора застали с чужой вещью: совестливый отдаёт, у слабого отнимают.
            return 'return' if soft else 'seize'
        if not h.beast and plan!='regain':
            if (plan=='mend' and h.food and 'nourish' in t.props) or h.id in self.stone:
                return ''
            if (plan!='take' and x.id not in h.enemies and h.id not in x.enemies
                    and ((x.id in h.friends or x.id in self.kin(h)) and h.values['family']>h.values['wealth']
                         or plan=='mend' and h.traits[1]>h.traits[2] and h.values['family']>h.values['wealth'])):
                return 'give'
            if self.barter(x,h,t):
                return 'swap'
            if (self.budget(x)>=self.d.JOB_PAY*(1+len(t.props)) and x.id not in h.enemies and h.id not in x.enemies
                    and h.values['wealth']>=h.values['freedom'] and not self.ban(x.id,'money') and not self.ban(h.id,'money')):
                return 'sell'
        if (way!='rob' or plan=='take' and x.traits[2]<=x.traits[1]
                or self.ban(x.id,'stealth') or self.ban(x.id,'rob') or self.ruler(x.id)):
            # Завистливый, но честный (жадность не выше верности) не крадёт.
            return ''
        if x.intellect>=7 and self.watchful(x,h):
            return ''   # Умный видит, что попадётся. Глупый узнаёт это на деле.
        return 'steal'

    def watchful(self,x,h):
        """Поймает ли h вора x: ловкость (ум и отвага) против бдительности
        (верность и злопамятность, у чудовищ и дьявола ещё +3)."""
        return not self.active40(x.id,'veil') and x.intellect+x.traits[0]<h.traits[1]+h.traits[3]+3*bool(h.beast)

    def choose41(self,x,goal,target,source,preferred):
        """Лучший план, в который человек верит. Выход: словарь решения или None.
        Вес = польза плана + своя вещь под рукой + уверенность в знании.
        Равенство решают цена (своё дешевле) и более ранняя вещь, не алфавит."""
        e=self.log[source]
        z=self.p.get(target)
        hopes=[h for h in self.hopes.get(x.id,()) if h[3]>self.day]
        best=None
        for key in self.around(x):
            t=self.things40[key]
            if t.ready>self.day or self.cool.get((x.id,key),0)>self.day or not self.usable(t):
                continue
            way=self.reach(x,t,goal,z,e)
            if not way:
                continue
            for plan,k,topic,truth,score in self.plans(x,goal,z,e,t):
                if k in self.without40 or plan=='guard' and any(h[0]==k or h[1]==topic for h in hopes):
                    continue
                if topic in ('thing','loss','grain','income','food','plague') or goal in ('need','debt'):
                    sure,basis,proof,teller=True,'obvious',0,0
                else:
                    sure,basis,proof,teller=self.belief(x,k,topic,truth,goal)
                if not sure:
                    self.tally['отказ: не верит, что поможет']+=1
                    continue
                if self.tries41[x.id,target,plan,k]>=2:
                    continue
                if not self.deal(x,self.p[t.owner],t,plan,way):
                    self.tally['отказ: вещь не достать']+=1
                    continue
                rank=(score+3*(way=='own')+2*(basis in ('seen','craft','told'))+4*(preferred==key),way=='own',-key,k)
                if not best or rank>best[0]:
                    best=rank,dict(t=t,plan=plan,k=k,topic=topic,truth=truth,basis=basis,proof=proof,
                                   teller=teller,way=way)
        return best and best[1]

    def resolve40(self,i):
        """Раз в месяц для каждого, у кого есть повод (matter.flush)."""
        if i not in self.wanted:
            return
        weight,goal,target,source,preferred=self.wanted[i]
        x=self.p[i]
        z=self.p.get(target)
        if (self.day-self.log[source].day>YEAR or not self.adult(x)
                or z and not z.alive or (i,target) in self.forgotten):
            del self.wanted[i]
            self.tally['повод остыл, средства не нашёл']+=1
            return
        if not self.local(x,x.home) or i in self.stone or self.active40(i,'sleep') or x.blocked>self.t and not preferred:
            return
        c=self.choose41(x,goal,target,source,preferred)
        if not c:
            return
        del self.wanted[i]
        if self.log[source].kind=='observe_property':
            self.asked40.add((i,preferred))
        return self.follow_plan(x,goal,target,source,weight,c)

    def follow_plan(self,x,goal,target,source,weight,c):
        # Общая развязка месячного решения и немедленной помощи. Одна
        # запись о намерении ещё не даёт права списать долг.
        i=x.id
        z=self.p.get(target)
        t=c['t']
        self.cool[i,t.origin]=self.day+YEAR
        self.tries41[i,target,c['plan'],c['k']]+=1
        m=self.decide41(x,t,goal,target,source,c,weight)
        n=self.obtain41(x,t,goal,m,c)
        if not n or t.owner!=i or not self.usable(t):
            return
        return self.perform41(x,z,t,goal,m,n,c)

    def decide41(self,x,t,goal,target,source,c,weight):
        """Запись решения. Поля plan/against/basis/proof и есть ответ на
        вопрос читателя «почему он взял именно это»."""
        proof=self.knows[x.id].get(t.origin) or t.last
        path=self.deal(x,self.p[t.owner],t,c['plan'],c.get('way','own'))
        if path=='own' and t.owner!=x.id:
            path=c['plan']
        debt=self.debt34(x.id,target) if goal=='debt' else 0
        return self.record('seek_property',x.id,t.owner,target,why=goal,access=path,obligation=debt,
            refs=because((source,'motive'),(debt,'obligation'),(c['proof'],'lesson'),(proof if t.owner!=x.id else 0,'evidence'),(t.last,'custody')),
            property=c['k'],carrier=t.origin,witness=proof,reason=source,drive=weight,kind40=t.kind,
            plan=c['plan'],against=c['topic'],basis=c['basis'],teller=c['teller'],truth=c['truth'],wits=x.intellect)

    # ---------- Как достать ----------
    def obtain41(self,x,t,goal,m,c):
        """Своё, подарок, покупка, возврат своего, кража. Выход: событие доступа или 0."""
        h=self.p[t.owner]
        path=self.deal(x,h,t,c['plan'],c['way'])
        if path=='own':
            return m
        if path=='give':
            # Успешная просьба оставляет обе стороны в журнале. Отказ
            # самого просителя от затеи — отдельный план bear.
            self.log[m].delta.update(asked=h.id,consent=True)
        if path=='swap':
            # Проверили владельцев и физическую доступность обеих вещей.
            # Исполняем подряд, не передавая управление календарю.
            u=self.barter(x,h,t)
            if not u or not self.together(x,h) or not self.usable(t):
                return 0
            given=self.change40(u,x,h,'swap',m)
            return self.change40(t,h,x,'swap',given) if given else 0
        if path=='steal' and self.watchful(x,h):
            n=self.record('caught_taking',x.id,h.id,why=goal,refs={m:'attempt'},carrier=t.origin)
            x.blocked=max(x.blocked,self.t+1)
            if not h.beast:
                h.enemies[x.id]=n
            return 0
        price=self.d.JOB_PAY*(1+len(t.props)) if path=='sell' else 0
        return self.change40(t,h,x,path,m,price) if path else 0

    # ---------- Как применить ----------
    def perform41(self,x,z,t,goal,m,n,c):
        """m — решение, n — событие, давшее вещь. Последствия уходят в
        effects40.expose через matter.apply, опыт — в lesson41."""
        plan,k,topic=c['plan'],c['k'],c['topic']
        if plan=='earn':
            # Доход в work считается только при фактическом владении.
            return n
        if plan=='mend' and self.log[self.log[m].delta['reason']].kind in ('hunger','plague','wound','place_harm'):
            y=z or x
            if y is not x and not self.together(x,y):
                return
            source=self.log[m].delta['reason']
            t.ready=self.day+SEASON
            use=self.record('property_use',x.id,y.id,why='direct',
                refs=because((m,'purpose'),(n,'access'),(source,'need')),carrier=t.origin,
                property=k,kind40=t.kind,until=t.ready,blocked=x.blocked,plan=plan)
            if topic=='food' and y.food==source:
                # Как и при раздаче соседям, испорченная еда не помогает.
                # В этом случае нельзя погасить долг за помощь.
                self.apply(x,y,k,use,'direct',t)
                if y.food:
                    return
            elif topic=='plague':
                self.record('cure',y.id,why='plague',refs={use:'remedy',source:'affliction'},saved=y.id)
            elif topic=='wound':
                self.apply(x,y,k,use,'direct',t)
                if y.hurt:
                    return
            else:
                return
            if goal=='debt':
                self.debts29[x.id].pop(y.id,None)
            elif y is not x:
                self.feel(y.id,x.id,'gratitude',45,use)
            self.log[use].delta.update(relief=topic,helped=y.id)
            return use
        if plan=='return':
            return self.return40(x,t,n)
        if plan=='remove':
            return self.consume(x,t,'hide' if t.kind in ('item','gear','wonder') else 'destroy',n)
        if plan=='hush':
            return self.consume(x,t,'hide',n)
        if plan=='plant':
            y=z if z and not z.beast else self.foe41(x)
            return y and self.change40(t,x,y,'plant',m)
        if plan in ('take','regain'):
            if plan=='take' and x.traits[2]>x.traits[1]:
                self.consume(x,t,'hide',n)
            return
        if plan=='trade':
            y=self.buyer41(x,t)
            return y and self.change40(t,x,y,'sell',m,self.d.JOB_PAY*(1+len(t.props)))
        if plan=='go':
            if z.alive and self.depart(x,z.home,'confront41',z.id,refs={m:'purpose'}):
                self.errands[x.id]=(t.origin,goal,m,c)
            return
        if plan in ('stop','strike') and not (z.alive and self.together(x,z)):
            return
        y=z if plan in ('stop','strike') or plan=='mend' and goal=='love' else x
        t.ready=self.day+SEASON
        x.blocked=max(self.t,x.blocked)+1
        how='eat' if t.kind in ('portion','organ') and y is x else 'wear' if y is x else 'direct'
        use=self.record('property_use',x.id,y.id,why='store' if plan=='store' else how,
                        refs=because((m,'purpose'),(n,'access')),carrier=t.origin,property=k,
                        kind40=t.kind,until=t.ready,blocked=x.blocked,plan=plan)
        if plan=='store':
            self.chilled[x.home]=use
        else:
            effect=self.apply(x,y,k,use,how,t)
            if plan=='guard':
                # Поможет ли, выяснится при ударе: guard41.shield и after_peril.
                until=self.day+(SEASON if how=='eat' else 2*YEAR)
                self.hopes.setdefault(x.id,[]).append((k,topic,m,until))
            else:
                ok=bool(effect and self.log[effect].kind=='property_effect' and c['truth'])
                if not ok:
                    effect=self.wasted(x,y,k,use,effect)
                if ok or self.log[effect].delta['stopped']!='intercept':
                    # Удар, отражённый чужим зеркалом, не значит, что средство
                    # плохое: из него урока «не помогает» не выносят.
                    self.lesson41(x,k,topic,ok,effect)
                if ok and plan=='mend' and y is not x:
                    self.feel(y.id,x.id,'gratitude',45,effect)
        if t.kind in ('portion','grain','organ') and not t.spent:
            self.spend40(t,use)

    def wasted(self,x,y,k,use,effect):
        """Запись о потраченном впустую применении. effect — то, что вышло
        на деле: перехват чужой защитой или действие, которое цели безразлично.
        Поле stopped отвечает читателю, почему не сработало."""
        return self.record('spent_effort',x.id,y.id,why=k,refs=because((use,'attempt'),(effect,'reason')),
                           blocked=x.blocked,stopped=self.log[effect].kind if effect else 'useless')

    def land(self,trip,reason=''):
        """Дошёл до обидчика: исполнить отложенное решение и вернуться домой."""
        if trip.action!='confront41':
            return super().land(trip,reason)
        x,z=self.p[trip.actor],self.p[trip.target]
        errand=self.errands.pop(x.id,None)
        if not reason and (not z.alive or z.home!=x.home or not self.present(z.id)):
            reason='gone'
        super().land(trip,reason)
        n=len(self.log)-1
        if errand and not reason and x.alive and x.id not in self.trips:
            key,goal,m,c=errand
            t=self.things40[key]
            if t.owner==x.id and self.usable(t) and self.together(x,z):
                self.perform41(x,z,t,goal,m,n,{**c,'plan':'strike','truth':self.works41(z,c['k'])})
        if x.alive and x.home!=trip.origin and x.id not in self.trips:
            self.depart(x,trip.origin,'return',refs={n:'visit'})
