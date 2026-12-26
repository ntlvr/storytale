"""Действующий правитель и браки вне правящих семей."""
from engine.model import because
from engine.runtime import YEAR


class Court:
    def __init__(self,*a,**kw):
        self.barred39=set()
        super().__init__(*a,**kw)

    def options(self,x,g,near):
        for score,act,b,goal in super().options(x,g,near):
            if act=='marry' and frozenset((x.id,b)) in self.barred39:
                crown,mate=(x,self.p[b]) if self.ruler(x.id) else (self.p[b],x)
                if self.ruler(crown.id) and not self.noble39(mate) and not self.grounds39(crown,mate)[0]:
                    continue
            yield score,act,b,goal

    def noble39(self,y):
        return self.ruler(y.id) or bool(y.reign) or any(
            self.ruler(j) or self.p[j].reign for j in y.parents if j)

    def grounds39(self,crown,mate):
        i,j=crown.id,mate.id
        saved=self.aided.get(i,{}).get(j)
        if saved and self.log[saved].kind in ('treat','aid','spare','pulled_out','release','ransom','protect','cure'):
            return 'rescue',saved
        loved,proof=self.loves.get(i,(0,0))
        if loved==j:
            e=self.log[proof]
            if e.kind=='spellbound':
                return 'spell',proof
            tie=self.sentiments.get((i,j))
            if (tie and not e.delta.get('calculation') and self.day-e.day>=YEAR
                    and tie.love>=60 and self.regard(i,j)>=6 and j not in crown.enemies
                    and crown.values['family']+crown.values['freedom']>crown.values['authority']+40):
                return 'love',proof
        return '',0

    def civil(self,x,y,g,act,b,refs):
        if act!='marry' or not y or not (self.ruler(x.id) or self.ruler(y.id)):
            return super().civil(x,y,g,act,b,refs)
        crown,mate=(x,y) if self.ruler(x.id) else (y,x)
        if self.noble39(mate) or x.spouse or y.spouse or not self.unrelated(x,y):
            return super().civil(x,y,g,act,b,refs)
        i,j=crown.id,mate.id
        reason,proof=self.grounds39(crown,mate)
        group=next(z for z in self.g.values() if z.ruler==i)
        if not reason:
            m=self.record('court_refusal',i,j,why='status',refs=because(
                (group.office,'title'),(g.start,'proposal'),(self.loves.get(i,(0,0))[1],'feeling')))
            self.barred39.add(frozenset((i,j)))
            self.begin(x,g,m)
            g.last=m
            g.cancelled=True
            return
        m=self.record('court_consent',i,j,why=reason,
                      refs=because((g.start,'proposal'),(group.office,'title'),(proof,'reason')))
        super().civil(x,y,g,act,b,{**refs,m:'consent'})
        if x.spouse!=y.id:
            return
        wedding=self.pledged[i]
        for z in list(self.p.values()):
            if (z.id in (i,j) or not self.adult(z) or not self.local(z,crown.home)
                    or not (z.service==i or z.id in self.kin(crown))):
                continue
            prestige=z.values['authority']+z.traits[2]*3
            devotion=z.values['family']+z.traits[1]*3+self.regard(z.id,i)
            if prestige<=devotion:
                continue
            objection=self.record('court_rupture',z.id,i,j,why='status',
                refs={wedding:'marriage',m:'consent'},prestige=prestige,loyalty=devotion)
            self.feel(z.id,i,'hatred',min(80,prestige-devotion),objection)
            self.feel(z.id,j,'hatred',35,objection)
            if i in z.enemies and not z.simple and not self.ruler(z.id):
                self.aim(z,'revolt',i,0,objection,prestige-devotion)
        if not any(e.kind=='court_rupture' and wedding in e.refs for e in self.log[wedding:]):
            # Принявшие нового родственника семьи обязаны ему покровительством.
            n=self.record('court_patronage',i,j,why=reason,refs={wedding:'marriage',m:'consent'})
            self.feel(j,i,'gratitude',50,n)
            self.aided[j][i]=n
