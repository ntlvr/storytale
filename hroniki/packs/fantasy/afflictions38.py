"""Мир 38. Причина чар и последствия уже совершённых действий."""

# В каждой группе есть хотя бы одни чары без условий. Выбор по-прежнему
# учитывает занятие, имущество и связи пострадавшего.
PERIL_CURSES = {
    'bite': ('mirror', 'threshold', 'sleepwalk'),
    'stone': ('chain', 'wax'),
    'sleep': ('sleepwalk', 'silk'),
}


class Afflictions:
    def curse38(self, x, event):
        pool = PERIL_CURSES.get(event.why) if event.kind == 'peril' else None
        return self.curse_for(x, pool) if pool else self.curse_for(x)

    def pulse(self, x, n, trigger, cause=0, other=0):
        # Пока человек в камне, он не тратит деньги и не меняет решений.
        # Восстановление после прошлой волчьей ночи должно завершиться.
        if x.id in self.stone and trigger != 'dawn':
            return
        return super().pulse(x, n, trigger, cause, other)

    def chain_holds38(self, x, n):
        # Цепь закреплена там, где её купили. В другом селении нужен
        # караул. Сама метаморфоза и утренняя потеря памяти сохраняются.
        purchase = getattr(x, 'chain38', 0)
        if not purchase:
            return False
        e = self.log[purchase]
        if e.loc != x.home or e.delta['source'] != n:
            return False
        self.action(x, n, 'restrained', cause=purchase, item='chain', decision=False)
        return True

    def eat_turnip38(self, x):
        batch = getattr(x, 'turnip_source38', 0)
        if not batch or not x.turnips or not x.food or not self.local(x, x.home) or x.id in self.stone:
            return False
        # Одна репа закрывает одну нужду в еде, как при самом превращении.
        # Запас остаётся съедобным и после снятия чар.
        hunger = x.food
        x.food = 0
        x.turnips -= 1
        m = self.action(x, self.log[batch].delta['source'], 'feed',
                        cause=batch, remaining=x.turnips)
        self.log[m].refs[hunger] = 'hunger'
        return True

    def hunger_check(self, source):
        # К зиме человек мог освободиться или вернуться из дороги.
        for i in self.log[source].affected:
            x = self.p[i]
            if x.food == source:
                self.eat_turnip38(x)
        return super().hunger_check(source)
