"""Умения: что человек способен делать благодаря своему ремеслу.

Зачем модуль. Правила перечисляли ремёсла по месту: «разведчик или охотник»,
«лекарь или маг». Списки расходились, новое ремесло не получало ничего. Теперь
правило спрашивает умение: skilled(x,'path'). Новое ремесло — это одно слово в
нужных строках таблицы. Там, где дело и есть ремесло (меч куёт кузнец, песню
поёт певец), правило по-прежнему спрашивает само ремесло.

Кто зовёт: бой, дороги, подвиги, руины, вещи, быт. Мастерство (career.rank)
проверяет сам вызывающий, у каждого дела свой порог.
"""
SKILLS = dict(
    smith='forging',                    # закаляет металл
    fight='guard hunting magic',            # выходит на бой по роду занятий
    arms='guard hunting scout',             # живёт с оружием в руках
    venture='guard hunting magic scout',    # ему платят за риск
    path='scout hunting',                   # знает тропы
    dig='scout mining',                     # находит закопанное
    delve='mining scout stone',             # не пропадёт под землёй
    chart='letters magic scout mining',     # разберёт старую карту
    runes='letters magic song',             # прочтёт надпись и загадку
    lore='letters magic',                   # живёт книгами
    heal='medicine magic',                  # лечит тело и снимает чары
    study='magic medicine letters',         # исследует причину чар
    sorcery='magic necromancy',             # колдует
    build='stone timber',                   # строит
    lift='mining stone timber',             # привычен к тяжёлой работе
    carve='timber forging',                 # сделает протез
    drudge='forging timber mining food medicine',   # может покалечиться за работой
    perish='forging food',                  # его изделия и припасы бывают порчеными
    unmake='forging magic stone',           # сломает сильную вещь
    tame='forging magic medicine',          # приспособит вредную вещь к делу
    din='mining forging timber',            # работает в грохоте
    beasts='hunting horses',                # ладит со зверями
    road='trade scout',                     # кормится дорогой
    watch='guard letters food',             # работает по ночам
    host='food song')                       # собирает людей за столом
SKILLS = {k:frozenset(v.split()) for k,v in SKILLS.items()}


def skilled(x,what):
    """Владеет ли x умением what по нынешнему ремеслу."""
    return x.career.trade in SKILLS[what]
