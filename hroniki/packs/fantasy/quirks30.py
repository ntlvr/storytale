"""Мир 30. Цена привычек.

Житель уже имеет причуду (odd), ценности и личный опыт. Новый жребий
не нужен. Сравниваем решение с исходным в тех же условиях и помечаем
только изменившийся выбор. Никакая причуда не меняет силу удара,
доступность ремесла, цену товара и остаток в кошельке сама по себе.
"""
from engine.model import because
from engine.runtime import SEASON, YEAR


class Quirks:
    def __init__(self, seed, **kw):
        self.last_defeat30 = {}
        self.quirk_history = {}
        super().__init__(seed, **kw)

    @staticmethod
    def stubborn(x):
        """Публично отказаться от слов трудно тщеславному человеку.
        Злопамятный особенно держится за обвинение, если любит мстить."""
        return ((x.odd == 'feud' and x.traits[3] >= 5)
                or x.odd == 'fame' and x.values['fame'] >= 50)

    def word_matters(self, x, y, promise):
        # Вызывается, когда человек в силах выполнить обещание, но ему
        # выгодно нарушить его. Для педанта данное слово само по себе
        # довод. Сравниваем верность и справедливость с жадностью по
        # шкале черт 0–9. Усиление велико, но скупость может перевесить.
        if not promise.delta['amount'] or (x.id,y.id) in self.forgotten:
            return False
        return (x.odd == 'oath'
                and 5 + x.traits[1] + x.values['justice']//20 >= x.traits[2])

    def commission(self, x, smith):
        # Обычный заказ у доступного мастера. Скупец откладывает даже
        # полезную покупку, если после неё останется меньше его запаса.
        # Кредиторы и еда уже вычтены из бюджета. Старый предмет остаётся
        # у владельца. Издалека не выдумываем встречу с кузнецом.
        order = super().commission(x,smith)
        if not order or x.odd != 'gold' or not self.together(x,smith):
            return order
        slot,item = order
        price = self.price(x,'ordinary') * 2**(item.quality-1)
        available = self.budget(x)
        # Чем дороже человеку деньги, тем больше заработков он бережёт.
        reserve = self.d.JOB_PAY * (2 + x.traits[2] + x.values['wealth']//10)
        if not (price <= available < price + reserve):
            return order
        need = ('tool',x.career.last) if slot == 'tool' else self.arm_reason(x)
        self.record('defer_order',x.id,smith.id,why='reserve',
            refs=because((smith.career.last,'practice'),(need[1] if need else 0,'need')),
            quirk='hoard',quirk_changed=True,without_quirk='outfit',
            item=item.name,slot=slot,price=price,available=available,reserve=reserve)

    def resolve_limit(self,x,y,act,ward,limit,data):
        before = super().resolve_limit(x,y,act,ward,limit,data)
        if x.beast or not self.local(x,x.home) or not self.adult(x):
            return before
        # Сдвиг на 10–15 пунктов сравним с четырьмя-пятью ступенями
        # смелости. Плата за причуду может быть как лишним риском, так
        # и упущенным шансом. Бегство из плена сюда не попадает.
        proof = audience = 0
        if (act in ('aid','join','save') and data.get('influence') == 'obligation'
                and (x.odd in ('mercy','oath') or x.traits[1] >= 8)):
            kind,shift,proof = 'gratitude',-.15,data['obligation']
        elif x.odd == 'fame' and act in ('duel','hunt','revolt','rule','save','aid','join'):
            # Нужен настоящий зритель у места принятия решения.
            audience = next((i for i in self.targets(x.home) if i not in
                (x.id,y.id if y else 0,ward) and self.adult(self.p[i])),0)
            if not audience:
                return before
            kind,shift = 'vanity',-.12
        elif x.odd == 'rebel' and act in ('aid','join','raid') and x.service and (
                act == 'raid' or ward == x.service):
            kind,shift,proof = 'defiance',.13,x.oath
        elif x.odd == 'feud' and act == 'avenge' and y and y.id in x.enemies:
            kind,shift,proof = 'grudge',-.10,x.enemies[y.id]
        else:
            # Суеверный принимает сезон своего прежнего поражения за
            # дурную примету даже против совсем другого противника.
            proof = self.last_defeat30.get(x.id)
            if not proof or x.values['knowledge'] >= 40 or act not in ('hunt','aid','join','duel'):
                return before
            last = self.log[proof]
            if self.day-last.day < YEAR or self.day//SEASON%4 != last.day//SEASON%4:
                return before
            kind,shift = 'omen',.14

        def adjust(value):
            return max(.025,min(.99,value+shift))
        # Для отдельного сравнения с прошлым (мир 29) оставляем причуду
        # в обоих вариантах. Исключение — сама благодарность за долг,
        # которой без этого долга нет.
        if 'prior_limit' in data and kind != 'gratitude':
            data['prior_limit'] = adjust(data['prior_limit'])
        data.update(quirk_limit=before,quirk=kind,quirk_reason=proof,audience=audience)
        return adjust(before)

    @staticmethod
    def check_quirk(data,estimate,strong,resolve,take):
        before = data['quirk_limit']
        # Формула из Courage.weigh. Сильная причина допускает риск,
        # который напугал бы этого же жителя при обычной ставке.
        old = estimate >= before or bool(strong and estimate >= max(.025,before-.19-.36*resolve))
        if old != take:
            data.update(quirk_changed=True,without_quirk=old)
        else:
            for key in ('quirk_limit','quirk','quirk_reason','audience'):
                del data[key]

    @staticmethod
    def verdict_bias(x):
        # Цена долга в Ties.mercy_scores равна 6–10. Здесь тот же масштаб.
        # Предпочтение не создаёт отсутствующий вариант. Без судьи даже
        # поклонник порядка не может отвести обидчика в суд.
        if x.odd == 'gold':
            return 'hoard','payment',6+x.traits[2]//2
        if x.odd == 'mercy':
            return 'mercy','spare',8
        if x.odd == 'feud':
            return 'grudge','kill',6+x.traits[3]//2
        if x.values['justice'] >= 85 and x.traits[1] >= 6:
            return 'order','court',9
        return '',None,0

    def mercy_scores(self,x,y,scores):
        super().mercy_scores(x,y,scores)
        _,key,extra = self.verdict_bias(x)
        if key in scores:
            scores[key] += extra

    record_kinds = {'win','judgement','risk','defer_order','kept_word','reconsider_deed'}

    def after_record(self,e):
        if e.kind == 'win':
            if not self.p[e.b].beast:
                self.last_defeat30[e.b] = e.id
            return
        d = e.delta
        if e.kind == 'judgement':
            kind,key,extra = self.verdict_bias(self.p[e.a])
            if key != e.why:
                return
            scores = dict(d['scores'])
            scores[key] -= extra
            old = max(scores,key=scores.get)
            if old != e.why:
                d.update(quirk=kind,quirk_changed=True,without_quirk=old)
        if not d.get('quirk_changed'):
            return
        if d.get('quirk_reason'):
            e.refs.setdefault(d['quirk_reason'],'quirk_reason')
        # Ссылка показывает повторение одной привычки. Не выдаём
        # предыдущий случай за причину сегодняшнего поступка.
        key = e.a,d['quirk']
        if key in self.quirk_history:
            e.refs.setdefault(self.quirk_history[key],'same_quirk')
        self.quirk_history[key] = e.id
