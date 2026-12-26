"""Повадки существ: чем одно чудовище отличается от другого для правил мира.

Зачем модуль. Полторы сотни мест спрашивали «это тролль?», хотя имели в виду
«это тот, кто берёт плату на мосту?». Новое существо не получало ни одного
правила. Теперь правило спрашивает повадку: has(x,'toll'). Новый вид — это
строка здесь, строка в bestiary.json и в nature32.KINDS, без правок в правилах.

Кто зовёт: почти все части мира. Повадка — это нрав и устройство тела;
свойства материала (холод, свет, яд) описаны отдельно, в properties40.NATIVE.
Названия видов остаются там, где вид и нужен: в словах рассказа и в каталогах.
"""
TRAITS = dict(
    hoard='hoards plunders demands flies ravenous gorges',
    frost='winter demands heartless fearless warmless conjures',
    troll='toll denned demands plunders ravenous gorges',
    wood_spirit='maze denned',
    spider='web denned preys ravenous',
    basilisk='gaze ravenous',
    ghoul='drinks preys ravenous gorges',
    skeleton='servant aloof heartless fearless warmless',
    firebird='shines aloof flies warmless',
    herd='pure aloof gentle',
    guardian='heals aloof flies conjures bargains gentle',
    dryad='rooted sleeps_days',
    spirit='grants flies sleeps_seasons conjures bodiless',
    ember='reborn flies sleeps_seasons conjures bodiless warmless',
    ogre='demands gorges',
    devil='bargains sleeps_days keeps_souls fearless warmless bodiless',
    lich='bargains fearless',
    wolf='drinks_scent gorges')
# Чем существо занято в свой срок: метод bestiary.act_<повадка>. Первая подходящая.
HABITS = ('hoards','winter','toll','web','maze','gaze','drinks','servant','shines')
# Что значит каждая повадка (по алфавиту), чтобы не гадать при чтении правил.
MEANING = dict(
    aloof='не ищет дружбы и не ходит по гостям', bargains='говорит с людьми о цене на равных',
    bodiless='клинок такого не берёт', conjures='бьёт чарами, а не телом',
    demands='требует своё силой, может послушать друга', denned='держит логово на дороге',
    drinks='живёт кровью павших', drinks_scent='идёт на запах крови', fearless='не знает страха',
    flies='летает', gaze='обращает взглядом в камень', gentle='добра к людям без просьбы',
    gorges='наедается и спит', grants='исполняет желания', heals='лечит людей',
    heartless='не привязывается к людям', hoards='копит золото, и сила растёт с кладом',
    keeps_souls='держит души людей', maze='водит кругами', plunders='за убитым остаётся его золото',
    preys='от него бегут', pure='подпускает лишь чистых сердцем', ravenous='даром не помогает',
    reborn='возрождается', rooted='привязана к своему дереву', servant='служит поднявшему',
    shines='светом прогоняет ночных тварей', sleeps_days='отдыхает днями между делами',
    sleeps_seasons='отдыхает сезонами между делами', toll='берёт плату за проход',
    warmless='холод ему нипочём', web='опутывает дорогу', winter='действует только зимой')
KIND = {k:frozenset(v.split()) for k,v in TRAITS.items()}
assert set().union(*KIND.values())<=set(MEANING), 'повадка без объяснения'


def has(x,trait):
    """Есть ли у существа x повадка trait. У людей повадок нет."""
    return trait in KIND.get(x.beast,())


def asleep(w,x):
    """Отдыхает ли x сейчас: зимний зверь вне зимы, дриада после помощи и т. д.
    Правило одно для дружбы, просьб, защиты и чудес."""
    return bool(has(x,'winter') and w.t%4!=3 or has(x,'sleeps_days') and x.wake>w.day
                or has(x,'sleeps_seasons') and x.wake>w.t)


def habit(x):
    """Чем x занят в свой срок: первая из HABITS, что ему свойственна."""
    return next(h for h in HABITS if has(x,h))
