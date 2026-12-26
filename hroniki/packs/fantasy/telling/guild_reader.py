"""Чтение новых фактов. Здесь нет решений мира, только разбор его журнала.
Две независимые выборки: обычная полка и судьбы спорных материалов."""
from collections import defaultdict
from types import SimpleNamespace
from .russian import Reader, form


def coins(n):
    tens=n%100
    word='монет' if 11<=tens<=14 else {1:'монету',2:'монеты',3:'монеты',4:'монеты'}.get(n%10,'монет')
    return f'{n} {word}'


class TradeReader(Reader):
    def __init__(self,w):
        super().__init__(w)
        self.effects=defaultdict(list)
        for n,edge,user,side,p in w.duel_effects():
            self.effects[edge].append((n,user,p))
        self.by_origin=defaultdict(list)
        for e in w.log[1:]:
            for j in e.refs:
                self.by_origin[j].append(e)

    def event(self,n,hero,known,short=False):
        w=self.w
        e=w.log[n]
        a,b,c,v,k=e.a,e.b,e.c,e.delta,e.kind
        def name(i,case='n'):
            title=''
            if i not in known:
                title=form(self.role(i,0,n),case)+' '
                known.add(i)
            return title+form(self.names[i],case)
        def verb(m,i=a):
            return m+('а' if w.p[i].female else '')
        def label(j):
            item=w.goods[j].kind
            return w.d.MATERIALS.get(item) or w.d.PRODUCTS[item]
        site=w.d.PLACES[e.loc]
        from ..chapters import extensions
        events,lines,_=extensions()
        if k in events:
            view=SimpleNamespace(name=name,v=verb,w=w,hero=hero,h=self.names.get(hero,''),r=self)
            for render in lines:
                pair=render(view,e)
                if pair:
                    line=pair[1]
                    return line[:1].upper()+line[1:]+'.'
        if k=='resolve':
            s=f"{name(a)} {verb('удвоил' if v['change']>0 else 'ослабил')} усилия"
        elif k=='plan':
            s=f"{name(a)} {verb('начал')} подготовку"
        elif k=='depart' and e.why=='underground':
            s=f"{name(a)} {verb('остался') if not w.p[a].female else 'осталась'} под завалом"
        elif k=='succession':
            s=f"{name(b)} {verb('продолжил',b)} дело {name(a,'g')}"
        elif k=='shelter':
            s=f"{name(b)} {verb('спас',b)} {name(a,'a')}"
        elif k=='sacrifice':
            s=f"{name(b)} {verb('заслонил',b)} {name(a,'a')} собой"
        elif k=='join':
            s=f"{name(b)} {verb('вступил',b)} в отряд {name(a,'g')}"
        elif k=='share':
            s=f"{name(a)} {verb('отдал')} {name(b,'d')} {coins(v['paid'])} из награды"
        elif k=='hire':
            s=f"{name(a)} {verb('заработал')} {coins(v['gain'])}"
        elif k=='choice':
            s=f"{name(a)} {verb('выбрал')} способ достичь цели"
        elif k=='vow':
            s=f"{name(a)} {verb('дал')} клятву"
        elif k=='awaken':
            if e.why=='skeleton':
                s=f"{name(b)} {verb('восстал',b)} из мёртвых, чтобы защищать {name(c,'a')}"
            elif e.why=='firebird':
                s=f"В краю «{site}» появилась {name(a)}"
            else:
                s=f"В краю «{site}» появился {name(a)}"
        elif k=='peril':
            subject=name(a)
            if e.why=='freeze':
                s=f"{subject} заморозил поля в краю «{site}»"
            elif e.why=='stone':
                s=f"{subject} обратил {name(b,'a')} в камень"
            elif e.why=='bite':
                s=f"{subject} укусил {name(b,'a')}"
            elif e.why=='web':
                s=f"{subject} затянул паутиной дороги в краю «{site}»"
            elif e.why=='hide':
                s=f"{subject} скрыл тропу к месту «{w.d.PLACES[v['edge']]}»"
            elif e.why=='tribute':
                s=f"{subject} забрал у {name(b,'g')} {coins(v['amount'])} в уплату дани"
            elif e.why=='toll':
                s=f"{subject} взял с {name(b,'g')} {coins(v['amount'])} за переправу"
            elif e.why=='detour':
                s=f"{subject} не пропустил {name(b,'a')} без платы за мост"
            else:
                target=name(b,'a') if b else {'foot':'путников','horse':'гонца','wagon':'обоз'}[v['mode']]
                s=f"{subject} "+('усыпил ' if e.why=='sleep' else 'сбил с пути ')+target
        elif k=='bounty':
            s=f"За голову {name(b,'g')} назначили {coins(v['reward'])}"
        elif k=='summons':
            s=f"{name(a)} {verb('пообещал')} выследить {name(b,'a')}"
        elif k=='prize':
            if v['gold'] and v['reward']:
                s=f"{name(a)} {verb('получил')} {coins(v['reward'])} награды и {coins(v['gold'])} добычи"
            else:
                s=f"{name(a)} {verb('получил')} {coins(v['reward']+v['gold'])} за победу над {name(b,'i')}"
        elif k=='blight':
            s=f"Мороз погубил часть урожая в краю «{site}»"
        elif k=='thaw':
            s=f"В краю «{site}» оттаяли поля"
        elif k=='revive':
            s=f"{name(a)} {'ожила' if w.p[a].female else 'ожил'} после окаменения"
        elif k=='dispel':
            s=f"{name(a)} {verb('снял')} заклятие с {name(b,'g')}"
        elif k=='repel':
            s=f"{name(a)} {verb('спугнул')} {name(b,'a')} громкой песней"
        elif k=='reflect':
            s=f"{name(a)} {verb('направил')} зеркало на {name(b,'a')}"
        elif k=='feather':
            s=f"{name(a)} осветила пером дороги в краю «{site}»"
        elif k=='rest':
            s=f"После смерти {name(b,'g')} {name(a)} обрёл покой"
        elif k=='release' and c and b and w.p[b].beast=='basilisk':
            s=f"{name(a)} {verb('вернул')} {name(c,'d')} прежний облик"
        elif k=='letter' and b and w.p[b].beast=='basilisk':
            s=f"{name(a)} {verb('узнал')}, что {name(b)} обратил {name(c,'a')} в камень"
        elif k=='letter':
            if b:
                s=f"{name(a)} {verb('узнал')}, что {name(b)} {verb('взял',b)} в плен {name(c,'a')}"
            else:
                s=f"{name(a)} {verb('узнал')} об освобождении {name(c,'g')}"
        elif k=='news' and e.why=='letter':
            s=f"Из письма {name(a)} {verb('узнал')}, что {name(b)} {verb('убил',b)} {name(c,'a')}"
        elif k=='news' and e.why=='witness':
            s=f"{name(a)} {verb('видел')}, как {name(b)} {verb('убил',b)} {name(c,'a')}"
        elif k=='proclaim':
            s=f"В краю «{w.d.PLACES[e.loc]}» глашатай объявил "+('о войне' if e.why=='war' else 'о мире')
        elif k=='tax':
            s=f"Подданные внесли в казну {coins(v['total'])}"
        elif k=='commission':
            s=f"{name(a)} {verb('выделил')} из казны {coins(v['amount'])} на меч"
        elif k=='outfit':
            s=f"{name(a)} {verb('продал')} {name(b,'d')} снаряжение за {coins(v['price'])}"
        elif k=='cache':
            s=f"После смерти {name(a,'g')} легендарный меч остался без хозяина"
        elif k=='find':
            s=f"{name(a)} {'нашла' if w.p[a].female else 'нашёл'} легендарный меч"
        elif k=='inherit':
            s=f"{name(a)} {verb('получил')} в наследство {coins(v['coins'])} от {name(b,'g')}"
        elif k=='land':
            s=f"{name(a)} {verb('купил')} землю за {coins(v['spent'])}"
        elif k=='sale' and v['royal']==v['price']:
            title='Правительница' if w.p[b].female else 'Правитель'
            known.add(b)
            s=f"{title} {name(b)} {verb('заплатил',b)} {name(a,'d')} из казны {coins(v['price'])} за легендарный меч"
        elif k=='sale':
            s=f"{name(a)} {verb('продал')} {name(b,'d')} {label(v['lot'])} за {coins(v['price'])}"
        elif k=='outbid':
            purpose={'blade':'выковать меч','remedy':'приготовить лекарство от чумы',
                     'key':'открыть темницу'}.get(e.why,'выполнить заказ')
            s=f"{name(a)} {verb('предложил')} {coins(v['price'])} за {label(v['lot'])}, чтобы {purpose}"
        elif k=='drop':
            if v['material']=='horn':
                s=f"{name(a)} {verb('убил')} единорога и {verb('забрал')} его рог"
            else:
                s=f"{name(a)} {verb('добыл')} {label(v['lot'])}"
        elif k=='make':
            if v.get('process')=='shape':
                from ..things.properties import P
                s=f"{name(c or a)} {verb('изготовил',c or a)} для {name(b,'g')} вещь со свойством «{P[v['property']].name}»"
            elif c:
                task={'blade':'легендарный меч','remedy':'лекарство от чумы','key':'волшебный ключ'}[e.why]
                s=f"{name(c)} после смерти {verb('изготовил',c)} {task} для {name(a,'g')}"
            elif e.why=='blade':
                s=f"{name(a)} {verb('выковал')} легендарный меч"
            elif e.why=='key':
                s=f"{name(a)} {verb('создал')} ключ от любых оков"
            else:
                s=f"{name(a)} {verb('приготовил')} лекарство от чумы"
        elif k=='practice':
            work=w.d.LABELS[v['trade']]
            s=f"{name(a)} {verb('освоил')} {work}"
        elif k=='cure':
            s=f"Лекарство спасло {name(a,'a')} от смерти во время чумы"
        elif k=='protect':
            s=f"{name(a)} {verb('защитил')} поселение от чумы"
        elif k=='treat':
            s=f"{name(a)} {verb('вылечил')} {name(b,'a')}"
        elif k=='bequest':
            s=f"{name(a)} {verb('получил')} {label(v['lot'])} после смерти {name(b,'g')}"
        elif k=='lost':
            s=f"После смерти {name(a,'g')} пропала ценная вещь"
        elif k=='smelt':
            s=f"{name(a)} {verb('выплавил')} сталь для кузницы"
        elif k=='repair':
            s=f"{name(a)} {verb('восстановил')} укрепления"
        elif k=='unlock':
            s=f"{name(a)} {verb('открыл')} темницу и {verb('освободил')} {name(b,'a')}"
        elif k=='bargain':
            if v['accepted']:
                s=f"За свободу {name(c,'g')} {name(a)} {verb('отдал')} джинну все деньги"
            else:
                s=f"Джинн потребовал все деньги за свободу {name(c,'g')}. {name(a)} не {verb('заплатил')}"
        elif k=='pursuit':
            s=f"{name(a)} {verb('выследил')} единорога"
            if not v['success']:
                s+='. Зверь ушёл'
        elif k=='veil':
            s=f"Фея спрятала единорога от {name(c,'g')}"
        elif k=='foal':
            s='В стаде единорогов родился жеребёнок'
        elif k=='rebirth':
            s=f"Феникс возродился, и {name(b)} {verb('собрал',b)} его пепел"
        elif k=='evade':
            s=f"Единорог ушёл от {name(b,'g')}"
        elif k=='win' and any(t=='blade' and any(i==n for i,_,_ in self.effects[j])
                               for j,t in e.refs.items()):
            s=f"Легендарный меч помог {name(a,'d')} победить {name(b,'a')}"
        else:
            return super().event(n,hero,known,short)
        return s[:1].upper()+s[1:]+'.'

    def fit(self,c):
        # Цель могла возникнуть ещё в темнице, а первая попытка — после
        # выкупа. Включаем реальную запись выхода из плена, даже если
        # кратчайшее доказательство цели обходит это условие.
        required=set(c.core)
        for n in c.core:
            e=self.w.log[n]
            if e.kind!='capture':
                continue
            next_free_action=next((j for j in c.core if j>n and
                self.w.log[j].a==e.b and self.w.log[j].kind in
                ('attack','aid','turn','sale','marry','work') and self.w.log[j].why!='escape'),None)
            if next_free_action:
                release=next((j for j in self.by_origin[n] if j.id<next_free_action
                              and j.delta.get('free')==e.b),None)
                if not release:
                    return ()
                required.add(release.id)
        return super().fit(SimpleNamespace(goal=c.goal,core=sorted(required),
                           optional=sorted(set(c.optional)-required)))

    def lineages(self):
        """Идём от каждого производства в порядке журнала. Показываем все
        сделки, а не только успешные применения. Записи можно сверить по ID."""
        w=self.w
        for lot in w.goods.values():
            if lot.kind=='blade' or not lot.used:
                continue
            end=w.log[lot.used]
            if end.kind!='make':
                continue
            chain=[lot.source]
            if lot.last!=lot.source:
                chain.extend(j for j,r in w.log[lot.last].refs.items() if r=='competition')
                chain.append(lot.last)
            chain.append(end.id)
            # Если два разных заказа вызваны тем же пленением или той
            # же войной, показываем предшествующую проигранную ставку.
            # Это две ветви одной цели. Сама неудача не объявляется
            # причиной новой покупки, если такого ребра нет в журнале.
            for problem,relation in end.refs.items():
                if relation!='need':
                    continue
                if w.log[problem].kind=='capture':
                    chain.append(problem)
                previous=[q for q in self.by_origin[problem] if q.kind=='outbid'
                          and q.a==end.a and q.why==end.why and q.id<end.id
                          and q.refs.get(problem)=='need']
                if previous:
                    earlier=previous[-1]
                    chain.append(earlier.id)
                    chain.extend(z.id for z in self.by_origin[earlier.id] if z.kind=='sale')
            if end.why=='blade':
                item=w.goods[end.delta['result']]
                changes=[v for v in w.log[end.id+1:] if v.kind in ('sale','bequest') and
                         v.delta.get('lot')==item.id]
                if changes:
                    chain.append(changes[0].id)
                    effects=self.effects[changes[0].id]
                    if effects:
                        n,who,p=effects[0]
                        # Победу уже нового владельца нельзя приписать первому.
                        e=w.log[n]
                        contest=next(j for j,r in e.refs.items() if r=='contest')
                        chain.extend([contest,n])
                        chain.extend(j for j,t in e.refs.items() if t=='support' and w.log[j].a==who)
                        for result in self.by_origin[n]:
                            if result.kind in ('kill','crown','release','capture','take','rob','spare','refund','conquer','breach','fame') and result.why!='aid':
                                chain.append(result.id)
                                break
            else:
                use=next((j for j in self.by_origin[end.id] if j.kind in ('cure','unlock')),None)
                if use:
                    chain.append(use.id)
            yield lot,sorted(set(chain))

    def conflicts(self):
        """Тот же упаковщик, но якорем служит спор за физический объект.
        Если цепь слишком коротка/длинна, она остаётся в полном отчёте."""
        for lot,ids in self.lineages():
            if not any(self.w.log[j].kind=='outbid' for j in ids):
                continue
            maker=self.w.log[lot.used].a
            proxy=SimpleNamespace(goal=SimpleNamespace(owner=maker),
                                  core=ids,optional=[])
            cards=self.fit(proxy)
            if cards:
                yield lot,cards
