"""Повторный поиск на фиксированной карте с меняющимися заставами и льдом."""
from .travel import SEASON


class RouteMemo:
    def init_map(self):
        super().init_map()
        self._forts = tuple(s for s in self.s.values() if s.gate)
        self._roads = {}
        self._steps = {}

    def _border(self, x):
        # Своя застава пропускает всегда. Номер пролома нужен для истории пути.
        clan = -1 if x.beast else x.clan
        return tuple(0 if s.group == clan else -1 if s.wall else s.breach+1 for s in self._forts)

    def path(self, x, dest):
        if self.means(x,"flight"):
            return super().path(x,dest)
        key = (x.home, dest, self._border(x))
        if key not in self._steps:
            if len(self._steps) >= 8192:
                self._steps.clear()
            self._steps[key] = super().path(x,dest)
        distance, links = self._steps[key]
        return distance, links.copy()

    def itinerary(self, x, src, dest, mode):
        if src == dest or mode == "flight":
            return super().itinerary(x,src,dest,mode)
        key = (src, dest, mode, self.day//SEASON%4 == 3,
               self._border(x), frozenset(self.ice))
        if key not in self._roads:
            if len(self._roads) >= 8192:
                self._roads.clear()
            self._roads[key] = super().itinerary(x,src,dest,mode)
        return self._roads[key]
