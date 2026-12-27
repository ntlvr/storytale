"""Дополнение к пакету Фэнтези. Производственные возможности и потребности,
без назначенных владельцев, заранее известных сделок и правил для имён."""
from .dictionary import (JOBS as OLD, BEASTS as ORIGINAL, POP, YEARS,
                     ITEMS, RELICS_AT_START, LANDS, PLACES, QUIRKS, DREAMS, FEARS)

JOBS=OLD+[
    ('охотник','охотница',4,1,1,1), ('алхимик','алхимичка',1,4,1,1),
    ('оружейник','оружейница',3,1,1,1), ('чародей','волшебница',1,5,1,2),
    ('воин','воительница',6,1,2,1), ('кузнец','кузнечиха',3,1,1,1),
    ('травник','травница',1,3,2,1), ('егерь','следопытка',4,1,1,1)]
# У старых пар мужская и женская профессии иногда отличаются. Профиль
# соответствует функции. В новом пакете различаем охоту, ковку и службу.
JOBS[4]=('лесник','лесничая',3,1,1,1)
JOBS[7]=('кузнец','кузнечиха',4,1,2,1)
JOBS[27]=('кузнец','кузнечиха',3,1,1,1)
JOBS[29]=('следопыт','следопытка',4,1,1,1)
TRADES=('food food food food timber medicine horses forging cloth trade song guard '
        'magic stone scout timber food letters food mining guard cloth '
        'hunting medicine forging magic guard forging medicine hunting').split()
assert len(TRADES)==len(JOBS)
LABELS=dict(food='продовольствие',timber='лесное дело',medicine='врачевание',
    horses='коневодство',forging='кузнечное дело',cloth='ткачество',trade='торговля',
    song='пение',guard='воинское дело',magic='чародейство',stone='строительство',
    scout='разведка',letters='грамота',mining='горное дело',hunting='охота')

# Происхождение ускоряет практику в нескольких областях. Запрета осваивать
# иные профессии нет, дети получают происхождение одного из родителей.
PEOPLES={'human':('люди',('trade','food','letters','horses')),
         'dwarf':('гномы',('mining','forging','stone')),
         'elf':('эльфы',('magic','medicine','hunting','song')),
         'orc':('орки',('guard','scout','timber','cloth'))}
# Региональные центры ремесла. Нужен путь от дома до места работы.
STATIONS={'forging':(0,5,10,15,20,11,24),'mining':(11,13,18,22,3),
          'magic':(2,7,14,17,22),'hunting':(1,6,12,16,23)}
# Условия входа в охоту. Порог не гарантирует победу.
LICENSE={'hunting':75,'magic':85,'guard':95}
# Дракон и великан создаются вместе с миром. Их поведение определено в creatures/bestiary.py.
BEASTS=ORIGINAL
SUMMONS={'devil':('дьявол','Астар'), 'dryad':('дриада','Ива')}
SPIRIT_NAMES=('Азим','Надир','Рашид','Фарух','Зуфар')
TREE_NAMES=('Ива','Ольха','Вишня','Рябина','Осина')
# Обычное число; в каждом мире от половины до полутора (land.chart).
WILD_COUNTS={"herd":7,"guardian":4,"spirit":3,"ember":2}
WILD={'herd':('единорог','Снег'), 'guardian':('фея','Искра'),
      'spirit':('джинн','Азим'), 'ember':('феникс','Огонёк')}
# Один материал на экземпляр. По умолчанию очередной носитель рождается
# только в ходе смены поколений. У дракона такой возможности нет.
DROPS={'herd':'horn','frost':'heart','hoard':'scale'}
MATERIALS={'horn':'рог единорога','scale':'чешую дракона',
           'heart':'сердце великана','ash':'пепел феникса'}
# Сырьё несёт те же свойства, что органы и вещи. Название партии нужно
# только каталогу. Новое сырьё с теми же свойствами взаимозаменяемо.
# Мастер может обратить рог в рог изобилия, сердце — в источник пищи.
# Пепел годится для заживления, но сам никого не питает.
MATERIAL_PROPS=dict(horn=('heal','ward','sharp','nourish'),ash=('warm','heal','light'),
                    heart=('cold','force','nourish'),scale=('ward','mirror','warm'))
MATERIAL_CAPABILITIES=tuple(dict.fromkeys(k for props in MATERIAL_PROPS.values() for k in props))
PRODUCTS={'blade':'легендарный меч','remedy':'лекарство от чумы','key':'ключ от любых оков'}

# Монеты. Цена хлеба служит масштабом, бытовое питание дома учтено
# в чистом доходе хозяйства. Магический артефакт bread — отдельная вещь.
LOAF=1
JOB_PAY=10*LOAF
GRAIN_LOT=14*LOAF
TUITION=2*JOB_PAY
SERVICE_PAY=4*JOB_PAY
RENT=JOB_PAY
START_CAPITAL=30*JOB_PAY
YEAR_INCOME=8*JOB_PAY
FORGE_YEARS=3
MINERAL_COST=18*JOB_PAY
MASTER_YEAR=18*JOB_PAY
RARE_PREMIUM=800*JOB_PAY
# Примерно шесть из тысячи смен горняка уровня 70+ дают достаточно чистый
# металл для легендарного оружия. Сама плавка не создаёт клинок.
FINE_STEEL_RATE=.006
RARE_BASE={'ash':65,'horn':145,'heart':300,'scale':450}
# Цена реликвии = сумма по свойствам: полезное стоит WORTH, вредное ничего,
# и всё умножается на силу в квадрате (сильная вещь — редкость).
WORTH=dict(nourish=110,heal=110,flight=120,gold=80,ward=75,truth=60,mirror=50,force=60,sharp=50,
           warm=45,veil=55,light=35,lure=30,noise=15,sleep=20)
RELIC_PRICE={k:max(1,v[3]**2*sum(WORTH.get(p,0) for p in v[2])) for k,v in ITEMS.items()}
