"""Устная память. Слушатели пересказывают только собственные версии фактов."""
from ..creatures.kinds import has
from collections import defaultdict,Counter
from dataclasses import dataclass
from random import Random
from engine.model import because
from ..base.travel import YEAR

LEGENDS={'legend_origin','legend_told','legend_stolen','legend_reclaimed','legend_fade',
         'legend_inspire','legend_lives','legend_lost','legend_rescue'}
DEEDS={'epic_win','epic_fail','kill','release','sacrifice','vault_open','pulled_out','make'}
TRANSFER={'legend_origin','legend_told','legend_stolen','legend_reclaimed'}


@dataclass(frozen=True)
class Version:
    event:int
    credit:int
    win:bool
    expires:int
    depth:int


class LegendMixin:
    def __init__(self,seed,**kwargs):
        self.voices=Random(903117+seed)
        self.songs=defaultdict(dict)   # слушатель -> факт -> личная версия
        self.song_origins={}              # факт -> первое свидетельство
        self.refrains=defaultdict(list)
        self.wards_by_song={}         # живущий по милости памяти -> песня
        self.sung_once=set()
        self.models=set()
        super().__init__(seed,**kwargs)

    def add(self,*args,**kwargs):
        x=super().add(*args,**kwargs)
        x.admirers=Counter()
        x.jeers=Counter()
        x.song_peak=x.song_deeds=x.song_saved=x.song_stolen=x.posthumous=0
        x.remembered_by_song=False
        return x

    def renown(self,x):
        return len(getattr(x,'admirers',()))

    def persuasion(self,x,y,act,p):
        base=super().persuasion(x,y,act,p)
        if base<=0:
            return 0
        # Чужая песня помогает, только если собеседник её слышал.
        bonus=.09*(y.id in x.admirers)-.12*(y.id in x.jeers)
        return min(.96,max(.01,base+bonus))

    record_kinds = DEEDS | {'arrive'}

    def after_record(self, e):
        n = e.id
        if e.kind in DEEDS:
            self.witness_song(e)
        elif e.kind=='arrive' and e.why=='recital':
            self.perform(self.p[e.a])

    def witness_song(self,e):
        """Песня начинается с человека поблизости, пока участники ещё здесь."""
        i,j=e.a,e.b
        if not i:
            return
        if e.kind=='kill':
            if not (self.p[i].beast or self.p[j].beast) or e.why=='harvest':
                return
            if self.p[i].beast:
                # Первый раз воспевают силу чудовища, затем помнят побеждённых.
                if i in self.sung_once:
                    i=j
                else:
                    self.sung_once.add(i)
        if e.kind=='release' and (e.why!='save' or not e.delta.get('free')):
            return
        if e.kind=='make' and e.delta.get('result')!='blade' and e.why!='blade':
            return
        if e.kind=='sacrifice':
            i=j
        choices=[self.p[h] for h in self.targets(e.loc) if h not in (i,j,e.a)
                 and self.t-self.p[h].born>=40 and not self.p[h].beast
                 and (not hasattr(self,'saw_deed32') or self.saw_deed32(self.p[h],e,i))]
        if not choices:
            return
        witness=self.voices.choice([x for x in choices if x.career.trade=='song'] or choices)
        vow=next((m for m,t in e.refs.items() if t=='vow'),0)
        arc=self.current.get(e.a) or self.current.get(i)
        if not vow and arc and (e.why==arc.key or e.kind=='kill' and arc.key=='hunt'):
            vow=arc.vow
        win=e.kind!='epic_fail' and not (e.kind=='kill' and i==j)
        n=self.record('legend_origin',i,witness.id,why=e.kind,loc=e.loc,
                      refs=because((e.id,'origin'),(vow,'vow')),fact=e.id,origin_vow=vow,
                      credit=i,win=win,distorted=False,depth=0)
        self.song_origins[e.id]=self.log[n]
        self.p[i].song_deeds+=1
        self.store_version(witness,n)

    def verse(self,kind,i,fact,b=0,c=0,prev=0,refs=None,**d):
        origin=self.song_origins[fact]
        links=because((origin.id,'origin'),(prev,'chain'))
        links.update(refs or {})
        vow=origin.delta['origin_vow']
        n=self.record(kind,i,b,c,why=origin.why,refs=links,fact=fact,origin_vow=vow,**d)
        if vow:
            self.refrains[vow].append(n)
        return n

    def forget_version(self,holder,fact):
        memory=self.songs[holder].pop(fact)
        credited=self.p[memory.credit]
        followers=credited.admirers if memory.win else credited.jeers
        followers[holder]-=1
        if not followers[holder]:
            del followers[holder]
        if not self.songs[holder]:
            self.songs.pop(holder)
        if self.wards_by_song.get(credited.id)==fact and not self.supporters(credited,fact):
            del self.wards_by_song[credited.id]
            credited.remembered_by_song=False
            self.verse('legend_lost',credited.id,fact,holder,prev=memory.event,active=False)

    def store_version(self,x,n):
        d=self.log[n].delta
        fact=d['fact']
        if fact in self.songs[x.id]:
            self.forget_version(x.id,fact)
        bard=x.career.trade=='song'
        # В песеннике барда помещается больше историй, чем в памяти путника.
        if len(self.songs[x.id])>=(12 if bard else 4):
            earliest=min(self.songs[x.id],key=lambda f:self.songs[x.id][f].expires)
            self.forget_version(x.id,earliest)
        duration=(16 if bard else 7)*YEAR
        version=Version(n,d['credit'],d['win'],self.day+duration,d['depth'])
        self.songs[x.id][fact]=version
        subject=self.p[version.credit]
        count=subject.admirers if version.win else subject.jeers
        count[x.id]+=1
        subject.song_peak=max(subject.song_peak,self.renown(subject))

    def spread_song(self,speaker,listener,fact):
        """Передать знание можно только при личной встрече, после самого события."""
        if (speaker.id==listener.id or speaker.home!=listener.home or listener.beast or speaker.beast
                or not speaker.alive or not listener.alive or listener.prisoner or speaker.prisoner
                or not self.present(speaker.id) or not self.present(listener.id)):
            return
        src=self.songs.get(speaker.id,{}).get(fact)
        if not src or src.expires<=self.day or self.log[src.event].day>=self.day:
            return
        prior=self.songs.get(listener.id,{}).get(fact)
        first=self.song_origins[fact]
        hero=first.a
        if listener.id in (hero,src.credit) or src.depth>=8:
            return
        bard=speaker.career.trade=='song'
        truthful=speaker.taboo=='truth'
        kind='legend_told'
        choice={}
        credit,win=src.credit,src.win
        if prior:
            if (src.depth!=0 or not prior.depth or
                    (prior.win,prior.credit)==(src.win,src.credit)):
                return
            kind='legend_reclaimed'
        elif (not truthful and win and src.depth and speaker.id not in (hero,credit) and
              speaker.traits[2]>=6 and speaker.values['fame']>=68 and
              (self.steal_song31(speaker,choice) if hasattr(self,'steal_song31') else self.voices.random()<.35)):
            kind='legend_stolen'
            credit=speaker.id
            speaker.song_stolen+=1
        elif not truthful and self.voices.random() < (.045 if bard else .12):
            win=not win
        distorted=credit!=hero or win!=first.delta['win']
        if truthful and distorted:
            return
        refs=because((prior.event if prior else 0,'correction'))
        n=self.verse(kind,speaker.id,fact,listener.id,hero if kind=='legend_stolen' else credit,
                     prev=src.event,refs=refs,credit=credit,win=win,distorted=distorted,
                     depth=src.depth+1,bard=bard,posthumous=not self.p[hero].alive,**choice)
        self.store_version(listener,n)
        if not self.p[hero].alive:
            self.p[hero].posthumous+=1
        if win and credit==hero:
            self.sustain_legend(self.p[hero],fact,n)
        if (win and not listener.simple and 60<=self.t-listener.born<=140 and
                listener.id not in self.current and listener.id not in self.models and
                listener.values['adventure']+listener.values['fame']>=115 and
                not self.p[credit].beast and self.voices.random()<.45):
            self.models.add(listener.id)
            m=self.verse('legend_inspire',listener.id,fact,credit,prev=n,model=credit)
            self.seek_epic(listener,m)
        return n

    def perform(self,x):
        if not x.alive or x.prisoner or not self.present(x.id):
            return
        repertoire=list(self.songs.get(x.id,{}))
        if not repertoire:
            return
        people=[i for i in self.targets(x.home) if i!=x.id and self.t-self.p[i].born>=40]
        for i in self.voices.sample(people,min(len(people),3 if x.career.trade=='song' else 1)):
            self.spread_song(x,self.p[i],self.voices.choice(repertoire))

    def life_month(self):
        super().life_month()
        if self.day%90:
            return
        for i in list(self.songs):
            x=self.p[i]
            for f,version in list(self.songs[i].items()):
                if version.expires<=self.day:
                    self.forget_version(i,f)
            if not self.present(i) or x.prisoner or i not in self.songs:
                continue
            bard=x.career.trade=='song'
            if self.voices.random() < (.42 if bard else .045):
                self.perform(x)
            if (bard and i not in self.current and i not in self.captain and self.day%YEAR==0
                    and self.budget(x)>40 and self.voices.random()<.35):
                self.depart(x,self.voices.choice(self.s[x.home].links),'recital')

    def supporters(self,x,fact):
        return [i for i in x.admirers if self.p[i].alive and (m:=self.songs.get(i,{}).get(fact))
                and m.credit==x.id and m.win and m.expires>self.day]

    def sustain_legend(self,x,fact,n):
        if (not x.alive or x.beast or x.id in self.wards_by_song or x.values['immortality']<85
                or self.renown(x)<12 or not self.song_origins[fact].delta['win']):
            return
        keepers=self.supporters(x,fact)
        if (len(keepers)<12 or len({self.p[i].home for i in keepers})<3 or
                not any(self.p[i].career.trade=='song' for i in keepers)):
            return
        self.wards_by_song[x.id]=fact
        x.remembered_by_song=True
        self.verse('legend_lives',x.id,fact,prev=n,count=len(keepers))

    def remembered(self,x,source=0,reason='age'):
        fact=self.wards_by_song.get(x.id)
        if not fact or not x.alive or self.means(x,'death'):
            return 0
        keepers=self.supporters(x,fact)
        if not keepers:
            return 0
        witness=keepers[0]
        x.song_saved+=1
        return self.verse('legend_rescue',x.id,fact,witness,prev=self.songs[witness][fact].event,
                          refs=because((source,'blow')),count=len(keepers),cause=reason,saved=x.id)

    def kill_or_save(self,x,y,n,why):
        if not has(x,'gaze') and (saved:=self.remembered(y,n,why)):
            y.hurt=saved
            return saved
        return super().kill_or_save(x,y,n,why)

    def die(self,y,n,killer=None):
        super().die(y,n,killer)
        # Добровольная жертва может завершить жизнь в обход смертельного удара.
        self.wards_by_song.pop(y.id,None)
        y.remembered_by_song=False
        for fact in list(self.songs.get(y.id,{})):
            self.forget_version(y.id,fact)


def legend_profile(x):
    if not hasattr(x,'admirers'):
        return []
    lines=[f'Помнят победы — {len(x.admirers)}, поражения — {len(x.jeers)}',
           f'На вершине славы — {x.song_peak} слушателей']
    if x.posthumous:
        lines.append(f'Пересказов после смерти — {x.posthumous}')
    if x.song_stolen:
        lines.append(f'Присвоено чужих подвигов — {x.song_stolen}')
    if x.remembered_by_song:
        lines.append('Живёт, пока о подвиге помнят')
    if x.song_saved:
        lines.append(f'Память о подвиге спасала от смерти — {x.song_saved}')
    return lines


def legend_line(book,e):
    if e.kind not in LEGENDS:
        return None
    k,d,N,v,i,j=e.kind,e.delta,book.name,book.v,e.a,e.b
    hero=d.get('credit',i)
    if e.why in ('epic_win','epic_fail') and k in ('legend_origin','legend_told'):
        from .epics import FEATS
        feat=FEATS[book.w.log[d['fact']].delta['feat']]
        result='удалось' if d['win'] else 'не удалось'
        if k=='legend_origin':
            return 3,f'{N(j)} {v("видел",j)}, как {N(i,"d")} {result} {feat}'
        if d['distorted']:
            return 8,f'По ложному слуху, {N(hero,"d")} {result} {feat}'
        if d['posthumous']:
            return 9,f'После смерти {N(hero,"g")} ещё помнили, как {N(hero,"d")} {result} {feat}'
        verb=v('спел',i) if d['bard'] else v('рассказал',i)
        return 5,f'{N(i)} {verb} {N(j,"d")}, как {N(hero,"d")} {result} {feat}'
    if k=='legend_origin':
        return 3,f'{N(j)} {v("запомнил",j)} '+('подвиг ' if d['win'] else 'поражение ')+N(i,'g')
    if k=='legend_told':
        tale='победе' if d['win'] else 'поражении'
        if d['distorted']:
            return 8,f'{N(i)} {v("рассказал",i)} {N(j,"d")} небылицу о {tale} {N(hero,"g")}'
        if d['posthumous']:
            return 9,f'Даже после смерти {N(hero,"g")} о {tale} помнили. {N(i)} {v("рассказал",i)} об этом {N(j,"d")}'
        if d['bard']:
            return 5,f'{N(i)} {v("спел",i)} {N(j,"d")} о {tale} {N(hero,"g")}'
        return 4,f'{N(i)} {v("рассказал",i)} {N(j,"d")} о {tale} {N(hero,"g")}'
    if k=='legend_stolen':
        return 11,f'{N(i)} {v("выдал",i)} подвиг {N(e.c,"g")} за свой. {N(j)} {v("поверил",j)}'
    if k=='legend_reclaimed':
        return 10,f'Очевидец {N(i)} {v("раскрыл",i)} {N(j,"d")} правду о судьбе {N(hero,"g")}'
    if k=='legend_inspire':
        return 11,f'Услышав о подвиге {N(j,"g")}, {N(i)} {v("решил",i)} последовать примеру'
    if k=='legend_lives':
        return 12,f'Пока люди помнят подвиг {N(i,"g")}, смерть не властна над '+('ней' if book.w.p[i].female else 'ним')
    if k=='legend_lost':
        return 10,f'Подвиг забыли. {N(i)} снова '+('смертна' if book.w.p[i].female else 'смертен')
    if k=='legend_rescue':
        return 13,f'Память о подвиге спасла {N(i,"a")} от смерти'
    return 4,f'История о подвиге {N(i,"g")} стала забываться'


def legend_echoes(book):
    if not hasattr(book.w,'refrains'):
        return []
    last=max((n for n,_ in book.cards),default=book.a.after)
    choice=[]
    for n in book.w.refrains.get(book.a.vow,()):
        if n<=last:
            continue
        e=book.w.log[n]
        rank=dict(legend_rescue=13,legend_reclaimed=12,legend_stolen=11,legend_inspire=10,
                  legend_lives=9,legend_lost=8).get(e.kind,6 if e.delta.get('posthumous') else 0)
        if rank:
            choice.append((rank,n))
    if not choice:
        return []
    _,n=max(choice,key=lambda pair:(pair[0],-pair[1]))
    e=book.w.log[n]
    ids=[n]
    if e.kind in ('legend_reclaimed','legend_rescue'):
        cause=next((m for m,t in e.refs.items() if t=='correction'),None)
        if cause and cause>last and book.w.log[cause].kind in TRANSFER:
            ids.insert(0,cause)
    return [(m,legend_line(book,book.w.log[m])[1]) for m in ids]


def audit_legends(w):
    approval=defaultdict(Counter)
    scorn=defaultdict(Counter)
    for i,repertoire in w.songs.items():
        assert w.p[i].alive
        for fact,m in repertoire.items():
            assert w.log[m.event].delta['fact']==fact
            (approval if m.win else scorn)[m.credit][i]+=1
    for x in w.p.values():
        assert x.admirers==approval[x.id] and x.jeers==scorn[x.id]
    for e in w.log[1:]:
        if e.kind not in LEGENDS:
            continue
        d=e.delta
        assert 0<d['fact']<e.id and w.log[d['fact']].kind in DEEDS
        if e.kind=='legend_origin':
            assert e.loc==w.log[d['fact']].loc and e.b!=e.a
        elif e.kind in TRANSFER:
            prev=w.log[next(n for n,label in e.refs.items() if label=='chain')]
            assert prev.b==e.a and prev.day<e.day
            assert prev.delta['fact']==d['fact'] and prev.delta['depth']+1==d['depth']
            origin=w.song_origins[d['fact']]
            assert d['distorted']==(d['credit']!=origin.a or d['win']!=origin.delta['win'])
            assert not (d['distorted'] and w.p[e.a].taboo=='truth')
            assert e.a!=e.b and e.b!=origin.a
            assert d['posthumous']==bool(w.p[origin.a].death and w.p[origin.a].death<e.id)
            if e.kind=='legend_stolen':
                assert e.a==d['credit'] and e.a!=e.c and d['distorted']
        elif e.kind=='legend_lives':
            assert d['count']>=12 and w.song_origins[d['fact']].a==e.a
        elif e.kind=='legend_rescue':
            assert d['count']>0
