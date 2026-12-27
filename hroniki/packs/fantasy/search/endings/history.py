"""Срезы века для поиска концов. Идентификатор события задаёт верхнюю границу.

('person', i) — человек или зверь. home означает постоянное село, house — двор.
('family', h) — домочадцы двора h, в том числе после переселения части семьи.
('place', loc) — село, в том числе с нулевым номером. ('realm', g) — держава.
('item', n) — вещь по номеру возникновения (carrier или relic_id).
Срезы хранят только подтверждаемые признаки. Например, доход учитывается
миром и вне журнала, поэтому «имущество» здесь — участки и именные вещи.
У людей ('aided', j) и ('wronged', j) указывают на последнюю помощь и
обиду со стороны j. Сами по себе эти факты не означают дружбы и вражды.
Для кредитора, обидчика или предмета нужен источник конкретного признака.
У составного поля, например friends, source указывает на изменение всего
множества, и не доказывает, что тогда появились все его члены.
"""
from modules.timeline import Timeline
from ...base.courage import world
from ...places.civic import new_domicile


EMPTY = frozenset()


def initial(w):
    """Вызывается до run(). При изменённых настройках передать в History(start=...).

    Решения о стартовых семьях и должностях из base/world.init_people
    не имеют событий. Из завершённого мира нельзя взять даже parents:
    magic/pleas.second_life37 переписывает родителей живых детей.
    """
    return dict(
        people={i: dict(home=x.domicile, house=w.room.get(i, 0), job=x.job,
                        clan=x.clan, spouse=x.spouse, parents=tuple(x.parents),
                        children=frozenset(x.children), friends=frozenset(x.friends),
                        enemies=frozenset(x.enemies), beast=x.beast, form=x.beast or 'human')
                for i, x in w.p.items()},
        houses={h: (r.site, frozenset(r.family)) for h, r in w.houses.items()},
        places={i: p.group for i, p in w.s.items()},
        links={i: tuple(p.links) for i, p in w.s.items()},
        rulers={g: r.ruler for g, r in w.g.items()},
        powers={t.origin: w.d.ITEMS[t.key][3] for t in w.goods40.values()},
        props={n: tuple(t.props) for n, t in w.things40.items()},
    )


class History(Timeline):
    """По умолчанию для стандартного мира достаточно History(w).

    Повторно создаём только исходную расстановку того же зерна, без run().
    Из готового мира читаем пол, журнал профессий на момент рождения,
    постоянные свойства предметов. Черты откатываем по character_change.
    Не читаем итоговых владельцев и отношений.
    У выдержки без seed начальные условия неизвестны.
    """

    def __init__(self, w, start=None):
        super().__init__(w.log)
        self._people = w.p
        self._tokens = {}
        self._organs = {}
        # Стартовые черты новорождённых не записаны. Каждая перемена есть
        # в people/reasons с прежним значением. Берём самую раннюю версию,
        # затем снова движемся вперёд от момента появления героя.
        self._traits = {i: list(getattr(x, 'traits', ())) for i, x in w.p.items()}
        for e in reversed(w.log):
            if e and e.kind == 'character_change':
                self._traits[e.a][e.delta['trait']] = e.delta['before']
        if start is None and hasattr(w, 'seed'):
            start = initial(world(w.seed))
        start = start or {}
        self._links = start.get('links', {})
        self._powers = start.get('powers', {})
        self._props = dict(start.get('props', {}))
        self._props.update((t.origin, tuple(t.props)) for t in getattr(w, 'things40', {}).values())
        self._houses = max(start.get('houses', {}), default=0)
        for i, fields in start.get('people', {}).items():
            self._add(i, 0, **fields)
        for h, (loc, ids) in start.get('houses', {}).items():
            self.update(('family', h), 0, home=loc, members=ids, broken=False)
        for g, i in start.get('rulers', {}).items():
            self._crown(g, i, 0)
        for loc, g in start.get('places', {}).items():
            self._annex(loc, g, 0)
        for e in w.log:
            if e:
                self.index(e)
                self._read(e)

    def _add(self, i, n, **fields):
        # Для рождённых в течение века первый элемент occupations хранит
        # исходное ремесло. Последующее учение берём только из profession.
        jobs = getattr(self._people.get(i), 'occupations', ())
        facts = dict(alive=True, prisoner=0, bound=0, beast='', form='human',
                     job=jobs[0][1] if jobs else None, spouse=0, parents=(),
                     children=EMPTY, friends=EMPTY, enemies=EMPTY, forgotten=EMPTY,
                     realms=EMPTY, plots=EMPTY, items=EMPTY, displaced=False,
                     hex='', scars=EMPTY)
        self.update(('person', i), n, traits=tuple(self._traits.get(i, ())), **(facts | fields))

    def _annex(self, loc, g, n):
        place = ('place', loc)
        old = self.get(place, 'realm', n)
        if old is not None:
            self.membership(('realm', old), 'places', n, loc, False)
        self.membership(('realm', g), 'places', n, loc)
        self.update(place, n, realm=g, ruler=self.get(('realm', g), 'ruler', n))

    def _crown(self, g, i, n):
        realm = ('realm', g)
        old = self.get(realm, 'ruler', n)
        if old:
            self.membership(('person', old), 'realms', n, g, False)
        if i:
            self.membership(('person', i), 'realms', n, g)
        self.set(realm, 'ruler', n, i)
        for loc in self.get(realm, 'places', n, ()):
            self.set(('place', loc), 'ruler', n, i)

    def _house(self, i, n, loc, share=0):
        # places/settlements.house33 создаёт ровно один новый номер,
        # когда переехали в другое село и не к кому подселиться.
        who = ('person', i)
        old = self.get(who, 'house', n)
        if old:
            if loc is not None and (share == old or
                    not share and self.get(('family', old), 'home', n) == loc):
                return
            self.membership(('family', old), 'members', n, i, False)
        if loc is None:
            self.update(who, n, house=0, displaced=False)
            return
        if not share:
            self._houses += 1
            share = self._houses
            self.update(('family', share), n, home=loc,
                        broken=self.get(('place', loc), 'ruined', n, False))
        self.membership(('family', share), 'members', n, i)
        self.update(who, n, home=loc, house=share,
                    displaced=self.get(('family', share), 'broken', n))

    def _born(self, e):
        n, i, loc = e.id, e.c if e.kind != 'emerge' else e.a, e.loc
        if e.kind == 'second_life':
            # Сохраняем семью, но не первый брак, должность и наследство.
            old = ('person', e.b)
            parents = tuple(self.get(('person', p), 'returned', n, p)
                            for p in self.get(old, 'parents', n, ()))
            children = frozenset(self.get(('person', p), 'returned', n, p)
                                 for p in self.get(old, 'children', n, ()))
            self.set(old, 'returned', n, i)
            for j in children:
                child = ('person', j)
                if self.get(child, 'alive', n):
                    self.set(child, 'parents', n, tuple(i if p == e.b else p
                             for p in self.get(child, 'parents', n, ())))
        else:
            parents = (e.a, e.b) if e.kind == 'born' else ()
            children = EMPTY
        self._add(i, n, parents=parents, children=children,
                  clan=self.get(('place', loc), 'realm', n))
        if e.kind == 'second_life':
            self.set(('person', i), 'former', n, e.b)
        if e.kind == 'emerge':
            self.set(('person', i), 'job', n, e.delta['job'])
        share = 0
        for p in parents:
            pa = ('person', p)
            self.membership(pa, 'children', n, i)
            if not share and self.get(pa, 'home', n) == loc:
                share = self.get(pa, 'house', n)
        self._house(i, n, loc, share)

    def _separate(self, i, n):
        partner = self.get(('person', i), 'spouse', n)
        if partner:
            self.set(('person', partner), 'spouse', n, 0)
            self.set(('person', i), 'spouse', n, 0)

    def _death(self, i, n):
        who = ('person', i)
        self._separate(i, n)
        self._house(i, n, None)
        self.update(who, n, alive=False, prisoner=0, hex='', brand=0)
        for g in self.get(who, 'realms', n, ()):
            self._crown(g, 0, n)


    def _hand(self, key, i, n):
        item = ('item', key)
        old = self.get(item, 'owner', n)
        if old:
            self.membership(('person', old), 'items', n, key, False)
        if i:
            self.membership(('person', i), 'items', n, key)
        self.update(item, n, owner=i, hidden=False, buried=False)

    def _thing(self, e):
        # У вещи и владельца разные номера. При краже a — новый владелец,
        # при продаже a — старый. Обоим подходит записанное поле owner.
        k, n, d = e.kind, e.id, e.delta
        if k in ('held', 'wonder43', 'organ_taken', 'portion', 'magic_forge'):
            if k == 'magic_forge' and not e.c:
                return
            if k == 'held':
                self._tokens[d['item']] = n
            if k == 'organ_taken':
                self._organs[d['organ']] = n
            self.update(('item', n), n, spent=False,
                        props=tuple(d.get('props', self._props.get(n, ()))),
                        key=d.get('item', d.get('form', d.get('species', e.why))),
                        might=d.get('might', self._powers.get(n)))
            self._hand(n, e.c if k == 'magic_forge' else e.a, n)
        elif k in ('token_lost', 'token_found', 'pass', 'take', 'trade'):
            if key := self._tokens.get(d.get('item')):
                self._hand(key, 0 if k == 'token_lost' else e.a, n)
        elif k in ('relic_mark', 'relic_found_gear', 'relic_pass', 'relic_lost',
                   'relic_awake', 'relic_will'):
            key = d['relic_id']
            self.update(('item', key), n, key=d['title'], power=d['power'],
                        charge=d['charge'], will=d['will'])
            if k not in ('relic_awake', 'relic_will'):
                self._hand(key, 0 if k == 'relic_lost' else e.a, n)
        elif k in ('organ_sale', 'organ_pass', 'organ_graft', 'organ_brew', 'organ_lost'):
            if key := self._organs.get(d.get('organ')):
                if k in ('organ_sale', 'organ_pass'):
                    self._hand(key, e.b, n)
                else:
                    self._hand(key, 0, n)
                    self.set(('item', key), 'spent', n, True)
        elif key := d.get('carrier'):
            item = ('item', key)
            if k in ('item_change', 'dug_up'):
                self._hand(key, d['owner'], n)
            elif k == 'bury43':
                self.update(item, n, buried=True, hidden=True)
            elif k == 'revealed':
                self.set(item, 'hidden', n, False)
            elif k == 'tame43':
                self.set(item, 'might', n, 1)  # things/things.tame
            elif k == 'item_use':
                if e.why == 'hide':
                    self.set(item, 'hidden', n, True)
                else:
                    self._hand(key, 0, n)
                    self.set(item, 'spent', n, True)

    def _read(self, e):
        k, a, b, n, d = e.kind, e.a, e.b, e.id, e.delta
        # Дороги не меняют постоянный дом. Прибытие изгнанника проверяет
        # new_domicile из правил мира, поэтому arrive проходит дальше.
        if k in ('leg', 'depart', 'plot_rent', 'practice', 'post_leg',
                 'legend_told', 'deed_belief', 'freight_leg'):
            return
        if k in ('work', 'hire'):
            # people/work: у пойманного вора заработок нулевой.
            # В историю будничную запись не включаем, но обиду учитываем.
            if b and d.get('stolen') == 0:
                self.membership(('person', b), 'enemies', n, a)
            return
        x, y, village = ('person', a), ('person', b), ('place', e.loc)
        past = d.get('past')
        if isinstance(past, dict) and 'person' in past:
            # magic/past.imprint: при переходе вещи память принадлежит
            # новому владельцу, а при поднятии — покойному. Важно читать
            # именно past.person. Снимок в delta не надо переписывать.
            who = ('person', past['person'])
            self.set(who, 'imprint', n, n)
            if d.get('form') == 'brand':
                self.set(who, 'brand', n, n)
                old = d.get('previous') if k in ('dug_up', 'item_change') else b
                if old and old != past['person'] and k != 'token_found':
                    self.set(('person', old), 'brand', n, 0)
        if k in ('born', 'second_life', 'emerge'):
            self._born(e)
        elif k in ('awaken', 'summon', 'foal'):
            if not self.get(x, 'alive', n):
                # base/guilds: метка рождения детёныша не содержит вид.
                kind = 'herd' if k == 'foal' else e.why
                self._add(a, n, home=d.get('place', e.loc), beast=kind, form=kind,
                          clan=self.get(village, 'realm', n))
            if b:
                self.update(x, n, former=b, bound=e.c)
        elif k in ('natural', 'kill', 'sealed_inside', 'rest'):
            # Например, в war_end значение dead — число, а не человек.
            self._death(d['dead'], n)
        elif k in ('move', 'arrive', 'serve', 'marry'):
            dest = new_domicile(self.log, e)
            if k == 'marry':
                self.set(x, 'spouse', n, b)
                self.set(y, 'spouse', n, a)
                share = next((self.get(p, 'house', n) for p in (y, x)
                              if self.get(p, 'house', n) and self.get(p, 'home', n) == dest
                              and not self.get(p, 'displaced', n)), 0)
                self._house(a, n, dest, share)
                self._house(b, n, dest, self.get(x, 'house', n))
            elif dest is not None:
                self._house(a, n, dest)
        elif k == 'separation':
            self._separate(a, n)
        elif k == 'profession':
            # При возврате к делу effective указывает на сам поступок.
            self.set(x, 'job', d.get('effective', n), d['job'])
        elif k == 'character_change':
            self._traits[a][d['trait']] = d['after']
            self.set(x, 'traits', n, tuple(self._traits[a]))
        elif k == 'crown':
            self._crown(d['realm'], a, n)
        elif k == 'citizenship':
            self.set(x, 'clan', n, d['realm'])
        elif k in ('annex', 'conquer', 'census'):
            self._annex(d.get('site', e.loc), d['realm'], n)
        elif k == 'land':
            self.membership(x, 'plots', n, n)
        elif k == 'sell_estate':
            self.membership(x, 'plots', n, d['plot'], False)
            self.membership(y, 'plots', n, d['plot'])
        elif k in ('plot_inherit', 'plot_vacant'):
            self.membership(y, 'plots', n, d['plot'], False)
            if a:
                self.membership(x, 'plots', n, d['plot'])
        elif k == 'harvest_balance':
            self.update(village, n, shortage=d['shortage'], seed=d['seed'], reserve=d['reserve'])
        elif k == 'devastation':
            self.set(village, 'last_damage', n, d['percent'])
            if d['percent'] == 100:  # places/settlements: новые дома тоже без крыши
                self.set(village, 'ruined', n, True)
        elif k == 'shop_lost':
            self.membership(village, 'closed', n, e.why)
        elif k in ('roof_lost', 'rebuilt'):
            h = d['house']
            if k == 'rebuilt':
                self.set(village, 'ruined', n, False)
                if not h:
                    self.membership(village, 'closed', n, e.why, False)
            if h:
                self.set(('family', h), 'broken', n, k == 'roof_lost')
                members = e.affected if k == 'roof_lost' else self.get(('family', h), 'members', n, ())
                for i in members:
                    self.set(('person', i), 'displaced', n, k == 'roof_lost')
        elif k in ('capture', 'peril') and d.get('prisoner'):
            p = ('person', d['prisoner'])
            self.set(p, 'prisoner', n, a)
            if k == 'peril' and e.why == 'stone':
                self.set(p, 'form', n, 'stone')
        elif k == 'form_change':
            self.set(x, 'form', n, e.why)
            if d.get('wild'):
                self._separate(a, n)
                self._house(a, n, None)
                self.update(x, n, job=None, beast=e.why)
        elif k == 'disfigured':
            self.set(x, 'sign', n, d['sign'])
        elif k in ('bind_body', 'dead_rise'):
            self.update(y, n, form=d.get('form', 'risen' if k == 'bind_body' else 'legion'), bound=a)
        elif k == 'unbound':
            self.set(y, 'bound', n, 0)
            if not d.get('freed'):
                self.set(y, 'form', n, 'rest')
        elif k == 'leave_legion':
            self.set(x, 'bound', n, 0)
        elif k == 'dark_end':
            for i in e.affected:
                self.set(('person', i), 'bound', n, 0)
        elif k == 'soul_taken':
            self.set(y, 'soul_taken', n, True)
        elif k == 'hell_closed':
            for i in e.affected:
                self.set(('person', i), 'soul_taken', n, False)
        elif k == 'soul_return':
            self.set(y, 'soul_taken', n, False)
            if d.get('form') == 'ghost':
                self.set(y, 'spirit', n, 'ghost')
        elif k == 'hex':
            self.set(x, 'hex', n, d['trouble'])
            # В deeds/epics._blight сама попытка проклясть место может
            # сорваться. Область получает чары лишь после первого носителя.
            for m, tag in e.refs.items():
                if tag == 'cause' and self.log[m].kind == 'cursed_land':
                    self.set(('place', self.log[m].loc), 'curse', n, m)
        elif k == 'epic_win' and d.get('feat') == 'cleanse':
            site = d['place']
            for loc in (site, *self._links.get(site, ())):
                self.set(('place', loc), 'curse', n, 0)
        elif k == 'cleanse':
            self.set(x, 'hex', n, '')
        elif k in ('maim', 'devil_restore', 'restore'):
            self.membership(x, 'scars', n, d['loss'], k == 'maim')
        elif k in ('beast_habit', 'beast_kin'):
            self.set(x, 'favourite', n, d['favourite'])
            self.set(x, ('visits', b), n, d['visits'])
        elif k == 'beast_remember' and self.get(x, 'favourite', n) == b:
            self.set(x, 'favourite', n, None)
        elif k in ('attack', 'see_through'):
            # creatures/tastes: из памяти удаляется конкретный знакомый.
            # Следующий любимец неизвестен, пока зверь не назовёт его.
            animal, other = (y, a) if k == 'attack' else (x, b)
            if self.get(animal, ('visits', other), n):
                self.set(animal, ('visits', other), n, 0)
                if self.get(animal, 'favourite', n) == other:
                    self.set(animal, 'favourite', n, None)
        freed = d.get('free')
        if k == 'property_effect':
            freed = d.get('freed')
        if k == 'remembered_aid' and e.why == 'stone':
            freed = b
        if freed and type(freed) is int and freed in self._people:
            p = ('person', freed)
            if self.get(p, 'form', n) == 'stone':
                self.set(p, 'form', n, self.get(p, 'form', self.source(p, 'form', n) - 1, 'human'))
            self.set(p, 'prisoner', n, 0)
        if k in ('held', 'wonder43', 'organ_taken', 'portion', 'magic_forge',
                 'token_lost', 'token_found', 'pass', 'take', 'trade',
                 'organ_sale', 'organ_pass', 'organ_graft', 'organ_brew', 'organ_lost',
                 'item_change', 'dug_up', 'bury43', 'revealed', 'tame43', 'item_use') or k.startswith('relic_'):
            self._thing(e)
        if a and b:
            self._ties(e, x, y)


    def _ties(self, e, x, y):
        """Явные изменения отношений. Симпатия в мире иногда меняется без
        события. Свидетельства дружбы и вражды поэтому неполны. Один бой
        не делает врагами обе стороны, один слух не доказывает вину.
        """
        k, a, b, n = e.kind, e.a, e.b, e.id
        # По правилам magic/past.after_record. Из «напал» не следует,
        # что жертва мстила. Причину ответа надо искать в его refs.
        if k in ('treat', 'aid', 'spare', 'pulled_out', 'release', 'ransom', 'share', 'protect'):
            target = e.delta.get('free') or b
            if a != target:
                self.set(('person', target), ('aided', a), n, n)
        elif k in ('rob', 'wound', 'cheat', 'turn', 'attack') and a != b:
            self.set(y, ('wronged', a), n, n)
        if k in ('marry', 'study', 'settle', 'spare', 'form_burn'):
            self.membership(x, 'friends', n, b)
            self.membership(y, 'friends', n, a)
            if k == 'spare' and 'cause' not in e.refs.values():
                self.membership(y, 'enemies', n, a, False)
        elif (k in ('win', 'form_take', 'form_still') or k == 'attack' and e.delta.get('treason')
              or k == 'banish42' and e.why != 'protected'
              or k == 'caught_taking' and not self.get(y, 'beast', n)
              or k == 'crown_answer' and e.why == 'refuse'):
            self.membership(y, 'enemies', n, a)
        elif k in ('deny', 'jilted'):
            self.membership(x, 'enemies', n, b)
            if k == 'jilted':
                self.membership(x, 'friends', n, b, False)
        elif k in ('turn', 'rob', 'cheat'):
            self.membership(y, 'enemies', n, a)
            self.membership(y, 'friends', n, a, False)
            if k == 'turn':
                self.membership(x, 'friends', n, b, False)
        elif k == 'brawl42':
            # places/place.confront42: вражду запоминают первые четверо
            # с каждой стороны. Главарь не всегда оказывается в их числе.
            for m, tag in e.refs.items():
                if tag == 'verdict' and self.log[m].kind == 'assembly':
                    # places/council.assembly42 отправляет в драку только
                    # вожака и участников с храбростью от 5 включительно.
                    angry = [i for i in self.log[m].affected if i == a or
                             (self.get(('person', i), 'traits', n) or (0,))[0] >= 5]
                    if len(angry) != e.delta['angry']:
                        continue
                    for i in angry[:4]:
                        for j in e.affected[:4]:
                            self.membership(('person', i), 'enemies', n, j)
                            self.membership(('person', j), 'enemies', n, i)
        elif (k == 'barn_theft' and e.why == 'caught' or k == 'evict43' and e.why == 'refused'):
            self.membership(x, 'enemies', n, b)
            self.membership(y, 'enemies', n, a)
        elif k == 'feud_end' and e.why == 'peace':
            self.membership(x, 'enemies', n, b, False)
            self.membership(y, 'enemies', n, a, False)
        elif k == 'property_effect' and e.why == 'forget':
            self.membership(y, 'enemies', n, e.delta.get('other'), False)
        elif k == 'news' and e.delta.get('accepted'):
            # Сохранить убеждение свидетеля отдельно от убийства.
            self.set(x, ('suspect', e.c), n, e.delta.get('belief'))
        elif k == 'soul_choice' and e.why == 'forsake':
            self.membership(x, 'friends', n, b, False)
            self.membership(x, 'forsaken', n, b)
        elif (k == 'return_cost' and e.why == 'estranged'
              or k == 'witness_choice' and e.why in ('avoid', 'expose')):
            self.membership(x, 'friends', n, b, False)
        elif k == 'ask':
            self.membership(x, 'friends', n, b)
        elif k in ('bribe', 'ransom', 'release') and e.delta.get('free') != a:
            target = e.delta['free']
            self.membership(('person', target), 'friends', n, a)
            if k == 'release':
                self.membership(x, 'friends', n, target)
        elif k in ('forgive', 'compensation') or k == 'verdict' and e.delta.get('proven'):
            self.membership(x, 'enemies', n, b, False)
        elif k == 'harm_choice' and e.why == 'forget':
            for j in e.affected or [b]:
                self.membership(x, 'forgotten', n, j)
                self.membership(x, 'friends', n, j, False)
        elif k == 'recognition_choice' and e.why in ('new', 'believe', 'remember'):
            self.membership(x, 'forgotten', n, b, False)
            self.set(x, ('recognition', b), n, e.why)
        elif k in ('grief', 'grief_turn', 'old_enemy', 'old_help', 'attachment'):
            self.set(x, ('account', b), n, (k, e.why))

    def relation(self, a, b, n):
        """Кем a приходится b на конец записи n. Родство сохраняется
        при забвении. Чтобы установить мотив, отдельно проверяют forgotten
        и ссылку в решении. Родня не становится причиной автоматически.
        """
        if a == b or a not in self._people or b not in self._people:
            return ''
        first, second = ('person', a), ('person', b)
        if self.get(first, 'alive', n) is None or self.get(second, 'alive', n) is None:
            return ''
        f = int(self._people[a].female)
        if self.get(second, 'spouse', n) == a:
            return ('муж', 'жена')[f]
        parents = self.get(second, 'parents', n, ())
        own = self.get(first, 'parents', n, ())
        if a in parents:
            return ('отец', 'мать')[f]
        if b in own:
            return ('сын', 'дочь')[f]
        if set(own).intersection(parents) - {0}:
            return ('брат', 'сестра')[f]
        if any(a in self.get(('person', p), 'parents', n, ()) for p in parents):
            return ('дед', 'бабушка')[f]
        if any(b in self.get(('person', p), 'parents', n, ()) for p in own):
            return ('внук', 'внучка')[f]
        if a in self.get(second, 'forgotten', n, ()) or a in self.get(second, 'forsaken', n, ()):
            return ''
        if a in self.get(second, 'enemies', n, ()):
            return 'враг'
        if a in self.get(second, 'friends', n, ()):
            return ('друг', 'подруга')[f]
        return ''
