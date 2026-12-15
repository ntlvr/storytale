-- E4 · КОМПРЕССОР v2 (литературный слой). Из книги Composer'а (карточки = цепочки событий) — связный
-- текст: экспозиция, карточки по 1–2 предложения, синопсис по абзацу на акт, эпилог.
--
-- Зачем (PV 2026-12-15): v1 переписывал строки журнала заменами и давал тавтологии («Чтобы добыть
-- эликсир, Изольда забрала эликсир»), повторы и связки без причины; читать было нельзя. v2 строит текст
-- ЗАНОВО из полей события (кто, кого, что, где, вид), а не из его строки, через «модель читателя».
--
-- Правила (критерии PV и координатора, «колесо историй» как образец):
--   1) ЭКСПОЗИЦИЯ: обычная жизнь героя до беды (занятие — от его дома на карте), затем побуждающее
--      событие («Но тихой она оставалась недолго…»), злодей, связь судеб и обстоятельство из замысла.
--   2) МОДЕЛЬ ЧИТАТЕЛЯ (R): лицо при первом упоминании — с ролью (и эпитетом по характеру у побочных):
--      «болтливая трактирщица Грета»; дальше — имя; в том же предложении второй раз — роль или «тот/та»;
--      тот же субъект, что в прошлом предложении, — «он/она». Эпизодическое лицо (одно событие на весь
--      текст) — только по роли, без имени. Вещь: первый раз полностью («ключ от сокровищницы»), потом
--      коротко («ключ»).
--   3) КАЖДЫЙ ФАКТ ОДИН РАЗ: мотив пишется раз на лицо и акт и только высокого уровня («Ради сестры»,
--      «Рвясь к трону»), никогда не повторяет действие; мотив не ставится при причинной связке.
--   4) СВЯЗКИ: «Поэтому/Тогда/Из-за этого/Узнав об этом/В ответ» — только если прошлое предложение
--      стоит среди причин события (e.cause); «Но» — неудача; «Тем временем» — смена линии героя/злодея,
--      не чаще раза на абзац. Каждая связка записывается в R.links (проверяет линтер, M.lint).
--   5) СЛИЯНИЕ: подряд идущие поступки одного лица — одно предложение («купил… и подлил…»); разговоры
--      и расспросы без лжи выпадают, если в карточке есть поступок весомее.
--   6) РАЗНООБРАЗИЕ: у вида события 2–3 варианта сказуемого, выбор — хэш (мир, событие): тот же мир
--      даёт тот же текст (детерминизм).
--   7) ФИНАЛ: эпилог по судьбам героя и злодея (жив, в темнице, цель, сестра), без повтора последней
--      карточки.
-- Компрессор ничего не выдумывает о ХОДЕ истории: каждое предложение после экспозиции стоит на событии.
-- Выдумано только оформление: занятие героя (по типу его дома) и эпитеты (по чертам a.t).
--
-- Связи: вход — мир W и книга из sim/e4compose.lua M.compose (cards: eventIds, key, act, weight,
-- causeCards); выход — b.prose={cards, synopsis, links}. Линтер M.lint — tools/e4/lint.lua и
-- tools/e4/muse.lua (отчёт по 10 книгам). Падежи имён — U.decl (e4util), ролей и эпитетов —
-- Words.forms (sim/e3words.lua). Стиль пока средний (без «КАРОЧ» низкого Стиля и «Такие дела» высокого).

local U=require 'sim.e4util'
local Words=require 'sim.e3words'
local M={}
-- «королём», а не «королем» (склонялка e3words ставит -ем после мягкой основы)
Words.exact('король',{'короля','королю','короля','королём','короле'})
Words.exact('купец',{'купца','купцу','купца','купцом','купце'})

--------------------------------------------------------------------------------
-- Строки: заглавная/строчная буква (UTF-8 кириллица), чистка служебного.
--------------------------------------------------------------------------------
local UP,DOWN={}, {}
do local lo='абвгдеёжзийклмнопрстуфхцчшщъыьэюя' local hi='АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ'
 local i=1 for c in lo:gmatch('[\xD0\xD1][\x80-\xBF]') do local h=hi:sub(2*i-1,2*i) UP[c]=h DOWN[h]=c i=i+1 end end
local function cap(s) local c=s:sub(1,2) if UP[c] then return UP[c]..s:sub(3) end return s:sub(1,1):upper()..s:sub(2) end
local function low(s) local c=s:sub(1,2) if DOWN[c] then return DOWN[c]..s:sub(3) end return s end
M.cap,M.low=cap,low

-- Буква ли в позиции i (кириллица = ведущий байт 0xD0/0xD1; латиница).
local function letterAt(s,i)
 local b=s:byte(i) if not b then return false end
 return b==0xD0 or b==0xD1 or (b>=65 and b<=90) or (b>=97 and b<=122)
end
local function letterBefore(s,i)
 if i<=1 then return false end
 local p=s:byte(i-1)
 if (p>=65 and p<=90) or (p>=97 and p<=122) then return true end
 if p>=0x80 and p<=0xBF and i>2 then local q=s:byte(i-2) return q==0xD0 or q==0xD1 end
 return false
end

-- Чистка строки журнала (для запасного пути, когда у вида события нет шаблона): деньги, служебные
-- скобки, «через N тактов». Вход: текст. Выход: текст.
local function clean(s)
 s=s:gsub('%s*%b()','')
 s=s:gsub(' за %d+ мон%.:',':'):gsub(' за %d+ мон%.',''):gsub(' %d+ мон%.','')
 s=s:gsub('(обещал%S*) через %d+ тактов','%1 расплатиться позже')
 s=s:gsub(' %.','.'):gsub('%.%.','.'):gsub('%s+',' ')
 return s
end

-- Детерминированный выбор варианта: хэш строки (мир + событие + метка) → индекс 1..n.
local function pick(W,key,n) return (tonumber(U.hash(tostring(W.seed)..':'..tostring(W.simSeed)..':'..key),16)%n)+1 end

--------------------------------------------------------------------------------
-- Словарь лиц: роль по полу, эпитет по характеру. Роль героя не называется (он вводится занятием).
--------------------------------------------------------------------------------
-- ROLE[role] = {мужская форма, женская форма, род слова для женщины}. «казначей» — мужского рода и у
-- женщины (склоняется как м.р.: «казначею Фелиции»).
local ROLE={
 ruler={'король','королева'}, keeper={'казначей','казначей','m'}, merchant={'купец','купчиха'},
 mage={'маг','чародейка'}, thief={'вор','воровка'}, innkeeper={'трактирщик','трактирщица'},
 priest={'настоятель','настоятельница'}, exile={'опальный рыцарь','опальная воительница'},
}
-- Роль злодея — по его цели (usurp — советник, rite — некромант).
local function villainRole(W,a)
 local k=U.main(a).kind
 if k=='rite' then return a.sex=='f' and 'некромантка' or 'некромант' end
 return a.sex=='f' and 'советница' or 'советник'
end
-- Роль лица: слово и его грамматический род. Вход: мир, агент. Выход: слово|nil, 'm'|'f'.
local function roleOf(W,a)
 if a.role=='villain' then return villainRole(W,a),a.sex end
 local r=ROLE[a.role] if not r then return nil end
 if a.sex=='f' then return r[2],r[3] or 'f' end
 return r[1],'m'
end
-- Эпитет первого упоминания побочного лица — по самой яркой черте характера (a.t из пакета жанра).
-- Порог .8/.2 — «яркая» черта: у роли по умолчанию черты .3–.7, крайние значения — характер.
local function epithet(a)
 if a.role=='ruler' or a.role=='hero' or a.role=='villain' then return nil end
 local t=a.t or {}
 if (t.talk or 0)>=.85 then return 'болтливый' end
 if (t.greed or 0)>=.8 then return 'жадный' end
 if (t.honesty or 1)<=.2 then return 'лживый' end
 if (t.loyalty or 0)>=.8 then return 'верный' end
 if (t.courage or 1)<=.3 then return 'трусливый' end
 return nil
end
-- Прилагательное м.р. на -ый → ж.р. на -ая.
local function adjF(w) return (w:gsub('ый$','ая'):gsub('ий$','ая'):gsub('ой$','ая')) end

local CC={nom=nil,gen='g',dat='d',acc='a',ins='i',pre='p'}
-- Формы фразы (роль, эпитет + роль) по падежам: nom/gen/dat/acc/ins/pre.
local function phraseForms(s,g) local f=Words.forms(s,g) f.nom=s return f end
local function nameCase(a,c) if c=='nom' or not c then return a.name end return U.decl(a.name,a.sex,CC[c]) end
-- Указательное местоимение для второго упоминания в том же предложении («тот/та»).
local DEM={m={nom='тот',gen='того',dat='тому',acc='того',ins='тем',pre='том'},f={nom='та',gen='той',dat='той',acc='ту',ins='той',pre='той'}}
local PRON={m={nom='он',gen='его',dat='ему',acc='его',ins='им',pre='нём'},f={nom='она',gen='её',dat='ей',acc='её',ins='ей',pre='ней'}}

--------------------------------------------------------------------------------
-- Словарь вещей: полное имя при первом упоминании, короткое потом. Формы nom/acc/gen/ins/pre.
--------------------------------------------------------------------------------
local function F(nom,acc,gen,ins,pre,suf) suf=suf or '' return {nom=nom..suf,acc=acc..suf,gen=gen..suf,ins=ins..suf,pre=pre..suf} end
local ITEM={
 crown ={full=F('корона','корону','короны','короной','короне',' Вальдгарда'), short=F('корона','корону','короны','короной','короне')},
 key   ={full=F('ключ','ключ','ключа','ключом','ключе',' от сокровищницы'), short=F('ключ','ключ','ключа','ключом','ключе')},
 seal  ={full=F('королевская печать','королевскую печать','королевской печати','королевской печатью','королевской печати'), short=F('печать','печать','печати','печатью','печати')},
 relic ={full=F('Чаша Рассвета','Чашу Рассвета','Чаши Рассвета','Чашей Рассвета','Чаше Рассвета'), short=F('Чаша','Чашу','Чаши','Чашей','Чаше')},
 scroll={full=F('Свиток Пепла','Свиток Пепла','Свитка Пепла','Свитком Пепла','Свитке Пепла'), short=F('свиток','свиток','свитка','свитком','свитке')},
 letter={full=F('письмо','письмо','письма','письмом','письме',' с печатью из чёрного воска'), short=F('письмо','письмо','письма','письмом','письме')},
 poison={full=F('флакон','флакон','флакона','флаконом','флаконе',' сонной травы'), short=F('яд','яд','яда','ядом','яде')},
 cure  ={full=F('эликсир','эликсир','эликсира','эликсиром','эликсире',' живой воды'), short=F('эликсир','эликсир','эликсира','эликсиром','эликсире')},
 sword ={full=F('Меч Рассвета','Меч Рассвета','Меча Рассвета','Мечом Рассвета','Мече Рассвета'), short=F('меч','меч','меча','мечом','мече')},
 map   ={full=F('карта','карту','карты','картой','карте',' подземелий'), short=F('карта','карту','карты','картой','карте')},
 ring  ={full=F('перстень','перстень','перстня','перстнем','перстне',' с рубином'), short=F('перстень','перстень','перстня','перстнем','перстне')},
 purse ={full=F('кошель','кошель','кошеля','кошелем','кошеле',' старого золота'), short=F('кошель','кошель','кошеля','кошелем','кошеле')},
 casket={full=F('шкатулка','шкатулку','шкатулки','шкатулкой','шкатулке',' с жемчугом'), short=F('шкатулка','шкатулку','шкатулки','шкатулкой','шкатулке')},
 beads ={full=F('янтарное ожерелье','янтарное ожерелье','янтарного ожерелья','янтарным ожерельем','янтарном ожерелье'), short=F('ожерелье','ожерелье','ожерелья','ожерельем','ожерелье')},
 idol  ={full=F('золотой идол','золотой идол','золотого идола','золотым идолом','золотом идоле'), short=F('идол','идол','идола','идолом','идоле')},
}

--------------------------------------------------------------------------------
-- МОДЕЛЬ ЧИТАТЕЛЯ. R знает, кого и что читатель уже видел, кто был субъектом прошлого предложения,
-- кто назван в прошлом и в текущем предложении. Новый R — на каждый отдельно читаемый текст
-- (синопсис; список карточек). Вход: мир W, счёт упоминаний (эпизодичность). Выход: таблица R.
--------------------------------------------------------------------------------
local function reader(W,count)
 return {W=W,intro={},items={},count=count or {},last=nil,lastPron=false,prev={},cur={},links={},motive={},tw=0,
  motKnown={},state={},jailEv={},trace={},contViol=0,rendered={}}
end
-- Начать новое предложение: названные в текущем становятся «прошлыми».
local function nextSentence(R) R.prev=R.cur R.cur={} R.curSubj=nil R.curItem={} end
-- Начать новый абзац (карточку): местоимение-субъект через границу абзаца не переносится.
local function newPara(R) R.locSaid=nil R.prevText=nil R.last=nil R.prev={} R.cur={} R.tw=0 R.lastConn=nil end

-- Как назвать лицо a в падеже c. Вход: R, агент, падеж ('nom'...). Выход: строка.
-- Порядок: (1) уже названо в этом предложении — роль («королева») или «тот/та»;
-- (2) эпизодическое (≤1 события на весь текст) — роль, при первом упоминании с эпитетом;
-- (3) первое упоминание — «[эпитет] роль Имя»; (4) имя было в прошлом предложении — роль, если есть;
-- (5) иначе имя.
local function ref(R,a,c)
 c=c or 'nom'
 local W=R.W
 local role,rg=roleOf(W,a)
 local H,V=W.byRole.hero,W.byRole.villain
 local out
 if R.cur[a.id] and R.curSubj==a.id then
  out=PRON[a.sex=='f' and 'f' or 'm'][c]
 elseif R.cur[a.id] then
  if c=='nom' then out=DEM[a.sex=='f' and 'f' or 'm'].nom
  elseif role and a.role~='hero' then out=phraseForms(role,rg)[c] else out=nameCase(a,c) end
 elseif (R.count[a.id] or 0)<=1 and role and a~=H and a~=V and a.role~='ruler' then
  local ep=not R.intro[a.id] and epithet(a)
  local ph=role if ep then ph=(rg=='f' and adjF(ep) or ep)..' '..role end
  out=phraseForms(ph,rg)[c]
 elseif not R.intro[a.id] then
  local ep=epithet(a)
  if role and a~=H then
   local ph=role if ep then ph=(rg=='f' and adjF(ep) or ep)..' '..role end
   out=phraseForms(ph,rg)[c]..' '..nameCase(a,c)
  else out=nameCase(a,c) end
 elseif R.prev[a.id] and role and a~=H and (a.role=='ruler' or a==V) then
  out=phraseForms(role,rg)[c]
 else out=nameCase(a,c) end
 R.intro[a.id]=true R.cur[a.id]=true
 return out
end
-- Как назвать вещь it в падеже c: первый раз полно, потом коротко.
local IPRON={m={nom='он',acc='его',gen='него',ins='им',pre='нём'},f={nom='она',acc='её',gen='неё',ins='ей',pre='ней'},n={nom='оно',acc='его',gen='него',ins='им',pre='нём'}}
local function iref(R,it,c)
 c=c or 'acc'
 -- вторая встреча вещи в том же предложении — местоимение («забрал корону и надел её»)
 if R.curItem and R.curItem[it.id] then local t=IPRON[it.g or 'm'] or IPRON.m return t[c] or t.acc end
 R.curItem=R.curItem or {} R.curItem[it.id]=true
 local d=ITEM[it.key or '']
 if not d then local s=({nom=it.nom,acc=it.acc,gen=it.gen})[c] or it.nom R.items[it.id]=true return low(s) end
 local f=R.items[it.id] and d.short or d.full
 R.items[it.id]=true
 return f[c] or f.nom
end

-- Найти агента по форме имени в строке после позиции (для разбора «на Изольду», «против Ортрана»).
local function agentIn(W,s)
 if not s then return nil end
 for _,a in ipairs(W.agents) do
  for _,c in ipairs({'nom','gen','dat','acc','ins','pre'}) do local f=nameCase(a,c)
   local i=s:find(f,1,true) if i and not letterBefore(s,i) and not letterAt(s,i+#f) then return a,c end end
 end
end
-- Свободный текст (факт из разговора, запасной путь): имена → ссылки по модели читателя.
-- Вход: R, строка. Выход: строка. Совпадения ищутся по всем падежам, заменяются слева направо.
local function freeText(R,s)
 local W=R.W local hits={}
 for _,a in ipairs(W.agents) do
  local seenForm={}
  for _,c in ipairs({'nom','gen','dat','acc','ins','pre'}) do local f=nameCase(a,c)
   if not seenForm[f] then seenForm[f]=true
    local i=1
    while true do local p,q=s:find(f,i,true) if not p then break end
     -- «монастырь Святой Ильзы» — имя места, не лицо: не заменять
     local saint=s:sub(math.max(1,p-13),p-1):find('Святой $') or s:sub(math.max(1,p-15),p-1):find('Святого $')
     if not letterBefore(s,p) and not letterAt(s,q+1) and not saint then hits[#hits+1]={p=p,q=q,a=a,c=c} end i=q+1 end
   end
  end
 end
 table.sort(hits,function(x,y) return x.p<y.p end)
 local out,i={},1
 for _,h in ipairs(hits) do if h.p>=i then
  out[#out+1]=s:sub(i,h.p-1)
  -- в чужой речи анафора («тот») неуместна: только имя/роль
  local keep=R.cur[h.a.id] R.cur[h.a.id]=nil
  -- говорящий о себе в пересказе: «шепнул, что Эдвин напал на него», а не «на советника»
  if R.curSubj==h.a.id and h.c~='nom' and PRON[h.a.sex=='f' and 'f' or 'm'][h.c] then
   local pr=PRON[h.a.sex=='f' and 'f' or 'm'][h.c]
   -- после предлога — н-форма: «на него», «у неё», «с ним»
   local before=s:sub(math.max(1,h.p-12),h.p-1)
   for _,w in ipairs({'на','у','к','с','от','о','за','про','для','против','при','без','перед'}) do
    if before:sub(-(#w+1))==w..' ' and (#before==#w+1 or before:sub(-(#w+2),-(#w+2))==' ') then pr='н'..pr break end end
   -- родительный без предлога — притяжательное: ставим перед словом («погубил его отца», не «отца его»)
   local pre,wd=(out[#out] or ''):match('^(.-)(%S+) $')
   if h.c=='gen' and pr:sub(1,#'н')~='н' and wd then -- «н» в UTF-8 — 2 байта out[#out]=pre..pr..' '..wd
   else out[#out+1]=pr end
  else out[#out+1]=ref(R,h.a,h.c) end
  if keep then R.cur[h.a.id]=true end
  i=h.q+1 end end
 out[#out+1]=s:sub(i)
 local r=table.concat(out)
 -- предметы: полные имена из журнала → наш словарь (строчные, короткие при повторе)
 for _,it in ipairs(W.items) do
  for _,c in ipairs({'gen','nom','acc'}) do local f=it[c]
   if f and r:find(f,1,true) then local keep=R.curItem R.curItem={} r=r:gsub(f:gsub('%p','%%%0'),(iref(R,it,c):gsub('%%','%%%%'))) R.curItem=keep end
  end
 end
 return r
end

--------------------------------------------------------------------------------
-- ШАБЛОНЫ событий. T[kind](X) → {p=сказуемое} (субъект — X.a, имя ставит сборщик) или {s=предложение
-- целиком, subj=агент|nil}. Поле fail=true — неудача (связка «Но»). X: e, a (кто), y (кого), it, inn
-- (где), R, G(a,м,ж), S(агент,падеж) = ref, I(вещь,падеж) = iref, v(n) — номер варианта 1..n.
--------------------------------------------------------------------------------
local T={}
local function G(a,m,f) return a.sex=='f' and f or m end
-- «обвинение»: «за заговор» → «в заговоре».
local CRIME={['заговор']='в заговоре',['кражу']='в краже',['убийство']='в убийстве',['колдовство']='в колдовстве',['измену']='в измене',['отравление']='в отравлении',['разбой']='в разбое',['некромантию']='в некромантии',['нападение']='в нападении',['поджог']='в поджоге',['шантаж']='в шантаже',['подлог']='в подлоге'}

T.take=function(X) local a=X.a
 local v=X.v(3)
 if v==1 then return {p=G(a,'забрал','забрала')..' '..X.I(X.it,'acc')} end
 if v==2 then return {p=G(a,'прибрал','прибрала')..' к рукам '..X.I(X.it,'acc')} end
 return {p=G(a,'завладел','завладела')..' '..X.I(X.it,'ins')}
end
T.find=function(X) local a=X.a
 local v=X.v(2)
 if v==1 then return {p=G(a,'нашёл','нашла')..' '..X.I(X.it,'acc')..(X.inn and (' '..X.inn) or '')} end
 return {p=G(a,'отыскал','отыскала')..' '..X.I(X.it,'acc')..(X.inn and (' '..X.inn) or '')}
end
T.steal=function(X) local a=X.a
 if X.v(2)==1 then return {p=G(a,'украл','украла')..' '..X.I(X.it,'acc')..' у '..X.S(X.y,'gen')} end
 return {p=G(a,'выкрал','выкрала')..' у '..X.S(X.y,'gen')..' '..X.I(X.it,'acc')}
end
T.buy=function(X) local a=X.a
 if X.v(2)==1 then return {p=G(a,'купил','купила')..' у '..X.S(X.y,'gen')..' '..X.I(X.it,'acc')} end
 return {p=G(a,'выкупил','выкупила')..' у '..X.S(X.y,'gen')..' '..X.I(X.it,'acc')}
end
T.sell=function(X) return {p=G(X.a,'продал','продала')..' '..X.S(X.y,'dat')..' '..X.I(X.it,'acc')} end
T.give=function(X) return {p=G(X.a,'передал','передала')..' '..X.S(X.y,'dat')..' '..X.I(X.it,'acc')} end
T.gift=function(X) return {p='по дружбе '..G(X.a,'отдал','отдала')..' '..X.S(X.y,'dat')..' '..X.I(X.it,'acc')} end
T.swap=function(X) local a,W=X.a,X.R.W
 local gname=X.e.text:match('обменялись: (.-) за ')
 local gv for _,it in ipairs(W.items) do if it.nom==gname then gv=it end end
 if not gv then return nil end
 local H,V=W.byRole.hero,W.byRole.villain
 local get=X.it
 if (a==H and X.y==V) or (a==V and X.y==H) then
  -- сделка героя со злодеем: пишем от лица героя, что он отдал врагу
  local give,take=gv,get if a==V then give,take=get,gv end
  return {s=X.S(H,'nom')..' '..G(H,'пошёл','пошла')..' на сделку с врагом: '..G(H,'отдал','отдала')..' '..X.S(V,'dat')..' '..X.I(give,'acc')..' в обмен на '..X.I(take,'acc')..'.',subj=H}
 end
 return {p=G(a,'выменял','выменяла')..' у '..X.S(X.y,'gen')..' '..X.I(get,'acc')..' на '..X.I(gv,'acc')}
end
T.drop=function(X) local a,W=X.a,X.R.W
 if X.it and X.it.key=='cure' and a==W.byRole.hero and X.e.loc==a.home then
  return {p=G(a,'довёз','довезла')..' '..X.I(X.it,'acc')..' до дома'} end
 if X.v(2)==1 then return {p=G(a,'спрятал','спрятала')..' '..X.I(X.it,'acc')..(X.inn and (' '..X.inn) or '')} end
 return {p=G(a,'оставил','оставила')..' '..X.I(X.it,'acc')..(X.inn and (' '..X.inn) or '')}
end
T.burn=function(X) local a=X.a
 if X.v(2)==1 then return {p=G(a,'сжёг','сожгла')..' '..X.I(X.it,'acc')} end
 return {p=G(a,'бросил','бросила')..' '..X.I(X.it,'acc')..' в огонь'}
end
T.press=function(X) local a=X.a
 local why=X.e.text:match('%((.-)%)') or ''
 local how=(why=='долг') and 'напомнив о долге' or ('пригрозив выдать '..G(X.y,'его','её')..' тайну')
 return {p=G(a,'вынудил','вынудила')..' '..X.S(X.y,'acc')..' отдать '..X.I(X.it,'acc')..', '..how}
end
T.promise=function(X) local a=X.a
 return {p=G(a,'выпросил','выпросила')..' у '..X.S(X.y,'gen')..' '..X.I(X.it,'acc')..' в долг, '..G(a,'пообещав','пообещав')..' расплатиться позже'}
end
T.broken=function(X) local a=X.a
 if X.v(2)==1 then return {p='так и не '..G(a,'расплатился','расплатилась')..' с '..X.S(X.y,'ins')} end
 return {p='не '..G(a,'вернул','вернула')..' '..X.S(X.y,'dat')..' долг'}
end
T.poison=function(X) local a,y=X.a,X.y
 if X.e.text:find('пытал',1,true) then
  return {p=G(a,'попытался','попыталась')..' отравить '..X.S(y,'acc')..', но '..X.S(y,'nom')..' не '..G(y,'допил','допила')..' кубок',fail=true} end
 if X.v(2)==1 then return {p=G(a,'подлил','подлила')..' яд в кубок '..X.S(y,'gen')} end
 return {p=G(a,'подмешал','подмешала')..' яд в вино '..X.S(y,'gen')}
end
T.death=function(X) local a=X.a local W=X.R.W
 local byPoison=false for _,c in ipairs(X.e.cause or {}) do local x=W.events[c] if x and x.kind=='poison' then byPoison=true end end
 if byPoison then return {s='Яд сделал своё дело: '..X.S(a,'nom')..' '..G(a,'умер','умерла')..(X.inn and (' '..X.inn) or '')..'.',subj=a} end
 if X.e.text:find('погиб',1,true) then
  local k=X.e.whom and W.agents[X.e.whom]
  return {p=G(a,'погиб','погибла')..(k and (' от руки '..X.S(k,'gen')) or '')..(X.inn and (' '..X.inn) or '')} end
 return {p='внезапно '..G(a,'скончался','скончалась')..(X.inn and (' '..X.inn) or '')}
end
T.fight=function(X) local a,y,t=X.a,X.y,X.e.text
 if not y then return nil end
 if t:find('одолел',1,true) and X.it then return {p=G(a,'напал','напала')..' на '..X.S(y,'acc')..' и силой '..G(a,'отнял','отняла')..' '..X.I(X.it,'acc')} end
 if t:find('отбил',1,true) and X.it then return {p=G(a,'напал','напала')..' на '..X.S(y,'acc')..' ради '..X.I(X.it,'gen')..', но '..G(a,'получил','получила')..' отпор',fail=true} end
 if t:find('застал',1,true) then return nil end
 return {p=G(a,'напал','напала')..' на '..X.S(y,'acc')}
end
T.denounce=function(X) local a,y,W=X.a,X.y,X.R.W
 local z=agentIn(W,X.e.text:match(' на (.-) за ')) if not z or not y then return nil end
 local crime=X.e.text:match(' за (.-)%.') or ''
 local cr=CRIME[crime] or ('за '..crime)
 local believe=not X.e.text:find('не повер',1,true)
 local head
 if X.v(2)==1 then head=G(a,'донёс','донесла')..' '..X.S(y,'dat')..' на '..X.S(z,'acc')..', '..(CRIME[crime] and 'обвинив '..G(z,'его','её')..' '..cr or cr)
 else head=G(a,'обвинил','обвинила')..' '..X.S(z,'acc')..' '..cr..' перед '..X.S(y,'ins') end
 if believe then return {p=head..', и '..X.S(y,'nom')..' '..G(y,'поверил','поверила')} end
 return {p=head..', но '..X.S(y,'nom')..' не '..G(y,'поверил','поверила'),fail=true}
end
T.decree=function(X) local a,y=X.a,X.y if not y then return nil end
 local v=X.v(3)
 if v==1 then return {p=G(a,'приказал','приказала')..' схватить '..X.S(y,'acc')} end
 if v==2 then return {p=G(a,'велел','велела')..' страже схватить '..X.S(y,'acc')} end
 return {p=G(a,'отдал','отдала')..' приказ об аресте '..X.S(y,'gen')}
end
local function R0text(X) return X.R.prevText or '' end
T.arrest=function(X) local y=X.y if not y then return nil end
 local W=X.R.W local fail=(y==W.byRole.hero)
 local v=X.v(3) local where=X.inn and (' '..X.inn) or ''
 if R0text(X):find('страж') then v=3 end
 if v==1 then return {s='Стража схватила '..X.S(y,'acc')..where..'.',fail=fail,subj=nil} end
 if v==2 then return {s='Стражники взяли '..X.S(y,'acc')..where..'.',fail=fail,subj=nil} end
 return {s=cap(X.S(y,'acc'))..' схватили'..where..'.',fail=fail,subj=nil}
end
T.chat=function(X) local a,y=X.a,X.y if not y then return nil end
 local fact=X.e.text:match(': (.-)%.$') if not fact then return nil end
 local lie=X.e.note and X.e.note:find('^ложь')
 local head
 if lie then head=G(a,'солгал','солгала')..' '..X.S(y,'dat')..', будто '
 elseif X.v(2)==1 then head=G(a,'рассказал','рассказала')..' '..X.S(y,'dat')..', что '
 else head=G(a,'шепнул','шепнула')..' '..X.S(y,'dat')..', что ' end
 return {p=head..freeText(X.R,fact)}
end
T.sellout=function(X) local a,y,W=X.a,X.y,X.R.W if not y then return nil end
 local fact=X.e.text:match('знал%S*%s+об?%s+%S+: (.-)%.$')
 if fact then return {p='за обещанную награду '..G(a,'выдал','выдала')..' '..X.S(y,'dat')..' чужую тайну: '..freeText(X.R,fact)} end
 local z=agentIn(W,X.e.text:match('против (.-)%.'))
 if z then return {p=G(a,'перешёл','перешла')..' на сторону '..X.S(y,'gen')..' и '..G(a,'согласился','согласилась')..' свидетельствовать против '..X.S(z,'gen')} end
 return nil
end
T.loyal=function(X) local a,y,W=X.a,X.y,X.R.W
 local z=agentIn(W,X.e.text:match('против (.-),'))
 if not z or not y then return nil end
 return {p='не '..G(a,'стал','стала')..' свидетельствовать против '..X.S(z,'gen')..', хотя '..X.S(y,'nom')..' '..G(y,'сулил','сулила')..' награду',fail=true}
end
T.unmask=function(X) local a,y=X.a,X.y if not y then return nil end
 return {p=G(a,'понял','поняла')..', что '..X.S(y,'nom')..' '..G(y,'солгал','солгала')..(X.it and (' про '..X.I(X.it,'acc')) or '')}
end
T.suspect=function(X) local a,y,W=X.a,X.y,X.R.W if not y then return nil end
 local what=X.e.text:match(': (.-)%.$') or ''
 if what:find('^кража') then local it for _,x in ipairs(W.items) do if what:find(x.gen,1,true) then it=x end end
  return {p=G(a,'заподозрил','заподозрила')..' '..X.S(y,'acc')..' в краже'..(it and (' '..X.I(it,'gen')) or '')} end
 if what:find('^смерть') then local z=agentIn(W,what) return {p=G(a,'заподозрил','заподозрила')..' '..X.S(y,'acc')..' в смерти'..(z and (' '..X.S(z,'gen')) or '')} end
 if what:find('кошел') then return {p=G(a,'заподозрил','заподозрила')..' '..X.S(y,'acc')..' в краже кошелька'} end
 return nil
end
T.notice=function(X) local a=X.a
 if X.it then return {p=G(a,'хватился','хватилась')..' '..X.I(X.it,'gen')} end
 return {p=G(a,'обнаружил','обнаружила')..', что кошель срезан'}
end
T.caught=function(X) local a,y=X.a,X.y if not y then return nil end
 if X.it then return {p=G(a,'поймал','поймала')..' '..X.S(y,'acc')..' за руку, когда '..G(y,'тот','та')..' '..G(y,'пытался','пыталась')..' украсть '..X.I(X.it,'acc')} end
 return nil
end
T.extort=function(X) local a,y=X.a,X.y if not y then return nil end
 if X.e.text:find('отказал',1,true) then return {p=G(a,'отказался','отказалась')..' платить '..X.S(y,'dat')..' за молчание'} end
 if X.v(2)==1 then return {p=G(a,'вытянул','вытянула')..' из '..X.S(y,'gen')..' деньги за молчание'} end
 return {p=G(a,'стал','стала')..' шантажировать '..X.S(y,'acc')}
end
T.hire=function(X) local a,y,W=X.a,X.y,X.R.W if not y then return nil end
 local kill=X.e.text:match(' убить (.-) за ')
 if kill then local z=agentIn(W,kill) if z then return {p=G(a,'нанял','наняла')..' '..X.S(y,'acc')..' убить '..X.S(z,'acc')} end end
 if X.it then local z=agentIn(W,X.e.text:match(' у (.-) за '))
  return {p=G(a,'нанял','наняла')..' '..X.S(y,'acc')..' добыть '..X.I(X.it,'acc')..(z and (' у '..X.S(z,'gen')) or '')} end
 return nil
end
T.bribe=function(X) local a,y=X.a,X.y if not y or not X.it then return nil end
 if X.v(2)==1 then return {p=G(a,'подкупил','подкупила')..' '..X.S(y,'acc')..' и '..G(a,'получил','получила')..' '..X.I(X.it,'acc')} end
 return {p='за взятку '..G(a,'выманил','выманила')..' у '..X.S(y,'gen')..' '..X.I(X.it,'acc')}
end
T.forge=function(X) local a,y=X.a,X.y if not y then return nil end
 return {p=G(a,'подделал','подделала')..' письмо, будто '..X.S(y,'nom')..' '..G(y,'готовит','готовит')..' переворот'}
end
T.show=function(X) local a,y,W=X.a,X.y,X.R.W if not y or not X.it then return nil end
 local z=agentIn(W,X.e.text:match('против (.-)%.'))
 local fake=X.e.note and X.e.note:find('подложное')
 local what=(fake and X.it.key=='letter') and 'подложное письмо' or X.I(X.it,'acc')
 local head=G(a,'показал','показала')..' '..X.S(y,'dat')..' '..what..(z and (' — улику против '..X.S(z,'gen')) or '')
 if X.e.text:find('не повер',1,true) then return {p=head..', но '..X.S(y,'nom')..' не '..G(y,'поверил','поверила'),fail=true} end
 return {p=head..', и '..X.S(y,'nom')..' '..G(y,'поверил','поверила')}
end
T.release=function(X) local a=X.a
 if X.v(2)==1 then return {p=G(a,'вышел','вышла')..' из темницы'} end
 return {p=G(a,'вырвался','вырвалась')..' на волю'}
end
T.crown=function(X) local a=X.a
 if X.v(2)==1 then return {p=G(a,'возложил','возложила')..' на себя '..X.I(X.it,'acc')..', и стража '..G(a,'присягнула ему','присягнула ей')} end
 return {p=G(a,'надел','надела')..' '..X.I(X.it,'acc')..' — теперь стража служила '..G(a,'ему','ей')}
end
T.rite=function(X) local a=X.a
 return {s=cap(X.inn or 'Той ночью')..' '..X.S(a,'nom')..' '..G(a,'провёл','провела')..' ритуал Пепла, и над землёй пополз мёртвый туман.',subj=a}
end
T.pick=function(X) local a,y=X.a,X.y if not y then return nil end return {p=G(a,'срезал','срезала')..' кошель у '..X.S(y,'gen')} end
T.ask=function(X) local a,y=X.a,X.y if not y or not X.it then return nil end
 local ans=X.e.text:match('Ответ: «(.-)»')
 if ans and (ans:find('^у ') or ans:find('^в ') or ans:find('^на ')) then
  return {p=G(a,'узнал','узнала')..' от '..X.S(y,'gen')..', что '..X.I(X.it,'nom')..' '..freeText(X.R,ans)} end
 return {p=G(a,'расспросил','расспросила')..' '..X.S(y,'acc')..' про '..X.I(X.it,'acc')}
end
T.inquire=function(X) local a,y=X.a,X.y if not y then return nil end
 local facts=X.e.text:match('%. (.-)%.$')
 local first=facts and facts:match('^([^;]+)')
 if first then return {p=G(a,'расспросил','расспросила')..' '..X.S(y,'acc')..' и '..G(a,'узнал','узнала')..', что '..freeText(X.R,first:gsub(' — ',' — ',1))} end
 return nil
end
T.listen=function(X) local a=X.a
 local r=X.e.text:match('говорят, ([^;]+)')
 if not r then return nil end
 r=r:gsub('%.$','')
 return {p=G(a,'прислушался','прислушалась')..' к разговорам'..(X.inn and (' '..X.inn) or '')..' и '..G(a,'узнал','узнала')..', что '..freeText(X.R,r)}
end
T.plan=function(X) local a,y,t=X.a,X.y,X.e.text
 if not y then return nil end
 if t:find('смерти сестры',1,true) then
  if R0text(X):find('умерла',1,true) then return {p='не '..G(a,'простил','простила')..' '..X.S(y,'dat')..' этой смерти'} end
  if X.v(2)==1 then return {p=G(a,'поклялся','поклялась')..' отомстить '..X.S(y,'dat')..' за сестру'} end
  return {p='не '..G(a,'простил','простила')..' '..X.S(y,'dat')..' смерти сестры'} end
 if t:find('обречена',1,true) then return {p='не '..G(a,'простил','простила')..' '..X.S(y,'dat')..' того, что сестра теперь обречена'} end
 if t:find('замысел сорван',1,true) then return {p='в ярости '..G(a,'поклялся','поклялась')..' отомстить '..X.S(y,'dat')} end
 if t:find('ищет',1,true) and X.it then
  if t:find('избавиться',1,true) then return {p=G(a,'узнал','узнала')..', что '..X.S(y,'nom')..' ищет '..X.I(X.it,'acc')..', и '..G(a,'решил','решила')..' избавиться от соперника'} end
  return {p=G(a,'узнал','узнала')..', что '..X.S(y,'nom')..' ищет '..X.I(X.it,'acc')..', и '..G(a,'бросился','бросилась')..' на поиски сам'..G(a,'','а')} end
 if t:find('знает',1,true) and t:find('тайну',1,true) then return {p=G(a,'понял','поняла')..', что '..X.S(y,'nom')..' знает '..G(a,'его','её')..' тайну, и '..G(a,'решил','решила')..' избавиться от '..X.S(y,'gen')} end
 if t:find('спасти свою шкуру',1,true) then return {p=G(a,'решил','решила')..' спасти свою шкуру и сдать '..X.S(y,'acc')} end
 if t:find('избавиться от',1,true) then return {p=G(a,'решил','решила')..' избавиться от '..X.S(y,'gen')} end
 return nil
end
T.stale=function(X) local a=X.a if not X.it then return nil end
 return {p=G(a,'искал','искала')..' '..X.I(X.it,'acc')..' по чужой подсказке, но '..G(a,'опоздал','опоздала'),fail=true}
end
T.clock=function(X) local W,t=X.R.W,X.e.text local H=W.byRole.hero
 if t:find('хуже',1,true) then
  return {s='Сестре '..X.S(H,'gen')..' становилось всё хуже, и '..G(H,'он','она')..' '..G(H,'был готов','была готова')..' на то, о чём раньше и не '..G(H,'думал','думала')..'.',subj=H} end
 if t:find('умерла, не дождавшись',1,true) then
  return {s='Сестра '..X.S(H,'gen')..' умерла, так и не дождавшись эликсира.',subj=nil,fail=true} end
 if t:find('Праздник Урожая:',1,true) and X.a then
  return {s='На празднике Урожая '..X.S(X.a,'nom')..' '..G(X.a,'назвал','назвала')..' наследника, и путь к трону для заговорщика закрылся.',subj=X.a,fail=(W.byRole.villain and true)} end
 if t:find('Наступила Ночь Пепла',1,true) then return {s='Наступила Ночь Пепла — единственная пора, когда возможен ритуал.'} end
 if t:find('ритуал не состоялся',1,true) then return {s='Ночь Пепла прошла, а ритуал так и не состоялся.',fail=true} end
 if t:find('Срок долга вышел',1,true) and X.a and X.y then
  return {s='Срок долга вышел, и '..X.S(X.a,'nom')..' '..G(X.a,'донёс','донесла')..', что '..X.S(X.y,'nom')..' '..G(X.y,'запустил','запустила')..' руку в казну.',subj=X.a} end
 return nil
end
--------------------------------------------------------------------------------
-- Блок 5: чудовище и магия. Чудовище (W.monster) — не агент: имя с титулом при первом упоминании
-- («Змей Горгул»), дальше только титул. R.mSaid — уже назван.
--------------------------------------------------------------------------------
local function mref(R,c)
 local m=R.W.monster
 -- ins уже с предлогом: «со змеем», «с драконом» (P.monsters)
 if R.mSaid then return c=='gen' and m.gen or c=='ins' and m.ins or m.title end
 R.mSaid=true
 if c=='gen' then return m.gen..' '..U.decl(m.name,'m','g') end
 if c=='ins' then return m.ins..' '..U.decl(m.name,'m','i') end
 return m.title..' '..m.name
end
T.raid=function(X) local W=X.R.W local m=W.monster local t=X.e.text
 if X.y then return {s=cap(mref(X.R))..' ранил '..X.S(X.y,'acc')..' у своего логова.',fail=true} end
 local where=t:match('налетел на (.-)%.$')
 if where then
  if X.v(2)==1 then return {s=cap(mref(X.R))..' налетел на '..where..', и люди прятались по погребам.'} end
  return {s=cap(mref(X.R))..' снова вылетел из логова и обрушился на '..where..'.'} end
 local burnt=t:match('спалил (.-) дотла')
 if burnt then return {s='В третий раз '..mref(X.R)..' не пощадил никого: '..burnt..' сгорел'..(burnt:find('^деревн') and 'а' or burnt:find('^мельниц') and 'а' or burnt:find('^пасек') and 'а' or burnt:find('^лесопил') and 'а' or '')..' дотла.',fail=true} end
 return nil
end
T.slay=function(X) local a=X.a
 return {p=G(a,'сразил','сразила')..' '..mref(X.R,'gen')..' '..X.I(X.it,'ins')..(X.inn and (' '..X.inn) or '')}
end
T.slayfail=function(X) local a=X.a local m=X.R.W.monster local t=X.e.text
 local fight=G(a,'вступил','вступила')..' в схватку '..mref(X.R,'ins')
 if t:find('сильнее',1,true) then return {p=fight..(X.inn and (' '..X.inn) or '')..', но чудовище оказалось сильнее',fail=true} end
 return {p=fight..(X.inn and (' '..X.inn) or '')..', но, '..G(a,'израненный','израненная')..', '..G(a,'отступил','отступила'),fail=true}
end
T.scry=function(X) local a,y=X.a,X.y
 local ans=X.e.text:match('«(.-)»')
 local seen=ans and (X.I(X.it,'nom')..' '..freeText(X.R,ans)) or (X.I(X.it,'nom')..' больше нет на свете')
 if y then return {p=G(a,'заглянул','заглянула')..' для '..X.S(y,'gen')..' в зеркало воды и '..G(a,'увидел','увидела')..', что '..seen..'; колдовство стоило '..G(a,'ему','ей')..' сил'} end
 return {p=G(a,'заглянул','заглянула')..' в зеркало воды и '..G(a,'увидел','увидела')..', что '..seen}
end

T.learn=function(X) local W=X.R.W local H=W.byRole.hero
 local f=X.e.text:match('что видела: (.-)%.$')
 if f then return {s='Сестра '..X.S(H,'gen')..' очнулась и рассказала, что видела: '..freeText(X.R,f)..'.'} end
 return nil
end

--------------------------------------------------------------------------------
-- Итог цели (вид 'goal'): что изменилось в мире. Вход: X (как у шаблонов), карточка. Выход: {s=…}.
--------------------------------------------------------------------------------
T.goal=function(X) local a,W=X.a,X.R.W
 local t=X.e.text local g=t:match('— (.*)%.$') or ''
 local won=t:find('достигнута',1,true) local lost=t:find('провалена',1,true)
 local own=X.own
 if won then
  local V0,H0=W.byRole.villain,W.byRole.hero
  local gk=U.main(a).kind
  if a==V0 and gk=='rite' then return {s='Замысел '..X.S(a,'gen')..' свершился: мёртвые поднимались из могил.',subj=a} end
  if a==H0 and gk=='remove' and U.main(a).motive=='revenge_father' then
   -- «отомстил своими руками» — только если поступок героя есть среди причин гибели/ареста злодея
   -- (до 6 шагов назад), а не если злодея схватили по чужому доносу (ревью PV, книга 5)
   local V0=W.byRole.villain local fate
   for _,x in ipairs(W.events) do if x.id<X.e.id and ((x.kind=='death' and x.who==V0.id) or (x.kind=='arrest' and x.whom==V0.id)) then fate=x end end
   own=false
   if fate then
    local front,seen={fate.id},{}
    for d=1,6 do local nf={}
     for _,id in ipairs(front) do local x=W.events[id]
      if x and x.who==a.id and x.kind~='contra' and x.kind~='plan' and x.kind~='goal' then own=true end
      for _,c in ipairs(x and x.cause or {}) do if not seen[c] then seen[c]=true nf[#nf+1]=c end end end
     front=nf end
   end
   return own and {p=G(a,'отомстил','отомстила')..' за отца'} or {s=W.byRole.villain.name..' '..G(W.byRole.villain,'получил','получила')..' по заслугам — но не от руки '..X.S(a,'gen')..'.',subj=nil} end
  if a==H0 and gk=='remove' then return {s=W.byRole.villain.name..' '..G(W.byRole.villain,'был остановлен','была остановлена')..(own and '' or ' — но не руками '..X.S(a,'gen'))..'.',subj=nil} end
  if a==H0 and gk=='expose' then return {s='Заговор был раскрыт'..(own and '' or ', хоть и не руками '..X.S(a,'gen'))..'.',subj=nil} end
  if g:find('трон',1,true) and a==W.byRole.villain then return {s='Замысел удался: '..X.S(a,'nom')..' '..G(a,'стал','стала')..' '..G(a,'королём','королевой')..'.',subj=a} end
  if g:find('мёртвых',1,true) or g:find('ритуал',1,true) then return {s='Замысел '..X.S(a,'gen')..' свершился: мёртвые поднимались из могил.',subj=a} end
  if g:find('сестр',1,true) then return {s=own and ('Сестра '..X.S(a,'gen')..' была спасена.') or ('Сестра '..X.S(a,'gen')..' была спасена — но не '..G(a,'его','её')..' руками.'),subj=nil} end
  if g:find('разоблачить',1,true) then return {s='Заговор был раскрыт'..(own and '' or ', хоть и не руками '..X.S(a,'gen'))..'.',subj=nil} end
  if g:find('чудовищ',1,true) then return {s='Округа вздохнула свободно: чудовища больше не было.',subj=nil} end
  if g:find('отомстить',1,true) or g:find('поквитаться',1,true) then return {p=G(a,'отомстил','отомстила')} end
  if g:find('остановить',1,true) then return {s='Некромант был остановлен'..(own and '' or ' — но не руками '..X.S(a,'gen'))..'.',subj=nil} end
  return {p=G(a,'добился','добилась')..' своего'}
 end
 if lost then
  if g:find('сестр',1,true) then return {s='Надежды '..X.S(a,'gen')..' рухнули: эликсира больше не было.',fail=true} end
  if g:find('чудовищ',1,true) then return {s='Защищать было уже нечего: родные места '..X.S(a,'gen')..' лежали в пепле.',fail=true} end
  if (g:find('ритуал',1,true) or g:find('мёртвых',1,true)) and W.link=='rival' and W.byKey.cure and W.byKey.cure.gone then
   return {s='Эликсир был выпит, а без него ритуалу не бывать: замысел '..X.S(a,'gen')..' рухнул.',fail=true} end
  if g:find('ритуал',1,true) or g:find('мёртвых',1,true) then return {s='Ритуалу уже не бывать: замысел '..X.S(a,'gen')..' рухнул.',fail=true} end
  if g:find('трон',1,true) then return {s='Трона '..X.S(a,'dat')..' было уже не видать.',fail=true} end
  return {p=G(a,'проиграл','проиграла'),fail=true}
 end
 return nil
end

--------------------------------------------------------------------------------
-- Мотив высокого уровня (раз на лицо и акт). Вход: R, событие, агент. Выход: префикс «Ради сестры »|nil.
-- Никогда не повторяет действие: только цель уровнем выше (сестра, трон, ритуал, месть, своя жизнь).
--------------------------------------------------------------------------------
local DEED={take=true,find=true,steal=true,buy=true,press=true,promise=true,swap=true,poison=true,denounce=true,hire=true,fight=true,burn=true,show=true,forge=true,bribe=true,sellout=true,extort=true,sell=true}
-- МОТИВЫ по id цели (g.motive в e4world/e4act; событие несёт e.motive, пишет e4act M.ev). Раньше
-- мотив угадывался по слову в тексте цели («Эликсир» → «спасая жизнь») и ошибался: злодей, сжигающий
-- эликсир, чтобы свидетельница умерла, «спасал собственную жизнь». Теперь мотив — данные.
-- Значение: список вариантов-префиксов; функция — префикс зависит от мира (кого спасает, о ком молчат).
local MOTIVE={
 save_sister={'Ради сестры ','Думая только о сестре, '},
 protect_home={'Чтобы спасти родные места, ','Защищая родные места, '},
 revenge_father={'Помня об отце, ','Ради памяти отца '},
 save_self={'Спасая собственную жизнь, '},
 silence_witness=function(W,e,a)
  -- кого заставить замолчать — цель поступка (e.gtarget), а не тот, с кем идёт сделка (e.whom):
  -- «выкупил у короля печать», чтобы подделать письмо против свидетеля-героя
  local y=(e.gtarget and W.agents[e.gtarget]) or (e.whom and W.agents[e.whom])
  if W.link=='witness' and e.item and W.items[e.item].key=='cure' then return 'Чтобы сестра '..U.decl(W.byRole.hero.name,W.byRole.hero.sex,'g')..' не заговорила, ' end
  if y then return 'Чтобы '..y.name..' '..G(y,'замолчал','замолчала')..' навсегда, ' end
  return 'Заметая следы, ' end,
 complete_ritual={'Готовясь к ритуалу, '},
 usurp={'Рвясь к трону, ','Ради трона '},
 -- АКТУАЛЬНОСТЬ ЦЕЛИ (ревью Codex: «герой срывает ритуал, который уже прошёл»): если то, чему
 -- герой мешал, уже случилось, мотив меняется. Знает (весть дошла: убеждение после события) —
 -- борется с последствиями; не знает — «не подозревая, что опоздал» (драматическая ирония).
 expose_plot=function(W,e,a)
  local V=W.byRole.villain local cr
  for _,x in ipairs(W.events) do if x.kind=='crown' and x.who==V.id and x.id<e.id then cr=x end end
  if not cr then return 'Чтобы вывести заговорщика на чистую воду, ' end
  -- коронация публична (e4act ACT.crown: весть всем живым) — знают все: борьба с узурпатором
  return 'Чтобы свергнуть узурпатора, ' end,
 stop_rite=function(W,e,a)
  local V=W.byRole.villain
  if not (W.doom and e.t>W.doom) then return 'Чтобы сорвать ритуал, ' end
  -- ритуал виден всем (мёртвый туман, e4act ACT.rite: весть всем живым): герой знает, что опоздал,
  -- и бьётся с последствиями. Ветка «не подозревая» — для вести, которая до лица не дошла
  -- (убеждение о ритуале появилось позже поступка или его нет).
  local b=a.bel['goal:'..V.id]
  if b and b.v=='rite' and b.t<=e.t then return 'Чтобы покончить с некромантом, пока мёртвые бродят по земле, ' end
  return 'Не подозревая, что уже опоздал'..G(a,'','а')..', ' end,
 revenge=function(W,e,a) return G(a,'Одержимый','Одержимая')..' местью, ' end,
 destroy_proof={'Заметая следы, '},
 pay_debt=function(W,e,a) return G(a,'Загнанный','Загнанная')..' долгами, ' end,
 greed={'Ради наживы ','Почуяв выгоду, '},
 save_skin={'Спасая свою шкуру, '},
 recover={'Желая вернуть своё, '},
 bribed={'Соблазнившись наградой, '},
 hire={'Отрабатывая плату, '},
 commission={'Выполняя тайный заказ, '},
 study={'Ради своих изысканий '},
 guard_relic={'Оберегая святыню, '},
 protect={'Оберегая Чашу, '},
 clear_name={'Мечтая вернуть доброе имя, '},
 justice={'Желая справедливости, '},
 loyalty={'Из верности трону '},
 spite={'Назло обидчику '},
 rival={'Устраняя соперника, '},
 fear={},
}
M.MOTIVE=MOTIVE
-- Мотив поступка (раз на лицо и акт). Вход: R, событие, исполнитель, акт. Выход: префикс|nil.
-- Никогда не повторяет действие: мотив — цель уровнем выше. У побочных лиц тоже: читатель должен
-- понимать, зачем трактирщица идёт к королю (метрика motivation, M.metrics).
local function motive(R,e,a,act)
 local W=R.W local H,V=W.byRole.hero,W.byRole.villain
 if not DEED[e.kind] then return nil end
 -- ложь среди причин, адресованная самому исполнителю: он действует, не зная правды
 for _,c in ipairs(e.cause or {}) do local x=W.events[c]
  if x and x.note and x.note:find('^ложь') and x.whom==a.id and x.who and W.agents[x.who]~=a then
   local liar=W.agents[x.who]
   R.motKnown[a.id]=true
   return 'Не зная, что '..ref(R,liar,'nom')..' '..G(liar,'солгал','солгала')..', ' end
 end
 local id=e.motive
 if not id then return nil end
 local k=a.id..':'..act if R.motive[k] then return nil end
 -- донос и улика и есть цель «разоблачить/остановить» — мотив повторил бы действие
 if (id=='expose_plot' or id=='stop_rite' or id=='justice' or id=='save_skin' or id=='loyalty' or id=='spite' or id=='bribed') and (e.kind=='denounce' or e.kind=='show') then return nil end
 local m=MOTIVE[id]
 local out
 if type(m)=='function' then out=m(W,e,a) elseif type(m)=='table' and #m>0 then out=m[pick(W,'m'..id..e.id,#m)] end
 if out then R.motive[k]=true R.motKnown[a.id]=true end
 return out
end

--------------------------------------------------------------------------------
-- Связка перед предложением. Вход: R, событие, прошлое событие (или nil), шаблон (fail), глубина
-- поиска причины (1 — только прямая причина; синопсис — до 4 шагов назад). Выход: строка-связка|''.
-- Каждая связка — в R.links {w=слово, causal=true|false, ev, prev} (их сверяет линтер).
--------------------------------------------------------------------------------
local CAUSAL={'Поэтому ','Тогда ','Из-за этого '}
-- «В ответ» — только на враждебный поступок против субъекта (донос, нападение, яд, кража, давление)
local HOSTILE={fight=true,poison=true,steal=true,press=true,extort=true,forge=true,plan=true,caught=true,pick=true,broken=true}
-- невольные события (смерть, арест, итог, часы) не «делают» связкой: «Поэтому королева погибла» звучит как умысел
local INVOL={death=true,arrest=true,goal=true,clock=true}
M.CAUSAL_WORDS={'Поэтому','Тогда','Из-за этого','Узнав об этом','В ответ','Вскоре','Несмотря на обещание','По наводке','Однако вскоре'}
local function causedBy(W,e,p,depth)
 local seen,front={}, {e.id}
 for d=1,depth do local nf={}
  for _,id in ipairs(front) do local x=W.events[id]
   for _,c in ipairs(x and x.cause or {}) do
    if c==p.id then return (d==1 and x.ctype and x.ctype[c]) or 'given' end
    if not seen[c] then seen[c]=true nf[#nf+1]=c end end end
  front=nf end
 return nil
end
local function lineOf(W,a) if not a then return nil end if a==W.byRole.hero then return 'h' end if a==W.byRole.villain then return 'v' end return nil end
-- ОТНОШЕНИЯ между соседними событиями (ревью Codex): не только «есть причина», но и какая.
-- Вход: прошлое событие, текущее. Выход: связка|nil. Приказ → исполнение — «Вскоре», а не «Но»;
-- обещание → обман — «Несмотря на обещание»; слух/расспрос → находка — «По наводке».
local INFO={listen=true,ask=true,inquire=true,chat=true,learn=true}
local function relation(W,pe,e)
 if pe.kind=='decree' and e.kind=='arrest' and pe.whom==e.whom then return 'Вскоре ' end
 if pe.kind=='promise' and e.kind=='broken' and pe.who==e.who then return 'Несмотря на обещание, ' end
 if INFO[pe.kind] and e.kind=='find' and pe.who==e.who and (not pe.item or pe.item==e.item) then return 'По наводке ' end
 if pe.kind=='arrest' and e.kind=='release' and pe.whom==e.who then return 'Однако вскоре ' end
 if pe.kind=='poison' and e.kind=='death' and pe.whom==e.who then return '' end
 return nil
end
local function connective(R,e,pe,tpl,depth,subj,psubj)
 local W=R.W
 if not pe then return '' end
 local rel=relation(W,pe,e)
 if rel then if rel~='' then R.links[#R.links+1]={w=rel:gsub('[ ,]+$',''),causal=true,ev=e.id,prev=pe.id,rel=true} end R.lastCausal=true return rel end
 if tpl.fail and tpl.p and not tpl.s then
  -- неудача внутри предложения уже несёт «но» («…, но королева не поверила») — вторая «Но» лишняя
  if tpl.p:find(', но ',1,true) then return '' end
 end
 R.lastCausal=false
 if tpl.fail and not (tpl.p and tpl.p:find(', но ',1,true)) then R.links[#R.links+1]={w='Но',causal=false} return 'Но ' end
 local ty=causedBy(W,e,pe,depth)
 if ty and INVOL[e.kind] then ty=nil end
 if ty then
  local w
  if ty=='knew' then w='Узнав об этом, '
  elseif subj and pe.whom==subj.id and pe.who~=subj.id and HOSTILE[pe.kind] then w='В ответ '
  else
   local i=pick(W,'c'..e.id,#CAUSAL)
   if CAUSAL[i]==R.lastConn then i=i%#CAUSAL+1 end
   w=CAUSAL[i] end
  R.lastConn=w R.lastCausal=true
  R.links[#R.links+1]={w=w:gsub('[ ,]+$',''),causal=true,ev=e.id,prev=pe.id}
  return w
 end
 local l1,l2=lineOf(W,subj),lineOf(W,psubj)
 if l1 and l2 and l1~=l2 and R.tw==0 then R.tw=1 R.links[#R.links+1]={w='Тем временем',causal=false} return 'Тем временем ' end
 return ''
end

--------------------------------------------------------------------------------
-- Сборка предложения из события. Вход: R, событие, контекст {act, prev=прошлое событие, depth,
-- own}. Выход: {text, subj, ev, p (сказуемое для слияния), fail} или nil (нечего сказать).
--------------------------------------------------------------------------------
local ACTORLESS={raid=true,clock=true,learn=true}
local function clause(R,e,ctx)
 local W=R.W
 local a=e.who and W.agents[e.who]
 local inn=e.loc and W.locs[e.loc] and W.locs[e.loc].inn
 -- то же место, что в прошлом предложении, — «там» (место звучит один раз)
 if inn and R.locSaid and R.locSaid[e.loc] then inn='там' end
 local X={e=e,a=a,y=e.whom and W.agents[e.whom],it=e.item and W.items[e.item],inn=inn,R=R,own=ctx.own}
 X.S=function(x,c) return ref(R,x,c) end
 X.I=function(it,c) return iref(R,it,c) end
 X.v=function(n) return pick(W,e.kind..e.id,n) end
 -- субъект называем ДО сказуемого: порядок знакомства = порядок чтения
 local pre=nil
 local fn=T[e.kind]
 local snapshot={cur={},intro={},items={},curItem={}}
 for k,v in pairs(R.curItem or {}) do snapshot.curItem[k]=v end
 for k,v in pairs(R.cur) do snapshot.cur[k]=v end
 for k,v in pairs(R.intro) do snapshot.intro[k]=v end
 for k,v in pairs(R.items) do snapshot.items[k]=v end
 local subjTxt
 local usePron=false
 if a then
  if R.last==a.id and not R.lastPron and not ctx.noPron then usePron=true subjTxt=PRON[a.sex=='f' and 'f' or 'm'].nom R.cur[a.id]=true
  else subjTxt=ref(R,a,'nom') end
  R.curSubj=a.id
 end
 -- Шаблоны пишут «кто сделал» (X.a). Событие без исполнителя (тревога стражи — коллективный субъект,
 -- набег чудовища, часы мира) берёт только шаблоны, которые умеют без него (ACTORLESS); остальные —
 -- запасной путь по строке журнала (ревью Codex: вылет на decree без инициатора).
 if not a and not ACTORLESS[e.kind] then fn=nil end
 local tpl=fn and fn(X)
 if tpl and tpl.s then
  -- готовое предложение: субъект называл сам шаблон — откатываем наше «знакомство»
  R.cur=snapshot.cur for k in pairs(R.intro) do if not snapshot.intro[k] then R.intro[k]=nil end end
  for k in pairs(R.items) do if not snapshot.items[k] then R.items[k]=nil end end
  for k in pairs(R.cur) do end
  -- перестроить: шаблон вызывается заново на чистом состоянии
  R.cur={} for k,v in pairs(snapshot.cur) do R.cur[k]=v end
  R.curItem={} for k,v in pairs(snapshot.curItem) do R.curItem[k]=v end
  R.curSubj=nil
  tpl=fn(X)
  return {text=tpl.s,subj=tpl.subj,ev=e,fail=tpl.fail,full=true}
 end
 if not tpl then
  -- запасной путь: строка журнала без служебного, имена по модели читателя
  local raw=clean(e.text)
  if a and raw:sub(1,#a.name)==a.name and not letterAt(raw,#a.name+1) then
   tpl={p=freeText(R,raw:sub(#a.name+2):gsub('%.$',''))}
  else
   R.cur={} for k,v in pairs(snapshot.cur) do R.cur[k]=v end
   for k in pairs(R.intro) do if not snapshot.intro[k] then R.intro[k]=nil end end
   return {text=freeText(R,raw),subj=nil,ev=e,full=true}
  end
 end
 return {subjTxt=subjTxt,pron=usePron,p=tpl.p,subj=a,ev=e,fail=tpl.fail}
end

-- Собрать абзац из списка событий. Вход: R, события (по порядку), контекст {act, depth, own,
-- motive=true|false, merge=true|false}. Выход: строка абзаца.
local function paragraph(R,evs,ctx)
 local sents={}
 local prevE,prevSubj=ctx.prevE,ctx.prevSubj
 local i=1
 while i<=#evs do
  local e=evs[i]
  nextSentence(R)
  local cl
  -- итог цели сразу после короны/ритуала того же лица — тот же факт второй раз; пропускаем
  if e.kind=='goal' and i>1 and prevE and (prevE.kind=='crown' or prevE.kind=='rite') and prevE.who==e.who and e.text:find('достигнута',1,true) then cl=nil
  else cl=clause(R,e,ctx) end
  if cl then
   -- ПАМЯТЬ ЧИТАТЕЛЯ: действует тот, кого читатель видел в темнице, — нужен переход. Ищем в мире
   -- освобождение между арестом и этим событием; есть — «Выйдя из темницы, …»; нет — нарушение
   -- непрерывности (считает M.metrics, continuity).
   local trans=''
   -- (событие раньше ареста — не нарушение: карточка собрала цепочку, начавшуюся до него)
   if cl.subj and not INVOL[e.kind] and R.state[cl.subj.id]=='jailed' and e.id>(R.jailEv[cl.subj.id] or 0) then
    local rel for id=(R.jailEv[cl.subj.id] or 0)+1,e.id-1 do local x=R.W.events[id] if x and x.kind=='release' and x.who==cl.subj.id then rel=x end end
    if rel then trans=(cl.subj.sex=='f' and 'Выйдя' or 'Выйдя')..' из темницы, ' R.state[cl.subj.id]=nil R.trans=(R.trans or 0)+1
    else R.contViol=R.contViol+1 R.contEx=(R.contEx or '')..e.id..':'..e.text..' | ' end
   end
   if cl.subj and R.state[cl.subj.id]=='dead' and not INVOL[e.kind] then R.contViol=R.contViol+1 end
   local conn=trans~='' and '' or connective(R,e,prevE,{fail=cl.fail,p=cl.p,s=cl.full and cl.text},ctx.depth or 1,cl.subj,prevSubj)
   if trans~='' then R.lastCausal=false end
   local txt local motUsed=false
   if cl.full then txt=cl.text
   else
    local mot=(conn=='' and trans=='' and ctx.motive~=false and not cl.pron) and motive(R,e,cl.subj,ctx.act or 0) or nil
    if mot then motUsed=true end
    local p=cl.p
    -- слияние: следующий поступок того же лица в той же карточке — «… и …»
    local j=i+1
    while ctx.merge and j<=#evs and j<=i+1 do
     local e2=evs[j]
     if e2.who and cl.subj and e2.who==cl.subj.id and T[e2.kind] and not p:find(',',1,true) and #p<110 then
      local save=R.last R.last=nil
      local X2=clause(R,e2,{noPron=true,act=ctx.act})
      R.last=save
      if X2 and not X2.full and X2.subj==cl.subj and not X2.fail and not X2.p:find(',',1,true) then
       p=p..' и '..X2.p prevE=e2 i=j R.rendered[e2.id]=true R.trace[#R.trace+1]={e=e2,merged=true}
      end
     end
     j=j+1
    end
    if mot then txt=mot..cl.subjTxt..' '..p..'.'
    elseif trans~='' then txt=trans..(cl.pron and cl.subj.name or cl.subjTxt)..' '..p..'.'
    else txt=cl.subjTxt..' '..p..'.' end
    R.lastPron=cl.pron
   end
   if cl.full then R.lastPron=false end
   if conn~='' then
    -- после связки — строчная, если не имя/роль с заглавной (имена всегда с заглавной)
    local first=txt:match('^(%S+)')
    local isName=false for _,a in ipairs(R.W.agents) do if first and first:find('^'..a.name:sub(1,4)) then isName=true end end
    if not isName and not first:find('^Чаш') and not first:find('^Свит') and not first:find('^Меч') then txt=low(txt) end
    txt=conn..txt
   end
   sents[#sents+1]=cap(txt)
   R.last=cl.subj and cl.subj.id or nil
   -- след для метрик: что сказано, с мотивом ли, со связкой ли
   R.trace[#R.trace+1]={e=e,motive=motUsed,conn=conn,trans=trans~='',causal=R.lastCausal and true or false}
   R.rendered[e.id]=true
   -- состояние лиц глазами читателя
   if e.kind=='arrest' and e.whom then R.state[e.whom]='jailed' R.jailEv[e.whom]=e.id end
   if e.kind=='release' and e.who then R.state[e.who]=nil end
   if e.kind=='death' and e.who then R.state[e.who]='dead' end
   -- места, названные в этом предложении: в следующем то же место — «там»
   R.locSaid={} for id,L in pairs(R.W.locs) do if L.inn and txt:find(L.inn,1,true) then R.locSaid[id]=true end end
   R.prevText=txt
   prevE=e prevSubj=cl.subj
  end
  i=i+1
 end
 return table.concat(sents,' '),prevE,prevSubj
end

--------------------------------------------------------------------------------
-- ЭКСПОЗИЦИЯ: обычная жизнь героя → беда → злодей → связь судеб → обстоятельство. Вход: R, мир.
-- Выход: абзац. Занятие героя — по его дому на карте (тип 'home' пакета Фэнтези).
--------------------------------------------------------------------------------
local HOMEJOB={
 ['Деревня Ольховка']={m='кузнец из деревни Ольховка',f='травница из деревни Ольховка',lm='ковал подковы и серпы для соседей',lf='собирала травы и лечила соседей'},
 ['Мельница у запруды']={m='мельник у запруды',f='мельничиха у запруды',lm='молол зерно для всей округи',lf='молола зерно для всей округи'},
 ['Хутор Горелый']={m='хуторянин с Горелого',f='хуторянка с Горелого',lm='пахал землю и растил ячмень',lf='пахала землю и растила ячмень'},
 ['Рыбацкий посёлок']={m='рыбак из прибрежного посёлка',f='рыбачка из прибрежного посёлка',lm='чинил сети и ходил на лодке в море',lf='чинила сети и ходила на лодке в море'},
 ['Пасека у леса']={m='пасечник с пасеки у леса',f='пасечница с пасеки у леса',lm='держал пчёл и возил мёд на ярмарку',lf='держала пчёл и возила мёд на ярмарку'},
 ['Лесопилка']={m='пильщик с лесопилки',f='хозяйка лесопилки',lm='валил лес и пилил доски',lf='валила лес и пилила доски'},
}
--------------------------------------------------------------------------------
-- Блок 4 (PV: «"Но тихой жизнь оставалась недолго" стоит везде, нужны вариации»): ходовые фразы
-- экспозиции — пулы вариантов, выбор по зерну мира (pick), так что одна книга всегда читается
-- одинаково, а разные книги — по-разному. 10 вариантов: при 10 книгах совпадение пары книг ~10%.
-- CALM(H) — хвост «обычной жизни» после занятия героя (начинается с запятой).
-- TURN — поворот к беде: префикс, за которым идёт придаточное («девочка слегла…»); все варианты
-- грамматичны с любым придаточным (после двоеточия, «когда», «пока» или обстоятельства времени).
-- UNREST(H) — «покоя не было» для героя-мстителя.
-- Вызов: exposition. Проверка повторов между книгами: tools/e4/lint.lua (раздел «одна фраза в разных книгах»).
--------------------------------------------------------------------------------
local function CALM(H)
 local his=G(H,'его','её')
 return {
  ', и дни '..his..' текли тихо и размеренно.',
  ', и другой жизни '..G(H,'он','она')..' себе не '..G(H,'желал','желала')..'.',
  ', и год у '..G(H,'него','неё')..' походил на год.',
  ', и громче петушиного крика в '..his..' жизни ничего не случалось.',
  ', и '..G(H,'считал','считала')..' свою жизнь скучной, зато надёжной.',
  ', и по вечерам '..G(H,'слушал','слушала')..' в трактире чужие истории, не думая, что '..G(H,'сам','сама')..' '..G(H,'попадёт','попадёт')..' в одну из них.',
  ', и жизнь '..his..' шла своим чередом.',
  ', и больших тревог у '..G(H,'него','неё')..' не было.',
  ', и соседи знали '..G(H,'его','её')..' как человека смирного и надёжного.',
  ', и ничего другого от судьбы не '..G(H,'ждал','ждала')..'.',
 }
end
local TURN={
 'Но тихой жизнь оставалась недолго: ',
 'Но однажды всё переменилось: ',
 'Так продолжалось до той осени, когда ',
 'Покой кончился в один день: ',
 'Беда пришла, откуда не ждали: ',
 'Так было, пока ',
 'Всё рухнуло в одночасье: ',
 'Но в ту весну ',
 'Перемены подкрались незаметно: ',
 'А потом ',
}
local function UNREST(H)
 local his=G(H,'его','её')
 return {', но покоя в '..his..' жизни не было.',', но по ночам '..G(H,'ему','ей')..' не спалось.',', но старая обида не отпускала '..G(H,'его','её')..'.',', но прошлое не давало '..G(H,'ему','ей')..' покоя.'}
end

local function exposition(R,opts)
 opts=opts or {}
 local W=R.W local H,V,Rl=W.byRole.hero,W.byRole.villain,W.byRole.ruler
 local hg,vg=U.main(H).kind,U.main(V).kind
 local home=W.locs[H.home] and W.locs[H.home].nom
 local job=HOMEJOB[home] or {m='кузнец из горной деревушки',f='травница из горной деревушки',lm='ковал подковы и серпы для соседей',lf='собирала травы и лечила соседей'}
 local he=G(H,'он','она')
 local S={}
 local calm=CALM(H) calm=calm[pick(W,'calm',#calm)]
 local turn=TURN[pick(W,'turn',#TURN)]
 local unrest=UNREST(H) unrest=unrest[pick(W,'unrest',#unrest)]
 local function say(s) nextSentence(R) S[#S+1]=cap(s) R.prevText=s end
 -- (1) обычная жизнь
 R.intro[H.id]=true R.cur[H.id]=true
 if hg=='place' then
  say(H.name..' — '..G(H,job.m,job.f)..'. '..cap(he)..' '..G(H,job.lm,job.lf)..', '..G(H,'жил','жила')..' вдвоём с младшей сестрой'..calm)
  say(turn..'девочка слегла, и лекари сказали, что спасти её может только эликсир живой воды, а времени у неё немного.')
  R.items[W.byKey.cure.id]=true
 elseif W.heroStake=='overheard' then
  -- Блок 5: разоблачитель — человек двора (писарь канцелярии), а не рыбачка; повод личный.
  local court=W.locs[V.home] and W.locs[V.home].inn or 'в замке'
  say(H.name..' — '..G(H,'писарь','писарица')..' замковой канцелярии. '..cap(he)..' '..G(H,'переписывал','переписывала')..' указы и грамоты '..court..calm)
  say(turn..he..' '..G(H,'услышал','услышала')..' разговор, который не '..'предназначался для чужих ушей.')
 elseif W.heroStake=='graves' then
  say(H.name..' — '..G(H,'сторож','сторожиха')..' старого кладбища. '..cap(he)..' '..G(H,'подметал','подметала')..' дорожки и '..G(H,'поправлял','поправляла')..' покосившиеся надгробия'..calm)
  say(turn..'на '..G(H,'его','её')..' кладбище стали находить разрытые могилы.')
 elseif W.heroStake=='father' then
  say(H.name..' — '..G(H,job.m,job.f)..'. '..cap(he)..' '..G(H,job.lm,job.lf)..unrest)
  -- злодей назван с ролью здесь же; следующая фраза о злодее — короткая (см. ветку father ниже)
  local who=villainRole(W,V)..((vg=='usurp' and Rl) and (' '..ref(R,Rl,'gen')) or '')
  R.intro[V.id]=true
  say('Отца '..U.decl(H.name,H.sex,'g')..' погубил'..G(V,'','а')..' '..who..' '..V.name..', и '..H.name..' '..G(H,'поклялся','поклялась')..' отомстить.')
 elseif W.heroStake=='home' then
  local m=W.monster
  say(H.name..' — '..G(H,job.m,job.f)..'. '..cap(he)..' '..G(H,job.lm,job.lf)..calm)
  R.mSaid=true
  say(turn..''..W.locs[m.lair].inn..' завёлся '..m.title..' '..m.name..' и стал разорять округу.')
  local sw=W.byKey.sword
  -- где меч лежал в начале (e4world пишет W.swordAt): к моменту рендера его уже могли унести
  say('Ранить '..m.gen..' можно было только Мечом Рассвета, а меч '..(W.swordAt or 'был спрятан неведомо где')..'.')
  R.items[sw.id]=true
 else
  say(H.name..' — '..G(H,job.m,job.f)..'. '..cap(he)..' '..G(H,job.lm,job.lf)..calm)
  if vg=='usurp' then say(turn..'до '..G(H,'него','неё')..' дошёл слух о заговоре при дворе.')
  else say(turn..'на старом кладбище стали находить разрытые могилы.') end
 end
 -- (2) злодей
 if vg=='usurp' then
  local ruler=Rl and ref(R,Rl,'gen') or 'правителя'
  R.intro[V.id]=true
  local place=W.locs[V.home] and W.locs[V.home].inn
  if hg=='expose' and W.heroStake=='overheard' then say('Говорил'..G(V,'','а')..' '..villainRole(W,V)..' '..ruler..' '..V.name..': '..G(V,'он','она')..' втайне '..G(V,'метил','метила')..' на трон.')
  elseif hg=='expose' then say('Слух не лгал: '..villainRole(W,V)..' '..ruler..' '..V.name..' втайне '..G(V,'метил','метила')..' на трон.')
  elseif W.heroStake=='father' then say('А теперь '..V.name..' втайне '..G(V,'метил','метила')..' на трон.')
  else say('А '..(place and (place..' ') or '')..villainRole(W,V)..' '..ruler..' '..V.name..' втайне '..G(V,'метил','метила')..' на трон.') end
 else
  R.intro[V.id]=true
  local lair=W.locs[V.home] and W.locs[V.home].inn
  local lead=(hg=='remove') and 'Это был' or 'А'
  if W.heroStake=='father' then say('А теперь '..V.name..' '..G(V,'искал','искала')..' Свиток Пепла и Чашу Рассвета, чтобы поднять мёртвых.')
  elseif hg=='remove' then say('Это '..G(V,'был','была')..' '..villainRole(W,V)..' '..V.name..': '..G(V,'он','она')..' '..G(V,'искал','искала')..' Свиток Пепла и Чашу Рассвета, чтобы поднять мёртвых.')
  else say('А '..(lair and (lair..' ') or '')..villainRole(W,V)..' '..V.name..' '..G(V,'искал','искала')..' Свиток Пепла и Чашу Рассвета, чтобы поднять мёртвых.') end
  R.items[W.byKey.scroll.id]=true R.items[W.byKey.relic.id]=true
 end
 if hg=='expose' and W.heroStake=='overheard' then say(H.name..' '..G(H,'понял','поняла')..', что '..G(V,'заговорщик','заговорщица')..' не оставит свидетеля в живых, и '..G(H,'решил','решила')..' разоблачить '..G(V,'его','её')..' первым, хотя доказательств не было.')
 elseif hg=='expose' then say(H.name..' '..G(H,'решил','решила')..' вывести заговорщика на чистую воду, хотя доказательств у '..G(H,'него','неё')..' не было.') end
 if hg=='remove' and W.heroStake~='father' then say(H.name..' '..G(H,'понял','поняла')..', что затевается, и '..G(H,'решил','решила')..' помешать, хотя в одиночку с '..G(V,'ним','ней')..' не совладать.') end
 -- (3) связь судеб (вопрос замысла link, e4world M.applyLink)
 local L=W.link
 local vn=G(V,'он','она')
 if L=='rival' then
  if vg=='usurp' then say('Беда в том, что '..G(V,'он','она')..' и сам'..G(V,'','а')..' '..G(V,'был','была')..' тайно '..G(V,'болен','больна')..': спасти '..G(V,'его','её')..' могло то же самое средство, а другого на свете нет.')
  else say('Беда в том, что для ритуала нужно было то же самое средство, а другого на свете нет.') end
 elseif L=='trade' then
  local price=(vg=='usurp') and iref(R,W.byKey.crown,'acc') or iref(R,W.byKey.relic,'acc')
  say('Единственное такое средство хранилось у '..ref(R,V,'gen')..', и '..vn..' '..G(V,'соглашался','соглашалась')..' отдать его только за '..price..'.')
  if vg=='usurp' then R.items[W.byKey.crown.id]=true else R.items[W.byKey.relic.id]=true end
 elseif L=='path' then
  if vg=='usurp' then say('Средство хранилось в королевской сокровищнице — рядом с короной, к которой давно '..G(V,'подбирался заговорщик','подбиралась заговорщица')..'.')
  else
   local hname=W.linkText and W.linkText:match('^(%S+)')
   local h for _,a in ipairs(W.agents) do if a.name==hname then h=a end end
   if h then say('Сварить эликсир '..G(h,'взялся','взялась')..' бы '..ref(R,h,'nom')..', но только из воды '..iref(R,W.byKey.relic,'gen')..', а Чашу '..G(V,'искал','искала')..' и '..villainRole(W,V)..'.')
   else say('Сварить средство можно было только из воды Чаши Рассвета, а Чашу '..G(V,'искал','искала')..' и '..villainRole(W,V)..'.') end
   R.items[W.byKey.relic.id]=true
  end
 elseif L=='sword' then
  say('Но меч был нужен и '..ref(R,V,'dat')..': '..(vg=='usurp' and 'без него коронацию не признали бы' or 'им открывают врата мёртвых')..'.')
 elseif L=='woke' then
  say('Чудовище разбудил'..G(V,'','а')..' '..ref(R,V,'nom')..': пока оно жгло деревни, стража была далеко от трона.')
 elseif L=='witness' then
  say('Хуже того, сестра видела '..U.decl(V.name,V.sex,'a')..' за тёмным делом — и, поправившись, могла заговорить.')
 end
 -- (4) обстоятельство (вопрос замысла tie). В сжатой экспозиции синопсиса — только если его лицо
 -- потом действует (opts.need): иначе это ружьё, которое не стреляет (метрика premisePayoff).
 local P=W.premise or {}
 local function needed(a) return not opts.compact or (a and opts.need and opts.need[a.id]) end
 local conf for _,a in ipairs(W.agents) do if a.accomplice==V.id then conf=a end end
 if P.confidant and not needed(conf) then
 elseif P.creditor and W.byRole.keeper and not needed(W.byRole.keeper) then
 elseif W.byRole.exile and opts.compact and not needed(W.byRole.exile) and not P.confidant and not P.creditor and not (P.ties and #P.ties>0) then
 elseif P.confidant then
  local c for _,a in ipairs(W.agents) do if a.accomplice==V.id then c=a end end
  if c then say('Тайну '..ref(R,V,'gen')..' знал'..G(c,'','а')..' лишь '..G(V,'его','её')..' '..G(c,'наперсник','наперсница')..' — '..ref(R,c,'nom')..'.') end
 elseif P.creditor and W.byRole.keeper then
  local k=W.byRole.keeper
  say(cap(ref(R,k,'nom'))..', у '..G(k,'которого','которой')..' был ключ '..(L=='path' and 'от неё' or 'от сокровищницы')..', '..G(k,'был','была')..' по уши в долгах у '..ref(R,V,'gen')..'.')
  R.items[W.byKey.key.id]=true
 elseif W.byRole.exile and (function() for _,r in ipairs(P.roles or {}) do if r=='exile' then return true end end end)() then
  local x=W.byRole.exile
  say('Письмо, выдающее '..ref(R,V,'acc')..', хранил'..G(x,'','а')..' '..ref(R,x,'nom')..', но после опалы '..G(x,'ему','ей')..' никто не верил.')
  R.items[W.byKey.letter.id]=true
 elseif P.ties and #P.ties>0 then
  say('С '..ref(R,V,'ins')..' '..H.name..' '..G(H,'был','была')..' в давней вражде.')
 end
 -- что экспозиция ввела (для premisePayoff): побочные лица и вещи, кроме героя, злодея и правителя
 R.expo={agents={},items={}}
 for id in pairs(R.intro) do local a=W.agents[id] if a and a~=H and a~=V and a.role~='ruler' then R.expo.agents[id]=true end end
 for id in pairs(R.items) do R.expo.items[id]=true end
 R.expoN=#S
 return table.concat(S,' ')
end

--------------------------------------------------------------------------------
-- ЭПИЛОГ: судьба героя и злодея после финала. Вход: R, мир, последнее событие текста. Выход: строка.
-- Не повторяет последнюю карточку: если она — итог цели злодея, о злодее молчим.
--------------------------------------------------------------------------------
local function epilogue(R,lastE)
 local W=R.W local H,V=W.byRole.hero,W.byRole.villain
 local hgS,vgS=U.main(H).status,U.main(V).status
 local hk,vk=U.main(H).kind,U.main(V).kind
 local said=lastE and lastE.kind=='goal' and lastE.who==V.id
 local sisterDead=false for _,e in ipairs(W.events) do if e.kind=='clock' and e.text:find('умерла, не дождавшись',1,true) then sisterDead=true end end
 local heSubj=(R.last==H.id)
 local HN=heSubj and G(H,'он','она') or H.name
 nextSentence(R) R.last=nil
 local hs
 if not H.alive then hs=HN..' так и не '..G(H,'вернулся','вернулась')..' домой.'
 elseif H.jailed then hs=({HN..' '..G(H,'остался','осталась')..' в темнице, и заступиться за '..G(H,'него','неё')..' было некому.',
  HN..' так и '..G(H,'сидел','сидела')..' в темнице, и о '..G(H,'нём','ней')..' скоро забыли.',
  'Дверь темницы за '..(heSubj and G(H,'ним','ней') or U.decl(H.name,H.sex,'i'))..' больше не открылась.'})[pick(W,'epiJ',3)]
 elseif hk=='place' and (W.sisterSaved or hgS=='achieved') then hs='К зиме сестра '..U.decl(H.name,H.sex,'g')..' встала на ноги.'
 elseif hk=='place' and sisterDead then hs=HN..' '..G(H,'вернулся','вернулась')..' в опустевший дом.'
 elseif hk=='slay' and W.monster and W.monster.ruined then hs=HN..' '..G(H,'вернулся','вернулась')..' на пепелище и долго '..G(H,'стоял','стояла')..' среди обгоревших брёвен.'
 elseif hk=='slay' and W.monster and not W.monster.alive then hs=W.monster.slainBy==H.id and ('Песни о том, как '..H.name..' '..G(H,'сразил','сразила')..' чудовище, пели по всей округе ещё долго.') or ('Округа зажила спокойно, хоть '..HN..' и не '..G(H,'успел','успела')..' к развязке.')
 elseif hgS=='achieved' then hs=({HN..' '..G(H,'вернулся','вернулась')..' к прежней жизни — только '..G(H,'сам','сама')..' '..G(H,'стал другим','стала другой')..'.',
  HN..' '..G(H,'вернулся','вернулась')..' домой, но прежн'..G(H,'им','ей')..' уже не '..G(H,'был','была')..'.',
  'Жизнь '..(heSubj and G(H,'его','её') or U.decl(H.name,H.sex,'g'))..' вошла в прежнюю колею, хоть и не сразу.'})[pick(W,'epiA',3)]
 else hs=({HN..' '..G(H,'вернулся','вернулась')..' домой ни с чем.',HN..' '..G(H,'остался','осталась')..' ни с чем.',
  'Ничего '..(heSubj and G(H,'он','она') or H.name)..' так и не '..G(H,'добился','добилась')..'.'})[pick(W,'epiN',3)] end
 local vs
 if not said then
  nextSentence(R)
  if not V.alive then vs=nil
  elseif V.jailed and not R.fateSaid and not (function() for _,f in ipairs(M.fates(W)) do if f.whom==V.id and R.rendered[f.id] then return true end end end)() then vs=ref(R,V,'nom')..' '..G(V,'ждал','ждала')..' суда в темнице.'
  elseif V.jailed then vs=nil
  elseif vgS=='achieved' and vk=='usurp' then R.epiV=true vs='А на троне теперь '..G(V,'сидел','сидела')..' '..V.name..'.'
  elseif vgS=='achieved' and vk=='rite' then R.epiV=true vs='А по ночам над землёй стелился мёртвый туман.'
  else
   -- Итог цели злодея называется всегда (ревью: «почему остался ни с чем, если героя посадили?»):
   -- провал — что именно не вышло; цель не закрыта — открытый финал, но сказанный: он ещё ждёт часа;
   -- если он при этом убрал героя (тот в темнице или мёртв из-за него) — так и сказать.
   R.epiV=true
   local what=(vk=='usurp') and 'трон' or 'ритуал'
   -- «избавился от героя» — только если поступок злодея среди причин гибели/ареста героя (до 6 шагов,
   -- как месть героя в T.goal), а не если героя сгубило чудовище или он попался на своей краже
   local gotHero=false
   if H.jailed or not H.alive then
    local fate for _,x in ipairs(W.events) do if (x.kind=='death' and x.who==H.id) or (x.kind=='arrest' and x.whom==H.id) then fate=x end end
    if fate then local front,seen={fate.id},{}
     for d=1,6 do local nf={}
      for _,id in ipairs(front) do local x=W.events[id]
       if x and x.who==V.id and x.kind~='contra' and x.kind~='goal' then gotHero=true end
       for _,c in ipairs(x and x.cause or {}) do if not seen[c] then seen[c]=true nf[#nf+1]=c end end end
      front=nf end end
   end
   if vgS=='failed' then
    vs=(vk=='usurp') and ({'Трона '..V.name..' так и не '..G(V,'получил','получила')..'.','Корона так и не досталась '..U.decl(V.name,V.sex,'d')..'.'})[pick(W,'epiVf',2)]
     or ({'Ритуала '..V.name..' так и не '..G(V,'провёл','провела')..'.','Мёртвые так и остались в могилах: '..V.name..' '..G(V,'опоздал','опоздала')..'.'})[pick(W,'epiVf',2)]
   elseif vgS=='obsolete' then vs='Замысел '..U.decl(V.name,V.sex,'g')..' потерял смысл.'
   elseif gotHero then vs='Избавившись от '..U.decl(H.name,H.sex,'g')..', '..V.name..' '..(vk=='usurp' and ('по-прежнему '..G(V,'метил','метила')..' на трон') or ('по-прежнему '..G(V,'искал','искала')..' Свиток Пепла и Чашу Рассвета'))..'.'
   else vs=V.name..' '..(vk=='usurp' and ('по-прежнему '..G(V,'метил','метила')..' на трон и '..G(V,'ждал','ждала')..' своего часа') or ('не '..G(V,'отступился','отступилась')..' от ритуала и '..G(V,'ждал','ждала')..' следующей Ночи Пепла'))..'.' end
  end
 end
 return cap(hs)..(vs and (' '..cap(vs)) or '')
end

--------------------------------------------------------------------------------
-- Заголовок карточки — по виду ключевого события (как в v1).
--------------------------------------------------------------------------------
local function title(W,c,E)
 local H,V=W.byRole.hero,W.byRole.villain
 local e=E[c.eventIds[1]] for _,id in ipairs(c.eventIds) do if id==c.key then e=E[id] end end
 local k=c.kind local a=e.who and W.agents[e.who]
 if k=='contra' then return 'Завязка' end
 if k=='poison' then local y=e.whom and W.agents[e.whom] return 'Кубок для '..(y and (y.role=='ruler' and G(y,'короля','королевы') or U.decl(y.name,y.sex,'g')) or 'гостя') end
 if k=='crown' and a then return G(a,'Новый король','Новая королева') end
 if k=='sellout' then return 'Цена верности' end
 if k=='loyal' then return 'Верность' end
 if k=='rite' then return 'Ночь Пепла' end
 if k=='swap' and a and e.whom and ((a==H and e.whom==V.id) or (a==V and e.whom==H.id)) then return 'Сделка с совестью' end
 if k=='goal' then
  if e.text:find('достигнута',1,true) then return a==H and 'Своими руками' or ('Торжество '..U.decl(a.name,a.sex,'g')) end
  return 'Крушение надежд' end
 if k=='clock' then return e.text:find('умерла',1,true) and 'Слишком поздно' or 'Время уходит' end
 if k=='death' then local y=W.agents[e.who] return y and ('Смерть '..(y==H and 'героя' or y==V and 'злодея' or U.decl(y.name,y.sex,'g'))) or 'Смерть' end
 if k=='unmask' then return 'Ложь раскрыта' end
 if k=='plan' and (e.text:find('отомстить',1,true) or e.text:find('простил',1,true)) then return 'Месть' end
 return c.title
end

--------------------------------------------------------------------------------
-- Главная функция. Вход: мир W, книга b (e4compose). Выход: b.prose={cards={{n,act,title,text,linked}},
-- synopsis={[1..3]}, links}. Зовут tools/e4/muse.lua и (позже) экран книги LÖVE.
--------------------------------------------------------------------------------
local LIGHT={ask=true,listen=true,inquire=true,chat=true,arrive=true,depart=true,notice=true,heal=true,stale=true}

--------------------------------------------------------------------------------
-- ПАМЯТЬ О ВЕЩАХ (ревью Codex 15.12, P0): кто держит вещь после события и кто должен её держать,
-- чтобы событие случилось. Вход: событие. Выход: holdAfter(e) → {[вещь]=агент|false}, needs(e) →
-- {вещь, агент}|nil. Зовут M.spine (вставить, как вещь попала в руки) и M.metrics (continuity).
--------------------------------------------------------------------------------
local GETS={take=true,find=true,steal=true,buy=true,press=true,promise=true,rob=true,forge=true} -- forge: подложное письмо появляется в руках подделавшего
local function holdAfter(e)
 local h={}
 if not e.item and not e.give then return h end
 if GETS[e.kind] and e.who then h[e.item]=e.who
 elseif (e.kind=='sell' or e.kind=='give' or e.kind=='gift') and e.whom then h[e.item]=e.whom
 elseif e.kind=='swap' then h[e.item]=e.who if e.give then h[e.give]=e.whom end
 elseif e.kind=='crown' then h[e.item]=e.who
 elseif e.kind=='burn' or e.kind=='drop' then h[e.item]=false end
 return h
end
M.holdAfter=holdAfter
local USES={sell=true,give=true,gift=true,burn=true,drop=true,show=true,crown=true,slay=true}
local function needs(e)
 if e.kind=='swap' and e.give then return e.give,e.who end
 if USES[e.kind] and e.item and e.who then return e.item,e.who end
end
M.needs=needs

--------------------------------------------------------------------------------
-- ХРЕБЕТ СИНОПСИСА (ревью Codex 15.12, P0: «сначала минимальная история, которую можно понять,
-- потом расширять интересным в пределах объёма»). Вход: мир, карточки книги C, судьбы FATE.
-- Выход: список событий хребта (по id) и множество обязательных {id=true}.
-- 1) РАЗВЯЗКИ: судьбы героя и злодея (FATE), итоги их главных целей, коронация, ритуал, победа над
--    чудовищем, смерть правителя — то, чем кончается замысел.
-- 2) ЦЕПОЧКА назад: от каждой развязки идём по одной самой важной причине до завязки (≤ 8 шагов):
--    причина того же лица > причина с героем/злодеем > причина о той же вещи > самая весомая по виду.
--    Рутина и завязка в хребет не идут, через них цепочка проходит насквозь.
-- 3) ВЕЩИ: если событие хребта требует, чтобы лицо держало вещь (отдал, выменял, короновался, сжёг),
--    а читатель не знает, как вещь к нему попала, — добавляем событие, где она попала в руки
--    (вещь, которую лицо держало с самого начала, объясняет экспозиция).
-- 4) ЗНАНИЕ: находку (find) объясняет сведение, по которому искали (ask/listen/scry среди причин).
-- Зовёт M.render (синопсис). Бюджет и добор интересным — там же.
--------------------------------------------------------------------------------
-- Достроить набор событий памятью о вещах и знании (до неподвижной точки: добавленное событие само
-- может требовать вещь). Вход: мир, множество {id=true}, множество обязательных (пополняется).
-- Зовут M.spine и M.render (после добора: добранное событие тоже не должно брать вещь из ниоткуда).
function M.closeSet(W,inSp,must)
 local E=W.events
 local function add(e,m) if e and e.kind~='contra' and not e.routine then inSp[e.id]=true if m then must[e.id]=true end end end
 local changed=true local guard=0
 while changed and guard<6 do changed=false guard=guard+1
  local list={} for id in pairs(inSp) do list[#list+1]=id end table.sort(list)
  for _,id in ipairs(list) do local e=E[id]
   local it,a=needs(e)
   if it and a and W.items[it].owner~=a then
    local got
    for j=id-1,1,-1 do local x=E[j] local h=holdAfter(x) if h[it]~=nil then if h[it]==a then got=x end break end end
    if got and not inSp[got.id] then add(got,true) changed=true end
   end
   if e.kind=='find' or e.kind=='take' then
    for _,c in ipairs(e.cause or {}) do local x=E[c] if x and (x.kind=='ask' or x.kind=='listen' or x.kind=='scry') and x.who==e.who and not inSp[x.id] and not x.routine then inSp[x.id]=true changed=true break end end
   end
  end
 end
 return inSp
end
local SPKW={crown=10,rite=10,slay=10,death=9,poison=8,swap=8,sellout=8,arrest=7,goal=7,decree=6,forge=6,burn=6,show=6,denounce=6,
 steal=5,take=5,buy=5,press=5,promise=4,raid=6,clock=6,fight=5,hire=5,find=4,give=4,sell=4,gift=4,extort=4,unmask=4,plan=3}
function M.spine(W,C,FATE)
 local E=W.events
 local H,V=W.byRole.hero,W.byRole.villain
 local R0=W.byRole.ruler
 local lastT=0 for _,c in ipairs(C) do for _,id in ipairs(c.eventIds) do if E[id].t>lastT then lastT=E[id].t end end end
 local function main(a) return U.main(a) end
 local hg,vg=main(H),main(V)
 local ends={}
 for _,e in ipairs(FATE or {}) do ends[#ends+1]=e end
 for _,e in ipairs(E) do
  if e.t<=lastT+15 and not e.routine then
   if e.kind=='goal' and (e.who==H.id or e.who==V.id) and e.tags[1]=='финал' then
    local g=e.who==H.id and hg or vg
    if g and e.text:find(g.text or '\0',1,true) then ends[#ends+1]=e end
   elseif e.kind=='crown' or e.kind=='rite' or e.kind=='slay' then ends[#ends+1]=e
   elseif e.kind=='death' and R0 and e.who==R0.id then ends[#ends+1]=e
   elseif e.kind=='clock' and e.text:find('умерла, не дождавшись',1,true) then ends[#ends+1]=e end
  end
 end
 -- НЕОБРАТИМОЕ (ревью Codex: «эликсир украли — а почему его больше нет?»): гибель ключевой вещи —
 -- вещи главных целей героя и злодея, Эликсир, Корона, Меч — тоже развязка: событие, которое её
 -- уничтожило (W.itemEv, e4act M.destroy), идёт в хребет со своей цепочкой причин.
 local key={}
 for _,g in ipairs({hg,vg}) do if g then if g.item then key[g.item]=true end for _,x in ipairs(g.items or {}) do key[x]=true end end end
 for _,k in ipairs({'cure','crown','sword'}) do if W.byKey[k] then key[W.byKey[k].id]=true end end
 for _,it in ipairs(W.items) do
  local ev=it.gone and W.itemEv and W.itemEv[it.id]
  if key[it.id] and ev and E[ev] and E[ev].t<=lastT+15 and E[ev].kind~='goal' then ends[#ends+1]=E[ev] end
 end
 local inSp,must={},{}
 local function add(e,m) if e and e.kind~='contra' and not e.routine then inSp[e.id]=true if m then must[e.id]=true end end end
 local function involves(x,a) return a and (x.who==a.id or x.whom==a.id) end
 local function best(e)
  local bc,bs
  for _,c in ipairs(e.cause or {}) do local x=E[c]
   if x and x.kind~='contra' then
    local sc=(SPKW[x.kind] or 1)
    if x.who and x.who==e.who then sc=sc+20 end
    if involves(x,H) or involves(x,V) then sc=sc+10 end
    if x.item and x.item==e.item then sc=sc+5 end
    if x.routine or LIGHT[x.kind] then sc=sc-8 end
    if not bs or sc>bs then bc,bs=x,sc end
   end
  end
  return bc
 end
 for _,e in ipairs(ends) do
  add(e,true)
  local x,k=e,0
  while k<8 do
   local c=best(x) if not c then break end
   if not c.routine and not LIGHT[c.kind] then add(c,false) end
   x=c k=k+1
  end
 end
 M.closeSet(W,inSp,must)
 local out={} for id in pairs(inSp) do out[#out+1]=id end table.sort(out)
 return out,must
end
function M.render(W,b,opt)
 opt=opt or {}
 local E=W.events
 local C=b.cards
 -- сколько событий текста касаются каждого лица (≤1 — эпизодическое: только роль)
 local count={}
 local function countEv(e)
  local here={}
  for _,x in ipairs({e.who,e.whom}) do if x then here[x]=true end end
  for _,a in ipairs(W.agents) do if e.text:find(a.name,1,true) then here[a.id]=true end end
  for x in pairs(here) do count[x]=(count[x] or 0)+1 end
 end
 -- события карточки, которые идут в текст: без рутины; лёгкие — только если нет весомее (ложь — весомо)
 local function evsOf(c)
  local evs={}
  for _,id in ipairs(c.eventIds) do local e=E[id] if not e.routine and e.kind~='contra' then evs[#evs+1]=e end end
  local heavy=false for _,e in ipairs(evs) do if not LIGHT[e.kind] then heavy=true end end
  if heavy then local k={} for _,e in ipairs(evs) do if not LIGHT[e.kind] or (e.note and e.note:find('^ложь')) then k[#k+1]=e end end evs=k end
  while #evs>3 do local drop=1 for i,e in ipairs(evs) do if e.id~=c.key then drop=i break end end table.remove(evs,drop) end
  return evs
 end
 local cardEvs={} for _,c in ipairs(C) do cardEvs[c.n]=evsOf(c) for _,e in ipairs(cardEvs[c.n]) do countEv(e) end end
 local H,V=W.byRole.hero,W.byRole.villain
 -- «своими руками»: герой сам добыл вещь цели (взял, нашёл, купил, выменял, отнял) или сам довёл дело
 local heroDid=false
 for _,e in ipairs(E) do if e.who==H.id and e.kind~='goal' and e.kind~='clock' and e.kind~='plan' and (e.item and W.items[e.item].key=='cure' or e.whom==V.id) then heroDid=true end end
 local function ownOf(c) return heroDid end

 -- ЗАКРЫТИЕ ЛИНИЙ: судьба героя и злодея (смерть; темница в конце) обязана попасть в текст, если
 -- она случилась в мире. Открытый финал честен, только когда судьба неизвестна самому миру
 -- (жив, на свободе, цель не закрыта), а не потеряна монтажом (ревью Codex/PV).
 local FATE=M.fates(W)

 -- 1) КАРТОЧКИ: один читатель на весь список (знакомство переносится), абзац = карточка
 local R=reader(W,count)
 local out={}
 local prevE,prevSubj
 for _,c in ipairs(C) do
  newPara(R)
  local txt
  if c.kind=='contra' then txt=exposition(R)
  else
   -- связка с прошлой карточкой — только внутри акта
   local pe=(out[#out] and out[#out].act==c.act) and prevE or nil
   local t,le,ls=paragraph(R,cardEvs[c.n],{act=c.act,depth=1,own=ownOf(c),merge=true,prevE=pe,prevSubj=pe and prevSubj})
   txt=t if le then prevE,prevSubj=le,ls end
  end
  if txt=='' then txt=clean(E[c.key].text) end
  if c==C[#C] then
   -- недостающие судьбы — в последнюю карточку, до эпилога
   local miss={} for _,e in ipairs(FATE) do if not R.rendered[e.id] then miss[#miss+1]=e end end
   if #miss>0 then R.fateSaid=true local t2,le,ls=paragraph(R,miss,{act=c.act,depth=3,merge=false,prevE=prevE,prevSubj=prevSubj})
    if t2~='' then txt=txt..' '..t2 R.closed=(R.closed or 0)+#miss end if le then prevE,prevSubj=le,ls end end
   nextSentence(R) txt=txt..' '..epilogue(R,prevE)
  end
  out[#out+1]={n=c.n,act=c.act,title=title(W,c,E),text=txt,linked=txt,w=c.weight,kind=c.kind}
 end
 local cardLinks=R.links

 -- 2) СИНОПСИС: абзац на акт. Объём — мягко 30/40/30 по предложениям (ревью Codex): экспозиция
 -- входит в долю акта 1, эпилог — в долю акта 3. Если для понимания нужно больше (судьба злодея,
 -- переход), доля нарушается: причинность важнее пропорции.
 -- Выбор карточек: вес (поиски и тайники −4) + 2 за каждую позднюю карточку, которой эта — причина
 -- (хребет), +3/+2 за героя/злодея. Последняя карточка книги в акт 3 идёт всегда (развязка).
 local down={} for _,c in ipairs(C) do for _,p in ipairs(c.causeCards or {}) do down[p]=(down[p] or 0)+1 end end
 local SOFTK={drop=true,find=true,ask=true,listen=true,chat=true,stale=true,inquire=true,notice=true}
 local function sw(c) local e=E[c.key] or {}
  local pro=((e.who==H.id or e.whom==H.id) and 3 or 0)+((e.who==V.id or e.whom==V.id) and 2 or 0)
  return (c.weight or 0)-(SOFTK[c.kind] and 4 or 0)+2*(down[c.n] or 0)+pro end
 -- бюджет: экспозиция сжатая (~4 предложения), всего T≈14: акт 1 ≈ 4 (+1–2 поворота), акт 2 ≈ 5–6, акт 3 ≈ 4 с эпилогом
 local T=14
 local LIM={2,math.floor(.4*T+.5),math.floor(.3*T+.5)-1}
 -- P0 (ревью Codex 15.12): сначала ХРЕБЕТ (M.spine) — обязательная причинная цепочка замысла с
 -- вещами и знанием; потом, если остался объём, добор интересным по весу карточек (sw), не больше
 -- LIM на акт. Хребет в бюджет не режется: длиннее книга — лучше, чем непонятная (PV: пропорции мягкие).
 -- Акт события — акт его карточки; события вне карточек — акт последней карточки не позже по времени.
 local SP,MUST=M.spine(W,C,FATE)
 local actOf={} for _,c in ipairs(C) do for _,id in ipairs(c.eventIds) do actOf[id]=c.act end end
 local function evAct(id)
  if actOf[id] then return actOf[id] end
  local t=E[id].t local a=1
  for _,c in ipairs(C) do if c.kind~='contra' and E[c.key].t<=t then a=c.act end end
  return a
 end
 local chosen={} local nAct={0,0,0}
 local fateIds={} for _,e in ipairs(FATE) do fateIds[e.id]=true end
 for _,id in ipairs(SP) do chosen[id]=true local a=evAct(id) if not fateIds[id] then nAct[a]=nAct[a]+1 end end
 -- бюджет на хребет: если он длиннее T−4 (экспозиция ~4), убираем необязательные звенья с наименьшим
 -- весом (MUST — развязки, вещи и знание — не трогаем)
 local spN=0 for _ in pairs(chosen) do spN=spN+1 end
 while spN>T-4 do
  local worst,ws
  for id in pairs(chosen) do if not MUST[id] then local w=(SPKW[E[id].kind] or 1)+((E[id].who==H.id or E[id].whom==H.id) and 3 or 0)
   if not ws or w<ws or (w==ws and id<worst) then worst,ws=id,w end end end
  if not worst then break end
  chosen[worst]=nil spN=spN-1 nAct[evAct(worst)]=nAct[evAct(worst)]-1
 end
 for act=1,3 do
  local pool={} for _,c in ipairs(C) do if c.act==act and c.kind~='contra' and not chosen[c.key] then pool[#pool+1]=c end end
  table.sort(pool,function(x,y) if sw(x)~=sw(y) then return sw(x)>sw(y) end return x.n<y.n end)
  local kinds={} for id in pairs(chosen) do if evAct(id)==act then kinds[E[id].kind]=true end end
  -- добор только связанным с историей: с героем/злодеем или прямая причина/следствие уже взятого
  -- (иначе в синопсис лезут чужие линии: «воровка срезала кошель у купчихи»)
  local function tied(c) local e=E[c.key]
   if e.who==H.id or e.whom==H.id or e.who==V.id or e.whom==V.id then return true end
   for _,x in ipairs(e.cause or {}) do if chosen[x] then return true end end
   for id in pairs(chosen) do for _,x in ipairs(E[id].cause or {}) do if x==e.id then return true end end end
   return false end
  for _,c in ipairs(pool) do
   if nAct[act]<LIM[act] and spN<T-4 and not kinds[c.kind] and tied(c) then chosen[c.key]=true kinds[c.kind]=true nAct[act]=nAct[act]+1 spN=spN+1 end
  end
 end
 -- добранные события тоже должны быть понятны: как вещь попала в руки, откуда сведения
 M.closeSet(W,chosen,MUST)
 -- повтор (тот же вид, те же лица, та же вещь: «вынудила отдать меч» дважды) — оставляем первый,
 -- если второй не обязателен (метрика redundancy)
 do local seenK={} local list={} for id in pairs(chosen) do list[#list+1]=id end table.sort(list)
  for _,id in ipairs(list) do local e=E[id] local k=e.kind..':'..tostring(e.who)..':'..tostring(e.whom)..':'..tostring(e.item)
   if seenK[k] and not MUST[id] and e.kind~='clock' then chosen[id]=nil else seenK[k]=true end end end
 local picks={{},{},{}}
 local ids={} for id in pairs(chosen) do ids[#ids+1]=id end table.sort(ids)
 for _,id in ipairs(ids) do local a=evAct(id) picks[a][#picks[a]+1]={key=id,n=id} end
 -- P1 (ревью Codex 15.12, «объём по словам»): акт 1 с экспозицией занимал ~52% слов. Оценка: слова
 -- экспозиции (черновой прогон на отдельном читателе) + ~13 слов на событие + ~15 на эпилог. Пока доля
 -- акта 1 больше 38% и в нём есть события — последнее событие акта 1 уходит в акт 2; пока акт 3
 -- длиннее акта 2 и в нём больше 2 событий — первое событие акта 3 уходит в акт 2. Порядок событий
 -- не меняется — сдвигается только граница актов.
 do
  local scratch=reader(W,{})
  local ew=0 for _ in exposition(scratch,{compact=true,need={}}):gmatch('%S+') do ew=ew+1 end
  local function words() return ew+13*#picks[1],13*#picks[2],13*#picks[3]+15 end
  for _=1,20 do
   local w1,w2,w3=words() local tot=w1+w2+w3
   if w1/tot>.38 and #picks[1]>0 then table.insert(picks[2],1,table.remove(picks[1]))
   elseif w3>w2+13 and #picks[3]>2 then table.insert(picks[2],table.remove(picks[3],1))
   else break end
  end
 end
 -- P1 (ревью Codex): бюджет по актам. Акты карточек (повороты Composer) иногда оставляют второму
 -- акту одно предложение. Мягкая правка: у акта 2 не меньше 2 событий — берём первое событие акта 3
 -- (если там останется ≥2) или последнее событие акта 1 (если там останется ≥1). Порядок не меняется.
 while #picks[2]<2 do
  if #picks[3]>2 or (#picks[2]==0 and #picks[3]>1) then table.insert(picks[2],table.remove(picks[3],1))
  elseif #picks[1]>1 or (#picks[2]==0 and #picks[1]>0) then table.insert(picks[2],1,table.remove(picks[1]))
  else break end
 end
 if opt.legacy then
  -- контроль (только для сравнения метрик на тех же мирах): отбор v3 — лучшие карточки по весу sw
  picks={}
  for act=1,3 do
   local pool={} for _,c in ipairs(C) do if c.act==act and c.kind~='contra' then pool[#pool+1]=c end end
   table.sort(pool,function(x,y) if sw(x)~=sw(y) then return sw(x)>sw(y) end return x.n<y.n end)
   local p={} if act==3 and C[#C].act==3 then p[1]=C[#C] end
   local kinds={} if p[1] then kinds[p[1].kind]=true end
   for _,c in ipairs(pool) do if #p<LIM[act] and c~=p[1] and not kinds[c.kind] then p[#p+1]=c kinds[c.kind]=true end end
   table.sort(p,function(x,y) return x.n<y.n end) picks[act]=p
  end
 end
 b.spine={n=#SP,must=0} for _ in pairs(MUST) do b.spine.must=b.spine.must+1 end
 -- в синопсисе знакомство заново (его читают отдельно), эпизодичность — по самому синопсису
 local scount,need={}, {}
 local function countS(e)
  local here={} for _,x in ipairs({e.who,e.whom}) do if x then here[x]=true end end
  for _,a in ipairs(W.agents) do if e.text:find(a.name,1,true) then here[a.id]=true end end
  for x in pairs(here) do scount[x]=(scount[x] or 0)+1 need[x]=true end end
 for act=1,3 do for _,c in ipairs(picks[act]) do local e=E[c.key] if e then countS(e) end end end
 for _,e in ipairs(FATE) do countS(e) end
 local SR=reader(W,scount)
 local syn={}
 local pe,ps
 for act=1,3 do
  newPara(SR)
  local parts={}
  if act==1 then parts[1]=exposition(SR,{compact=true,need=need}) end
  local evs={} for _,c in ipairs(picks[act]) do evs[#evs+1]=E[c.key] end
  local own=false for _,c in ipairs(picks[act]) do if ownOf(c) then own=true end end
  local t,le,ls=paragraph(SR,evs,{act=act,depth=2,own=own,merge=false,prevE=pe,prevSubj=ps})
  if t~='' then parts[#parts+1]=t end
  if le then pe,ps=le,ls end
  if act==3 then
   local miss={} for _,e in ipairs(FATE) do if not SR.rendered[e.id] then miss[#miss+1]=e end end
   if #miss>0 then SR.fateSaid=true local t2,le2,ls2=paragraph(SR,miss,{act=3,depth=3,merge=false,prevE=pe,prevSubj=ps})
    if t2~='' then parts[#parts+1]=t2 SR.closed=(SR.closed or 0)+#miss end if le2 then pe,ps=le2,ls2 end end
   nextSentence(SR) parts[#parts+1]=epilogue(SR,pe)
  end
  -- пустой акт (мир, где за прогон почти ничего не случилось — у книги 0–1 карточки): честная фраза
  -- о затишье, а не пустой абзац (tools/e4/render_all.lua ловит пустые акты)
  if #parts==0 then nextSentence(SR) parts[1]='Время шло, но ни '..H.name..', ни '..V.name..' так и не '..'решились на первый шаг.' end
  syn[act]=table.concat(parts,' ')
 end
 b.prose={cards=out,synopsis=syn,links={cards=cardLinks,synopsis=SR.links},
  metrics={cards=M.metrics(W,R,FATE),synopsis=M.metrics(W,SR,FATE)}}
 return b.prose
end

-- Обязательные судьбы героя и злодея: смерть (если погиб) или последний арест (если в темнице в
-- конце). Вход: мир. Выход: события по порядку. Зовут M.render (закрытие линий) и M.metrics (closure).
function M.fates(W)
 local need={}
 for _,a in ipairs({W.byRole.hero,W.byRole.villain}) do
  local last
  for _,e in ipairs(W.events) do
   if (not a.alive) and e.kind=='death' and e.who==a.id then last=e end
   if a.alive and a.jailed and e.kind=='arrest' and e.whom==a.id then last=e end
  end
  if last then need[#need+1]=last end
 end
 table.sort(need,function(x,y) return x.id<y.id end)
 return need
end

--------------------------------------------------------------------------------
-- МЕТРИКИ ЛИТЕРАТУРНОЙ ЛОГИКИ (ревью Codex, PV 2026-12-15). Считаются по следу планировщика R.trace
-- (что сказано и как), а не по тексту. Вход: мир, читатель R после текста, судьбы FATE. Выход: таблица 0..1
-- (redundancy — число повторов).
--   continuity     — 1 − доля поступков лица, которое читатель считает в темнице/мёртвым, без перехода;
--   closure        — доля обязательных судеб героя и злодея (смерть, темница в конце), попавших в текст;
--   motivation     — доля поступков с понятным мотивом: герой/злодей (цель дана в экспозиции), мотив
--                    назван, мотив лица назван раньше, или поступок — прямой ответ на прошлое событие;
--   causalCoverage — доля событий, у которых причина (до 3 шагов назад) уже рассказана или это завязка;
--   premisePayoff  — доля лиц и вещей экспозиции (кроме героя/злодея/правителя), которые потом действуют;
--   redundancy     — сколько раз одно и то же (вид, кто, кого, что) рассказано повторно.
--------------------------------------------------------------------------------
function M.metrics(W,R,FATE)
 local H,V=W.byRole.hero,W.byRole.villain
 local tr=R.trace
 local acts=0 for _,t in ipairs(tr) do if t.e.who and not INVOL[t.e.kind] then acts=acts+1 end end
 local m={}
 -- continuity (калибровка по ревью Codex): кроме «действует из темницы/мёртвым» (R.contViol) —
 -- ВЕЩИ: лицо отдаёт/сжигает/надевает вещь, о которой читатель не знает, что она у него.
 -- Читатель знает начального владельца вещи, если вещь названа в экспозиции (R.expo.items), дальше
 -- держатель меняется только рассказанными событиями (holdAfter).
 local held={}
 for _,it in ipairs(W.items) do if R.expo and R.expo.items[it.id] then held[it.id]=it.owner end end
 local itemViol=0
 for _,t in ipairs(tr) do local e=t.e
  local it,a=needs(e)
  if it and a and held[it]~=a and W.items[it].owner~=a then itemViol=itemViol+1 m.itemEx=m.itemEx or {} m.itemEx[#m.itemEx+1]=e.id..' '..e.kind..': '..e.text end
  for k,v in pairs(holdAfter(e)) do held[k]=v end
 end
 m.continuity=acts>0 and math.max(0,1-(R.contViol+itemViol)/acts) or 1
 m.itemGaps=itemViol
 -- closure: судьбы героя и злодея (FATE) + итог главной цели злодея (герой подытожен эпилогом всегда;
 -- итог злодея эпилог называет только при победе трона/ритуала, R.epiV).
 local fn,fc=0,0 for _,e in ipairs(FATE or {}) do fn=fn+1 if R.rendered[e.id] then fc=fc+1 end end
 local vg=U.main(V)
 if vg and (vg.status=='achieved' or vg.status=='failed') then fn=fn+1
  local ok=R.epiV or false
  for _,t in ipairs(tr) do if t.e.kind=='goal' and t.e.who==V.id then ok=true end
   if vg.status=='achieved' and (t.e.kind=='crown' or t.e.kind=='rite') and t.e.who==V.id then ok=true end
   if vg.status=='failed' and t.e.kind=='clock' and (t.e.text:find('закрыт',1,true) or t.e.text:find('не состоялся',1,true)) then ok=true end end
  if (not V.alive) or V.jailed then ok=true end -- судьба важнее несбывшейся цели
  if ok then fc=fc+1 end
 end
 m.closure=fn>0 and fc/fn or 1
 local deeds,known=0,0
 local told={}
 local function contra(id) local x=W.events[id] return x and x.kind=='contra' end
 for _,t in ipairs(tr) do local e=t.e
  if DEED[e.kind] and e.who then deeds=deeds+1
   local a=W.agents[e.who]
   -- герой и злодей больше не мотивированы «по должности» (ревью Codex): только если поступок прямо
   -- про их главную цель (вещь цели или её лицо), иначе нужен названный мотив, причина или ответ
   local g=(a==H or a==V) and U.main(a)
   local onGoal=g and ((g.item and (e.item==g.item or e.give==g.item)) or (g.target and e.whom==g.target) or (g.items and e.item and (function() for _,x in ipairs(g.items) do if x==e.item then return true end end end)()))
   if onGoal or t.motive or told[a.id] or t.causal or t.trans then known=known+1 end
   if t.motive then told[a.id]=true end
  end
 end
 m.motivation=deeds>0 and known/deeds or 1
 local seen,cov,n={},0,0
 for _,t in ipairs(tr) do local e=t.e n=n+1
  -- строже (ревью Codex: «хватало одной рассказанной причины»): КАЖДАЯ весомая прямая причина
  -- (не рутина, не разговор, не завязка) должна быть рассказана сама или через свою причину (2 шага)
  local function told2(c,d) if seen[c] or contra(c) then return true end
   local x=W.events[c] if not x or d>=2 then return false end
   if x.routine or LIGHT[x.kind] then for _,cc in ipairs(x.cause or {}) do if told2(cc,d+1) then return true end end return true end
   for _,cc in ipairs(x.cause or {}) do if seen[cc] then return true end end
   return false end
  local need,got=0,0
  for _,c in ipairs(e.cause or {}) do local x=W.events[c]
   if x and not x.routine and not LIGHT[x.kind] and x.kind~='contra' then need=need+1 if told2(c,0) then got=got+1 end end end
  local ok=(need==0 and (#(e.cause or {})>0 or n==1)) or (need>0 and got==need)
  if (e.cause==nil or #e.cause==0) and (e.kind=='clock' or e.kind=='goal') then ok=true end
  if ok then cov=cov+1 end
  seen[e.id]=true
 end
 m.causalCoverage=n>0 and cov/n or 1
 local pn,pc=0,0
 if R.expo then
  for id in pairs(R.expo.agents) do pn=pn+1 for _,t in ipairs(tr) do if t.e.who==id or t.e.whom==id then pc=pc+1 break end end end
  for id in pairs(R.expo.items) do pn=pn+1 for _,t in ipairs(tr) do if t.e.item==id then pc=pc+1 break end end end
 end
 m.premisePayoff=pn>0 and pc/pn or 1
 local keys,red={},0
 for _,t in ipairs(tr) do local e=t.e local k=e.kind..':'..tostring(e.who)..':'..tostring(e.whom)..':'..tostring(e.item)
  if keys[k] and e.kind~='clock' then red=red+1 end keys[k]=true end
 m.redundancy=red
 m.transitions=R.trans or 0
 m.sentences=#tr
 return m
end

--------------------------------------------------------------------------------
-- ЛИНТЕР. Проверяет готовый текст на четыре беды из отзыва PV. Вход: текст, opts {names={имена},
-- links={…} (из render; без них связки не проверить), intro={имя=true} (введены заранее)}.
-- Выход: {sent, tauto, adjWord, adjName, unknown, connNoCause, connChecked, ex={…}}.
--   tauto      — в одном предложении дважды слово с той же основой (5 букв; «эликсир … эликсир»);
--   adjWord    — значимое слово (основа 5 букв, не имя, не служебное) в двух соседних предложениях;
--   adjName    — одно и то же имя в соседних предложениях (мягкая беда: местоимение читалось бы лучше);
--   unknown    — имя при первом появлении без роли рядом (читатель не знает, кто это);
--   connNoCause— причинная связка («Поэтому», «Тогда»…), не подтверждённая причиной события.
--------------------------------------------------------------------------------
local STOP={}
for w in ('который которая которые только теперь чтобы когда после этого этому перед через всего очень больше также будто хотя своего своей своих свою своим тогда поэтому однако между время самого самой самим никто ничего никого всегда снова уже было были была будет '..
 'него неё нему ними нами вдвоём потом лишь даже кроме'):gmatch('%S+') do STOP[w]=true end
-- Основа слова: первые 5 букв (UTF-8), если в слове ≥5 букв. Вход: слово (строчное). Выход: основа|nil.
local function stem(w)
 local n,out=0,{}
 for ch in w:gmatch('[\xD0\xD1][\x80-\xBF]') do n=n+1 if n<=5 then out[#out+1]=ch end end
 if n<5 then return nil end
 return table.concat(out)
end
local function lowerAll(s) return (s:gsub('[\xD0][\x90-\xAF]',function(c) return DOWN[c] or c end):gsub('Ё','ё')) end
-- Разбить на предложения: точка/!/? + пробел + заглавная (кавычки «…» не режем).
local function sentences(t)
 local out,cur={}, ''
 local depth=0
 local i=1
 while i<=#t do
  local ch=t:sub(i,i)
  local u=t:sub(i,i+1)
  if u=='«' then depth=depth+1 elseif u=='»' then depth=math.max(0,depth-1) end
  cur=cur..ch
  if (ch=='.' or ch=='!' or ch=='?') and depth==0 and (t:sub(i+1,i+1)==' ' or i==#t) then out[#out+1]=cur:gsub('^%s+','') cur='' end
  i=i+1
 end
 if cur:match('%S') then out[#out+1]=cur:gsub('^%s+','') end
 return out
end
M.sentences=sentences
-- Слова-роли, после которых имя считается представленным («королева Агнесса», «казначей Оттон»).
local ROLESTEM={'корол','казна','купец','купца','купцу','купчи','маг','мага','магу','чарод','вор','вора','вору','воров','тракт','насто','рыцар','воите','совет','некро','напер','сестр','героя','герой','жадн','болтл','лжив','верн','трусл','опаль'}
function M.lint(t,o)
 o=o or {}
 local names=o.names or {}
 local S=sentences(t)
 local r={sent=#S,tauto=0,adjWord=0,adjName=0,unknown=0,connNoCause=0,connChecked=0,ex={}}
 local function ex(kind,s) if #r.ex<40 then r.ex[#r.ex+1]=kind..': '..s end end
 -- основа имени: без последней гласной («Кир» ловит Кира/Киру/Кирой), не короче 3 букв
 local nameStem={} for _,n in ipairs(names) do local l=lowerAll(n)
  local cut=l:gsub('\xD0[\xB0\xB5\xB8\xBE]$',''):gsub('\xD1[\x8F\x83\x8E\x8B]$','')
  if #cut<6 then cut=l end
  nameStem[#nameStem+1]={n=n,s=cut} end
 local function isName(w) for _,x in ipairs(nameStem) do if w:sub(1,#x.s)==x.s then return x.n end end return nil end
 local prevW,prevN={}, {}
 local seenName={}
 for k,v in pairs(o.intro or {}) do seenName[k]=v end
 for _,s in ipairs(S) do
  local ws,ns={}, {}
  local words={}
  for w in s:gmatch('[\xD0\xD1A-Za-z][\xD0\xD1\x80-\xBFA-Za-z%-]*') do words[#words+1]=w end
  for wi,w in ipairs(words) do
   local lw=lowerAll(w)
   local nm=isName(lw)
   -- «монастырь Святой Ильзы» — место, а не лицо
   if nm and words[wi-1] and lowerAll(words[wi-1]):find('^свят') then nm=nil end
   if nm and w:sub(1,2)~=lw:sub(1,2) then
    ns[nm]=true
    if not seenName[nm] then
     -- представлен: роль/эпитет прямо перед именем (в пределах 2 слов) или «Имя — …» (определение)
     local ok=false
     for d=1,2 do local pw=words[wi-d] if pw then local pl=lowerAll(pw) for _,rs in ipairs(ROLESTEM) do if pl:sub(1,#rs)==rs then ok=true end end end end
     local after=s:find(w..' —',1,true)
     if after then ok=true end
     if not ok then r.unknown=r.unknown+1 ex('незнакомое имя «'..nm..'»',s) end
     seenName[nm]=true
    end
   elseif not STOP[lw] then
    local st=stem(lw)
    if st then
     if ws[st] then r.tauto=r.tauto+1 ex('тавтология «'..st..'…»',s) end
     ws[st]=true
    end
   end
  end
  for st in pairs(ws) do if prevW[st] then r.adjWord=r.adjWord+1 ex('повтор в соседних «'..st..'…»',s) end end
  for nm in pairs(ns) do if prevN[nm] then r.adjName=r.adjName+1 end end
  prevW,prevN=ws,ns
  -- причинные связки в начале предложения и после запятой-связки
  for _,cw in ipairs(M.CAUSAL_WORDS) do
   if s:sub(1,#cw)==cw then r.connChecked=r.connChecked+1 end
  end
 end
 if o.links then
  local causal=0 for _,l in ipairs(o.links) do if l.causal then causal=causal+1 end end
  r.connNoCause=math.max(0,r.connChecked-causal)
 else r.connNoCause=nil end
 return r
end

return M
