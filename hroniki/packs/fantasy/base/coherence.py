"""Мир 32. Кому доступно действие и что человек мог видеть лично."""
from ..data.arts import GIFTS


class Coherence:
    def add(self, site, age, female, parents=(), beast=''):
        x = super().add(site, age, female, parents, beast)
        if beast:
            # Общий конструктор жителя выбирал человеку и существу одно
            # из ремёсел. Даже у феи сила могла зависеть от случайного
            # жребия кузнеца, у дракона в журнале появлялась мечта о службе.
            # Жребий оставляем общему конструктору для воспроизводимости,
            # но при выдаче существа убираем все следы человеческого дела.
            x.job = None
            x.dream = ''
            x.odd = 'beast'
            # Логовным существам awaken и начальная расстановка назначат
            # собственные силы. Для лесных берём силу вида, базовая — два.
            x.skills = [GIFTS.get(beast, {}).get('force', 2), 2, 2, 1]
        # Превратившиеся позже люди сохраняют прошлое вместе с ремеслом.
        return x

    def die(self,y,n,killer=None):
        super().die(y,n,killer)
        if y is not self.devil:
            return
        # У врат и невольников был один хозяин. С его смертью
        # прекращаются набеги и сбор дани. Уже запущенное заклятие
        # сделки живёт до обещанного срока, старые увечья остаются.
        closed=self.record('hell_closed',killer.id if killer else 0,y.id,why='death',
            loc=self.log[n].loc,many=list(self.souls),gates=list(self.portals),
            refs={n:'death',**{j:'gate' for j in self.portals.values()},
                  **{j:'soul' for j in self.souls.values()}})
        self.saved_souls.update(dict.fromkeys(self.souls,closed))
        self.souls.clear()
        self.breach=0
        self.portals.clear()
        self.demon_horde.clear()

    def genie_client32(self, x, genie):
        # В отличие от дьявола джинн не приходит по призыву. Все три
        # сделки (лечение, корона и выкуп) предполагают личную встречу
        # с плательщиком. Сам пленник может находиться далеко.
        return (self.together(x, genie) and not self.transformed(x)
                and 'voice' not in self.scars.get(x.id, {}) and not self.ban(x.id, 'hear'))

    def saw_deed32(self, witness, event, actor):
        # Нужен источник именно первого свидетельства. Слепой слушатель
        # всё ещё может запомнить чужой рассказ и передать его дальше.
        return (self.local(witness, event.loc) and witness.id not in self.stone
                and not self.transformed(witness) and 'sight' not in self.scars.get(witness.id, {})
                and (witness.id, actor) not in self.forgotten)

    def spread_song(self, speaker, listener, fact):
        # Личное исполнение требует встречи. Потеря голоса, чары и обеты
        # обрабатываются также прежними правилами произнесения и слуха.
        if (self.together(speaker, listener) and not self.transformed(speaker)
                and not self.transformed(listener)):
            return super().spread_song(speaker, listener, fact)
