"""Круг 24.3. Главы жизни с причинами: откуда у мирного человека сила и за что дрались.

Зачем. PV о книгах 24.2: «он же плотник, как он так долго вывозил? прокачался?» и
«почему сыроварка однорукая вообще в бою участвовала?» Журнал это знал: плотник
Каром к тому времени стал паладином, а сыроварку Желару трижды грабила одна и та
же женщина. Книга этого не говорила. Здесь добавлены недостающие главы и справки.

Поток данных: журнал -> `Life(w).chapters(h)` (как в `chapters243`, плюс грабёж и
то, что стало с героем после смерти) -> `weave244` -> `tell244.Teller`, который
спрашивает `strength`, `fight`, `song` и `afterlife`.
"""
from collections import defaultdict

from .chapters243 import Life as Old

# Кому не нужно объяснять, откуда умение драться.
FIGHTERS = ('воин', 'воительница', 'рыцарь', 'стражник', 'стражница', 'всадник', 'всадница', 'наездник', 'наездница',
            'охотник', 'охотница', 'лучник', 'лучница', 'маг', 'чародей', 'колдунья', 'волшебница', 'следопыт', 'следопытка')
HOME = ('underworld', 'cleanse', 'bridge', 'egg', 'undying')
OWN = ('сделка', 'своя душа', 'стал чудовищем')
AFTER = 5       # лет после смерти: позже читатель героя уже забыл


class Life(Old):
    def chapters(self, h):
        out = super().chapters(h)
        out.extend(self.robbery())
        out.extend(self.hunted())
        for c in out:
            # Сходить за душой матери, очистить поле от порчи, продать дьяволу смех
            # ради сына — волшебная, но личная забота. Эпика начинается там, где
            # войско, дракон, поход в ад за чужими душами или трон.
            if c.key in OWN or c.key == 'подвиг' and c.d['feat'] in HOME:
                c.epic = False
        # Порядок по концу главы: месть, тянувшаяся 15 лет, завершается после сделки внутри неё.
        out.sort(key=lambda c: (c.z, c.a))
        return out

    def robbery(self):
        """Героя ограбили, и он пошёл за своим (attack/recover). Прошлые грабежи — числом."""
        raids = [e for e in self.mine if e.kind == 'rob' and e.b == self.h and self.human(e.a)]
        for n, e in enumerate(raids):
            goes = [x for x in self.mine if x.kind == 'attack' and x.why == 'recover' and x.a == self.h and x.b == e.a
                    and self.ref(x, 'motive') is e]
            if not goes:
                continue
            win = self.kid(goes[0], 'win')
            won = bool(win) and win.delta['winner'] == self.h
            yield self.ch('ограблен', [e, goes[0], win], [e.a], mass=1.5,
                          d=dict(rob=e, go=goes[0], win=win, won=won, times=sum(x.a == e.a for x in raids[:n+1])))

    def hunted(self):
        """Герою приходили мстить, а он отбился. lie — мститель поверил ложному слуху.

        news.delta.fact — само убийство, belief — на кого подумали, true — кто виноват.
        """
        groups = defaultdict(list)
        for e in self.mine:
            if e.kind == 'attack' and e.why == 'avenge' and e.b == self.h and self.human(e.a):
                news = self.ref(e, 'motive')
                if news and news.kind == 'news' and 'fact' in news.delta and self.L[news.delta['fact']].kind == 'kill':
                    groups[e.a, news.id].append(e)
        for (foe, n), raids in groups.items():
            wins = [self.kid(e, 'win') for e in raids]
            if not all(x and x.delta['winner'] == self.h for x in wins):
                continue
            dead = self.L[self.L[n].delta['fact']]
            fates = [next((x for x in self.kids[x.id] if x.kind in ('kill', 'spare', 'capture') and x.a == self.h and x.b == foe), None) for x in wins]
            lie = dead.a != self.h
            yield self.ch('мстили герою', [*raids, *wins, *fates], [foe, dead.b], mass=3 if lie else 1.5,
                          d=dict(raids=raids, wins=wins, fates=fates, dead=dead, lie=lie, foe=foe))

    def later(self, ids, foes):
        """Развязка, которую книга скрыла бы: герой и враг из foes убили друг друга, а в ids этого нет."""
        return next((e for e in self.of[self.h] if e.kind == 'kill' and e.id not in ids
                     and (e.a == self.h and e.b in foes or e.b == self.h and e.a in foes)), None)

    # ---------- справки для рассказчика ----------
    def strength(self, h, before):
        """Последнее звание героя до события before (hero_promotion). None — его нет.

        why — путь (knight, mage, hunter, paladin, barbarian, necromancer), delta.rank —
        ступень 1–3, delta.origin — поступок, за который звание получено.
        """
        return next((e for e in reversed(self.of[h]) if e.id < before and e.kind == 'hero_promotion' and e.a == h), None)

    def fight(self, e):
        """Начало боя (attack), к которому относится измена, пленение или убийство."""
        for tag in ('contest', 'blow', 'result'):
            x = self.ref(e, tag)
            if x and x.kind == 'attack':
                return x
            if x and x.kind == 'win':
                return self.fight(x)
        return None

    def song(self, vow):
        """Песня о чужом подвиге, после которой герой решился (legend_inspire)."""
        call = self.ref(vow, 'cause')
        song = self.ref(call, 'cause') if call and call.kind == 'epic_call' else None
        return song if song and song.kind == 'legend_inspire' and song.why != 'epic_fail' else None

    def afterlife(self, h):
        """Мёртвого героя забрали в войско мертвецов не позже AFTER лет."""
        end = self.died.get(h)
        rise = next((e for e in self.of[h] if end and e.id > end.id and e.kind == 'dead_rise' and e.b == h), None)
        return rise if rise and rise.day-end.day <= AFTER*360 else None

    def odds(self, end):
        """Во что герой оценил свои шансы перед боем (risk.expected, 0–1), который кончился событием end."""
        start = self.fight(end)
        risk = self.ref(start, 'risk') if start else None
        return risk.delta.get('expected') if risk and risk.a == self.h else None

    def scent(self, kill):
        """Рана, на запах крови которой пришло чудовище (peril.wounded): (кто ранил, событие) или None."""
        blow = self.ref(kill, 'blow')
        n = blow.delta.get('wounded') if blow and blow.kind == 'peril' else 0
        if not n:
            return None
        e = self.L[n]
        # У укуса виновник a, у раны в бою (wound, relic_will) a — раненый, b — кто ранил.
        by = e.a if e.kind == 'harm_choice' else e.b if e.kind in ('wound', 'relic_will') else 0
        return (by, e) if by else None

    def freed(self, cell):
        """Как герой вышел из плена cell (capture): ransom, release, free или его победа при побеге."""
        for e in self.of[self.h]:
            if e.id > cell.id and (e.kind in ('ransom', 'release', 'free') and e.delta.get('free') == self.h
                                   or e.kind == 'win' and e.why == 'escape' and e.delta['winner'] == self.h):
                return e
        return None

    def reign(self, crown):
        """Чем кончилось правление героя, добытое силой: (прошлая неудачная попытка, наследник).

        Наследник — событие crown/inheritance, если герой умер не позже AFTER лет после победы.
        """
        lost = next((e for e in self.of[self.h] if e.id < crown.id and e.kind == 'win' and e.why == 'revolt'
                     and e.a == crown.b and e.b == self.h), None)
        heir = next((e for e in self.of[self.h] if e.id > crown.id and e.kind == 'crown'), None)
        if not heir or heir.why != 'inheritance' or heir.b != self.h or heir.day-crown.day > AFTER*360:
            heir = None
        return lost, heir
