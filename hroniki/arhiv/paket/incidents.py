"""Five independent incident searches. Only immutable journal facts and birth data."""
from time import perf_counter
import re

from engine.story_search import Index, Search
from .russian import Reader, form
from .guild_reader import coins
from .epics import FEATS
from .forms import SHAPES
from .anatomy import GIFTS

NODES = dict(contradiction='Противоречие', return_effect='Возвращение последствия',
             price='Несоразмерная цена', error='Ошибка', conflict='Конфликт правых сторон')
# No 'identity', 'previous', geographical or equipment co-occurrence.
LINKS = set('cause motive result contest blow support bond origin vow evidence opposition '
            'petition source trigger change dead cell report sacrifice wound heard rescue '
            'correction lie chain battle promise burden decision love hostile'.split())
RESULTS = ('relic_will','legend_rescue','kill','wound','spare','capture','release','survive')
TOKEN = re.compile(r'@(\d+)([ngadi])')


def who(i, case='n'):
    return f'@{i}{case}'


def female(w, i):
    return w.p[i].female


def verb(w, i, word):
    if not female(w,i):
        return word
    if word=='отверг':
        return 'отвергла'
    if word.endswith('ся'):
        return word[:-2]+'ась'
    return word+'а'


def pair(a,b):
    return min(a,b),max(a,b)


class Journal(Index):
    def __init__(self,w):
        super().__init__(w.log,LINKS)
        self.w = w
        r = Reader(w)
        self.names = r.names
        self.roles = {i:r.role(i,0) for i in w.p}
        self.weddings = {pair(e.a,e.b):e for e in self.kind['marry']}
        # At genesis there is no 'marry' event. Birth and death records
        # bound marriages. Never project a later wedding back into a scene.
        self.initial = {}
        for p in w.p.values():
            if len(p.parents)==2 and p.born<0:
                self.initial[pair(*p.parents)] = p.id

    def kin(self, i, j, at):
        """Relationship of i to j at the referenced event, in accusative."""
        a,b = self.w.p[i],self.w.p[j]
        if j in a.parents:
            return 'дочь' if a.female else 'сына'
        if i in b.parents:
            return 'мать' if a.female else 'отца'
        if set(a.parents) & set(b.parents):
            return 'сестру' if a.female else 'брата'
        wedding = self.weddings.get(pair(i,j))
        if (wedding and wedding.id<=at.id or pair(i,j) in self.initial) and all(
                not x.death or x.death>=at.id for x in (a,b)):
            return 'жену' if a.female else 'мужа'
        return ''

    def outcome(self, fight):
        win = self.child(fight,'win',edge='contest')
        if not win:
            return None,None
        return win, next((e for e in self.children(win,*RESULTS)
                          if e.refs[win.id] in ('blow','result') and
                          (e.kind!='kill' or e.b==win.b)),None)


class Draft:
    def __init__(self, finder, node, anchor, variant):
        self.f = finder
        self.j = finder.index
        self.w = self.j.w
        self.node,self.anchor,self.variant = node,anchor,variant
        self.text = {}
        self.proof = []
        self.roles = {}
        self.context = []

    def add(self,e,text):
        self.text[e.id] = text.rstrip('.')+'.'

    def v(self,i,s):
        return verb(self.w,i,s)

    def relative(self,i,j,at):
        role = self.j.kin(i,j,at)
        if role:
            wedding = self.j.weddings.get(pair(i,j))
            self.context.append(dict(person=i,of=j,at=at.id,role=role,
                                     marriage=wedding.id if wedding and wedding.id<=at.id else 0))
        return (role+' ' if role else '')+who(i,'a')

    def end(self,first,last,conflict,cost,reversal,ending,relations):
        j = self.j
        first,last_event=self.expand(first,last)
        if last_event!=last:
            ending=1
            if last_event.kind in ('curse_pass','maim','kill'):
                cost=1
        last=last_event
        # Later editions can require explicit motives before name inflection.
        if hasattr(self.f,'edit'):
            result=self.f.edit(self,first,last)
            if not result:
                return
            first,last=result
        people = set()
        texts,mentions = {},{}
        # Preserve exact person IDs through inflection and through weaving.
        for n,t in self.text.items():
            start=0
            line=''
            mentions[n]=[]
            for m in TOKEN.finditer(t):
                i,case=int(m[1]),m[2]
                line+=t[start:m.start()]
                if i in self.roles or self.w.p[i].beast:
                    line+=form(self.roles.get(i,j.roles[i]),case)
                else:
                    people.add(i)
                    word=form(j.names[i],case)
                    mentions[n].append([len(line),len(line)+len(word),i])
                    line+=word
                start=m.end()
            line+=t[start:]
            texts[n]=line[:1].upper()+line[1:]
        if len({j.names[i] for i in people}) != len(people):
            self.f.rejected[self.node,'names'] += 1
            return
        features = dict(conflict=conflict,cost=cost,reversal=reversal,
                        ending=ending,relations=relations)
        self.f.submit(self.node,self.anchor,texts,opening=first,ending=last,
                      proof=self.proof,features=features,variant=self.variant,
                      people=people,relations=self.context,mentions=mentions)

    def expand(self,first,last):
        """One step at a time, preserve only supported motives and payoffs.
        Reuse across detectors. Hidden links remain inspectable in evidence."""
        j=self.j
        def room(*ids):
            named={int(i) for t in self.text.values() for i,_ in TOKEN.findall(t)}
            return len({i for i in named.union(ids) if i not in self.roles and not self.w.p[i].beast})<=4
        # A reason for the encounter. Do not insert a second, unrelated
        # attack by the same person or another rumour about that person.
        for n in sorted(self.text):
            if len(self.text)>=11:
                break
            act=j.log[n]
            if act.kind=='treat':
                injury=j.before(act,'wound')
                if injury and injury.kind=='wound' and injury.a==act.b and room(injury.b):
                    self.add(injury,f'{who(injury.b)} {self.v(injury.b,"ранил")} {who(injury.a,"a")}')
                    self.proof.append(j.before(injury,'result'))
                continue
            if act.kind not in ('attack','turn','kill','spare'):
                continue
            if act.kind=='turn':
                bad=j.before(act,'hostile')
                if bad and bad.id not in self.text and {bad.a,bad.b}=={act.a,act.b}:
                    if bad.kind=='win':
                        again=' снова' if any(k<bad.id and j.log[k].kind=='spare' for k in self.text) else ''
                        self.add(bad,f'{who(bad.a)}{again} {self.v(bad.a,"победил")} {who(bad.b,"a")} в бою')
                    elif bad.kind=='deny' and bad.delta['request']=='marry':
                        self.add(bad,f'{who(bad.b)} {self.v(bad.b,"отверг")} предложение {who(bad.a,"g")} о браке')
                    elif bad.kind=='deny' and bad.delta['request']=='study':
                        self.add(bad,f'{who(bad.b)} {self.v(bad.b,"отказался")} учить {who(bad.a,"a")}')
                battle=j.before(act,'contest')
            elif act.kind=='attack':
                battle=act
            else:
                battle=j.before(j.before(act,'blow','result'),'contest')
            if not battle or battle.id in self.text and battle!=act:
                continue
            if battle.id<first.id and act.kind in ('kill','spare') and act!=first:
                continue
            if battle.id not in self.text and room(battle.a,battle.b):
                if not self.attack(battle):
                    continue
                if act.kind!='turn':
                    self.proof.append(j.before(act,'blow','result'))
            if battle.id not in self.text:
                continue
            m=j.before(battle,'motive')
            if not m and battle.why=='hunt':
                goal=j.before(battle,'vow')
                call=j.before(goal,'cause')
                threat=j.before(call,'origin')
                if (goal and goal.delta.get('feat')=='necromancer' and threat
                        and threat.kind=='dead_rise' and threat.a==battle.b and room(threat.a,threat.b)):
                    self.add(threat,f'{who(threat.a)} {self.v(threat.a,"поднял")} из могилы {who(threat.b,"a")} для своего войска')
                    self.proof.extend((goal,call))
            if not m or m.id in self.text:
                continue
            a,b=m.a,m.b
            if m.kind=='rob' and battle.why=='recover' and m.delta['stolen']>0:
                self.add(m,f'{who(a)} {self.v(a,"отнял")} у {who(b,"g")} {coins(m.delta["stolen"])}')
            if m.kind=='summons' and battle.why=='hunt':
                threat=j.before(m,'cause','origin','report')
                if threat and threat.kind=='dead_rise' and threat.a==battle.b and room(threat.a,threat.b):
                    self.add(threat,f'{who(threat.a)} {self.v(threat.a,"поднял")} из могилы {who(threat.b,"a")} для своего войска')
                    self.proof.append(m)
            if m.kind=='capture' and battle.why in ('save','escape') and room(a,b):
                self.capture(m)
                if battle.why=='save' and battle.c==b:
                    self.add(battle,f'{who(battle.a)} {self.v(battle.a,"напал")} на {who(a,"a")}, чтобы освободить {self.relative(b,battle.a,m)}')
            elif m.kind=='news' and battle.why=='avenge' and m.delta['true']==battle.b:
                dead=j.before(m,'report')
                if dead and dead.kind=='kill' and room(dead.a,dead.b):
                    if dead.id not in self.text:
                        self.death(dead)
                    self.proof.append(m)
                    self.add(battle,f'{who(battle.a)} {self.v(battle.a,"напал")} на {who(battle.b,"a")}, чтобы отомстить за {self.relative(dead.b,battle.a,dead)}')
            elif m.kind in ('form_still','form_take') and room(a,b):
                self.affliction(m)
            elif m.kind=='turn' and room(a,b) and battle.why=='avenge':
                betrayal(self,m)
        # The final outcome may change. A direct consequence of this wound,
        # this death or this release is required.
        for _ in range(3):
            if len(self.text)>=12:
                break
            nxt=None
            if last.kind=='kill':
                nxt=j.child(last,'curse_pass','dark_end',edge='cause')
                freed=j.child(last,'free',edge='dead')
                if nxt and nxt.kind=='curse_pass' and nxt.a==last.a and nxt.b==last.b:
                    hexed=j.before(nxt,'burden')
                    if hexed and hexed.kind=='hex' and hexed.a==last.b and len(self.text)<11:
                        self.add(hexed,f'На {who(last.b,"a")} пало проклятие')
                    self.add(nxt,f'Проклятие {who(last.b,"g")} перешло на {who(last.a,"a")} за убийство')
                elif nxt and nxt.kind=='dark_end':
                    self.add(nxt,f'Со смертью {who(last.b,"g")} распалось войско мертвецов')
                elif freed and freed.b==last.b and room(freed.a):
                    nxt=freed
                    self.add(nxt,f'После гибели пленителя {who(freed.a)} {self.v(freed.a,"получил")} свободу')
                else:
                    break
            elif last.kind=='wound':
                nxt=j.child(last,'maim',edge='cause')
                if not nxt or nxt.a!=last.a:
                    break
                loss={'hand':'руку','magic':'дар колдовать','sight':'зрение'}[nxt.delta['loss']]
                self.add(nxt,f'Из-за ранения {who(nxt.a)} {self.v(nxt.a,"потерял")} {loss}')
            elif last.kind=='rest_granted':
                nxt=j.child(last,'unbound',edge='cause')
                if not nxt:
                    break
                self.add(nxt,f'Останки {who(last.b,"g")} вернули в могилу')
            else:
                break
            last=nxt
        return j.log[min(self.text)],last

    def affliction(self,e):
        i,z=e.a,e.b
        if e.kind=='form_take':
            self.add(e,f'{who(i)} {self.v(i,"отнял")} у {who(z,"g")} {coins(e.delta["stolen"])}')
        elif e.why=='basilisk':
            self.add(e,f'{who(i)} {self.v(i,"обратил")} {who(z,"a")} в камень на полгода')
        else:
            self.add(e,f'{who(i)} {self.v(i,"опутал")} {who(z,"a")} паутиной на три месяца')

    def death(self,e):
        if e.kind=='natural':
            why = dict(age='от старости',plague='от чумы',hunger='от голода').get(e.why,'')
            self.add(e,f'{who(e.a)} {self.v(e.a,"умер")} {why}'.strip())
        elif e.kind=='kill':
            self.add(e,f'{who(e.a)} {self.v(e.a,"убил")} {self.relative(e.b,e.a,e)}')
        else:
            return False
        return True

    def capture(self,e):
        self.add(e,f'{who(e.a)} {self.v(e.a,"взял")} в плен {who(e.b,"a")}')

    def rescue(self,e):
        i,z = e.a,e.delta['free']
        target = self.relative(z,i,e)
        if z==i:
            self.add(e,f'{who(i)} {self.v(i,"вырвался")} из плена')
        elif e.kind=='ransom':
            self.add(e,f'{who(i)} {self.v(i,"выкупил")} {target} за {coins(e.delta["paid"])}')
        else:
            self.add(e,f'{who(i)} {self.v(i,"освободил")} {target} из плена')

    def help(self,e):
        a,b=e.a,e.b
        if e.kind in ('release','ransom'):
            self.rescue(e)
        elif e.kind=='marry':
            self.add(e,f'{who(a)} и {who(b)} поженились')
        elif e.kind=='aid':
            self.add(e,f'{who(a)} {self.v(a,"вступился")} в бою за {self.relative(b,a,e)}')
        elif e.kind=='treat':
            self.add(e,f'{who(a)} {self.v(a,"вылечил")} {self.relative(b,a,e)} после ранения')
        elif e.kind=='spare':
            self.add(e,f'{who(a)} {self.v(a,"пощадил")} {self.relative(b,a,e)} в бою')
        else:
            return False
        return True

    def attack(self,e):
        i,z = e.a,e.b
        m = self.j.before(e,'motive')
        why = dict(rob='ради добычи',rule='ради власти',revolt='ради власти',
                   relic='ради реликвии',recover='ради возвращения отнятого',
                   raid='во время набега',hunt='на охоте',escape='ради свободы',
                   duel='на поединке',save='ради освобождения пленника').get(e.why)
        if e.why=='avenge':
            if m and m.kind=='turn':
                why='за предательство'
            elif m and m.kind=='news' and m.delta['belief']==m.delta['true']:
                why='из мести за гибель близкого'
            else:
                if not m or m.kind!='news' or m.delta['belief']==m.delta['true']:
                    return False
                why='из мести по ложному слуху об убийстве'
        if not why:
            return False
        if e.why=='hunt':
            target=who(z,'a')
            vow=self.j.before(e,'vow')
            if (m and m.kind=='dead_rise') or (vow and vow.delta.get('feat')=='necromancer'):
                title='некромантку' if female(self.w,z) else 'некроманта'
                target=title+' '+target
            self.add(e,f'{who(i)} {self.v(i,"объявил")} охоту на {target}')
        elif e.why=='duel':
            self.add(e,f'{who(i)} {self.v(i,"вызвал")} {who(z,"a")} на поединок')
        else:
            self.add(e,f'{who(i)} {self.v(i,"напал")} на {self.relative(z,i,e)} {why}')
        return True

    def result(self,win,end):
        if not win or not end:
            return False
        self.proof.append(win)
        i,z = win.a,win.b
        if end.kind in ('legend_rescue','relic_will','survive'):
            if end.delta.get('saved')!=z:
                return False
            self.add(win,f'{who(i)} {self.v(i,"победил")} {who(z,"a")}')
            if end.kind=='relic_will':
                title = end.delta['title']
                self.add(end,f'Реликвия «{title}» приняла на себя смертельный удар за {who(z,"a")}')
            elif end.kind=='legend_rescue':
                self.add(end,f'Память о давнем подвиге спасла {who(z,"a")} от смерти')
            else:
                self.add(end,f'Бессмертие спасло {who(z,"a")} от гибели')
        elif end.kind=='capture':
            self.capture(end)
        elif end.kind=='release':
            self.rescue(end)
        elif end.kind=='wound':
            self.add(end,f'{who(end.b)} {self.v(end.b,"ранил")} {who(end.a,"a")}')
        elif end.kind=='kill':
            self.death(end)
        elif end.kind=='spare':
            self.help(end)
        else:
            return False
        return True


def reverse_bond(e,b):
    return b and b.a==e.b and b.delta.get('free',b.b)==e.a


def history(d,e):
    """Expand a documented obligation. A past intervention can itself point
    to a marriage. Mere pair membership never introduces another scene."""
    j=d.j
    b=j.before(e,'bond')
    if not b or not d.help(b):
        return None
    if b.kind=='aid':
        earlier=j.before(b,'bond')
        if earlier and earlier.kind=='marry' and pair(earlier.a,earlier.b)==pair(b.a,b.b):
            d.help(earlier)
            return earlier
    if b.kind in ('release','ransom'):
        cell=j.before(b,'cell')
        if cell and cell.kind=='capture' and cell.b==b.delta['free']:
            d.capture(cell)
            return cell
    return b


def betrayal(d,e):
    i,z=e.a,e.b
    named={int(x) for t in d.text.values() for x,_ in TOKEN.findall(t)}
    enemy=who(e.c,'g') if e.c in named else 'врага'
    reason='Помня обиду,' if 'hostile' in e.refs.values() else 'Ради выгоды'
    d.add(e,f'{reason} {who(i)} {d.v(i,"предал")} {d.relative(z,i,e)}, перейдя на сторону {enemy}')


def contradiction(f):
    j=f.index
    for e in j.kind['turn']:
        bond=j.before(e,'bond')
        if not bond or not (reverse_bond(e,bond) or bond.kind=='marry' and pair(bond.a,bond.b)==pair(e.a,e.b)):
            continue
        d=Draft(f,'contradiction',e,bond.kind)
        start=history(d,e)
        if not start:
            continue
        betrayal(d,e)
        revenge=next((x for x in j.children(e,'attack',edge='motive')
                      if x.why=='avenge' and (x.a,x.b)==(e.b,e.a)),None)
        if revenge:
            d.add(revenge,f'За предательство {who(e.b)} {d.v(e.b,"напал")} на {d.relative(e.a,e.b,revenge)}')
            battle=revenge
        else:
            battle=j.before(e,'contest')
            if not battle:
                continue
        win,end=j.outcome(battle)
        if not revenge:
            if not d.attack(battle):
                continue
        if not win or (not revenge and e.id not in win.refs) or not d.result(win,end):
            continue
        d.end(start,end,1,1 if end.kind=='kill' else .5,1,.95 if revenge else .65,
              1 if d.context or bond.kind=='marry' else .7)


def return_effect(f):
    j=f.index
    for e in j.kind['aid']:
        b=j.before(e,'bond')
        if not reverse_bond(e,b) or b.kind not in ('spare','treat','release','ransom','aid'):
            continue
        attack=j.before(e,'contest')
        win,end=j.outcome(attack)
        if not win or win.refs.get(e.id)!='support':
            continue
        # A generic exchange of support needs a documented stake or result
        # beyond the exchange itself.
        if b.kind=='aid' and (not end or end.kind not in ('kill','relic_will','legend_rescue','release')):
            continue
        d=Draft(f,'return_effect',e,b.kind)
        first=history(d,e)
        if not first or not d.attack(attack) or not d.result(win,end):
            continue
        thanks=dict(release='за освобождение',ransom='за выкуп',aid='за помощь в прошлом бою',
                    treat='за лечение',spare='за пощаду')[b.kind]
        d.add(e,f'В благодарность {thanks} {who(e.a)} {d.v(e.a,"вступился")} за {d.relative(e.b,e.a,e)}')
        if b.kind=='spare':
            d.add(e,f'В память о пощаде {who(e.a)} {d.v(e.a,"встал")} на сторону {who(e.b,"g")}')
        loss=end.kind=='kill'
        twist=win.b==e.b or b.kind=='spare'
        d.end(first,end,.9,1 if loss else .65 if b.kind=='ransom' else .4,
              1 if twist else .72,1 if end.kind in ('relic_will','release','legend_rescue') else .8,1)

    # A saved life or another deed returns through a song, not shared identity.
    for e in j.kind['legend_rescue']:
        song=j.before(e,'origin')
        deed=j.before(song,'origin')
        win=j.before(e,'blow')
        fight=j.before(win,'contest')
        if not deed or not fight or deed.a!=e.a or deed.id!=e.delta['fact']:
            continue
        d=Draft(f,'return_effect',e,'legend')
        if deed.kind=='release':
            d.rescue(deed)
        elif deed.kind=='epic_win':
            goal=FEATS[deed.delta['feat']]
            d.add(deed,f'{who(deed.a,"d")} удалось {goal}')
        else:
            continue
        d.add(song,f'О подвиге {who(e.a,"g")} сложили песню')
        if fight.id<song.id or not d.attack(fight) or not d.result(win,e):
            continue
        d.add(e,f'Пока люди помнили ту песню, смерть обошла {who(e.a,"a")} стороной')
        d.end(deed,e,.75,.5,1,1,.5)

def error(f):
    j=f.index
    for q in j.kind['news']:
        fact=j.before(q,'report')
        suspect=q.delta['belief']
        if (not fact or fact.kind!='kill' or not suspect or not q.delta['accepted']
                or fact.a!=q.delta['true'] or fact.b!=q.c or q.b!=suspect
                or suspect in (fact.a,q.a,fact.b)):
            continue
        for act in j.children(q,'attack','petition'):
            if (act.a,act.b)!=(q.a,suspect):
                continue
            d=Draft(f,'error',q,act.kind)
            if not d.death(fact):
                continue
            i=q.a
            target=d.relative(q.c,i,fact)
            if q.delta.get('speaker')==fact.a and q.why=='rumor':
                source=j.before(q,'chain')
                while source and source.kind=='post_leg':
                    d.proof.append(source)
                    source=j.before(source,'chain')
                if source and source.kind=='send' and source.a==fact.a and source.delta.get('claim')==suspect:
                    d.add(source,f'{who(fact.a)} {d.v(fact.a,"возложил")} вину за убийство на {who(suspect,"a")}')
                line=f'{who(i)} {d.v(i,"поверил")} {who(fact.a,"d")}, будто {target} {d.v(suspect,"убил")} {who(suspect)}'
            else:
                line=f'{who(i)} {d.v(i,"поверил")} слуху, будто {target} {d.v(suspect,"убил")} {who(suspect)}'
            d.add(q,line)
            if act.kind=='petition' and act.refs[q.id]=='cause':
                end=j.child(act,'verdict',edge='cause')
                if not end or end.delta['proven']:
                    continue
                d.add(act,f'{who(i)} {d.v(i,"потребовал")} суда над {who(suspect,"i")}')
                d.add(end,'Суд отверг обвинение за недостатком доказательств')
            elif act.kind=='attack' and act.why=='avenge' and act.refs[q.id]=='motive':
                d.add(act,f'Чтобы отомстить, {who(i)} {d.v(i,"напал")} на {who(suspect,"a")}')
                win,end=j.outcome(act)
                if not d.result(win,end):
                    continue
            else:
                continue
            fatal=end.kind=='kill'
            d.end(fact,end,.95,1 if fatal else .6,1 if q.delta.get('speaker')==fact.a else .8,
                  1 if fatal or act.kind=='petition' else .7,1 if d.context else .4)
            break


def family_conflict(d,death):
    """Follow a death backwards through a retaliatory attack, if proven."""
    j=d.j
    win=j.before(death,'blow')
    attack=j.before(win,'contest')
    turn=j.before(attack,'motive')
    if (not turn or turn.kind!='turn' or attack.why!='avenge'
            or (attack.a,attack.b)!=(turn.b,turn.a)
            or (death.a,death.b)!=(attack.a,attack.b)):
        return None
    bond=j.before(turn,'bond')
    if not bond or not (reverse_bond(turn,bond) or
                         bond.kind=='marry' and pair(bond.a,bond.b)==pair(turn.a,turn.b)):
        return None
    first=history(d,turn)
    if not first:
        return None
    betrayal(d,turn)
    d.add(attack,f'За предательство {who(attack.a)} {d.v(attack.a,"напал")} на {d.relative(attack.b,attack.a,attack)}')
    d.proof.append(win)
    return first


def conflict(f):
    j=f.index
    for e in j.kind['village_plea']:
        req=j.before(e,'petition')
        work=j.before(e,'evidence')
        end=j.child(e,'keep_bound','rest_granted',edge='opposition')
        if not req or not end or not work or req.kind!='ask_rest':
            continue
        bind=j.before(work,'source')
        if not bind or bind.kind!='bind_body' or bind.b!=e.b:
            bind=next((j.log[k] for k,t in work.refs.items() if t=='source' and k==e.delta['identity']),None)
        if (not bind or bind.kind!='bind_body' or bind.id!=req.delta['identity']
                or bind.id!=e.delta['identity'] or (work.b,work.c)!=(e.b,e.a)
                or (end.a,end.b,end.c)!=(bind.a,e.b,req.a)):
            continue
        dead=j.before(bind,'dead')
        if not dead or dead.delta.get('dead')!=e.b:
            continue
        owner,p,kin,speaker=bind.a,e.b,req.a,e.a
        past=bind.delta['past']
        d=Draft(f,'conflict',e,work.why)
        first=family_conflict(d,dead) or dead
        if dead.kind=='kill' and dead.a not in (owner,kin,speaker):
            if first is dead:
                # The death explains availability of the body. A nameless
                # attacker with no link to the dispute is not a second plot.
                first=bind
            else:
                d.roles[owner]='некромантка' if female(j.w,owner) else 'некромант'
        if first!=bind and not d.death(dead):
            continue
        title='Некромантка' if female(j.w,owner) else 'Некромант'
        prefix='' if owner in d.roles else title+' '
        d.add(bind,f'{prefix}{who(owner)} {d.v(owner,"поднял")} из могилы {who(p,"a")} для работы')
        if req.delta['child']:
            relation='Дочь' if female(j.w,kin) else 'Сын'
            noun='мать' if female(j.w,p) else 'отца'
        elif past['spouse']==kin:
            relation='Вдова' if female(j.w,kin) else 'Вдовец'
            noun='жену' if female(j.w,p) else 'мужа'
        else:
            relation='Родственница' if female(j.w,kin) else 'Родственник'
            if set(j.w.p[p].parents)&set(j.w.p[kin].parents):
                relation='Сестра' if female(j.w,kin) else 'Брат'
            noun=who(p,'a')
        meeting=j.before(req,'evidence')
        if meeting and meeting.kind=='recoil' and meeting.b==kin:
            d.add(meeting,f'{relation} {who(kin)} в страхе {d.v(kin,"отшатнулся")} от {who(p,"g")}')
        if work.why not in ('forge','mend','guard'):
            continue
        action=dict(forge='выковал',mend='вылечил',guard='взял')[work.why]
        target={'forge':f'меч для {who(speaker,"g")}', 'mend':who(speaker,'a'),
                'guard':f'под защиту {who(speaker,"a")}'}[work.why]
        d.add(work,f'{"Покойная" if female(j.w,p) else "Покойный"} {who(p)} {d.v(p,action)} {target}')
        d.add(req,f'{relation} {who(kin)} {d.v(kin,"попросил")} {who(owner,"a")} вернуть {noun} в могилу')
        reason={'guard':'за защиту','mend':'за исцеление','forge':'за меч'}[work.why]
        d.add(e,f'В благодарность {reason} {who(speaker)} {d.v(speaker,"попросил")} оставить {who(p,"a")} в деревне')
        love=j.before(end,'love')
        if love and love.kind=='deathless_love':
            d.add(love,f'{who(owner)} {d.v(owner,"полюбил")} {who(p,"a")} после воскрешения')
            d.proof.append(bind)
        stay=end.kind=='keep_bound'
        decision=d.v(owner,'отказался' if stay else 'согласился')
        d.add(end,f'{who(owner)} {decision} исполнить просьбу {who(kin,"g")} о погребении')
        d.end(first,end,1,.9 if first.id<dead.id else .65,1 if first.id<dead.id or love else .75,1,1)


def rescue_price(f):
    j=f.index
    for e in j.kind['reckoning']:
        if e.why!='save' or e.delta['status']!='free':
            continue
        vow=j.before(e,'vow')
        rescue=j.before(e,'result')
        if not vow or not rescue or rescue.kind not in ('ransom','release') or rescue.a==vow.a:
            continue
        cell=j.before(rescue,'cell')
        report=j.before(vow,'cause')
        if (not cell or not report or cell.kind!='capture' or cell.id not in report.refs or
                cell.b!=vow.c or cell.b!=rescue.delta['free']):
            continue
        price=rescue.delta.get('paid',0)
        for pay in j.children(vow,'join','pact',edge='vow'):
            if pay.id>=rescue.id or pay.a!=vow.a:
                continue
            pact=pay.kind=='pact'
            fee=pay.delta.get('fee',0)
            if not pact and (not price or fee<3*price):
                continue
            d=Draft(f,'price',pay,'pact' if pact else 'fee')
            d.proof.extend([report,e])
            d.capture(cell)
            i=pay.a
            d.add(vow,f'{who(i)} {d.v(i,"решил")} освободить {d.relative(cell.b,i,cell)}')
            if pact:
                due=j.child(pay,'collect_sight',edge='cause')
                scar=j.child(due,'maim',edge='cause')
                if not scar or scar.delta['loss']!='sight':
                    continue
                d.add(pay,f'За год нечеловеческой силы {who(i)} {d.v(i,"пообещал")} дьяволу зрение')
                d.proof.append(due)
                d.add(scar,f'В уплату за силу дьявол забрал зрение у {who(i,"g")}')
                last=max(rescue,scar,key=lambda x:x.id)
            else:
                guard=next((a for a in j.children(vow,'night_guard') if a.b==pay.b and
                            pay.id<a.id<rescue.id),None)
                dark=j.before(guard,'cause')
                if dark and dark.kind=='dark' and dark.a==i and dark.id<pay.id and vow.id in dark.refs:
                    d.add(dark,f'{who(i)} {d.v(i,"отложил")} поход из страха ночевать в одиночку')
                    d.add(guard,f'Теперь {who(i,"d")} было с кем ночевать в пути')
                    d.variant='fear'
                if pay.b not in (cell.a,cell.b,rescue.a):
                    d.roles[pay.b]='спутница' if female(j.w,pay.b) else 'спутник'
                d.add(pay,f'{who(i)} {d.v(i,"нанял")} {who(pay.b,"a")} в поход за {coins(fee)}')
                last=rescue
            d.rescue(rescue)
            d.end(cell,last,.8,1 if pact else min(1,fee/(price*6)),1,1,1 if d.context else .5)


def graft_price(f):
    j=f.index
    for attack in j.kind['attack']:
        motive=j.before(attack,'motive')
        if not motive or motive.kind not in ('form_still','form_take') or (motive.a,motive.b)!=(attack.b,attack.a):
            continue
        win,end=j.outcome(attack)
        if not end or end.kind!='kill' or end.b!=motive.a:
            continue
        sign=j.before(motive,'change')
        graft=j.before(sign,'trigger')
        body=j.child(sign,'form_change',edge='change')
        loss=j.child(graft,'organ_price',edge='sacrifice')
        if (not graft or not body or not loss or graft.kind!='organ_graft'
                or graft.a!=end.b or body.id not in win.refs or body.why not in GIFTS):
            continue
        d=Draft(f,'price',graft,'graft')
        d.proof.extend([win,sign])
        i,z=graft.a,attack.a
        gift=GIFTS[body.why]
        source=j.before(graft,'origin')
        first=graft
        if source and source.kind=='organ_sale' and source.a in (graft.b,z):
            d.add(source,f'{who(source.a)} {d.v(source.a,"продал")} {who(i,"d")} {gift.name} за {coins(source.delta["paid"])}')
            first=source
        d.add(graft,f'{who(graft.b)} {d.v(graft.b,"пересадил")} {who(i,"d")} {gift.name}')
        d.add(loss,f'В обмен на {gift.effect} {who(i)} {d.v(i,"забыл")} часть ремесла')
        d.add(body,f'Из-за пересадки {who(i)} {d.v(i,"стал")} {SHAPES[body.why].title}')
        d.affliction(motive)
        d.add(attack,f'В ответ {who(z)} {d.v(z,"напал")} на {who(i,"a")}')
        d.death(end)
        d.end(first,end,.9,1,1 if z in (graft.b,source.a if source else 0) else .75,1,.6)


def failed_price(f):
    j=f.index
    for e in j.kind['epic_fail']:
        scar=j.before(e,'result')
        vow=j.before(e,'vow')
        origin=j.before(e,'origin')
        if not scar or scar.kind!='maim' or not vow or not origin:
            continue
        ordeal=j.before(scar,'cause')
        if not ordeal or ordeal.kind!='ash_trial' or ordeal.delta['success']:
            continue
        key=e.delta['feat']
        d=Draft(f,'price',scar,'ordeal')
        i=e.a
        if key=='underworld' and origin.delta.get('dead')==e.b:
            if not d.death(origin):
                continue
            target=d.relative(e.b,i,origin)
            goal=f'вернуть {target} из царства мёртвых'
        elif key=='souls' and origin.kind=='soul_taken':
            d.add(origin,f'Дьявол забрал душу {who(origin.b,"g")}')
            goal='освободить души из плена дьявола'
        elif key=='seal' and origin.kind=='gate_open':
            d.add(origin,f'При вскрытии сокровищницы {who(origin.a)} {d.v(origin.a,"открыл")} врата в мир мёртвых')
            goal=FEATS[key]
        else:
            continue
        d.add(vow,f'{who(i)} {d.v(i,"решил")} {goal}')
        d.proof.append(ordeal)
        loss={'hand':'руку','sight':'зрение','magic':'способность колдовать'}[scar.delta['loss']]
        d.add(scar,f'На испытании {who(i)} {d.v(i,"потерял")} {loss}')
        d.add(e,{'underworld':f'Душа {who(e.b,"g")} осталась в царстве мёртвых',
                 'souls':'Пленные души остались у дьявола','seal':'Врата в мир мёртвых остались открытыми'}[key])
        d.end(origin,e,.6,1,.45,.7,1 if d.context else .3)


def price(f):
    rescue_price(f)
    graft_price(f)
    failed_price(f)


def search(w,enabled=None,weights=None):
    start=perf_counter()
    enabled=set(NODES if enabled is None else enabled)
    if enabled-set(NODES):
        raise ValueError(enabled-set(NODES))
    j=Journal(w)
    f=Search(j,enabled)
    indexed=perf_counter()
    for detect in (contradiction,return_effect,price,error,conflict):
        if detect.__name__ in enabled:
            detect(f)
    f.weave(j.names)
    found=perf_counter()
    rows=f.rank(weights)
    done=perf_counter()
    return rows,dict(index=indexed-start,detection=found-indexed,ranking=done-found,
                     total=done-start,admitted=f.admitted,eligible=len(rows),
                     admitted_counts={k:f.by_node[k] for k in NODES},
                     counts={k:sum(r['node']==k for r in rows) for k in NODES},
                     rejected={k+'/'+reason:v for (k,reason),v in f.rejected.items()})
