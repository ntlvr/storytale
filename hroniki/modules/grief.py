"""Личная утрата. Не знает ни календаря, ни существ, ни способов помощи.

Жанр приносит известие, доступные действия и функцию выбора. Истинный
виновник сюда вообще не попадает. Подозрение можно снять новой уликой.
Одна беда может иметь нескольких свидетелей, решение у каждого своё.
"""
from dataclasses import dataclass, field


@dataclass
class Loss:
    source: int                 # что случилось, для проверки причин
    kind: str
    person: int                 # кого потерял или кому нужна помощь
    evidence: int               # откуда сам узнал
    suspect: int = 0
    confidence: int = 0
    impact: int = 0
    previous: int = 0
    lessons: int = 0            # сколько раз учился ради этого дела
    tried: set = field(default_factory=set)

    def learn(self, evidence, suspect, confidence):
        """Достоверное новое имя отменяет прежнее обвинение. Повтор
        одного известия не даёт ещё одной попытки с теми же доводами."""
        if confidence <= self.confidence:
            return False
        changed = self.suspect != suspect
        self.suspect, self.evidence, self.confidence = suspect, evidence, confidence
        return changed

    def choose(self, choose, reasons):
        """Храним и проигравшие доводы. Нельзя после отказа снова просить
        того же человека или по второму разу оплачивать один и тот же урок."""
        options = {k: score for k, score in reasons.items()
                   if score is not None and k not in self.tried}
        decision = choose(options)
        if decision:
            self.tried.add(decision)
        return decision, options


def threshold(ambition):
    # Шкала та же, что у долгих намерений: 80 — порог, одна ступень
    # честолюбия заменяет 10 единиц внешнего толчка.
    return 80 - 10 * ambition


def impact(base, loyalty, importance, hardship, attachment):
    # Важность человека или дома (0..100) даёт до 25 очков,
    # верность (0..9) до 18, личная привязанность до 10.
    # Два человека с одинаковыми ценностями по-разному переживут смерть
    # любимого и того, с кем враждовали. Нищета учитывается отдельно.
    return min(100, base + 2*loyalty + importance//4 + hardship
               + max(-10, min(10, attachment//10)))


def motives(x, loss, *, danger, dependent, alone, poor, excused=False):
    """Сила желания на общей шкале выбора. Наличие денег, свидетеля и
    помощника проверяет вызывающий код, здесь нет всеведущего наблюдателя.
    Обычный довод весит около 40. Черта 0..9 даёт до 27, ценность до 25,
    обстоятельство — примерно треть размаха личного опыта (12).
    Кто уже учился ради мести, того опасность не останавливает так, как
    новичка: подготовка — такое же обстоятельство, 12. Второй и третий урок
    прибавляют не решимость, а умение, его учтёт оценка сил перед боем.
    excused — помощник отказал из-за явной опасности, винить его труднее."""
    brave, loyal, greedy, angry = x.traits
    v = x.values
    fear = 9-brave
    doubt = (100-loss.confidence)//4
    return dict(
        avenge=12+3*angry+2*brave+v['justice']//5-doubt-12*danger+12*bool(loss.lessons),
        train=9+2*angry+brave+v['knowledge']//5+12*danger-2*greedy,
        ask=10+2*loyal+v['justice']//5+fear+12*danger,
        seek=10+v['knowledge']//5+v['justice']//6+doubt,
        leave=9+2*fear+v['freedom']//5+12*danger+12*poor-24*(x.odd=='home'),
        care=10+2*loyal+v['family']//4+12*dependent-greedy,
        blame=16+3*angry+v['justice']//5-12*excused,
        restore=7+2*loyal+v['family']//4+loss.impact//6-2*greedy,
        break_down=loss.impact//4+2*fear+12*alone+12*poor,
        accept=20+2*(9-angry)+v['freedom']//6+12*(x.odd=='mercy')-loss.impact//8)
