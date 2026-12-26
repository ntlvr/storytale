"""Russian narration over dated journal facts. No knowledge of seeds or detectors."""
import re

from .anatomy import GIFTS
from .craft_data import ITEMS
from .books19 import Narrator
from .compress16 import TOKEN, inflect, interval
from .epics import FEATS
from .past_words import PURPOSE
from .russian import years
from .tales import TALES, tale_line
from .troubles_data import CURSES, LOSSES
from .words17 import KIN, NOM
from .guild_reader import coins

DAT={'мать':'матери','отца':'отцу','брата':'брату','сестру':'сестре','сына':'сыну',
     'дочь':'дочери','мужа':'мужу','жену':'жене'}
COSTS=dict(eye='Целиться теперь приходилось одним глазом',
           sight='Отныне в дорогу можно было пуститься только с проводником',
           hand='Молот стал не по руке, меч едва удавалось удержать',
           leg='О дальней дороге без коня пришлось забыть',
           hearing='С тех пор ни одной песни до {gen} не долетало',
           voice='Ни спеть, ни сказать слова в свою защиту на суде',
           smell='Все травы теперь пахли одинаково — ничем',
           sleep='Теперь к утру сил едва хватало на работу',
           craft='Пришлось бы учиться всему заново, как в детстве',
           memory='Одного из родных {name} больше не {remember}',
           face='Теперь даже для родных это было чужое лицо',
           magic='Больше ни одно заклинание не давалось {dat}',
           shadow='А без тени ни под венец, ни в поход — никто не возьмёт',
           fear='Теперь и самая опасная охота казалась пустяком',
           laugh='Даже друзья стали сторониться {gen}')

KINDS = set("""
natural attack kill win wound spare capture release free ransom survive aid turn
sacrifice join letter news rob evade judgement compensation deny hero_oath oath
maim hex curse_pass harm_choice cleanse restore refuse_wish remembered_aid
bind_body dead_rise unbound leave_legion defy_order forced_service old_enemy
old_help old_vow deathless_love recognition recoil ask_rest keep_bound rest_granted
reject_aid village_plea law_strike law_wage stay_blade
organ_taken organ_graft organ_price organ_sale organ_brew organ_heal
form_change form_take form_still form_mercy form_life form_end form_burn form_challenge
soul_taken soul_return gate_open vault_open sealed_inside epic_oath epic_win epic_fail
pact crown birthright seed_riot relic_mark relic_will
legend_origin legend_stolen legend_reclaimed legend_rescue legend_inspire
marry born accident blight wish take bribe refuse_pact shelter law_drag law_weight law_repay law_grave law_clang law_confess law_bell
blood_feud legacy bond_promise kept_word broken_word foster attachment family_call renounce bequest_vow apprentice_heir
""".split()) | (TALES-{'plague_ward'})
WISHES = dict(rich='купить землю',learn='найти наставника',serve='поступить на службу',
              glory='прославиться на поединках',family='создать семью',
              relic='заполучить волшебную вещь',rule='занять престол')
JOBS=dict(forge='выковать меч',guard='встать на защиту',mend='залечить раны',
          dispel='снять проклятие',rescue='выручить из беды',feed='накормить')
WORK=dict(forge='выковал меч',guard='защитил',mend='вылечил',dispel='снял проклятие',
          rescue='выручил',feed='накормил')
def supported(e):
    if e.kind=='wish':
        return e.why in WISHES
    if e.kind=='vow':
        return e.why in PURPOSE.keys() | WISHES.keys() or e.delta.get('feat') in FEATS
    if e.kind=='peril':
        return e.why in ('web','hide') or e.why in ('stone','sleep','bite') and bool(e.b)
    if e.kind in ('magic_shift','magic_work','magic_forge'):
        return e.why in WORK and bool(e.c and e.b)
    if e.kind=='hero_oath':
        return e.why in ('mercy','spare')
    if e.kind=='deny':
        return e.delta.get('request') in ('serve','marry','borrow')
    if e.kind=='epic_oath':
        return e.delta.get('feat')=='underworld'
    return e.kind in KINDS


class Voice(Narrator):
    def __init__(self,editor,ids,hero,cast):
        super().__init__(editor,ids,hero,cast)
        self.w=editor.w

    def v(self,i,word):
        if self.p[i].female:
            irregular={'пошёл':'пошла','пришёл':'пришла','лёг':'легла','добился':'добилась',
                       'боялся':'боялась','ушёл':'ушла','принёс':'принесла','взялся':'взялась','решился':'решилась',
                       'перешёл':'перешла','вернулся':'вернулась','спёк':'испекла','нёс':'несла','дал':'дала'}
            if word in irregular:
                return irregular[word]
        return super().v(i,word)

    def kin(self,i,j,e):
        return super().kin(i,j,e) if i and j and i!=j else ''

    def relative(self,i,j,e):
        kin=self.kin(i,j,e)
        if kin and i in self.cast:
            return kin+' '+self.name(i,'a')
        return self.name(i,'a',j)

    def relation(self,i,j,e):
        cause=self.before(e,'identity')
        death=self.before(cause,'dead')
        return self.kin(i,j,death or e)

    def trouble(self,e):
        if e.kind=='hex':
            return super().trouble(e)
        i=e.a
        n=self.name
        key=e.delta['trouble']
        source=self.before(e,'cause')
        price=LOSSES[key].price
        first=f'{n(i)} {self.v(i,"потерял")} {price}'
        if source.kind=='pact_due':
            deal=self.before(source,'cause')
            if not deal or deal.id not in self.visible:
                raise ValueError('missing pact')
            first=f'Год истёк. За свою силу дьявол забрал у {n(i,"g")} {price}'
        elif source.kind=='epic_oath':
            if source.delta['feat']=='underworld':
                first=f'А в царстве мёртвых {n(i)} {self.v(i,"оставил")} {price}'
            else:
                first=f'За колдовство {n(i)} {self.v(i,"отдал")} {price}'
        elif source.kind=='ash_trial':
            place={'underworld':'На пороге царства мёртвых','souls':'В схватке с дьяволом'}.get(source.delta['feat'],'На испытании')
            first=f'{place} {n(i)} {self.v(i,"потерял")} {price}'
        elif source.kind=='organ_graft':
            first=f'Пересадка отняла у {n(i,"g")} {price}'
        elif source.kind in ('shelter','wound'):
            first=f'В том бою {n(i)} {self.v(i,"потерял")} {price}' if source.id in self.visible else first
        if key=='memory':
            forget=next((a for a in self.g.children(e) if a.kind=='harm_choice' and a.why=='forget' and a.a==i),None)
            if forget and forget.id not in self.visible and forget.b in self.cast:
                self.cite(forget)
                role=self.kin(forget.b,i,forget)
                if role:
                    return f'Платой стала память. {n(i)} больше не {self.v(i,"помнил")} {self.relative(forget.b,i,forget)}'
                return first+f'. Из памяти {self.sex(forget.b,"исчез","исчезла")} {n(forget.b)}'
        cost=COSTS[key].format(gen=n(i,'g'),name=n(i),dat=n(i,'d'),remember=self.v(i,'помнил'))
        return first+'. '+cost

    def recipient(self,i,j,e):
        role=self.kin(i,j,e)
        if not role:
            return self.name(i,'d')
        return DAT[role]+((' '+self.name(i,'d')) if i in self.cast else '')

    def ruler(self,i,case):
        if i not in self.cast or i in getattr(self,'seen',set()):
            return self.name(i,case)
        proof=next((a for a in self.events if a.kind=='attack' and a.b==i and
                    a.why in ('revolt','rule','claim') and a.id>=self.e.id),None)
        if not proof:
            return self.name(i,case)
        self.cite(proof)
        male={'n':'правитель','a':'правителя','g':'правителя','d':'правителю'}
        female={'n':'правительница','a':'правительницу','g':'правительницы','d':'правительнице'}
        title=(female if self.p[i].female else male)[case]
        return title+' '+self.name(i,case)

    def line(self,e):
        self.e=e
        i,j,t,k,q,d=e.a,e.b,e.c,e.kind,e.why,e.delta
        n=self.name
        x=n(i) if i else ''
        y=n(j) if j else ''
        v=lambda word:self.v(i,word)
        u=lambda word:self.v(j,word)
        if k=='wish':
            if q=='relic':
                goal=next((a for a in self.events if a.refs.get(e.id)=='motive' and a.kind=='attack' and a.why=='relic' and a.b==j and a.delta.get('item')),None)
                if goal:
                    item=ITEMS[self.cite(goal).delta['item']][1]
                    return f'{x} {v("мечтал")} заполучить {item}'
                return f'{x} {v("мечтал")} заполучить реликвию'
            return f'{x} {v("мечтал")} {WISHES[q]}'
        if k=='vow':
            if q=='avenge':
                reason=self.before(e,'cause')
                if reason and reason.kind=='turn':
                    return f'За эту измену {x} {v("поклялся")} отомстить {n(j,"d")}'
                if t and i!=t:
                    if reason and reason.id in self.visible and reason.kind=='news':
                        return f'За гибель {KIN.get(self.kin(t,i,e),self.kin(t,i,e)) or n(t,"g")} {x} {v("поклялся")} отомстить'
                    return f'{x} {v("поклялся")} отомстить {n(j,"d")} за {self.relative(t,i,e)}'
                return f'{x} {v("поклялся")} отомстить {n(j,"d")}'
            if q=='hunt':
                cause=self.before(e,'cause')
                if cause and cause.kind=='summons' and cause.delta.get('reward'):
                    return f'За голову {n(j,"g")} обещали {coins(cause.delta["reward"])}. {x} {v("поклялся")} убить чудовище'
                if cause and cause.kind=='peril' and cause.id not in self.visible and cause.a==j:
                    if cause.why=='freeze':
                        return f'{y} заморозил поля. {x} {v("поклялся")} убить великана'
                    if cause.why=='web':
                        return f'{y} затянул дорогу паутиной. {x} {v("поклялся")} убить чудовище'
                    if cause.why=='bite' and cause.b==i:
                        return f'После укуса {n(j,"g")} {x} {v("поклялся")} убить чудовище'
                return f'{x} {v("поклялся")} убить {n(j,"a")}'
            if q=='revolt':
                return f'{x} {v("решил")} свергнуть {self.ruler(j,"a")}'
            if q=='save':
                role=self.kin(t,i,e)
                obj=role if t in getattr(self,'seen',set()) and role else n(t,'a')
                return f'{x} {v("поклялся")} вернуть {obj} домой'
            if q=='epic' and d.get('feat')=='underworld':
                dead=self.prior('natural',j) or next((ev for ev in self.events if ev.id<e.id and ev.kind=='kill' and ev.b==j),None)
                rel=self.kin(j,i,self.cite(dead) or self.before(self.before(e,'cause'),'origin') or e)
                target=KIN.get(rel,rel) if rel and dead else n(j,'g')
                if rel and i not in self.seen and dead and self.kin(i,j,dead):
                    return f'{NOM[self.kin(i,j,dead)]} {n(j,"g")}, {x}, {v("решил")} вернуть душу {target} из царства мёртвых'
                return f'{x} {v("решил")} вернуть душу {target} из царства мёртвых'
            if q not in ('explore','save','revolt','epic'):
                return f'{x} {v("поклялся")} {(PURPOSE|WISHES)[q]}'
        if k=='courtship':
            return f'{x} {v("предложил")} {n(j,"d")} обвенчаться'
        if k=='marriage_offer':
            origin=self.before(e,'cause')
            if not origin or not origin.delta.get('calculation'):
                raise ValueError('unknown calculation')
            return f'В этом браке {x} {v("рассчитывал")} на состояние {n(j,"g")} — {coins(d["fortune"])}'
        if k=='defy':
            if self.prior('marry',i,j):
                child=i if self.kin(t,i,e) in ('отца','мать') else j
                role=self.kin(t,child,e)
                return f'Так {n(child)} {self.v(child,"ослушался")} {KIN.get(role,role) or n(t,"g")}'
            return f'Но {x} и {y} всё-таки сыграли свадьбу, вопреки запрету {n(t,"g")}'
        if k=='parent_veto':
            child=j if self.kin(i,j,e) in ('отца','мать') else t
            role=self.kin(i,child,e)
            if role:
                who=f', {x},' if i in self.cast else ''
                other=t if child==j else j
                return f'{NOM[role]} {n(child,"g")}{who} {v("запретил")} {n(child,"d")} венчаться с {n(other,"i")}'
            return f'{x} {v("запретил")} свадьбу {n(j,"g")} и {n(t,"g")}'
        if k=='marry':
            ban=next((b for b in self.events if b.id<e.id and b.kind=='parent_veto' and {i,j}=={b.b,b.c}),None)
            refusal=self.prior('deny',i,j) or self.prior('deny',j,i)
            if refusal and refusal.delta.get("request")=='marry':
                self.cite(refusal)
                return f'И всё же {x} и {y} сыграли свадьбу'
            if ban:
                self.cite(ban)
                return f'Но {x} и {y} всё-таки поженились'
            return f'{x} и {y} сыграли свадьбу'
        if k=='take':
            name=ITEMS[d['item']][1]
            if self.prior('win',i,j):
                return f'Так {ITEMS[d["item"]][0]} '+dict(wing='перешёл',truth='перешло',bread='перешла').get(d["item"],'перешёл')+f' к {n(i,"d")}'
            return f'{x} {v("вернул")} себе {name}' if q=='recover' else f'{x} {v("отобрал")} у {n(j,"g")} {name}'
        if k=='bribe':
            return f'{x} {v("заплатил")} {n(j,"d")} за свою свободу'
        if k=='refuse_pact':
            return f'Дьявол предложил {n(i,"d")} год нечеловеческой силы в обмен на {d["price_name"]}. {x} {v("отказался")}'
        if k=='shelter':
            kin=self.kin(j,i,self.before(e,"result") or e)
            if kin in ('жену','мужа'):
                return f'{x} {v("выжил")}. С той схватки {self.sex(i,"он вернулся вдовцом","она вернулась вдовой")}'
            fight=self.before(self.before(e,'sacrifice'),'battle')
            if fight and fight.why=='avenge':
                return f'{x} {v("выжил")}. А {n(fight.a)} так и {self.v(fight.a,"остался")} жив{self.sex(fight.a,"","а")}'
            return f'{x} {v("выжил")} ценой жизни {n(j,"g")}'
        if k=='sacrifice':
            fight=self.before(e,'battle')
            if fight and fight.b==i:
                return f'Когда {n(fight.a)} {self.v(fight.a,"ударил")}, {y} {u("закрыл")} {n(i,"a")} собой'
            return f'{y} {u("принял")} на себя удар, предназначенный {n(i,"d")}'
        if k=='law_strike':
            dead=self.before(self.before(e,'binding'),'dead')
            if not t or t==j or self.p[t].death and self.p[t].death<e.id:
                raise ValueError('unknown wages')
            kin=self.kin(t,j,dead or e)
            recipient=self.recipient(t,j,dead or e)
            if t not in self.cast and not kin:
                raise ValueError('unintroduced beneficiary')
            return f'{y} {u("отказался")} работать даром. Всю плату за свой труд {self.sex(j,"он","она")} {u("велел")} отдавать {recipient}'
        if k=='law_wage':
            plea=self.prior('ask_rest',t,j)
            if plea:
                self.cite(plea)
                return f'{n(t,"n")} {self.v(t,"просил")} отпустить {n(j,"a")} на покой. Вместо этого {x} {v("отдал")} {n(t,"d")} заработок {n(j,"g")}'
            if not t or t==j or self.p[t].death and self.p[t].death<e.id:
                raise ValueError('unknown wages')
            return f'За работу {n(j,"g")} {x} {v("отдал")} {n(t,"d")} {coins(d["amount"])}'
        if k in ('bind_body','dead_rise'):
            dead=self.before(e,'dead')
            who=self.kin(j,i,dead or e)
            if i not in self.cast:
                title=self.sex(i,'Некромант','Некромантка')
                return f'{title} {v("поднял")} из могилы {n(j,"a")}'+(' для своего войска' if k=='dead_rise' else ' и заставил'+self.sex(i,'','а')+' служить себе')
            if i in getattr(self,'seen',set()):
                title=self.sex(i,'Вдовец','Вдова')+' ' if who in ('мужа','жену') else ''
                subject=title+x
                action=f'{v("прибег") if not self.p[i].female else "прибегла"} к некромантии'
                obj=self.relative(j,i,dead or e)
                if k=='dead_rise':
                    return f'{subject} {action} и {v("поднял")} {obj} из могилы для своего войска'
                return f'{subject} {action}. {x} {v("поднял")} {obj} из могилы и {v("заставил")} служить себе'
        if k in ('recognition','recoil'):
            who=self.relation(i,j,e)
            evidence=self.before(e,'evidence')
            if d.get('relation')=='grateful' and k=='recognition':
                if evidence and evidence.kind=='aid' and evidence.a==i and evidence.b==j:
                    return f'{y} {u("узнал")} {n(i,"a")} — {self.sex(i,"того, кто","ту, что")} {v("пришёл")} на помощь в бою'
                return f'{y} {u("вспомнил")}, как {x} {v("помог")} {self.sex(j,"ему","ей")}'
            if q in ('risen','legion','ghost','skeleton'):
                form_={'risen':self.sex(i,'мертвеце','покойнице'),'ghost':'призраке','legion':'воине мёртвых','skeleton':'скелете'}[q]
                if who and self.prior('bind_body',j,i):
                    raise ValueError('recognition of own servant')
                obj=who if who and any(i in (a.a,a.b) for a in self.events if a.id<e.id) else self.relative(i,j,e)
                line=f'{y} {u("узнал")} в {form_} {obj}'
            elif q=='stone':
                line=f'{y} {u("узнал")} в каменной статуе {who or n(i,"a")}'
            elif q in ('hex','brand'):
                role=self.kin(j,i,e)
                label=(NOM[role]+' ') if role and j in self.cast else ''
                if k=='recoil':
                    return f'{label}{y} в страхе {u("отшатнулся")} от {n(i,"g")}'
                if not role and not self.prior('aid',i,j):
                    raise ValueError('no recognition')
                line=f'{label}{y} {u("узнал")} {n(i,"a")}'
            else:
                raise ValueError('unknown recognition')
            return line+(f' и в ужасе {u("отшатнулся")}' if k=='recoil' else '')
        if k=='relic_will':
            gear=self.gear(e)
            suffix={'латы':'и','кольчуга':'а','копьё':'о'}.get(d['gear'],'')
            if q=='refuse':
                return f'{gear} не дал{suffix} {n(i,"d")} убить {n(j,"a")}'
            return f'{gear} {n(i,"g")} сам{suffix} '+('принял' if q=='guard' else 'отбил')+suffix+' смертельный удар'
        if k=='attack' and q=='duel' and self.prior('attack',i,j) and self.prior('maim',i):
            loss=self.prior('maim',i)
            return f'Даже потеряв {LOSSES[loss.delta["trouble"]].price}, {x} снова {v("вызвал")} {n(j,"a")} на поединок'
        if k=='attack' and q=='hunt' and self.prior('vow',i,j) and self.p[j].beast:
            battle=self.ed.child(e,'win','contest')
            if battle:
                blow=next((h for h in battle.delta.get("hits",()) if h["actor"]==i and h['target']==j),{})
                weapon=blow.get('weapon')
                tool={'топор':'топором','лук':'луком','меч':'мечом','копьё':'копьём',
                      'легендарный меч':'легендарным мечом','посох':'посохом'}.get(weapon)
                if tool:
                    self.cite(battle)
                    return f'Против {n(j,"g")} {x} {v("вышел")} с {tool}'
        if k=='attack' and q=='relic':
            wish=self.before(e,'motive')
            if self.prior('attack',i,j):
                blind='Даже ослепнув, ' if 'sight' in self.scars.get(i,()) else ''
                return f'{blind}{x} опять {v("пошёл")} в бой за реликвию {n(j,"g")}'
            if wish and wish.id in self.visible and wish.b==j:
                return f'За реликвией {x} {v("явился")} к {n(j,"d")} и {v("попытался")} взять её силой'
            item=ITEMS[d['item']][1] if d.get('item') else 'реликвию'
            return f'{x} {v("напал")} на {n(j,"a")}, чтобы отобрать {item}'
        if k=='attack' and q=='save':
            if self.prior('vow',i,j,t):
                return f'Ради {n(t,"g")} {x} {v("вступил")} в бой с {n(j,"i")}'
            return f'{x} {v("выступил")} против {n(j,"g")}, чтобы вызволить {self.relative(t,i,e)}'
        if k=='attack' and q=='avenge' and self.prior('vow',i,j):
            return f'{x} {v("настиг") if not self.p[i].female else "настигла"} {n(j,"a")} и {v("вызвал")} на бой'
        if k=='attack' and q in ('revolt','claim','rule'):
            refusal=self.prior('deny',i,j)
            if refusal and refusal.delta.get('request')=='serve':
                self.cite(refusal)
                return f'Вместо службы у {n(j,"g")} {x} {v("выбрал")} мятеж'
            if self.prior('attack',i,j):
                return f'{x} снова {v("восстал")} против {n(j,"g")}'
            return f'{x} {v("поднял")} мятеж против {self.ruler(j,"g")}'
        if k=='attack' and q=='raid':
            war=self.before(e,'motive')
            if war and war.kind=='war':
                return f'Во время войны {x} {v("совершил")} набег на владения {n(j,"g")}'
        if k=='win':
            fight=self.before(e,'contest')
            hit=next((h for h in d.get('hits',()) if h['actor']==i and h['target']==j and h['net']>0),{})
            weapon=hit.get('weapon')
            pact=self.before(e,'pact')
            if pact and pact.id in self.visible:
                if pact.a==i:
                    return f'Дьявольская сила принесла победу {n(i,"d")}'
                if pact.a==j:
                    return f'Но даже с дьявольской силой {y} не {u("смог")} одолеть {n(i,"a")}'
            if fight and fight.a==j:
                return f'Но верх {v("взял")} {x}'
            if weapon=='посох':
                return f'Чары {n(i,"g")} оказались сильнее'
            if weapon and weapon!='без оружия':
                if not self.p[i].beast:
                    won='принесло' if weapon=='копьё' else 'принёс'
                    return f'Победу {n(i,"d")} {won} {weapon}'
            return f'Победа досталась {n(i,"d")}'
        if k=='attack' and q=='recover':
            cause=self.before(e,'motive')
            if cause and cause.kind=='crown':
                return f'{x} {v("попытался")} отвоевать престол у {n(j,"g")}'
            if cause and cause.kind=='take':
                return f'{x} {v("попытался")} вернуть {ITEMS[cause.delta["item"]][1]}'
        if k=='turn':
            mercy=self.cite(self.prior('spare',j,i))
            if mercy:
                return f'И тут на сторону {n(t,"g")} {v("перешёл")} {x} — {self.sex(i,"тот","та")}, кого {y} прежде {u("пощадил")}'
            role=self.kin(i,j,e)
            if role:
                return f'В разгар боя {n(j,"a")} {v("предал")} {self.sex(j,"его","её")} {NOM[role]} {x}. Теперь {self.sex(i,"он","она")} {v("сражался")} за {n(t,"a")}'
            bond=self.before(e,'bond')
            hostility=self.before(e,'hostile')
            if bond and bond.kind=='aid':
                if bond.a==i and bond.b==j:
                    return f'Прежде {x} {v("сражался")} за {n(j,"a")}. Теперь — против'
                if bond.a==j and bond.b==i:
                    return f'Когда-то {y} {u("пришёл")} на помощь {n(i,"d")}. А теперь {x} {v("выступил")} против {n(j,"g")}'
            if bond and bond.kind=='spare' and bond.a==j and bond.b==i:
                return f'Из тех, кому {y} {u("подарил")} жизнь, {x} {v("перешёл")} на сторону {n(t,"g")}'
            if hostility and hostility.kind=='deny' and hostility.a==i:
                return f'{x} {v("припомнил")} {n(j,"d")} давний отказ и {v("перешёл")} на сторону {n(t,"g")}'
            if i not in getattr(self,'seen',set()):
                raise ValueError('unintroduced turn')
            return f'{y} {u("рассчитывал")} на помощь {n(i,"g")}. Но {x} {v("встал")} на сторону {n(t,"g")}'
        if k=='aid':
            denied=self.prior('deny',i,j)
            if denied and denied.delta.get('request')=='serve':
                return f'Хотя {y} и не {u("взял")} {n(i,"a")} на службу, {x} {v("встал")} на защиту {n(j,"g")}'
            fight=self.before(e,'contest')
            if not fight or not (fight.id in self.visible or any(
                    ev.kind=='win' and fight.id in ev.refs and ev.id in self.visible for ev in self.events)):
                raise ValueError('unexplained assistance')
            mercy=self.cite(self.prior('spare',j,i))
            if mercy:
                return f'За {n(j,"a")} {v("вступился")} {x} — {self.sex(i,"тот самый","та самая")}, кому {y} когда-то {u("сохранил")} жизнь'
            family=self.kin(i,j,e)
            previous=self.prior("aid")
            if previous and previous.refs.get(fight.id)=="contest":
                first=self.cite(previous).a
                return f'А следом за {n(first,"i")} — '+(NOM[family]+' ' if family and self.kin(first,j,e) else '')+x
            if fight.why=='save' and fight.c:
                ban=self.cite(next((a for a in self.events if a.id<e.id and a.kind=='parent_veto' and a.a==fight.c and {a.b,a.c}=={i,j}),None))
                if ban:
                    return f'Спасать {n(fight.c,"a")} {v("пришёл")} и {x}, хотя именно {n(fight.c)} {self.v(fight.c,"запрещал")} им с {n(j,"i")} жениться'
            if family and i in self.cast:
                role=NOM[family]
                return f'На помощь {n(j,"d")} {v("пришёл")} {self.sex(j,"его","её")} {role} {x}'
            if self.prior('join',j,i):
                return f'Рядом с {n(j,"i")} {v("сражался")} {x}'
            if self.prior('release',j):
                rescue=next((s for s in self.events if s.id<e.id and s.kind=='release' and s.a==j and s.delta.get('free')==i),None)
                if rescue:
                    self.cite(rescue)
                    return f'Теперь {x} {v("пришёл")} на помощь {n(j,"d")}, {self.sex(j,"который","которая")} когда-то {u("освободил")} {self.sex(i,"его","её")} из плена'
        if k in ('release','free','ransom') and d.get('free'):
            who=d['free']
            cell=self.before(e,'cell')
            if cell and cell.why=='stone':
                return f'Камень ожил. {n(who)} снова {self.v(who,"стал")} человеком'
            if who!=i and k=='ransom' and d.get("paid"):
                return f'За свободу {n(who,"g")} {x} {v("отдал")} {coins(d["paid"])}'
            if who!=i and k=='release':
                role=self.kin(who,i,e)
                if self.prior('vow',i,j,who) and role:
                    return f'{x} {v("сдержал")} слово и {v("освободил")} {role}'
                if self.prior('attack',i,j,who):
                    return f'{n(who)} {self.v(who,"вышел")} на свободу'
        if k in ('release','free','ransom') and d.get('free')==i:
            return f'{x} {v("выкупил")} себя из плена' if k=='ransom' else f'{x} {v("обрёл") if not self.p[i].female else "обрела"} свободу'
        if k=='spare':
            if self.prior('spare',j,i):
                return f'Теперь очередь {n(i,"g")} была решать, жить ли {n(j,"d")}. {x} {v("ответил")} милостью на милость'
            if self.prior('attack',i,j) and q=='avenge':
                return f'Но убивать {n(j,"a")} {x} не {v("стал")}'
            return f'{x} {v("оставил")} {n(j,"a")} в живых' if self.prior('win',i,j) else f'{x} {v("пощадил")} {n(j,"a")}'
        if k=='kill' and q=='aid' and not self.prior('aid',j) and not self.prior('turn',j):
            raise ValueError('unexplained ally death')
        if k=='kill' and q=='shield':
            proof=self.before(e,'blow','sacrifice')
            if not self.prior('sacrifice'):
                raise ValueError('unexplained shield')
            return f'{y} {u("погиб")} от удара {n(i,"g")}'
        if k=='kill' and q=='avenge' and self.prior('turn',j,i):
            return f'За предательство {y} {u("поплатился")} жизнью'
        if k=='kill' and self.prior('win',i,j):
            if self.p[j].beast:
                return f'{n(j)} пал от руки {n(i,"g")}'
            if self.prior('spare',i,j):
                return f'На этот раз {x} не {v("пощадил")} {n(j,"a")}'
        if k=='born':
            child=self.sex(t,"сын","дочь")
            if t not in self.cast:
                return f'У {n(i,"g")} и {n(j,"g")} {self.v(t,"родился")} {child}'
            return f'У {n(i,"g")} и {n(j,"g")} {self.v(t,"родился")} {child} {n(t)}'
        if k=='unwed_heir':
            if self.prior('born',j,t,i):
                return 'А родители к тому времени так и не обвенчались'
            return f'До венца {y} и {n(t)} ещё не дошли, а у них уже {v("родился")} {self.sex(i,"сын","дочь")} {x}'
        if k=='recognized':
            if self.prior('unwed_heir',i):
                kin=self.kin(j,i,e)
                inherit=self.before(e,'held')
                if inherit and inherit.delta.get('coins'):
                    return f'В наследство от {KIN.get(kin,kin) or n(j,"g")} {x} {v("получил")} {coins(inherit.delta["coins"])}'
                return f'Наследство от {KIN.get(kin,kin) or n(j,"g")} досталось {n(i,"d")}'
            return f'Хоть {x} и {v("родился")} вне брака, наследство от {n(j,"g")} {self.sex(i,"он","она")} {v("получил")}'
        if k=='letter':
            fact=self.before(e,'report')
            if not fact or not t:
                raise ValueError('No reported event')
            if fact.kind in ('capture','peril'):
                target=self.relative(t,i,e)
                if q=='witness':
                    return f'{x} {self.sex(i,"сам","сама")} {v("увидел")}, как {y} {u("взял")} в плен {target}'
                return f'Из письма {x} {v("узнал")}, что {target} держит в плену {y}'
            if fact.delta.get('free')==t or not j:
                if q=='witness':
                    return f'На глазах у {n(i,"g")} {n(t)} {self.v(t,"обрёл") if not self.p[t].female else "обрела"} свободу'
                return f'{n(i,"d")} пришло письмо. {n(t)} снова на свободе'
            raise ValueError('Unknown letter')
        if k=='news':
            fact=self.before(e,'report')
            if not fact or fact.kind!='kill':
                raise ValueError('Unsupported report')
            kin=self.kin(fact.b,i,fact)
            obj=KIN.get(kin,kin) or n(fact.b,'g')
            suspect=d.get('belief') or j
            if q=='witness':
                return f'{x} {self.sex(i,"сам","сама")} {v("увидел")}, как {n(fact.a)} {self.v(fact.a,"убил")} {self.relative(fact.b,i,fact)}'
            start=f'До {n(i,"g")} дошёл слух' if q=='rumor' else f'В письме {n(i,"d")} сообщили'
            return f'{start}, что в гибели {obj} {self.sex(suspect,"виноват","виновата")} {n(suspect)}'
        if k=='capture' and self.prior('win',i,j):
            return f'{y} {u("оказался")} в плену у {n(i,"g")}'
        if k=='wound' and self.prior('win',j,i):
            return f'Из боя с {n(j,"i")} {x} {v("вышел")} с раной'
        if k=='judgement':
            decision=dict(kill='убить',spare='пощадить',court='отдать под суд',payment='взять выкуп')
            if q=='spare':
                role=self.kin(j,i,e)
                if role:
                    return f'Но когда {x} {v("одержал")} верх, {role} {self.sex(i,"он","она")} {v("пощадил")}'
                if d.get('former_friend'):
                    return f'Когда-то они были друзьями. {x} {v("сохранил")} {n(j,"d")} жизнь'
                return f'Но {x} {v("отказался")} убивать {n(j,"a")}'
            if q=='payment':
                return f'{x} {v("согласился")} пощадить {n(j,"a")} за выкуп'
            return f'{x} {v("решил")} '+decision[q]+' '+n(j,'a')
        if k=='compensation':
            if d.get('paid'):
                return f'{y} {u("откупился")} от смерти за {coins(d["paid"])}'
            return f'{y} {u("передал")} деньги {n(i,"d")}'
        if k=='oath':
            return f'{x} {v("присягнул")} на верность {n(j,"d")}'
        if k=='drink':
            return f'{x} тоже {v("выпил")} приворотное зелье' if self.prior('drink') else f'{x} {v("выпил")} приворотное зелье'
        if k=='spellbound':
            if any(a.kind=='spellbound' and a.b==j and a.id<e.id for a in self.events):
                return f'И снова {self.sex(j,"первым","первой")} на пути {u("встретился")} {y}. Теперь и {x} {v("влюбился")}'
            return f'Первой же встречи с {n(j,"i")} хватило, чтобы {x} {v("влюбился")}'
        if k=='rival':
            return f'Теперь у {n(j,"g")} {v("появился")} {self.sex(i,"соперник","соперница")} — {x}'
        if k=='jilted':
            if t in self.cast and self.prior('rival'):
                return f'С той свадьбы {x} {v("ненавидел")} {self.sex(j,"счастливого соперника","счастливую соперницу")} — {n(j,"a")}'
            return f'С тех пор {x} {v("ненавидел")} {n(j,"a")}'
        if k=='deny':
            if d['request']=='marry':
                if self.prior('parent_veto'):
                    return f'{y} {u("ответил")} {n(i,"d")} отказом'
                return f'Но на предложение {n(i,"g")} {y} {u("ответил")} отказом' if self.prior('courtship',i,j) else f'А под венец с {n(i,"i")} {y} идти не {u("захотел")}'
            if d['request']=='serve':
                return f'Но {self.ruler(j,"n")} не {u("взял")} {n(i,"a")} на службу' if self.prior('wish',i) else f'{x} {v("попросился")} на службу к {self.ruler(j,"d")} и {v("получил")} отказ'
            action=dict(borrow='дать денег в долг')
            return f'На просьбу {n(i,"g")} {action[d["request"]]} {y} {u("ответил")} отказом'
        if k=='hero_oath':
            if q=='mercy':
                return f'{x} {v("поклялся")} щадить побеждённых'
            return f'Верность клятве не позволила {n(i,"d")} убить {n(j,"a")}'
        if k=='harm_choice' and q=='challenge' and d.get('trouble')=='fear':
            return f'Теперь {x} ничего не {v("боялся")} и {v("решил")} выследить {n(j,"a")}'
        if k=='defy_order':
            master=self.before(e,'identity')
            if not master or master.id not in self.visible:
                raise ValueError('missing assignment')
            job={'guard':'защищать','mend':'лечить','feed':'кормить','rescue':'спасать'}.get(d['job'])
            if not job:
                raise ValueError('ambiguous assignment')
            return f'{n(master.a)} {self.v(master.a,"велел")} {n(i,"d")} {job} {n(j,"a")}. {x} {v("ослушался")}'
        if k=='forced_service':
            enemy='своего убийцу' if d.get('relation')=='killer' else 'врага'
            return f'По приказу {n(t,"g")} {x} {v("вынужден") if not self.p[i].female else "вынуждена"} был{self.sex(i,"","а")} работать на {enemy} — {n(j,"a")}'
        if k in ('magic_work','magic_shift','magic_forge','old_help'):
            job=self.before(e,'evidence') if k=='old_help' else e
            if not job or not job.b or not job.c:
                raise ValueError('unknown assignment')
            worker,target=(i,j) if k=='old_help' else (j,t)
            got=self.prior('reject_aid',worker,target)
            if job.why=='guard':
                if got:
                    return f'И всё же за {n(target,"a")} {self.v(worker,"вступился")} именно {n(worker)}'
                need=self.before(job,'need')
                role=self.kin(target,worker,e)
                obj=self.relative(target,worker,e) if role and target not in getattr(self,'seen',set()) else n(target,"a")
                prefix='Во время войны ' if need and need.kind=='war' else ''
                if k=='old_help' and q=='ghost':
                    return f'Даже после смерти {n(worker)} {self.v(worker,"защищал")} {obj}'
                return f'{prefix}{n(worker)} {self.v(worker,"взял")} под защиту {obj}'
            if job.why in ('mend','medicine','rescue','feed'):
                verb=WORK.get(job.why,'вылечил')
                return f'{n(worker)} {self.v(worker,verb)} {n(target,"a")}'
            if job.why not in ('dispel','forge'):
                raise ValueError('unfamiliar job')
        if k=='village_plea':
            work=self.before(e,'evidence')
            debt={'guard':'за защиту','mend':'за исцеление','forge':'за меч','dispel':'за снятую порчу',
                  'medicine':'за лечение','food':'за еду','rescue':'за спасение','feed':'за еду'}.get(work.why if work else '')
            if not debt:
                raise ValueError('unknown work')
            return f'А {x} в благодарность {debt} {v("просил")} оставить {n(j,"a")} в деревне'
        if k=='reject_aid':
            intent=JOBS.get(d.get('job'))
            if not intent:
                raise ValueError('unknown rejected aid')
            if d['job']=='guard':
                role=self.relation(i,j,e)
                if role and self.prior('recoil',i,j):
                    return f'{y} {u("отказался")} от защиты {KIN.get(role,role)}'
                return f'{x} {v("предложил")} защиту, но {y} {u("отказался")}'
            return f'{x} {v("предложил")} помощь — {intent}. Но {y} {u("отказался")}'
        if k=='deathless_love':
            return f'{x} {v("полюбил")} {n(j,"a")}, {self.sex(j,"которого","которую")} {self.sex(i,"сам","сама")} {v("поднял")} из могилы'
        if k=='old_enemy':
            if d.get('relation')=='killer':
                return f'{x} {v("узнал")} своего убийцу — {n(j,"a")}'
            return f'{x} и {y} вспомнили давнюю вражду'
        if k=='old_vow':
            identity=self.before(e,'identity')
            vow=identity.delta.get('past',{}).get('vow') if identity else None
            if not vow:
                raise ValueError('No earlier vow')
            goal=self.cite(self.j.log[vow])
            return f'{x} {v("вспомнил")} давнюю клятву — '+FEATS.get(goal.delta.get('feat'),PURPOSE.get(goal.why,'сдержать слово'))
        if k=='stay_blade':
            return f'{x} {v("узнал")} {self.relative(j,i,e)} и {v("опустил")} оружие'
        if k=='form_life':
            return f'Вместо {n(i,"g")} в прах {u("рассыпался")} {y} из войска мёртвых'
        if k=='form_end':
            return f'{y} {u("убил")} {n(i,"a")}' if j else f'{x} {v("умер")}'
        if k=='form_burn':
            return f'{x} {v("исцелил")} {n(j,"a")}, сжигая деньги'
        if k=='form_challenge':
            return f'{x} {v("объявил")} охоту на {n(j,"a")}'
        if k=='leave_legion':
            evidence=self.before(e,'evidence')
            kin=self.kin(j,i,self.before(self.before(e,'identity'),'dead') or e)
            if not evidence:
                raise ValueError('unexplained desertion')
            if evidence.id in self.visible:
                return f'Ради {KIN.get(kin,kin) or n(j,"g")} {x} {v("покинул")} войско мёртвых'
            meeting=(kin+' ' if kin and j in self.cast else '')+n(j,'a',i)
            return f'Встретив среди живых {meeting}, {x} {v("покинул")} войско мёртвых'
        if k=='unbound':
            if q=='rest':
                return f'Наконец {n(j,"a")} похоронили'
            if q=='owner':
                return f'Со смертью {n(i,"g")} закончилась и посмертная служба {n(j,"g")}'
            return f'Заклятие, державшее {n(j,"a")} на службе, утратило силу'
        if k=='epic_oath':
            return f'{x} {v("переступил")} порог царства мёртвых'
        if k=='soul_return' and d.get('feat')=='underworld':
            dead=self.before(e,'dead')
            kin=self.kin(j,i,dead or e)
            target=KIN.get(kin,kin) if kin and j in self.cast else n(j,'g')
            return f'В мир живых {x} {v("вернулся")} с душой {target}'
        if k=='epic_win' and d.get('feat')!='souls':
            return f'{n(i,"d")} удалось {FEATS[d["feat"]]}'
        if k=='organ_brew':
            return f'Из добычи {x} {v("сварил")} целебное зелье'
        if k=='organ_heal':
            return f'Раны {n(j,"g")} затянулись'
        if k in TALES and k not in ('curse_pass','spellbound','birthright','drink'):
            return tale_line(self,e)[1]
        if k=='legend_origin':
            deed=self.before(e,'origin')
            if not deed or deed.id not in self.visible or not e.delta.get('win'):
                raise ValueError('song without deed')
            if deed.kind=='kill':
                return f'О победе {n(i,"g")} сложили песню'
            if deed.kind=='sacrifice':
                return f'О том, как {x} {v("спас")} {n(deed.a,"a")}, сложили песню'
            if deed.kind=='epic_fail':
                return f'Даже о неудаче {n(i,"g")} сложили песню'
            return f'Об этом подвиге {n(i,"g")} сложили песню'
        if k=='legend_stolen':
            deed=self.cite(self.j.log[d['fact']])
            pre=f'{x} {v("спел")} эту песню {n(j,"d")}.'
            if deed.kind=='kill' and deed.b and self.p[deed.b].beast:
                return pre+f' Только {n(deed.b,"a")} в ней теперь {v("убил")} {self.sex(i,"сам","сама")} {x}'
            return pre+f' Только подвиг в ней теперь {v("совершил")} {self.sex(i,"сам","сама")} {x}'
        if k=='legend_reclaimed':
            return f'От очевидца {y} {u("услышал")} песню в её первом виде'
        if k=='legend_inspire':
            return f'Услышав песню о {self.sex(j,"герое","героине")}, {x} {v("решил")} последовать примеру {n(j,"g")}'
        if k=='legend_rescue':
            self.cite(self.j.log[d['fact']])
            blow=self.before(e,'blow')
            if not blow or blow.b!=i:
                raise ValueError('unknown danger')
            return f'{n(blow.a)} едва не {self.v(blow.a,"убил")} {n(i,"a")}. От смерти {self.sex(i,"его","её")} спасла та самая песня. Её всё ещё пели'
        if k=='law_bell':
            return f'За кражу чужой славы язык {n(i,"g")} превратился в колокол'
        if k=='law_clang':
            return f'{x} {v("открыл")} рот, но вместо слов раздался звон'
        if k=='law_confess':
            audience='при всех' if e.affected else 'перед '+n(j,'i')
            return f'Лишь когда {x} {v("признался")} {audience}, что подвиг чужой, колокол умолк и голос вернулся'
        if k=='law_drag':
            days=d['days']
            if days!=2:
                raise ValueError('unfamiliar delay')
            return f'Из-за гири дорога заняла у {n(i,"g")} на два дня больше'
        if k=='law_weight':
            return f'За нарушенное слово к ноге {n(i,"g")} приросла гиря'
        if k=='law_grave':
            return f'{x} {v("оставил")} деньги на могиле {n(j,"g")}, и гиря исчезла'
        if k=='law_repay':
            return f'Стоило {n(i,"d")} отдать {n(j,"d")} {coins(d["amount"])}, как гиря рассыпалась'
        if k=='bond_promise':
            if q=='care':
                dead=self.before(e,'dead')
                kin=self.kin(j,t,dead or e)
                target=self.recipient(j,t,dead or e)
                if kin:
                    target=self.sex(t,'его ','её ')+target if dead and dead.id in self.visible else target
                if self.kin(j,i,e):
                    target=self.recipient(j,i,e)
                if dead and dead.id in self.visible:
                    return f'После гибели {n(t,"g")} {x} {v("обещал")} дать {target} {coins(d["amount"])}'
                return f'{x} {v("обещал")} дать {target} {coins(d["amount"])}'
            return f'В голодный год {x} {v("обещал")} купить хлеба для {n(j,"g")}'
        if k=='kept_word':
            return f'{x} {v("передал")} {n(j,"d")} обещанные деньги' if q=='care' else f'{x} {v("принёс")} {n(j,"d")} хлеба'
        if k=='broken_word':
            return f'Срок прошёл, а {y} так и не {u("получил")} от {n(i,"g")} '+('обещанных денег' if q=='care' else 'хлеба')
        if k=='legacy':
            rel=self.kin(j,i,e)
            parent=KIN.get(rel,rel) if rel and self.prior("kill",t,j) else n(j,'g')
            goal={'save':'вызволить из плена '+n(d.get('subject'),'a') if d.get('subject') else '',
                  'hunt':'убить '+n(t,'a'),'avenge':'отомстить '+n(t,'d'),'recover':'вернуть отнятое'}.get(q)
            return f'{x} {v("решил")} продолжить дело {parent}'+(f' — {goal}' if goal else '')
        if k=='blood_feud':
            return f'{x} {v("поклялся")} отомстить {n(j,"d")}'
        if k=='foster':
            return f'{x} {v("взял")} {n(j,"a")} под опеку'
        if k=='attachment':
            return f'{x} {v("решил")} превзойти {n(j,"a")} в своём ремесле'
        if k=='family_call':
            target=self.relative(j,i,e)
            task='вызволить '+target+' из плена' if d['purpose']=='rescue' else 'добыть еду для '+n(j,'g')
            goal=self.cite(self.j.log[d['origin_vow']]) if d.get('origin_vow') else None
            plan=PURPOSE.get(goal.why) if goal else ''
            if not plan and goal:
                plan=WISHES.get(goal.why) or FEATS.get(goal.delta.get("feat"))
            return f'{n(i,"d")} предстояло выбирать — '+(plan or 'исполнить клятву')+' или '+task
        if k=='renounce':
            return f'{x} {v("отказался")} от своей мечты ради {n(j,"g")}'
        if k in ('bequest_vow','apprentice_heir'):
            return f'{x} {v("решил")} продолжить дело {n(j,"g")}'
        return super().line(e)


def render(ed,ids,hero,cast,*,voice_type=Voice,accept=supported):
    """One card per visible event with the proof of any reference to the past."""
    if not ids or list(ids)!=sorted(set(ids)):
        raise ValueError('Empty or unordered book')
    voice=voice_type(ed,ids,hero,cast)
    seen=set()
    cards=[]
    for e in voice.events:
        voice.extra=set()
        voice.seen=seen
        if not accept(e):
            raise ValueError(('unsupported',e.kind,e.why))
        raw=voice.line(e)
        if not raw:
            raise ValueError(('empty',e.kind,e.why))
        if cards:
            prev=voice.j.log[cards[-1]['id']]
            gap=(e.day-prev.day)//360
            # Use a pronoun only for the same explicit, unambiguous subject.
            head=TOKEN.match(raw)
            if (head and head[2]=='n' and e.a in voice.cast and int(head[1])==e.a and gap<2
                    and prev.a==e.a and not raw[head.end():].startswith(" и ")
                    and cards[-1]['mentions'] and cards[-1]['mentions'][0][2]==e.a
                    and cards[-1]['mentions'][0][0]<=1+len(voice.j.roles[e.a])
                    and all(a==e.a or voice.p[a].female!=voice.p[e.a].female for _,_,a in cards[-1]['mentions'])
                    and not cards[-1]['text'].startswith(('Он ','Она '))):
                raw=voice.sex(e.a,'Он','Она')+raw[head.end():]
            if gap>=2 and not re.search(r'^(Через |За год |Когда |Спустя |Вскоре |После |Год |А |Но |И |Лишь |Так |Теперь |Даже |Узнав |Чтобы |Встретив |Получив |Убив |Вместо |Из-за |До венца |Из письма )',raw):
                comma=',' if voice_type is not Voice and raw.startswith(('Услышав ','Рассчитывая ','Считая ','Полагаясь ','Взяв ','Уверен','По приказу,','Несмотря на опасность','Уверенный ','Уверенная ')) else ''
                raw=f'{years(gap)} спустя{comma} '+raw[:1].lower()+raw[1:]
        raw=re.sub(r'\b(\d{1,2}) (года|год|лет|день|дня|дней|душ|пленённых)\b',interval,raw.strip())
        rendered=inflect(voice.j,raw,seen)
        if rendered is None:
            raise ValueError(('unknown character',e.kind,e.why))
        text,mentions=rendered
        text=re.sub(r'(?<=[.!?] )[а-яё]',lambda m:m[0].upper(),text)
        # Unstressed instrumental in -ица. Both forms have equal length, so
        # the ranges of linked names stay valid.
        text=re.sub(r'ницой\b','ницей',text)
        cards.append(dict(id=e.id,year=e.day//360+1,text=text,mentions=mentions,
                          sources=sorted({e.id,*voice.extra})))
    if len(seen)>4 or hero not in seen or len({voice.j.names[i] for i in seen})<len(seen):
        raise ValueError('cast')
    cards[0]['frame']='opening'
    cards[-1]['frame']='epilogue'
    return dict(hero=hero,hero_name=voice.j.names[hero],cards=cards,people=sorted(seen),
                plot=list(ids),closing=[ids[-1]],intro=cards[0]['text'],opening_card=True)

