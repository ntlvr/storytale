-- Данные миниатюры. Идентификаторы — единственная связь с журналом.
-- Графика узнаёт по ним, какую фигурку рисовать. Числа баланса живут здесь.
local P={
 names=require 'fantasy.towns',
 id='fantasy', hero='knight', name='Эдвин', title='Рыцарь Эдвин', max=110, budget=9,
 skills={{'creative','Креативность'},{'plot','Сюжет'},{'cast','Персонажи'},{'talk','Диалоги'},{'style','Стиль'}},
 -- Глаголы поведения: Эдвин всегда старается прикрывать слабого, склонен
 -- принять вызов даже в обход кратчайшего пути. Приоритет спасения выше отдыха.
 nature={urgent=18, fight=7, friend=8, rest=12, caution=36, spare=true, guard=5},
 -- У каждого зова своя желательная кривая, от первой страницы до эпилога.
 calls={
  rescue={title='До рассвета',goal='Вернуть сестру',line={12,78,55,46,66,51,74,80,96,36}},
  revenge={title='Чёрная мука',goal='Отомстить за мельницу',line={8,24,30,44,38,59,69,66,96,42}}
 },
 order={'rescue','revenge','raid','fire','crypt','medic','inn','ally','flag','erase'},
 endings={'plain','grave','tent'},
 -- Шесть дополнительных мест. Рыцарь различает призыв о помощи и простую
 -- драку. Два зова занимают одну и ту же роль, поставить оба нельзя.
 places={
  home={label='Дом',role='home',tip='Отсюда Эдвин выйдет в путь и сюда вернётся.'},
  rescue={label='Похищение',role='call',tip='Зов о помощи. Князь похитил сестру Эдвина.'},
  revenge={label='Пожар',role='call',tip='Зов мести. Князь сжёг семейную мельницу.'},
  lair={label='Логово',role='boss',enemy='duke',tip='Здесь засел Соляной князь. Последний бой.'},
  raid={label='Засада',enemy='robber',talk=true,tip='Разбойники. Можно дать слово и пройти без боя.'},
  fire={label='Набег',enemy='orc',urgent=true,tip='Орки у деревни. Эдвин бросается на выручку.'},
  crypt={label='Склеп',unlock=35,enemy='bones',tip='Страж поднимается после первого смертельного удара.'},
  medic={label='Лекарь',barter=true,rest=true,tip='До 26 сил за щит, затем за меч. Старые раны остаются.'},
  inn={label='Трактир',rest=true,tip='Эдвин уступит кровать раненым. На лавке вернёт до 12 сил.'},
  ally={label='Вера',friend=true,tip='Щитоносица ищет брата среди разбойников. Не бросит слабого.'},
  flag={label='Флажок',tip='Поставь по порядку после зова. Снять можно повторным щелчком.'},
  erase={label='Снять',tip='Сними фигурку или флажок. Написанное изменить нельзя.'},
  grave={label='Могила',tip='Имя на камне подскажет прожитый путь.'},
  tent={label='Шатёр',tip='Свадьба у дома. Чья именно, выяснится в конце.'},
  plain={label='Как было',tip='Оставь дом таким, каким его запомнил герой.'}
 },
 enemies={
  -- hp, сила ответа, тип поведения и название атаки.
  robber={name='разбойник',acc='разбойника',hp=60,hit=4,mode='rush',weapon='Кистень'},
  orc={name='орк',acc='орка',hp=76,hit=5,mode='heavy',weapon='Топор'},
  bones={name='костяной страж',acc='костяного стража',hp=58,hit=4,mode='rise',weapon='Коса'},
  duke={name='Соляной князь',acc='Соляного князя',hp=98,hit=6,mode='storm',weapon='Град соли'}
 },
 moves={slash='Меч',bash='Удар щитом',lunge='Выпад',dawn='Рассвет',fist='Кулак'},
 nick={knight='Эдвин',friend='Вера',author='Автор'},
 action={mark='Флажок',town='Поселение',start='Отъезд',decision='Замысел',walk='Переход',arrive='Прибытие',call='Зов',
  join='В отряде',enter='Встреча',strike='Удар',cover='Прикрыла',death='Гибель',rise='Восстал',
  hurt='Рана',ache='Старая рана',spare='Пощада',deal='Обещание',paid='Исполнено',endFight='Исход',
  rest='Отдых',heal='Лечение',edit='Правка',back='Домой',finish='Финал',bond='Доверие',leave='Ушла'},
 remarks={
  {'close','Серьёзно? На второй странице? Пусть помучается.'},
  {'same','Снова засада? Читатель уже сам сидит в кустах.'},
  {'hard','Дай человеку поесть.'},
  {'care','Береги щит. Лекарь своего не упустит.'},
  {'flag','Так и знал, что автору виднее.'},
  {'lost','Сколько же стоит эта победа…'},
  {'alone','А кто потом подтвердит его подвиги?'},
  {'quiet','Я уже начал зевать. Где беда?'},
  {'ally','У Веры свои планы. Ты её спросил?'},
  {'plain','Оставь немного чернил на обратную дорогу.'}
 }
}
-- Причину выбирает алгоритм пути. Текст объясняет именно её и показывает
-- ближайшую цель. Не гадаем по тому, что потом случится на дороге.
function P.homeScene(s)
 if s.hp==0 then return 'fallen' end
 if s.ending=='grave' then return s.fallen and 'memorial' or 'mistake' end
 if s.ending=='tent' then
  return not s.met and 'stranger' or s.fallen and 'mourning' or 'dance'
 end
 return s.fallen and 'absence' or 'quiet'
end
function P.thought(d)
 local why={call='Там беда. Надо узнать, что случилось.',flag='Обещал пройти через метку автора.',
 urgent='Там зовут на помощь! Не брошу их.',stubborn='Какая метка? Там людей убивают!',
 fight='Слышу оружие. Я пойду первым.',friend='Вера одна. Предложу идти вместе.',
 rest='Еле держусь. Там есть где отдохнуть.',boss='К князю. Дальше тянуть нельзя.'}
 if d.reason=='flag' then
  local name=d.location or d.goalName
  if name then return '«'..name..'»! Туда ведёт метка.' end
  if d.spot=='raid' then return 'Метка прямо у засады. Щит наготове.' end
  return 'Сверну к флажку. Я дал слово.'
 end
 if d.reason=='fight' and d.spot=='crypt' then return 'В склепе гремят кости. Проверю.' end
 if d.reason=='fight' and d.spot=='raid' then return 'Засада! Я приму удар на себя.' end
 return why[d.reason]
end
return P
