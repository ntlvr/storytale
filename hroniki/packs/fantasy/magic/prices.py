"""Выбор из существующих цен и воспоминаний на момент смерти."""
from ..people.skills import skilled
from engine.model import because
from engine.runtime import SEASON


class Prices:
    def __init__(self,*a,**kw):
        self.service34={}
        super().__init__(*a,**kw)

    def price34(self,x,a,close,organ=None):
        vow=self.log[a.vow] if a else None
        wish=a.key if a else None
        scars=self.scars.get(x.id,{})
        trade=x.career.trade
        team=self.companions(x)
        # Дьявол берёт то, чем проситель рассчитывает добиться своего.
        # Вторая цена нужна при уже уплаченной первой.
        options=[]
        if close and wish in ('save','avenge') and (x.id,vow.c) not in self.excluded:
            options.append('memory')
        if wish=='revolt':
            if team or x.service or x.odd=='crowd':
                options.append('shadow')
            if x.friends and x.charm>=x.leadership:
                options.append('laugh')
            options.extend(('voice','hand'))
        else:
            if trade in ('magic','necromancy') and self.can_work(x):
                options.append('magic')
            if organ and not a:
                # Без обета цена бьёт по страху просителя или его ремеслу.
                if x.fear=='death' and organ in ('spider','troll','firebird'):
                    options.append('fear')
                if trade in ('medicine','food'):options.append('smell')
                if trade in ('hunting','scout'):options.append('eye')
                if trade=='song':options.append('voice')
                if trade=='guard':options.append('hearing')
                if trade=='letters':options.append('sight')
                if trade in ('forging','mining','timber'):options.append('hand')
                if team:options.append('shadow')
                if self.qualified(x) and x.career.rank>=50:options.append('craft')
                options.append('sleep')
            if wish=='hunt':
                if trade in ('hunting','scout'):options.append('eye')
                if trade in ('guard','song'):options.append('hearing')
                if trade in ('medicine','food') and self.log[a.vow].b in self.habits30:
                    # Приманку нужно суметь приготовить ещё раз.
                    h=self.habits30[self.log[a.vow].b]
                    gift=h.personal.get(x.id)
                    if gift and self.log[gift].why=='meal':options.append('smell')
                if self.qualified(x) and x.career.rank>=50:options.append('craft')
                if x.fear=='death' and x.traits[0]<5:options.append('fear')
            if team:options.append('shadow')
            if a and a.failures>1:options.append('sleep')
            if trade in ('forging','mining','timber'):options.append('hand')
            if vow and vow.b and not self.local(self.p[vow.b],x.home):options.append('leg')
            options.extend(('sight','hand','sleep'))
        return next((k for k in options if k not in scars and
                     not (k=='eye' and 'sight' in scars) and
                     not (organ=='basilisk' and k in ('eye','sight'))),None)

    def snapshot(self,x,killer=0,death=0):
        past=super().snapshot(x,killer,death)
        if death:
            # Смерть и наследование очищают часть этих указателей.
            past.update(owed=dict(self.debts29.get(x.id,{})),secret=self.secrets.get(x.id,0),
                        loans=dict(x.debts),pending=[(g.key,g.b,g.c,g.start) for g in x.goals
                        if not g.end and not g.cancelled and g.key in ('save','avenge','repay')])
        return past

    def wishes34(self,r,mage,y,p):
        """Чего может хотеть поднятый y. p — снимок его жизни на миг смерти
        (snapshot). Выход: {желание: (очки, чего касается)}. Желания равноправны: какое
        победит, решают его нрав и ценности, а не место в списке."""
        i,j=y.id,r.id
        v,near=y.values,lambda k:self.together(r,self.p[k])
        out={}
        # Память о последнем ударе позволяет узнать убийцу, но не делает
        # казнь на войне или самооборону убийством.
        killer=p['killer']
        if (killer and killer!=j and self.p[killer].alive and not self.p[killer].beast
                and self.log[p['death']].delta.get('liability')=='murder' and not self.ban(j,'hear')):
            out['revenge']=20+v['justice']//2+4*y.traits[3],killer
        if p['secret'] and not self.ban(j,'hear'):
            out['secret']=25+v['justice']//3+2*y.traits[1],p['secret']
        loan=next(((k,row) for k,row in p['loans'].items() if k!=j and near(k) and self.budget(r)>0),None)
        if loan:
            out['arrears']=20+v['justice']//3+3*y.traits[1],loan
        ward=next(((b,c,source) for key,b,c,source in p['pending'] if key=='save' and j not in (b,c)
                   and self.p[c].alive and self.p[c].prisoner==b and self.knows_capture(r,self.p[c])
                   and not any(g.key==key and g.c==c and not (g.end or g.cancelled) for g in r.goals)),None)
        if ward:
            out['rescue']=30+v['family']//2,ward
        foe=next(((k,n) for k,n in p['grudges'].items() if k not in (i,j,killer) and n and near(k)
                  and k not in r.friends),None)
        if foe:
            out['grudge']=14+5*y.traits[3],foe
        favour=self.favour34(r,y,p)
        if favour:
            out['favour']=20+4*y.traits[1],favour
        vow=self.log[p['vow']].b if p['vow'] else 0
        if vow not in (0,j) and vow in self.p and self.p[vow].alive:
            out['unfinished']=22+v['fame']//3+2*y.traits[0],vow
        if j in p['friends'] and j not in p['family'] or v['freedom']>=75:
            # Вернули без спроса: дружба кончилась, просит покоя.
            out['estranged']=16+v['freedom']//3,i
        if j in p['children'] and self.budget(r)>=self.d.JOB_PAY:
            out['upkeep']=18+v['family']//4+2*y.traits[1],mage.id
        if self.budget(r)>=self.d.JOB_PAY:
            out['feast']=8+v['wealth']//3+2*y.traits[2],i
        # До первой выполненной работы тело остаётся в услужении.
        out['service']=24+v['knowledge']//6,mage.id
        return out

    def favour34(self,r,y,p):
        """Кому покойник остался должен услугу. Выход: (кому, событие-долг,
        вернуть ли деньгами сразу) или None."""
        i,j=y.id,r.id
        for k,proof in p['owed'].items():
            if (k in (i,j) or not proof or not self.p[k].alive or (j,k) in self.forgotten
                    or self.log[proof].kind=='graduation' and not self.together(r,self.p[k])):
                continue
            if k not in self.debts29[j]:
                return k,proof,False
            old=self.debts29[j][k]
            if (self.log[old].kind=='old_obligation' and self.log[old].c==i
                    and self.together(r,self.p[k]) and self.budget(r)>=self.d.JOB_PAY):
                return k,old,True

    def cost34(self,r,mage,y,p,ask,binding):
        """Цена возвращения (правило PV 10: родной возвращается с подвохом).
        r просил поднять, mage поднял, y поднят. Ставит одно событие
        return_cost и исполняет его последствия."""
        i,j=y.id,r.id
        def cost(why,other,proof=0,**kw):
            return self.record('return_cost',j,i,other,why=why,
                refs=because((proof,'past'),(p['death'],'death'),(ask,'request'),(binding,'binding')),**kw)
        if j in p['grudges'] or (i,j) in self.forgotten:
            # Врагу или забытому человеку покойник ничего не должен.
            n=cost('stranger',i,p['grudges'].get(j))
            self.feel(j,mage.id,'hatred',70,n)
            self.release_body(i,n,'rest')
            return
        wishes=self.wishes34(r,mage,y,p)
        why=self.answer(y,'return',{k:score for k,(score,_) in wishes.items()})
        about=wishes[why][1]
        if why=='revenge':
            from ..telling.tidings import Message
            n=cost('revenge',about)
            self.hear(r,Message(p['death'],'letter',r.home,j,r.clan,about,i,n))
        elif why=='secret':
            mask=self.log[about]
            n=cost('secret',mask.b,mask.id)
            self.feel(j,i,'hatred',50,n)
            self.release_body(i,n,'rest')
        elif why=='arrears':
            k,(amount,proof)=about
            paid=min(self.budget(r),amount)
            self._move_cash(r,self.p[k],cost('arrears',k,proof,paid=paid),paid)
        elif why=='rescue':
            b,c,source=about
            self.aim(r,'save',b,c,cost('unfinished',b,source,ward=c),60+r.traits[1])
        elif why=='grudge':
            self.feel(j,about[0],'hatred',35,cost('grudge',*about))
        elif why=='favour':
            k,proof,cash=about
            if cash:
                self._move_cash(r,self.p[k],cost('favour',k,proof,paid=self.d.JOB_PAY),self.d.JOB_PAY)
                self.debts29[j].pop(k)
            else:
                self.debts29[j][k]=cost('favour',k,proof)
        elif why=='unfinished':
            r.blocked=max(self.t+2,r.blocked)
            cost('unfinished',about,p['vow'],until=r.blocked)
        elif why=='estranged':
            n=cost('estranged',i)
            r.friends.pop(i,None)
            self.feel(j,i,'friendship',-75,n)
            self.release_body(i,n,'rest')
        elif why=='feast':
            # Поминки по самому себе: деньги просителя уходят соседям.
            pay=self.d.JOB_PAY
            host=max((self.p[k] for k in self.targets(r.home) if k!=j and skilled(self.p[k],'host')),
                     key=lambda h:h.career.rank,default=mage)
            self._move_cash(r,host,cost('feast',host.id,paid=pay),pay)
        elif why=='upkeep':
            self._move_cash(r,mage,cost('upkeep',mage.id,paid=self.d.JOB_PAY),self.d.JOB_PAY)
        else:
            self.service34[i]=cost('service',mage.id)

    def release_body(self,i,cause,reason):
        n=self.service34.pop(i,0)
        if n:
            z=self.risen[i]
            cause=self.record('service_due',z.owner,i,self.log[n].a,why='served' if z.shifts else reason,
                loc=z.site,refs=because((cause,'cause'),(n,'cost'),(z.last if z.shifts else 0,'work')),
                shifts=z.shifts)
        return super().release_body(i,cause,reason)

    def life_month(self):
        super().life_month()
        if self.day%SEASON==0:
            for i in list(self.service34):
                z=self.risen.get(i)
                if z and z.shifts:
                    self.release_body(i,z.last,'rest')
