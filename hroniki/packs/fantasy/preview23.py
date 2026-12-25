"""Temporary journal projection for the 23.2 reading. Independent of the regular search."""
import json
from collections import Counter
from .russian import Reader,form
from .fantasy import PLACES
from .forms import SHAPES
from .guild_reader import coins
from engine.runtime import YEAR

def preview(w):
    names=Reader(w).names
    all_events=w.log[1:]
    # Save facts needed for rerendering without rerunning a century.
    keep=set('ambition war annex dark_lord form_change power_end dark_end restless dead_rise form_mercy '
             'form_take form_still form_burn form_life form_challenge exaction dark_service refuse_dues '
             'designate seek_life infiltration infiltrate raise_host blood_demand form_sign field_battle '
             'occupation crown liberation war_end armistice league invasion surrender sortie kin_at_arms '
             'homecoming commission emerge kill capture natural prize free crumble vendetta'.split())
    related={w.p[i].death for i in w.powers}
    for e in all_events:
        if e.kind in ('sortie','ambition'):
            for i in e.delta.get('party',[]):
                related.add(w.p[i].enemies.get(e.b,0))
        if e.kind=='kill' and e.b in w.powers:
            related.update(e.refs)
        if e.kind=='invasion':
            related.update(e.refs)
    for n in list(related):
        if n and w.log[n].kind=='win':
            related.update(j for j in w.log[n].refs if w.log[j].kind=='attack')
    for n in list(related):
        if n and w.log[n].kind=='attack' and w.log[n].c in w.p:
            related.add(w.p[w.log[n].c].death)
    events=[e for e in all_events if e.kind in keep or e.delta.get('free') or e.id in related or e.kind=='peril' and e.why=='tribute' or
            e.kind=='muster' or e.kind=='migration' and e.why=='flight' or
            e.kind=='army_pay' and e.why=='shortage' or e.kind=='demobilize' and e.why=='league']
    ids={i for e in events for i in (e.a,e.b,e.c,*e.affected) if i in w.p}
    return dict(people={str(i):[names[i],w.p[i].female,w.d.JOBS[w.p[i].job][w.p[i].female],
                             w.p[i].beast,w.p[i].death,list(w.p[i].parents)] for i in sorted(ids)},
                facts=[dict(n=e.id,y=e.day//YEAR+1,k=e.kind,a=e.a,b=e.b,c=e.c,loc=e.loc,
                       why=e.why,r=list(e.refs),d=e.delta,more=e.affected) for e in events])

from types import SimpleNamespace
from .russian import years
from hashlib import sha256
import re,html

def number(n):
    # Counts on the battlefield are rounded to a useful order of magnitude.
    unit='ноль один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать тринадцать четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать'.split()
    tens='- - двадцать тридцать сорок пятьдесят шестьдесят семьдесят восемьдесят девяносто'.split()
    hundreds='- сто двести триста четыреста пятьсот шестьсот семьсот восемьсот девятьсот'.split()
    if n<20:
        return unit[n]
    if n<100:
        return tens[n//10]+(' '+unit[n%10] if n%10 else '')
    if n<1000:
        return hundreds[min(9,round(n/100))]
    k=round(n/1000)
    if k==1:
        return 'тысяча'
    if k==2:
        return 'две тысячи'
    return number(k)+(' тысячи' if k<=4 else ' тысяч')

def duration(count):
    if count==1:
        return 'Год спустя'
    if count==2:
        return 'Два года спустя'
    return 'Через '+number(count)+(' года' if count%10 in (2,3,4) and not 11<=count%100<=14 else ' лет')

def sample(row,seen):
    raw=row['reading']
    people={int(i):p for i,p in raw['people'].items()}
    events=[SimpleNamespace(**e) for e in raw['facts']]
    index={e.n:e for e in events}
    # One completed conflict from each world. Prefer unfamiliar narrators and people who recur.
    candidates=[]
    for x in events:
        if x.k!='ambition':
            continue
        h=x.a
        wave=next((c for c in row['waves'] if c['hero']==h and c['finish']),None)
        last=people[h][4]
        if not wave and not last:
            continue
        kinds=Counter(e.k for e in events if e.a==h or e.b==h)
        force=wave['kind'] if wave else x.d['force']
        score=50*bool(wave)+min(15,len(kinds))+10*bool(kinds['free'])+8*bool(kinds['prize'])+8*bool(kinds['form_mercy'])
        score+=6*bool(kinds['blood_demand'])+4*bool(kinds['capture'])-seen[force]*12
        candidates.append((score,x,wave,force))
    _,opening,wave,kind=max(candidates,key=lambda q:q[0])
    seen[kind]+=1
    h=opening.a
    who=people[h]
    def name(i,case='n'):
        return f'@{i}{case}@'
    def v(i,stem):
        if people[i][1]:
            return {'умер':'умерла','сел':'села','погиб':'погибла','вышел':'вышла'}.get(stem,stem+'а')
        return stem
    def job(i):
        return people[i][2]
    def child(i):
        return 'дочь' if people[i][1] else 'сын'
    def status(i):
        return 'правительница' if people[i][1] else 'правитель'
    def get(k,a=0,b=0,start=0,end=10**9):
        return [e for e in events if e.k==k and (not a or e.a==a) and (not b or e.b==b) and start<=e.n<=end]
    def one(k,*args,**kw):
        group=get(k,*args,**kw)
        return group[0] if group else None
    def last(k,*args,**kw):
        group=get(k,*args,**kw)
        return group[-1] if group else None
    def acc(e):
        s=PLACES[e.loc]
        return '«'+{'Волчьи ворота':'Волчьи ворота','Белая башня':'Белую башню','Тёплая долина':'Тёплую долину'}.get(s,s[:-1]+'у' if s.endswith('а') else s)+'»'
    def place(e):
        return '«'+PLACES[e.loc]+'»'
    cards=[]
    def add(e,s,weight=5,links=()):
        if e:
            cards.append((e,s+'.',weight,[i.n for i in links if i and i.n!=e.n]))
    H=name(h)
    first=index[opening.r[0]]
    end=index.get(who[4])
    inv=index[wave['event']] if wave else None
    result=index[wave['conclusion']] if wave else None
    battles=[index[i] for i in wave['battles']] if wave else []
    raids=get('sortie',b=h,start=inv.n,end=result.n) if wave else []
    family=[e for e in get('designate',h) if e.why=='child']
    heir=next((e for e in family if one('crown',e.b,h,start=e.n)),None)
    opponents=Counter(i for e in raids for i in e.d['party'])
    defector=next((e.c for e in reversed(raids) if e.c and e.d['success']),0)
    recurring=next((i for i in opponents if heir and i==heir.b),0)
    if not recurring and end and end.a in opponents:
        recurring=end.a
    old=last('crown',h,end=opening.n)
    if first.k=='peril':
        add(first,f'Дракон {H} {v(h,"взял")} дань с поселения {place(first)}. Самый богатый житель отдал {coins(first.d["amount"])}',20)
    elif first.k=='dark_lord':
        rise=one('dead_rise',h,start=first.n)
        if rise:
            add(rise,f'{job(h).capitalize()} {H} {v(h,"поднял")} из могилы первого воина. При жизни это {"была" if people[rise.b][1] else "был"} {job(rise.b)} {name(rise.b)}',18,[first])
    elif first.k=='form_change':
        add(first,f'{job(h).capitalize()} {H} {v(h,"стал")} {SHAPES[first.why].title}',18)
    else:
        if old:
            label='унаследовал' if old.why=='inheritance' else 'занял'
            add(old,f'{job(h).capitalize()} {H} {v(h,label)} престол в городе {place(old)}',16)
        annex=one('annex',h,end=inv.n if inv else 10**9)
        if annex:
            lost=last('annex',b=h,end=inv.n) if inv else None
            if lost and one('occupation',h,start=inv.n) and lost.loc==one('occupation',h,start=inv.n).loc:
                add(lost,f'Соседи отняли у {name(h,"g")} {acc(lost)}',14)
            else:
                group=get('annex',h,end=inv.n if inv else 10**9)
                add(annex,f'{H} {v(h,"отнял")} у соседей {acc(annex)}',11)
                if len(group)>1:
                    add(group[-1],f'{H} {v(h,"взял")} ещё и {acc(group[-1])}',8)
        elif not old:
            add(opening,f'{job(h).capitalize()} {H} {v(h,"повёл" if not who[1] else "повел")} войну за землю',17)
    change=one('form_change',h,start=opening.n)
    if change and change.why=='lich':
        add(change,f'У {name(h,"g")} остановилось сердце. Теперь за {("неё" if who[1] else "него")} могли умирать мертвецы из первого отряда',15)
        lives=get('form_life',h)
        if lives:
            saved=lives[0]
            before=one('dead_rise',h,saved.b)
            reason={'age':'Старость','plague':'Чума'}.get(saved.d['cause'],'Смерть')
            add(saved,f'{reason} пришла за {name(h,"i")}. Вместо {("неё" if who[1] else "него")} второй раз {v(saved.b,"умер")} {name(saved.b)}',13,[before])
            later=[q for q in lives[1:] if q.d.get('cause')=='age']
            if len(later)>1 and result and result.why=='rule' and later[0].n>result.n:
                count=number(len(later))
                add(later[-1],f'Ещё {count} '+('раза' if len(later)<=4 else 'раз')+f' старость отступала. Всякий раз вместо {name(h,"g")} погибал один из первых мертвецов',12,later[:-1])
    if heir and (not wave or result.why=='rule' or recurring):
        i=heir.b
        add(heir,f'{H} {v(h,"назвал")} своим преемником '+('дочь ' if people[i][1] else 'сына ')+name(i,'a'),15)
    if first.k=='peril':
        captures=[e for e in get('capture',h) if e.why=='tribute']
        captures=[e for e in captures if one('free',e.b,h,start=e.n) or one('kill',h,e.b,start=e.n)] or captures[:1]
        for j,e in enumerate(captures):
            dies=one('kill',h,e.b,start=e.n)
            release=one('free',e.b,h,start=e.n)
            if j and not dies and not release:
                continue
            victim=job(e.b)
            line=(f'{H} потребовал отдать ему человека' if not j else
                  f'Новой данью стал{"а" if people[e.b][1] else ""} {victim}')
            if not j:
                line+=f'. В плен попал{"а" if people[e.b][1] else ""} {victim}'
            if j and captures[j-1].loc!=e.loc:
                line=f'В другом месте, у поселения {place(e)}, {H} снова потребовал живую дань. В плен попал{"а" if people[e.b][1] else ""} {victim}'
            elif j:
                line=f'На этот раз {H} забрал в плен '+form(victim,'a')
            add(e,line,10 if not j or dies else 7,[last('blood_demand',h,e.b,end=e.n)])
            if dies and dies.why=='escape':
                add(dies,f'При попытке бежать {victim} {v(e.b,"погиб")} от лап дракона',14)
            if release and release.why!='vacant':
                line=f'{victim.capitalize()} {v(e.b,"получил")} свободу'
                if release.why=='tribute':
                    line=f'Поселение {place(release)} освободили от дани. {victim.capitalize()} {v(e.b,"вышел")} на волю'
                add(release,line,11)
        hire=one('dark_service',b=h)
        if hire and end and hire.a==end.a:
            add(hire,f'За {coins(hire.d["fee"])} {job(hire.a)} {name(hire.a)} {v(hire.a,"поступил")} к дракону на службу',14)
        if end and end.k=='kill':
            killer=end.a
            fight=next((index[i] for i in end.r if i in index and index[i].k=='win'),None)
            line=f'{job(killer).capitalize()} {name(killer)} {v(killer,"убил")} {name(h,"a")}'
            if fight and fight.d['attacker']==h and end.why=='ambush':
                line=f'{H} напал из засады. {job(killer).capitalize()} {name(killer)} '+('вопреки всему ' if fight.d['probability']>.60 else '')+v(killer,'убил')+' дракона'
            add(end,line,18,[fight])
            for z in get('free',b=h,start=end.n):
                if end.n in z.r:
                    add(z,f'{job(z.a).capitalize()} {v(z.a,"вышел" if not people[z.a][1] else "вышл")} на волю',16)
            prize=one('prize',killer,h,start=end.n)
            if prize:
                add(prize,f'За голову дракона {name(killer,"d")} заплатили {coins(prize.d["reward"])}. У самого {name(h,"g")} осталось всего {coins(prize.d["gold"])}',16)
    if inv:
        appointed=result.c if result.c and result.c!=h else 0
        if appointed:
            contract=one('dark_service',appointed,h)
            if contract:
                add(contract,f'{job(appointed).capitalize()} {name(appointed)} {v(appointed,"поступил")} на службу к {name(h,"d")} за {coins(contract.d["fee"])}',13)
        for appointment in get('designate',h):
            if appointment.b in (defector,appointed) and appointment.b and appointment.n<result.n:
                add(appointment,f'{H} {v(h,"выбрал")} '+name(appointment.b,'a')+' '+('своей наследницей' if people[appointment.b][1] else 'своим наследником'),18)
        if defector and not recurring:
            hire=one('dark_service',defector,h)
            if hire:
                start='В поисках защиты '+job(defector) if hire.why=='shelter' else job(defector).capitalize()
                add(hire,f'{start} {name(defector)} {v(defector,"поступил")} на службу к {name(h,"d")}',16)
        levies=get('exaction',h,end=inv.n)
        hired=last('muster',h,end=inv.n)
        if levies and hired and hired.why=='contract':
            add(hired,f'На поборах {H} {v(h,"скопил")} {coins(levies[-1].d["hoard"])}. На наём войска ушло {coins(hired.d["fee"])}',10,[levies[-1]])
        if inv.d['dead']:
            prefix=f'Войско {name(h,"g")} двинулось на город {place(inv)}. В нём было {number(inv.d["total"])} мертвецов'
            if battles:
                extra=get('raise_host',h,start=inv.n,end=battles[0].n)
                if extra and sum(q.d['raised'] for q in extra)>500:
                    add(extra[-1],f'Перед боем {H} {v(h,"поднял")} с кладбища ещё {number(sum(q.d["raised"] for q in extra))} мертвецов',12,extra[:-1])
        else:
            prefix=number(inv.d['total']).capitalize()+' наёмников '+('двинулась' if number(inv.d['total'])=='тысяча' else 'двинулись')+f' под знамёнами {name(h,"g")} на город {place(inv)}'
        add(inv,prefix,18)
        for e in raids:
            i=recurring
            if i and i in e.d['party']:
                mission={'cut_food':'перерезать подвоз припасов','betray':'склонить к измене слугу',
                         'break_spell':'ослабить чары','rally':'сплотить защитников'}[e.why]
                motives=e.d['motives']
                reason=motives[e.d['party'].index(i)]
                prev=any(i in z.d['party'] for z in raids if z.n<e.n)
                first_name=(job(i).capitalize()+' ' if not prev and not (heir and i==heir.b) else '')+name(i)
                side=('отца' if not who[1] else 'матери') if heir and i==heir.b else name(h,'g')
                line=f'{first_name} '+('снова ' if prev else '')+v(i,'вышел' if not people[i][1] else 'вышл')+f' в вылазку против {side}'
                if reason=='revenge' and not prev:
                    line+=f', чтобы отомстить'
                crumble=next((z for z in get('crumble',h) if e.n in z.r),None)
                captured=next((z for z in get('capture',h) if e.n in z.r),None)
                if crumble:
                    line+=f'. Отряд ослабил заклятие. Рассыпалось ещё {number(crumble.d["dust"])} мертвецов' if prev else f'. Заклятие дрогнуло, и {number(crumble.d["dust"])} мертвецов рассыпались в прах'
                elif not e.d['success']:
                    line+=f'. Отряду не удалось {mission}'
                    if captured:
                        line+=f'. В плен к {name(h,"d")} попал{"а" if people[captured.b][1] else ""} {job(captured.b)}'
                else:
                    line+=f'. Отряду удалось {mission}'
                add(e,line,16,[captured,crumble])
            elif e.c and e.c==defector and not recurring:
                line=(f'{name(e.c)} {v(e.c,"предал")} {name(h,"a")}. Верность войска пошатнулась'
                      if e.d['success'] else f'Защитникам не удалось склонить {name(e.c,"a")} к измене')
                add(e,line,15)

        for e in battles:
            if e.k!='field_battle':
                continue
            i,j=e.d['counts']
            league=last('league',b=h,start=inv.n,end=e.n)
            in_league=league and league.y==e.y
            gain=one('occupation',h,start=e.n,end=e.n+100)
            taken=gain and gain.loc==e.loc and e.n in gain.r
            word=dict(rout='без труда',clear='уверенно',narrow='с трудом',upset='вопреки всем ожиданиям')[e.why]
            if e.a==h:
                lost=last('annex',b=h,end=inv.n)
                reclaim=lost and lost.loc==e.loc
                line=f'{H} {word} ' + (v(h,'вернул' if reclaim else 'взял') if taken else v(h,'выиграл')+' бой за')+f' {acc(e)}'
            else:
                line=f'Защитники {word} отбили нападение на поселение {place(e)}'
            refs=[gain] if taken else []
            if in_league:
                start='Даже недавние враги объединились' if league.why=='truce' else 'Соседние правители собрали общее войско'
                line=f'{start}. Против {name(h,"g")} вышло {number(j)} бойцов. '+line
                refs.append(league)
            if e.why=='upset' and e.a==h:
                line+=f'. В тот день у защитников погибло {number(e.d["losses"][1])} человек'
            if e.loc!=inv.loc or not taken or in_league:
                add(e,line,17 if e.why=='upset' else 13 if in_league or taken else 7,refs)
            elif e.d['party']:
                party=last('sortie',b=h,end=e.n)
                if party and party.d['success'] and party.why=='rally':
                    add(party,f'{job(party.a).capitalize()} {v(party.a,"сплотил")} защитников города. Их было {number(j)}, а у {name(h,"g")} ещё {number(i)} бойцов',12,[e])
        if result.why=='rule':
            seat=last('crown',b=result.b,start=inv.n,end=result.n)
            line=f'{H} {v(h,"взял")} город {place(inv)}'
            if result.c==h:
                line=(H+' ' if battles and any(z[0]==battles[-1] for z in cards) else line+' и ')+v(h,'занял')+' престол'
            elif result.c:
                line+=f'. На престол {v(h,"посадил")} {name(result.c,"a")}'
            add(result,line,22,[seat,battles[-1] if battles else None])
            if end:
                heirs=get('crown',b=h,start=end.n,end=end.n+60)
                freed=get('liberation',h,start=end.n)
                ash=one('crumble',h,start=end.n)
                servants=one('dark_end',h,start=end.n)
                line=(f'{H} {v(h,"умер")} от старости' if end.why=='age' else
                       f'{name(end.a)} {v(end.a,"убил")} {name(h,"a")}' if end.k=='kill' else f'{H} {v(h,"умер")}')
                if ash:
                    line+=f'. В тот же день всё войско обратилось в прах. В нём оставалось {number(ash.d["dust"])} мертвецов'
                if freed and not ash:
                    line+=f'. Захваченные земли вышли из подчинения'
                fight=next((index[i] for i in end.r if i in index and index[i].k=='win'),None)
                attacker=death=None
                if fight and end.why=='avenge':
                    attacker=next((index[j] for j in fight.r if j in index and index[j].k=='attack'),None)
                    victim=attacker.c if attacker else 0
                    death=index.get(people[victim][4]) if victim in people else None
                if appointed and end.why=='age':
                    line=f'Со смертью {name(h,"g")} захваченные земли вышли из подчинения' if freed else line
                if fight and end.why=='avenge' and death and death.a==h:
                    sib=bool(set(people[victim][5]) & set(people[end.a][5]))
                    relative=('сестру' if people[victim][1] else 'брата') if sib else name(victim,'a')
                    cap=last('capture',victim,h,end=death.n)
                    if cap:
                        free=next((z for z in events if cap.n in z.r and z.d.get('free')==h),None)
                        if free:
                            line=f'{job(victim).capitalize()} {name(victim)} {v(victim,"взял")} {name(h,"a")} в плен'
                            if free.why=='save':
                                line+=f'. Из плена {name(h,"a")} {v(free.a,"вызволил")} {job(free.a)}'
                            else:
                                line+=f'. Но {H} {v(h,"вышел")} на волю'
                            add(cap,line,15,[free])
                    tie=('сестру' if people[victim][1] else 'брата')+' '+name(end.a,'g') if sib else ''
                    detail=', '+tie if tie else ''
                    add(death,('Во время набега ' if death.why=='raid' else '')+f'{H} {v(h,"убил")} {name(victim,"a")}'+detail,19)
                    line=f'{job(end.a).capitalize()} {name(end.a)} {v(end.a,"напал")} на {name(h,"a")}, чтобы отомстить за {relative}. '+('Вопреки всему ' if (1-fight.d['probability'] if fight.d.get('attacker')!=end.a else fight.d['probability'])<.4 else '')+f'{name(end.a)} {v(end.a,"победил")} и {v(end.a,"убил")} {name(h,"a")}'
                add(end,line,23,[ash,servants,*freed,fight,attacker])
                if heirs:
                    i=heirs[-1].a
                    label=child(i)+' ' if h in people[i][5] else ''
                    if len(heirs)>1 or not appointed:
                        how='Сразу два престола' if len(heirs)==2 else 'Престол в городе '+place(heirs[-1])
                        add(heirs[-1],f'{how} {v(i,"унаследовал")} {label}{name(i)}',23,heirs[:-1])
        elif end and end.k=='kill' and inv.n<end.n<=result.n:
            killer=end.a
            line=f'{name(killer)} {v(killer,"убил")} {name(h,"a")}'
            if end.why=='betrayal':
                line=f'{H} {v(h,"погиб")} от руки собственного слуги'
            add(end,line,20)
            released=[e for e in get('free',b=h,start=end.n) if end.n in e.r]
            if released:
                what='На свободу вышли '+ ' и '.join(job(e.a) for e in released) if len(released)>1 else 'На волю '+v(released[0].a,'вышл' if people[released[0].a][1] else 'вышел')+' '+job(released[0].a)
                add(released[-1],what,18,released[:-1])
        else:
            text={'routed':'Войско потерпело поражение','deal':'Война кончилась выкупом',
                'mutiny':'В войске начался мятеж','split':'Край остался расколот',
                'captured':H+' '+v(h,'попал')+' в плен','age':H+' '+v(h,'умер')+' от старости'}
            line=text.get(result.why,'Поход окончился')
            if result.d['freed']:
                line+='. Захваченные земли освободились'
                dust=one('crumble',h,start=end.n) if end else None
                if dust and dust.why=='master':
                    line=f'{H} {v(h,"умер")} от старости, так и не взяв город {place(inv)}. В тот же день рассыпались в прах {number(dust.d["dust"])} мертвецов'
            elif not result.d['held']:
                line+=f'. Города {place(inv)} {H} так и не {v(h,"взял")}'
            else:
                line+='. За завоевателем остались '+', '.join('«'+PLACES[i]+'»' for i in result.d['held'])
            proof=get('liberation',h,start=inv.n,end=result.n)
            if result.d['dead']:
                proof.extend([end,one('crumble',h,start=end.n)])
            add(result,line,24,proof)
            estate=last('power_end',h,start=result.n)
            if estate and estate.c and estate.c==defector and estate.d['hoard']:
                add(estate,f'Наследство всё-таки досталось предателю. {name(defector)} {v(defector,"получил")} {coins(estate.d["hoard"])}',25)
    if not inv and first.k!='peril':
        for k in ('form_mercy','capture','kill','form_take','dark_service','designate','form_still','annex','exaction'):
            e=one(k,h if k!='dark_service' else 0,h if k=='dark_service' else 0,start=first.n)
            if not e or any(z.n==e.n for z,*_ in cards):
                continue
            if k=='exaction':
                add(e,f'{H} {v(h,"взял")} с поселения {place(e)} дань в {coins(e.d["amount"])}')
            elif k=='dark_service':
                add(e,f'{job(e.a).capitalize()} {v(e.a,"поступил")} на службу к {name(h,"d")}')
            elif k=='form_mercy':
                add(e,f'{H} {v(h,"узнал")} близкого человека и никого не {v(h,"тронул")}',13)
            elif k=='form_take':
                add(e,f'{H} {v(h,"отнял")} у путника {coins(e.d["stolen"])}')
            elif k=='form_still':
                add(e,f'{H} {v(h,"опутал")} жертву паутиной' if e.why=='spider' else f'{H} {v(h,"обратил")} жертву в камень')
            elif k=='capture' and not people[e.b][3]:
                add(e,f'В плен к {name(h,"d")} попал{"а" if people[e.b][1] else ""} {job(e.b)}')
            elif k=='annex':
                add(e,f'{H} {v(h,"захватил")} поселение {place(e)}')
        if end:
            add(end,(f'{name(end.a)} {v(end.a,"убил")} {name(h,"a")}' if end.k=='kill' else f'{H} {v(h,"умер")}'),30)
    chosen=sorted(sorted(cards,key=lambda t:-t[2])[:12],key=lambda t:t[0].n)
    out=[]
    cast=[h]
    for e,text,_,links in chosen:
        for i in map(int,re.findall(r'@(\d+)[ngadi]@',text)):
            if i not in cast:
                cast.append(i)
        if out and e.y-out[-1]['year']>=5 and e.k!='dark_service' and not text.startswith('Ещё'):
            delay=duration(e.y-out[-1]['year'])
            text=delay+' '+(text[0].lower() if not text.startswith('@') else text[0])+text[1:]
        out.append(dict(year=e.y,n=e.n,also=links,text=text))
    def label(i):
        return ('дракон' if who[3]=='hoard' else
             'некромантка' if who[1] and kind=='necromancer' else 'некромант' if kind=='necromancer'
             else status(i) if old else job(i)) if i==h else job(i)
    info={}
    for i in cast:
        kin={j:child(j) if i in people[j][5] else 'мать' if people[j][1] else 'отец'
             for j in cast if i in people[j][5] or j in people[i][5]}
        info[i]=dict(name=people[i][0],gen=form(people[i][0],'g'),trade=label(i),family=[kin]*len(out))
    key=sha256(str((row['seed'],out)).encode()).hexdigest()[:24]
    return dict(seed=row['seed'],key=key,position=1,hero=h,kind=kind,cast=cast,people=info,cards=out,
                events=[c['n'] for c in out])

def render(s,card,links=False):
    def insert(m):
        i=int(m.group(1))
        txt=form(s['people'][i]['name'],m.group(2))
        if links:
            return f'<a class="person c{s["cast"].index(i)}" data-person="{i}" href="#p{i}" aria-haspopup="dialog">{txt}</a>'
        return txt
    return re.sub(r'@(\d+)([ngadi])@',insert,html.escape(card['text']) if links else card['text'])

def reference(c):
    return 'Год '+str(c['year'])+' · № '+', '.join(map(str,[c['n'],*c['also']]))

def books(rows):
    seen=Counter()
    return [sample(row,seen) for row in rows]


def publish(out,base,other,new):
    from .audit23 import report
    from round23 import VERIFY
    def load(seeds,stage=23):
        return [json.loads((out/'worlds'/f'{stage}-{s}.json').read_bytes()) for s in seeds]
    rows=load(new)
    shelf=books(rows)
    text=[]
    articles=[]
    for s in shelf:
        text.append(f'Зерно {s["seed"]} · {s["people"][s["hero"]]["name"]}')
        parts=[]
        for i,c in enumerate(s['cards']):
            text.append(f'{i+1}. {render(s,c)}   [{reference(c)}]')
            flag=' class="opening"' if not i else ''
            parts.append(f'<li{flag} data-n="{i}" value="{i+1}"><span class="line">{render(s,c,True)}</span><time>{reference(c)}</time></li>')
        text.append('')
        articles.append('<article><ol>'+''.join(parts)+'</ol></article>')
    (out/'stories.txt').write_text('\n'.join(text),encoding='utf8')
    page=(out.parent/'checks22/index.html').read_text('utf8')
    page=page[:page.index('<article>')]+'\n'.join(articles)+page[page.rindex('</article>')+10:]
    tag='<script type="application/json" id="data">'
    a=page.index(tag)+len(tag)
    page=page[:a]+json.dumps(shelf,ensure_ascii=False)+page[page.index('</script>',a):]
    page=page.replace('chernila:22:pv:','chernila:23-2:pv:').replace('PV-22-','PV-23-2-').replace('round:22','round:23.2')
    page=page.replace('>Вычитка<','>Вычитка · 23.2<').replace('data.round!==22','data.round!==23.2').replace('для круга 22','для круга 23.2')
    (out/'index.html').write_text(page,encoding='utf8')
    evidence=[]
    for s,r in zip(shelf,rows):
        ids={i for c in s['cards'] for i in [c['n'],*c['also']]}
        facts=[e for e in r['reading']['facts'] if e['n'] in ids]
        assert len(ids)==len(facts)
        evidence.append(dict(seed=r['seed'],checksum=r['checksum'],facts=facts))
    (out/'evidence.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf8')
    report(out,load(base),load(base,22),load(other),load(VERIFY),rows,shelf)

