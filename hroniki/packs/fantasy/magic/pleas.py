"""Личные просьбы о чуде. Проверяем доступность до заключения сделки."""
from dataclasses import replace

from engine.model import because
from engine.runtime import YEAR, SEASON
from ..data.troubles_data import LOSSES
from ..people.vocations import BattleRole, JOBS, RITES


class Wonders:
    def __init__(self,*args,**kwargs):
        self.returned = {}
        super().__init__(*args,**kwargs)

    def hardship(self,y,n):
        # Покупка костыля или амулета сама по себе не доказывает безвыходность.
        # Ищем в цепочке последствий конкретный срыв или повторяющийся ущерб.
        latest=self.journal_tail.get(n,0)
        while latest:
            action=self.log[latest]
            if action.why not in ('buy','gift','invite','confide','helper','deceive','route'):
                return latest
            if action.why=='gift' and y.money<self.price(y,'buy'):
                return latest
            latest=next((j for j,r in action.refs.items() if r=='consequence'),0)
        return 0

    def personal37(self):
        # У могилы просят вернуть недавно погибшего, а не любого из всех предков.
        # Уже занятое тело или ушедшая в иной мир душа не продаются второй раз.
        for site, graves in self.burials.items():
            for i, death in graves.items():
                loss = self.log[death]
                if self.day-loss.day>YEAR or not self.available_grave(i,site):
                    continue
                y = self.p[i]
                past = self.departed.get(i)
                if not past or hasattr(y,'former') or loss.why=='age':
                    continue
                for j in dict.fromkeys(past['family']+past['friends']):
                    x = self.p[j]
                    if (not self.adult(x) or not self.local(x,site) or j in self.offered
                            or j==past['killer'] or j in past['grudges'] or i in x.enemies
                            or (j,i) in self.excluded):
                        continue
                    close = j==past['spouse'] or i in x.children
                    if not close and i not in x.parents and i not in x.friends:
                        continue
                    grief = x.values['family'] + 3*x.traits[1] + 12*close
                    if grief<90:
                        continue
                    refusal = (j,i) in self.requests_dead
                    yield (x,'return_dead',i,i,death, min(115,55+grief//3+9*refusal),
                           'denied' if refusal else 'bereaved')

        for y in self.p.values():
            if y.beast or not self.local(y,y.home) or y.id in self.stone:
                continue
            if (self._recent_wound(y) and self.day-self.log[y.hurt].day>=SEASON
                    and y.id not in self._troll_blood):
                # Только незалеченная рана. Не отнимаем работу у местного лекаря.
                if not any(self.profession(self.p[j])=='healer' and self.can_work(self.p[j])
                           and j!=y.id and j not in y.enemies for j in self.targets(y.home)):
                    for j in (*y.parents,y.spouse,*y.children):
                        if not j or j in self.offered or (j,y.id) in self.excluded:
                            continue
                        x=self.p[j]
                        if (not self.adult(x) or not self.together(x,y)
                                or y.id in x.enemies or x.id in y.enemies):
                            continue
                        care=x.values['family']+3*x.traits[1]+10*(y.id in x.children)
                        if care>=85:
                            yield x,'heal',y.id,y.id,y.hurt,55+care//3,'untreated'

            i=y.id
            if i in self.offered or not self.adult(y):
                continue
            curse=self.hexes.get(i)
            if (curse and curse in self.observations and self.day-self.log[curse].day>=YEAR
                    and not self.can_lift(i,curse) and self.hardship(y,curse)
                    and (y.values['freedom']>=65 or self.log[curse].delta['trouble']=='moon'
                         or self.log[self.hardship(y,curse)].why in ('miss_work','withdraw','forget'))):
                yield y,'cleanse',i,0,curse,71+y.values['freedom']//4,'bound'
            for key,n in self.scars.get(i,{}).items():
                if (key not in ('hand','sight','eye','leg','magic','voice','hearing','smell')
                        or n in self.adapted or self.day-self.log[n].day<SEASON
                        or self.log[n].delta.get('origin_type') in ('graft','pact')):
                    continue
                trade=y.career.trade in LOSSES[key].trade
                if not trade and (key not in ('sight','leg','hand') or
                                  not (self.hardship(y,n) or i in self.current)):
                    continue
                yield (y,'restore',i,0,n,69+max(y.values['knowledge'],y.values['freedom'])//5
                       + 9*trade,'livelihood' if trade else 'disabled')
            if (i in self.undying or self.means(y,'death') or y.fear!='death'
                    or y.values['immortality']<75):
                continue
            age=self.age_years(y)
            if age>=62:
                # У стартовых жителей нет записи о рождении. Отдельное основание
                # нужно и для них. Это может быть смерть близкого в старости.
                loss=next((self.p[j].death for j in (*y.parents,*y.friends)
                           if j and self.p[j].death and self.log[self.p[j].death].why=='age'
                           and (i,j) not in self.excluded),0)
                cause=loss or y.birth_event or y.career.last
                if cause:
                    yield y,'youth',i,0,cause,min(110,age+y.values['immortality']//4),'aging'

    def fulfil(self,x,wish,target,ward,cause,pact):
        y=self.p[target]
        refs={pact:'pact',cause:'cause'}
        if wish=='return_dead':
            return self.second_life37(x,y,cause,pact)
        if wish=='heal':
            assert y.hurt==cause and self._recent_wound(y) and self.together(x,y)
            y.hurt=0
            return self.record('devil_heal',x.id,y.id,self.devil.id,why=wish,refs=refs)
        if wish=='youth':
            before=self.age_years(x)
            assert before>=62
            self.age_delta[x.id]-=80
            return self.record('devil_youth',x.id,self.devil.id,why=wish,refs=refs,
                               before=before,after=self.age_years(x))
        if wish=='cleanse':
            assert self.hexes[x.id]==cause and cause in self.observations
            self.hexes.pop(x.id)
            return self._mark(x,'cleanse',self.devil.id,cause,paid=0,refs={pact:'pact'})
        if wish=='restore':
            key=self.log[cause].delta['loss']
            assert self.scars[x.id][key]==cause
            del self.scars[x.id][key]
            return self.record('devil_restore',x.id,self.devil.id,why=wish,loss=key,refs=refs)
        raise ValueError(wish)

    def second_life37(self,x,y,death,pact):
        # Смерть и наследование уже произошли. Сохраняем в старой жизни права
        # наследников, все расчёты и старые поручения. Вторая жизнь получает
        # собственный номер, имя прежнее. Карьера не восстанавливает титулы.
        site=self.log[death].loc
        assert self.local(x,site) and self.available_grave(y.id,site) and y.death==death
        assert not hasattr(y,'former') and y.id not in self.returned
        self.burials[site].pop(y.id)
        self.fallen.pop(y.id,None)
        self.spent_graves.add(death)
        parents=tuple(self.returned.get(i,i) for i in y.parents)
        z=self.add(site,(self.t-y.born)//4,y.female,parents)
        self.returned[y.id]=z.id
        z.former,z.epithet=y.id,''
        z.born=y.born
        self.age_delta[z.id]=self.age_delta[y.id]
        for attr in ('traits','odd','dream','fear','intellect','taboo','faith',
                     'charm','leadership','ambition','simple','innate_quirk'):
            setattr(z,attr,getattr(y,attr))
        # Новое тело сохраняет прежнюю решимость и её причину.
        if y.id in self.awakened_by:
            self.awakened_by[z.id]=self.awakened_by[y.id]
        z.values=y.values.copy()
        z.skills=y.skills.copy()
        z.spend(z.money)
        z.equipment=dict.fromkeys(z.equipment)
        z.reserve_weapon=None
        z.children=list(dict.fromkeys(self.returned.get(i,i) for i in y.children))
        for j in z.children:
            child=self.p[j]
            if child.alive:
                child.parents=tuple(z.id if i==y.id else i for i in child.parents)
        n=self.record('second_life',x.id,y.id,z.id,why='return_dead',
                      refs=because((pact,'pact'),(death,'death'),(y.career.last,'experience')),
                      former=y.id,returned=z.id)
        # Не восстанавливаем старые клятвы и брак. Бывшие супруги могут
        # вступить в новый брак, только если оба по-прежнему свободны.
        for j in (*self.departed[y.id]['friends'],self.departed[y.id]['spouse']):
            j=self.returned.get(j,j)
            if j and self.p[j].alive and not self.p[j].beast and (j,y.id) not in self.excluded:
                z.friends[j]=self.p[j].friends[z.id]=n
        craft=replace(y.career,last=n,entry=n,oath=0,dragon=0)
        if craft.key in RITES:
            craft.job=JOBS['warrior']
            craft.trade=self.d.TRADES[craft.job]
        z.career=craft
        z.occupations=[(0,z.job)]
        z.hero=BattleRole(z,z.innate_quirk)
        self.outfit(z)
        self.wakeup(z)
        return n
