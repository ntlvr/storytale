-- E4 · КОМПРЕССОР (литературный слой). Из книги Composer'а (карточки = цепочки событий) — живой
-- текст: заголовок и 1–3 предложения на карточку, синопсис по абзацу на акт (2–4 предложения).
--
-- Зачем (PV 2026-12-15): «по сухим фактам логичность не оценить». Симуляция пишет журнал фактов
-- («Х купил у Y Z за 13 мон.»), а читатель ждёт сцены: кто, ради чего, что из этого вышло.
-- Компрессор ничего не выдумывает о мире: каждое предложение стоит на событии карточки, мотив —
-- на цели, ради которой персонаж сделал шаг (e.goal, пишет e4act M.ev), связка — на типе причины
-- (e.ctype: motive/knew/item/given). Без LLM, процедурно.
--
-- Что делает:
--   1) ЧИСТКА: деньги, «(половина вперёд)», «(яд, X)» и прочие служебные скобки — прочь; «Ответ: «…»» —
--      в речь; предметы без собственного имени — со строчной («флакон сонной травы»).
--   2) ЛИЦА: побочный персонаж, который появляется только в одной карточке, называется по роли
--      («вор», «казначей», «королева»), остальные при первом появлении — «казначей Оттон».
--      Падежи ролей — sim/e3words.lua M.forms (та же склонялка, что у E3).
--   3) СЖАТИЕ: подряд идущие поступки одного лица — одно предложение через «и» («купил… и подлил…»);
--      разговоры, расспросы, слухи без лжи в карточке не пересказываются, если есть что-то весомее.
--   4) МОТИВ: «Чтобы занять трон, …», «Загнанный долгами, …», «Не зная, что Y солгал, …» — из цели
--      шага, долга, лжи среди причин. Мотив одного лица не повторяется в соседних карточках.
--   5) СВЯЗКИ между карточками по типу причины: «Узнав об этом,» (знание), «Поэтому/И тогда»
--      (мотив/предмет), «Но» (отказ, неудача, «не поверил», провал цели), «Тем временем» (нет связи).
--
-- Связи: вход — мир W и книга из sim/e4compose.lua M.compose; выход — book.prose = {cards, synopsis}.
-- Вызывает tools/e4/prose.lua (10 книг Музы); позже — экран книги в LÖVE (зона Codex).
-- Стиль пока средний (без «КАРОЧ» низкого Стиля и без «Такие дела» высокого).

local U=require 'sim.e4util'
local Words=require 'sim.e3words'
local M={}

-- Участвует ли агент a в событии e (исполнитель или адресат).
local function has(e,a) return a and (e.who==a.id or e.whom==a.id) end

-- Женские формы ролей и роль правителя по полу (title из пакета жанра — мужская форма).
local FEM={['правитель']='королева',['купец']='купчиха',['маг']='чародейка',
 ['вор']='воровка',['трактирщик']='трактирщица',['опальный рыцарь']='опальная воительница',['герой']='героиня'}
local MASC={['правитель']='король'}
local function roleOf(a) if a.sex=='f' then return FEM[a.title] or a.title end return MASC[a.title] or a.title end

-- Буква ли перед позицией i (UTF-8: кириллица = ведущий 0xD0/0xD1 + байт 0x80–0xBF; латиница).
local function letterBefore(s,i)
 if i<=1 then return false end
 local p=s:byte(i-1)
 if (p>=65 and p<=90) or (p>=97 and p<=122) then return true end
 if p>=0x80 and p<=0xBF and i>2 then local q=s:byte(i-2) return q==0xD0 or q==0xD1 end
 return false
end
local function letterAt(s,i)
 local b=s:byte(i) if not b then return false end
 return b==0xD0 or b==0xD1 or (b>=65 and b<=90) or (b>=97 and b<=122)
end
-- Заменить слово w на r только целиком (не внутри другого слова). n — сколько раз (nil — все).
-- Вход: строка, слово, замена, лимит. Выход: новая строка. Зовут people() и things() ниже.
local function replaceWord(s,w,r,n)
 local out,i,done={},1,0
 while true do
  local a,b=s:find(w,i,true)
  if not a or (n and done>=n) then out[#out+1]=s:sub(i) break end
  if not letterBefore(s,a) and not letterAt(s,b+1) then out[#out+1]=s:sub(i,a-1)..r done=done+1 else out[#out+1]=s:sub(i,b) end
  i=b+1
 end
 return table.concat(out)
end

-- Первая буква строки — заглавная / строчная (кириллица и латиница).
local UP,DOWN={}, {}
do local lo='абвгдеёжзийклмнопрстуфхцчшщъыьэюя' local hi='АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ'
 local i=1 for c in lo:gmatch('[\xD0\xD1][\x80-\xBF]') do local h=hi:sub(2*i-1,2*i) UP[c]=h DOWN[h]=c i=i+1 end end
local function cap(s) local c=s:sub(1,2) if UP[c] then return UP[c]..s:sub(3) end return s:sub(1,1):upper()..s:sub(2) end
local function low(s) local c=s:sub(1,2) if DOWN[c] then return DOWN[c]..s:sub(3) end return s end

-- Формы имени по падежам (как их строил e4: U.decl), чтобы найти имя в тексте в любом падеже.
local CASE={nom=nil,gen='g',dat='d',acc='a',ins='i',pre='p'}
local function nameForms(a)
 local f={nom=a.name}
 for k,c in pairs(CASE) do f[k]=U.decl(a.name,a.sex,c) end
 return f
end

--------------------------------------------------------------------------------
-- Чистка одной строки события. Вход: текст. Выход: текст без служебных скобок и денег.
--------------------------------------------------------------------------------
local function clean(s)
 s=s:gsub('%s*%b()','')
 s=s:gsub(' за %d+ мон%.:',':'):gsub(' за %d+ мон%.',''):gsub(' %d+ мон%.','')
 -- (в шаблонах Lua «а?» относится к последнему БАЙТУ буквы, поэтому окончания рода — через %S*)
 s=s:gsub('(обещал%S*) через %d+ тактов','%1 расплатиться позже')
 s=s:gsub('(%S+) (спросил%S*) (.-) про (.-)%. Ответ: «(.-)»%.','%1 %2 %3 про %4 — ответ был: «%5».')
 s=s:gsub(' %.','.'):gsub('%.%.','.'):gsub('%s+',' ')
 return s
end

--------------------------------------------------------------------------------
-- Главная функция. Вход: мир W, книга b (e4compose). Выход: b.prose={cards={{n,act,title,text}},synopsis={…}}.
--------------------------------------------------------------------------------
function M.render(W,b)
 local E=W.events
 local H,V=W.byRole.hero,W.byRole.villain
 local C=b.cards

 -- 2) Кто сколько раз появляется в карточках (кроме завязки): один раз — по роли.
 local seenIn={}
 for _,c in ipairs(C) do if c.n>1 then local here={}
  for _,id in ipairs(c.eventIds) do local e=E[id]
   for _,x in ipairs({e.who,e.whom}) do if x then here[x]=true end end
   for _,a in ipairs(W.agents) do if e.text:find(a.name,1,true) or e.text:find(U.decl(a.name,a.sex,'g'),1,true) then here[a.id]=true end end
  end
  for x in pairs(here) do seenIn[x]=(seenIn[x] or 0)+1 end
 end end
 local introduced={}
 local goalLine,rewrite
 local function a0(e) return e.who and W.agents[e.who] end
 local NAMES={} for _,a in ipairs(W.agents) do NAMES[#NAMES+1]=a.name end -- роли («воровка») — не имена, их строчим
 -- строчная первая буква, если строка не начинается с имени (имена всегда с заглавной)
 local function lowx(s) for _,n in ipairs(NAMES) do if s:sub(1,#n)==n and not letterAt(s,#n+1) then return s end end
  for _,it in ipairs(W.items) do if s:sub(1,#it.nom)==it.nom then return s end end return low(s) end
 -- заглавная в начале каждого предложения (после замены имён на роли «воровка и Эдвин…»)
 local function caps(s) s=cap(s) return (s:gsub('([%.!?] )([\xD0\xD1][\x80-\xBF])',function(p,c) return p..(UP[c] or c) end)) end
 local function people(s)
  for _,a in ipairs(W.agents) do if a~=H and a~=V then
   local nf=nameForms(a)
   -- род склонения — род самого слова роли: «казначей» мужского рода и у женщины (казначею Фелиции)
   local rf=Words.forms(roleOf(a),(a.sex=='f' and FEM[a.title]) and 'f' or 'm')
   local order={'gen','dat','acc','ins','pre','nom'}
   if (seenIn[a.id] or 0)<=1 and a.role~='ruler' then
    -- эпизодическое лицо: имя не нужно, роли хватает
    for _,k in ipairs(order) do local r=(k=='nom') and rf.nom or rf[k] s=replaceWord(s,nf[k],r) end
   elseif not introduced[a.id] then
    -- первое появление: «казначей Оттон», «королеве Агнессе»
    for _,k in ipairs(order) do
     local a1=s:find(nf[k],1,true)
     if a1 then s=replaceWord(s,nf[k],((k=='nom') and rf.nom or rf[k])..' '..nf[k],1) introduced[a.id]=true break end
    end
   end
  end end
  return s
 end
 -- Предметы без собственного имени — со строчной (одна заглавная во всём названии).
 local function things(s)
  for _,it in ipairs(W.items) do
   local caps=0 for w in it.nom:gmatch('%S+') do if UP[low(w):sub(1,2)] and w:sub(1,2)~=low(w):sub(1,2) then caps=caps+1 end end
   if caps==1 then for _,f in ipairs({it.nom,it.acc,it.gen}) do s=replaceWord(s,f,low(f)) end end
  end
  return s
 end

 -- 4) Мотив для события. Выход: префикс «Чтобы …, » или nil.
 local lastMotive={}
 local function goalPhrase(g) g=g:gsub('%s*%b()',''):gsub(':.*$','') return low(g) end
 local function motive(e,prevCard)
  local a=e.who and W.agents[e.who]
  if not a then return nil end
  -- ложь среди причин, адресованная самому исполнителю: он действует, не зная правды
  for _,c in ipairs(e.cause or {}) do local x=E[c]
   if x and x.note and x.note:find('^ложь') and x.whom==a.id and x.who then
    local liar=W.agents[x.who]
    return 'Не зная, что '..liar.name..' '..U.g(liar,'солгал','солгала')..', '
   end
  end
  if a.role=='keeper' and (e.kind=='sell' or e.kind=='give' or e.kind=='buy') then return U.g(a,'Загнанный','Загнанная')..' долгами, ' end
  if e.goal and e.gmain and (a==H or a==V) and lastMotive[a.id]~=e.goal and (e.gkind~='expose' or e.kind~='denounce') then
   lastMotive[a.id]=e.goal
   local g=goalPhrase(e.goal)
   if e.gkind=='remove' and g:find('^поквитаться') or g:find('^отомстить') then return U.g(a,'Одержимый','Одержимая')..' местью, ' end
   return 'Чтобы '..g..', '
  end
  return nil
 end

 -- Итог цели — фразой о том, что изменилось в мире, а не «цель достигнута — …».
 -- Вид цели узнаём по её тексту в событии (у итога нет исполнителя шага, e.gkind пуст).
 goalLine=function(e,c)
  local a=W.agents[e.who] local g=e.text:match('— (.*)%.$') or ''
  local won=e.text:find('достигнута',1,true) local lost=e.text:find('провалена',1,true)
  local own=c.text:find('добил',1,true)
  if won then
   if g:find('трон',1,true) and a==V then return 'Замысел удался: '..a.name..' — '..U.g(a,'король','королева')..'.' end
   if g:find('мёртвых',1,true) or g:find('ритуал',1,true) then return 'Замысел '..U.decl(a.name,a.sex,'g')..' свершился: мёртвые поднимаются.' end
   if g:find('сестр',1,true) then return own and ('Сестра '..U.decl(a.name,a.sex,'g')..' спасена.') or ('Сестра '..U.decl(a.name,a.sex,'g')..' спасена — но не '..U.g(a,'его','её')..' руками.') end
   if g:find('разоблачить',1,true) then return 'Заговор раскрыт'..(own and '' or ', хоть и не руками '..U.decl(a.name,a.sex,'g'))..'.' end
   if g:find('отомстить',1,true) or g:find('поквитаться',1,true) then return a.name..' '..U.g(a,'отомстил','отомстила')..'.' end
   if g:find('остановить',1,true) then return 'Злодей остановлен'..(own and '' or ' — но не руками '..U.decl(a.name,a.sex,'g'))..'.' end
   return a.name..' '..U.g(a,'добился','добилась')..' своего.'
  end
  if lost then
   if W.link=='rival' and (g:find('ритуал',1,true) or g:find('мёртвых',1,true)) and W.byKey.cure.gone then return 'Эликсир выпит — и ритуалу без него не бывать: замысел '..U.decl(a.name,a.sex,'g')..' рухнул.' end
   if g:find('сестр',1,true) then return 'Надежды '..U.decl(a.name,a.sex,'g')..' рухнули: эликсира больше нет.' end
   return a.name..' '..U.g(a,'проиграл','проиграла')..': '..low(g:gsub(':.*$',''))..' уже не выйдет.'
  end
  return 'Для '..U.decl(a.name,a.sex,'g')..' всё потеряло смысл.'
 end
 -- Живые обороты для частых строк журнала (смысл тот же, факты те же).
 rewrite=function(t,e)
  t=t:gsub('подозревает (%S+): смерть (.-)%.','подозревает %1 в смерти %2.')
  t=t:gsub('подозревает (%S+): срезанный кошель%.','подозревает %1 в краже кошелька.')
  t=t:gsub(' внезапно скончал(%S*) в (.-)%.',' внезапно скончал%1 — прямо в %2.')
  -- «не нашёл X там, где говорил Y: сведения устарели» → поиск и опоздание
  if e.kind=='stale' and a0(e) then local x=a0(e)
   local it,where=t:match('не %S+ (.-) там, где (.-): сведения устарели')
   if it then t=x.name..' '..U.g(x,'искал','искала')..' '..it..' там, где '..where..', но '..U.g(x,'опоздал','опоздала')..': вещь уже ушла.' end
  end
  -- слухи: только первый, как услышанное
  t=t:gsub('(%S+) (слушал%S*) разговоры (.-)%. Слухи: говорят, ([^;]+);?.*$','%1 %2 разговоры %3 и %2 главное: %4.')
  t=t:gsub(', решает спасти свою шкуру и сдать (%S+)%.',', решает спасти свою шкуру: сдать %1, пока не поздно.')
  -- обмен героя со злодеем — та самая сделка с совестью
  local a=e.who and W.agents[e.who]
  if e.kind=='swap' and a and e.whom and ((a==H and e.whom==V.id) or (a==V and e.whom==H.id)) then
   local give,get=t:match('обменялись: (.-) за (.-)%.$')
   if give then
    -- в журнале имена предметов в именительном: «за что» и «что отдал» — винительный
    local function acc(x) for _,it in ipairs(W.items) do if low(x)==low(it.nom) then return it.acc end end return x end
    if a==V then give,get=get,give end
    return H.name..' '..U.g(H,'отдал','отдала')..' врагу '..acc(give)..' — в обмен на '..acc(get)..'.' end
  end
  return t
 end

 -- 3) Текст карточки: весомые события, сжатые по исполнителю, с мотивом в начале.
 local LIGHT={ask=true,listen=true,inquire=true,chat=true,arrive=true,depart=true,drop=true,notice=true,heal=true}
 local function body(c)
  local evs={}
  for _,id in ipairs(c.eventIds) do local e=E[id] if not e.routine then evs[#evs+1]=e end end
  -- лёгкие (разговоры без лжи) выкидываем, если в карточке есть что-то весомее
  local heavy=false for _,e in ipairs(evs) do if not LIGHT[e.kind] then heavy=true end end
  if heavy then local k={} for _,e in ipairs(evs) do if not LIGHT[e.kind] or (e.note and e.note:find('^ложь')) then k[#k+1]=e end end evs=k end
  -- не больше трёх: ключевое событие и ближайшие к нему
  while #evs>3 do
   local drop=1 for i,e in ipairs(evs) do if e.id~=c.key and (LIGHT[e.kind] or i==1) then drop=i break end end
   table.remove(evs,drop)
  end
  local sents,subj,kinds={}, {}, {}
  local NOJOIN={goal=true,plan=true,clock=true,learn=true}
  local pre
  for _,e in ipairs(evs) do
   local t=clean(e.text)
   -- итог цели: Composer уже переписал его по-человечески («добился своего», «сбылось не его руками»)
   if e.kind=='goal' then t=goalLine(e,c) end
   t=rewrite(t,e)
   local a=e.who and W.agents[e.who]
   local i=#sents
   -- тот же исполнитель, что в прошлом предложении, — склеиваем через «и»
   -- (не клеим, если в прошлом предложении уже есть второе лицо через «, и …» — иначе неясно, кто «забрал»)
   if i>0 and a and subj[i]==a.id and t:sub(1,#a.name)==a.name and #sents[i]<180 and not sents[i]:find(', и ',1,true) and not t:find(', и ',1,true) and not NOJOIN[e.kind] and not NOJOIN[kinds[i] or ''] then
    sents[i]=sents[i]:gsub('%.$','')..' и '..t:sub(#a.name+2)
   else
    sents[#sents+1]=t subj[#sents]=a and a.id kinds[#sents]=e.kind
   end
   if not pre then pre=motive(e) end
  end
  if pre and sents[1] then sents[1]=pre..lowx(sents[1]) end
  local s=table.concat(sents,' ')
  return caps(things(people(s))),pre
 end

 -- Заголовки: по виду ключевого события и обстоятельствам.
 local function title(c)
  local e=E[c.eventIds[1]] for _,id in ipairs(c.eventIds) do if id==c.key then e=E[id] end end
  local k=c.kind local a=e.who and W.agents[e.who]
  if k=='contra' then return 'Завязка' end
  if k=='poison' then local y=e.whom and W.agents[e.whom]
   if not y then for _,x in ipairs(W.agents) do if x~=a and e.text:find(U.decl(x.name,x.sex,'g'),1,true) then y=x end end end return 'Кубок для '..(y and (y.role=='ruler' and U.g(y,'короля','королевы') or U.decl(y.name,y.sex,'g')) or 'гостя') end
  if k=='crown' and a then return U.g(a,'Новый король','Новая королева') end
  if k=='sellout' then return 'Цена верности' end
  if k=='loyal' then return 'Верность' end
  if k=='rite' then return 'Ночь Пепла' end
  if k=='swap' and a and e.whom and ((a==H and e.whom==V.id) or (a==V and e.whom==H.id)) then return 'Сделка с совестью' end
  if k=='goal' then
   if c.text:find('добил',1,true) then return a==H and 'Своими руками' or 'Торжество '..U.decl(a.name,a.sex,'g') end
   if c.text:find('сбылось',1,true) then return 'Чужими руками' end
   return 'Крушение надежд'
  end
  if k=='clock' then return c.text:find('умерла',1,true) and 'Слишком поздно' or 'Время уходит' end
  if k=='death' then local y=W.agents[e.who] return y and ('Смерть '..(y==H and 'героя' or y==V and 'злодея' or U.decl(y.name,y.sex,'g'))) or 'Смерть' end
  if k=='unmask' then return 'Ложь раскрыта' end
  if k=='plan' and c.text:find('отомстить',1,true) then return 'Месть' end
  return c.title
 end

 -- 5) Связка карточки с прошлой. Вход: карточка, прошлая карточка, есть ли уже мотив-префикс.
 local CAUSE={'Поэтому','И тогда','Из-за этого'}
 local NOC={'Тем временем','А','Между тем'}
 local ci,ni=0,0
 local function failure(c,txt)
  local k=E[c.key] or {}
  if (k.kind=='death' and k.who==H.id) or (k.kind=='arrest' and k.whom==H.id) then return true end
  return c.kind=='refuse' or c.kind=='loyal' or c.kind=='caught' or txt:find('не поверил',1,true) or txt:find('проиграл',1,true)
   or txt:find('умерла, не дождавшись',1,true) or txt:find('потеряло смысл',1,true) or txt:find('пытал',1,true)
 end
 local function linkType(c,prev)
  if not prev then return nil end
  local inPrev={} for _,id in ipairs(prev.eventIds) do inPrev[id]=true end
  local ty
  for _,id in ipairs(c.eventIds) do local e=E[id]
   for _,x in ipairs(e.cause or {}) do if inPrev[x] then ty=(e.ctype and e.ctype[x]) or ty or 'given' if ty=='knew' then return ty end end end
  end
  return ty
 end
 local function connect(c,prev,txt,hasPre)
  if not prev or prev.kind=='contra' then return txt end
  if failure(c,txt) then return 'Но '..lowx(txt) end
  local ty=linkType(c,prev)
  if hasPre then return txt end
  if ty=='knew' then return 'Узнав об этом, '..lowx(txt) end
  if ty then ci=ci+1 return CAUSE[(ci-1)%#CAUSE+1]..' '..lowx(txt) end
  -- тот же исполнитель, что в прошлой карточке, — продолжение его линии, а не «тем временем»
  local kc,kp=E[c.key],E[prev.key]
  if kc and kp and kc.who and kc.who==kp.who then return 'Затем '..lowx(txt) end
  ni=ni+1 return NOC[(ni-1)%#NOC+1]..' '..lowx(txt)
 end

 -- Завязка: замысел злодея, цель героя, связь судеб — не больше трёх строк.
 local function setup(c)
  -- порядок: замысел злодея, связь судеб (E4.4), цель героя; затем прочее о паре — всего не больше трёх
  local lines,used={}, {}
  local function take(f) for _,id in ipairs(c.eventIds) do local e=E[id] if not used[id] and #lines<3 and f(e) then used[id]=true lines[#lines+1]=clean(e.text) return end end end
  take(function(e) return e.who==V.id end)
  take(function(e) return W.linkText and e.text==W.linkText end)
  take(function(e) return e.who==H.id or e.text:find('(герой)',1,true) end)
  take(function(e) return has(e,V) or has(e,H) end)
  local s=table.concat(lines,' ')
  -- «советник правителя (Агнесса)» — скобки чистка бы съела вместе с именем: «советник королевы Агнессы»
  local R=W.byRole.ruler
  if R then for _,id in ipairs(c.eventIds) do local raw=E[id].text if raw:find('правителя ('..R.name..')',1,true) then
   local rf=Words.forms(roleOf(R),R.sex=='f' and 'f' or 'm')
   s=s:gsub('правителя',rf.gen..' '..U.decl(R.name,R.sex,'g'),1) introduced[R.id]=true end end end
  s=s:gsub('(%S+) %(герой%) хочет','%1 мечтает только об одном —'):gsub('%(герой%) ','')
  return caps(things(people(s)))
 end

 local outCards={}
 local prev
 for _,c in ipairs(C) do
  local txt,pre
  if c.kind=='contra' then txt=setup(c) else txt,pre=body(c) end
  txt=cap(txt)
  local linked=connect(c,(prev and prev.act==c.act) and prev or nil,txt,pre~=nil)
  outCards[#outCards+1]={n=c.n,act=c.act,title=title(c),text=txt,linked=cap(linked),w=c.weight,kind=c.kind}
  prev=c
 end

 -- Синопсис: абзац на акт, 2–4 предложения — самые весомые карточки акта (по порядку),
 -- первое предложение каждой, со связками между выбранными.
 local syn={}
 for act=1,3 do
  local pool={} for _,x in ipairs(outCards) do if x.act==act then pool[#pool+1]=x end end
  local pick={}
  if act==1 and pool[1] then pick[1]=pool[1] end
  local rest={} for _,x in ipairs(pool) do if x~=pick[1] then rest[#rest+1]=x end end
  -- в синопсис — поступки и повороты, не поиски и тайники (вес ниже на 4)
  local SOFTK={drop=true,find=true,ask=true,listen=true,chat=true,stale=true,inquire=true}
  local function sw(x) return x.w-(SOFTK[x.kind] and 4 or 0) end
  table.sort(rest,function(a,b) if sw(a)~=sw(b) then return sw(a)>sw(b) end return a.n<b.n end)
  for _,x in ipairs(rest) do if #pick<4 then pick[#pick+1]=x end end
  table.sort(pick,function(a,b) return a.n<b.n end)
  local parts={}
  for i,x in ipairs(pick) do
   local s=(i==1) and x.text or x.linked
   local first=s:match('^(.-[%.!?])%s') or s
   if #first<60 then first=s:match('^(.-[%.!?]%s.-[%.!?])%s') or s end
   parts[#parts+1]=first
  end
  syn[act]=table.concat(parts,' ')
 end
 b.prose={cards=outCards,synopsis=syn}
 return b.prose
end


return M
