-- Голос рассказчика. Ветви привязаны к конкретным кодам событий, а не
-- предполагаемым намерениям. Нельзя объявлять победу по одному лишь HP.
local P=require 'fantasy.init'
function P.falseJoy(k) return k=='tent' end
local endings={
 rescue='Эдвин вывел сестру из темницы.',
 revenge='Эдвин отомстил за мельницу.'
}
local tool={slash='мечом',bash='краем щита',lunge='остриём меча',dawn='мечом с размаха',fist='кулаком'}
function P.prose(e,f,seen,input,roll)
 local a=e.action
 local low=input.skills.style<26
 local high=input.skills.style>=70
 local quest=(seen.start or e).kind
 if a=='start' then
  local rescue=quest=='rescue'
  local title=rescue and 'за Эдвином приходят ночью' or 'Эдвин узнаёт родной дым'
  local lead=rescue and 'Гонец разбудил рыцаря Эдвина. Соляной князь увёз его сестру в замок.'
    or 'Рыцарь Эдвин увидел над рекой дым. Соляной князь сжёг мельницу его отца.'
  if high then lead=rescue and 'Обычно сестра будила Эдвина к завтраку. Сегодня его поднял гонец — сестру увёз Соляной князь.'
    or 'Ветер принёс на порог Эдвина чёрную муку. Соляной князь сжёг мельницу его отца.' end
  if low then lead=rescue and 'НУ КАРОЧ Соляной князь спёр у рыцаря Эдвина систру.' or 'НУ КАРОЧ у Эдвина мельница сгарела. Это князь.' end
  if e.location then lead=lead..' Так начался его путь из деревни «'..e.location..'».' end
  return title,lead
 elseif a=='town' then
  local kind=({village='деревня',capital='столица',mine='шахта',fish='рыбацкий посёлок',inn='трактир'})[e.site]
  local name=kind..' «'..e.location..'»'
  local action=({village='Вдоль дороги потянулись крыши деревни',capital='Впереди показались башни столицы',
   mine='За поворотом виднелись леса над входом в шахту',fish='С дороги Эдвин увидел причал посёлка',
   inn='У дороги стоял трактир'})[e.site]
  return 'на пути встречается '..name,action..' «'..e.location..'».',true
 elseif a=='call' then
  if e.kind=='rescue' then return 'Эдвин берёт след','У перевёрнутой повозки Эдвин заметил следы конвоя. Он поклялся вернуть сестру домой.' end
  return 'от мельницы остался жернов','Эдвин провёл рукой по тёплому камню и поклялся отомстить князю.'
 elseif a=='decision' and e.refused then
  return 'рыцарь сворачивает с пути','Из деревни звали на помощь. Ради этих людей Эдвин нарушил обещание идти по меткам.'
 elseif a=='join' then
  return 'Вера поднимает щит',e.deep and 'Щитоносица Вера искала брата среди разбойников. Она пошла с Эдвином, взяв с него слово щадить пленных.'
    or 'К Эдвину присоединилась Вера, щитоносица из соседней деревни.'
 elseif a=='deal' then
  local words=e.quote and '«Выйду к нему без щита», — пообещал Эдвин.' or 'Эдвин пообещал выйти против князя без щита.'
  return 'за проход платят словом','Разбойники служили князю и хотели увидеть рыцаря без защиты. '..words..' Они уступили дорогу.'
 elseif a=='bond' and not f.endFight and seen.deal and seen.deal.id==e.id-1 then
  return 'Вера перестаёт бояться за брата','Среди разбойников Вера узнала брата. Эдвин сдержал слово, и она осталась с ним.',true
 elseif a=='rest' then
  return 'Эдвин выбирает лавку','В трактире Эдвин отдал постель раненому, а сам вздремнул на лавке.',true
 elseif a=='heal' then
  if not e.price then return 'лекарь разводит руками','У лекаря Эдвин так и остался без лечения.',true end
  return 'лекарь назначает цену','За перевязку Эдвин отдал '..(e.price=='shield' and 'щит' or 'меч')..(e.wound and '. Бок всё равно болел.' or '.')
 elseif a=='endFight' then
  local enemy=P.enemies[e.enemy]
  local title='Эдвин встречает '..enemy.acc
  local text='Эдвин одолел '..enemy.acc..' '..tool[e.tool]..'.'
  if e.result=='dead' then
   title='обрывается путь Эдвина'
   text='Эдвин погиб в бою. Последний удар нанёс '..enemy.name..'.'
  elseif e.boss then
   title=quest=='rescue' and 'Эдвин находит сестру' or 'князю припоминают мельницу'
   text='Соляной князь пал. '..endings[quest]
  elseif e.kind=='fire' then
   title='Эдвин встаёт между орком и деревней'
   text='Эдвин выбил у орка топор и пощадил его.'
  elseif f.rise then
   title='мертвеца пришлось убить дважды'
   text='Костяной страж опять собрал свои кости. Эдвин разбил его '..tool[e.tool]..'.'
  elseif f.spare then
   text='Эдвин разоружил '..enemy.acc..' и отпустил его.'
  end
  local detail=''
  if f.death then detail='Вера приняла смертельный удар за Эдвина. '
  elseif e.boss and seen.paid then detail='Как и обещал разбойникам, Эдвин бился без щита. '
  elseif f.bond then text=text..' Вера узнала в нём брата. С тех пор она берегла Эдвина как родного.'
  elseif f.ache and not seen.toldPain then detail='Старую рану потянуло, и удар вышел слабым. ' seen.toldPain=true
  elseif f.hurt then detail='Эдвину распороли бок. '
  elseif f.cover and not seen.toldCover then detail='Вера помогла Эдвину в бою. ' seen.toldCover=true
  elseif e.result=='close' then detail='Сил оставалось на один удар. '
  elseif low and not e.boss then detail='А дальше махач. ' end
  return title,detail..text,e.result=='easy' and detail=='' and not e.boss
 elseif a=='finish' then
  if not e.won then
   local rest=quest=='rescue' and 'Сестра осталась в темнице.' or 'Соляной князь так и не ответил за пожар.'
   if e.friend=='with' then rest=rest..' Вере пришлось идти домой одной.' end
   return 'дома ждут напрасно',rest
  end
  if e.homeScene=='memorial' or e.homeScene=='mistake' then
   if e.homeScene=='memorial' then return 'Эдвин читает имя на камне','У дома стоял памятник Вере. Она погибла, приняв удар за Эдвина.' end
   return 'Эдвина уже похоронили','На свежей могиле у дома Эдвин прочитал своё имя. Пришлось идти и утешать родню.'
  elseif e.ending=='tent' then
   if e.homeScene=='stranger' then return 'Эдвин попадает на чужую свадьбу','На лугу у дома гуляли свадьбу соседей. Эдвин постоял с краю и пошёл спать.' end
   if e.homeScene=='mourning' then return 'Эдвин не идёт на свадьбу','У дома играли свадьбу. Эдвин вспомнил Веру и прошёл мимо шатра.' end
   return 'Вера приглашает Эдвина на танец','У дома уже пировали соседи. Вера вытащила Эдвина на танец прямо в доспехах.'
  end
  if e.fallen then return 'на крыльце тихо','Эдвин вернулся домой и долго ждал, что за спиной звякнет щит Веры.' end
  return 'Эдвин отпирает дверь',quest=='rescue' and 'Сестра первой переступила порог родного дома.' or 'Эдвин вернулся домой. Хлеб теперь покупали у соседей.'
 end
end
return P
