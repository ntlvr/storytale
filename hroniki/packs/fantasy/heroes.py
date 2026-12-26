"""Десятый круг. Вторая биография поверх мирной профессии."""
from dataclasses import dataclass,field
from random import Random
from .guild_reader import coins
from engine.model import because

HEROES={'hero_promotion','hero_quirk','hero_oath'}
PATHS={
    'knight':('рыцарь','рыцарем','horse'),
    'paladin':('паладин','паладином','mercy'),
    'mage':('маг','магом','wine'),
    'necromancer':('некромант','некромантом','lonely'),
    'hunter':('охотник','охотником','coin'),
    'barbarian':('варвар','варваром','bare'),
}
QUIRKS={
    'horse':'Считает своего коня мудрее себя',
    'mercy':'Клянётся не убивать людей',
    'wine':'Колдует только навеселе',
    'lonely':'Боится остаться без компании, даже мёртвой',
    'coin':'Доверяет прицелу только после броска монеты',
    'bare':'Считает доспехи признаком трусости',
    'blood':'Теряет силы при виде крови',
    'fairy':'Воспитан феями и считает себя феей',
    'lavish':'Раздаёт сокровища беднякам',
}
TRAINING={'study','serve','practice','aid','win','epic_win','ransom','release',
          'kill','pact','pulled_out','vault_open','cleanse','pursuit'}
WIZARDS={'mage','necromancer'}


@dataclass
class Hero:
    rank: int=0
    path: str=''
    quirk: str=''
    merits: int=0
    deeds: list=field(default_factory=list)
    title: int=0
    oath: int=0
    prepared: int=-1
    influence: int=0
    last: int=0


def hero_profile(x):
    h=getattr(x,'hero',None)
    if not h:
        return []
    traits=[]
    if h.rank:
        title=PATHS[h.path][0]
        if h.rank==1:
            title='ополченец' if h.path in ('knight','barbarian') else 'ученик'
        traits.append('Путь героя — '+title)
        if h.rank==3:
            traits.append('Драконоборец')
    if h.quirk:
        traits.append(QUIRKS[h.quirk])
    return traits


class HeroMixin:
    def __init__(self,seed,**kw):
        self.herald=Random(529919+seed)
        generous=self.herald.random()<.3
        super().__init__(seed,**kw)
        # Огр не занимает логово и не участвует в очереди набегов.
        fairy=next((self.p[i] for i in self.wild if self.p[i].beast=='guardian'),None)
        self.fairy_ogre=None
        if fairy:
            self.d.BEASTS['ogre']=('огр','Бутон')
            self.fairy_ogre=self.add(fairy.home,30,False,beast='ogre')
            self.fairy_ogre.hero.quirk='fairy'
            self._hero_note(self.fairy_ogre,'hero_quirk','fairy',fairy.id,adopted=True)
        dragon=next(x for x in self.p.values() if x.beast=='hoard')
        if generous:
            dragon.hero.quirk='lavish'

    def add(self,*args,**kwargs):
        x=super().add(*args,**kwargs)
        x.hero=Hero()
        if not x.beast and self.herald.randrange(12)==0:
            x.hero.quirk='blood'
        return x

    @staticmethod
    def hero_path(x):
        return x.hero.path if hasattr(x,'hero') else ''

    def _hero_note(self,x,kind,reason,b=0,source=0,**delta):
        links=because((source,'cause'),(x.hero.title,'training'))
        arcs=[self.current[i] for i in dict.fromkeys((x.id,b,self.captain.get(x.id)))
              if i in self.current]
        for a in arcs:
            links.setdefault(a.vow,'vow')
        n=self.record(kind,x.id,b,why=reason,refs=links,origin=source,**delta)
        for a in arcs:
            a.history.append(n)
        return n

    record_kinds = TRAINING | {'win'}

    def after_record(self, e):
        n = e.id
        if e.kind=='win':
            for hit in e.delta.get('hits',()):
                h=self.p[hit['actor']].hero
                if h.prepared==self.day and h.last:
                    e.refs[h.last]='training'
        if e.kind in TRAINING:
            # При обряде учеником становится целитель, при выкупе — спаситель.
            x=self.p.get(e.b if e.kind=='cleanse' else e.a)
            if x and not x.beast and x.alive and self.t-x.born>=52:
                self._hero_deed(x,e)

    def _hero_deed(self,x,e):
        h=x.hero
        k=e.kind
        if h.rank==3 or (h.deeds and h.deeds[-1]==e.id):
            return
        trade=x.career.trade
        target=self.p.get(e.b)
        dragon=k=='kill' and target and target.beast=='hoard'
        if k=='practice' and (trade not in ('guard','scout','hunting','magic') or
                              e.delta['rank']<50):
            return
        if k=='study' and e.delta['skill']>1:
            return
        if k=='pursuit' and not e.delta['success']:
            return
        if k in ('release','pulled_out') and not e.b:
            return
        if k=='kill' and not (target and target.beast):
            return
        if k=='win' and e.why in ('rob','betray'):
            return
        # Для ступени мастера нужны не только учебные смены.
        if k in ('study','practice') and h.rank:
            return
        if h.rank==2 and not dragon:
            return
        rescue=k in ('ransom','pulled_out','cleanse') or k=='release' and e.c
        spells=(trade=='magic' or x.skills[1]>=4) and 'magic' not in self.scars.get(x.id,())
        if k=='pact' or spells and target and target.beast in ('ghoul','skeleton'):
            path='necromancer'
        elif rescue and (x.traits[1]>=5 or x.order or x.values['justice']>=60):
            path='paladin'
        elif h.path:
            path=h.path
        elif spells or k=='study' and e.delta['skill']==1:
            path='mage'
        elif trade in ('hunting','scout') or k=='pursuit':
            path='hunter'
        elif x.traits[0]>=7 and x.traits[3]>=5 and k not in ('serve','study'):
            path='barbarian'
        else:
            path='knight'
        h.deeds.append(e.id)
        h.merits+=3 if rescue or k in ('epic_win','pact','kill') else 2 if k=='win' else 1
        if not h.rank:
            self._hero_rank(x,e,1,path)
        if h.rank==1:
            talent=max(x.skills[:2])>=4 or x.career.rank>=50 or h.merits>=6
            # Одной службы недостаточно. Обычные жители получают полный
            # чин за подвиг, известность или долгую боевую практику.
            notable=(not x.simple or rescue or k in ('epic_win','pact','kill','vault_open')
                     or h.merits>=9 or getattr(self,'renown',lambda z:0)(x)>=5)
            if dragon or (len(h.deeds)>=2 and h.merits>=4 and talent and notable):
                self._hero_rank(x,e,2,path)
        if dragon:
            self._hero_rank(x,e,3,h.path)

    def _hero_rank(self,x,e,rank,path):
        h=x.hero
        h.rank,h.path=rank,path
        h.title=self._hero_note(x,'hero_promotion',path,source=e.id,rank=rank,
            path=path,merits=h.merits,job=x.job,trade=x.career.trade,deeds=list(h.deeds))
        if rank==2:
            # Клятва обязательна для паладина. У остальных характер иногда
            # сильнее специализации, и страх крови сохраняется.
            if not h.quirk or path=='paladin':
                h.quirk=PATHS[path][2]
            if path=='paladin':
                h.oath=self._hero_note(x,'hero_oath','mercy',source=h.title,binding=True)

    def hero_power(self,x):
        h=getattr(x,'hero',None)
        if not h or not h.rank or h.path in WIZARDS and 'magic' in self.scars.get(x.id,()):
            return 0
        return min(10,max(0,(0,1,3,6)[h.rank]+(h.influence if h.prepared==self.day else 0)))

    def strength(self,x):
        value=super().strength(x)+self.hero_power(x)
        h=getattr(x,'hero',None)
        if h and h.prepared==self.day and h.influence<0 and not self.hero_power(x):
            value+=min(0,h.influence+(0,1,3,6)[h.rank])
        return max(.5,value)

    def hero_prepare(self,x,foe=None,group=None):
        h=x.hero
        if not h.quirk or x.beast or h.prepared==self.day or not x.alive:
            return h.last if h.prepared==self.day else 0
        h.prepared,h.influence,h.last=self.day,0,0
        q=h.quirk
        target=foe.id if foe else 0
        source=0
        price=0
        if q=='wine':
            if 'magic' in self.scars.get(x.id,()):
                return 0
            price=self.d.LOAF*2 if x.money>=self.d.LOAF*2 and not x.prisoner else 0
            if price:
                x.spend(price)
            h.influence=3 if price else -6
        elif q=='blood':
            source=x.hurt or self.blood.get(x.home,0)
            if not source or self.day-self.log[source].day>=180:
                return 0
            h.influence=-4
        elif q=='coin':
            h.influence=3 if self.herald.randrange(2) else -3
        elif q=='lonely':
            helpers=(len(group)>1 if group is not None else bool(self.teams.get(x.id)))
            if helpers:
                return 0
            # Некромант беседует лишь с теми покойниками, что действительно
            # погибли в этом месте. До первой гибели ему страшно.
            source=self.blood.get(x.home,0)
            if source and self.log[source].kind=='kill':
                h.influence=3
            else:
                source=0
                h.influence=-5
        elif q=='bare':
            h.influence=3
        elif q=='horse':
            if not foe:
                return 0
            # Конь избегает опасных противников. Слабый враг провоцирует
            # атаку, сильный вынуждает всадника сдерживать коня.
            h.influence=2 if super().strength(foe)<=super().strength(x) else -3
        else:
            return 0
        h.last=self._hero_note(x,'hero_quirk',q,target,source=source,
                               bonus=h.influence,spent=price)
        return h.last

    def sides(self,left,right):
        for own,enemy in ((left,right),(right,left)):
            for x in own:
                self.hero_prepare(x,enemy[0],own)
        return super().sides(left,right)

    def strike(self,x,target,spare=False):
        hit=super().strike(x,target,spare)
        if target.hero.quirk=='bare':
            hit.update(armor='без доспеха',defense=None,resist=0,block=0,net=max(.25,hit['attack']))
        if x.hero.quirk=='wine' and x.hero.prepared==self.day and x.hero.influence<0:
            from .gear import protection
            resist,block=protection(target,'physical') if target.hero.quirk!='bare' else (0,0)
            hit.update(damage='physical',resist=resist,block=block,
                       net=max(.25,hit['attack']*(1-resist)-block))
        return hit

    def power_refs(self,x):
        refs=super().power_refs(x)
        if x.hero.title:
            refs[x.hero.title]='training'
        return refs

    def options(self,x,g,near):
        for score,act,b,goal in super().options(x,g,near):
            if x.hero.oath and act in ('rob','betray','avenge') and not self.p[b].beast:
                if self.stage < 27:
                    continue
                # Размышление ещё не проступок. Решение будет при самом действии.
                score -= self.oath_restraint(x,act)
            if self.hero_path(x)=='hunter' and act=='hunt':
                score+=9
            if self.hero_path(x)=='paladin' and act in ('save','ransom'):
                score+=15
            yield score,act,b,goal

    def kill_or_save(self,x,y,n,why):
        if x.hero.oath and not y.beast and y.alive and (self.stage<27 or self.keep_oath(x,y,n,why)):
            m=self._hero_note(x,'hero_oath','spare',y.id,source=n,spared=y.id)
            self.log[m].refs[x.hero.oath]='promise'
            y.hurt=m
            self.change(x.id,y.id,20,m)
            return m
        return super().kill_or_save(x,y,n,why)

    def tribute(self,x):
        super().tribute(x)
        if getattr(self,'stage',0)>=32 or x.hero.quirk!='lavish' or not x.money:
            return
        candidates=[self.p[i] for i in self.targets(x.home)]
        if len(candidates)<2:
            return
        y=min(candidates,key=lambda z:z.money)
        amount=max(1,x.money*3//4)
        n=self._hero_note(x,'hero_quirk','lavish',y.id,source=self.dangers[x.id].last,paid=amount)
        self._move_cash(x,y,n,amount)

    def wilderness(self,workers):
        ogre=self.fairy_ogre
        if ogre and ogre.alive and self.present(ogre.id):
            # Огр пытается исцелять взмахом ветки. На самом деле он
            # перевязывает свежую рану, постоянное увечье остаётся.
            for i in self.targets(ogre.home):
                z=self.p[i]
                if z.hurt and self.t-self.log[z.hurt].t<8:
                    self._hero_note(ogre,'hero_quirk','fairy',i,source=z.hurt,healed=i)
                    z.hurt=0
                    break
            herd=[self.p[i] for i in self.wild if self.p[i].beast=='herd' and
                  self.p[i].alive and self.present(i)]
            if herd:
                nearest=min(herd,key=lambda z:self.distance(ogre,z.home))
                if nearest.home!=ogre.home:
                    self.depart(ogre,nearest.home,'roam')
        return super().wilderness(workers)

    def hunt(self,x,y,guard):
        ogre=self.fairy_ogre
        if (ogre and ogre.alive and self.present(ogre.id) and ogre.home==y.home==x.home and
                y.beast=='herd' and y.alive and self.eligible(x) and x.faith!='horn'):
            if not guard:
                guard=ogre
                self._hero_note(ogre,'hero_quirk','fairy',x.id,protected=y.id)
        return super().hunt(x,y,guard)


def hero_line(book,e):
    if e.kind not in HEROES:
        return
    N,v=book.name,book.v
    i,j,d=e.a,e.b,e.delta
    x=N(i)
    female=book.w.p[i].female
    if e.kind=='hero_promotion':
        title=('драконоборцем' if d['rank']==3 else PATHS[d['path']][1] if d['rank']==2 else
               'ополченцем' if d['path'] in ('knight','barbarian') else 'ученицей' if female else 'учеником')
        return (14 if d['rank']==3 else 7 if d['rank']==2 else 3),f'{x} {v("стал",i)} {title}'
    if e.kind=='hero_oath':
        if e.why=='mercy':
            vow='не убивать людей'
            if d.get('forbid_binding'):
                vow += ' и не подчинять мёртвых'
            return 9,f'{x} {v("дал",i)} клятву {vow}'
        return 12,f'Сдержав клятву, {x} {v("пощадил",i)} {N(j,"a")}'
    q,b=e.why,d.get('bonus',0)
    if q=='lavish':
        return 11,f'Щедрый дракон {v("подарил",i)} {N(j,"d")} {coins(d["paid"])}'
    if q=='fairy':
        if d.get('adopted'):
            return 7,'Феи воспитали огра, и он тоже считал себя феей'
        if d.get('healed'):
            return 9,f'Огр взмахнул волшебной веткой и перевязал рану {N(j,"d")}'
        return 9,f'Огр мнил себя феей и прятал единорога от {N(j,"g")}'
    if q=='wine':
        return 9,(f'{x} {v("выпил",i)} перед боем, и заклинания стали сильнее' if b>0 else
                  f'Без вина {x} не {"могла" if female else "мог"} колдовать')
    if q=='blood':
        return 8,f'При виде крови у {N(i,"g")} подкосились ноги'
    if q=='bare':
        return 8,f'{x} {v("сбросил",i)} доспехи и {v("ударил",i)} со всей силы'
    if q=='lonely':
        return 9,(f'{x} {v("позвал",i)} на помощь дух погибшего' if b>0 else
                  f'В одиночестве {x} {"растерялась" if female else "растерялся"}')
    if q=='horse':
        return 8,(f'{x} {v("доверил",i)} коню выбрать миг для удара' if b>0 else
                  f'{x} {v("послушал",i)} мудрого коня и {v("замешкался",i) if not female else "замешкалась"}')
    if q=='coin':
        return 8,(f'{x} {v("подбросил",i)} монету. Орёл сулил меткий удар' if b>0 else
                  f'{x} {v("подбросил",i)} монету. Решка сбила прицел')


def audit_heroes(w):
    last={}
    for e in w.log[1:]:
        if e.kind not in HEROES:
            continue
        d=e.delta
        if e.kind=='hero_promotion':
            assert d['rank']==last.get(e.a,0)+1 and d['path'] in PATHS
            assert d['job']==w.p[e.a].job and d['trade']==w.p[e.a].career.trade
            assert d['deeds'][-1]==d['origin'] and all(0<n<e.id for n in d['deeds'])
            if d['rank']==3:
                cause=w.log[d['origin']]
                assert cause.kind=='kill' and cause.a==e.a and w.p[cause.b].beast=='hoard'
            last[e.a]=d['rank']
        if e.why=='lavish':
            assert d['paid']==d['before'][0]-d['after'][0]==d['after'][1]-d['before'][1]>0
    if w.stage>=26:
        assert not last
        for x in w.p.values():
            if not x.beast:
                path=w.profession(x)
                assert x.hero.path==(path if path in PATHS else '')
                assert x.hero.oath==0 or path=='paladin' and w.log[x.hero.oath].kind=='hero_oath'
                if x.hero.rank==3:
                    proof=w.log[x.career.dragon]
                    assert proof.kind=='kill' and proof.a==x.id and w.p[proof.b].beast=='hoard'
    else:
        assert all(x.hero.rank==last.get(i,0) for i,x in w.p.items())
