"""Личная цена чуда. Близкого называют до согласия и не заменяют другим."""
from ..people.reasons import link


class Toll:
    def person37(self,x,price,ward):
        if price in ('memory','estrangement'):
            return ward
        if price=='child_years':
            adults=(self.p[j] for j in x.children if self.p[j].alive and
                    not self.p[j].beast and self.adult(self.p[j]) and self.age_years(self.p[j])>=18)
            oldest=max(adults,key=self.age_years,default=None)
            return oldest.id if oldest else 0
        return 0

    def choose_price37(self,x,wish,target,ward,organ=None):
        """Дьявол сравнивает привязанности, занятия и то, чем добиваются цели."""
        scars=self.scars.get(x.id,{})
        organ=getattr(organ,'kind',organ)
        values=x.values
        trade=x.career.trade
        stakes={}

        def bid(key,weight):
            if key in scars or key==self.promised.get(x.id):
                return
            if key in ('eye','sight') and (organ=='basilisk' or 'sight' in scars):
                return
            stakes[key]=max(stakes.get(key,0),weight)

        # Смерть уже могла разорвать брак или дружбу.
        past=self.departed.get(ward,{})
        close=(ward and ward!=x.id and ward in self.p and not self.p[ward].beast and
               (ward in (*x.parents,*x.children,x.spouse,*self.kin(x),*x.friends)
                or x.id in past.get('family',()) or x.id in past.get('friends',())))
        if close:
            if (x.id,ward) not in self.excluded:
                bid('memory',90+values['family']//3+8*(wish=='avenge'))
            if (ward,x.id) not in self.excluded and (self.p[ward].alive or wish=='return_dead'):
                bid('estrangement',82+values['fame']//4+15*(wish=='return_dead'))
        if (wish=='youth' or values['immortality']>=80 and organ in ('troll','spider','firebird')):
            if self.person37(x,'child_years',0):
                bid('child_years',100+values['family']//4)
        if self.adult(x) and (not x.female or self.age_years(x)<=41) and (
                x.spouse or any(g.key=='family' and not (g.end or g.cancelled) for g in x.goals)):
            bid('lineage',60+values['family']//3+12*(wish in ('ransom','heal','return_dead')))
        if wish in ('revelation','influence','revolt') or self.ruler(x.id):
            bid('gullible',63+max(values['authority'],values['knowledge'])//3)
        if self.companions(x) or x.service or x.odd=='crowd':
            bid('shadow',70+2*x.traits[1])
        if x.friends and x.charm>=x.leadership:
            bid('laugh',47+x.charm//2+min(15,len(x.friends)*3))
        if wish in ('revolt','influence'):
            bid('voice',65+x.leadership//2)
        if x.fear=='death' or (x.fear=='creature' and wish in ('hunt','save','epic')):
            bid('fear',85-x.traits[0])
        if trade in ('magic','necromancy') and self.can_work(x):
            bid('magic',78+x.career.rank//5)
        # Опыт определяет, насколько ценен навык. При высокой привязанности к
        # ремеслу плата может оказаться тяжелее потери отдельной способности.
        if self.profession(x)!='novice' and x.career.rank>=50:
            bid('craft',x.career.rank//2+values['knowledge']//2)
        for loss,trades in (('smell',('medicine','food')),('hearing',('song','guard')),
                            ('hand',('forging','mining','timber')),('eye',('hunting','scout')),
                            ('sight',('letters',))):
            if trade in trades:
                bid(loss,63+x.career.rank//4)
        if target in self.p and not self.local(self.p[target],x.home):
            bid('leg',54+values['adventure']//5)
        if wish in ('hunt','avenge','save','epic','revolt'):
            bid('hand',49+2*x.traits[0])
        bid('sleep',43+values['freedom']//5)
        return max(stakes,key=stakes.get,default=None)

    def offer_price(self,x,target,ward,wish,refs,price,due):
        n=super().offer_price(x,target,ward,wish,refs,price,due)
        self.log[n].delta['person']=self.person37(x,price,ward)
        return n

    def price_cost(self,x,price):
        if price in ('estrangement','lineage','child_years'):
            return (12 if price!='child_years' else 16)+x.values['family']//5
        if price=='gullible':
            return 12+x.values['knowledge']//7
        return super().price_cost(x,price)

    def barren37(self,mother,father):
        for parent,partner in ((mother,father),(father,mother)):
            n=self.scars.get(parent.id,{}).get('lineage')
            if n:
                self.action(parent,n,'barren',partner.id,decision=False)
                return True
        return False

    def apply_rule(self,x,n,op,arg,cause,other):
        e=self.log[n]
        person=e.delta.get('person')
        if op not in ('forget','estrange','age_child') or not person:
            return super().apply_rule(x,n,op,arg,cause,other)
        # У возвращённого из могилы новая жизнь со своим номером.
        j=self.returned37.get(person,person)
        y=self.p[j]
        if op=='age_child':
            if not y.alive or y.beast:
                y=x
            before=self.age_years(y)
            self.age_delta[y.id]+=40
            e.delta['aged']=y.id
            self.action(x,n,'age_child',y.id,cause,decision=False,
                        before=before,after=self.age_years(y))
        elif op=='estrange':
            if y.alive and not y.beast:
                self.forget_people(y,n,[x.id],cause)
            else:
                self.action(x,n,'already_dead',j,cause,decision=False)
        else:
            self.forget_people(x,n,[j],cause)

    def restore(self,spirit,x):
        n=super().restore(spirit,x)
        if n and self.log[n].kind=='restore':
            source=link(self.log[n],'cause')
            loss=self.log[n].delta['loss']
            if loss=='estrangement':
                for (i,j),m in list(self.forgotten.items()):
                    if j==x.id and self.log[m].delta.get('source')==source and self.p[i].alive:
                        self.recognize(self.p[i],j,n,'restore')
            if loss=='child_years' and source and (i:=self.log[source].delta.get('aged')):
                if self.p[i].alive:
                    self.age_delta[i]-=40
                    self.log[n].delta['restored_years']=i
        return n
