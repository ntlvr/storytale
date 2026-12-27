"""Значения полей журнала для второго круга. Мир не запускает поиск.

Используем словарь отдельных операций и исторические срезы первого круга.
Баллы, его выдача и таблица частот здесь не читаются.
"""
from dataclasses import replace
from modules.endings import Fact
from modules.chains import Aim
from ..endings.reader import Context
from ..endings.events import WANTS
from ...things.properties import P


# Допустимые основания именно для ответа. Например, у схода есть также
# ссылка на владение предметом. Владение не показывает, от чего люди
# страдали. Ждём grievance, а у требования к пленителю — cell.
RESPONSES = dict(ask_desire='vow', assembly='grievance', crown_answer='plea', yield42='verdict',
                 ask_raise='dead', bind_body='need', deny_raise='plea',
                 ask_rest='evidence', rest_granted='evidence', keep_bound='evidence love',
                 village_plea='petition', burden_choice='burden effect', grief='loss notice',
                 grief_turn='loss notice', bounty='peril', threat_reply='demand',
                 recognition_choice='contact forgot', judgement='motive', rescue_choice='cell',
                 beast_care='memory need', grain_choice='gift care', soul_choice='loss',
                 graft_choice='wound', attack='motive', pact='terms', threat_carried='refusal',
                 retaliation='incident', relief_council='message', relief_march='decision',
                 beast_guard='incident', ransom='cell', vow='cause', uprising43='verdict')


def roles(e, parent):
    # У attack.motive бывает и мотив, и расчёт боевого преимущества.
    # Не засчитываем голую ссылку на награду или абстрактное поручение.
    if e.kind=='ask_desire' and (parent.kind!='plea' or e.a!=parent.a or e.why!=parent.why):
        return ()
    if e.kind=='attack' and parent.kind not in ('maim','capture','grief','grief_turn','threat_carried'):
        return ()
    if e.kind=='bind_body' and parent.kind!='ask_raise':
        return ()
    if e.kind=='vow' and parent.kind not in ('blood_feud','crown_answer','capture','peril'):
        return ()
    return RESPONSES.get(e.kind,'').split()


class Journal(Context):
    def fact(self,e):
        a,b,c,k,q,d = e.a,e.b,e.c,e.kind,e.why,e.delta
        n,v = self.n,self.v
        if k=='summons' and d.get('promised'):
            return Fact(f'{n(a)} предложили награду за голову {n(b,"g")}.','commission',a,target=b)
        if k=='plea' and d.get('obstacle')=='bereaved' and b:
            return Fact(f'{n(a)} {v(a,"потерял","потеряла")} {n(b,"a")}.','loss',a,target=b)
        if k=='observe_property' and d.get('observed') in P:
            return Fact('', 'observation',a,target=b)
        if k=='seek_property' and q in WANTS and d.get('property') in P:
            purpose = dict(stop='защититься', strike='ударить по врагу', hide='спрятать находку',
                           guard='уберечься от нападения', take='завладеть вещью',
                           plant='подбросить вещь', earn='заработать').get(d.get('plan'))
            if purpose:
                return Fact(f'{WANTS[q].capitalize()} {n(a)} {v(a,"решил","решила")} {purpose}.',
                            'plan',a,q,target=c)
        if k=='assembly' and d.get('step') in ('plea','uprising'):
            if d['step']=='plea':
                text = f'{n(a)} от имени соседей {v(a,"попросил","попросила")} помощи у {n(b,"g")}.'
            else:
                text = f'{n(a)} и соседи поднялись против {n(b,"g")}.'
            return Fact(text,'protest',a,'danger',d['step'],target=b)
        if k=='crown_answer' and q in ('refuse','edict'):
            how = v(a,'отказался','отказалась')+' вмешиваться' if q=='refuse' else v(
                a,'приказал','приказала')+' отнять вещь'
            return Fact(f'{n(a)} {how}.','order',a,'request',q,target=b)
        if k=='threat_carried':
            # Исполнение угрозы — следствие ответа, не новый выбор монстра.
            # Сам удар уже есть в attack, поэтому эту запись не дублируем.
            return None
        if k=='recognition_choice' and b and q=='ask':
            return Fact(f'{n(a)} {v(a,"потребовал","потребовала")} доказательств знакомства.',
                        'doubt',a,'forgotten','ask',target=b)
        if k in ('grief','grief_turn') and q in ('avenge','restore','seek','leave','care'):
            goal = dict(avenge='отомстить',restore='вернуть покойного',seek='разыскать виновного',
                        leave='уехать из села',care='позаботиться о родных')[q]
            return Fact(f'{n(a)} {v(a,"решил","решила")} {goal}.',
                        'grief',a,'loss',q,target=b,ward=c)
        if k=='judgement' and q=='kill':
            return Fact(f'{n(a)} {v(a,"решил","решила")} не щадить {n(b,"a")}.',
                        'reprisal',a,'avenge','execute',target=b)
        if k=='vow' and q=='avenge' and c:
            return Fact(f'{n(a)} {v(a,"поклялся","поклялась")} отомстить за {n(c,"a")}.',
                        'revenge',a,q,'avenge',ward=c,target=b)
        f=super().fact(e)
        if not f:
            return
        if k=='recognition_choice' and q in ('new','believe','impostor'):
            return replace(f,action=q,motive='forgotten')
        if k=='place_state':
            # Тот же самый источник обязан быть назван в решении схода.
            return replace(f,losses=((('place',e.loc),'peace'),))
        if k=='peril' and q=='bite' and not d.get('wounded'):
            return replace(f,rule='')
        if k=='ask_desire':
            return replace(f,action='ask')
        if k=='attack' and q=='enforce':
            return replace(f,action='')
        if k=='item_change' and q=='seize':
            return replace(f,severity=2)
        return f


def aims(ctx,g):
    """До поворота должна быть явно названа ставка. Её не достраиваем
    по поражению. Записываем заказанное благо, конкретную жизнь или вещь.
    """
    for j,f in g.facts.items():
        if not f.action or not isinstance(f.actor,int) or not f.actor:
            continue
        e=ctx.log[j]
        k,a,q,d=e.kind,f.actor,e.why,e.delta
        prefix=()
        if k=='ask_desire':
            target=f.ward or f.target or a
            good = dict(return_dead='life',heal='health',revolt='power',save='freedom',
                        avenge='purpose',youth='youth',ransom='freedom',cleanse='health',
                        influence='power',affection='love',glory='glory',restore='trade',
                        wealth='money',redeem='soul').get(q)
            if not good:
                continue
            stakes=[(target,good)]
            if target!=a and q in ('save','heal','return_dead','ransom','avenge','affection'):
                stakes.extend(((a,'memory'),(target,'memory'),(a,'purpose'),(a,'trust')))
            if q=='youth':
                stakes.append((a,'life'))
            prefix=tuple(i for i,r in e.refs.items() if r=='vow' and i in g.facts
                         and ctx.log[i].kind=='plea' and ctx.log[i].a==a
                         and ctx.log[i].delta.get('obstacle') in (
                             'livelihood','prove','shame','untreated','alone','disabled','aging','bound','shortfall'))
            yield j,Aim(a,q,tuple(stakes),prefix)
        elif k=='ask_raise':
            death=next((n for n,r in e.refs.items() if r=='dead' and n in g.facts),None)
            if death:
                yield j,Aim(a,'return_dead',((f.ward,'presence'),(a,'trust')),(death,))
        elif k=='item_change' and q in ('steal','sell'):
            plan=next((n for n,r in e.refs.items() if r=='motive' and n in g.facts
                       and ctx.log[n].kind=='seek_property' and ctx.log[n].a==a
                       and ctx.log[n].delta['carrier']==d['carrier']),None)
            if plan:
                seen=tuple(n for n,r in ctx.log[plan].refs.items() if r=='evidence'
                           and n in g.facts and ctx.log[n].kind=='observe_property'
                           and ctx.log[n].a==a and ctx.log[n].delta['carrier']==d['carrier'])
                yield j,Aim(a,g.facts[plan].motive,((a,('item',d['carrier'])),),seen+(plan,))
        elif k=='attack' and q in ('hunt','save','avenge','revolt'):
            vow=next((n for n in g.parents[j] if ctx.log[n].kind in ('vow','summons')
                      and ctx.log[n].a==a and ctx.log[n].b==e.b),0)
            if not vow:
                continue
            if vow:
                prefix=(vow,)
            ward=ctx.log[vow].c if vow else 0
            yield j,Aim(a,q,((ward,'freedom'),) if ward else ((a,'life'),),prefix)
        elif k=='threat_reply' and not e.c and q in ('fight','lie','hide','band','flee','refuse'):
            demand=next((n for n,r in e.refs.items() if r=='demand' and n in g.facts),0)
            if demand:
                yield j,Aim(a,ctx.log[demand].why,((a,'money'),(a,'home')),(demand,))
        elif k=='vault_open':
            prefix=tuple(n for n in g.parents[j] if ctx.log[n].kind=='vow')
            yield j,Aim(a,'explore',((a,'treasure'),),prefix)
        elif k=='graft_choice' and d.get('accept'):
            yield j,Aim(a,'power',((a,'form'),(a,'life'),(a,'health')))
        elif k=='beast_offer':
            yield j,Aim(a,'peace',((a,'peace'),(e.b,'trust')),tuple(g.parents[j])[:1])
        elif k=='bounty':
            prefix=tuple(i for i in g.parents[j] if ctx.log[i].kind=='peril')
            if prefix:
                yield j,Aim(a,'defence',((a,'home'),(('place',e.loc),'home')),prefix)
        elif k=='assembly' and f.action in ('demand','plea'):
            prefix=tuple(i for i in g.parents[j] if ctx.log[i].kind=='place_state')
            if prefix:
                yield j,Aim(a,'safety',((a,'health'),(('place',e.loc),'peace')),prefix)


def admissible(ctx,g,path):
    """Убираем ошибочные мосты. Следующий плательщик не отвечает за
    предыдущего. Если одноимённый предмет сменился, это уже другая беда.
    """
    for n,m in zip(path,path[1:]):
        e,z=ctx.log[n],ctx.log[m]
        if z.refs.get(n) in ('passed_by','prior','strength','training','support','memory','retry'):
            return False
        if z.kind in ('seek_property','observe_property','summons'):
            return False
        if z.kind=='item_change' and z.why in ('sell','steal'):
            return False
        if z.kind=='plea' and not (z.why=='return_dead' and z.b==e.delta.get('dead')):
            return False
        if z.kind=='place_state' and e.kind not in ('item_change','hex','organ_graft'):
            return False
        if z.kind=='assembly':
            if e.kind!='place_state' or e.why!=z.why:
                return False
            if z.delta.get('carrier') and (e.delta['carrier']!=z.delta['carrier'] or e.a!=z.b):
                return False
        if z.kind=='attack' and z.why=='avenge' and e.b!=z.b:
            return False
        if e.kind=='attack' and z.kind=='kill' and z.b not in (e.a,e.b):
            return False
        if z.kind=='attack' and n in z.refs and z.refs[n]!='motive':
            return False
        if z.kind=='attack' and e.kind=='maim' and (
                e.a!=z.a or e.delta.get('loss')!='fear' or z.refs.get(n)!='motive'):
            return False
        if z.kind=='bind_body' and e.kind!='ask_raise':
            return False
        if z.kind=='ask_rest' and e.kind not in ('recognition','recoil'):
            return False
        if z.kind=='place_state' and e.kind=='item_change' and (
                e.delta.get('owner')!=z.a or e.delta['carrier']!=z.delta['carrier']):
            return False
        if z.kind=='item_change' and z.why=='plant':
            return False
    return True
