"""Edit a connected set of facts for the fantasy reader. No journal mutations."""
from collections import Counter
from .threads21 import genre, NEW, BRIDGES, ACTIVE
from .prose20 import Voice,render,supported,KIN,NOM,LOSSES
from .cut20 import actors, evidence, FRICTION, COST
from .guild_reader import coins
from .forms import SHAPES
from .anatomy import GIFTS

ENDING=set("""leave_legion defy_order forced_service keep_bound rest_granted unbound
    bind_counter law_wage law_repay law_confess legend_rescue deathless_love maim
    epic_fail sealed_inside crown foster release verdict shelter kill jilted marry
    refuse_wish spare ransom harm_choice cleanse""".split())
OUTCOME=set('kill spare release capture wound crown take peril compensation shelter rob legend_rescue'.split())
SKIP={'aid','turn','join','win','old_vow','old_help','confess','blood_feud','law_drag','calculated',
      'magic_shift_unused','hero_promotion','organ_taken','organ_price','organ_graft','organ_sale',
      'relic_mark','attachment','testify','forced_service_unused','family_call','epic_step','practice'}
PREP={'arm','train','hire','recruit'}
def visible(e):
    if e.kind=='form_sign':
        return e.why in GIFTS
    if e.kind in SKIP|BRIDGES:
        return False
    if e.kind=='peril' and e.why=='ambush':
        return False
    if e.kind=='revive' and e.why=='stone':
        return True
    if e.kind=='rethink':
        return e.why in PREP
    if e.kind=='harm_choice':
        return e.why in ('beast','restrained','challenge','forget')
    return e.kind in NEW or supported(e)


def stage(ed,raw):
    # Preserve the original result id even when other facts are folded into it.
    log=ed.w.log
    raw=set(raw)
    for i in sorted(raw):
        e=log[i]
        if e.kind=='peril' and e.why=='stone' and any(e.b in (log[j].a,log[j].b) and
                log[j].kind in ACTIVE and j>i for j in raw):
            release=next((t for t in ed.j.after.get(i,()) if t.kind=='revive' and t.a==e.b and t.id<max(raw)),None)
            if not release:
                raise ValueError('missing release')
            raw.add(release.id)
    events=[log[i] for i in sorted(raw)]
    cut={e.id for e in events if visible(e)}
    battles={}
    kinds={e.kind for e in events}
    if not events or events[-1].kind not in ENDING:
        raise ValueError('provisional')
    if kinds&{'form_take','form_still'} and 'form_change' not in kinds:
        raise ValueError('missing transformation')
    if 'sealed_inside' in kinds and kinds&{'dead_rise','bind_body'}:
        raise ValueError('inaccessible body')
    if kinds&{'attachment','form_end','curse_pass','organ_graft'}:
        raise ValueError('incomplete change')
    if 'legend_origin' in kinds and any(e.kind=='kill' and ed.w.p[e.a].beast for e in events):
        raise ValueError('monster credited with a feat')
    if 'soul_return' in kinds and not any(t.kind=='maim' and t.why=='epic_oath' for t in events) and 'sealed_inside' not in kinds:
        raise ValueError('missing price')
    if 'pact' in kinds and not any(e.kind=='maim' and e.why=='pact_due' for e in events):
        raise ValueError('unpaid')
    if 'turn' in kinds and not kinds&{'marry','deny','spare'}:
        raise ValueError('unseen trust')
    if 'sacrifice' in kinds and not 'attack' in kinds:
        raise ValueError('orphan sacrifice')
    if kinds&{'cleanse','curse_pass'} and 'harm_choice' not in kinds:
        raise ValueError('unused curse')
    if 'law_strike' in kinds and 'law_wage' not in kinds:
        raise ValueError('unpaid worker')
    if kinds&{'defy_order','leave_legion'} and 'bind_price' not in kinds:
        raise ValueError('unpaid release')
    if 'dead_rise' in kinds and 'bind_struggle' not in kinds:
        raise ValueError('missing struggle')
    for e in events:
        if e.kind=='vow' and (e.why in ('grain','master') or e.why in ('family','serve','learn','rich') and not any(
                t.refs.get(e.id) in ('vow','cause','motive') and t.kind in ACTIVE for t in events)):
            cut.discard(e.id)
        if e.kind=='form_sign':
            trigger=ed.take(e,'trigger')
            if not trigger or trigger.kind!='organ_graft':
                cut.discard(e.id)
        if e.kind=='form_challenge' and any(t.kind in ('vow','attack') and
                (t.a,t.b)==(e.a,e.b) and t.id>e.id for t in events):
            cut.discard(e.id)
        if e.kind=='vault_open' and not any(t.kind in ('legend_origin','gate_open','take') and
                t.id>e.id and (t.a==e.a or e.id in t.refs) for t in events):
            cut.discard(e.id)
            cut.difference_update(t.id for t in events if t.kind=='vow' and t.why=='explore' and t.a==e.a)
        if e.kind=='vow' and e.why in ('avenge','hunt','save') and not any(
                t.kind=='attack' and t.id>e.id and t.a==e.a and t.b==e.b for t in events):
            if e.why=='avenge' and 'refuse_wish' in kinds:
                raise ValueError('unfinished vow')
            cut.discard(e.id)
        if e.kind=='vow' and e.why=='epic' and not any(t.a==e.a and t.id>e.id and
                t.kind in ('epic_win','epic_fail','soul_return','sealed_inside','attack') for t in events):
            raise ValueError('missing quest result')
        if e.kind=='natural' and any(t.kind in ('attack','kill') and t.id<e.id for t in events):
            raise ValueError('unrelated history before natural death')
        if e.kind=='peril' and e.why in ('stone','petrify') and any(
                t.a==e.b and t.id>e.id and t.kind in ACTIVE for t in events) and not kinds.intersection({'release','revive'}):
            raise ValueError('missing release')
        if e.kind=='attack':
            win=ed.child(e,'win','contest')
            if not win or win.id not in raw:
                raise ValueError('missing result')
            risk=ed.take(e,'risk')
            if not risk and e.why!='ambush':
                raise ValueError('no decision')
            helpers=[t for t in ed.graph.children(e,'contest') if t.kind in ('aid','turn')]
            outcomes=[t for t in ed.graph.children(win) if t.kind in OUTCOME and
                      t.refs[win.id] in ('result','blow','vacant') and t.id in raw]
            endings=[t for t in outcomes if t.why not in ('shield','aid')]
            main=next(iter(endings),None)
            if not main and outcomes:
                main=outcomes[0]
            if not main:
                raise ValueError('missing battle outcome')
            cut.difference_update(t.id for t in outcomes)
            report=min([main.id]+[t.id for t in outcomes if t.kind=='kill'])
            cut.add(report)
            cut.discard(win.id)
            other=[t for t in outcomes if t!=main]
            if any(t.kind=='kill' and t.why not in ('aid','shield') for t in other):
                raise ValueError('ambiguous death')
            parts=(e,win,main,helpers,other,risk)
            cut.add(e.id)
            battles[e.id]=parts
            battles[report]=parts
            if main.kind=='kill' and main.why=='hunt' and main.a==e.a and not helpers:
                cut.discard(e.id)
            # Same decision and act, unless something changed after the promise.
            for v in events:
                if v.kind=='vow' and v.a==e.a and v.why==e.why and v.id<e.id and not any(
                        t.kind in ('pact','rethink','join','attack','maim','capture') and
                        v.id<t.id<e.id for t in events):
                    cut.discard(v.id)
                if v.kind=='wish' and v.a==e.a and v.why in ('glory','rich','relic','rule'):
                    if v.why in ('glory','rich') and v.why!=e.delta.get('goal'):
                        raise ValueError('loose wish')
                if v.kind=='sacrifice' and win.id in v.refs:
                    cut.discard(v.id)
                if v.kind=='shelter' and v.refs.get(main.id)=='result':
                    cut.discard(v.id)
            raw.update(t.id for t in helpers)
            if risk:
                raw.add(risk.id)
            raw.update(p for p,k in e.refs.items() if k in ('activity','bounty'))
        if e.kind=='news' and e.why=='witness' and any(i in cut and log[i].kind=='kill' for i in e.refs):
            # Keep the witness if it transfers the point of view.
            if not any(t.kind in ('attack','vow','petition') and t.a==e.a and e.id<t.id for t in events):
                cut.discard(e.id)
        if e.kind=='judgement' and any(t.kind in ('kill','spare','compensation','verdict') and e.id in t.refs for t in events):
            cut.discard(e.id)
        if e.kind=='letter' and e.why=='witness':
            cut.discard(e.id)
        if e.kind=='maim' and e.delta['trouble']=='memory' and 'harm_choice' not in kinds:
            raise ValueError('unidentified loss')
        if e.kind=='maim' and e.why=='bind_price':
            cut.discard(e.id)
        if e.kind=='maim' and e.why not in ('bind_price','epic_oath','pact_due','ash_trial') and e==events[-1]:
            raise ValueError('no use of loss')
        if e.kind in ('magic_work','magic_forge','magic_shift'):
            if any(t.kind in ('magic_work','magic_forge','magic_shift') and t.id>e.id and
                    (t.b,t.c,t.why)==(e.b,e.c,e.why) for t in events):
                cut.discard(e.id)
        if e.kind=='unbound' and e.why!='rest' and 'soul_return' not in kinds:
            raise ValueError('unseen death')
        if e.kind=='epic_win' and 'soul_return' in kinds:
            cut.discard(e.id)
        if e.kind=='law_confess' and 'legend_stolen' not in kinds:
            raise ValueError('no deed')
        if e.kind=='rethink' and not any(t.kind=='attack' and e.id in t.refs and
                                             e.delta.get('target')==t.b for t in events):
            cut.discard(e.id)
    ids=sorted(cut)
    if not 6<=len(ids)<=12 or len(battles)>4:
        raise ValueError('size')
    if ids[-1]!=events[-1].id:
        raise ValueError('lost end')
    return ids,battles,sorted(raw)


class Voice21(Voice):
    def v(self,i,s):
        if s=='помог' and self.p[i].female:
            return 'помогла'
        return super().v(i,s)

    def line(self,e):
        from .phrases21 import intent,battle,compact
        self.e=e
        a,b,c,k,q,d=e.a,e.b,e.c,e.kind,e.why,e.delta
        n,v=self.name,self.v
        if e.id in self.fights:
            attack,win,outcome,helpers,other,risk=self.fights[e.id]
            for t in [attack,win,outcome,risk,*helpers,*other]:
                self.cite(t)
            if e==attack:
                return intent(self,attack,risk,helpers)
            if attack.id not in self.visible:
                return compact(self,attack,win,outcome)
            if outcome.why=='shield' and outcome.kind=='kill':
                s=self.cite(self.ed.child(win,'sacrifice','battle'))
                if not s or s.b!=b:
                    raise ValueError('no sacrifice')
                from .phrases21 import _victory
                won=_victory(self,attack,win,outcome,False)
                return won+f'. {n(b)} {v(b,"закрыл")} собой {n(s.a,"a")} и {v(b,"погиб")}. {n(s.a)} {v(s.a,"выжил")}'
            text=battle(self,attack,win,outcome,[*helpers,*other])
            for t in other:
                if t.kind=='kill':
                    text+=f'. В том же бою {v(t.b,"погиб")} и {n(t.b)}'
            if risk and risk.delta['expected']<.4 and win.a==attack.b and win.delta['probability']>.6:
                subject=attack.a
                lead=(f'С подмогой {n(subject)} всё же {v(subject,"получил")} перевес' if risk.delta.get('support') and any(t.b==subject and t.kind=='aid' for t in helpers)
                      else f'Силы оказались на стороне {n(subject,"g")}')
                text=lead+'. '+text[:1].upper()+text[1:]
            elif risk and risk.delta['expected']>=.65 and win.a==attack.a and win.delta['probability']<.4:
                text=f'На деле перевес был у {n(attack.b,"g")}. '+text[:1].upper()+text[1:]
            if attack.why in ('revolt','claim','rule'):
                throne=next((t for t in self.j.after.get(win.id,()) if t.kind=='crown'
                             and t.refs[win.id]=='vacant'),None)
                if throne and throne.id not in self.visible and throne.a==win.a:
                    self.cite(throne)
                    text+=f'. Престол {self.sex(win.a,"занял","заняла")} {n(win.a)}'
            return text
        if k=='recoil' and d.get('relation')=='friend':
            return f'{n(b)} {v(b,"отшатнулся")} в ужасе. В мертвеце {self.sex(b,"он","она")} {v(b,"узнал")} {self.sex(a,"старого друга","старую подругу")} — {n(a,"a")}'
        if k=='recognition' and d.get('relation')=='grateful':
            memory=self.before(e,'evidence')
            if memory and memory.kind in ('magic_work','magic_shift','magic_forge') and memory.id not in self.visible:
                return f'{n(b)} {v(b,"вспомнил")}, как однажды {n(a)} {self.sex(a,"помог","помогла")} {self.sex(b,"ему","ей")}'
            if memory and memory.kind!='aid':
                return f'{n(b)} {v(b,"вспомнил")}, как {n(a)} {self.sex(a,"помог","помогла")} {self.sex(b,"ему","ей")}'
        if k=='form_sign':
            graft=self.before(e,'trigger')
            if graft.kind!='organ_graft' or graft.a!=a:
                raise ValueError('undocumented graft')
            return f'{n(a,"d")} пересадили {GIFTS[q].name}. Вскоре у {n(a,"g")} {SHAPES[q].sign}'
        if k=='ransom' and c and c!=a and d.get('paid'):
            kin=self.kin(c,a,e)
            if kin:
                return f'{n(a)} {v(a,"выкупил")} из плена {self.relative(c,a,e)} за {coins(d["paid"])}'
        if k=='form_change':
            return f'{n(a)} {v(a,"обернулся")} {SHAPES[q].title}'
        if k=='form_take':
            return f'{n(a)} {v(a,"отобрал")} у {n(b,"g")} {coins(d["stolen"])}'
        if k=='form_still':
            return (f'{n(a)} {v(a,"обратил")} {n(b,"a")} в камень на полгода' if q=='basilisk'
                    else f'{n(a)} {v(a,"опутал")} {n(b,"a")} паутиной')
        if k in ('letter','news') and q!='witness':
            fact=self.before(e,'report')
            if fact and fact.kind=='peril' and fact.why=='stone':
                via='Из письма ' if q=='letter' else ''
                return f'{via}{n(a)} {v(a,"узнал")}, что василиск обратил в камень {self.relative(c,a,e)}'
        if k=='revive' and q=='stone':
            return f'Камень ожил. К {n(a,"d")} вернулся человеческий облик'
        if k=='old_enemy':
            source=self.before(e,'identity')
            past=source.delta.get('past',{}) if source else {}
            if past.get('spouse')==b:
                relation=self.sex(b,'мужа','жену')
                return f'Даже после смерти {n(a)} {v(a,"узнал")} {relation} — {n(b,"a")}'
        if k=='deny' and q=='family':
            marriage=self.j.weddings.get(tuple(sorted((a,b))))
            if marriage and e.id<marriage.id<self.events[-1].id and marriage.id not in self.visible:
                self.cite(marriage)
                return super().line(e)+f'. Позднее {n(a)} и {n(b)} всё же поженились'
        if k=='vow' and q=='hunt':
            return f'{n(a)} {v(a,"поклялся")} убить {n(b,"a")}'
        if k=='news' and q=='rumor' and d.get('true') and d.get('belief') and d['true']!=d['belief']:
            return super().line(e).replace('дошёл слух','дошёл ложный слух')
        if k=='news' and q=='witness':
            fact=self.before(e,'report')
            if fact and fact.id in self.visible and fact.kind=='kill':
                role=self.kin(a,fact.b,fact)
                if not role:
                    raise ValueError('unknown witness')
                return f'{NOM[role]} {n(fact.b,"g")}, {n(a)}, {self.sex(a,"сам","сама")} {v(a,"видел")} гибель {KIN.get(self.kin(fact.b,a,fact),self.kin(fact.b,a,fact))}'
        if k=='rethink':
            risk=self.before(e,'risk')
            forecast=self.before(e,'forecast')
            enemy=d['target']
            why=f'{n(a)} {v(a,"решил")}, что {n(enemy,"a")} пока не одолеть'
            if risk and risk.why=='rob' and enemy not in self.cast:
                why=f'{n(a)} {v(a,"отложил")} ограбление'
            last=self.before(risk,'preparation') if risk and forecast else None
            if last and last.kind=='rethink' and last.why=='work':
                wage=next((t for t in self.ed.j.after.get(last.id,()) if t.kind=='work' and t.a==a),None)
                if wage and wage.id<e.id:
                    self.cite(wage)
                    why=f'{n(a)} {v(a,"заработал")} {coins(wage.delta["gain"])}'
            elif last and last.kind=='rethink' and last.why in ('arm','train') and last.why!=q:
                action=v(a,'улучшил')+' оружие' if last.why=='arm' else self.sex(a,'прошёл','прошла')+' обучение'
                why=f'{n(a)} {action}, но по-прежнему {v(a,"сомневался")} в победе'
            elif forecast and forecast.delta['revised']:
                why=f'{n(a)} {v(a,"изменил")} план'
            elif forecast and forecast.delta['alternatives']>1 and q in ('train','arm'):
                why=f'{n(a)} {v(a,"отложил")} схватку с {n(enemy,"i")}'
            link=', и ' if ', что ' in why else ' и '
            if q=='train':
                return why+link+f'{v(a,"пошёл")} учиться у {n(b,"g")}'
            if q=='arm':
                smith=n(b,"a")
                if b not in self.cast and self.j.roles[enemy]==self.j.roles[b]:
                    smith=self.sex(b,'другого ','другую ')+smith
                return why+link+f'{v(a,"попросил")} {smith} улучшить оружие'
            if q=='hire':
                return why+link+f'{v(a,"нанял")} {n(b,"a")}'
            if q=='recruit':
                return why+link+f'{v(a,"позвал")} с собой {n(b,"a")}'
        if k=='bind_struggle':
            if q=='legion':
                return f'При виде {n(c,"g")} {n(a)} {v(a,"попытался")} вырваться из войска мёртвых'
            master='себе' if b==c else n(c,"d")
            return f'{n(b)} {v(b,"приказал")} {n(a,"d")} служить {master}. {n(a)} {v(a,"попытался")} воспротивиться'
        if k=='bind_counter':
            if d['held']:
                return f'Но воля {n(a,"g")} оказалась сильнее. {n(b)} {v(b,"остался")} во власти заклятия'
            return f'{n(a)} {v(a,"попытался")} удержать {n(b,"a")} силой заклятия'
        if k=='bind_price':
            if q=='bargain':
                return f'За свободу {n(b,"g")} {n(a)} {v(a,"отдал")} {n(c,"d")} {coins(d["paid"])}'
            if q=='sacrifice':
                return f'Чтобы разорвать заклятие, {n(a)} {v(a,"пожертвовал")} тем, что нельзя вернуть. Платой за свободу {n(b,"g")} {self.sex(a,"он","она")} {v(a,"отдал")} {LOSSES[d["loss"]].price}'
            return f'Ради {n(b,"g")} {n(a)} {v(a,"уничтожил")} реликвию «{d["title"]}»'
        if k=='leave_legion':
            return f'Чары пали. {n(a)} {v(a,"покинул")} войско мёртвых'
        if k=='wolf_answer':
            if q=='guard':
                return f'{n(a)} {v(a,"решил")} в следующее полнолуние не спускать глаз с {n(b,"g")}'
            return f'За ночное нападение {n(a)} {v(a,"решил")} отомстить {n(b,"d")}'
        if k=='harm_choice' and q=='beast':
            return f'В полнолуние {n(a)} {v(a,"обернулся")} волком и {v(a,"напал")} на {n(b,"a")}'
        if k=='harm_choice' and q=='restrained':
            return f'В следующее полнолуние {n(b)} {v(b,"удержал")} оборотня. На этот раз никто не пострадал'
        return super().line(e)


def compose(ed,raw):
    ids,fights,proof=stage(ed,raw)
    w=ed.w
    events=[w.log[i] for i in ids]
    kinds={t.kind for t in events}
    if genre(w.log,w.p,ids)!='fantasy':
        raise ValueError('ordinary')
    if events[0].kind in {'rethink','maim','news','release','letter','old_enemy','law_strike',
                           'recognition','recoil','unbound','ransom','bind_struggle','soul_return',
                           'capture','kill','wound','legend_origin','ask_rest','reject_aid'}:
        # An entire one-hit hunt is allowed to open a story.
        if events[0].id not in fights:
            raise ValueError('missing start')
    if events[-1].kind not in ENDING:
        raise ValueError('unresolved')
    if len({t.b for t in events if t.kind=='kill' and w.p[t.b].beast})>len(
            {w.p[t.b].beast for t in events if t.kind=='kill' and w.p[t.b].beast}):
        raise ValueError('indistinguishable foes')
    if events[-1].kind=='crown' and not any(t.why in ('revolt','rule','claim') for t in events[:-1]):
        raise ValueError('unsignalled succession')
    if events[-1].kind=='law_repay' and sum(t.kind=='kill' for t in events)>=2:
        raise ValueError('lesser ending')
    if 'hex' in kinds and 'harm_choice' not in kinds:
        raise ValueError('curse without consequence')
    if 'sacrifice' in kinds or 'judgement' in kinds and 'attack' not in kinds:
        raise ValueError('lost combat')
    if events[-1].kind in {'kill','spare','release'} and not kinds&{'wolf_answer','rethink','peril','sacrifice','vow','pact','news'}:
        raise ValueError('weak outcome')
    if 'ask_rest' in kinds and not kinds&{'law_wage','village_plea','deathless_love','old_enemy','reject_aid'}:
        raise ValueError('unchallenged')
    if any(t.kind in ('kill','capture','release','wound','spare') and
               any(w.log[j].kind=='win' for j in t.refs) and t.id not in fights for t in events):
        raise ValueError('missing attack')
    if 'bind_body' in kinds and not kinds&{'law_wage','ask_rest','soul_return','bind_struggle','deathless_love'}:
        raise ValueError('idle magic')
    if 'law_confess' in kinds and not kinds.issuperset({'legend_origin','legend_stolen','law_bell'}):
        raise ValueError('incomplete legend')
    if 'epic_fail' in kinds and not kinds&{'sacrifice','kill','harm_choice','attack','refuse_wish'}:
        raise ValueError('brief quest')
    if 'maim' in kinds and any(t.kind=='maim' and t.why=='epic_oath' for t in events) and not 'soul_return' in kinds:
        raise ValueError('absent soul')
    if 'spellbound' in kinds and ('deny' in kinds or 'runaway' in kinds or not kinds&{'marry','defy'}):
        raise ValueError('unanswered')
    if any(t.kind=='pact' for t in events) and not any('pact' in win.refs.values() for _,win,*_ in fights.values()):
        raise ValueError('unused power')
    if sum(t.kind in ('magic_shift','magic_work','magic_forge') for t in events)>2:
        raise ValueError('repeated work')
    if sum(t.kind=='law_strike' for t in events)>1 or sum(t.kind=='rethink' for t in events)>1:
        raise ValueError('repeated choice')
    def human(e):
        result=actors(e)
        if e.kind in ('rethink','legend_origin','pact','epic_oath','vow','epic_fail','epic_win'):
            result={e.a}
        return sorted(z for z in result if z in w.p and not w.p[z].beast)
    freq=Counter(z for t in events for z in human(t))
    if len(freq)>4 or len(freq)<2:
        raise ValueError('cast')
    principals=set().union(*(human(e) for e in events[-2:]))
    hero=next((z for z,_ in freq.most_common() if z in principals),freq.most_common(1)[0][0])
    cast=list(freq)
    for e in events:
        if e.kind=='attack':
            for death in fights[e.id][4]:
                if death.kind=='kill' and death.b not in cast and not w.p[death.b].beast and len(cast)<4:
                    cast.append(death.b)
            for helper in fights[e.id][3]:
                if helper.a not in cast and not w.p[helper.a].beast and len(cast)<4:
                    cast.append(helper.a)
            patron=e.delta.get('patron')
            if e.why=='hunt' and patron and patron not in cast and len(cast)<4:
                cast.append(patron)
    if len(set(ed.j.names[z] for z in cast))!=len(cast):
        raise ValueError('duplicate name')
    def make_voice(*args):
        voice=Voice21(*args)
        voice.fights=fights
        return voice
    row=render(ed,ids,hero,cast,voice_type=make_voice,accept=visible)
    if len({c['text'] for c in row['cards']})!=len(ids):
        raise ValueError('duplicate card')
    proof=sorted(set(proof).union(*(c['sources'] for c in row['cards'])))
    anc,edges=evidence(w.log,proof)
    root=set(anc[ids[-1]])|{ids[-1]}
    if not root.intersection(ids[:2]) or len(root.intersection(ids))<3:
        raise ValueError('detached')
    if any(i not in root and not anc[i].intersection(root) for i in ids):
        raise ValueError('detour')
    active=[t for t in events[:-1] if t.kind in ACTIVE]
    if not active:
        raise ValueError('passive')
    resistance=[t for t in events if t.kind in FRICTION|{'natural','bind_counter','bind_struggle','law_bell','deny'}]
    if not resistance:
        raise ValueError('no stakes')
    choice=next((t for t in active if t.a==hero),active[0])
    end=events[-1]
    resolution=end.kind
    if end.kind=='maim':
        resolution+='/'+end.why
    turn=next((t for t in reversed(events[1:-1]) if t.kind in COST|ACTIVE),events[-2])
    roles=dict(goal=active[0].id,choice=choice.id,obstacle=resistance[0].id,
               cost=resistance[-1].id,turn=turn.id,ending=ids[-2],epilogue=end.id)
    row.update(seed=w.seed,actions=[t.kind for t in events],verbs=[t.kind+'/'+t.why for t in events],
               troubles=sorted({t.delta['trouble'] for t in events if 'trouble' in t.delta}),
               motif='/'.join(t.kind for t in events),proof=proof,anchor=end.id,resolution=resolution,
               roles=roles,edges=edges,measurements={'actions':sum(t.a==hero for t in active),
                    'opposition':len(resistance),'return':int(bool(anc[end.id].intersection(ids[:len(ids)//2])))})
    return row

