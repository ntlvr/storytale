"""Мир 31. О случившемся спорят люди, которым есть что терять.

Вход — мнение из мира 30. Выход — чужое мнение со своей причиной,
поступок, иногда требование возместить вред. Знание журнала об ошибке
не участвует в выборе слушателя, истца, свидетеля или судьи.
"""
from collections import defaultdict
from engine.model import because
from engine.runtime import SEASON
from .people27 import link


class Rumours:
    def __init__(self, seed, **kw):
        self.audience31 = defaultdict(dict)  # мнение -> пересказ -> принятое мнение или 0
        self.witnesses31 = defaultdict(dict)  # предложение -> очевидец -> что именно видел
        super().__init__(seed, **kw)

    record_kinds = {'accord', 'beast_refusal', 'pardon_captive', 'safe_road', 'thaw'}

    def after_record(self, e):
        # В отличие от прохожего из saw_offer30, спутник был у самого
        # просителя и слышал ответ. Выбираем его в день разговора.
        if e.kind in ('accord', 'beast_refusal'):
            fact = link(e, 'offer')
            if not fact or e.kind == 'beast_refusal' and e.why != 'offer':
                return
            x = self.p[self.log[fact].a]
            for i in dict.fromkeys([*self.kin(x), *x.friends]):
                z = self.p[i]
                if ((i, fact) not in self.opinions30 and self.adult(z) and not z.beast
                        and self.together(x, z) and not self.transformed(z)
                        and not self.ban(i, 'hear') and (i, x.id) not in self.forgotten):
                    e.delta['witness31'] = i
                    self.witnesses31[fact][i] = e.id
                    break
            return
        deal = link(e, 'cause' if e.kind == 'thaw' else 'accord')
        fact = link(self.log[deal], 'offer') if deal else 0
        if not fact:
            return
        # Свидетели исполнения — отпущенный пленник, прошедший путник
        # или жители, заставшие оттепель. Для путника дорога уже началась.
        ids = self.targets(e.loc) if e.kind == 'thaw' else [e.b if e.kind == 'pardon_captive' else e.a]
        for i in ids:
            z = self.p[i]
            if (self.adult(z) and z.alive and not z.beast and i not in self.stone
                    and not self.transformed(z) and 'sight' not in self.scars.get(i, {})):
                self.witnesses31[fact][i] = e.id

    def can_tell31(self, x, y):
        return (self.together(x, y) and (x.id, y.id) not in self.forgotten
                and (y.id, x.id) not in self.forgotten and not self.transformed(x)
                and not self.transformed(y) and 'voice' not in self.scars.get(x.id, {})
                and not self.ban(y.id, 'hear') and not self.ban(x.id, 'truth'))

    def take_view30(self, x, y, fact, evidence, success, topic, actual, won, speaker, **detail):
        n = super().take_view30(x, y, fact, evidence, success, topic, actual, won, speaker, **detail)
        action = self.actions30.get(n)
        # Два перехода по близким связям. Дальше песня распространяется
        # прежним способом. Не размножаем каждый случайный услышанный куплет.
        if detail.get('depth31', 0) < 2 and (action or topic == 'offer' or x.values['fame'] >= 75):
            self.schedule(2, self.tell31, n)
        if (action and not success and y.values['justice'] + 4*y.traits[3] >= 55
                and self.adult(y) and self.can_tell31(y, x)):
            # Даже заслуженно обруганный вправе спорить. Если доказательства
            # не в его пользу, он только подтвердит слова обидчика.
            inquiry = self.record('seek_proof', y.id, x.id, why=topic,
                                  refs={n:'belief', action:'action'}, fact=fact)
            self.schedule(7, self.present31, inquiry, 0)
        return n

    def tell31(self, belief):
        e = self.log[belief]
        x = self.p[e.a]
        fact = e.delta['fact']
        if (self.opinions30[x.id, fact] != belief or not self.local(x, x.home)
                or (x.id, e.b) in self.forgotten or self.ban(x.id, 'lie') or x.taboo == 'truth'):
            return
        kin = set(self.kin(x))
        contacts = []
        for i in self.targets(x.home):
            if (i in (x.id, e.b, e.c, self.log[fact].a) or (i, fact) in self.opinions30
                    or fact in self.songs.get(i, {}) or i in self.witnesses31.get(fact, {})
                    or (i, e.b) in self.forgotten):
                continue
            z = self.p[i]
            if z.beast or not self.adult(z) or not self.can_tell31(x, z):
                continue
            graduation = self.teachers29.get((i, self.profession(z)))
            if graduation and self.log[graduation].b == x.id:
                tie, source = 'pupil', graduation
            elif i in kin:
                tie, source = 'kin', 0
            elif i in x.friends:
                tie, source = 'friend', x.friends[i]
            else:
                continue
            trust = self.regard(i, x.id) + z.traits[1] + 3*(tie == 'pupil')
            contacts.append((trust, i, tie, source))
        # Педагог или близкий может убедить, но обиду ученик не забудет.
        # Известность рассказчика влияет на число собеседников.
        for trust, i, tie, source in sorted(contacts, reverse=True)[:1 + (x.values['fame'] >= 65)]:
            z = self.p[i]
            success = e.delta['claimed_win']
            doubt = (z.traits[3] if success else z.traits[1]) + 5*(x.id in z.enemies)
            if not success:
                doubt += max(0, self.regard(i, e.b))
            accepted = trust >= doubt
            msg = self.record('deed_retold', x.id, i, e.b, why=tie, fact=fact,
                              refs=because((belief,'belief'), (self.actions30.get(belief),'action'),
                                           (source,'connection')), credit=e.b, win=success,
                              trust=trust, doubt=doubt, accepted=accepted, mistaken=e.delta['mistaken'])
            self.audience31[belief][msg] = 0
            if accepted:
                if e.why == 'song':
                    self.reputation29[i, e.b] = msg
                self.audience31[belief][msg] = self.take_view30(
                    z, self.p[e.b], fact, self.log[msg], success, e.why,
                    e.delta['true_actor'], e.delta['true_win'], x.id,
                    depth31=e.delta.get('depth31', 0)+1)

    def admission_cost31(self, belief, action, admit, threshold):
        """У сказанного есть слушатели, у подарка — цена в собственных
        свободных деньгах. Показываем случаи, когда именно это изменило выбор."""
        x = self.p[self.log[belief].a]
        public = len(self.audience31.get(belief, {}))
        sunk = self.log[action].delta['paid'] if action else 0
        cost = public*(6 + x.values['fame']//10)
        if sunk:
            cost += 5 + x.traits[2] + 15*sunk//(sunk + max(0, self.budget(x)))
        return dict(admission_cost=cost, public_count=public, sunk=sunk,
                    loss_changed=threshold <= admit < threshold+cost)

    def reconsider30(self, belief, proof, actor, success):
        super().reconsider30(belief, proof, actor, success)
        old = self.log[belief]
        n = self.opinions30[old.a, old.delta['fact']]
        if n == belief:
            return
        audience = self.audience31.get(belief, {})
        self.log[n].refs.update({m:'audience' for m in audience})
        if self.log[n].why in ('repay', 'retract', 'admit'):
            for other in audience.values():
                if other:
                    self.schedule(1, self.correct31, n, other)

    def correct31(self, answer, belief):
        prior, old = self.log[answer], self.log[belief]
        fact = old.delta['fact']
        actor, success = prior.delta['credit'], prior.delta['claimed_win']
        x, z = self.p[prior.a], self.p[old.a]
        if (self.opinions30[z.id, fact] == belief and self.can_tell31(x, z)
                and (z.id, actor) not in self.forgotten and (x.id, actor) not in self.forgotten):
            n = self.record('rumour_retract', x.id, z.id, actor, why=old.why,
                            refs={answer:'correction', belief:'belief'}, fact=fact,
                            win=success, credit=actor)
            self.reconsider30(belief, self.log[n], actor, success)

    def witnesses_for31(self, fact):
        if fact in self.song_origins:
            first = self.song_origins[fact]
            version = self.songs.get(first.b, {}).get(fact)
            if version and version.depth == 0 and version.expires > self.day:
                yield self.p[first.b], first, first.a, first.delta['win']
        for i, n in self.witnesses31.get(fact, {}).items():
            proof = self.log[n]
            yield self.p[i], proof, self.log[fact].a, proof.kind != 'beast_refusal'

    def present31(self, inquiry, attempt):
        ask = self.log[inquiry]
        y, x = self.p[ask.a], self.p[ask.b]
        belief, action = link(ask, 'belief'), link(ask, 'action')
        fact = ask.delta['fact']
        current = self.opinions30[x.id, fact]
        if (current != belief and self.log[current].why in ('repay', 'retract')
                or not x.alive or not y.alive):
            return
        for z, source, actor, success in self.witnesses_for31(fact):
            if (not self.can_tell31(y, x) or not self.can_tell31(z, y)
                    or not self.can_tell31(z, x) or (z.id, actor) in self.forgotten
                    or (x.id, actor) in self.forgotten):
                continue
            disputed = (actor, success) != (y.id, False)
            n = self.record('present_proof', y.id, x.id, z.id, why=source.kind,
                            refs={inquiry:'inquiry', source.id:'testimony'}, fact=fact,
                            credit=actor, win=success, disputed=disputed)
            if not disputed:
                return
            if current == belief:
                self.reconsider30(belief, self.log[n], actor, success)
            answer = self.opinions30[x.id, fact]
            if self.log[answer].why not in ('repay', 'retract'):
                self.hearing31(y, x, z, n, answer, action)
            return
        # У свидетеля могли закончиться поездка или плен. Проверяем
        # повторно, без записи мнимых встреч в журнал.
        if attempt < 2:
            self.schedule(SEASON, self.present31, inquiry, attempt+1)

    def hearing31(self, y, x, witness, proof, answer, action):
        # Отказ от извинений оставляет обиду. Суд может взыскать цену
        # хлеба, но не меняет мнение человека принудительно.
        if y.values['justice'] < 50 or self.ban(y.id, 'trial'):
            return
        i = self.court_officer(y, x)
        if not i or i == witness.id:
            return
        judge = self.p[i]
        if (not self.can_tell31(y, judge) or not self.can_tell31(witness, judge)
                or not self.can_tell31(judge, x) or self.ban(i, 'trial')):
            return
        request = self.record('request_hearing', y.id, x.id, i, why='slander',
                              refs={proof:'evidence', answer:'reply'})
        paid = 0 if x.food else min(self.d.LOAF, max(0, self.budget(x)))
        n = self.record('defamation_verdict', i, y.id, x.id, why='damages' if paid else 'censure',
                        refs={request:'petition', action:'action'}, paid=paid)
        if paid:
            self._move_cash(x, y, n, paid)
        self.feel(y.id, x.id, 'hatred', -20 if paid else -10, n)
        self.feel(x.id, y.id, 'hatred', 10, n)
