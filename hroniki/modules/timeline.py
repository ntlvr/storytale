"""Редкий индекс изменений. Его заполняет читатель журнала конкретного жанра.

Положение после записи n включает саму запись, положение до неё спрашивают
на n-1. В один день может пройти несколько перемен. Поэтому храним номера,
а не даты. Начальные факты имеют источник 0 и не образуют причинных ссылок.
"""
from bisect import bisect_right
from collections import defaultdict


class Timeline:
    """Объект и ключ признака могут быть любыми хешируемыми значениями.

    Адаптер передаёт только неизменяемые значения. Срез at() отдаёт новую
    оболочку, история при этом остаётся общей для всех найденных историй.
    """

    def __init__(self, log):
        self.log = log
        self._rows = defaultdict(dict)
        self.by_kind = defaultdict(list)
        self.by_person = defaultdict(list)

    def index(self, e):
        """Список упоминаний для сверки с первоисточником.

        Совпадение участника не устанавливает причинность. why, refs и delta
        удобнее читать из log[id], чем копировать их на весь срок поиска.
        """
        self.by_kind[e.kind].append(e.id)
        for i in {e.a, e.b, e.c, *e.affected}:
            if i:
                self.by_person[i].append(e.id)

    def end_of_day(self, day):
        """Для дневника с пустой нулевой ячейкой и днями по возрастанию."""
        return bisect_right(self.log, day, lo=1, key=lambda e: e.day) - 1

    def set(self, entity, key, n, value):
        """Читатель идёт по порядку записей. Повторное свидетельство
        прежнего состояния не меняет номера, которым оно было создано.
        """
        series = self._rows[entity].setdefault(key, [])
        if series and series[-1][0] == n:
            series.pop()
        if not series or series[-1][1] != value:
            series.append((n, value))

    def update(self, entity, n, **facts):
        for key, value in facts.items():
            self.set(entity, key, n, value)

    def membership(self, entity, key, n, member, present=True):
        """Для малых групп. У каждого изменения собственная версия множества."""
        old = self.get(entity, key, n, frozenset())
        self.set(entity, key, n, old | {member} if present else old - {member})

    @staticmethod
    def _row(series, n):
        # Короткий кортеж с номером n+1 идёт перед любым фактом с этим
        # номером. Python не приходится сравнивать значения разных типов.
        if series:
            pos = len(series) if series[-1][0] <= n else bisect_right(series, (n + 1,))
            if pos:
                return series[pos - 1]

    def get(self, entity, key, n, default=None):
        row = self._row(self._rows.get(entity, {}).get(key), n)
        return row[1] if row else default

    def source(self, entity, key, n):
        row = self._row(self._rows.get(entity, {}).get(key), n)
        return row[0] if row else 0

    def at(self, entity, n):
        return {key: row[1] for key, series in self._rows.get(entity, {}).items()
                if (row := self._row(series, n))}
