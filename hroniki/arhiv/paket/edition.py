"""Edition 15. Only the reader and the search know about this module."""
from collections import Counter, defaultdict
from time import perf_counter
from engine.edition import rank
from .incidents import (Draft, Journal, Search, NODES, TOKEN, who, female, verb,
                        return_effect, conflict, contradiction, error, price, coins)
from .russian import form, years
from .anatomy import GIFTS
from .forms import SHAPES
from .epics import FEATS
from .heroes import PATHS

# We only accept these as evidence for the explicit uses below. An imprint or
# a previous event alone is not evidence for a new action.
EXTRA={'binding','silence','curse','release','need','spirit','army','strike','work','affliction'}
DEEDS=dict(egg='вырастить дракона',cleanse='избавить целый край от проклятия',
           underworld='вернуть душу из царства мёртвых',souls='отнять у дьявола пленные души',
           seal='запечатать врата в мир мёртвых',undying='обрести вечную молодость',
           evacuate='спасти жителей проклятой долины',bridge='провести мост в обход тролля',
           tribute='избавить край от дани дракону',necromancer='одолеть некроманта',
           convoy='доставить святыню в осаждённый край',frost='растопить вечный лёд')


def elapsed(days):
    if days>=360:
        return 'Спустя '+('год' if days<720 else years(days//360))
    if days>=60:
        return 'Несколько месяцев спустя'
    if days>=30:
        return 'Месяц спустя'
    if days>0:
        return 'Вскоре после этого'
    return 'В тот же день'


def trade(j,i,case):
    name=j.roles[i]
    if name=='швея' and case!='n':
        return dict(a='швею',g='швеи',d='швее',i='швеёй')[case]
    return form(name,case)


def protagonist(d):
    if hasattr(d,'hero'):
        return d.hero
    a=d.anchor
    if d.node=='conflict':
        return a.c  # relative who asks for burial
    if a.kind=='aid':
        return a.b
    return a.a


def motive(d,battle):
    j=d.j
    a,b=battle.a,battle.b
    m=j.before(battle,'motive')
    if battle.why in ('save','escape'):
        if not m or m.kind!='capture' or m.a!=b or m.b!=(battle.c if battle.why=='save' else a):
            return False
        d.capture(m)
        if battle.why=='save':
            kin=j.kin(m.b,a,m)
            if not kin:
                return False
            d.add(battle,f'{who(a)} {d.v(a,"напал")} на {who(b,"a")}, чтобы освободить {d.relative(m.b,a,m)}')
    if battle.why=='avenge':
        if not m or m.id not in d.text and m not in d.proof:
            return False
        if m.kind=='news' and m.id not in d.text:
            victim=j.before(m,'report')
            if not victim or victim.id not in d.text or not j.kin(victim.b,a,victim):
                return False
    if battle.why=='recover' and (not m or m.id not in d.text):
        return False
    return True


def work_line(d,e,worker,kind='dead'):
    """Use the actual assignment, requester and need, not the worker's trade."""
    j=d.j
    target=e.c
    need=j.before(e,'need')
    when={'war':'Когда началась война, ', 'fiend':'Во время набега бесов, ',
          'hunger':'Когда в деревне начался голод, ', 'plague':'Во время чумы, '}
    prefix=when.get(need.kind,'') if need else ''
    if kind=='dead':
        subject=who(worker)
        prefix+=f'по приказу {who(e.a,"g")} '
    elif kind=='ghost':
        subject='дух '+who(worker,'g')
    else:
        subject='дракончик'
    def act(word):
        return d.v(worker,word) if kind=='dead' else word
    if e.why in ('mend','dispel','guard','forge') and not target:
        return False
    if e.why=='guard':
        line=f'{act("встал")} на защиту {who(target,"g")}'
    elif e.why=='mend':
        line=f'{act("вылечил")} {who(target,"a")}'
    elif e.why=='dispel':
        line=f'{act("снял")} проклятие с {who(target,"g")}'
    elif e.why=='forge':
        line=f'{act("помог")} выковать меч для {who(target,"g")}'
    elif e.why=='farm':
        line=f'{act("вышел") if kind!="dead" else act("отправился")} пахать поля'
    elif e.why=='supply':
        line=f'{act("доставил")} припасы в деревню'
    elif e.why=='mine':
        line=f'{act("отправился")} добывать руду'
    else:
        return False
    d.add(e,prefix+subject+' '+line)
    if prefix and need and need.kind in when:
        d.proof.append(need)
    return True


def enrich(d):
    j=d.j
    for n in sorted(d.text):
        e=j.log[n]
        if e.kind=='vow' and e.delta.get('feat')=='seal':
            d.add(e,f'{who(e.a)} {d.v(e.a,"решил")} запечатать врата. Закрыть их можно было только с той стороны')
        if e.kind=='natural' and female(d.w,e.a):
            d.text[n]=d.text[n].replace('умера','умерла')
        if e.kind=='ask_rest' and j.before(e,'evidence') and j.before(e,'evidence').id in d.text:
            d.text[n]=d.text[n].removeprefix('Вдова ').removeprefix('Вдовец ')
        if e.kind=='attack' and e.why=='hunt' and any(j.log[m].kind=='vow' and j.log[m].a==e.a and j.log[m].delta.get('feat')=='necromancer' for m in d.text):
            d.add(e,f'{who(e.a)} {d.v(e.a,"вызвал")} {who(e.b,"a")} на бой')
        if e.kind=='maim' and e.why=='epic':
            test=j.before(e,'cause')
            if test and test.kind=='ash_trial':
                task=dict(seal='У самых врат',souls='В схватке за души пленников',underworld='На пути в царство мёртвых',
                          cleanse='Пытаясь снять проклятие,')
                d.text[n]=d.text[n].replace('На испытании',task.get(test.delta['feat'],'На испытании'))
        if e.kind=='attack' and not motive(d,e):
            return 'missing_motive'
        if e.kind=='turn' and (not j.before(e,'bond') or j.before(e,'bond').id not in d.text):
            return 'missing_bond'
        if e.kind=='form_change' and e.why!='lich':
            sign=j.before(e,'change')
            if sign and sign.id not in d.text and e.why in SHAPES:
                d.add(sign,f'У {who(e.a,"g")} {SHAPES[e.why].sign}')
        if e.kind in ('release','ransom') and e.delta.get('free'):
            capture=j.before(e,'cell')
            if capture and capture.kind=='capture' and capture.b==e.delta['free'] and capture.id not in d.text:
                cast={int(z) for line in d.text.values() for z,_ in TOKEN.findall(line)}
                if capture.a not in cast and len(cast)>=4:
                    d.add(capture,f'{who(capture.b)} {d.v(capture.b,"попал")} в плен')
                else:
                    d.capture(capture)
        if e.kind=='epic_win' and e.delta.get('feat')=='underworld':
            death=j.before(e,'origin')
            if not death or not j.kin(e.b,e.a,death):
                return 'unknown_tie'
            kin=j.kin(e.b,e.a,death)
            relation={'сына':'сына','дочь':'дочери','мать':'матери','отца':'отца','брата':'брата',
                      'сестру':'сестры','мужа':'мужа','жену':'жены'}[kin]
            pronoun='своей' if female(j.w,e.b) else 'своего'
            d.add(e,f'{who(e.a)} {d.v(e.a,"вернул")} из царства мёртвых душу {pronoun} {relation} — {who(e.b,"g")}')
        if e.kind=='legend_rescue' and not any(j.log[i].kind=='legend_origin' for i in d.text):
            return 'missing_deed'
        if e.kind in ('form_still','form_take') and not any(j.log[i].kind=='form_change' and j.log[i].a==e.a for i in d.text):
            sign=j.before(e,'change')
            body=j.child(sign,'form_change',edge='change')
            graft=j.before(sign,'trigger')
            if not body or body.id>e.id or not graft or graft.kind!='organ_graft':
                return 'missing_transformation'
            d.proof.append(sign)
            gift=GIFTS[e.why]
            d.add(graft,f'{who(graft.b)} {d.v(graft.b,"пересадил")} {who(e.a,"d")} {gift.name}')
            loss=j.child(graft,'organ_price',edge='sacrifice')
            if loss:
                d.add(loss,f'За {gift.effect} {who(e.a)} {d.v(e.a,"расплатился")} частью своих знаний о ремесле')
            d.add(body,f'После пересадки {who(e.a)} {d.v(e.a,"стал")} {SHAPES[e.why].title}')
        if e.kind=='attack' and e.why=='hunt' and not j.w.p[e.b].beast and not any(
                j.log[i].kind in ('dead_rise','form_still','form_take') and j.log[i].a==e.b for i in d.text):
            return 'unexplained_hunt'
        if e.kind=='vow' and e.delta.get('feat')=='convoy':
            d.add(e,f'Чтобы защитить жителей от беды, {who(e.a)} {d.v(e.a,"решил")} доставить в долину святыню')
        if e.kind=='vow' and e.delta.get('feat')=='souls':
            call=j.before(e,'cause')
            origin=j.before(call,'origin')
            if not origin or origin.id not in d.text or origin.kind!='soul_taken':
                return 'missing_soul'
            d.proof.append(call)
            d.add(e,f'Узнав об участи {who(origin.b,"g")}, {who(e.a)} {d.v(e.a,"поклялся")} освободить пленников дьявола')
        if e.kind=='vow' and e.delta.get('feat')=='underworld' and not j.kin(e.b,e.a,e):
            if e.a not in j.w.p[e.b].parents and not j.kin(e.b,e.a,j.log[j.w.p[e.b].death]):
                return 'unknown_tie'
        if e.kind=='village_plea':
            work=j.before(e,'evidence')
            if not work or not work_line(d,work,e.b):
                return 'missing_job'
        if e.kind=='organ_graft':
            sign=j.child(e,'form_sign',edge='trigger')
            if sign and sign.why in SHAPES and any(j.log[i].kind=='form_change' for i in d.text):
                d.add(sign,f'У {who(e.a,"g")} {SHAPES[sign.why].sign}')
        if e.kind=='epic_fail' and e.delta['feat']=='souls':
            origin=j.before(e,'origin')
            d.add(e,f'Душа {who(origin.b,"g")} так и осталась у дьявола')
    return ''


def fate(j,i,last,known):
    """A separate biographical frame. Never add a causal edge to a later death."""
    p=j.w.p[i]
    end=j.log[p.death] if p.death else None
    v=lambda s: {'умер':'умерла','погиб':'погибла'}.get(s,verb(j.w,i,s)) if p.female else s
    def after(e,s):
        return e,elapsed(e.day-last.day)+' '+s
    if end and end.id>last.id:
        if end.kind=='natural':
            reason=dict(age='от старости',plague='от чумы',hunger='от голода').get(end.why,'')
            return after(end,f'{who(i)} {v("умер")} {reason}'.rstrip())
        if end.kind=='kill':
            x=end.a
            if j.w.p[x].beast:
                return after(end,f'{who(i,"a")} {verb(j.w,x,"убил")} {j.roles[x]}')
            if x in known:
                return after(end,f'{who(x)} {verb(j.w,x,"убил")} {who(i,"a")}')
            why=dict(raid='во время набега',avenge='в схватке из-за давней обиды',
                     duel='на поединке',hunt='на охоте',save='в бою за пленника',
                     escape='при попытке побега',rule='в борьбе за власть',revolt='во время мятежа',
                     relic='в схватке за реликвию',rob='в стычке из-за добычи').get(end.why,'в бою')
            return after(end,f'{who(i)} {v("погиб")} {why}')
        if end.kind=='sealed_inside':
            return after(end,f'{who(i)} {v("погиб")}, запечатав врата в мир мёртвых изнутри')
    if end and end.id<=last.id:
        for e in j.after[end.id]:
            if e.id<=last.id or e.b!=i or e.kind not in ('dead_rise','bind_body','soul_return'):
                continue
            if e.kind=='soul_return':
                return after(e,f'душу {who(i,"g")} вернули из царства мёртвых')
            task='для работы' if e.kind=='bind_body' else 'для войны'
            return after(e,f'{who(i,"a")} подняли из могилы {task}')
        for source in (last,end):
            for e in j.after[source.id]:
                if e.id>last.id and e.kind=='legend_origin' and e.a==i:
                    return e,f'После гибели {who(i,"g")} о {"ней" if p.female else "нём"} сложили песню'
        return None
    for e in reversed(j.later[i]):
        if e.id<=last.id:
            break
        if e.kind=='marry':
            return after(e,f'{who(i)} {"вышла замуж" if p.female else "женился"}')
        if e.kind=='crown' and e.a==i:
            return after(e,f'{who(i)} {v("занял")} престол')
        if e.kind=='soul_taken' and e.b==i:
            return after(e,f'дьявол забрал душу {who(i,"g")}')
    return None


def closing(j,i,last,known,room):
    ending=fate(j,i,last,known)
    if not ending:
        return []
    end,text=ending
    if room<2 or end.id!=j.w.p[i].death:
        return [ending]
    beyond=fate(j,i,end,known)
    if beyond and beyond[0].kind in ('dead_rise','bind_body','soul_return'):
        return [ending,beyond]
    # A single additional milestone, never a list of jobs or unrelated battles.
    for e in reversed(j.later[i]):
        if e.id<=last.id:
            break
        if e.a!=i or e.id>=end.id or e.day<=last.day or e.day>=end.day:
            continue
        if e.kind=='hero_promotion' and e.delta['rank']>=2 and not (e.why=='mage' and j.roles[i] in ('маг','колдунья','чародей','волшебница')):
            title='драконоборцем' if e.delta['rank']==3 else PATHS[e.why][1]
            if j.roles[i]==PATHS[e.why][0]:
                continue
            action=verb(j.w,i,'стал')+' '+title
        elif e.kind=='crown':
            action=verb(j.w,i,'занял')+' престол'
        elif e.kind=='law_confess' and last.kind=='law_confess':
            action='снова '+verb(j.w,i,'признался')+' в краже чужой славы'
        elif e.kind=='form_life' and last.kind=='form_life' and not e.delta['left']:
            action=verb(j.w,i,'израсходовал')+' последнюю чужую жизнь'
        else:
            continue
        milestone=(e,elapsed(e.day-last.day)+f' {who(i)} {action}')
        return [milestone,fate(j,i,e,known)]
    return [ending]


def motif(d):
    events=[d.j.log[n] for n in sorted(d.text)]
    kinds={e.kind for e in events}
    for e in events:
        if e.kind=='form_change':
            if e.why=='lich':
                return 'lich','life'
            if 'legend_rescue' in kinds:
                return 'song','saved'
            if 'organ_heal' in kinds:
                return 'metamorphosis','healing'
            return 'metamorphosis','mercy' if 'form_mercy' in kinds else 'revenge'
    if 'curse_pass' in kinds:
        return 'curse','inherit'
    if 'relic_will' in kinds:
        return 'relic','saved'
    if 'legend_rescue' in kinds:
        return 'song','saved'
    if 'pact' in kinds:
        return 'devil','pact'
    if d.variant=='ordeal':
        return 'quest',next(e.delta['feat'] for e in events if e.kind=='epic_fail')+'/defeat'
    if 'bind_body' in kinds:
        return 'dead',('burial' if 'village_plea' in kinds else d.variant)
    if getattr(d,'theme',None) in ('song','promise','heat','vault'):
        return d.theme,'consequence'
    if getattr(d,'theme',None) in ('dragon','spirit'):
        return d.theme,('labor' if d.variant in ('mine','farm','supply') else 'aid')
    return getattr(d,'theme',None),d.variant


def introduce(d,i,first):
    j=d.j
    seen={i}
    for n in sorted(d.text):
        def prefix(match):
            z,case=int(match[1]),match[2]
            if z in seen or z in d.roles or j.w.p[z].beast:
                return match[0]
            seen.add(z)
            prev=match.string[:match.start()].lower()
            if prev.strip() in ('некромант','некромантка'):
                return match[0]
            if prev.endswith(('некромант ','некромантка ','некроманта ','некромантку ',
                              'мужа ','жену ','сына ','дочь ','мать ','отца ','брата ','сестру ',
                              'сын ','брат ','сестра ','вдова ','вдовец ','покойный ','покойная ')):
                return match[0]
            return trade(j,z,case)+' '+match[0]
        d.text[n]=TOKEN.sub(prefix,d.text[n])
    # Even a disaster before the hero's birth must not displace the lead.
    p=j.w.p[i]
    at=next(j.log[n] for n in sorted(d.text) if any(int(z)==i for z,_ in TOKEN.findall(d.text[n])))
    age=(at.t-p.born)//4
    if age<0:
        return False
    folk={'dwarf':'гномов','elf':'эльфов','orc':'орков','human':'людей'}[p.career.folk]
    name=j.names[i]
    role=j.roles[i]
    if len(p.parents)==2 and (folk=='людей' or p.job%2 or role in [j.roles[x] for x in p.parents]):
        parents=sorted(p.parents,key=lambda z:j.w.p[z].female)
        jobs=[trade(j,x,'g') for x in parents]
        noun='дочерью' if p.female else 'сыном'
        line=f'{role} {name} {d.v(i,"был")} {noun} {jobs[0]} и {jobs[1]}.'
    elif folk!='людей':
        line=f'{role} {name} {d.v(i,"происходил")} из рода {folk}.'
        if age>=50:
            line=f'{role} {name} {d.v(i,"родился")} в семье {folk}.'
    else:
        line=f'{"Жила" if p.female else "Жил"} на свете {role} {name}.'
    if first.t<p.born:
        line+=' А началось всё ещё до '+('её' if p.female else 'его')+' рождения.'
    elif at.id==first.id:
        was='был' if age%10==1 and age%100!=11 else 'было'
        line+=f' Когда всё началось, {"ей" if p.female else "ему"} {was} {years(age)}.'
    d.intro=line[:1].upper()+line[1:]
    return True


class Editor(Search):
    def __init__(self,j,enabled,prior):
        super().__init__(j,enabled)
        self.prior=prior
        # Only a validated consumption of the specific charged relic may
        # contribute an edge labelled previous (see rewards).
        j.allowed=j.allowed|EXTRA
        j.later=defaultdict(list)
        for e in j.log[1:]:
            if e.kind in ('marry','crown','soul_taken','hero_promotion','law_confess','form_life','legend_lives'):
                j.later[e.a].append(e)
                j.later[e.b].append(e)
            for n,tag in e.refs.items():
                if tag in EXTRA:
                    j.after[n].append(e)

    def edit(self,d,first,last):
        def reject(why):
            self.rejected[d.node,why]+=1
        if any(d.anchor.id in ids or len(ids.intersection(d.text))>=min(len(ids),len(d.text))*.6
               for ids in self.prior):
            return reject('previous_edition')
        issue=enrich(d)
        if issue:
            return reject(issue)
        theme,meaning=motif(d)
        if theme=='relic' and not any(d.j.log[n].kind=='relic_will' and d.j.log[n].delta['saved']==protagonist(d) for n in d.text):
            return reject('unrelated_rescue')
        if not theme:
            return reject('no_magic')
        i=protagonist(d)
        ids=sorted(d.text)
        if not i or i in d.roles or d.w.p[i].beast:
            return reject('no_hero')
        appearances=sum(any(int(z)==i for z,_ in TOKEN.findall(d.text[n])) for n in ids)
        if appearances<2:
            return reject('weak_focus')
        known={int(z) for t in d.text.values() for z,_ in TOKEN.findall(t)}
        if not known.issubset(d.w.p) or any(d.w.p[z].beast and d.w.p[z].beast not in d.w.d.BEASTS for z in known):
            return reject('ambiguous')
        first,last=d.j.log[ids[0]],d.j.log[ids[-1]]
        after=closing(d.j,i,last,known,12-len(ids))
        if not after:
            return reject('no_epilogue')
        if not introduce(d,i,first):
            return reject('bad_age')
        for pos,(epilogue,line) in enumerate(after):
            if pos and line.startswith('Спустя '):
                line=line.replace('Спустя ','Ещё через ',1)
            d.add(epilogue,line)
        if len(d.text)>12:
            return reject('size')
        irony=getattr(d,'irony',.5)
        if theme=='metamorphosis' and any(d.j.log[n].kind=='organ_sale' and
                d.j.log[n].a==last.a for n in ids):
            irony=1
        if theme in ('curse','song','devil'):
            irony=1
        self.verified=getattr(d,'verified',())
        self.pending=dict(hero=i,hero_name=d.j.names[i],intro=d.intro,theme=theme,motif=theme+'/'+meaning,plot=ids,
                          epilogue=epilogue.id,closing=[e.id for e,_ in after],irony=irony,focus=min(1,1.65*appearances/len(ids)))
        return first,last

    def submit(self,node,anchor,cards,**kw):
        details=self.pending
        tail=[(n,cards.pop(n)) for n in details['closing']]
        old=len(self.candidates)
        super().submit(node,anchor,cards,verified=self.verified,**kw)
        if len(self.candidates)==old:
            return
        r=self.candidates[-1]
        r.update(details)
        for n,text in tail:
            r['cards'].append(dict(id=n,year=self.index.log[n].day//360+1,text=text,
                                   mentions=kw['mentions'][n],frame='epilogue'))
        r['cards'][0]['frame']='opening'
        r['features'].update(genre=1,irony=details['irony'],focus=details['focus'],
                             coherence=1)


def draft(f,node,e,hero,theme,variant,irony=.75):
    d=Draft(f,node,e,variant)
    d.hero,d.theme,d.irony=hero,theme,irony
    return d


def wonders(f):
    j=f.index
    for e in j.kind['turnip']:
        crown=j.before(e,'cause')
        wish=j.before(crown,'cause')
        if not wish or wish.kind!='wish_crown' or crown.kind!='tin_crown' or wish.a!=e.a:
            continue
        a=e.a
        d=draft(f,'error',e,a,'wish','literal',1)
        d.add(wish,f'За все свои сбережения {who(a)} {d.v(a,"попросил")} у джинна корону')
        d.add(crown,f'Джинн вручил {who(a,"d")} жестяную корону. Королевства в придачу никто не обещал')
        d.add(e,f'В короне {who(a)} {d.v(a,"принял")} репу за скипетр и {d.v(a,"отдал")} за неё {coins(e.delta["paid"])}')
        d.end(wish,e,.8,1,1,1,.3)

    for pay in j.kind['law_repay']+j.kind['law_grave']:
        weight=j.before(pay,'cause')
        broken=j.before(weight,'cause')
        promise=j.before(weight,'promise')
        dead=j.before(promise,'dead')
        if not dead or promise.why!='care' or not broken or dead.kind!='kill' or not j.kin(pay.b,dead.b,dead):
            continue
        a,b=pay.a,pay.b
        d=draft(f,'contradiction',weight,a,'promise',pay.kind,1)
        d.add(dead,f'В бою за {who(a,"a")} погиб{"ла" if female(j.w,dead.b) else ""} {who(dead.b)}')
        kin=j.kin(b,dead.b,dead)
        to={'сына':'сыну','дочь':'дочери','мать':'матери','отца':'отцу','брата':'брату',
            'сестру':'сестре','мужа':'мужу','жену':'жене'}[kin]
        d.add(promise,f'{who(a)} {d.v(a,"пообещал")} {coins(pay.delta["amount"])} {to} {who(dead.b,"g")} — {who(b,"d")}')
        d.add(broken,f'Прошло полгода. {who(a)} так и не {d.v(a,"заплатил")}')
        d.add(weight,f'За нарушенное слово к ноге {who(a,"g")} приросла гиря')
        drag=j.child(weight,'law_drag',edge='cause')
        if drag and drag.id<pay.id and drag.delta['days']==2:
            d.add(drag,f'Из-за гири {who(a)} {d.v(a,"потерял")} в пути ещё два дня')
        action=(f'оставил долг на могиле {who(b,"g")}' if pay.kind=='law_grave' else
                f'отдал семье погибшего обещанные деньги')
        if female(j.w,dead.b):
            action=action.replace('погибшего','погибшей')
        d.add(pay,f'{who(a)} {d.v(a,action.split()[0])} {action.split(" ",1)[1]}, и гиря рассыпалась')
        d.end(dead,pay,.85,.8,1,1,.85)

    for passed in j.kind['curse_pass']:
        kill=j.before(passed,'cause')
        win=j.before(kill,'blow')
        fight=j.before(win,'contest')
        hexed=j.before(passed,'burden')
        if not fight or not hexed or hexed.kind!='hex' or hexed.a!=kill.b:
            continue
        d=draft(f,'return_effect',passed,kill.a,'curse','inherit',1)
        if not d.attack(fight):
            continue
        d.add(hexed,f'На {who(kill.b,"a")} пало проклятие')
        d.death(kill)
        d.proof.append(win)
        d.add(passed,f'Убив {who(kill.b,"a")}, {who(kill.a)} {d.v(kill.a,"унаследовал")} и проклятие')
        d.end(hexed,passed,.95,1,1,1,.7)


def service(f):
    j=f.index
    for end in j.kind['law_wage']+j.kind['deathless_love']:
        wage=end.kind=='law_wage'
        strike=j.before(end,'cause') if wage else None
        work=j.before(strike,'cause') if wage else j.before(end,'evidence')
        if not work or work.kind not in ('magic_work','magic_shift','magic_forge'):
            continue
        owner,p=end.a,end.b
        bind=next((j.log[n] for n,k in work.refs.items() if k=='source'
                   and j.log[n].kind=='bind_body' and (j.log[n].a,j.log[n].b)==(owner,p)),None)
        if not bind or work.b!=p or work.a!=owner:
            continue
        d=draft(f,'conflict',end,owner,'dead','strike' if wage else 'love',1)
        if not work_line(d,work,p):
            continue
        title='Некромантка' if female(j.w,owner) else 'Некромант'
        d.add(bind,f'{title} {who(owner)} {d.v(owner,"поднял")} из могилы {who(p,"a")} и {d.v(owner,"взял")} к себе на службу')
        if wage:
            if not j.kin(end.c,p,bind):
                continue
            d.add(strike,f'{who(p)} {d.v(p,"отказался")} работать дальше, пока родне не заплатят за труды')
            # Name the actual recipient, with the relationship at the time.
            kin=j.kin(end.c,p,bind)
            to={'сына':'сыну','дочь':'дочери','мать':'матери','отца':'отцу','брата':'брату',
                'сестру':'сестре','мужа':'мужу','жену':'жене'}[kin]
            d.add(end,f'{who(owner)} {d.v(owner,"отдал")} заработок {to} {who(p,"g")} — {who(end.c,"d")}. Мертвец снова мог работать')
        else:
            d.add(end,f'{who(owner)} {d.v(owner,"полюбил")} {who(p,"a")}, {"которую" if female(j.w,p) else "которого"} {d.v(owner,"поднял")} из могилы')
        d.end(bind,end,1,.7,1,1,1)

    for e in j.kind['form_mercy']:
        sign=j.before(e,'change')
        g=j.before(sign,'trigger')
        change=j.child(sign,'form_change',edge='change')
        loss=j.child(g,'organ_price',edge='sacrifice')
        if not g or not loss or g.kind!='organ_graft' or not change or change.id>=e.id:
            continue
        a,b=e.a,e.b
        gift=GIFTS[e.why]
        d=draft(f,'contradiction',e,a,'metamorphosis','mercy',.9)
        relation=j.kin(b,a,e)
        if not relation:
            relation={'friend':('подругу' if female(j.w,b) else 'друга'),
                      'beloved':('любимую' if female(j.w,b) else 'любимого')}.get(e.delta['relation'])
        if not relation:
            continue
        d.add(g,f'{who(g.b)} {d.v(g.b,"пересадил")} {who(a,"d")} {gift.name}')
        d.add(loss,f'За {gift.effect} {who(a)} {d.v(a,"расплатился")} частью своих знаний о ремесле')
        d.add(change,f'{who(a)} {d.v(a,"превратился")} в '+dict(spider='гигантского паука',troll='тролля',basilisk='василиска',hoard='дракона',firebird='жар-птицу')[e.why])
        d.add(e,f'Но даже в этом облике {who(a)} {d.v(a,"узнал")} {relation} {who(b,"a")} и никого не {d.v(a,"тронул")}')
        d.end(g,e,.95,1,1,.85,1)

    for e in j.kind['form_life']:
        sign=j.before(e,'change')
        risen=j.before(sign,'trigger')
        body=j.child(sign,'form_change',edge='change')
        if not body or not risen or risen.kind!='dead_rise' or e.b not in body.delta['anchors']:
            continue
        a=e.a
        d=draft(f,'price',e,a,'lich','life',1)
        d.add(risen,f'{who(a)} {d.v(a,"поднял")} из могилы очередного бойца для своего войска')
        d.add(sign,f'У {who(a,"g")} перестало биться сердце')
        d.add(body,f'{who(a)} {d.v(a,"стал")} личом. Теперь вместо {"неё" if female(j.w,a) else "него"} могли умереть поднятые бойцы')
        d.add(e,f'Когда за {who(a,"i")} пришла смерть, вместо {"неё" if female(j.w,a) else "него"} в прах {"рассыпалась" if female(j.w,e.b) else "рассыпался"} {who(e.b)} из мёртвого войска')
        d.end(risen,e,.9,1,1,1,.8)

    for e in j.kind['revive']:
        cure=j.before(e,'release')
        spell=j.before(e,'curse')
        notice=j.before(cure,'evidence')
        if not spell or spell.why!='stone' or not notice or cure.kind!='remembered_aid':
            continue
        a,b=cure.a,e.a
        if cure.b!=b or spell.b!=b or notice.b!=a or notice.a!=b or not j.kin(b,a,spell):
            continue
        d=draft(f,'return_effect',cure,a,'stone','revive',.7)
        d.add(spell,f'Василиск обратил {who(b,"a")} в камень')
        d.add(notice,f'В каменной фигуре {who(a)} {d.v(a,"узнал")} {d.relative(b,a,spell)}')
        d.add(cure,f'Чтобы снять чары, {who(a)} {d.v(a,"заплатил")} {who(cure.c,"d")} {coins(cure.delta["paid"])}')
        d.add(e,f'{who(b)} {d.v(b,"ожил")}')
        d.end(spell,e,.8,.7,.9,1,1)


def song(f):
    j=f.index
    for confession in j.kind['law_confess']:
        bell=j.before(confession,'cause')
        theft=j.before(bell,'cause')
        origin=j.before(theft,'origin')
        deed=j.before(origin,'origin')
        if not deed or deed.a!=origin.a or deed.kind not in ('epic_win','epic_fail','vault_open','pulled_out'):
            continue
        a,b=theft.a,origin.a
        if a==b or b!=theft.c or not theft.delta['win']:
            continue
        failed=deed.kind=='epic_fail'
        d=draft(f,'error',theft,a,'song','false_victory' if failed else 'stolen',1)
        if deed.kind=='vault_open':
            d.add(deed,f'{who(b)} {d.v(b,"вскрыл")} древнюю сокровищницу')
        elif deed.kind=='pulled_out':
            d.add(deed,f'{who(b)} {d.v(b,"вытащил")} из-под завала {who(deed.b,"a")}')
        elif failed:
            d.add(deed,f'{who(b,"d")} так и не удалось {DEEDS[deed.delta["feat"]]}')
        else:
            d.add(deed,f'{who(b,"d")} удалось {DEEDS[deed.delta["feat"]]}')
        d.add(origin,f'Об этом {"поражении" if failed else "подвиге"} сложили песню')
        what='несуществующую победу' if failed else 'чужой подвиг'
        d.add(theft,f'Пересказывая песню, {who(a)} {d.v(a,"приписал")} {what} себе')
        d.add(bell,f'За кражу славы язык {who(a,"g")} превратился в колокол')
        clang=j.before(confession,'silence')
        if clang and clang.kind=='law_clang':
            d.add(clang,f'{who(a)} {d.v(a,"открыл")} рот, но вместо слов раздался звон')
        d.add(confession,f'Лишь когда {who(a)} {d.v(a,"признался")} в обмане, {"к ней" if female(j.w,a) else "к нему"} вернулся голос')
        d.end(deed,confession,.9,.8,1,1,.5)


def feats(f):
    j=f.index
    for win in j.kind['epic_win']:
        origin=j.before(win,'origin')
        vow=j.before(win,'vow')
        outcome=j.before(win,'result')
        if not origin or not vow or not outcome:
            continue
        a,b,k=win.a,win.b,win.delta['feat']
        if k=='necromancer' and outcome.kind=='kill' and origin.kind=='dead_rise':
            battle=j.before(outcome,'blow')
            fight=j.before(battle,'contest')
            if not fight or fight.a!=a or fight.b!=b or outcome.a!=a or origin.a!=b:
                continue
            d=draft(f,'return_effect',outcome,a,'legion','overthrow',.85)
            d.proof.extend([vow,win,battle])
            d.add(origin,f'{"Некромантка" if female(j.w,b) else "Некромант"} {who(b)} {d.v(b,"поднял")} из могилы {who(origin.b,"a")} для своего войска')
            d.add(vow,f'{who(a)} {d.v(a,"поклялся")} остановить мёртвое войско')
            if not d.attack(fight):
                continue
            d.death(outcome)
            d.end(origin,outcome,1,.7,1,1,.7)
        elif k=='seal' and outcome.kind=='sealed_inside' and origin.kind=='gate_open':
            d=draft(f,'price',outcome,a,'gate','seal',.85)
            d.proof.append(win)
            d.add(origin,f'Вскрыв сокровищницу, {who(origin.a)} {d.v(origin.a,"открыл")} врата в царство мёртвых')
            demon=next((e for e in j.children(origin,'fiend') if e.id<vow.id),None)
            if demon:
                d.add(demon,'Через открытые врата в людской мир хлынули бесы')
            d.add(vow,f'{who(a)} {d.v(a,"решил")} запечатать врата. Закрыть их можно было только с той стороны')
            oath=j.before(outcome,'previous')
            if oath and oath.kind=='epic_oath' and oath.refs.get(vow.id)=='vow':
                d.add(oath,f'{who(a)} {d.v(a,"шагнул")} за порог царства мёртвых')
            d.add(outcome,f'{who(a)} {d.v(a,"затворил")} врата изнутри ценой собственной жизни')
            d.end(origin,outcome,1,1,.95,1,.5)
        elif k=='souls' and origin.kind=='soul_taken':
            hexed=j.child(outcome,'hex',edge='cause')
            freed=next((e for e in j.children(origin,'soul_return',edge='origin')
                        if e.a==a and e.b==origin.b and e.refs.get(vow.id)=='vow'),None)
            if not freed or not hexed:
                continue
            d=draft(f,'price',hexed,a,'devil','freedom',1)
            d.add(origin,f'Дьявол забрал душу {who(origin.b,"g")}')
            d.add(vow,FEATS[k])
            d.add(outcome,f'{who(a)} {d.v(a,"разорвал")} договоры с дьяволом')
            d.add(freed,f'Душа {who(origin.b,"g")} вырвалась на свободу')
            d.add(hexed,f'А на {"саму" if female(j.w,a) else "самого"} {who(a,"a")} пало проклятие')
            d.end(origin,hexed,.95,.95,1,1,.7)
        elif k=='undying' and origin.kind=='vault_open':
            scar=j.child(outcome,'maim',edge='cause')
            if not scar or scar.delta['loss']!='magic':
                continue
            d=draft(f,'price',scar,a,'immortal','gift',.95)
            d.proof.append(win)
            d.add(origin,f'{who(origin.a)} {d.v(origin.a,"вскрыл")} сокровищницу в древних руинах')
            d.add(vow,f'След вечной молодости привёл {who(a,"a")} к этой сокровищнице')
            d.add(outcome,f'{who(a)} {d.v(a,"обрёл") if not female(j.w,a) else "обрела"} вечную молодость')
            d.add(scar,f'В уплату за неё {who(a)} навсегда {d.v(a,"лишился")} дара колдовать')
            d.end(origin,scar,.85,1,.9,1,.5)

    for src in j.kind['egg_hatch']+j.kind['soul_return']:
        egg=src.kind=='egg_hatch'
        if not egg and src.delta['feat']!='underworld':
            continue
        a,b=src.a,src.b
        vow=j.before(src,'vow')
        if not vow:
            continue
        seen=set()
        for work in j.children(src,'magic_work','magic_forge',edge='source'):
            if work.why in seen or not any(t['source']==src.id and t['kind']==('dragon' if egg else 'ghost')
                                          for t in work.delta['team']):
                continue
            theme='dragon' if egg else 'spirit'
            d=draft(f,'return_effect',work,a,theme,work.why,1 if work.why in ('farm','forge','mine') else .8)
            if not work_line(d,work,b,theme if egg else 'ghost'):
                continue
            if egg:
                nest=j.before(src,'origin')
                feed=next((e for e in j.children(vow,'egg_feed') if e.delta['month']==8),None)
                if not nest or not feed:
                    continue
                first=vow
                d.add(vow,f'{who(a)} {d.v(a,"решил")} вырастить собственного дракона')
                d.add(nest,f'Из драконьего гнезда {who(a)} {d.v(a,"забрал")} яйцо')
                d.add(feed,f'Восемь месяцев {who(a)} {d.v(a,"согревал")} яйцо у огня')
                d.add(src,'Скорлупа треснула. Из яйца выбрался дракончик')
            else:
                first=j.before(src,'dead')
                if not first or not j.kin(b,a,first) or not d.death(first):
                    continue
                d.add(vow,f'{who(a)} {d.v(a,"решил")} вернуть {d.relative(b,a,first)} из царства мёртвых')
                d.add(src,f'К {who(a,"d")} вернулась душа {who(b,"g")}. Теперь она могла помогать живым')
                oath=j.before(src,'previous')
                scar=j.child(oath,'maim',edge='cause')
                if scar and scar.delta['loss']=='sight':
                    d.proof.append(oath)
                    d.add(scar,f'За возвращение души {who(a)} {d.v(a,"заплатил")} зрением')
            seen.add(work.why)
            d.end(first,work,.9,.7 if egg else 1 if scar else .65,1,1,.65 if egg else 1)


def search(w,prior=(),enabled=None,weights=None):
    start=perf_counter()
    enabled=set(NODES if enabled is None else enabled)
    if enabled-set(NODES):
        raise ValueError(enabled-set(NODES))
    j=Journal(w)
    f=Editor(j,enabled,prior)
    for detect in (contradiction,return_effect,price,error,conflict):
        if detect.__name__ in enabled:
            detect(f)
    for detect in (wonders,service,song,feats,journeys,rewards):
        detect(f)
    rows=rank(f.candidates,weights)
    return rows,dict(total=perf_counter()-start,eligible=len(rows),
                     motifs=len({r['motif'] for r in rows}),counts=Counter(r['node'] for r in rows),
                     rejected={k+'/'+reason:v for (k,reason),v in f.rejected.items()})


def journeys(f):
    j=f.index
    for win in j.kind['epic_win']:
        vow=j.before(win,'vow')
        cause=j.before(win,'origin')
        if not cause or cause.kind not in ('gate_open','cursed_land'):
            continue
        a,k=win.a,win.delta['feat']
        d=draft(f,'return_effect',win,a,'rescue',k,.7)
        if k=='evacuate':
            hold=j.child(vow,'hold_pass')
            people=j.before(hold,'rescue')
            if not people or not hold or hold.id>win.id or not win.delta['count']:
                continue
            d.add(people,f'{who(a)} {d.v(a,"отправил")} беженцев через перевал')
            d.add(hold,f'Пока беженцы шли через горы, {who(a)} {d.v(a,"держал")} перевал')
            count=win.delta['count']
            if len(people.affected)==count:
                d.add(win,'Все беженцы добрались до безопасного места')
            else:
                d.add(win,f'До безопасного места добрались {count} из {len(people.affected)} беженцев')
        elif k=='convoy':
            end=j.child(vow,'procession')
            if not end:
                continue
            d.add(end,f'{who(a)} {d.v(a,"передал")} святыню «{end.delta["artifact"]}» на хранение {who(end.b,"d")}')
            d.add(win,'Теперь святыня защищала весь край')
        elif k=='cleanse' and win.delta['count']:
            proof=j.before(win,'result')
            free=j.child(proof,'cleanse',edge='cause')
            if not free:
                continue
            d.proof.append(proof)
            d.add(free,f'{who(a)} {d.v(a,"снял")} проклятие с {who(free.a,"g")}')
            d.add(win,'Порча отступила и от соседних деревень')
        else:
            continue
        if cause.kind=='gate_open':
            d.add(cause,f'Вскрыв сокровищницу, {who(cause.a)} {d.v(cause.a,"открыл")} врата в мир мёртвых')
        else:
            d.add(cause,'На долину легло проклятие')
        d.add(vow,f'{who(a)} {d.v(a,"решил")} {FEATS[k]}')
        d.end(cause,win,.95,.7,.85,1,.7)

    for end in j.kind['pulled_out']:
        dig=j.before(end,'origin')
        buried=j.before(end,'rescue')
        magic=j.before(dig,'support')
        if not buried or not magic or magic.kind!='magic_rescue' or magic.c!=end.a or buried.a!=end.b:
            continue
        a,b=end.a,end.b
        d=draft(f,'return_effect',end,a,'ruins','rescue')
        vow=j.before(end,'vow')
        if not vow or vow.a!=a:
            continue
        d.add(vow,f'Узнав об обвале, {who(a)} {d.v(a,"решил")} вытащить {who(b,"a")} из руин')
        d.add(buried,f'В древних руинах {who(b,"a")} завалило камнями')
        d.add(magic,f'На помощь {who(a,"d")} {d.v(magic.a,"пришёл") if not female(j.w,magic.a) else "пришла"} {who(magic.a)} с чарами силы')
        d.add(dig,f'С помощью чар {who(a)} {d.v(a,"разобрал")} завал')
        d.add(end,f'{who(a)} {d.v(a,"вытащил")} {who(b,"a")} из-под камней жив{"ой" if female(j.w,b) else "ым"}')
        d.end(buried,end,.85,.55,.85,1,.85)

    for use in j.kind['law_furnace']:
        bottle=j.before(use,'cause')
        grain=j.before(bottle,'cause')
        work=j.before(use,'work')
        if not grain or not work or grain.why!='preserve' or work.refs.get(bottle.id)!='source':
            continue
        a,b=use.a,bottle.a
        job=use.delta['job']
        d=draft(f,'return_effect',use,a,'heat',job,.95)
        d.add(grain,f'Чтобы зерно не испортилось, {who(b)} {d.v(b,"остудил")} амбар чарами')
        d.add(bottle,f'Жар из амбара {who(b)} {d.v(b,"собрал")} в кувшин')
        d.proof.append(work)
        if job=='forge' and use.b:
            d.add(work,f'Чтобы выковать меч для {who(use.b,"g")}, {who(a)} {d.v(a,"взял")} кувшин с жаром')
            line='и жар из амбара раздул кузнечный горн'
        elif job=='guard' and use.b:
            d.add(work,f'На защиту {who(use.b,"g")} {who(a)} {d.v(a,"отправился")} с тем самым кувшином')
            line=f'и выпустил наружу весь жар, собранный в амбаре'
            if female(j.w,a):
                line=line.replace('выпустил','выпустила')
        else:
            continue
        d.add(use,f'{who(a)} {d.v(a,"откупорил")} кувшин{"," if job=="forge" else ""} {line}')
        d.end(grain,use,.75,.4,.95,1,.5)

    for vault in j.kind['vault_open']:
        gate=j.child(vault,'gate_open',edge='origin')
        descent=j.before(vault,'origin')
        if not gate or not descent or descent.kind!='descent':
            continue
        a=vault.a
        for work in j.children(vault,'magic_work',edge='source'):
            member=next((t for t in work.delta['team'] if t['source']==vault.id and t['owner']==a),None)
            if not member or not work.c or work.id<gate.id or work.why not in ('guard','dispel','mend'):
                continue
            d=draft(f,'contradiction',gate,a,'vault',work.why,1)
            title=vault.delta['artifact']
            d.add(descent,f'{who(a)} {d.v(a,"спустился")} в древние руины')
            d.add(vault,f'В глубине сокровищницы {who(a)} {d.v(a,"нашёл") if not female(j.w,a) else "нашла"} реликвию «{title}»')
            d.add(gate,'Вместе с сокровищницей открылись врата в царство мёртвых')
            need=j.before(work,'need')
            z=work.c
            if work.why=='guard':
                if not need or need.kind!='fiend' or need.refs.get(gate.id)!='origin':
                    continue
                d.add(need,'Из открытых врат вырвались бесы')
                line=f'защитить {who(z,"a")} от бесов'
            elif work.why=='dispel':
                source=j.before(need,'cause')
                if not source or source.refs.get(gate.id)!='origin':
                    continue
                d.proof.extend([source,need])
                d.add(need,f'Из-за открытых врат на {who(z,"a")} пало проклятие')
                line=f'снять порчу с {who(z,"g")}'
            else:
                continue
            d.add(work,f'Та самая реликвия «{title}» помогла {who(a,"d")} {line}')
            d.end(descent,work,1,.9,1,1,.8)


def rewards(f):
    j=f.index
    # "previous" is insufficient. Restoring a relic's spent power requires
    # the very same charge, still present when the blow lands.
    for end in j.kind['relic_will']:
        if end.why=='refuse' or end.delta['saved']!=end.a:
            continue
        src=j.before(end,'previous')
        win=j.before(end,'blow')
        fight=j.before(win,'contest')
        if (not src or src.kind not in ('relic_found_gear','relic_pass','relic_awake') or
            src.a!=end.a or src.delta['relic_id']!=end.delta['relic_id'] or
            src.delta['charge']!=1 or end.delta['charge'] or not fight or win.b!=end.a
            or end.a not in (fight.a,fight.b) or src.id>=fight.id):
            continue
        a=end.a
        d=draft(f,'return_effect',end,a,'relic','charge',1)
        title=src.delta['title']
        if src.kind=='relic_awake':
            mark=j.before(src,'cause')
            deed=j.before(mark,'cause')
            if not deed or mark.a!=a or deed.a!=a:
                continue
            if deed.kind=='release':
                d.rescue(deed)
            elif deed.kind=='kill' and j.w.p[deed.b].beast:
                d.death(deed)
            else:
                continue
            d.proof.append(mark)
            d.add(src,f'После этого подвига реликвия «{title}» обрела собственную волю')
        else:
            action='подобрал' if src.kind=='relic_found_gear' else 'унаследовал'
            d.add(src,f'{who(a)} {d.v(a,action)} реликвию «{title}» после смерти {who(src.b,"g")}')
        if not d.attack(fight) or not d.result(win,end):
            continue
        d.add(end,f'Реликвия «{title}» отвела смертельный удар от {who(a,"g")} и умолкла')
        d.verified=((src.id,end.id,'previous'),)
        d.end(src,end,.9,.8,1,1,.8)

    for heal in j.kind['organ_heal']:
        aid=j.before(heal,'rescue')
        wound=j.before(heal,'affliction')
        origin=j.before(heal,'origin')
        if not aid or not wound or not origin:
            continue
        a=heal.a
        d=draft(f,'return_effect',heal,a,'remedy',heal.why,.25 if heal.why=='brew' else .9)
        if aid.kind=='organ_brew' and origin.kind=='organ_sale' and wound.why=='bite' and wound.b==a:
            d.add(wound,f'{who(wound.a)} {d.v(wound.a,"укусил")} {who(a,"a")}')
            d.add(origin,f'{who(a)} {d.v(a,"купил")} у {who(origin.a,"g")} {GIFTS[aid.delta["species"]].name}')
            d.add(aid,f'Из неё {who(a)} {d.v(a,"сварил")} лечебное зелье')
            d.add(heal,f'Зелье исцелило {who(a,"a")}')
        elif aid.kind=='organ_graft' and wound.kind=='wound' and aid.delta['species']=='troll':
            sign=j.child(aid,'form_sign',edge='trigger')
            changed=j.child(sign,'form_change',edge='change')
            loss=j.child(aid,'organ_price',edge='sacrifice')
            if not changed or not loss or changed.id>wound.id:
                continue
            d.add(aid,f'{who(aid.b)} {d.v(aid.b,"пересадил")} {who(a,"d")} костный мозг тролля')
            d.add(loss,f'За способность исцеляться {who(a)} {d.v(a,"отдал")} часть своих знаний о ремесле')
            d.add(changed,f'Вскоре {who(a)} {d.v(a,"стал")} троллем')
            d.add(wound,f'В бою {who(wound.b)} {d.v(wound.b,"ранил")} {who(a,"a")}')
            d.add(heal,'Рана затянулась сама собой. Дар тролля сработал')
        else:
            continue
        d.end(aid,heal,.8,.85,1,1,.7)

    # Inspiration is recorded by the simulation. No inference from two
    # characters having pursued similar feats.
    for inspiration in j.kind['legend_inspire']:
        song=j.before(inspiration,'origin')
        deed=j.before(song,'origin')
        call=j.child(inspiration,'epic_call',edge='cause')
        vow=j.child(call,'vow',edge='cause')
        result=j.child(vow,'epic_win','epic_fail',edge='vow')
        if not result or not deed or deed.kind not in ('epic_win','epic_fail') or deed.a!=inspiration.b:
            continue
        a,b=inspiration.a,inspiration.b
        goal=result.delta['feat']
        if a!=result.a or a==b or goal!=deed.delta['feat'] or result.kind==deed.kind:
            continue
        d=draft(f,'contradiction',inspiration,a,'legend','example',1)
        d.proof.append(call)
        action=DEEDS[goal]
        d.add(deed,f'{who(b,"d")} {"удалось" if deed.kind=="epic_win" else "не удалось"} {action}')
        d.add(song,f'О судьбе {who(b,"g")} сложили песню')
        d.add(inspiration,f'Услышав песню, {who(a)} {d.v(a,"захотел")} пойти по стопам {who(b,"g")}')
        d.add(vow,f'{who(a)} {d.v(a,"поклялся")} {action}')
        if result.kind=='epic_fail':
            scar=j.before(result,'result')
            if not scar or scar.kind!='maim':
                continue
            loss={'hand':'руку','magic':'дар колдовать','sight':'зрение'}[scar.delta['loss']]
            d.add(scar,f'На испытании {who(a)} {d.v(a,"потерял")} {loss}')
            d.add(result,f'Повторить подвиг {who(b,"g")} так и не удалось')
        else:
            d.add(result,f'То, что не удалось {who(b,"d")}, оказалось по силам {who(a,"d")}')
        d.end(deed,result,.85,.95,1,1,.8)

