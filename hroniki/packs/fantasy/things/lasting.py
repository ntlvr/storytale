"""Мир 41, вторая часть: вещь действует, пока она у тебя, и у поступков есть ответ.

Зачем модуль. В Мире 40 вещь срабатывала один раз после передачи: золотой гусь
молчал 50 лет между кражей и наследством. Приманка заставляла зверя
пропустить ход, хотя звала его прямо к хозяину. Дьявол не замечал краж, а два
вора могли красть одну вещь друг у друга без конца.

Цикл данных:
  life_month → pull41 (раз в сезон открытая приманка зовёт нового гостя)
             → visit41 (пришедший зверь нападает на того, у кого приманка)
             → answer41 (дьявол приходит к вору);
  change40 (matter) → after_record: счёт обид пары → settle41 на третий раз.
Связанные файлы: wits41 (планы hush и plant), guard41 (щиты при visit41).
"""
from collections import Counter
from engine.model import because
from engine.runtime import YEAR, SEASON
from .properties import DRAW
from .shields import SPECIES_BLOW


class Lasting41:
    def __init__(self,*a,**kw):
        self.pulled={}          # вещь -> день следующего зова
        self.known_lure=set()   # (вещь, существо): уже приходил, больше не манит
        self.carrier=0          # чья приманка действует сейчас, для draw40
        self.guests41=[]          # (зверь, хозяин, событие зова, до какого дня)
        self.owed=[]            # кражи у дьявола, ждущие ответа: (событие, день)
        self.grudges=Counter()  # пара людей -> число взаимных краж и ударов
        self.tricks={}          # (зверь, свойство) -> (сколько раз пугали, когда в последний)
        self.exiles=[]          # (уезжающий, куда, событие), см. settle41 и flush
        self.amused=set()       # кому дьявол уже однажды спустил кражу
        self.pacting=False      # идёт разговор с дьяволом, уходить нельзя
        super().__init__(*a,**kw)

    record_kinds={'item_change','property_effect'}

    def after_record(self,e):
        if e.kind=='item_change':
            if e.why=='steal' and self.p[e.b] is self.devil:
                # Пропажу дьявол замечает не сразу, а через сезон.
                self.owed.append((e.id,self.day+SEASON))
            if e.why in ('steal','seize'):
                self.bicker(e)
        elif e.b in self.p and e.a!=e.b and e.why in ('sharp','cold','poison','sleep','sticky','fear','light','noise'):
            if self.p[e.b].beast:
                many,last=self.tricks.get((e.b,e.why),(0,0))
                self.tricks[e.b,e.why]=(many+1 if self.day-last<5*YEAR else 1),self.day
            elif not self.p[e.a].beast:
                self.bicker(e)

    def life_month(self):
        super().life_month()
        self.pull41()
        self.visit41()
        self.answer41()

    # ---------- Приманка ----------
    def draw40(self,x,k):
        """Кого зовёт приманка k у x. Соседи, которые вещь уже видели, к ней
        привыкли; чужаки и звери нет. Выбор остаётся за effects40.draw40,
        лишние лишь прячутся от него на время выбора."""
        t=self.things40.get(self.carrier)
        if not t:
            return super().draw40(x,k)
        saw=set(self.targets(x.home)).union(j for c,j in self.known_lure if c==t.origin)
        kept={(j,'lure'):self.status40.get((j,'lure')) for j in saw}
        for key in kept:
            self.status40[key]=self.day+1,t.last
        try:
            return super().draw40(x,k)
        finally:
            for key,old in kept.items():
                if old:
                    self.status40[key]=old
                else:
                    del self.status40[key]

    def apply(self,x,y,k,n,how,t=None):
        """Запомнить, чья это приманка, и кто на неё пришёл."""
        if k not in DRAW or not t:
            return super().apply(x,y,k,n,how,t)
        old,self.carrier=self.carrier,t.origin
        try:
            m=super().apply(x,y,k,n,how,t)
        finally:
            self.carrier=old
        if m and self.log[m].kind=='property_effect':
            guest=self.p[self.log[m].b]
            self.known_lure.add((t.origin,guest.id))
            if guest.beast:
                self.guests41.append((guest.id,t.origin,m,self.day+SEASON))
        return m

    def pull41(self):
        """Раз в сезон каждая открытая приманка зовёт ещё кого-нибудь.
        Спрятанная молчит: это и есть способ от неё уберечься."""
        for key,t in list(self.things40.items()):
            if (t.spent or t.hidden or t.kind in ('purse','beast','price') or not DRAW.intersection(t.props)
                    or self.pulled.get(key,0)>self.day or not self.usable(t)):
                continue
            x=self.p[t.owner]
            if x.beast or not self.local(x,x.home):
                continue
            self.pulled[key]=self.day+SEASON
            for k in t.props:
                if k in DRAW and self.apply(x,x,k,t.last,'display',t):
                    break

    def visit41(self):
        """Зверь дошёл до приманки. Он нападает на того, у кого она СЕЙЧАС:
        подкинул гуся врагу — паук придёт к врагу. Щит, зеркало и оборона
        спрашиваются там же, где у обычного нападения (guard41)."""
        guests,self.guests41=self.guests41,[]
        for i,key,n,until in guests:
            z=self.p[i]
            t=self.things40[key]
            if not z.alive or t.spent or t.hidden or until<=self.day:
                continue
            x=self.p[t.owner]
            if not (self.local(z,z.home) and self.together(z,x)):
                self.guests41.append((i,key,n,until))
                continue
            self.status40.pop((i,'lure'),None)
            if x.beast or not self.adult(x) or x.id in self.stone or self.disabled(i) or i not in self.dangers:
                continue
            before=len(self.log)
            nature=SPECIES_BLOW.get(z.beast,'claws')
            if nature=='gaze':
                self.petrify(z,x,n)
            elif nature=='claws':
                self.ambush(z,x,'lure',n)
            elif not (self.shield(x,z,nature,n) or self.resist(x,z,n)):
                # Паук, упырь, лесной дух: рана и страх, без схватки насмерть.
                m=self.danger(z,{'web':'sleep','bite':'bite'}.get(nature,'ambush'),x.id,source=n,activity='lure')
                x.hurt=self.record('wound',x.id,i,why='lure',refs={m:'result'},injured=x.id)
            for e in self.log[before:]:
                if e.kind in ('peril','blow_stopped') and n not in e.refs:
                    e.refs[n]='lure'
            if x.alive and not t.spent:
                # Теперь хозяин знает, что зовёт беду его собственная вещь.
                k=next(k for k in t.props if k in DRAW)
                self.lore41[x.id][k,'beast']=True,n

    def jaded(self,z,k):
        """Зверя, которого за пять лет трижды пугали одним и тем же, больше
        этим не напугать. Сон, путы, холод и железо действуют всегда."""
        many,last=self.tricks.get((z.id,k),(0,0))
        return bool(z.beast and k in ('fear','light','noise') and many>=3 and self.day-last<5*YEAR)

    def works41(self,z,k):
        return not self.jaded(z,k) and super().works41(z,k)

    def expose(self,x,y,k,source,how='contact',*,reflected=False):
        if x is not y and self.jaded(y,k):
            return 0
        return super().expose(x,y,k,source,how,reflected=reflected)

    # ---------- Дьявол ----------
    def encounter40(self,x,e):
        """Встреча с дьяволом идёт внутри сделки (desires37.bargain37).
        Уйти мстить посреди неё нельзя, см. wits41.travel41."""
        self.pacting=True
        try:
            return super().encounter40(x,e)
        finally:
            self.pacting=False

    def answer41(self):
        """Дьявол приходит за украденным. Что он сделает, зависит от вора:
        вещь ещё у вора и он трус — отдаёт сам (`reclaim`);
        ловкий и смелый (ум+отвага ≥15) — дьявол смеётся и отпускает (`amused`);
        иначе берёт цену со здоровья: проклятие, а у защищённого деньги."""
        rest=[]
        for n,when in self.owed:
            e=self.log[n]
            x=self.p[e.a]
            if not x.alive or not self.devil or not self.devil.alive or self.day-when>2*YEAR:
                continue
            if when>self.day or not self.local(x,x.home) or x.id in self.stone:
                rest.append((n,when))
                continue
            t=self.things40[e.delta['carrier']]
            has=t.owner==x.id and self.usable(t)
            if has and x.traits[0]<5:
                m=self.record('devil_answer',self.devil.id,x.id,why='reclaim',loc=x.home,refs={n:'theft',t.last:'custody'},carrier=t.origin)
                self.handoff(t,self.devil,m)
            elif x.intellect+x.traits[0]>=15 and x.id not in self.amused:
                self.amused.add(x.id)   # вторую кражу он уже не простит
                self.record('devil_answer',self.devil.id,x.id,why='amused',loc=x.home,refs={n:'theft'},carrier=t.origin)
            else:
                m=self.record('devil_answer',self.devil.id,x.id,why='price',loc=x.home,refs={n:'theft'},carrier=t.origin)
                before=len(self.log)
                if not self.hex_person(x,m) and len(self.log)==before and x.money:
                    # Проклясть нельзя (закон одного проклятия на деревню,
                    # magic28.hex_person): берёт половину денег.
                    lost=(x.money+1)//2
                    self.log[m].delta['paid']=lost
                    x.spend(lost)
        self.owed=rest

    # ---------- Без хождения по кругу ----------
    def bicker(self,e):
        """Третья взаимная обида пары решается, а не повторяется."""
        x,y=self.p.get(e.a),self.p.get(e.b)
        if not x or not y or x.beast or y.beast or x is y:
            return
        pair=min(x.id,y.id),max(x.id,y.id)
        self.grudges[pair]+=1
        if self.grudges[pair]>=3:
            del self.grudges[pair]
            self.settle41(x,y,e.id)

    def settle41(self,x,y,n):
        """Конец распри. Оба не злопамятны (≤5) — мирятся; иначе слабый
        уезжает от сильного, если ему есть куда; привязан к месту — мирится."""
        weak,strong=sorted((x,y),key=lambda z:(self.strength(z),z.id))
        road=[s for s in self.s[weak.home].links if self.s[s].people]
        if max(x.traits[3],y.traits[3])<=5 or not road or not self.travel41(weak):
            m=self.record('feud_end',x.id,y.id,why='peace',refs={n:'last_straw'})
            x.enemies.pop(y.id,None)
            y.enemies.pop(x.id,None)
        else:
            m=self.record('feud_end',weak.id,strong.id,why='exile',refs={n:'last_straw'})
            self.exiles.append((weak.id,min(road,key=lambda s:(len(self.s[s].people),s)),m))
        for a,b in ((x,y),(y,x)):
            if a.id in self.wanted and self.wanted[a.id][2]==b.id:
                del self.wanted[a.id]

    # ---------- Холод ----------
    def flush(self):
        """Маг кладёт припасы на лёд в погребе. Запас и так помечен старым
        правилом (chilled); сам маг и поле не мёрзнут, порций он не крадёт."""
        self.emissions.clear()
        super().flush()
        self.emissions.clear()
        moves,self.exiles=self.exiles,[]
        for i,site,m in moves:
            x=self.p[i]
            if x.alive and self.local(x,x.home) and self.travel41(x):
                self.depart(x,site,'exile41',refs={m:'exile'})
