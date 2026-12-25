"""Russian phrases for individual journal operations, shared by both searches."""
from .read234 import ref,coins,SHAPES,GIFTS,LOSSES
from .wonder_data233 import GOALS
from .russian import form

CREATURES={'herd':'единорог','spider':'гигантский паук','basilisk':'василиск',
           'firebird':'жар-птица','hoard':'дракон','wood_spirit':'леший',
           'troll':'тролль','ghoul':'упырь','guardian':'фея','spirit':'джинн'}
ORGANS={'spider':'железу','firebird':'сердце','troll':'костный мозг',
        'basilisk':'глаз','hoard':'сердце'}
BUYS={'fodder':'корм для зверей','cane':'трость','chain':'цепь','amulet':'амулет',
      'scribe':'услуги писца','lens':'увеличительное стекло','slate':'дощечку для письма'}
TRADES={'trade':'торговать','food':'готовить еду','guard':'нести караул','letters':'переписывать книги'}
def times(n):
    return str(n)+(' раза' if n%10 in (2,3,4) and n%100 not in (12,13,14) else ' раз')

class Voice:
    def v(self,i,word):
        if word in ('погиб','рос','смог','принёс','взялся','поклялся','нашёл','отвёл','ушёл','привёл','пошёл','спас','вышел','шёл'):
            female={'погиб':'погибла','рос':'росла','смог':'смогла','принёс':'принесла',
                    'взялся':'взялась','поклялся':'поклялась','нашёл':'нашла','отвёл':'отвела',
                    'ушёл':'ушла','привёл':'привела','пошёл':'пошла','спас':'спасла',
                    'вышел':'вышла','шёл':'шла'}
            return self.sex(i,word,female[word])
        return super().v(i,word)
    def beast(self,i,c='n',key=None):
        kind=key or self.p[i].beast
        if kind=='spider' and c!='n':
            return {'g':'гигантского паука','a':'гигантского паука','d':'гигантскому пауку','i':'гигантским пауком'}[c]
        return form(CREATURES.get(kind,'зверь'),c)
    def name(self,i,c='n',job=False):
        if self.p[i].beast:return self.beast(i,c)
        return self.who(i,c) if job else self.n(i,c)
    def series(self,e):
        return [t for t in self.groups[e.kind,e.why] if t.a==e.a and t.delta.get('source')==e.delta.get('source')]
    def describe(self,e):
        k,y,a,b,c,d=e.kind,e.why,e.a,e.b,e.c,e.delta
        h=self.hero
        say,v,n,p=self.card,self.v,self.n,self.person
        who=self.who
        r=self.r
        if k in ('peril','hex','harm_choice','harm_effect','cleanse','curse_pass','wolf_answer','redirect','settle','revive'):
            return self.trouble(e)
        if k in ('attack','kill','spare','capture','release','wound','judgement','turn','news','form_life','free','aid'):
            return self.conflict(e)
        if k in ('legend_origin','legend_told','legend_stolen','legend_lives','legend_rescue','law_bell','law_clang','law_confess'):
            return self.song(e)
        if k in ('vow','gate_open','fiend','cursed_land','vault_open','descent','epic_win','epic_step','epic_oath','epic_call','egg_found','egg_feed','egg_hatch','magic_work','epic_pay','sealed_inside','hold_pass','refugees','ash_trial','arrive'):
            return self.deed(e)
        if k=='drink':
            say(f'{who(a)} {v(a,"купил")} за {coins(d["paid"])} приворотное зелье и {v(a,"выпил")} его')
        if k=='spellbound':
            say(f'Под действием зелья {n(a)} {v(a,"влюбился")} в {who(b,"a")}')
        if k=='deny' and y=='family':
            say(f'{n(a)} {v(a,"предложил")} {n(b,"d")} пожениться. {n(b)} {v(b,"отказался")}')
        if k=='marry':
            if self.z.kind=='form_mercy' and self.z.b==b:
                hurt=self.follow(e,'jilted')
                say(f'{n(b)} {self.sex(b,"женился на другой","вышла за другого")}. {n(h)} {v(h,"возненавидел")} соперника' if hurt and hurt.a==h else f'{n(b)} {self.sex(b,"женился на другой","вышла за другого")}',hurt)
            elif h in (a,b):
                j=b if h==a else a
                say(who(h)+' '+self.sex(h,'взял в жёны ','вышла замуж за ')+n(j,'a'),weight=4)
        if k=='pact':
            say(f'{n(a)} {v(a,"заключил")} сделку с дьяволом. В обмен на силу пришлось пообещать ему {d["price_name"]}')
        if k=='pact_due':
            loss=self.follow(e,'maim')
            if loss:
                say(f'Настал срок платить. Дьявол забрал у {n(a,"g")} '+LOSSES[loss.delta['loss']].price,loss)
        if k=='reckoning' and d['status']=='quit':
            response=self.link(e,'result')
            if response and response.kind=='rethink':
                risk=self.link(response,'risk')
                if risk and not risk.delta['accept']:
                    say(f'{n(a)} {v(a,"оценил")} свои шансы в {round(risk.delta["expected"]*100)}% и {v(a,"отказался")} от новой попытки',response,risk)
        if k=='restore':
            amount=d['paid']
            say(f'Джинн вернул {n(a,"d")} {LOSSES[d["loss"]].price}. В уплату ушли '+('все сбережения — ' if d['after'][0]==0 else '')+coins(amount))
        if k=='organ_taken' and a==h:
            say(f'{n(a)} {v(a,"забрал")} у {self.beast(b,"g")} {ORGANS[d["species"]]}',weight=4)
        if k=='organ_sale' and b==h:
            say(f'{n(b)} {v(b,"купил")} {GIFTS[d["species"]].name} за {coins(d["paid"])}')
        if k=='organ_graft' and a==h:
            name=who(b) if b in self.cast else 'Целительница' if self.p[b].female else 'Целитель'
            say(f'{name} {v(b,"пересадил")} {n(a,"d")} {GIFTS[d["species"]].name}')
        if k=='maim' and a==h and d.get('origin_type')=='graft':
            say('После операции '+n(a)+' '+v(a,'потерял')+' '+LOSSES[d['loss']].price,weight=6)
        if k=='form_sign' and a==h and y in GIFTS:
            say('Вместо глаз '+n(a)+' '+v(a,'увидел')+' в зеркале два блестящих камня' if y=='basilisk' else f'У {n(a,"g")} {SHAPES[y].sign}',weight=4)
        if k=='form_change' and a==h and y in GIFTS:
            say(f'{n(a)} {v(a,"превратился")} в {self.beast(a,"a",y)}',weight=11)
        if k=='form_still' and (a==h or b==h):
            sequence=[t for t in self.series(e) if t.b==b]
            if e not in (sequence[0],sequence[-1]):return
            actor=n(a) if a==h else self.beast(a,key=y)
            target=who(b,'a') if b==h else n(b,'a')
            again=' снова' if sequence[0]!=e else ''
            if e!=sequence[0]:
                say(n(a)+' снова '+v(a,'поймал')+' '+target+' в паутину' if y=='spider' else n(a)+' снова '+v(a,'обратил')+' '+target+' в камень')
            elif y=='spider':
                say(f'{actor}{again} '+(v(a,'опутал') if a==h else 'опутал')+f' паутиной {target}')
            else:
                say(f'{actor}{again} '+(v(a,'обратил') if a==h else 'обратил')+f' {target} в камень')
        if k=='form_challenge' and e==self.series(e)[0]:
            say(f'{n(a)} {v(a,"объявил")} охоту на '+(n(b,'a') if b==h else self.beast(b,'a',y)))
        if k=='form_mercy':
            
            if d['relation']=='beloved':say('Но даже в этом обличье '+n(a)+' '+v(a,'узнал')+' '+n(b,'a')+' и не '+v(a,'тронул')+' '+self.sex(b,'его','её'))
            else:say(f'{n(a)} {v(a,"узнал")} '+p(b,a,'a')+' и не '+v(a,'тронул')+' '+self.sex(b,'его','её'))
        if k=='form_burn' and a==h:
            burn=self.sex(a,'сжёг','сожгла')
            if e==self.series(e)[0]:
                say('В новом обличье '+n(a)+' '+v(a,'смог')+' исцелить '+n(b,'a')+', спалив '+coins(d['cost']),self.link(e,'proof'))
            else:
                say('Чтобы вылечить '+n(b,'a')+', '+n(a)+' '+burn+' ещё '+coins(d['cost'])+'. Раны затянулись',self.link(e,'proof'))
        if k=='recognition' and d.get('relation')=='friend' and a==h:
            say(n(b)+' и '+n(a)+' теперь были друзьями',weight=4)
        if k=='remembered_aid':
            if y=='stone':
                say(f'{n(a)} {v(a,"заплатил")} целителю {coins(d["paid"])}, и {n(b)} снова {v(b,"стал")} человеком')
            elif y=='hex' and r.kind=='hex':
                say(f'{n(a)} {v(a,"заплатил")} за снятие чар с {n(b,"g")} {coins(d["paid"])}')
        if k=='recoil' and b==h:
            if e==self.series(e)[0]:say(f'{n(h)} {v(h,"испугался")} того, кого недавно спас',weight=4)
        if k=='reject_aid' and b==h:
            again=' снова' if e!=self.series(e)[0] else ''
            say('Из-за этого страха '+n(a)+' так и не '+v(a,'выковал')+' оружие для '+n(b,'g') if not again else 'И снова '+n(b)+' побоялся принять помощь '+n(a,'g'),self.link(e,'evidence'))


    def trouble(self,e):
        k,y,a,b,d=e.kind,e.why,e.a,e.b,e.delta
        say,v,n,p=self.card,self.v,self.n,self.person
        h,r=self.hero,self.r
        seq=self.series(e)
        code=d.get('trouble')
        if k=='peril':
            if b not in (h,r.a,r.b):return
            if y=='stone':
                hits=[t for t in seq if t.b==b]
                if e not in hits[:1]:return
                again=' вновь' if e!=hits[0] else ''
                say('Василиск'+again+' обратил в камень '+self.who(b,'a'))
            if y=='sleep' and b==h:
                say(f'{self.beast(a)} усыпил в дороге {self.who(b,"a")} на '+str(d['days'])+(' дня' if d['days'] in (2,3,4) else ' дней'))
        if k=='revive':
            source=self.link(e,'release')
            revivals=self.series(e)
            if not source or source.why!='herd' or e!=revivals[0]:return
            say('Единорог расколдовал '+n(a,'a')+'. Камень снова стал плотью',source)
            if len(revivals)>1:
                rest=revivals[1:]
                cells=[self.link(t,'curse') for t in rest]
                say('К тому времени василиск успел ещё '+times(len(rest))+' обратить '+n(a,'a')+' в камень. И каждый раз единороги снимали эти чары',*rest,*cells,at=rest[-1])
        if k=='hex':
            if e!=r and a not in (h,r.b):return
            if e!=r and r.kind=='pact':return
            text={'ashes':'Паук оставил проклятие. Каждую зиму у '+n(a,'g')+' должна была сгорать половина сбережений',
                  'third':'Паук проклял '+n(a,'a')+'. Теперь '+self.sex(a,'он','она')+' не '+self.sex(a,'мог','могла')+' отказать тому, кто просил трижды',
                  'threshold':'При новой встрече василиск проклял его. Без приглашения '+n(a)+' не '+self.sex(a,'мог','могла')+' войти в чужой дом',
                  'herd':'Звери теперь шли за '+n(a,'i')+', куда бы '+self.sex(a,'он','она')+' ни '+v(a,'шёл'),
                  'guest':'Чары обязывали '+self.who(a,'a')+' каждый месяц кормить первого встречного',
                  'hiccup':n(a)+' с тех пор без конца '+v(a,'икал')+'. Икота не давала петь',
                  'debt':'Пока у '+n(a,'g')+' оставался хоть один долг, смерть не могла забрать '+self.sex(a,'его','её'),
                  'moon':'При полной луне '+n(a)+' '+v(a,'превращался')+' в волка, а наутро ничего не '+v(a,'помнил'),
                  'echo':'Теперь друзья слышали оскорбление в каждом приветствии '+n(a,'g'),
                  'liar':'На '+n(a,'a')+' легло новое проклятие. Теперь каждое его слово было ложью'}.get(code)
            if text:say(text,self.link(e,'cause'))
        if k=='harm_choice':
            if y=='gift':
                if code=='guest':
                    again='И в следующий раз первой попалась '+n(b) if self.p[b].female else 'И в следующий раз первым попался '+n(b)
                    if e==seq[0]:say('Первой на пути '+n(a,'g')+' оказалась '+self.who(b)+'. '+n(a)+' '+v(a,'дал')+' '+self.sex(b,'ему','ей')+' монету на еду')
                    elif e==seq[1] and seq[0].b==b:say(again+'. Ещё одна монета досталась '+self.sex(b,'ему','ей'))
                elif code=='ashes':
                    amount=d['before'][0]-d['after'][0]
                    say(f'{n(a)} {v(a,"отдал")} '+p(b,a,'d')+' '+coins(amount)+' — половину всего, что у '+self.sex(a,'него','неё')+' было')
            if y=='buy' and d['item']=='cane' and a==h:
                say(f'{n(a)} {v(a,"заплатил")} {coins(d["paid"])} за '+BUYS[d['item']],weight=4)
            if y=='stay' and e in (seq[0],seq[-1]):
                redirect=self.follow(e,'redirect')
                if redirect:
                    goal=GOALS[redirect.delta['former']]
                    say(f'{n(a)} {v(a,"хотел")} {goal}, но там, куда надо было ехать, некому было его пригласить. Пришлось остаться дома')
                elif e==seq[-1]:
                    say('Чары ещё '+times(len(seq)-1)+' не пустили '+n(a,'a')+' в дорогу',*seq[1:])
            if y=='follow':
                if e!=seq[0] and e!=seq[-1]:return
                if e==seq[0]:say('Первым за '+n(a,'i')+' увязался единорог')
                elif len(seq)>1:
                    before=[t for t in seq if t.id<e.id]
                    count=len({t.b for t in seq})
                    mid=next((t for t in before if len({j.b for j in before if j.id<=t.id})==count),None)
                    if mid:
                        say('Теперь по следам '+n(a,'g')+' ходили уже '+{2:'два единорога',3:'три единорога',4:'четыре единорога'}.get(count,str(count)+' единорогов'),*before,at=mid)
                    say('И после этого единороги продолжали идти за '+n(a,'i'),*seq[-2:])
            if y=='consent':
                same=[t for t in seq if t.b==b]
                asks=[t for t in self.groups['harm_effect','ask'] if t.b==b and t.id<=same[-1].id]
                if e==same[0] and len(asks)>=3:
                    say(p(b,a)+' '+n(b)+' '+v(b,'попросил')+' у '+n(a,'g')+' денег',at=asks[0])
                    say('На третью просьбу '+n(a)+' '+v(a,'отдал')+' '+self.sex(b,'ему','ей')+' монету',*asks[:3])
                elif e==same[-1]:
                    say('Всего '+n(b)+' '+v(b,'попросил')+' денег '+times(len(asks))+' и '+v(b,'получил')+' '+coins(len(same)),*asks,*same)
            if y=='restrained':
                say('В следующее полнолуние '+n(a)+' вновь стал волком. '+n(b)+' '+v(b,'удержал')+' '+self.sex(a,'его','её'))
            if y=='beast':
                hits=[t for t in seq if t.b==b]
                if e==hits[0]:
                    if e.id<r.id:say(f'В полнолуние {self.who(a)} '+self.sex(a,'обернулся','обернулась')+' волком и '+v(a,'напал')+' на '+self.who(b,'a'))
                    else:say('Теперь на '+n(b,'a')+' '+v(a,'напал')+' '+self.sex(a,'сам','сама')+' '+p(a,b))
                if e==hits[-1] and len(hits)>1:say('Но и после расплаты '+n(a)+' ещё '+times(len(hits)-1)+' '+v(a,'нападал')+' на '+p(b,a,'a')+' в полнолуние',*hits[1:])
            if y=='borrow':
                say(f'{n(a)} {v(a,"занял")} у {n(b,"g")} {coins(d["after"][1]-d["before"][1])}. Вернуть предстояло '+coins(d['owed']))
            if y=='silent':
                attempts=[t for t in seq if not ref(self.link(t,'response'),'cause')]
                if e==attempts[0]:say(f'{n(a)} {v(a,"попытался")} спеть для {n(b,"g")}, но не '+v(a,'смог'))
                elif e==attempts[-1]:
                    say(f'{n(a)} так и не '+v(a,'смог')+' спеть ни для одного из '+str(len({t.b for t in attempts}))+' слушателей',*attempts)
            if y=='miss_work' and e==seq[-1]:
                say('Из-за икоты '+n(a)+' '+times(len(seq))+' '+v(a,'пропустил')+' работу',*seq)
            if y=='rest' and e==seq[-1] and code=='sleep':
                say('Без сна '+n(a)+' '+v(a,'выбился')+' из сил. Пришлось '+times(len(seq))+' прерывать дела ради отдыха',*seq)
            if y=='helper' and a==h and code=='sleep':
                say(f'{n(a)} {v(a,"нанял")} '+self.sex(b,'помощника','помощницу')+' за '+coins(d['before'][0]-d['after'][0]))
            if y=='retrain':
                say(f'{n(a)} {v(a,"оставил")} прежнее ремесло и {v(a,"начал")} '+TRADES[d['trade']])
        if k=='harm_effect' and y=='reprieve':
            blow=self.link(self.link(e,'response'),'cause')
            say(n(blow.a)+' '+v(blow.a,'победил')+'. '+n(a)+' '+self.sex(a,'остался жив','осталась жива')+' лишь потому, что ещё не '+v(a,'вернул')+' долг',blow,self.link(e,'response'))
        if k=='settle' and a==h:
            say(f'{n(a)} {v(a,"вернул")} {n(b,"d")} все {coins(d["paid"])}. Этот долг больше не защищал '+self.sex(a,'его','её'))
        if k=='redirect':
            say(f'{n(a)} {v(a,"отказался")} от прежнего замысла и {v(a,"решил")} '+GOALS[y])
        if k=='curse_pass':
            say(f'Вместе с победой {n(a,"d")} досталось и проклятие '+n(b,'g'))
        if k=='wolf_answer' and y=='guard':
            say(p(a,b)+' '+n(a)+' '+v(a,'решил')+' стеречь оборотня в следующее полнолуние')
        if k=='cleanse' and a==h:
            work=self.link(e,'work')
            cause=next((self.L[i] for i,j in e.refs.items() if j=='cause' and self.L[i].kind=='epic_oath'),None)
            if work:say('А снял'+self.sex(b,'','а')+' чары с '+n(a,'g')+' '+self.sex(b,'сам ','сама ')+p(b,a)+' '+n(b),work)
            elif cause:say(f'{self.who(b)} {v(b,"снял")} проклятие со всего края.'+(' Икота прошла' if r.delta.get('trouble')=='hiccup' else ''),cause)
            elif y=='memory':say('Чары рассеялись. '+n(a)+' больше не '+self.sex(a,'должен был','должна была')+' кормить каждого встречного')
            elif d.get('paid'):say(f'{n(a)} {v(a,"заплатил")} {coins(d["paid"])}, и чары рассеялись')


    def conflict(self,e):
        k,y,a,b,c,d=e.kind,e.why,e.a,e.b,e.c,e.delta
        h,r=self.hero,self.r
        say,v,n,p=self.card,self.v,self.n,self.person
        if k=='news' and y=='rumor':
            death=self.link(e,'report')
            if death and death.kind=='kill' and death.a!=b and self.kin(c,a):
                say(f'В бою погиб {p(c,a)} {self.who(a,"g")}. За убийцу молва выдала {n(b,"a")}',death)
        if k=='turn':
            say(f'{self.who(a)} {v(a,"предал")} {n(b,"a")} и {v(a,"перешёл")} на сторону '+n(c,'g'))
        if k=='capture':
            if y=='duel':
                say(self.who(a)+' '+v(a,'взял')+' в плен '+p(b,h,'a')+' '+self.who(h,'g')+' после поединка')
            if y=='raid':say('Во время другого набега '+self.who(a)+' '+v(a,'взял')+' '+n(b,'a')+' в плен')
            if y=='tribute':say('Дракон забрал в плен '+p(b,h,'a')+' '+self.who(h,'g')+' — '+n(b,'a'))
            if y=='rob':say(self.who(a)+' '+v(a,'взял')+' в плен '+self.job(b,'a')+' во время ограбления')
        if k=='aid' and a==h and e.id<r.id:
            say(f'{self.who(a)} {v(a,"выступил")} на стороне {n(b,"g")}, когда пленника попытались освободить',self.link(e,'contest'))
        if k=='attack':
            risk=self.link(e,'risk')
            motive=self.link(e,'motive')
            if y=='avenge' and motive:
                if motive.kind=='news':
                    say(f'{n(a)} {v(a,"пошёл")} мстить '+n(b,'d')+' за гибель '+p(c,a,'g'),motive)
                elif motive.kind=='turn':
                    say(f'{n(a)} {v(a,"вызвал")} {n(b,"a")} на бой за предательство. Свои шансы '+self.sex(a,'он','она')+' '+v(a,'оценил')+f' в {round(risk.delta["expected"]*100)}%',risk)
                elif motive.kind=='wolf_answer' and a==h:
                    say(n(a)+' '+v(a,'решил')+' отомстить за нападение и '+v(a,'выступил')+' против '+p(b,a,'g'),motive)
            elif y=='escape' and risk:
                say(f'{n(a)} {v(a,"решился")} на побег '+('от отчаяния' if risk.delta['cause']=='despair' else '')+'. Шанс одолеть '+n(b,'a')+' '+self.sex(a,'он','она')+' '+v(a,'оценил')+f' всего в {round(risk.delta["expected"]*100)}%',risk)
            elif y=='save' and a==h and risk and self.kin(c,h):
                say(f'{n(a)} {v(a,"пошёл")} выручать '+p(c,h,'a')+'. Свои шансы на победу '+self.sex(a,'он','она')+' '+v(a,'оценил')+f' в {round(risk.delta["expected"]*100)}%',risk)
            elif y=='hunt' and b==h and risk:
                support=self.follow(e,'aid')
                if support and support.b==a:
                    say(f'{n(a)} {v(a,"взял")} с собой {self.who(support.a,"a")}. С такой подмогой '+self.sex(a,'он','она')+' '+v(a,'оценил')+f' свои шансы в {round(risk.delta["expected"]*100)}%',risk,support)
            elif y=='hunt' and self.p[b].beast=='herd':
                follower=next((t for t in self.events if t.kind=='harm_choice' and t.why=='follow' and t.b==b and t.id<e.id),None)
                if follower:
                    if motive and motive.kind=='rethink' and motive.why=='hire':
                        say('За '+coins(motive.delta['paid'])+' '+p(a,h,'a')+' '+n(h,'g')+' наняли убить одного из этих единорогов',follower,motive)
                    else:say(p(a,h)+' '+n(h,'g')+' '+v(a,'вышел')+' на охоту за одним из этих единорогов',follower)
        if k=='free':
            cause=self.link(e,'cause')
            if cause and cause.delta.get('feat')=='tribute':
                say(f'От дани дракону край {v(cause.a,"избавил")} {self.who(cause.a)}. '+n(a)+' '+self.sex(a,'вышел','вышла')+' на свободу',cause)
        if k=='form_life' and a==h:
            say(f'Дракон победил. {n(a)} {self.sex(a,"был","была")} личом, и вместо '+self.sex(a,'него','неё')+' рассыпался в прах один из мертвецов '+self.sex(a,'его','её')+' войска',self.link(e,'blow'),self.link(e,'proof'))
        if k=='judgement':
            result=self.follow(e,'compensation') or self.follow(e,'verdict')
            if not result:return
            win=self.link(e,'result')
            aid=self.link(win,'support')
            helptext='С помощью '+p(aid.a,a,'g')+' ' if aid and self.kin(aid.a,a) else ''
            last='взял'+self.sex(a,'','а')+' с '+self.sex(b,'него','неё')+' '+coins(result.delta['paid'])+' отступных' if y=='payment' else 'передал'+self.sex(a,'','а')+' дело в суд'
            say(helptext+n(a)+' '+v(a,'одолел')+' '+p(b,a,'a')+' и '+last,result,win,aid)
        if k in ('kill','spare','wound','release'):
            win=self.link(e,'blow' if k=='kill' else 'result')
            if not win or win.kind!='win':return
            atk=self.link(win,'contest')
            if not atk:return
            pr=win.delta['probability']
            if win.a!=win.delta['attacker']:pr=1-pr
            adv='без труда' if pr>=.9 else 'уверенно' if pr>=.65 else 'с трудом' if pr>=.4 else 'вопреки всему'
            if k=='release':
                aid=self.link(win,'support')
                extra='На помощь '+n(a,'d')+' '+self.sex(aid.a,'пришёл','пришла')+' '+self.job(aid.a)+'. ' if aid else ''
                say(extra+n(a)+' '+adv+' '+v(a,'одолел')+' '+n(b,'a')+' и '+v(a,'освободил')+' '+p(c,h,'a'),win,atk,aid)
            if k=='wound' and any(t.kind=='form_burn' and ref(t,'proof')==e.id for t in self.events):
                source=self.link(atk,'motive')
                foe=self.beast(b,key=source.why) if source and source.kind=='form_still' else self.beast(b)
                say(f'{foe} ранил '+self.who(a,'a')+(' на лесной делянке' if atk.why=='ambush' else ' на охоте'),win,atk,source)
            if k=='spare':
                source=self.link(atk,'motive')
                if source and source.kind=='form_still':
                    say(self.beast(a,key=source.why)+' '+adv+' одолел '+n(b,'a')+', но пощадил '+self.sex(b,'его','её'),win,atk)
                else:say(n(a)+' '+adv+' '+v(a,'одолел')+' '+n(b,'a')+', но '+v(a,'пощадил')+' '+self.sex(b,'его','её'),win,atk)
            if k!='kill':return
            if y=='ambush':
                say(self.beast(a)+' убил '+self.job(b,'a')+(' у стада' if atk.delta.get('activity')=='flock' else ''),win,atk)
            elif y=='raid' and a==h:
                say(f'{self.who(b)} {v(b,"напал")} на {self.who(a,"a")}. '+n(a)+' '+adv+' '+v(a,'победил')+' и '+v(a,'убил')+' '+n(b,'a'),win,atk)
            elif y=='hunt' and self.p[b].beast=='herd':
                aid=self.link(win,'support')
                if aid and aid.a==h:say(n(h)+' '+v(h,'помог')+' '+p(a,h,'d')+' убить единорога, который шёл за '+self.sex(h,'ним','ней'),win,atk,aid)
            elif y=='hunt' and a==h:
                say(self.who(a)+' '+adv+' '+v(a,'одолел')+' и '+v(a,'убил')+' '+self.beast(b,'a'),win,atk)
            elif y=='avenge' and b!=h:
                say(self.who(a)+' '+v(a,'отомстил')+' за '+p(h,a,'a')+' и '+v(a,'убил')+' '+n(b,'a'),win,atk,self.link(atk,'motive'))
            elif b==h:
                say(n(a)+' '+adv+' '+v(a,'победил')+' и '+v(a,'убил')+' '+n(b,'a'),win,atk)

    def song(self,e):
        a,b,k=e.a,e.b,e.kind
        n,v,say=self.n,self.v,self.card
        if k=='legend_origin':
            say('Об этом сложили песню. '+self.sex(b,'Первым её услышал ','Первой её услышала ')+self.job(b),self.L[e.delta['fact']])
        if k=='legend_told':
            if b==self.hero:
                say(self.who(a)+' '+v(a,'спел')+' эту песню '+self.who(b,'d'))
            if a==self.hero and e.id>self.z.id:
                fact=self.L[e.delta['fact']]
                if fact.delta.get('feat')=='evacuate':
                    say(n(a)+' снова '+v(a,'запел')+'. На этот раз — о том, как '+self.job(fact.a)+' '+v(fact.a,'вывел')+' людей из опасной долины',fact)
                else:say(n(a)+' снова '+v(a,'запел'))
        if k=='legend_stolen':
            fact=self.L[e.delta['fact']]
            say('Пересказывая песню '+self.who(b,'d')+', '+n(a)+' '+v(a,'сказал')+', будто '+self.job(fact.b,'a')+' '+v(a,'убил')+' '+self.sex(a,'он сам','она сама'),fact)
        if k=='law_bell':say('За кражу чужой славы язык '+n(a,'g')+' превратился в колокол')
        if k=='law_clang':say(n(a)+' '+v(a,'открыл')+' рот, но вместо слов раздался звон')
        if k=='law_confess':say(n(a)+' '+v(a,'признался')+' '+('при свидетелях' if e.affected else n(b,'d'))+' в обмане. Голос вернулся')
        if k=='legend_lives':say('Песню помнили уже '+str(e.delta['count'])+' человек. Пока хоть один из них помнил её, она могла спасти '+n(a,'a')+' от смерти')
        if k=='legend_rescue':
            saves=self.series(e)
            if e==saves[0]:say('Когда '+n(a)+' '+self.sex(a,'должен был','должна была')+' умереть от старости, песня сохранила '+self.sex(a,'ему','ей')+' жизнь')
            elif e==saves[-1]:say('Песня спасла '+n(a,'a')+' ещё '+times(len(saves)-1)+'. В последний раз её всё ещё помнили '+str(e.delta['count'])+' человек',*saves[1:])


    def deed(self,e):
        k,y,a,b,c,d=e.kind,e.why,e.a,e.b,e.c,e.delta
        h=self.hero
        n,v,say=self.n,self.v,self.card
        feat=d.get('feat')
        if k=='vow' and a==h:
            if y=='explore' and self.r.a==h:say(f'{self.who(a)} {v(a,"решил")} поискать сокровища в руинах')
            if y=='epic':
                age=d['age']
                if feat=='undying':say('В '+str(age)+' лет '+self.who(a)+' '+v(a,'решил')+' победить старость')
                elif feat=='egg':say(self.who(a)+' '+v(a,'решил')+' вырастить собственного дракона')
                elif feat=='evacuate':say(self.who(a)+' '+v(a,'поклялся')+' вывести людей из проклятой долины')
                elif feat=='seal':say(n(a)+' '+v(a,'поклялся')+' запечатать врата изнутри')
            if y=='save':
                source=self.link(e,'cause')
                say(n(a)+' '+(v(a,'видел')+' всё '+self.sex(a,'сам','сама')+' и ' if source and source.why=='witness' else '')+v(a,'поклялся')+' спасти '+self.person(c,a,'a'),source)
        if k=='descent' and a==h:say(n(a)+' '+self.sex(a,'спустился','спустилась')+' в подземелье')
        if k=='vault_open':
            if a==h or self.z.delta.get('feat')=='undying':
                say((n(a) if a==h else self.who(a))+' '+v(a,'вскрыл')+' сокровищницу и '+v(a,'нашёл')+' реликвию «'+d['artifact']+'»')
        if k=='gate_open':
            origin=self.link(e,'origin')
            if a==h:say('В руинах открылись врата, через которые в мир проникали бесы',origin)
            elif origin:
                if self.r.why=='fiend':
                    if any(t.kind=='marry' for t in self.events):return
                    say('В руинах открылись врата. Это случилось, когда из сокровищницы вынесли реликвию «'+d['artifact']+'»',origin)
                elif self.z.delta.get('feat')=='evacuate':
                    say(self.job(a)+' '+self.v(a,'открыл')+' сокровищницу. Вместе с ней открылись и врата в мир бесов',origin)
                else:say('Стоило '+self.job(a,'d')+' достать из сокровищницы реликвию «'+d['artifact']+'», как в руинах открылись врата',origin,weight=4)
        if k=='fiend':
            if b==h:
                say('Из врат вышел бес и проклял '+(n(b,'a') if any(t.kind=='marry' and b in (t.a,t.b) for t in self.events) else self.who(b,'a')))
            elif a!=h and self.r.kind=='gate_open' and e==self.series(e)[-1]:
                victims={t.b for t in self.series(e)}
                say('За это время жертвами бесов стали '+str(len(victims))+' человек',*self.series(e))
        if k=='cursed_land':
            if self.r.kind!='peril':say('Порча от врат добралась до селения',self.link(e,'origin'))
        if k=='epic_call' and a==h and y=='undying':
            say('В тех самых руинах обнаружился след вечной молодости')
        if k=='epic_step' and a==h:
            place={'evacuate':'до проклятой долины','seal':'до тех самых врат','undying':'до руин'}
            if feat in place:say(n(a)+' '+self.sex(a,'добрался','добралась')+' '+place[feat],weight=2)
        if k=='epic_pay' and a==h and feat not in ('egg','evacuate'):
            seq=self.series(e)
            if e==seq[-1] and feat=='undying':
                say('На поиски '+n(a)+' '+v(a,'потратил')+' '+coins(sum(t.delta['cost'] for t in seq)),*seq)
        if k=='ash_trial' and a==h and d.get('success'):
            oath=self.follow(e,'epic_oath')
            risk=self.link(oath,'risk')
            if risk and feat!='egg':
                say('Перед испытанием '+n(a)+' '+v(a,'оценил')+' свои шансы на успех в '+str(round(risk.delta['expected']*100))+'%',risk,weight=4,at=risk)
            if feat=='undying':say(n(a)+' '+v(a,'выдержал')+' испытание и '+v(a,'открыл')+' тайну вечной молодости',oath)
            if feat=='seal':say(n(a)+' '+v(a,'выдержал')+' испытание и '+self.sex(a,'прошёл','прошла')+' за врата',oath)
        if k=='epic_win' and feat=='undying':
            loss=self.link(e,'previous')
            if loss and loss.kind=='maim':say('В обмен на вечную молодость '+n(a)+' '+v(a,'отдал')+' '+LOSSES[loss.delta['loss']].price,loss)
        if k=='epic_win' and feat=='seal':
            dead=self.link(e,'result')
            if dead and dead.kind=='sealed_inside':say('Врата закрылись. '+n(a)+' '+v(a,'погиб')+', оставшись по ту сторону',dead)
        if k=='egg_found' and a==h:say(n(a)+' '+v(a,'нашёл')+' драконье яйцо')
        if k=='egg_feed' and a==h:
            seq=self.series(e)
            if e==seq[-1]:say('Месяц за месяцем '+n(a)+' '+v(a,'ухаживал')+' за яйцом',*seq)
        if k=='egg_hatch':say('Из яйца вылупился дракон')
        if k in ('magic_work','magic_forge'):
            if self.r.kind=='egg_hatch':
                seq=[t for t in self.events if t.kind in ('magic_work','magic_forge') and t.id<=self.z.id and ref(t,'source')==self.r.id]
                if not seq:return
                if e==seq[0] and y=='mine':say(n(h)+' '+v(h,'взял')+' дракона с собой в шахту')
                if e==next((t for t in seq if t.why=='guard'),None):say(self.job(h)+' и дракон вместе несли караул')
                runs=[t for t in seq if t.why=='supply']
                if runs and e==runs[-1]:say('За эти годы они '+times(len(runs))+' доставляли припасы',*runs,weight=4)
                if e==self.z:
                    need=self.link(e,'need')
                    if need and need.kind=='hunger':say('В селении не хватало хлеба',at=need)
                    gain=d.get('gain',0)
                    unit='мер' if gain%100 in range(11,15) else {1:'меру',2:'меры',3:'меры',4:'меры'}.get(gain%10,'мер')
                    say(n(h)+' '+v(h,'вышел')+' в поле вместе с драконом'+(f'. Вдвоём они прибавили к урожаю {gain} {unit} зерна' if gain else ''))
            elif self.r.kind=='pact' and self.r.why!='save' and y=='guard' and self.r.id in e.refs and c:
                say('С помощью дьявольского дара '+n(h)+' '+v(h,'защищал')+' '+self.job(c,'a'),weight=3)
        if k=='refugees':
            risk=self.link(e,'risk')
            if risk and risk.delta['afraid']:
                say(n(a)+' '+self.sex(a,'боялся','боялась')+' погибнуть, но ради спасения людей '+v(a,'решился')+' на риск',risk,at=risk)
            family=[i for i in e.affected if self.kin(i,h,e.id)]
            say(n(a)+' '+v(a,'вывел')+' из долины '+str(len(e.affected))+' человек')
            if family:
                first=[t for t in self.events if t.kind=='depart' and t.a in family]
                if first:say('Вместе с беженцами ушли и дети '+n(a,'g')+' — '+' и '.join(self.person(i,h) for i in family),*first,at=first[-1])
        if k=='hold_pass':say('Пока они уходили, '+n(a)+' '+v(a,'держал')+' перевал '+str(d['days'])+' дней')
        if k=='epic_win' and feat=='evacuate':
            arrivals=[t for t in self.events if t.kind=='arrive']
            kin=[t for t in arrivals if self.kin(t.a,h)]
            if len(arrivals)==d['count'] and kin:
                say('Все добрались до соседнего селения. Дети '+n(a,'g')+' были в безопасности',*arrivals)
            else:say('Из долины спаслись '+str(d['count'])+' человек')

