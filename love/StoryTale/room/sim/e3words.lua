-- E3.1 · Слова: падежи, род и шаблоны текста (этап 7 плана PV, «текст»).
--
-- Зачем: тексты пакетов пишутся шаблонами, а не склейкой строк с %s. Имя героя или
-- противника можно поставить в любой падеж и согласовать с родом:
--   {hero}        — именительный («Мара Сойер»);
--   {hero.gen}    — родительный («Мары Сойер»), .dat .acc .ins .pre — остальные падежи;
--   {hero.he}     — местоимение (он/она), {hero.He} — с заглавной, {hero.him} — его/её
--                   (винительный), {hero.his} — его/её (притяжательное);
--   {hero?рыцарь|воительница} — выбор по роду (m|f).
-- Вместо hero — enemy (противник). Модуль чистый: не знает мира и навыков.
--
-- Связи: e3worlds.lua заполняет шаблоны пакета при сборке (M.fill через M.deep);
-- e3text.lua берёт местоимения и падежи для синопсиса (M.forms). Род персонажей —
-- в sim/e3cast.lua (поле g у героев и злодеев).
--
-- Склонение — правила для имён и фамилий в русском (по последней букве и роду). Покрыты:
-- мужские на согласную (+а, +у, +а, +ом/ем, +е), на -й (-я, -ю, -я, -ем, -е), на -ь,
-- прилагательные на -ый/-ой/-ий (Чёрный → Чёрного), фамилии на -ов/-ев (твор. -ым, только
-- последнее слово);
-- слова на -а/-я обоих родов (Мара → Мары, Мару, Марой); женские на согласную и любые
-- на -о/-е/-и/-у/-ю/-э не склоняются (Морвен, Элис Уорд, Джо). Исключения — таблица EXACT.
--------------------------------------------------------------------------------
local M={}
local CASES={'gen','dat','acc','ins','pre'}

-- Последняя буква и окончание (UTF-8: русские буквы — по 2 байта).
local function tail(w,n) return w:sub(-2*n) end
local function cut(w,n) return w:sub(1,#w-2*n) end
local SIBILANT={['ж']=1,['ш']=1,['ч']=1,['щ']=1,['ц']=1}
local VELAR={['г']=1,['к']=1,['х']=1}
local CONS='бвгджзклмнпрстфхцчшщ'
local function isCons(ch) return CONS:find(ch,1,true)~=nil end

-- Исключения: слово → {gen,dat,acc,ins,pre}. Пакет может дополнить (M.exact).
local EXACT={}
function M.exact(word,forms) EXACT[word]=forms end

-- Склонение одного слова. Вход: слово, род 'm'|'f', одушевлённость (всегда да — люди).
-- Выход: таблица {gen,dat,acc,ins,pre}.
local function word(w,g,surname)
 if EXACT[w] then local e=EXACT[w] return {gen=e[1],dat=e[2],acc=e[3],ins=e[4],pre=e[5]} end
 local same={gen=w,dat=w,acc=w,ins=w,pre=w}
 if #w<4 then return same end
 local last,last2=tail(w,1),tail(w,2)
 -- Прилагательные (часть имени: «Чёрный Ульрих», «Великая»).
 if g=='m' and (last2=='ый' or last2=='ой') then
  local s=cut(w,2) return {gen=s..'ого',dat=s..'ому',acc=s..'ого',ins=s..'ым',pre=s..'ом'} end
 if g=='m' and last2=='ий' then
  local s=cut(w,2)
  if VELAR[tail(s,1)] then return {gen=s..'ого',dat=s..'ому',acc=s..'ого',ins=s..'им',pre=s..'ом'} end
  return {gen=s..'его',dat=s..'ему',acc=s..'его',ins=s..'им',pre=s..'ем'} end
 if g=='f' and (last2=='ая') then
  local s=cut(w,2) return {gen=s..'ой',dat=s..'ой',acc=s..'ую',ins=s..'ой',pre=s..'ой'} end
 -- Слова на -а/-я склоняются в обоих родах (Мара, Никита).
 if last=='а' then
  local s=cut(w,1)
  -- после «ц» — «ы» (настоятельницы), после шипящих и г/к/х — «и»
  local y=(VELAR[tail(s,1)] or (SIBILANT[tail(s,1)] and tail(s,1)~='ц')) and 'и' or 'ы'
  local o=SIBILANT[tail(s,1)] and 'ей' or 'ой'
  return {gen=s..y,dat=s..'е',acc=s..'у',ins=s..o,pre=s..'е'} end
 if last=='я' then
  local s=cut(w,1)
  if tail(s,1)=='и' then return {gen=s..'и',dat=s..'и',acc=s..'ю',ins=s..'ей',pre=s..'и'} end
  return {gen=s..'и',dat=s..'е',acc=s..'ю',ins=s..'ей',pre=s..'е'} end
 if g=='f' then return same end   -- женские на согласную и на гласную (кроме -а/-я) не склоняются
 if last=='й' then
  local s=cut(w,1) return {gen=s..'я',dat=s..'ю',acc=s..'я',ins=s..'ем',pre=s..'е'} end
 if last=='ь' then
  local s=cut(w,1) return {gen=s..'я',dat=s..'ю',acc=s..'я',ins=s..'ем',pre=s..'е'} end
 if not isCons(last) then return same end   -- Джо, Гёте: не склоняются
 -- Фамилии (последнее слово имени из двух и более) на -ов/-ев/-ёв: творительный -ым.
 -- Имена так не склоняются (Эдвин → Эдвином), поэтому правило только для фамилий.
 -- Русские фамилии на -ин/-ын (Пушкин) не отличить от имён (Эдвин, Мартин): для них — M.exact.
 if surname and (last2=='ов' or last2=='ев' or last2=='ёв') then
  return {gen=w..'а',dat=w..'у',acc=w..'а',ins=w..'ым',pre=w..'е'} end
 local o=SIBILANT[last] and 'ем' or 'ом'
 return {gen=w..'а',dat=w..'у',acc=w..'а',ins=w..o,pre=w..'е'}
end
M.word=word

-- Формы персонажа: имя во всех падежах + местоимения. Вход: имя, род. Кэшируется.
local cache={}
function M.forms(name,g)
 g=g or 'm'
 local k=name..'|'..g
 if cache[k] then return cache[k] end
 local f={nom=name,g=g,he=g=='f' and 'она' or 'он',him=g=='f' and 'её' or 'его',
  his=g=='f' and 'её' or 'его'}
 f.He=g=='f' and 'Она' or 'Он'
 for _,c in ipairs(CASES) do
  local words={}
  for w in name:gmatch('%S+') do words[#words+1]=w end
  local parts={}
  for i,w in ipairs(words) do parts[i]=word(w,g,#words>1 and i==#words)[c] end
  f[c]=table.concat(parts,' ')
 end
 cache[k]=f
 return f
end

-- Заполнение шаблона. ctx = {hero=формы, enemy=формы}. Неизвестный ключ — ошибка (в
-- пакете опечатка), а не тихая дыра в тексте.
function M.fill(s,ctx)
 if type(s)~='string' or not s:find('{',1,true) then return s end
 return (s:gsub('{([%w]+)([%.%?]?)([^}]*)}',function(who,sep,rest)
  local f=assert(ctx[who],'E3 text: unknown role {'..who..'}')
  if sep=='' then return f.nom end
  if sep=='?' then
   local m,w=rest:match('^([^|]*)|(.*)$')
   assert(m,'E3 text: bad gender choice {'..who..'?'..rest..'}')
   return f.g=='f' and w or m
  end
  return assert(f[rest],'E3 text: unknown form {'..who..'.'..rest..'}')
 end))
end

-- Заполнить все строки таблицы (рекурсивно, на месте). Нужна e3worlds для пакета.
function M.deep(t,ctx,seen)
 seen=seen or {}
 if seen[t] then return t end
 seen[t]=true
 for k,x in pairs(t) do
  if type(x)=='string' then t[k]=M.fill(x,ctx)
  elseif type(x)=='table' then M.deep(x,ctx,seen) end
 end
 return t
end

-- Первая буква строчной (для текста после тире или связки), если строка не начинается
-- с имени из names (имена пишутся с заглавной всегда).
local UP='АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ'
local LOW='абвгдеёжзийклмнопрстуфхцчшщъыьэюя'
local DOWN={}
for i=1,#UP/2 do DOWN[UP:sub(2*i-1,2*i)]=LOW:sub(2*i-1,2*i) end
function M.lowerFirst(s,names)
 for _,n in ipairs(names or {}) do if s:sub(1,#n)==n then return s end end
 local ch=s:sub(1,2)
 if DOWN[ch] then return DOWN[ch]..s:sub(3) end
 local a=s:sub(1,1)
 if a:match('%u') then return a:lower()..s:sub(2) end
 return s
end
return M
