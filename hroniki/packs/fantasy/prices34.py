"""Выбор из существующих цен и воспоминаний на момент смерти."""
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

    def cost34(self,r,mage,y,p,ask,binding):
        i,j=y.id,r.id
        def cost(why,other,proof=0,**kw):
            return self.record('return_cost',j,i,other,why=why,
                refs=because((proof,'past'),(p['death'],'death'),(ask,'request'),(binding,'binding')),**kw)
        if j in p['grudges'] or (i,j) in self.forgotten:
            n=cost('stranger',i,p['grudges'].get(j))
            self.feel(j,mage.id,'hatred',70,n)
            self.release_body(i,n,'rest')
            return
        # Память погибшего о последнем ударе позволяет узнать убийцу,
        # но не делает казнь на войне или самооборону убийством.
        death=self.log[p['death']]
        killer=p['killer']
        if (killer and killer!=j and self.p[killer].alive and not self.p[killer].beast
            and death.delta.get('liability')=='murder' and not self.ban(j,'hear')):
            from .tidings import Message
            n=cost('revenge',killer)
            self.hear(r,Message(death.id,'letter',r.home,j,r.clan,killer,i,n))
            return
        if p['secret'] and not self.ban(j,'hear'):
            mask=self.log[p['secret']]
            n=cost('secret',mask.b,mask.id)
            self.feel(j,i,'hatred',50,n)
            self.release_body(i,n,'rest')
            return
        for k,(amount,proof) in p['loans'].items():
            if k!=j and self.together(r,self.p[k]) and self.budget(r)>0:
                paid=min(self.budget(r),amount)
                n=cost('arrears',k,proof,paid=paid)
                self._move_cash(r,self.p[k],n,paid)
                return
        for key,b,c,source in p['pending']:
            if key=='save' and c!=j and b!=j and self.p[c].alive and self.p[c].prisoner==b and self.knows_capture(r,self.p[c]):
                if not any(g.key==key and g.c==c and not (g.end or g.cancelled) for g in r.goals):
                    n=cost('unfinished',b,source,ward=c)
                    self.aim(r,key,b,c,n,60+r.traits[1])
                    return
        for k,proof in p['grudges'].items():
            if k not in (i,j,killer) and proof and self.together(r,self.p[k]) and k not in r.friends:
                n=cost('grudge',k,proof)
                self.feel(j,k,'hatred',35,n)
                return
        for k,proof in p['owed'].items():
            if (k in (i,j) or not self.p[k].alive or (j,k) in self.forgotten
                or not proof):
                continue
            if self.log[proof].kind=='graduation' and not self.together(r,self.p[k]):
                continue
            if k in self.debts29[j]:
                inherited=self.debts29[j][k]
                if self.log[inherited].kind!='old_obligation' or self.log[inherited].c!=i:
                    continue
                # Покойник просит вернуть услугу уже известному благодетелю.
                if not self.together(r,self.p[k]) or self.budget(r)<self.d.JOB_PAY:
                    continue
                n=cost('favour',k,inherited,paid=self.d.JOB_PAY)
                self._move_cash(r,self.p[k],n,self.d.JOB_PAY)
                self.debts29[j].pop(k)
            else:
                n=cost('favour',k,proof)
                self.debts29[j][k]=n
            return
        if p['vow'] and self.log[p['vow']].b not in (0,j):
            other=self.log[p['vow']].b
            if other in self.p and self.p[other].alive:
                r.blocked=max(self.t+2,r.blocked)
                cost('unfinished',other,p['vow'],until=r.blocked)
                return
        if j in p['friends'] and j not in p['family']:
            n=cost('estranged',i)
            r.friends.pop(i,None)
            self.feel(j,i,'friendship',-75,n)
            self.release_body(i,n,'rest')
        elif j in p['children'] and self.budget(r)>=self.d.JOB_PAY:
            n=cost('upkeep',mage.id,paid=self.d.JOB_PAY)
            self._move_cash(r,mage,n,self.d.JOB_PAY)
        else:
            # До первой выполненной работы тело остаётся в услужении.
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
