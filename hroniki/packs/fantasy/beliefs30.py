"""Мир 30. У каждого слушателя своя версия одного и того же дела.

Вход — услышанная песня или наблюдение за переговорами с существом.
Выход — мнение, поступок и, если пришли другие сведения, пересмотр.
Правда нужна для проверки журнала. Сам житель выбирает по тому, что
узнал, в том числе по чужой ошибке. Старую запись при уточнении не меняем.
"""
from engine.model import because
from .people27 import link


class Beliefs:
    def __init__(self, seed, **kw):
        self.opinions30 = {}        # (слушатель, предмет спора) -> последняя версия
        self.actions30 = {}         # мнение -> поступок
        self.onlookers30 = {}       # договор -> видевший подношение
        super().__init__(seed, **kw)

    record_kinds = {'legend_told', 'legend_stolen', 'legend_reclaimed',
                    'accord', 'beast_refusal', 'pardon_captive', 'thaw', 'safe_road'}

    def after_record(self, e):
        if e.kind.startswith('legend_'):
            self.heard_deed30(e)
        elif e.kind == 'accord' or e.kind == 'beast_refusal' and e.why == 'offer':
            self.saw_offer30(e)
        else:
            # Истечение срока без нападения не доказывает, что зверь дал
            # слово. Нужен видимый результат именно этого соглашения.
            n = link(e, 'cause' if e.kind == 'thaw' else 'accord')
            if n in self.onlookers30:
                self.visible_result30(self.onlookers30[n], e)

    def heard_deed30(self, e):
        fact = e.delta['fact']
        x = self.p[e.b]
        y = self.p[e.delta['credit']]
        speaker = self.p[e.a]
        if (not self.adult(x) or x.id == y.id or y.beast or not self.together(x, speaker)
                or (x.id, speaker.id) in self.forgotten):
            return
        key = x.id, fact
        if key in self.opinions30:
            # По истечении срока хранения песни мнение остаётся. Обычный
            # пересказ не сильнее уже услышанного, очевидец может возразить.
            prior = self.opinions30[key]
            if self.log[prior].kind != 'deed_belief':
                return
            origin = self.song_origins[fact]
            if speaker.id == origin.b and link(e, 'chain') == origin.id:
                self.reconsider30(prior, e, y.id, e.delta['win'])
            return
        if (x.id, y.id) in self.forgotten:
            return
        origin = self.song_origins[fact]
        belief = self.take_view30(x, y, fact, e, e.delta['win'], 'song',
                                origin.a, origin.delta['win'], speaker.id)
        # Услышав похвалу или упрёк, находившийся рядом очевидец может
        # возразить. Разговор случится позже, только если оба ещё здесь.
        if (belief in self.actions30 and speaker.id != origin.b
                and self.together(x, self.p[origin.b])):
            self.schedule(1, self.ask_witness30, belief)

    def ask_witness30(self, belief):
        e = self.log[belief]
        x = self.p[e.a]
        fact = e.delta['fact']
        witness = self.p[self.song_origins[fact].b]
        src = self.songs.get(witness.id, {}).get(fact)
        if (self.opinions30.get((x.id, fact)) != belief or not src or src.depth
                or not self.together(x, witness) or (x.id, witness.id) in self.forgotten):
            return
        # Используем старые правила слуха, голоса, чар и памяти рассказчика.
        self.spread_song(witness, x, fact)

    def saw_offer30(self, outcome):
        offer = self.log[link(outcome, 'offer')]
        if not offer or offer.kind != 'beast_offer':
            return
        peril = self.log[link(offer, 'threat')]
        if not peril or peril.loc != offer.loc:
            return
        y = self.p[offer.a]
        if not self.together(y, self.p[offer.b]):
            return
        # Плата заметна со стороны. Что пообещало чудовище взамен,
        # прохожий не слышал. Раньше других интересуется пострадавший.
        bystanders = [self.p[j] for j in self.targets(offer.loc)
                      if self.adult(self.p[j]) and self.together(self.p[j], y)
                      and not self.transformed(self.p[j]) and (j, y.id) not in self.forgotten
                      and 'sight' not in self.scars.get(j, {})]
        if not bystanders:
            return
        x = max(bystanders, key=lambda z: (z.id == peril.b, z.traits[3] + z.traits[1]))
        # Вес доверия и гнева сравним с личной обидой. При равенстве
        # свидетель сомневается и пока не вмешивается.
        trust = x.traits[1] + self.regard(x.id, y.id) + 3*(y.id in x.friends)
        doubt = x.traits[3] + 3*(x.id == peril.b) + 3*(y.id in x.enemies)
        if trust == doubt:
            return
        opinion = self.take_view30(x, y, offer.id, offer, trust > doubt, 'offer',
                                 y.id, outcome.kind == 'accord', 0, trust=trust, doubt=doubt)
        if outcome.kind == 'accord':
            self.onlookers30[outcome.id] = opinion

    def take_view30(self, x, y, fact, evidence, success, topic, actual, won, speaker, **detail):
        """Предмет мнения — кто добился своего и удалось ли ему это.
        Сведения об истине ниже используются только для измерений."""
        n = self.record('deed_belief', x.id, y.id, speaker, why=topic,
                        refs={evidence.id: 'evidence'}, fact=fact, topic=topic,
                        claimed_win=success, true_actor=actual, true_win=won,
                        mistaken=(success, y.id) != (won, actual), **detail)
        self.opinions30[x.id, fact] = n
        if (not self.together(x, y) or self.transformed(x) or x.food or x.blocked > self.t
                or (x.id, y.id) in self.forgotten):
            return n
        # Щедрый слушатель отдаёт цену хлеба, не трогая средства на долги.
        # Резкий человек может публично оскорбить того, кто, по его мнению,
        # подвёл остальных. Пороги 6 из 9 отделяют выраженную склонность.
        paid = 0
        if success:
            if (x.traits[1] < 6 or x.traits[2] > x.traits[1]
                    or self.budget(x) < self.d.LOAF or y.id in x.enemies):
                return n
            paid = self.d.LOAF
        elif (x.traits[3] < 6 or 'voice' in self.scars.get(x.id, {})
              or self.ban(y.id, 'hear') or self.ban(x.id, 'truth')):
            return n
        m = self.record('belief_action', x.id, y.id, why='honor' if success else 'rebuke',
                        refs={n: 'belief'}, paid=paid, topic=topic,
                        mistaken=self.log[n].delta['mistaken'],
                        earlier_injury=self.wronged.get(y.id, {}).get(x.id, 0))
        self.actions30[n] = m
        if paid:
            self._move_cash(x, y, m, paid)
            self.feel(y.id, x.id, 'gratitude', 25, m)
        else:
            self.feel(y.id, x.id, 'hatred', 35, m)
            self.wronged[y.id][x.id] = m
        return n

    def visible_result30(self, belief, proof):
        prior = self.log[belief]
        x = self.p[prior.a]
        fact = prior.delta['fact']
        # Путник видит собственный проход, хотя его уже нет в списке
        # жителей. Оттепель и освобождение замечают только на месте.
        saw = proof.a == x.id if proof.kind == 'safe_road' else self.local(x, proof.loc)
        if (self.opinions30.get((x.id, fact)) != belief or not saw or not x.alive or x.prisoner
                or self.transformed(x) or 'sight' in self.scars.get(x.id, {})):
            return
        self.reconsider30(belief, proof, prior.b, True)

    def reconsider30(self, belief, proof, actor, success):
        old = self.log[belief]
        if (old.b, old.delta['claimed_win']) == (actor, success):
            return
        x, y = self.p[old.a], self.p[old.b]
        action = self.actions30.get(belief, 0)
        # Признать ошибку после публичного поступка труднее. Упрямство
        # влияет именно здесь. Осторожный человек может промолчать,
        # но пересмотреть собственное мнение даже без повторной встречи.
        proud = bool(action and getattr(self, 'stubborn', lambda z: False)(x))
        admit = x.values['justice'] + 4*x.traits[1]
        shame = x.values['fame']//2 if action else 0
        # В мире 31 у поступка бывают конкретные слушатели и убытки.
        costs = {}
        if hasattr(self, 'admission_cost31'):
            costs = self.admission_cost31(belief, action, admit, shame + 30*proud)
            shame += costs['admission_cost']
        deny = admit < shame + 30*proud
        changed = bool(proud and deny and admit >= shame)
        face = self.together(x, y) and (x.id, y.id) not in self.forgotten
        why = 'deny' if deny else 'admit'
        paid = 0
        if (not deny and action and face and 'voice' not in self.scars.get(x.id, {})
                and not self.ban(y.id, 'hear') and not self.ban(x.id, 'truth')):
            why = 'conceal'
            if admit >= 60:
                why = 'retract'
                if self.log[action].why == 'rebuke' and not x.food and self.budget(x) >= self.d.LOAF:
                    paid = self.d.LOAF
                    why = 'repay'
        fact = old.delta['fact']
        m = self.record('reconsider_deed', x.id, y.id, actor, why=why,
                        refs=because((belief,'belief'),(proof.id,'evidence'),(action,'action')),
                        topic=old.delta['topic'], fact=fact, acted=bool(action), accepted=not deny,
                        paid=paid, mistaken=old.delta['mistaken'],
                        corrected=not deny and (actor,success)==(old.delta['true_actor'],old.delta['true_win']),
                        quirk='stubborn' if changed else '', quirk_changed=changed,
                        without_quirk='accept' if changed else '',
                        claimed_win=old.delta['claimed_win'] if deny else success,
                        credit=y.id if deny else actor, **costs)
        self.opinions30[x.id, fact] = m
        if old.why == 'song':
            # Слушатель может помнить автора первой версии. При исправлении
            # снимается только соответствующий след, не другая слава.
            for j in (y.id, actor):
                previous = self.reputation29.get((x.id,j))
                if previous and self.log[previous].delta.get('fact') == fact:
                    self.reputation29.pop((x.id,j))
            self.reputation29[x.id, y.id if deny else actor] = link(old,'evidence') if deny else proof.id
        if paid:
            self._move_cash(x, y, m, paid)
        if why in ('repay','retract') and self.log[action].why == 'rebuke':
            self.feel(y.id, x.id, 'hatred', -35, m)
            if self.wronged[y.id].get(x.id) == action:
                self.wronged[y.id].pop(x.id)
                previous = self.log[action].delta['earlier_injury']
                if previous:
                    self.wronged[y.id][x.id] = previous
