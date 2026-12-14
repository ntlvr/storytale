local g=love.graphics
local skill={cre=1,plot=2,char=3,dia=4,sty=5}
local tier={'Мусорная','Банальная','Обычная','Необычная','Редкая','Эпическая','Легендарная','Уникальная','Шедевральная'}
local tint={0xb5957a,0xd5ae85,0xf8deb6,0x85da78,0x70baff,0xe889ff,0xffb644,0xff8167,0xffed8e}
local titles={
 {track='По следу',ask='Слухи в таверне',grab='Пленник',map='Старая карта',follow='Погоня',ferry='Переправа',birds='Птичья тропа',sage='Мудрец',baron='Аудиенция у барона',forest='Лесная тропа',monks='Братство монахов',dream='Вещий сон',oldman='Старый путник',bridge='Мост',tunnel='Тайный ход',oracle='Предсказание',healer='Целитель',gift='Подношение',bell='Колокольный звон',outlaws='Разбойники',guard='Стражник',mill='Мельница',jailer='Тюремщик',storm='Штурм',hook='Беда на пороге',comp='Попутчик',archive='Древние записи',bar='Таверна',feast='Пир',captive='Пленник',turncoat='Перебежчик',key='Ключ',chest='Сундук'},
 {tail='Слежка',phone='Телефонный звонок',tap='Прослушка',morgue='В морге',maid='Показания горничной',bar='В баре',barman='За стойкой',trash='На дне корзины',docks='В доках',sweat='Допрос',cab='Ночной рейс',laundry='Прачечная',newsboys='Газетчики',feds='Звонок в бюро',raid='Облава',fire='Пожар',waiter='Показания официанта',pawn='Ломбард',poker='Покерный стол',bookie='Букмекер',clerk='Клерк',plans='Чертежи',carlo='Старый Карло',boxer='На ринге',priest='Священник',photo='Фотография',photos='Снимки',tickets='Билеты',lawyer='Адвокат',flat='Обыск квартиры',lab='Экспертиза',evid='Улика',press='В редакции',stake='Засада',rumor='Слухи',hook='Начало дела',suspects='Подозреваемые',click='Разгадка',grill='Допрос',lie='Ложные показания',accuse='Обвинение',archive='Газетный архив',locker='Камера хранения',window='У окна',sister='Сестра',notebooks='Записные книжки',ledger='Гроссбух',confess='Признание',diner='В закусочной',letter='Письмо',baron='Барон',union='Профсоюз'}
}
local common={compf='Подсказка попутчика',compw='Рассказ попутчика',compe='Отвлекающий манёвр',compp='Последние сбережения',compi='Первый шаг',compa='Старые связи',compr='Знакомый почерк',compro='Тайная дорога',compl='Всё сходится',duty='Наследство',oldfriends='Старые друзья',prisoner='Допрос пленника',rival='Перемирие',confess='Признание',bribe='Подкуп',surrender='Сдача в плен',notice='След',counter='Ответный ход',complost='Расставание',reveal='Открытие',vwin='Поражение'}
local extra={
 {birds='Хозяйка воронов',bait='Добровольный плен',nurse='Раненый слуга',spy='Три ночи у логова',letters='Перехват гонца',survivor='Выживший',persuade='Союз хуторов',shame='Позор на площади',drill='Ополчение',sewer='Старый водосток',disguise='Под видом торговца',water='Водонос',rain='Гроза над стеной',sell='Последнее добро',hat='С миру по монете',tax='Сборщик податей',hoard='Деревенский клад',tourney='Турнир',loan='Долг ростовщику',cook='Кухарка из логова',bread='Записка в хлебе',mason='Старый каменщик',merc='Поединок',smuggle='Контрабандисты',scene='Место гибели',boy='Свидетели ночи',ledger='Счётная книга',letter='Забытое письмо',scout='Горная тропа',herders='Пастухи',oldroad='Старая дорога',rafts='Плотогоны',rubble='Завал',square='Речь на площади',elders='Совет стариков',ashes='Пепелище',burn='Первый огонь',carts='Телеги для долины',drag='Изгнание',pattern='Общая картина',eaves='Тайный сговор',scholar='Учёный из столицы',papers='Записи старшего',sage='Отшельница',forest='Лесной народ',tunnel='Подкоп'},
 {morgue='Газетный архив',grab='Допрос в переулке',bait='Живая приманка',honest='Честный полицейский',door='У двери свидетеля',fire='Пожарная лестница',coal='Угольный люк',block='Сбор по кварталу',shark='Долг ростовщику',linen='Записка в белье',excop='Бывший патрульный',clerk='Бухгалтер',da='У прокурора',scene='Место преступления',window='Свидетели ночи',freighter='Капитан сухогруза',freight='Товарный поезд',marsh='Через солончаки',milk='Молочный рейс',bridge='Северный мост',murphy='Чай у Мерфи',shove='Срочный отъезд',safehouse='Дом на окраине',threads='Нити между уликами',seer='Гадалка с пирса',cloak='В гардеробе',boxes='Ящики с бумагами',flat='Обыск квартиры',comp='Напарник',molerev='Крот',bribe='Подкуп',bait2='Приманка'}
}
local patterns={{'улик','Улика',10},{'след','По следу',10},{'письм','Письмо',12},{'ключ','Ключ',8},{'архив','Архив',7},{'свидетел','Свидетель',3},{'страж','Стража',9},{'крепост','У стен крепости',9},{'замок','Замок',9},{'союз','Союз',3},{'бой','Схватка',14},{'допрос','Допрос',4},{'карт','Карта',2},{'оскол','Осколки',10},{'в горы','Горная дорога',11},{'документ','Документы',7},{'лес','Лесная тропа',11},{'жертв','Жертва',13},{'записк','Записка',12},{'деньг','Цена вопроса',8}}
local emblems={
 grab=3,clerk=3,maid=3,witness=3,boxer=14,barman=4,carlo=4,phone=4,ask=4,grill=4,
 bar=3,scene=10,track=10,letters=12,letter=12,confess=4,ledger=7,sage=3,forest=11,
 morgue=7,archive=7,newsboys=12,comp=3,hook=2,suspects=3,click=1,accuse=3,lie=4,
 lab=1,spy=10,raid=8,key=8,locker=8,plans=2,tail=10,press=12,threads=2,pattern=2,
 photo=2,photos=2,papers=7,window=3,docks=16,priest=13,chest=8,bridge=11,storm=9
}
local utf8=require 'utf8'
local function describe(c,v)
 local desc=c.label or c.txt or c.name or ''
 if c.choice and c.choice>0 then desc=v.path[c.choice].label end
 local title=v.e3 and c.name or extra[v.genre][c.action] or titles[v.genre][c.action] or common[c.action]
 if desc:find('квартир',1,true) then title=title or 'Обыск квартиры' end
 if desc:find('спичк',1,true) then title=title or 'Обгоревшая спичка' end
 local icon
 for _,p in ipairs(patterns) do if desc:find(p[1],1,true) then
  title=title or p[2] icon=p[3] break
 end end
 if not title then
  local phrase=desc:match('^[^,%.:]+') or desc
  -- 14.12.2026: раньше длинная фраза заменялась на «Расследование · N» (PV: непонятно, что это).
  --   Теперь название — начало настоящего текста события, обрезанное по слову до ~24 знаков, с многоточием.
  local a=utf8.offset(phrase,25)
  if a then phrase=phrase:sub(1,a-1):gsub('%s+%S*$','')..'…' end
  if #phrase>0 then
   local k=utf8.codepoint(phrase)
   if k>=1072 and k<=1103 then phrase=utf8.char(k-32)..phrase:sub(3) end
  end
  title=#phrase>0 and phrase or c.name or 'Эпизод'
 end
 if c.name=='Финал' then title='Финал' end
 if c.name=='Финал' then icon=7 end
 local first=#desc>0 and utf8.codepoint(desc,1)
 if first and first>=1072 and first<=1103 then desc=utf8.char(first-32)..desc:sub(3) end
 return title,desc,emblems[c.action] or icon or skill[c.skill] or (v.genre==1 and 9 or 10)
end
return function(ui)
 local r,t=ui.rect,ui.text
 local atlas,quads,mask,glint
 local cache=setmetatable({},{__mode='k'})
 local function init()
  atlas=g.newImage('symbols.png')
  local w,h=atlas:getDimensions()
  quads={}
  for i=1,16 do quads[i]=g.newQuad((i-1)%4*w/4+4,math.floor((i-1)/4)*h/4+4,w/4-8,h/4-8,w,h) end
  mask=g.newShader[[
   vec4 effect(vec4 tint, Image tex,vec2 uv,vec2 xy){
    vec4 c=Texel(tex,uv);
    c.a*=smoothstep(.04,.17,max(c.r,max(c.g,c.b)));
    return c*tint;
   }
  ]]
  glint=g.newShader[[
   extern vec2 tilt;
   extern float shine;
   vec4 effect(vec4 tint,Image tex,vec2 uv,vec2 xy){
    vec2 p=uv-.5;
    vec2 q=p/(1.+dot(p,tilt)*.042)+.5;
    if(min(q.x,q.y)<0. || max(q.x,q.y)>1.)discard;
    vec4 c=Texel(tex,q);
    float beam=1.-smoothstep(.0,.095,abs(q.x+q.y*.36-shine));
    c.rgb+=beam*vec3(.20,.18,.16)*c.a;
    return c*tint;
   }
  ]]
 end
 local function symbol(i,x,y,size)
  local q=quads[i]
  local _,_,w,h=q:getViewport()
  g.setColor(1,1,1) g.setShader(mask)
  g.draw(atlas,q,x-size/2,y-size/2,0,size/w,size/h)
  g.setShader()
 end
 local function bake(c,v)
  if not atlas then init() end
  local canvas=g.newCanvas(360,532)
  canvas:setFilter('linear','linear')
  g.push('all') g.setCanvas(canvas) g.origin() g.setScissor() g.clear(0,0,0,0)
  local title,desc,emblem=describe(c,v)
  local hue=tint[(c.tier or -1)+1] or 0xbab3c3
  local gold=0xe2a761
  local function box(col,x,y,w,h)
   r(col,x+6,y,w-12,h) r(col,x,y+6,w,h-12)
  end
  box(hue,9,9,342,514) box(0x261c2d,13,13,334,506)
  box(gold,20,20,320,492) box(0x18172d,22,22,316,488)
  for k=1,10 do r(hue,44+k*9,44+k*7,272-k*18,186-k*14,.014) end
  symbol(emblem,180,135,196)
  if skill[c.skill] then
   box(gold,24,24,56,56) box(0x302239,27,27,50,50) symbol(skill[c.skill],52,52,43)
  end
  r(gold,23,240,314,2) r(0x2b1e2b,23,242,314,64)
  t(title,180,273,ui.fit(title,294,31),0xffebc1,.5)
  r(gold,23,305,314,3) r(0xf4d3a4,24,308,312,198)
  box(hue,66,298,228,45) box(0x21192d,69,301,222,39)
  t(tier[(c.tier or -1)+1] or 'Другой ход',180,319,23,hue,.5)
  local size=23
  local lines
  repeat
   local _,l=ui.font(size):getWrap(desc,282)
   lines=l
   if #lines*(size+3)<=141 or size<=14 then break end
   size=size-1
  until false
  local count=math.min(#lines,math.floor(141/(size+3)))
  for j=1,count do
   t(lines[j]..(j==count and #lines>count and '…' or ''),180,422+(j-(count+1)/2)*(size+3),size,0x342033,.5)
  end
  for i=0,1 do for j=0,1 do
   g.push() g.translate(i*360,j*532) g.scale(1-i*2,1-j*2)
   for k=0,5 do r(gold,17+4*k,37-4*k,5,5) end
   r(0xffe6a0,16,16,9,9) r(hue,18,18,5,5)
   g.pop()
  end end
  g.pop()
  cache[c]=canvas
  return canvas
 end
 local function draw(c,v,x,y,scale,tiltX,tiltY,light,muted)
  if scale<.005 then return end
  local pic=cache[c] or bake(c,v)
  g.push('all') g.translate(x,y) g.scale(scale)
  g.rotate(tiltX*.018)
  r(0x040517,-164,-246,344,518,.65)
  if light then
   local hue=tint[(c.tier or 0)+1]
   for i=1,7 do r(hue,-170-i*2,-254-i*2,340+i*4,508+i*4,.04) end
   glint:send('tilt',{tiltX,tiltY}) glint:send('shine',light) g.setShader(glint)
  end
  if muted then g.setColor(.56,.56,.65,.86) else g.setColor(1,1,1) end
  g.draw(pic,-180,-266)
  g.pop()
 end

 -- ===================== КАРТОЧКА-«ФОТО» ДЛЯ ДОСКИ СТРУКТУРЫ (14.12.2026) =====================
 -- Зачем: на доске «Структура произведения» (story_stage.lua) карточки книги висят мелкими
 --   «фотографиями» на булавках, как на рефе PV: бумажная рамка, тёмное окно с картинкой,
 --   под ним название и тир. Большая карта выбора (draw выше) остаётся для экрана выбора акта.
 -- Размер холста 180×232 (пропорции полароида). Рисуется один раз на карточку и кэшируется
 --   в photos (слабые ключи: старые идеи уходят из памяти сами).
 -- Картинка пока заглушка: эмблема из атласа symbols.png, та же, что на большой карте
 --   (describe выбирает её по действию E2, иначе по навыку). Настоящие иллюстрации PV подставит
 --   сюда же: вместо symbol(emblem,…) нарисовать свою картинку в окне 12..168 × 12..142.
 local photos=setmetatable({},{__mode='k'})
 local function bakePhoto(c,v)
  if not atlas then init() end
  local canvas=g.newCanvas(180,232)
  canvas:setFilter('linear','linear')
  g.push('all') g.setCanvas(canvas) g.origin() g.setScissor() g.clear(0,0,0,0)
  local title,_,emblem=describe(c,v)
  -- цвет тира (Мусорная…Шедевральная); у невыбранного хода без тира — серо-лиловый
  local hue=tint[(c.tier or -1)+1] or 0xbab3c3
  r(0xc9ad80,0,0,180,232) r(0xf1dcb0,2,2,176,228)            -- бумага: тёмный обрез + светлое поле
  r(0x9c8460,11,11,158,133) r(0x1b1730,12,12,156,131)        -- окно картинки с тонкой рамкой
  for k=1,9 do r(hue,12+k*7,12+k*5,156-k*14,131-k*10,.03) end -- мягкое свечение цвета тира к центру
  symbol(emblem,90,78,100)
  t(title,90,166,ui.fit(title,160,19),0x3a2630,.5)            -- название (то же, что на большой карте)
  r(0xc2a57c,44,187,92,3) r(0xc2a57c,56,197,68,3)             -- «строчки текста», как на рефе
  r(hue,14,214,152,6) r(0x000000,14,219,152,1,.18)            -- полоска цвета тира внизу
  g.pop()
  photos[c]=canvas
  return canvas
 end
 -- Вход: c — карточка (K) или невыбранный ход (A), v — идея; x,y — центр в текущих координатах;
 --   scale — 1 = 180×232; alpha 0..1; muted — бледная (альтернатива); rot — наклон в радианах.
 -- Вызывается из story_stage.lua (доска, нижняя панель, полёт карты).
 local function photo(c,v,x,y,scale,alpha,muted,rot)
  if scale<.005 or alpha<=0 then return end
  local pic=photos[c] or bakePhoto(c,v)
  g.push('all') g.translate(x,y) g.rotate(rot or 0) g.scale(scale)
  r(0x05040c,-86,-110,180,232,.45*alpha)                     -- тень под фото
  if muted then g.setColor(.64,.6,.72,.78*alpha) else g.setColor(1,1,1,alpha) end
  g.draw(pic,-90,-116)
  g.pop()
 end
 -- Вторым значением отдаём помощников для доски: фото, текст карточки и название тира.
 -- Старые вызовы require('story_card')(ui) берут только первое значение и не меняются.
 -- prepare — заранее испечь фото (story_stage.lua зовёт до обрезки рамкой доски: печь холст внутри
 --   включённого scissor ненадёжно, часть фото обрезалась).
 return draw,{photo=photo,prepare=function(c,v) if not photos[c] then bakePhoto(c,v) end end,describe=describe,tier=function(i) return tier[(i or -1)+1] end,hue=function(i) return tint[(i or -1)+1] or 0xbab3c3 end}
end
