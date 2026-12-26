"""Вещь помнит подвиги разных владельцев. У неё одна физическая копия.

Ключ — первое событие о подвиге вещи. Это отдельная от торговых партий
история. Кованый легендарный меч продолжает жить по правилам гильдий.
"""
from ..creatures.kinds import has
from dataclasses import dataclass, field, replace

from ..base.gear import Item


EVENTS={'relic_mark','relic_awake','relic_will','relic_pass','relic_lost','relic_found_gear'}
NAMES={'hunt':('Костолом','Волчий зуб','Ворон','Гроза','Охотник','Дикий мёд',
               'Клык','Мститель','Вьюга','Рысь','Белый ветер','Синица','Чёрный гром','Зверобой',
               'Гончая','Пепел','Волчий вой','Тень','Жало','Кровавая луна','Оса','Перун'),
       'dragon':('Драконья погибель',),'tribute':('Последняя дань',),
       'shield':('Верность','Несокрушимость','Братство'),
       'rescue':('Свобода','Рассвет','Надежда','Вторая жизнь','Отвага','Страж','Возвращение','Первый свет')}
SLOTS=('weapon','armor')


@dataclass
class Relic:
    item: Item
    slot: str
    owner: int
    name: str
    place: int = 0
    history: list[int] = field(default_factory=list)
    power: int = 0
    will: str = ''
    charge: int = 0
    protected: dict[int,int] = field(default_factory=dict)


class RelicMixin:
    def __init__(self,*args,**kw):
        self.relics={}
        self.lost_gear={}
        self._taken_titles=set()
        super().__init__(*args,**kw)
        self._taken_titles.update(a.name for a in self.antiques.values())

    def _new_title(self,why,index):
        # Сначала перебираем словарь подвига, затем различаем тёзок номером.
        # Даже после утраты и смены владельца имя остаётся за экземпляром.
        names=NAMES[why]
        for offset in range(len(names)):
            title=names[(index+offset)%len(names)]
            if title not in self._taken_titles:
                break
        else:
            base=names[index%len(names)]
            number=2
            while (title:=f'{base} {number}') in self._taken_titles:
                number+=1
        self._taken_titles.add(title)
        return title

    def _worn(self,item):
        return self.relics.get(item.source) if item and not item.lot else None

    def _relic_note(self,r,kind,a,b,why,cause,**delta):
        refs={cause:'blow' if kind=='relic_will' else 'cause'}
        if r.history:
            refs.setdefault(r.history[-1],'previous')
        elif r.item.source:
            refs.setdefault(r.item.source,'kit')
        arcs=[self.current[i] for i in dict.fromkeys((a,b,self.captain.get(a))) if i in self.current]
        for arc in arcs:
            refs.setdefault(arc.vow,'vow')
        key=r.history[0] if r.history else len(self.log)
        n=self.record(kind,a,b,why=why,refs=refs,loc=self.log[cause].loc,
                      relic_id=key,gear=r.item.name,title=r.name,slot=r.slot,origin=cause,
                      power=r.power,will=r.will,charge=r.charge,**delta)
        r.history.append(n)
        for arc in arcs:
            arc.history.append(n)
        return n

    record_kinds = {'kill','epic_win','sacrifice','release','pulled_out'}

    def after_record(self, e):
        n = e.id
        if e.kind=='kill':
            target=self.p[e.b]
            if has(target,'hoards'):
                self._relic_deed(e.a,n,'dragon')
            elif target.beast and e.b in self.dangers:
                self._relic_deed(e.a,n,'hunt')
        elif e.kind=='epic_win' and e.delta.get('feat')=='tribute':
            self._relic_deed(e.a,n,'tribute')
        elif e.kind=='sacrifice':
            self._relic_deed(e.b,n,'shield',e.a)
        elif e.kind in ('release','pulled_out'):
            patient=e.delta.get('free') or e.b
            if patient and patient!=e.a:
                self._relic_deed(e.a,n,'rescue',patient)

    def _relic_deed(self,i,cause,why,patient=0):
        x=self.p[i]
        if x.beast or not x.alive:
            return
        # Заслуга относится к надетой вещи. Запасное оружие не участвует.
        slot='armor' if patient else 'weapon'
        if slot=='weapon' and x.id in self.armed:
            slot='armor'
        if slot=='armor' and x.hero.quirk=='bare':
            return
        item=x.equipment[slot]
        if not item or item.lot or item.quality>4:
            return
        r=self._worn(item)
        if not r:
            r=Relic(item,slot,i,self._new_title(why,cause+i))
        before=r.power
        dragon=why in ('dragon','tribute')
        r.power=min(4,r.power+(3 if dragon else 1))
        if before==r.power and not dragon and not patient:
            return
        n=self._relic_note(r,'relic_mark',i,patient,why,cause,before=before,quality=item.quality)
        if patient:
            r.protected[patient]=n
        if not before:
            # Эпическое качество сохраняет вещь при обычных заказах кузнецу.
            # Дальнейшие заслуги меняют лишь её силу, не чеканят новых клинков.
            x.equipment[slot]=r.item=replace(item,source=n,quality=4)
            self.relics[n]=r
        if not r.will and r.power>=2:
            r.will='guard' if slot=='armor' else 'parry'
            r.charge=1
            self._relic_note(r,'relic_awake',i,0,r.will,n)

    def power_refs(self,x):
        refs=super().power_refs(x)
        for slot in SLOTS:
            r=self._worn(x.equipment[slot])
            if r:
                refs.setdefault(r.history[-1],'kit')
        return refs

    def strike(self,x,target,spare=False):
        hit=super().strike(x,target,spare)
        weapon=self._worn(x.reserve_weapon if spare else x.equipment['weapon'])
        armor=self._worn(target.equipment['armor']) if hit['defense'] is not None else None
        if weapon:
            hit['attack']+=weapon.power
            hit['relic_attack']=weapon.item.source
        if armor:
            hit['block']+=armor.power*.75
            hit['relic_guard']=armor.item.source
        if weapon or armor:
            hit['net']=max(.25,hit['attack']*(1-hit['resist'])-hit['block'])
        return hit

    def kill_or_save(self,x,y,n,why):
        if not y.beast and not y.remembered_by_song and not self.means(y,'death') and not has(x,'gaze'):
            # Чары вспыхивают только один раз за всю историю вещи. Латы
            # помнят и спасённого человека, даже если владелец сменился.
            armor=self._worn(x.equipment['armor'])
            if armor and armor.charge and y.id in armor.protected and x.hero.quirk!='bare':
                armor.charge=0
                m=self._relic_note(armor,'relic_will',x.id,y.id,'refuse',n,saved=y.id)
                self.log[m].refs[armor.protected[y.id]]='memory'
                y.hurt=m
                return m
            for slot in SLOTS:
                r=self._worn(y.equipment[slot])
                if r and r.charge and (slot!='armor' or y.hero.quirk!='bare'):
                    r.charge=0
                    y.hurt=self._relic_note(r,'relic_will',y.id,x.id,r.will,n,saved=y.id)
                    return y.hurt
        return super().kill_or_save(x,y,n,why)

    def _can_receive(self,x,r,loc):
        if not self.adult(x) or not self.local(x,loc):
            return False
        item=x.equipment[r.slot]
        return not item or (not item.lot and item.quality<=4 and not self._worn(item))

    def die(self,y,n,killer=None):
        super().die(y,n,killer)
        # Гильдия к этому моменту уже сняла проданный или завещанный клинок.
        loc=self.log[n].loc
        for slot in SLOTS:
            r=self._worn(y.equipment[slot])
            if not r:
                continue
            dest=next((self.p[i] for i in self.kin(y)
                       if self._can_receive(self.p[i],r,loc)),None)
            if dest:
                y.equipment[slot],dest.equipment[slot]=dest.equipment[slot],r.item
                r.owner=dest.id
                self._relic_note(r,'relic_pass',dest.id,y.id,'estate',n)
            else:
                y.equipment[slot]=None
                r.owner,r.place=0,loc
                self.lost_gear[r.item.source]=r
                self._relic_note(r,'relic_lost',y.id,0,'estate',n)

    def life_month(self):
        super().life_month()
        if self.t%4:
            return
        for key,r in list(self.lost_gear.items()):
            candidates=(self.p[i] for i in self.targets(r.place))
            finder=max((x for x in candidates if self._can_receive(x,r,r.place)),
                       key=lambda x:(not x.simple,x.career.rank),default=None)
            if not finder:
                continue
            lost=r.history[-1]
            finder.equipment[r.slot]=r.item
            r.owner,r.place=finder.id,0
            del self.lost_gear[key]
            self._relic_note(r,'relic_found_gear',finder.id,self.log[lost].a,'find',lost)


def line(book,e):
    if e.kind not in EVENTS:
        return None
    d=e.delta
    N,v=book.name,book.v
    title=f'«{d["title"]}»'
    a,b=e.a,e.b
    gear=d['gear']
    acc={'мантия':'мантию','кольчуга':'кольчугу'}.get(gear,gear)
    ending={'мантия':'а','кольчуга':'а','копьё':'о','латы':'и'}.get(gear,'')
    if e.kind=='relic_mark':
        if d['before']==4 and b:
            return 9,f'{gear} {title} запомнил{ending} {N(b,"a")}'
        if e.why=='rescue':
            prefix=f'После спасения {N(b,"g")}'
        else:
            prefix={'dragon':'После гибели дракона','tribute':'После отмены дани дракону',
                    'hunt':'После победы над чудовищем','shield':'После защиты спутника'}[e.why]
        if d['before']==4:
            return 10,f'{gear} {title} послужил{ending} {N(a,"d")} и против дракона'
        if d['before']:
            return 9,f'{prefix} {gear} {title} стал{ending} сильнее'
        return 10,f'{prefix} {gear} {N(a,"g")} получил{ending} имя {title}'
    if e.kind=='relic_awake':
        verb='обрел'+ending if ending else 'обрёл'
        return 12,f'{gear} {title} {verb} собственную волю'
    if e.kind=='relic_will':
        if e.why=='refuse':
            return 14,f'Помня {N(b,"a")}, {gear} {title} не дал{ending} {N(a,"d")} нанести смертельный удар'
        how='принял' if e.why=='guard' else 'отбил'
        verb='умолкл'+ending if ending else 'умолк'
        return 14,f'{gear} {title} сам{ending} {how}{ending} смертельный удар за {N(a,"a")} и {verb}'
    if e.kind=='relic_pass':
        return 11,f'{N(a)} {v("унаследовал",a)} {acc} {title} после смерти {N(b,"g")}'
    if e.kind=='relic_lost':
        if e.why=='discard':
            return 7,f'{N(a)} {v("снял",a)} {acc} {title} из-за проклятия'
        return 7,f'После смерти {N(a,"g")} {gear} {title} остал{ending}{"сь" if ending else "ся"} без хозяина'
    if d.get('discarded'):
        return 10,f'{N(a)} {v("подобрал",a)} {acc} {title}'
    return 10,f'На месте смерти {N(b,"g")} {N(a)} {v("подобрал",a)} {acc} {title}'


def audit(w):
    if not hasattr(w,'relics'):
        return
    titles=[r.name for r in w.relics.values()]+[a.name for a in w.antiques.values()]
    assert len(titles)==len(set(titles))
    seen={}
    for x in w.p.values():
        for item in (x.equipment['weapon'],x.equipment['armor'],x.reserve_weapon):
            if item and not item.lot and item.source in w.relics:
                r=w.relics[item.source]
                assert item is r.item and not item.lot and x.alive
                assert item.source not in seen
                seen[item.source]=x.id
    for key,r in w.relics.items():
        assert r.item.source==key==r.history[0] and r.item.quality==4
        assert r.owner==seen.get(key,0)
        assert (not r.owner)==(key in w.lost_gear)
        assert r.owner or w.lost_gear[key] is r
        assert 0<=r.charge<=1 and bool(r.will)==(r.power>=2)
        assert r.history==sorted(set(r.history))
        power=charge=last=0
        owner=w.log[key].a
        awake=False
        for n in r.history:
            e=w.log[n]
            d=e.delta
            assert d['title']==r.name
            assert e.kind in EVENTS and d['relic_id']==key and d['origin'] in e.refs
            assert not last or last in e.refs
            source=w.log[d['origin']]
            if e.kind=='relic_pass':
                assert owner==e.b and w.p[e.b].death==source.id
                owner=e.a
            elif e.kind=='relic_found_gear':
                assert not owner and source.kind=='relic_lost' and source.a==e.b
                owner=e.a
            assert owner==e.a
            if e.kind=='relic_lost':
                if e.why=='discard':
                    assert source.kind=='harm_choice' and source.why=='discard' and source.a==e.a
                    assert source.delta['relic_id']==key
                else:
                    assert w.p[e.a].death==source.id
                owner=0
            elif e.kind=='relic_mark':
                if e.why in ('hunt','dragon'):
                    assert source.kind=='kill' and source.a==owner and w.p[source.b].beast
                    assert (e.why=='dragon')==(has(w.p[source.b],'hoards'))
                elif e.why=='tribute':
                    assert source.kind=='epic_win' and source.delta['feat']=='tribute'
                elif e.why=='shield':
                    assert source.kind=='sacrifice' and (source.a,source.b)==(e.b,owner)
                else:
                    assert source.kind in ('release','pulled_out') and source.a==owner
                    assert (source.delta.get('free') or source.b)==e.b
                assert d['before']==power
                power=min(4,power+(3 if e.why in ('dragon','tribute') else 1))
            elif e.kind=='relic_awake':
                assert not awake and power>=2
                awake=True
                charge=1
            elif e.kind=='relic_will':
                assert charge==1 and d['saved'] in (e.a,e.b)
                charge=0
            assert (d['power'],d['charge'])==(power,charge)
            last=n
        assert (r.power,r.charge,r.owner)==(power,charge,owner)
