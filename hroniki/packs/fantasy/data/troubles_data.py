"""Fantasy data. Effects use the same operations for temporary and lasting harm.
An absent field is neutral. Trigger names are interpreted in magic/troubles.py.
Costs are in days of ordinary pay, durations in world days.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Harm:
    title: str
    effect: str
    rules: tuple
    forbid: tuple=()
    trade: tuple=()
    force: float=1
    regard: int=0
    remove: str='dispel'
    transfer: str='killer'
    adapt: str=''
    sources: tuple=()
    price: str=''
    boon: str=''        # какая от этого польза, если приспособиться (burdens39.GAINS)


def curse(name,explain,*rules,**fields):
    return Harm(name,explain,rules,**fields)


def loss(name,price,explain,sources,adapt,*rules,**fields):
    return Harm(name,explain,rules,price=price,sources=tuple(sources.split()),adapt=adapt,
                transfer='',remove='wish',**fields)


CURSES={
 'moon':curse('Лунный зверь','в полнолуние человек становится волком, а наутро ничего не помнит',
              ('moon','beast'),('dawn','amnesia'),('start','buy','chain'),forbid=('night',),boon='force'),
 'hiccup':curse('Вечная икота','икота выдаёт в засаде, мешает петь и говорить на суде',
                ('start','buy','scribe'),forbid=('stealth','song','trial'),trade=('song','scout')),
 'beer':curse('Пивная жажда','пить можно только пиво, даже в дороге',
              ('month','buy','beer'),('depart','buy','keg')),
 'dust':curse('Годовая гарантия','всё, что человек выкует или приготовит, через год рассыплется',
              ('craft','expire',360),('start','buy','warranty'),boon='guile'),
 'honest':curse('Горькая правда','солгать нельзя, даже чтобы скрыть убийство',
                ('speech','truth'),('start','confide'),forbid=('lie','betray'),boon='truth'),
 'liar':curse('Кривой язык','каждое слово ложно, даже свидетельство о родне',
              ('speech','lie'),('start','deceive'),forbid=('truth','trial'),regard=-22,boon='guile'),
 'door':curse('За порогом','стоит выйти за дверь, и знакомые забывают человека',
              ('depart','forget','all'),('start','buy','portrait'),regard=-10),
 'dread':curse('Страшная любовь','каждый, кого полюбит человек, начинает его бояться',
               ('love','reject'),('start','reject'),forbid=('beloved',),regard=-12,boon='dread'),
 'herd':curse('Звериная свита','звери идут следом и выдают укрытие',
              ('month','follow'),('depart','follow'),('start','buy','fodder'),forbid=('stealth',),boon='beasts'),
 'threshold':curse('Чужой порог','без приглашения нельзя войти в чужой дом',
                  ('start','request','invite'),forbid=('visit',)),
 'turnips':curse('Репа вместо золота','золото в руках превращается в репу',
                 ('income','convert'),('start','convert'),forbid=('money',),boon='food'),
 'years':curse('Годы лжи','каждая ложь прибавляет год, в остальное время возраст стоит на месте',
               ('speech','age'),('start','confide'),forbid=('aging',),boon='time'),
 'third':curse('Третья просьба','на третью просьбу одного человека нельзя ответить отказом',
               ('month','request','alms'),('start','request','alms'),boon='company'),
 'sleepwalk':curse('Ночной храбрец','во сне человек делает то, чего боится наяву',
                   ('month','nightwalk'),('start','nightwalk'),boon='daring'),
 'mirror':curse('Чужая кровь','чужая рана в том же селении открывается и на проклятом',
                ('witness','wound'),('start','buy','bandages'),boon='healing'),
 'debt':curse('Долгая расписка','пока остаётся хоть один долг, умереть нельзя',
              ('mortal','reprieve'),('start','borrow'),boon='time'),
 'bare':curse('Босая дорога','на спине коня ноги горят как в огне, приходится идти пешком',
              ('start','buy','boots'),forbid=('ride',),boon='road'),
 'rust':curse('Ржавые пальцы','оружие рассыпается в руках перед боем',
              ('combat','discard','weapon'),('start','discard','weapon'),force=.82),
 'silk':curse('Шёлковая кожа','доспехи режут кожу, приходится снимать броню',
              ('combat','discard','armor'),('start','discard','armor'),force=.85),
 'cold':curse('Холодный очаг','огонь в доме гаснет, зимой приходится проситься к соседям',
              ('winter','request','shelter'),('start','buy','blanket'),trade=('forging',),boon='frost'),
 'silver':curse('Серебряная десятина','каждый сезон нужно отдать десятую часть денег чужому ребёнку',
                ('season','gift','child'),('start','gift','child')),
 'echo':curse('Эхо измены','друзья слышат оскорбление в каждом приветствии и отказывают в помощи',
              ('start','quarrel'),forbid=('friend',),regard=-28,boon='solitude'),
 'chain':curse('Межевой камень','нельзя покинуть родное селение, пока чары не сняты',
               ('start','withdraw'),forbid=('depart',)),
 'wax':curse('Восковое лицо','после каждого путешествия родные принимают человека за чужого',
             ('depart','forget','family'),('start','buy','portrait'),forbid=('kin_help',),boon='veil'),
 'oath':curse('Рыцарь поневоле','невозможно отказать в помощи пленнику из своей семьи',
              ('month','rescue'),('start','request','watch'),forbid=('rob',),boon='rescue'),
 'ashes':curse('Пепел в кошеле','каждую зиму половина сбережений сгорает',
               ('winter','burn'),('start','gift','kin')),
 'bell':curse('Колокол труса','перед боем звон в ушах гонит прочь от противника',
              ('start','withdraw'),forbid=('attack',),force=.7,boon='alarm'),
 'guest':curse('Ненасытный гость','каждый месяц приходится кормить первого встречного',
               ('month','gift','stranger'),('start','gift','stranger'),boon='company'),
 'ink':curse('Немые буквы','письма расползаются кляксами, и читать приходится с чужой помощью',
             ('start','buy','scribe'),forbid=('letter',),trade=('letters',)),
 'pilgrim':curse('Пыль дорог','каждый сезон тянет бросить дом и отправиться в путь',
                 ('season','roam'),('start','roam'),boon='road'),
 'grudge':curse('Злая память','нельзя простить обидчика и пощадить его в бою',
                ('start','quarrel'),forbid=('mercy',),regard=-15,boon='dread'),
 'tithe':curse('Старая клятва','первому встречному бедняку приходится отдавать половину кошелька',
               ('start','gift','poor'),('season','gift','poor')),
 'widow':curse('Венец одиночества','каждое сватовство кончается отказом',
               ('start','withdraw'),forbid=('marry',),regard=-20,boon='solitude'),
}

LOSSES={
 'eye':loss('Глаз','один глаз','с одним глазом трудно целиться, охотнику нужен помощник',
            'combat work magic','helper',('start','buy','lens'),force=.84,trade=('hunting','scout')),
 'sight':loss('Оба глаза','зрение','слепому нужен проводник, а в бою он слабее',
              'combat magic graft pact','helper',('start','buy','cane'),forbid=('ride','letter'),trade=('hunting','letters','scout')),
 'hand':loss('Рука','руку','без руки нельзя ковать и трудно держать оружие',
             'combat work cold','wood',('start','discard','tool'),trade=('forging','mining','timber')),
 'leg':loss('Нога','ногу','без ноги в дальнюю дорогу можно только верхом',
            'combat cold work','wood',('start','buy','crutch'),forbid=('walk',),force=.82),
 'hearing':loss('Слух','слух','глухой не слышит песен и не может нести ночной караул',
                'combat work cold','new_trade',('start','buy','slate'),forbid=('hear',),trade=('guard','song'),boon='calm'),
 'voice':loss('Голос','голос','без голоса нельзя петь и выступать в суде',
              'cold magic pact','new_trade',('start','buy','slate'),forbid=('song','trial'),trade=('song',)),
 'smell':loss('Обоняние','обоняние','без обоняния нельзя различать травы и готовить еду',
              'work cold graft','helper',('start','buy','taster'),trade=('medicine','food')),
 'sleep':loss('Сон','сон','бессонные ночи отнимают силы и рабочие смены',
              'magic cold pact','helper',('season','rest'),force=.8,boon='night'),
 'craft':loss('Память о ремесле','память о ремесле','забытое ремесло придётся осваивать заново',
              'work magic graft pact','new_trade',('start','unlearn')),
 'memory':loss('Память о человеке','память о близком','забытого близкого больше не зовут на помощь',
               'magic pact graft combat','',('start','forget','one')),
 'face':loss('Лицо','лицо','родные не узнают человека и не придут ему на помощь',
             'combat work magic','',('start','forget','family'),forbid=('kin_help',),regard=-20,boon='veil'),
 'magic':loss('Дар колдовать','дар колдовать','нельзя произносить заклинания и лечить чарами',
              'magic pact graft','new_trade',('start','buy','amulet'),trade=('magic',)),
 'shadow':loss('Тень','тень','без тени не берут в отряд и боятся заключать брак',
               'magic graft pact','new_trade',('start','withdraw'),forbid=('marry','company'),regard=-25,boon='veil'),
 'fear':loss('Страх','чувство страха','ничто не удержит от опасной охоты',
             'combat magic pact','',('start','challenge'),forbid=('flight',),force=1.18,boon='daring'),
 'laugh':loss('Смех','смех','невозможно смеяться, друзья сторонятся мрачного собеседника',
              'cold magic pact','new_trade',('start','quarrel'),regard=-12,boon='dread'),
}

# Только именованные цены. Случайная рана не может отнять годы у ребёнка.
INJURIES=tuple(LOSSES)
LOSSES.update({
 'estrangement':loss('Забвение','память близкого о просителе',
        'близкий перестаёт узнавать просителя','pact graft','',('start','estrange')),
 'child_years':loss('Чужая старость','десять лет молодости взрослого ребёнка',
        'ребёнок стареет на десять лет, а если его уже нет, стареет сам проситель',
        'pact','',('start','age_child')),
 'lineage':loss('Бесплодие','возможность иметь детей',
        'в этой семье больше не родится ребёнок','pact graft',''),
 'gullible':loss('Доверчивость','способность отличать слухи от правды',
        'непроверенному слуху верят больше, чем письму родных','pact graft',''),
})

# Items are bought from ordinary earnings. Inability to pay costs a shift.
NEEDS={'chain':'цепь на ночь','scribe':'услуги писца','beer':'кувшин пива','keg':'пиво в дорогу',
       'warranty':'запас припасов на случай порчи','portrait':'портрет для родных',
       'fodder':'корм для зверей','bandages':'перевязочные травы','boots':'пару сапог',
       'blanket':'тёплое одеяло','lens':'увеличительное стекло','cane':'трость',
       'crutch':'костыль','slate':'доску для письма','taster':'услуги пробовальщика','amulet':'защитный оберег'}

