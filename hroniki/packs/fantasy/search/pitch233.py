"""Short journal rendering for a blind reading. No access to the draw or ratings."""
from engine.runtime import YEAR
from ..things.anatomy import GIFTS
from ..things.forms import SHAPES
from ..telling.guild_reader import coins
from ..telling.russian import form
from ..data.troubles_data import LOSSES
from .wonder233 import trace_facts

def cap(text):
    return text[:1].upper()+text[1:]

def pitch(w,s):
    L=w.log
    h=s['hero']
    p=w.p
    r,t,z=(L[s[k]] for k in ('root','turn','finish'))
    indexed={a['id']:L[a['id']] for a in trace_facts(w,s)}
    # A forward link may have more than one necessary premise. In particular,
    # recover the previous owner, the triggering deed and the losing rival.
    for e in list(indexed.values()):
        for n,role in e.refs.items():
            if role in ('identity','cause','dead','evidence','change','origin','proof','blow'):
                indexed[n]=L[n]
    for e in list(indexed.values()):
        if e.kind=='curse_pass':
            for n,tag in e.refs.items():
                if tag=='cause':
                    indexed[n]=L[n]
    events=sorted(indexed.values(),key=lambda e:e.id)
    used=set()
    issues=[]
    def cite(*es):
        used.update(e.id for e in es if e)
    def find(k,a=None,b=None,before=None,latest=False):
        return next((e for e in (reversed(events) if latest else events) if e.kind==k
                  and (a is None or e.a==a) and (b is None or e.b==b) and (not before or e.id<before)),None)
    def sex(i,m,f):
        return f if p[i].female else m
    def v(i,word):
        return word+sex(i,'','а')
    def n(i,c='n'):
        return form(p[i].name,c)
    def kin(j,i=h,c='n'):
        if j in p[i].parents:
            return sex(j,'отец','мать') if c=='n' else sex(j,'отца','мать') if c=='a' else sex(j,'отцу','матери') if c=='d' else sex(j,'отца','матери')
        if i in p[j].parents:
            return sex(j,'сын','дочь') if c=='n' else sex(j,'сына','дочь') if c=='a' else sex(j,'сыну','дочери') if c=='d' else sex(j,'сына','дочери')
        if set(p[i].parents)&set(p[j].parents):
            if c=='i':
                return sex(j,'братом','сестрой')
            return form(sex(j,'брат','сестра'),c)
        if any(e.delta.get('past',{}).get('person')==i and e.delta['past'].get('spouse')==j for e in events):
            return form(sex(j,'муж','жена'),c)
        return ''
    def role(j,c='n'):
        return kin(j,h,c) or n(j,c)
    def occupation(i,c='n'):
        return form(p[i].job,c)
    me=n(h)
    lead=occupation(h)+' '+me
    obj=sex(h,'его','её')
    pro=sex(h,'он','она')
    first=last=''
    cite(r)
    if r.kind in ('bind_body','dead_rise') and r.b==h:
        owner=sex(r.a,'некромант','некромантка')
        first=f'{owner} {v(r.a,"поднял")} из могилы {occupation(h,"a")} {n(h,"a")}'
        if r.kind=='dead_rise':
            first+=' и '+v(r.a,'забрал')+' в своё войско'
        else:
            first+=' и '+v(r.a,'заставил')+' служить'
        death=find('kill',b=h,before=r.id,latest=True)
        if death and any(e.a==death.a and e.kind=='bind_price' for e in events):
            cite(death)
            first=f'{lead} {v(h,"погиб")} от руки '+(kin(death.a,h,'g') or n(death.a,'g'))+f', а после смерти {v(h,"попал")} в войско '+sex(r.a,'некроманта','некромантки')
        if t.kind=='forced_service':
            cite(t)
            target=kin(t.b,h,'a') or sex(t.b,'давнего врага','давнюю недругу')
            task={'mend':'лечить ','forge':'ковать оружие для ','guard':'защищать ','feed':'кормить '}.get(t.delta['job'],'работать на ')
            if t.delta['job']=='forge' and kin(t.b):
                target=kin(t.b,h,'g')
            first=first.removesuffix('служить')+task+target
            plea=find('ask_rest',t.b,h,before=t.id)
            if plea:
                cite(plea)
                first+=', которая просила вернуть '+obj+' в могилу' if p[t.b].female else ', который просил вернуть '+obj+' в могилу'
    if r.kind=='law_strike':
        start=find('bind_body',b=r.b,before=r.id,latest=True)
        span=(r.day-start.day)//YEAR if start else 0
        cite(start)
        first=f'после смерти {lead} '+v(h,'работал')+' на '+n(r.a,'a')
        if span>1:
            first+=f' ещё {span} лет'
        first+=', а потом '+v(h,'потребовал')+' плату для родных'
    if r.kind=='law_bell':
        cite(find('law_clang',h))
        first=f'{lead} '+v(h,'приписал')+' себе чужой подвиг, и язык '+sex(h,'у него','у неё')+' превратился в колокол'
    if r.kind=='hex' and r.delta.get('trouble')=='moon':
        wolf=r.a
        attack=find('harm_choice',wolf,h)
        aid=find('remembered_aid',h,wolf,before=r.id,latest=True)
        hand=find('curse_pass',wolf,r.b,before=r.id,latest=True)
        blow=find('kill',wolf,r.b,before=r.id,latest=True)
        side=find('aid',h,wolf,before=r.id,latest=True)
        if aid:
            cite(aid)
            first=f'{lead} {v(h,"заплатил")} за снятие проклятия с '+role(wolf,'g')
        elif side and hand and blow and blow.id in hand.refs and side.c==r.b and kin(r.b):
            cite(side,hand,blow)
            first=f'{lead} {v(h,"помог")} {n(wolf,"d")} в бою против '+('собственной матери' if kin(r.b)=='мать' else 'собственного отца')
            first+=', и '+n(wolf)+', '+sex(r.b,'убив его','убив её')+', '+v(wolf,'унаследовал')+' проклятие'
        else:
            first=lead+' '+v(h,'стал')+' жертвой оборотня'
        if attack and attack.why=='beast':
            cite(attack)
            if aid and hand and blow and blow.id in hand.refs and attack.a!=attack.b:
                cite(hand,blow)
                first+=', но вскоре '+role(wolf)+' '+v(wolf,'убил')+' оборотня и '+v(wolf,'унаследовал')+' его проклятие'
            if z.kind=='wolf_answer':
                first+=f' и в полнолуние {v(wolf,"напал")} на '+(kin(h,wolf,'a') or n(h,'a'))
            else:
                last=f'В полнолуние {role(wolf)} {sex(wolf,"обернулся","обернулась")} волком и {v(wolf,"напал")} на {n(h,"a")}'
    graft=find('organ_graft',h,before=r.id+1,latest=True)
    change=find('form_change',h)
    if r.kind in ('organ_graft','form_change') and change:
        cite(change,graft)
        if graft:
            loss=find('maim',h,before=change.id,latest=True)
            first=f'{occupation(h,"d")} {n(h,"d")} пересадили '+GIFTS[graft.delta['species']].name
            if loss and graft.id in loss.refs:
                cite(loss)
                first+=', '+pro+' '+v(h,'потерял')+' '+LOSSES[loss.delta['loss']].price+' и '+v(h,'стал')+' '+SHAPES[change.why].title
            else:
                first+=', и '+pro+' '+v(h,'стал')+' '+SHAPES[change.why].title
        else:
            first=lead+' '+v(h,'стал')+' '+SHAPES[change.why].title
        trap=find('form_still',h)
        if trap:
            target=n(trap.b,'a')
            if graft and trap.b==graft.b:
                target=sex(trap.b,'того, кто делал пересадку','ту, кто делала пересадку')
            last=me+' '+(v(h,'опутал')+' паутиной '+target if trap.why=='spider' else v(h,'обратил')+' в камень '+target)
            cite(trap)
    if r.kind=='pact':
        due=find('pact_due',h)
        first=lead+' '+v(h,'заключил')+' сделку с дьяволом'
        if due:
            first+=' и '+v(h,'отдал')+' ему '+r.delta['price_name']
            cite(due)
        if t.kind=='redirect':
            cite(t)
            first+=', а без тени вместо службы '+sex(h,'взялся','взялась')+' за учёбу' if t.delta['former']=='serve' and t.why=='learn' and r.delta['price']=='shadow' else ' и '+v(h,'сменил')+' цель'
    if r.kind=='drink':
        love=find('spellbound',r.a)
        if love:
            cite(love)
            first=cap(role(r.a))+' '+occupation(h,'g')+' '+n(h,'g')+' '+v(r.a,'выпил')+' приворотное зелье и '+sex(r.a,'влюбился','влюбилась')+' в '+n(love.b,'a')
            wedding=find('marry',h,love.b)
            if wedding:
                cite(wedding)
                first+=', но '+n(love.b)+' '+v(love.b,'выбрал')+' '+n(h,'a')


    if z.kind=='leave_legion':
        price=find('bind_price',z.b,h)
        if price:
            cite(price,find('bind_struggle',h))
            payment={'relic':'уничтожил','bargain':'заплатил','sacrifice':'пожертвовал'}[price.why]
            item='реликвию'
            if price.why=='relic':
                item='волшебные '+price.delta['gear'] if price.delta['gear']=='латы' else 'реликвию'
            if price.why=='bargain':
                item=coins(price.delta['paid'])
            if price.why=='sacrifice':
                item='частью себя'
            who=role(z.b)
            if find('kill',z.b,h):
                who='та самая '+who if p[z.b].female else 'тот самый '+who
            last=f'{who} {v(z.b,payment)} {item}, и {me} {v(h,"разорвал")} чары и {v(h,"покинул")} войско мёртвых'
    elif z.kind=='unbound':
        ask=find('ask_rest',b=h,before=z.id,latest=True)
        if ask and z.why=='rest':
            cite(ask)
            work=next((e for e in events if e.kind in ('magic_forge','magic_work','magic_shift')
                      and e.b==h and e.c==ask.a and e.id<ask.id and e.why in ('forge','guard','mend')),None)
            who=role(ask.a)
            if work:
                cite(work)
                op={'forge':'ковал оружие','guard':'стоял на страже','mend':'лечил раны'}[work.why]
                op={'guard':'охранял','mend':'лечил'}.get(work.why,op)
                link='для '+sex(ask.a,'которого','которой') if work.why=='forge' else sex(ask.a,'которого','которую')
                who+=', '+link+' '+me+' '+v(h,op)+','
            last=f'{who} {v(ask.a,"выпросил")} для '+sex(h,'отца','матери')+' покой' if ask.a in p and h in p[ask.a].parents else who+' '+v(ask.a,'выпросил')+' для '+n(h,'g')+' покой'
        elif z.why=='owner':
            last='со смертью хозяина чары пали'
    elif z.kind=='law_wage':
        strike=find('law_strike',z.a,h,before=z.id,latest=True)
        cite(strike)
        last=f'{me} '+sex(h,'вернулся','вернулась')+' к работе, лишь когда '+n(z.a)+' '+v(z.a,'заплатил')+' '+role(z.c,'d')+' '+n(h,'g')+' '+coins(z.delta['amount'])
        if r.kind!='law_strike':
            last='спустя годы '+me+' '+sex(h,'отказался','отказалась')+' работать, пока хозяин не заплатит '+role(z.c,'d')+', и '+role(z.c)+' '+v(z.c,'получил')+' '+coins(z.delta['amount'])
    elif z.kind=='law_confess':
        last='вместо слов раздавался звон, пока '+me+' не '+sex(h,'признался','призналась')+', кому принадлежала слава'
    elif z.kind in ('kill','spare') and r.kind=='hex':
        revenge=find('wolf_answer',h,r.a)
        cite(revenge)
        if z.kind=='spare':
            last+=', но '+pro+' '+v(h,'одолел')+' '+sex(r.a,'оборотня','её')+' и '+v(h,'пощадил')
        elif z.b==h:
            last+=', а когда '+pro+' '+sex(h,'пришёл','пришла')+' мстить, '+v(z.a,'убил')+' '+obj
    elif z.kind=='wolf_answer':
        cite(t)
        last=me+' '+v(h,'решил')+' отомстить '+role(t.b,'d')
        if z.a!=h and z.why=='guard':
            last+=', а '+occupation(z.a)+' '+n(z.a)+' '+sex(z.a,'взялся','взялась')+' стеречь оборотня в следующее полнолуние'
    elif z.kind=='form_challenge':
        take=find('form_take',z.b,z.a,before=z.id,latest=True)
        if take:
            cite(take)
            last='когда '+me+' '+v(h,'отнял')+' у '+occupation(z.a,'g')+' '+coins(take.delta['stolen'])+', '+sex(z.a,'тот','та')+' '+v(z.a,'объявил')+' на '+sex(h,'него','неё')+' охоту'
            if t.kind=='form_mercy':
                cite(t)
                first+=', но даже в новом обличье '+v(h,'узнал')+' '+role(t.b,'a')+' и не '+v(h,'тронул')+' '+sex(t.b,'его','её')
    elif z.kind=='form_mercy':
        rel={'friend':sex(z.b,'друга','подругу'),'spouse':sex(z.b,'мужа','жену')}.get(z.delta['relation'],role(z.b,'a'))
        last+=', а встретив '+rel+', '+v(h,'узнал')+' '+sex(z.b,'его','её')+' и не '+v(h,'тронул')
    elif z.kind=='reject_aid':
        soul=find('soul_return',z.b,h)
        death=find('kill',b=h,before=z.id,latest=True)
        if soul and death:
            cite(soul,death,find('recoil',h,z.b))
            cause='после гибели '+n(h,'g')
            if trap and trap.b==death.a:
                cause=sex(death.a,'тот','та')+' '+v(death.a,'убил')+' '+n(h,'a')+', а затем'
                first+=', а позже '+v(h,'обратил')+' в камень '+occupation(death.a,'a') if trap.why=='basilisk' else ''
            last=cause+' '+role(z.b)+' '+n(h,'g')+' '+v(z.b,'вернул')+' '+obj+' дух из царства мёртвых, но '+sex(z.b,'испугался','испугалась')+' и '+sex(z.b,'отказался','отказалась')+' от '+sex(h,'его','её')+' защиты'
    elif z.kind=='jilted':
        love=find('spellbound',z.a,z.c)
        if love:
            cite(love,find('marry',z.b,z.c))
            last='годы спустя приворот заставил '+n(z.a,'a')+' полюбить '+n(z.c,'a')+', но '+sex(z.c,'тот','та')+' '+sex(z.c,'обвенчался','обвенчалась')+' с '+n(z.b,'i')
    elif z.kind=='bind_freed':
        conflict=find('old_enemy',h,z.c)
        rise=find('dead_rise',b=h,before=z.id,latest=True)
        if rise and conflict:
            cite(rise,conflict,find('bind_struggle',h))
            last='после смерти '+me+' '+v(h,'попал')+' в войско мёртвых, при встрече с '+(kin(z.c,h,'i') or n(z.c,'i'))+' '+sex(h,'воспротивился','воспротивилась')+' чарам и '+sex(h,'освободился','освободилась')+' лишь со смертью хозяина'
    if not first or not last:
        raise ValueError(('нет фразы для факта',r.kind,t.kind,z.kind))
    cite(z)
    # A second independent spell or an omitted personal turning point
    # is a warning, never a reason to replace a candidate after the draw.
    for e in events:
        if e.id<=r.id or e.id>z.id:
            continue
        if e.kind in ('drink','soul_return','dead_rise','bind_body','organ_graft') and (e.a==h or e.b==h):
            issues.append('ещё одно чудо в развязке, №'+str(e.id))
    if z.kind=='wolf_answer' and all(e.kind!='attack' or e.id<=t.id for e in events):
        issues.append('финал фиксирует только намерение, исход не доказан')
    if t.id not in used:
        issues.append('в пересказ не вошёл отдельный поворот, №'+str(t.id))
    text=cap(first)+'. '+cap(last)+'.'
    if len(text.split())>53:
        issues.append('перегружено, больше 53 слов')
    return text,sorted(used),issues

