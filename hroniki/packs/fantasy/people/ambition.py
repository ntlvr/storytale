"""Когда ради силы стоит рисковать жизнью. Сами обеты и цели уже есть в мире."""
from ..things.anatomy import GIFTS


class Motives:
    def combat_reason38(self, x, kind, arc):
        # Разящий взгляд бесполезен против доспехов. Выигранный бой,
        # закончившийся плен и погасшая вражда больше не оправдывают риск.
        if self.ban(x.id, 'attack') or (kind == 'basilisk' and 'sight' in self.scars.get(x.id, ())):
            return
        if arc:
            vow = self.log[arc.vow]
            candidates = [(arc.key, vow.b, vow.c, arc.vow, arc.failures)]
        else:
            # Конкретное поручение бывает и у жителя без большого обета.
            candidates = [(g.key, g.b, g.c, g.start, 0) for g in x.goals
                          if not (g.end or g.cancelled) and g.key in ('hunt','avenge','save','revolt')]
        for key, i, ward, source, failures in candidates:
            foe = self.p.get(i)
            if not source or not foe or not foe.alive or i == x.id or i in x.friends:
                continue
            if key == 'save':
                captive = self.p.get(ward)
                if (not captive or not captive.alive or captive.prisoner != i
                        or (x.id, ward) in self.excluded):
                    continue
            if key == 'revolt' and (not self.ruler(i) or x.simple):
                continue
            if key == 'hunt' and not foe.beast:
                continue
            if kind == 'basilisk' and foe.equipment['armor']:
                continue
            own, enemy = self.strength(x), self.strength(foe)
            if failures or own <= enemy:
                return dict(motive=key, reason=source, foe=i, ward=ward, own=own,
                            opposition=enemy, failures=failures)

    def patient35(self, x, organ):
        if not super().patient35(x, organ):
            return False
        # Чисто боевые дары. Мозг тролля лечит, железа и сердце жар-птицы
        # защищают от чумы, в том числе ещё до первого заболевания.
        if organ.kind in ('hoard','basilisk'):
            arc = self._organ_intent(x, organ.kind)
            return bool(self.combat_reason38(x, organ.kind, arc))
        return True

    def consent(self, x, o, healer, a):
        details = {}
        key = x.id, o.id, healer.id
        old = self.consents.get(key)
        if o.kind in ('hoard','basilisk'):
            details = self.combat_reason38(x, o.kind, a)
            # В дороге первоначальная цель могла пропасть. Согласие
            # на одну операцию не переиспользуем ради другой цели.
            if not details:
                return False
            if old and self.log[old].delta['reason'] != details['reason']:
                self.consents.pop(key)
                return False
        ok = super().consent(x, o, healer, a)
        n = self.consents.get(key)
        if n and n != old:
            e = self.log[n]
            e.delta.update(effect=GIFTS[o.kind].effect, **details)
            if details:
                e.refs.setdefault(details['reason'], 'purpose')
        return ok

    def offer_price(self, x, target, ward, wish, refs, price, due):
        n = super().offer_price(x, target, ward, wish, refs, price, due)
        if price == 'child_years':
            # Должник с самого начала один. Названный ребёнок не заключал
            # договора. До решения известно и то, кто платит при его гибели.
            self.log[n].delta.update(debtor=x.id, years=10, fallback=x.id,
                                     fallback_if=('dead', 'beast'))
        return n

    def apply_rule(self, x, n, op, arg, cause, other):
        if op == 'age_child' and (j := self.log[n].delta.get('person')):
            y = self.p[self.returned37.get(j, j)]
            payment = self.log[n]
            payment.delta['debtor'] = x.id
            if not y.alive:
                payment.delta['fallback_reason'] = 'dead'
                if y.death:
                    payment.refs.setdefault(y.death, 'death_of_child')
            elif y.beast:
                payment.delta['fallback_reason'] = 'beast'
                if y.id in self.turned35:
                    payment.refs.setdefault(self.turned35[y.id], 'change_of_child')
        return super().apply_rule(x, n, op, arg, cause, other)
