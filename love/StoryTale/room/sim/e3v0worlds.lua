-- ЗАМОРОЖЕНО 14.12.2026: контрольная версия E3.0 (копия e3worlds.lua до E3.1).
-- Не править. Нужна для продолжения старых снимков quest-2/lab-2 и для сравнительных испытаний E3 vs E3.1.
-- Only this adapter knows the game genre numbers. Sample packs 3..5 are lab-only.
local cast=require 'sim.e3v0cast'
local pack=require 'sim.e3v0pack'
local details=require 'sim.e3v0beats'
local function pick(list,seed,salt)
 return list[1+math.floor(((seed+salt)*48271%2147483647)*69621%2147483647/2147483647*#list)]
end
local function world(g,seed)
 local c=cast[g]
 local h=pick(c.heroes,seed,17)
 local i=pick({1,2,3},seed,305)
 local z=c.villains[i]
 local src=pack[g].vill[i]
 local p={version='quest-2',title=z[4]..' — '..h[1],intro=h[1]..' против '..z[1]..'.',
  lead={name=h[1],type=h[2],trait=h[3],goal=c.goal,needs={}},
  other={name=z[1],type=z[2],role='злодей',goal=z[3],channel=({'слухи','бумага','шум'})[i],
   needs={{'plan1',z[4]},{'plan2',z[5]}}},
  villain=src[1][1][1]:match('^%w+'),win=z[7],loss=z[8],rescue=c.rescue,gun=c.gun,
  actions={},details={},pressure={},stakes={'plan2'}}
 p.intro=p.intro..' Уязвимый канал — '..p.other.channel..'.'
 local talk=g==1 and {
  {'Слово проводника','Проводник обещает показать безопасный путь обратно.'},
  {'Сделка с хранителем','Хранитель обещает молчать в обмен на защиту.'},
  {'Клятва стражника','Один из стражников соглашается провести отряд внутрь.'}}
  or {{'Обещание докера','Докер соглашается опознать машину.'},{'Уговор с архивариусом','Архивариус обещает сохранить подлинник.'},{'Свидетель','Сторож соглашается дать показания.'}}
 for j,group in ipairs(pack[g].hero) do
  local key=group[1][5][1]
  p.lead.needs[j]={key,c.needs[j]}
  local b=details[g][j]
  p.details[key]={useful=true,block=b.block,bypass=b.bypass,quiet=b.quiet,lead=b.lead,aside=b.aside,talk=talk[j],
   decision={c.needs[j],h[1]..' решает использовать находку до рассвета.'}}
  for _,a in ipairs(group) do
   local trait=a[6][1]
   local channel=({talk='слухи',group='шум',force='шум',cunning='бумага'})[trait] or 'следы'
   local skill=({talk='dia',group='char',cunning='cre',solo='sty'})[trait] or 'plot'
   p.actions[#p.actions+1]={id=a[1],name=a[2],text=h[1]..' '..a[3]..'.',trait=trait,
    skill=skill,target=key,need=a[4],channel=channel,observer='lead'}
  end
 end
 -- Contacts acquired during play enable a new route. Only the chosen
 -- method can supply its prerequisite.
 local link=g==1 and {'birds','Ворон у окна','посылает ворона за связкой ключей'} or
  {'phone','Второй звонок','просит знакомую телефонистку отвлечь охрану звонком'}
 p.actions[#p.actions+1]={id='contact',name=link[2],text=h[1]..' '..link[3]..'.',skill='dia',
  need={'знает_логово'},test={'trace/знает_логово',link[1]},observer='lead',
  target='внутри_логова',channel='слухи',unlock=true}
 for j=1,2 do
  for _,move in ipairs(src[j]) do
   p.pressure[#p.pressure+1]={id=move[1],name=z[j+3],text=z[1]..' '..move[2]..'.',
    who='злодей',target='plan'..j,unless='plan'..j,need=j==2 and {'plan1'} or {},observer='other'}
  end
 end
 return p
end
local function task(key,label,actions,scene)
 return {key=key,label=label,actions=actions,scene=scene}
end
local family=task('company','Договориться о поездке',{
 {'secret','Два билета','Лиза тайком покупает два билета на семейный праздник.','бумага','cre'},
 {'invite','Семейный звонок','Лиза зовёт отца на праздник, не сказав, что там будет мама.','слухи','dia'},
 {'letter','Старое приглашение','Лиза отправляет родителям одинаковые приглашения от имени друг друга.','бумага','char'}},
 {{'Лишний гость','Дядя Коля тоже собирает чемодан.'},{'Запасное место','Дяде уступают место у окна.'},
 {'Семейное фото','В дорожной сумке обнаруживается старая свадебная фотография.'},{'Знакомый снимок','На обороте сохранилась надпись о первой встрече родителей.'},
 {'Наряды','Соседка примеряет шляпу перед зеркалом.'},{'Приглашение','Отец обещает приехать, даже если придётся идти пешком.'}})
local reunion=task('peace','Примирить родителей',{
 {'photo','Фото из альбома','Лиза показывает родителям снимок их первой встречи.','бумага','char',{'company'}},
 {'confess','Чистосердечное признание','Лиза признаётся, что устроила встречу нарочно.','слухи','dia',{'company'}},
 {'dance','Старый вальс','Лиза ставит пластинку с любимым вальсом родителей.','шум','sty',{'company'}}},
 {{'Неловкая пауза','За столом вдруг наступает тишина.'},{'Тост','Лиза поднимает бокал за все семейные недоразумения.'},
 {'Взгляд','Родители наконец смотрят друг на друга.'},{'Примирение','Отец придвигает стул поближе к маме.'},
 {'Кот','Кот опрокидывает вазу.'},{'Разговор','Мама предлагает отцу начать сначала.'}})
local shelter=task('shelter','Найти укрытие',{
 {'hut','Пустая хижина','Лиза выбирает для ночлега старую сторожку.','следы','char'},
 {'tent','Палатка','Лиза ставит палатку между корнями сосны.','шум','cre'},
 {'cave','Грот','Лиза укрывается в гроте над водой.','следы','plot'}},
 {{'Сквозняк','Сквозняк задувает огонь.'},{'Заслон','Рюкзак закрывает щель от ветра.'},
 {'Сухой мох','Лиза находит сухой мох.'},{'Подстилка','Из мха получается тёплая постель.'},
 {'Отблеск','Лунный свет серебрит снег.'}})
local signal=task('signal','Позвать помощь',{
 {'mirror','Зеркальце','Лиза ловит зеркальцем последний солнечный луч.','свет','sty'},
 {'smoke','Дым костра','Лиза бросает в огонь сырую ветку, и над берегом встаёт дым.','дым','cre'},
 {'whistle','Свисток','Лиза подаёт сигнал свистком.','шум','char'}},
 {{'Шквал','Ветер заглушает сигнал.'},{'На открытом месте','Лиза выходит на открытую площадку и повторяет сигнал.'},
 {'Огни','На горизонте загораются два огонька.'},{'Ответ','Один из огней мигает в ответ.'},
 {'Следы','По песку пробегает краб.'}})
local train=task('route','Выбрать дорогу',{
 {'platform','На платформу','Лиза идёт на вокзал к восьмичасовому поезду.','следы','plot',nil,{'train','ходит'},'Лиза приходит на пустую платформу и только там узнаёт об отмене поезда.'},
 {'car','Попутная машина','Лиза договаривается о месте в попутной машине.','слухи','dia'},
 {'check','Справочная','Лиза уточняет расписание и выбирает автобус.','бумага','char'}},
 {{'Последнее место','Последнее свободное место занимает чужой чемодан.'},{'Багажник','Чемодан отправляется в багажник.'},
 {'Объезд','На карте отмечен объезд через посёлок.'},{'Переправа','Новая дорога выводит к переправе.'},
 {'Зонтик','На скамейке забывают жёлтый зонтик.'},{'Уговор','Водитель обещает дождаться остальных.'}})
local crossing=task('route','Переправиться через реку',{
 {'ford','Брод','Лиза идёт вверх по реке в поисках брода.','следы','plot'},
 {'raft','Плот','Лиза связывает плот из досок.','шум','cre'},
 {'bridge','Мост','Лиза ступает на подвесной мост.','следы','char'}},
 {{'Ледоход','Путь преграждают льдины.'},{'Протока','Под берегом остаётся узкая полоса чистой воды.'},
 {'Канат','У камня Лиза замечает обрывок каната.'},{'Страховка','Канат удерживает Лизу на скользком спуске.'},
 {'След на песке','Заяц петляет вдоль кромки воды.'}})
local function sample(g)
 local solo=g==4
 local storm=g~=3
 local tasks=({[3]={family,reunion,train},[4]={shelter,signal,crossing},[5]={family,shelter,train}})[g]
 local p={version='lab-2',lead={name='Лиза',type='путешественница',trait='char',goal=({'','',
  'Собрать семью','Вернуться на берег','Добраться до родных'})[g],needs={}},
  other={name=storm and 'Шторм' or 'Семейная путаница',role='среда',type='обстоятельства',channel=storm and 'шум' or 'слухи'},
  title=({[3]='Билеты на двоих',[4]='У дальней переправы',[5]='Поезд в восемь'})[g],
  initial=solo and {} or {{'train','ходит',{'lead'}}},details={},actions={},pressure={},stakes={'change'},
  win=solo and 'Спасатели замечают сигнал и встречают Лизу у переправы.' or g==3 and 'Впервые за десять лет вся семья собирается за одним столом.' or 'После ночи в пути Лиза наконец обнимает родных.',
  loss=solo and 'В темноте поиски прекращаются, и Лиза остаётся на берегу одна.' or 'Праздник заканчивается без Лизы.',
  gun={'Старая карта','Лиза прячет в карман карту с пометками отца.','Знакомый почерк','Отцовская пометка подсказывает короткий путь.'},
  rescue={'Случайная встреча','Из тумана неожиданно выходит проводник и показывает дорогу.'}}
 p.intro=p.lead.goal..'. '..p.other.name..'.'
 p.pressure={{id='weather',who='среда',name=storm and 'Шторм' or 'Сюрприз',target='news',
   text=storm and 'Ветер срывает крыши у реки.' or 'Мама тоже готовит для отца сюрприз.'},
  {id='change',who='среда',name=solo and 'Паводок' or 'Отмена рейса',target='change',need={'news'},
   text=solo and 'Вода поднимается до самой тропы.' or storm and 'Из-за шторма отменяют поезд.' or 'Забастовка оставляет город без поездов.',
   set=not solo and {{'train','отменён',{'other'}}} or {}}}
 for _,t in ipairs(tasks) do
  p.lead.needs[#p.lead.needs+1]={t.key,t.label}
  local s=t.scene
  p.details[t.key]={useful=t.key~='company' and t.key~='peace',block=s[1],bypass=s[2],quiet=s[3],lead=s[4],aside=s[5],talk=s[6],
   decision={'Решение','Лиза запоминает эту деталь на случай, если придётся вернуться.'}}
  for _,a in ipairs(t.actions) do
   p.actions[#p.actions+1]={id=a[1],name=a[2],text=a[3],channel=a[4],skill=a[5],trait=a[5],
    need=a[6],test=a[7],surprise=a[8],target=t.key,observer='lead',
    minChar=a[1]=='check' and 45 or nil,
    recover=a[7] and {'Попутка','Лиза отдаёт последние деньги за место в попутной машине.'} or nil}
  end
 end
 if not solo then
  p.actions[#p.actions+1]={id='ride',name='Вместе с отцом',text='Отец предлагает Лизе ехать вместе.',
   target='route',test={'trace/company','invite'},need={'company'},observer='lead',skill='dia',channel='слухи',unlock=true}
 end
 return p
end
return function(args)
 local p=args[1]<=2 and world(args[1],args[2]) or sample(args[1])
 p.format=args[16] or 'open'
 return p
end
