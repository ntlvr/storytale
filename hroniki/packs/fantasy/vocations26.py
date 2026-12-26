"""Одно дело на человека. Разные применения одного умения не дают вторую профессию."""
from collections import Counter
from dataclasses import dataclass
from random import Random

from engine.model import because
from engine.runtime import YEAR
from .arts import SPELLS
from .entities import Person
from .heroes import PATHS

# Номера старых профилей сохраняются для мастерских пакета. Два дубликата
# не участвуют в обучении и не дают человеку два независимых запаса опыта.
KEYS = ('swine fisher miller baker forester healer groom smith weaver merchant '
        'singer guard mage potter thief carpenter shepherd scribe cook miner '
        'knight tailor hunter alchemist armorer mage warrior mason herbalist '
        'tracker paladin necromancer barbarian novice').split()
JOBS = {k: KEYS.index(k) for k in KEYS}
NAMES = dict(swine=('свинопас','свинопаска'), healer=('лекарь','лекарка'),
             groom=('конюх','конюшая'), guard=('стражник','стражница'),
             mage=('маг','волшебница'), potter=('гончар','гончарка'),
             mason=('каменщик','каменщица'), carpenter=('плотник','плотница'), shepherd=('пастух','пастушка'),
             knight=('рыцарь','рыцарка'), tracker=('следопыт','следопытка'))
RITES = {'knight','paladin'}
MAGIC = {'mage','necromancer'}
RETURNS = MAGIC | {'thief'}
# A newly acquired trade gets the same time as before voluntary retraining.
PRACTICE_TERM = 3*YEAR


def configure(pack):
    pack.JOBS = list(pack.JOBS) + [
        ('паладин','паладинка',5,2,1,1),('некромант','некромантка',1,5,1,1),
        ('варвар','варварка',6,1,1,1),('ученик','ученица',1,1,1,1)]
    pack.TRADES = list(pack.TRADES) + ['guard','necromancy','guard','novice']
    for key, labels in NAMES.items():
        j = JOBS[key]
        pack.JOBS[j] = (*labels, *pack.JOBS[j][2:])
    pack.TRADES[JOBS['thief']] = 'theft'
    pack.TRADES[JOBS['potter']] = 'pottery'
    pack.TRADES[JOBS['mason']] = 'stone'
    pack.TRADES[JOBS['tracker']] = 'scout'
    pack.LABELS = dict(pack.LABELS, pottery='гончарное дело', theft='воровство', necromancy='некромантия', novice='учёба')


@dataclass
class Craft:
    folk: str
    job: int
    trade: str
    rank: int
    last: int = 0
    shifts: int = 0
    entry: int = 0
    oath: int = 0
    dragon: int = 0

    @property
    def key(self):
        return KEYS[self.job] if self.job is not None else ''


class Citizen(Person):
    """До выдачи стартового дела есть только входное значение конструктора."""
    @property
    def job(self):
        return getattr(getattr(self, 'career', None), 'job', self._initial_job)

    @job.setter
    def job(self, index):
        if hasattr(self, 'career'):
            raise AttributeError('Смена дела требует основания')
        self._initial_job = index


class BattleRole:
    """Старый интерфейс боя читает текущее ремесло. Назначить путь нельзя."""
    def __init__(self, person, quirk):
        self.person = person
        self.quirk = quirk
        self.prepared = -1
        self.influence = self.last = 0

    @property
    def path(self):
        key = self.person.career.key
        return key if key in PATHS else ''

    @property
    def rank(self):
        return (3 if self.person.career.dragon else 2) if self.path else 0

    @property
    def title(self):
        return self.person.career.entry if self.path else 0

    @property
    def oath(self):
        return self.person.career.oath if self.path == 'paladin' else 0


@dataclass(frozen=True)
class Lesson:
    start: int
    tutor: int
    key: str
    cause: int
    reason: str


class Vocations:
    person_type = Citizen

    def __init__(self, seed, **kw):
        configure(kw['pack'])
        self.tutors = Random(f'vocation/{seed}')
        self.lessons = {}
        self.lost_craft = {}
        self.offers26 = {}
        self.missed_years = {}
        super().__init__(seed, **kw)

    def entry_job(self, draw, age, parents):
        # У пришедшего из безымянного населения взрослого есть прошлое.
        # Рождённые и стартовые дети проходят обычную учёбу.
        if parents or age < 18:
            return JOBS['novice']
        key = KEYS[draw]
        if key in RITES or key == 'barbarian':
            return JOBS['warrior']
        if key in ('necromancer','novice'):
            return JOBS['scribe']
        return JOBS[key]

    def add(self, site, age, female, parents=(), beast=''):
        x = super().add(site, age, female, parents, beast)
        if not beast:
            j = x.job
            x.career = Craft(x.career.folk, j, self.d.TRADES[j],
                             0 if j == JOBS['novice'] else x.career.rank)
            x.occupations = [(0, j)]
            x.learned = {}
            x.hero = BattleRole(x, x.hero.quirk)
            x.innate_quirk = x.hero.quirk
            x.birth_event = 0
            if age >= 15:
                self.outfit(x)
        return x

    @staticmethod
    def profession(x):
        return x.career.key if hasattr(x, 'career') else ''

    @staticmethod
    def job_at(x, event=None):
        if event is None or not hasattr(x, 'occupations'):
            return x.job
        return next(j for n,j in reversed(x.occupations) if n <= event)

    @staticmethod
    def known_job(x, key):
        return hasattr(x, 'learned') and (x.career.key == key or key in x.learned)

    def _hero_deed(self, x, e):
        # Подвиг может открыть путь к посвящению, но сам по себе не
        # присваивает вторую профессию. Окончательное решение принимает двор.
        if e.kind == 'kill' and self.p[e.b].beast == 'hoard':
            x.career.dragon = e.id
        if self.t-x.born < 72 or x.prisoner or self.ruler(x.id):
            return
        if e.kind in ('ransom','pulled_out','release') and e.b and x.traits[1] >= 6:
            if e.kind != 'release' or e.c:
                self.offers26[x.id] = 'paladin', e.id
        elif e.kind in ('serve','epic_win','win') and x.career.trade in ('guard','hunting','scout'):
            if e.why not in ('rob','betray') and x.career.key not in RITES:
                self.offers26[x.id] = 'knight', e.id
        elif e.kind == 'kill' and self.p[e.b].beast and x.traits[0] >= 8 and x.traits[3] >= 6:
            self.offers26[x.id] = 'barbarian', e.id

    def _remember(self, x):
        return (x.career, x.skills[:2], x.xp[:2],
                Counter({k:v for k,v in x.seen.items() if k[0] < 2}))

    def _change(self, x, key, reason, proof, *, tutor=0, oath=0, effective=0):
        # Only admissions below call this method. Proposals never mutate a
        # person's abilities. The paid shift / spell has to actually happen.
        prior = x.career
        if key == prior.key:
            return
        event = self.log[proof]
        if not proof or not x.alive or x.beast or event.day > self.day:
            raise ValueError('Нет основания для смены дела')
        if reason == 'remember':
            if key not in x.learned or event.kind!='restore' or event.delta['loss']!='craft':
                raise ValueError('Нечего восстанавливать')
        elif reason == 'return':
            if key not in RETURNS or key not in x.learned:
                raise ValueError('Незнакомое ремесло')
        elif key == 'knight' and event.kind != 'dubbing':
            raise ValueError('Нет посвящения')
        elif key == 'paladin' and not oath:
            raise ValueError('Нет клятвы')
        elif key == 'necromancer' and event.kind not in ('devil_lesson','graduation'):
            raise ValueError('Нет учителя некромантии')
        self.lessons.pop(x.id, None)
        self.offers26.pop(x.id, None)
        self.missed_years.pop(x.id, None)
        if prior.key != 'novice' and reason != 'forgot':
            x.learned[prior.key] = self._remember(x)
        index = JOBS[key]
        if key in x.learned:
            craft, skills, xp, seen = x.learned.pop(key)
        else:
            craft = Craft(prior.folk,index,self.d.TRADES[index],0 if key=='novice' else 5)
            skills,xp,seen = list(self.d.JOBS[index][2:4]), [0,0], Counter()
        x.career = craft
        # Обычный посох работает только в руках действующего мага.
        # У легендарного клинка и пробудившейся реликвии своя сила.
        if key not in MAGIC:
            for slot in ('weapon','reserve'):
                item = x.reserve_weapon if slot=='reserve' else x.equipment[slot]
                if item and item.damage=='magic' and not item.lot and item.source not in getattr(self,'relics',{}):
                    if slot=='reserve':
                        x.reserve_weapon=None
                    else:
                        x.equipment[slot]=None
        x.skills[:2], x.xp[:2] = skills, xp
        x.seen = Counter({k:v for k,v in x.seen.items() if k[0] >= 2})
        x.seen.update(seen)
        x.master, x.school = tutor, proof if tutor else 0
        x.hero = BattleRole(x, x.innate_quirk)
        n = self.record('profession',x.id,tutor,why=reason,
                refs=because((craft.last,'experience'),(prior.entry,'former'),(proof,'cause')),
                old=prior.key,new=key,job=index,trade=craft.trade,rank=craft.rank,
                old_rank=prior.rank,teacher=tutor,effective=effective or len(self.log))
        craft.last = craft.entry = n
        if reason != 'remember':
            craft.oath = oath
        x.occupations.append((effective or n, index))
        if prior.key == 'necromancer':
            self.leave_necromancy(x,n)
        self.outfit(x)
        return n

    def _admit(self, x, key, cause):
        if not self.adult(x) or x.prisoner or not self.present(x.id) or self.ruler(x.id):
            return
        if x.career.key in (key,'novice'):
            return
        if key == 'knight':
            host = self.g[x.clan]
            y = self.p.get(host.ruler)
            if (not y or not self.adult(y) or y.prisoner or not self.present(y.id)
                    or x.id in y.enemies or y.id in x.enemies or self.distance(x,y.home)>3):
                return
            n = self.record('dubbing',y.id,x.id,why='service',realm=host.id,
                            refs=because((cause,'deed'),(host.office,'title')))
            return self._change(x,key,'dubbing',n)
        if key == 'paladin':
            n = self.record('hero_oath',x.id,why='mercy',refs={cause:'rescue'},
                            binding=True,origin=cause,forbid_binding=True)
            return self._change(x,key,'oath',n,oath=n)
        if key == 'barbarian' and self.log[cause].kind == 'kill':
            return self._change(x,key,'beast',cause)

    def teacher_ready(self, x, y):
        return (y.id != x.id and self.adult(y) and self.local(y, x.home)
                and self.can_work(y) and self.profession(y) not in RITES | {'barbarian'}
                and y.career.rank >= 5 and x.id not in y.enemies and y.id not in x.enemies)

    def apprentice(self, x, y, reason, cause=0):
        if (x.beast or not x.alive or x.prisoner or self.t-x.born<52 or not self.present(x.id)
                or x.id in self.lessons or not self.teacher_ready(x,y)
                or self.profession(x) == self.profession(y) or self.ruler(x.id)):
            return
        key = self.profession(y)
        if key in MAGIC and 'magic' in self.scars.get(x.id,()):
            return
        family = y.id in x.parents
        earlier = 0
        if reason=='local':
            failed = self.missed_years.get(x.id, ())
            if (len(failed)<2 or failed[-1]!=cause or x.home!=x.domicile
                    or self.station(y)!=x.home or key=='thief'):
                return
            earlier = failed[0]
        tuition = 0 if family or self.profession(x)=='novice' or reason in ('injury','local') else self.d.TUITION
        if self.budget(x) < tuition:
            return
        start = self.record('apprenticeship',x.id,y.id,why=reason,
                refs=because((cause,'cause'),(earlier,'earlier'),(y.career.entry,'teacher'),(x.birth_event,'birth')),
                key=key,old=x.career.key,family=family,fee=tuition,teacher_rank=y.career.rank)
        if tuition:
            self._move_cash(x,y,start,tuition)
            self._income(y,tuition)
        elif self.profession(x)=='novice' and self.budget(y)>=self.d.LOAF:
            # Учитель или родитель выделяет припасы ученику из своего кошелька.
            self._move_cash(y,x,start,self.d.LOAF)
            self.log[start].delta['support'] = self.d.LOAF
        self.lessons[x.id] = Lesson(start,y.id,key,cause,reason)
        return start

    def graduate(self, x, lesson):
        y = self.p[lesson.tutor]
        if (self.lessons.get(x.id)!=lesson or not x.alive or x.beast or x.prisoner
                or not self.present(x.id) or self.ruler(x.id)):
            return
        if (self.profession(y)!=lesson.key or y.career.entry>lesson.start
                or not self.teacher_ready(x,y)):
            self.lessons.pop(x.id)
            self.record('lesson_lost',x.id,y.id,why='unavailable',
                        refs=because((lesson.start,'training'),(y.death,'dead')))
            return
        duration = self.day-self.log[lesson.start].day
        if duration < YEAR or self.t-x.born < 60:
            return
        if lesson.key in MAGIC and 'magic' in self.scars.get(x.id,()):
            return
        n = self.record('graduation',x.id,y.id,why=lesson.reason,
                        refs={lesson.start:'training'},key=lesson.key,duration=duration,
                        family=y.id in x.parents,teacher_rank=y.career.rank)
        m = self._change(x,lesson.key,lesson.reason,n,tutor=y.id)
        if lesson.reason=='injury' and m:
            self.adapted[lesson.cause] = m
        return m

    def _seek(self, x, reason, cause):
        blocked = {k for _,d in self.active_harms(x.id) for k in d.trade}
        options = [self.p[i] for i in self.s[x.home].people
                   if self.teacher_ready(x,self.p[i]) and self.p[i].career.trade not in blocked
                   and self.profession(self.p[i])!=x.career.key]
        if not options:
            return
        parents = [y for y in options if y.id in x.parents]
        if parents and reason=='first' and self.tutors.random()<.68:
            options = parents
        elif reason=='local':
            options = [y for y in options if self.station(y)==x.home
                       and self.profession(y)!='thief' and
                       (self.profession(y) not in MAGIC or 'magic' not in self.scars.get(x.id,()))]
        elif reason=='better':
            options = [y for y in options if y.career.rank>=x.career.rank+20 and y.money>x.money]
        elif reason=='study':
            options = [y for y in options if y.career.rank >= 45 and y.id in x.friends]
        if options:
            return self.apprentice(x,self.tutors.choice(options),reason,cause)

    def consider(self,x,k,n,impact,g=None):
        if k=='master' and self.profession(x)=='novice':
            return
        return super().consider(x,k,n,impact,g)

    def pursue(self,a):
        x=self.p[a.owner]
        if a.key=='master' and hasattr(x,'career') and x.career.entry>a.vow:
            return self.close(a,'quit',x.career.entry)
        return super().pursue(a)

    def _interrupt(self,x,cause=0):
        lesson=self.lessons.pop(x.id,None)
        if lesson and x.alive:
            self.record('lesson_lost',x.id,lesson.tutor,why='interrupted',
                        refs=because((lesson.start,'training'),(cause,'break')))

    def captive(self,x,y,n):
        self._interrupt(y,n)
        for i,lesson in list(self.lessons.items()):
            if lesson.tutor==y.id:
                self._interrupt(self.p[i],n)
        return super().captive(x,y,n)

    def _school_year(self,x):
        if (x.beast or not x.alive or self.t-x.born<52 or x.prisoner
                or not self.present(x.id) or self.ruler(x.id)):
            if x.id in self.lessons:
                self._interrupt(x,x.capture if x.prisoner else x.reign if self.ruler(x.id) else 0)
            return
        if x.id in self.offers26:
            key,n = self.offers26.pop(x.id)
            if self.day-self.log[n].day<=YEAR and self._admit(x,key,n):
                return
        if x.id in self.lessons:
            self.graduate(x,self.lessons[x.id])
            return
        c = x.career
        if c.key == 'novice':
            return self._seek(x,'rebuild' if x.learned or c.entry else 'first',c.entry)
        failed = self.missed_years.get(x.id, ())
        if len(failed)==2 and x.home==x.domicile and self._seek(x,'local',failed[-1]):
            return
        if not self.adult(x) or c.entry and self.day-self.log[c.entry].day<PRACTICE_TERM:
            return
        for n,d in self.active_harms(x.id):
            if c.trade in d.trade:
                return self._seek(x,'injury',n)
        if self.tutors.random() < .08:
            if x.values['knowledge']>=65 and x.friends:
                self._seek(x,'study',x.school)
            elif x.values['wealth']>=45 and x.money<self.d.YEAR_INCOME*3:
                self._seek(x,'better',c.last)

    def year(self):
        for x in list(self.p.values()):
            self._school_year(x)
        super().year()

    def retrain(self,x,n):
        # Adaptation is effective on graduation, never on a promise to learn.
        if x.id not in self.lessons:
            return self._seek(x,'injury',n)

    def apply_rule(self,x,n,op,arg,cause,other):
        if op != 'unlearn':
            return super().apply_rule(x,n,op,arg,cause,other)
        if x.career.key == 'novice':
            return
        self.lost_craft[n] = self._remember(x)
        proof = self.action(x,n,op,before=x.career.rank,job=x.job,decision=False)
        self._change(x,'novice','forgot',proof)

    def restore(self,spirit,x):
        source = self.scars[x.id].get('craft')
        if source and source not in self.lost_craft:
            # Нельзя взять деньги за ремесло, которого человек ещё не лишился.
            if not any(k in self.scars[x.id] for k in ('sight','hand','magic')):
                return
        n = super().restore(spirit,x)
        e = self.log[n]
        if e.kind=='restore' and e.delta['loss']=='craft':
            memory = self.lost_craft.pop(source,None)
            if memory:
                saved = memory[0]
                if saved.key == x.career.key:
                    if saved.rank > x.career.rank:
                        x.career.rank = saved.rank
                        x.career.shifts = max(saved.shifts,x.career.shifts)
                        x.career.last = n
                elif saved.key not in x.learned or x.learned[saved.key][0].rank < saved.rank:
                    saved.last = n
                    x.learned[saved.key] = memory
                if x.career.key=='novice':
                    self._change(x,saved.key,'remember',n)
                e.delta.update(restored_job=saved.key,restored_rank=saved.rank,
                               current=x.career.key,loss_event=source)
        return n

    def devil_lesson(self, x, pact):
        e = self.log[pact]
        if (e.kind != 'pact' or not self.devil or e.b != self.devil.id or e.a != x.id
                or self.profession(x) in ('necromancer','novice') or not self.adult(x)
                or x.prisoner or self.ruler(x.id) or 'magic' in self.scars.get(x.id,())):
            return
        n = self.record('devil_lesson',x.id,e.b,why='pact',refs={pact:'pact'},key='necromancer')
        return self._change(x,'necromancer','pact',n,tutor=e.b)

    def tempt(self,x,a):
        n = super().tempt(x,a)
        if n and self.log[n].kind == 'pact' and (x.traits[3]>=6 or x.values['knowledge']>=65):
            self.devil_lesson(x,n)
        return n

    def lord_candidate(self, x):
        return (self.profession(x)=='necromancer' and 'magic' not in self.scars.get(x.id,())
                and bool(self.local_fallen(x)))

    def can_bind(self, x):
        if (not self.known_job(x,'necromancer') or not self.adult(x) or not self.local(x,x.home)
                or 'magic' in self.scars.get(x.id,()) or self.budget(x)<self.d.JOB_PAY):
            return False
        c = x.career if self.profession(x)=='necromancer' else x.learned['necromancer'][0]
        return sum(z.owner==x.id for z in self.risen.values()) < 1+c.rank//50

    def oath_emergency(self, x, need):
        # The need must be new since the oath and still affect someone close.
        # A garrison order, an abstract danger or a payment is not a rescue.
        oath = x.hero.oath
        if not oath or not need or not need.cause or need.reward:
            return
        event = self.log[need.cause]
        if event.day <= self.log[oath].day or event.loc != x.home:
            return
        if need.job=='rescue' and event.kind=='buried':
            # The job's client is the rescuer. Only those still below are at risk.
            victims = [i for i in event.affected if self.below.get(i)==event.id]
        elif need.job=='mend' and need.target and event.kind=='wound':
            z = self.p[need.target]
            if z.hurt!=event.id or not self.local(z,x.home) or self.t-event.t>=8:
                return
            victims = [z.id]
        elif (need.job in ('farm','feed') and event.kind=='hunger'
              and self.s[x.home].famine==event.id):
            victims = [z.id for z in self.relief_queue(event.id)
                       if need.job=='farm' or z.id==need.target]
        else:
            return
        kin = self.kin(x)
        for i in victims:
            if i!=x.id and self.p[i].alive:
                if i in kin:
                    return i,'kin'
                if i in x.friends:
                    return i,'friend'

    def bind(self, x, i, cause=0, *, need=None):
        oath = x.hero.oath
        if oath:
            emergency = self.oath_emergency(x,need)
            if not emergency or need.cause!=cause:
                return
        n = super().bind(x,i,cause,need=need)
        if n and oath:
            # bind_body has already moved the caster back to necromancy.
            # This is a breach even when the dead subsequently refuse work.
            victim,relation = emergency
            change = x.career.entry
            self.record('oath_broken',x.id,i,victim,why=need.job,
                        refs={oath:'oath',cause:'need',n:'binding',change:'consequence'},
                        relation=relation,consequence='lost_paladin',
                        old='paladin',new=self.profession(x))
        return n

    def may_cast(self,x):
        if self.profession(x)=='mage':
            return True
        return (self.known_job(x,'mage') and self.profession(x)!='novice'
                and self.day-self.log[x.career.entry].day>=PRACTICE_TERM)

    def spell_motive(self,x,job,target,cause,reward):
        # Eligibility is not willingness. A village's ordinary queue cannot
        # volunteer a former specialist solely because the waiting time elapsed.
        if reward>0:
            return 'order',target
        if job in ('farm','thaw','rescue'):
            explicit = self.log[cause].affected if cause else ()
            if job=='farm':
                explicit = [z.id for z in self.relief_queue(cause)] if cause else ()
            if job=='rescue':
                explicit = [i for i in explicit if self.below.get(i)==cause]
            people = explicit
        elif job in ('guard','feed','mend','dispel') and target:
            people = (target,)
        else:
            return
        family = self.kin(x)
        for i in people:
            if not self.p[i].alive:
                continue
            if x.id==i:
                return 'self',i
            if i in family:
                return 'kin',i
            if i in x.friends:
                return 'friend',i

    def execute_work(self,s,need,group,p,score,alternatives):
        # Revalidate the assembled bid before any member spends money or binds
        # a body. A different bid may have changed an occupation already.
        for part in group:
            x = self.p[part.owner]
            if part.cost and part.kind in SPELLS and self.profession(x)!='mage':
                if not self.may_cast(x) or not self.spell_motive(
                        x,need.job,need.target,need.cause,need.reward):
                    return False
            if part.kind=='grave' and x.hero.oath and not self.oath_emergency(x,need):
                return False
        return super().execute_work(s,need,group,p,score,alternatives)

    def spell_offers(self,x,gift):
        if not self.may_cast(x):
            return
        c = x.career if x.career.key=='mage' else x.learned['mage'][0]
        for j in range(1+int(c.rank>=75)+int(c.rank>=95)):
            yield gift(SPELLS[(x.id+self.seed+j*5)%len(SPELLS)],c.last,self.d.JOB_PAY)

    def professional_help(self,x,task):
        # Одна и та же проверка в оценке риска и в самом испытании.
        trades = {'bridge':('stone','timber'), 'convoy':('guard','trade','scout'),
                  'evacuate':('guard','horses'), 'tribute':('guard','hunting','magic'),
                  'egg':('hunting','magic'), 'underworld':('necromancy','magic'),
                  'cleanse':('magic','medicine'), 'souls':('magic','necromancy'),
                  'seal':('magic','necromancy','stone'), 'frost':('magic','forging')}
        relevant=x.career.trade in trades.get(task,('magic',))
        return max(x.career.rank//12 if relevant else 0,x.values['knowledge']//14)

    def damage_type(self,x):
        if not x.beast and not x.equipment['weapon'] and self.profession(x) not in MAGIC:
            return 'physical'
        return super().damage_type(x)

    def paid_shift(self, worker, amount):
        if amount>0:
            self.missed_years.pop(worker,None)

    def _return_by_act(self,x,key,e):
        if key=='mage' and not self.may_cast(x):
            return
        if self.profession(x)!=key and self.known_job(x,key):
            return self._change(x,key,'return',e.id,effective=e.id)

    record_kinds = {'born','rob','bind_body','magic_work','magic_forge','magic_shift','magic_rescue',
                    'no_trip','work','hire'}

    def after_record(self,e):
        if e.kind == 'born':
            self.p[e.c].birth_event = e.id
        elif e.kind in ('no_trip','work','hire'):
            # Two separate years of blocked work, not two trips on the same day.
            # Successful paid work, including a short hire, resets the evidence.
            if e.delta.get('gain'):
                self.paid_shift(e.a,e.delta['gain'])
            elif ((e.kind=='no_trip' and e.why in ('work','shift') and e.delta['reason']=='supplies')
                  or (e.kind=='work' and e.why=='year' and e.delta.get('payer_kind')=='market')):
                missed = self.missed_years.setdefault(e.a,[])
                if not missed or self.log[missed[-1]].day//YEAR!=e.day//YEAR:
                    missed.append(e.id)
                    del missed[:-2]
        elif e.kind == 'rob':
            if e.delta.get('stolen'):
                self._return_by_act(self.p[e.a],'thief',e)
        elif e.kind == 'bind_body':
            self._return_by_act(self.p[e.a],'necromancer',e)
        else:
            for part in e.delta['team']:
                # Предмет с тем же эффектом бесплатен, обряд требует расхода.
                if part['spent'] and part['kind'] in SPELLS:
                    x = self.p[part['owner']]
                    if self.profession(x)!='mage':
                        cause = next((n for n,k in e.refs.items() if k=='need'),0)
                        reason = self.spell_motive(x,e.why,e.c,cause,e.delta['price'])
                        if reason:
                            change = self._return_by_act(x,'mage',e)
                            if change:
                                self.log[change].delta.update(motive=reason[0],beneficiary=reason[1])
