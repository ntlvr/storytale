"""Один словарь физических действий. Названия из старых пакетов — входные данные."""
from dataclasses import dataclass
from ..creatures.bestiary import SPECIES
from ..data.dictionary import ITEMS


@dataclass(frozen=True)
class Property:
    name: str
    wants: tuple
    stops: tuple
    change: str
    duration: str
    trace: str


def prop(title, wants, stops, change, duration, trace):
    return Property(title,tuple(wants.split()),tuple(stops.split()),change,duration,trace)


# Цели задают повод искать свойство. Действие не читает цель, вид, имя или профессию.
P = {
 'cold':prop('Холод','greed revenge fear','warm','Сохраняет припасы, замораживает воду, губит часть посевов, задерживает замёрзшего','сезон, урожай до жатвы','лёд, потери поля'),
 'warm':prop('Тепло','love fear glory','ward','Растапливает лёд, снимает оцепенение, будит мёрзнущего, сушит сырой запас','сезон','оттепель или высохшие припасы'),
 'light':prop('Свет','fear revenge glory','ward','Освещает место, раскрывает скрытого, отгоняет светобоязненных','сезон','свет в поселении'),
 'noise':prop('Шум','fear revenge glory','ward','Будит спящего, выдаёт укрытого, пугает чувствительного к шуму','сразу, испуг до конца сезона','слышен соседям'),
 'sleep':prop('Усыпление','fear revenge greed','noise ward','Срывает работу и нападение, зверь пропускает вылазку','сезон или до пробуждения','уснувший'),
 'poison':prop('Яд','revenge fear','heal ward','Ранит живое тело, оставляет его без работы','до лечения или заживления','рана'),
 'force':prop('Сила','revenge greed glory love','ward','Разрывает путы, освобождает пленника или выбивает оружие, ломает лёд','сразу','свобода, потерянное оружие или пролом'),
 'flight':prop('Полёт','fear love glory greed','sticky','Прямой перелёт поверх дорог, застав и стен, взлёт заметен, в метель закрыт','сезон либо пока несёт','видимый перелёт'),
 'blood':prop('Запах крови','revenge fear','veil','Приводит голодного хищника с соседней дороги','до прихода','путь по следу'),
 'gold':prop('Золото','greed envy glory','veil','Уводит от дел охочего до золота','до прихода','путь за блеском'),
 'mirror':prop('Отражение','fear revenge','veil','Перенаправляет враждебное действие на источник, выдаёт скрытое','до первого отражения или сезон','отражённый удар'),
 'lure':prop('Притяжение','love glory envy','veil ward','Человек или зверь прерывает занятие и идёт к носителю','до прихода','брошенное занятие и дорога'),
 'fear':prop('Страх','fear revenge envy','ward','Пугает противника, останавливает нападение и вынуждает отступить','сезон','отступление'),
 'veil':prop('Сокрытие','fear greed revenge envy','light noise truth','Скрывает от стражи и очевидцев, лишает суд нового свидетельства','сезон или до обнаружения','пропажа из виду'),
 'truth':prop('Правда','love revenge glory','ward','Выдаёт скрытого, снимает ложное опознание, запрещает лгать','сезон, узнавание остаётся','опознание, разоблачение'),
 'forget':prop('Забвение','revenge fear envy','truth ward','Рвёт узнавание, лишает мотива мести, мешает отдать долг и исполнить обещание','до узнавания','забытый человек'),
 'ward':prop('Защита','love fear glory','sharp','Обрывает вредное действие или снимает путы, исчерпывается при защите','один удар или сезон','разрушенная защита'),
 'nourish':prop('Кормит','love greed glory','rot','Даёт еду голодному, в селе кормит несколько человек. Излишек портит запасы','одна раздача за сезон','сытость или порча запасов'),
 'heal':prop('Лечение','love fear glory','rot','Закрывает рану и будит больного, при отсутствии раны защищает от яда','сразу либо одна доза за сезон','исцеление'),
 'rot':prop('Порча','revenge envy','cold ward','Уничтожает часть запаса еды или портит посев','до нового урожая','недостача зерна'),
 'sharp':prop('Острое','love revenge fear','mirror','Режет путы и защиту, ранит незащищённого врага','сразу','освобождение либо рана'),
 'sticky':prop('Липкое','revenge fear greed','sharp force','Не даёт отправиться в путь и подняться в воздух','сезон либо пока не разорвут','путы')
}
WANTS={k:tuple(p for p,r in P.items() if k in r.wants)
       for k in ('revenge','fear','love','greed','envy','glory')}
ALIASES=dict(flies='flight',can_fight='force',grips='force',audible='noise',
             light_source='light',poisonous='poison',healing='heal',sedative='sleep',
             protects_from_magic='ward',first_beauty='lure',reflective='mirror',
             golden='gold',burning='warm',heat='warm',life='heal',insight='truth',
             dispels='truth',binding='sticky',guards_nest='ward',scented='lure')
# Сведения о восприятии и строении тела служат условиями действия.
# Часть старых меток описывала речь, нрав и социальный статус, а не физику.
TRAITS=set('keen_smell greedy seeks_gold hears sees alive breathes can_sleep thirsty '
           'fears_light fears_noise frightened courts_beauty night_vision'.split())
OLD=set().union(*(v['props'] for v in SPECIES.values()))
OLD_WEAK={w[3:] for v in SPECIES.values() for w in v.get('weakness',())}


def canonical(values):
    return tuple(dict.fromkeys(p for k in values if (p:=ALIASES.get(k,k)) in P))


WEAK={k:canonical(w[3:] for w in v.get('weakness',())) for k,v in SPECIES.items()}
NATIVE={k:canonical(v['props']) for k,v in SPECIES.items()}
NATIVE['spider']+=('sticky',)
NATIVE.update(frost=('cold','force'),wolf=('fear','blood'),lich=('fear','forget'),
              devil=('fear','forget'),ogre=('force','fear'),dryad=('heal','lure','nourish'),
              spirit=('flight','veil'),ember=('warm','flight','heal'))
# Реликвии: свойства записаны в каталоге fantasy.ITEMS.
AURA={k:v[2] for k,v in ITEMS.items()}
# Реальные носители, не готовые пары событий.
HEX=dict(moon='force blood',honest='truth',door='forget',hiccup='noise',
         dread='lure fear',herd='lure',mirror='blood',
         cold='cold',echo='noise',wax='veil',bell='noise fear',guest='lure',
         rust='rot',silver='mirror',chain='sticky',grudge='fear',
         ashes='rot',threshold='ward',dust='rot')
PAY=dict(voice='noise lure',hearing='noise',memory='forget',sleep='sleep',
         shadow='veil',fear='fear',laugh='lure noise',sight='light',eye='light',
         hand='force',smell='blood',magic='ward',leg='force',face='lure',
         craft='forget',gullible='lure',estrangement='forget',lineage='rot',
         child_years='heal')
ORGAN=dict(hoard='warm force blood',spider='poison sleep sticky',basilisk='poison fear',
           troll='heal force blood',firebird='warm light heal')
ENDOW={k:tuple(v.split()) for k,v in HEX.items()}
PRICE={k:tuple(v.split()) for k,v in PAY.items()}
FLESH={k:tuple(v.split()) for k,v in ORGAN.items()}
OTHER={'divide_gold':('gold',),'devil_gold':('gold',),'sword':('sharp','mirror'),
       'ice':('cold',),'grain':('cold','nourish'),'dead':('force','fear')}
HARM=set('poison sleep sticky rot fear forget'.split())
DRAW={'lure','gold','blood'}
SELF={'ward','mirror','flight','veil','heal','nourish','warm','truth'}
