-- E3.1 · Ядро симуляции историй «Чернил» (мир и его участники).
--
-- Зачем: по паспорту (args) и жанровому пакету p (его строит sim/e3worlds.lua) разыграть
-- историю как состязание участников. У каждого своя цель, свои знания (версии фактов)
-- и свой план. На каждом такте ядро решает, кто действует следующим и почему
-- (поле n.why у узла). Число сцен заранее не задано: оно вырастает из неудач, преград,
-- устаревших знаний и гонки с планом противника.
--
-- Главное правило E3.1 (решение Редколлегии после ревью 14.12.2026):
--   НАВЫКИ ПОДАЧИ НЕ ВЛИЯЮТ НА ИСХОД. Этот файл читает только мир пакета, выборы игрока,
--   уклон финала (args[17]) и ключевую случайность. Навыки автора читает лишь
--   sim/e3author.lua, а его сцены пишут факты, которые мир не читает (или повторяют
--   уже истинный факт новой версией). Проверка: lab.lua stats() — доля побед по уровням навыка.
--   Исключение (решение PV 14.12.2026): Сюжет и Персонажи решают, ЧТО автор вписал в
--   паспорт до симуляции — длину плана злодея (sim/e3plan.lua) и попутчиков (sim/e3party.lua).
--   Это устройство мира, а не броски; доля побед от них тоже не зависит (lab.lua depthStats).
--   Креативность, Диалоги и Стиль — только подача (тест skillInvariance).
--
-- Связи:
--   sim/e3.lua         — точка входа, вызывает M.new и M.choose, строит timeline и снимок;
--   sim/e3worlds.lua   — строит пакет p (участники, поступки, шаги плана противника, тексты);
--   sim/e3author.lua   — «автор»: ширина выбора, ружья, диалоги, вода, рояль-оформление, тир;
--   sim/e3result.lua   — обратный проход от финала (красная нить), карточки, оценка;
--   sim/e3text.lua     — синопсис постфактум.
--   Контракт полей v для визуализации: docs/e3-contract.md.
--
-- Время. v.beat — мировые такты. Каждое действие героя занимает один такт. Шаг плана
-- противника k назначен на такт v.due[k]; в актах 1–2 шаг k не раньше начала акта k и не
-- позже его конца («акты задают темп»). Шаг 3 — завершение плана: в акте 3 идёт гонка.
--
-- Случайность. Только ключевая: rnd(v,'имя',...) — хэш от зерна истории и ключа. Другой
-- выбор игрока не сдвигает чужие броски, поэтому ветки честно сравнимы (аудит развилок).

local A=require 'sim.e3author'
local F=require 'sim.e3fates'   -- судьбы: источники тяжёлых потерь (заложник, предательство…)
local P=require 'sim.e3plan'    -- план злодея по Сюжету: подготовки, запасные планы, ответ на след
local Q=require 'sim.e3party'   -- попутчики по Персонажам: желание, спор, уход/предательство/жертва
local W=require 'sim.e3web'     -- ткань мира: побочные линии, подручные, отклики, разговоры (размер мира)
local M={}

-- Константы мира. Предварительные, подбирались по статистике lab.lua stats() (см. docs/e3-contract.md).
local FAIL=.25        -- шанс, что обычная попытка героя сорвётся без видимой причины
local ATTEMPTS=2      -- сколько попыток (включая выход из ошибки) герой тратит на одну цель
local SCENES=4        -- потолок мировых сцен на одну цель: 2 попытки + преграда + обход
-- Потолок карточек рукописи (№33). С 14.12.2026 (решение PV) это предел ВЫВОДА: мир и граф
-- не ограничены, всё случившееся остаётся прожитой сценой, а в рукопись e3result.project
-- отбирает CARDS лучших и самых связных. Автору (e3author.room) потолок по-прежнему
-- подсказывает, когда хватит необязательных сцен.
local CARDS=20
M.CARDS=CARDS

--------------------------------------------------------------------------------
-- Ключевая случайность. Вход: v (нужны v.args[2] — зерно) и части ключа.
-- Выход: число [0,1). Одинаковый ключ в любой ветке даёт одинаковое число.
-- Вызывают: этот файл (мир) и sim/e3author.lua (с префиксом 'a').
--------------------------------------------------------------------------------
function M.rnd(v,...)
 local s=table.concat({...},'|')
 local h=v.args[2]%2147483647
 for i=1,#s do h=(h*31+s:byte(i))%2147483647 end
 -- Три умножения по модулю простого 2^31-1 разносят близкие ключи (h*48271 < 2^53, точно в double).
 for _=1,3 do h=h*48271%2147483647 end
 return h/2147483647
end
local rnd=M.rnd

--------------------------------------------------------------------------------
-- Граф. Узлы и рёбра — данные для визуализации (docs/e3-contract.md).
-- node: создать узел (ещё не прожит). act = номер текущего акта (#v.path+1),
-- appears = сколько сцен уже прожито (для timeline в sim/e3.lua).
--------------------------------------------------------------------------------
local function node(v,kind,who,title,body)
 local i=#v.nodes+1
 local n={id=i,kind=kind,who=who,title=title,body=body or title,act=#v.path+1,
  tick=#v.lived,appears=#v.lived,reads={},writes={}}
 v.nodes[i]=n
 return n
end
M.node=node
-- edge: ребро a→b. kind: need/give/block/bypass/trace. active=false — замысел или
-- невыбранная возможность, в обратный проход не входит. layer='intent' — слой целей и
-- намерений (№49: цели отдельным слоем, без петель «хочу → билет → хочу»).
local function edge(v,a,b,kind,label,active,layer)
 assert(a and b and a~=b)
 local e={from=a,to=b,kind=kind,label=label,active=active,tick=#v.lived,layer=layer}
 v.edges[#v.edges+1]=e
 return e
end
M.edge=edge
-- give: результат «узел from даёт условие to». Если у варианта развилки уже есть потенциальное
-- ребро give к этому условию (offer), оно становится действующим; иначе создаётся новое.
-- Одна связь — одно ребро (ревью Codex 14.12.2026: двойные линии на доске).
local function give(v,from,to)
 for _,e in ipairs(v.edges) do
  if e.from==from and e.to==to and e.kind=='give' then e.active=true return e end
 end
 return edge(v,from,to,'give',v.nodes[to].title,true)
end
M.give=give

--------------------------------------------------------------------------------
-- Факты (№49). v.history — неизменяемые версии; v.world[key] — номер последней версии;
-- v.knowledge[роль][key] — версия, которую знает участник. Наблюдатель держит старую
-- версию, пока сам её не проверит (так рождается «думал / на деле»).
-- put: записать версию от узла n и сообщить её ролям audience.
--------------------------------------------------------------------------------
local function put(v,n,key,value,audience)
 local id=#v.history+1
 -- Такт версии = такт сцены-источника. Сцена за кадром (M.extra) живёт между карточками
 -- (дробный такт); прожитая сцена может дописать факт и после того, как за ней прожиты
 -- другие (шаг злодея → запасной план → заложник шага 2, e3fates.step).
 local live=n.status=='lived' or n.status=='offstage'
 local f={id=id,key=key,value=value,source=n.id,tick=live and n.tick or #v.lived,previous=v.world[key],readers=audience}
 v.history[id]=f
 v.world[key]=id
 n.writes[#n.writes+1]=id
 for _,role in ipairs(audience) do
  v.knowledge[role]=v.knowledge[role] or {}
  v.knowledge[role][key]=id
  -- Источник знания: где роль узнала эту версию (сцена и такт). Нужен тексту и графу.
  v.learned[#v.learned+1]={role=role,fact=id,node=n.id,tick=#v.lived}
 end
 return f
end
M.put=put
-- knows: версия факта, известная роли who (или миру, если who=nil).
local function knows(v,key,who)
 local map=who and (v.knowledge[who] or {}) or v.world
 return v.history[map[key]]
end
M.knows=knows
-- holds/believes: факт истинен в мире / по мнению роли (false и nil — «нет»).
local function holds(v,key) local f=knows(v,key) return f~=nil and f.value~=false end
local function believes(v,key,who) local f=knows(v,key,who) return f~=nil and f.value~=false end
M.holds=holds
-- use: узел n опирается на версию f (ребро из сцены-источника). Причина обязана быть в прошлом.
local function use(v,n,f,kind,why)
 assert(f and f.tick<n.tick,'missing or future cause')
 local e=edge(v,f.source,n.id,kind or 'need',why or v.nodes[f.source].title,true)
 e.fact=f.id
 n.reads[#n.reads+1]=f.id
 return e
end
M.use=use

--------------------------------------------------------------------------------
-- live: сделать узел прожитой сценой (будущей карточкой). key — устойчивый ключ сцены
-- для тира (одинаков во всех ветках). Тир (редкость) считает автор: качество, не исход.
--------------------------------------------------------------------------------
local function live(v,n,id,skill)
 n.tick=#v.lived+1
 if not n.slot then n.appears=n.tick end
 n.status='lived' n.ok=n.ok~=false n.action=id n.skill=skill
 n.tier=n.tier or A.tier(v,skill,id)
 v.lived[n.tick]=n.id
 return n
end
M.live=live

--------------------------------------------------------------------------------
-- extra: мировая сцена глубины замысла (подготовка и запасной план злодея, ответ на след,
-- попутчики). С 14.12.2026 — обычная прожитая сцена: потолка в мире нет, а попадёт ли она
-- в рукопись, решает отбор карточек (e3result.pick). Раньше при нехватке места сцена уходила
-- «за кадр» (status='offstage'); put и e3result это состояние по-прежнему понимают.
--------------------------------------------------------------------------------
function M.extra(v,p,n,key,skill) return live(v,n,key,skill) end

-- Запас мировых сцен до конца истории (верхняя граница). Нужен автору: его необязательные
-- сцены пишутся, только пока прожитое + запас меньше потолка рукописи. См. e3author.room.
function M.reserve(v,p)
 local r=1                                     -- финал
 for k=v.nextStep,3 do r=r+1 end               -- оставшиеся шаги противника
 r=r+F.reserve(p)                              -- до двух сцен судьбы в финале (e3fates.resolve)
 for _,c in ipairs(p.lead.needs) do
  -- +1: сцена смены плана сильного автора (e3author.recovery) не входит в spent.
  if not holds(v,c[1]) then r=r+SCENES+1-v.spent[c[1]] end
 end
 -- Глубина замысла: несделанные подготовки злодея и сцены попутчиков (e3plan, e3party).
 return r+P.reserve(v)+Q.reserve(v)
end

--------------------------------------------------------------------------------
-- Участники. actor создаёт узлы участника, его цели и условий (слой intent).
--------------------------------------------------------------------------------
local function actor(v,p,who,keys)
 local a=node(v,'actor',who,p.name)
 a.archetype=p.type
 local plan={actor=a.id,conditions={}}
 if p.goal then
  local g=node(v,'goal',who,p.goal)
  plan.goal=g.id
  edge(v,a.id,g.id,'need','хочет',false,'intent')
 end
 for _,c in ipairs(keys) do
  local n=node(v,'condition',who,c[2])
  plan.conditions[c[1]]=n.id
  if plan.goal then edge(v,plan.goal,n.id,'need','условие',false,'intent') end
 end
 return plan
end

-- ready: правило r исполнимо по мнению наблюдателя r.observer (герой действует по своим
-- знаниям, даже устаревшим). need — нужные факты, test — ожидаемое значение, unless — запрет.
local function ready(v,r)
 for _,k in ipairs(r.need or {}) do if not believes(v,k,r.observer) then return false end end
 if r.test then
  local f=knows(v,r.test[1],r.observer)
  if not f or f.value~=r.test[2] then return false end
 end
 return not r.unless or not holds(v,r.unless)
end

-- Доступные герою поступки для цели key (не пробованные). Порядок — по ключевой
-- случайности, навыки не участвуют. Вызывают: plan (автономный ход) и offer (развилка).
local function candidates(v,p,key,act,salt)
 local list={}
 for i,r in ipairs(p.actions) do
  if r.target==key and not v.tried[r.id] and ready(v,r) then
   list[#list+1]={r=r,i=i,w=rnd(v,salt or 'plan',act,r.id)}
  end
 end
 table.sort(list,function(a,b) if a.w==b.w then return a.i<b.i end return a.w>b.w end)
 return list
end

--------------------------------------------------------------------------------
-- Развилка (выбор игрока в начале акта). Ширина 2–3 — Креативность (через автора,
-- №24). Сначала разные цели и каналы, потом запасные подходы к тем же целям.
-- Результат: v.options (поля — docs/e3-contract.md), узлы status='offered'.
--------------------------------------------------------------------------------
local function offer(v,p)
 local act=#v.path+1
 local pool={}
 for _,c in ipairs(p.lead.needs) do
  if not holds(v,c[1]) then
   for _,x in ipairs(candidates(v,p,c[1],act,'offer')) do
    -- minChar: поступок «в характере», который открывают только Персонажи (№24,
    -- «Уточнить расписание»). Это доступность варианта игроку, а не исход.
    if not x.r.minChar or A.skill(v,'char')>=x.r.minChar then pool[#pool+1]=x end
   end
  end
 end
 if #pool==0 then
  -- Все подходы уже пробовались: на развилке остаются повторные попытки (не тупик игры).
  for i,r in ipairs(p.actions) do
   if not holds(v,r.target) and ready(v,r) and v.good.conditions[r.target] then
    pool[#pool+1]={r=r,i=i,w=rnd(v,'retry',act,r.id)}
   end
  end
 end
 table.sort(pool,function(a,b) if a.w==b.w then return a.i<b.i end return a.w>b.w end)
 local seen,ordered={},{}
 for pass=1,2 do
  for _,x in ipairs(pool) do
   local key=x.r.target..'/'..x.r.channel
   if not x.used and (pass==2 or not seen[key]) then
    ordered[#ordered+1]=x x.used=true seen[key]=true
   end
  end
 end
 local width=math.min(#ordered,A.width(v,act))
 assert(width>=1,'E3 package has no available action')
 v.options={}
 for i=1,width do
  local r=ordered[i].r
  local n=node(v,'action','герой',r.name,r.text)
  n.slot=i n.skill=r.skill n.action=r.id n.tier=A.tier(v,r.skill,'offer/'..act..'/'..r.id)
  n.target=v.good.conditions[r.target] n.status='offered' n.profile=r.channel
  edge(v,n.id,n.target,'give',v.nodes[n.target].title,false)
  v.options[i]={index=i-1,rule=ordered[i].i,id=r.id,action=r.id,name=r.name,event=n.id,label=r.text,
   skill=r.skill,tier=n.tier,profile=r.channel}
 end
end

--------------------------------------------------------------------------------
-- Противник. step(k) — шаг k его плана. Читает предыдущий шаг, а завершение (k=3) —
-- ещё и все следы героя, которые противник заметил (v.alarm: «спешит, узнав о погоне»).
-- Для среды (шторм, путаница) то же самое: шаги — нарастание обстоятельств.
--------------------------------------------------------------------------------
-- TODO (ревью Codex 14.12.2026): план противника — ровно три обязательных шага. Следующий шаг
-- движка — шаги по времени и ответ на действия героя после шага 3 (см. docs/e3-contract.md, «Отложено»).
local function step(v,p,k)
 local s=p.other.steps[k]
 local n=live(v,node(v,'action',p.other.role,s.name,s.text),'step/'..k..'/'..s.id,'plot')
 n.turn=true n.step=k n.why=k<3 and 'план' or 'развязка плана'
 if v.bad.goal then edge(v,v.bad.goal,n.id,'need','план',false,'intent') end
 if k>1 then use(v,n,knows(v,'plan'..(k-1)),'need',p.other.steps[k-1].name) end
 if k==3 then
  for _,id in ipairs(v.alarm) do use(v,n,v.history[id],'trace','заметил след') end
  P.completion(v,p,n)   -- развязка опирается на подготовки (Сюжет ≥ 40)
 else
  P.stage(v,p,n,k)      -- шаг акта опирается на подготовки этого акта (Сюжет ≥ 40)
 end
 -- Сюжет ≥ 40: герой мог сорвать шаг 1–2 (слабое место уже у него). Тогда факт шага —
 -- false, а дальше запасной план злодея (новая сцена восстанавливает факт) или отставание.
 local audience=s.public and {'lead','other'} or {'other'}
 local foiled=k<3 and P.foil(v,p,n,'plan'..k)
 local f=put(v,n,'plan'..k,not foiled,audience)
 local giver=not foiled and n
 if foiled then
  local b=p.other.backup and p.other.backup[k]
  giver=P.after(v,p,n,'plan'..k,f,b or {'Запасной план',s.text},audience)
 end
 for _,x in ipairs(s.set or {}) do put(v,n,x[1],x[2],x[3]) end
 local c=v.bad.conditions['plan'..k]
 if c and giver then edge(v,giver.id,c,'give',v.nodes[c].title,true) v.nodes[c].source=giver.id end
 v.stepNode[k]=n.id v.nextStep=k+1
 F.step(v,p,n,k)   -- поворот акта 2: заложник или предательство (e3fates)
 A.afterStep(v,p,n,k,f)
 return n
end

-- clock: перед каждым действием героя противник ходит, если его такт уже наступил.
-- В актах 1–2 шаг k допускается только в акте k (раньше — нельзя, позже — его делает actEnd).
-- Возвращает true, если план противника завершён (история кончена).
local function clock(v,p,act)
 P.clock(v,p,act)   -- подготовки злодея, чей срок наступил (Сюжет ≥ 40)
 local k=v.nextStep
 if k<=3 and k<=act and v.due[k] and v.beat>v.due[k] then step(v,p,k) end
 return v.stepNode[3]~=nil
end

-- Потери героя и их тяжесть (ревью Codex: «потерять последние деньги и любимого человека —
-- разные вещи»). Вес 1 — лёгкая (деньги, простуда), 2 — тяжёлая (рана), 3 — невосполнимая
-- (близкий человек). Класс финала смотрит на самую тяжёлую: пиррова победа и трагедия —
-- только при весе ≥ 2. Пакет может задать свои виды в p.costs.
-- Виды судеб (sim/e3fates.lua) — тоже невосполнимые: предательство, катастрофа (план
-- противника сработал), ошибка (пострадал невиновный), жертва (гибель героя), падение (герой
-- стал похож на врага).
local WEIGHT={['деньги']=1,['простуда']=1,['рана']=2,['союзник']=3,['близкий']=3,
 ['предательство']=3,['катастрофа']=3,['ошибка']=3,['жертва']=3,['падение']=3}
local function weight(p,kind) return (p.costs and p.costs[kind]) or WEIGHT[kind] or 1 end
M.weight=weight
local function lose(v,p,n,key,kind)
 local f=put(v,n,'loss/'..key,kind,{'lead'})
 v.cost[#v.cost+1]=f.id
 return f
end
M.lose=lose   -- для sim/e3fates.lua

--------------------------------------------------------------------------------
-- succeed: успех попытки (узел n). Пишет факт цели и след. Если канал совпал с каналом
-- противника — тот замечает след, ставит преграду, герой обходит её (ещё такт; в канале
-- «шум» в половине случаев — потеря p.woundKind). Возвращает true, последнюю сцену, факт цели.
-- Вызывает attempt (обычный успех и поправимый срыв).
--------------------------------------------------------------------------------
local function succeed(v,p,r,n,key)
 local seen=r.channel==p.other.channel
 local trace=put(v,n,'trace/'..key,r.id,seen and {'lead','other'} or {'lead'})
 local done=put(v,n,key,true,{'lead'})
 give(v,n.id,n.target)
 v.nodes[n.target].source=n.id
 if seen then
  v.alarm[#v.alarm+1]=trace.id
  if v.spent[key]<=SCENES-2 then
   -- Противник реагирует на след: преграда отменяет результат (новая версия false).
   local d=p.details[key]
   local b=live(v,node(v,'block',p.other.role,d.block[1],d.block[2]),'block/'..key,'char')
   b.why='реакция на след'
   v.spent[key]=v.spent[key]+1
   use(v,b,trace,'trace','заметил след')
   local barrier=put(v,b,'blocked/'..key,true,{'lead','other'})
   put(v,b,key,false,{'lead'})
   edge(v,b.id,n.target,'block','преграда',true)
   -- Обход преграды: ход героя (такт). Находчивость или везение — решает автор (A.bypass).
   v.spent[key]=v.spent[key]+1
   v.beat=v.beat+1
   local x=live(v,node(v,'bypass','герой',d.bypass[1],d.bypass[2]),'bypass/'..key,'cre')
   x.why='обход преграды' x.conflict=true x.target=n.target
   v.conflicts=v.conflicts+1
   use(v,x,barrier,'bypass','обход')
   use(v,x,done,'need','уже было')
   v.clashes[#v.clashes+1]=barrier.id
   -- Стычка может стоить спутника (судьба ally, e3fates.conflict) — тогда раны нет.
   -- Верный попутчик в стычке акта 3 может закрыть героя собой (e3party.clash).
   if not Q.clash(v,p,x) and not F.conflict(v,p,x,barrier) and p.other.channel=='шум' and p.wound and rnd(v,'wound',key)<.5 then
    x.body=x.body..' '..p.wound
    v.wounded=lose(v,p,x,key,p.woundKind or 'рана').id
   end
   A.bypass(v,p,x)
   done=put(v,x,key,true,{'lead'})
   give(v,x.id,n.target)
   v.nodes[n.target].source=x.id
   n=x
  end
  -- Сюжет ≥ 70: злодей отвечает на след (спешка, засада, смена цели). После преграды и
  -- обхода, чтобы запас карточек (M.reserve) уже учитывал их как прожитые.
  P.react(v,p,trace,key)
 end
 return true,n,done
end
M.succeed=succeed

--------------------------------------------------------------------------------
-- Герой. attempt — одна попытка правила r по цели r.target. Последствия:
--   устаревшее знание (r.test) → ошибка, герой узнаёт правду, выход r.recover (может стоить потерь);
--   случайный срыв (FAIL) → факт failed/цель, следующая попытка читает его («смена плана»);
--   успех → факт цели; если канал совпал с каналом противника — след, противник ставит преграду,
--   герой обходит её (ещё такт; в канале 'шум' — рана, это цена для классификации финала).
-- why — почему герой действует (для визуализации и текста). motive — факт-мотив (необязателен).
-- n — уже созданный узел выбора игрока (или nil — тогда это автономный ход).
--------------------------------------------------------------------------------
local function attempt(v,p,r,act,why,n,motive)
 local key=r.target
 v.spent[key]=v.spent[key]+1
 v.tried[r.id]=true
 if not n then
  n=live(v,node(v,'action','герой',r.name,r.text),'act/'..r.id,r.skill)
  n.target=v.good.conditions[key]
 end
 n.why=why
 v.beat=v.beat+1
 for _,k in ipairs(r.need or {}) do use(v,n,knows(v,k,r.observer),'need') end
 if motive then use(v,n,motive,'trace',motive.key:match('^failed/') and 'после неудачи' or 'реакция на след') end
 -- Устаревшее знание: герой проверяет то, что «знал», и узнаёт, как «на деле».
 if r.test then
  local f=knows(v,r.test[1],r.observer)
  use(v,n,f,'need','думал')
  local current=knows(v,f.key)
  if current~=f then
   use(v,n,current,'trace','на деле')
   n.body=assert(r.surprise) n.mistaken=true n.ok=false
   v.knowledge[r.observer][f.key]=current.id
   v.learned[#v.learned+1]={role=r.observer,fact=current.id,node=n.id,tick=n.tick}
   local fail=put(v,n,'failed/'..key,r.id,{'lead'})
   F.mistake(v,p,n,fail)
   if r.recover and v.spent[key]<ATTEMPTS then
    -- Выход из ошибки: отдельная сцена, тоже попытка. Может стоить потерь (деньги, силы).
    v.spent[key]=v.spent[key]+1
    v.beat=v.beat+1
    local b=live(v,node(v,'bypass','герой',r.recover[1],r.recover[2]),'recover/'..r.id,'char')
    b.why='смена плана' b.conflict=true b.target=n.target
    use(v,b,fail,'bypass','смена плана')
    v.conflicts=v.conflicts+1
    if r.recover[3] then lose(v,p,b,key,r.recover[3]) end
    put(v,b,key,true,{'lead'})
    give(v,b.id,b.target)
    v.nodes[b.target].source=b.id
    return true,b
   end
   return false,n
  end
 end
 -- Случайный срыв. Половина срывов поправима в тот же такт (мир бросает 'recover' по ключу
 -- поступка, навык не участвует): КАК поправить, решает автор (A.recovery) — сильный пишет
 -- причинную смену плана отдельной сценой, слабый — наивное совпадение «по счастливой
 -- случайности» прямо в этой сцене (рояль, −20 к ценности карточки). Исход одинаков.
 -- Непоправимый срыв — честная неудача, следующая попытка опирается на неё.
 -- Засада злодея (Сюжет ≥ 70, e3plan.react): поступок в его канале честно срывается.
 if P.trap(v,p,r,n) then return false,n,put(v,n,'failed/'..key,r.id,{'lead'}) end
 if not r.unlock and rnd(v,'fail',r.id)<FAIL then
  if rnd(v,'recover',r.id)<.5 then
   -- Срыв, который мир исправит в этом же такте: факт мира slip/<цель> (его читает только
   -- подача автора — e3author.recovery; мир и судьбы его не читают). Если рядом попутчик
   -- (Персонажи ≥ 40), выручает он (e3party.help) — тоже только подача.
   local slip=put(v,n,'slip/'..key,r.id,{'lead'})
   n=Q.help(v,p,n) or A.recovery(v,p,r,n,key,slip)
  else
   n.ok=false n.failed=true
   n.body=A.failText(v,r,n)
   return false,n,put(v,n,'failed/'..key,r.id,{'lead'})
  end
 end
 return succeed(v,p,r,n,key)
end

-- Рояль Режиссёра: настоящий тупик (для открытой цели нет ни одного доступного поступка
-- или попытки исчерпаны) — один раз за историю случай даёт нужное. Это свойство мира, не
-- навыка. Оценка честно видит рояль (coin, −20 к ценности карточки в e3result.lua).
local function rescue(v,p,key)
 if v.rescued or not p.rescue then return false end
 v.rescued=true v.beat=v.beat+1
 v.spent[key]=v.spent[key]+1
 local n=live(v,node(v,'coincidence','режиссёр',p.rescue[1],p.rescue[2]),'rescue','cre')
 n.coin=true n.why='тупик' n.target=v.good.conditions[key]
 local why=knows(v,'failed/'..key) or knows(v,'blocked/'..key)
 if why then use(v,n,why,'trace','тупик') end
 put(v,n,'rescue',true,{'lead'})
 put(v,n,key,true,{'lead'})
 give(v,n.id,n.target)
 v.nodes[n.target].source=n.id
 return true
end

--------------------------------------------------------------------------------
-- pursue: герой добивается цели key. first — выбранная игроком попытка (узел n уже прожит)
-- или nil (автономно). Перед каждым действием ходит часы противника. Возвращает:
-- 'done' — цель достигнута, 'stuck' — отступил (цель остаётся открытой), 'over' — план
-- противника завершён, история кончена.
--------------------------------------------------------------------------------
local function pursue(v,p,key,act,first,firstNode)
 local r,n,why=first,firstNode,'выбор игрока'
 -- motive — факт, из-за которого герой взялся за цель (реакция на ход противника, см.
 -- e3author.afterStep); lastFail — последняя неудача: следующая попытка опирается на неё.
 local motive=v.motive[key] and v.history[v.motive[key]]
 local lastFail
 while not holds(v,key) do
  if clock(v,p,act) then return 'over' end
  if not r then
   if v.spent[key]>=ATTEMPTS then
    if act<3 then return 'stuck' end
    if not rescue(v,p,key) then return 'stuck' end
    break
   end
   local list=candidates(v,p,key,act)
   if #list==0 then
    if act<3 or not rescue(v,p,key) then return 'stuck' end
    break
   end
   r=list[1].r
   why=lastFail and 'смена плана' or 'план героя'
  end
  local ok,last,fact=attempt(v,p,r,act,why,n,lastFail or motive)
  motive=nil
  lastFail=not ok and (fact or knows(v,'failed/'..key)) or nil
  if ok then A.afterSuccess(v,p,last,key,act) end
  r,n=nil,nil
 end
 return 'done'
end

--------------------------------------------------------------------------------
-- Финал постфактум (решение PV: тип финала классифицируется после развязки по фактам).
-- goal — все условия героя истинны; threat — план противника завершён; cost — потери героя.
--   победа / пиррова победа (goal, цена) / поражение / трагедия (threat, цена) /
--   открытый финал (герой пришёл ровно в такт завершения плана).
-- Финал читает всё, на чём держится классификация, поэтому красная нить отвечает
-- «почему так закончилось» и для поражения: шаги противника, достигнутое героем,
-- последняя неудача по каждой открытой цели, потери.
--------------------------------------------------------------------------------
local function finale(v,p,open)
 local goal=true
 for _,c in ipairs(p.lead.needs) do if not holds(v,c[1]) then goal=false end end
 local threat=v.stepNode[3]~=nil
 F.resolve(v,p,goal,threat,open)   -- судьбы финала: заложник, опоздание, ошибка, жертва, падение
 -- Цена: сумма весов потерь и самая тяжёлая из них (см. weight). Пиррова победа и
 -- трагедия — только при тяжёлой потере (вес ≥ 2); последние деньги дают просто поражение.
 local cost,heavy,worst=0,0,nil
 for _,id in ipairs(v.cost) do
  local w=weight(p,v.history[id].value)
  cost=cost+w
  -- Самая тяжёлая; из равных — последняя (её судьба даёт текст финала, см. F.coda).
  if w>=heavy then heavy=w worst=id end
 end
 local class
 if open then class='открытый финал'
 elseif goal and not threat then class=heavy>=2 and 'пиррова победа' or 'победа'
 -- Трагедия — только невосполнимая потеря (вес 3: близкий, союзник). Рана при поражении —
 -- просто поражение: герой выжил (решение 14.12.2026, иначе поражений почти не оставалось).
 else class=heavy>=3 and 'трагедия' or 'поражение' end
 local win=class=='победа' or class=='пиррова победа'
 -- Текст финала — по классу и виду самой тяжёлой потери («трагедия/близкий»), иначе по классу.
 local wf=worst and v.history[worst]
 local fate=wf and wf.key:match('^loss/fate/(.+)$')
 local coda=F.coda(p,class,fate)
 local text=coda and (p.endings[class=='трагедия' and 'поражение' or 'победа']..' '..coda) or p.endings[class]
 local n=live(v,node(v,'final',win and 'герой' or p.other.role,'Финал',text),'final','plot')
 n.win=win n.class=class
 for _,c in ipairs(p.lead.needs) do
  if holds(v,c[1]) then use(v,n,knows(v,c[1]),'need',c[2])
  else
   local why=knows(v,'failed/'..c[1]) or knows(v,'blocked/'..c[1])
   if why then use(v,n,why,'block','не успел: '..c[2]) end
  end
 end
 for k=3,1,-1 do
  if v.stepNode[k] then use(v,n,knows(v,'plan'..k),win and 'bypass' or 'need',p.other.steps[k].name) break end
 end
 for _,id in ipairs(v.cost) do use(v,n,v.history[id],'trace','цена') end
 -- Спасённый заложник — тоже часть ответа «чем кончилось» (последняя версия факта stake).
 if v.hostage and not open then use(v,n,knows(v,'hostage'),'trace','заложник') end
 if v.rescued then use(v,n,knows(v,'rescue'),'bypass','случайность') end
 -- Подмога верного попутчика дала лишний такт — тоже часть ответа «чем кончилось».
 for _,id in ipairs(v.helps) do use(v,n,v.history[id],'bypass','подмога') end
 -- Глубина замысла в ответе «чем кончилось»: сорванные героем шаги злодея (почему у героя
 -- было время) и где теперь каждый попутчик (ушёл, остался). Иначе эти сцены — вода.
 P.final(v,p,n)
 Q.final(v,p,n)
 W.final(v,p,n)   -- эпилог: что стало с побочными линиями и подручными
 put(v,n,'outcome',class,{'lead','other'})
 -- Открытый финал не закрывает ни одну цель (ревью Codex): исход повис.
 if open then elseif win then v.nodes[v.good.goal].closedBy=n.id elseif v.bad.goal then v.nodes[v.bad.goal].closedBy=n.id end
 v.final=n.id v.ending=class
 v.outcome={class=class,win=win,goal=goal,threat=threat,cost=cost,heavy=heavy,losses=#v.cost,fate=fate,beat=v.beat,due=v.due[3],alarm=#v.alarm,
  lag=v.lag,haste=v.haste}
end

--------------------------------------------------------------------------------
-- M.new: начало истории. Вход: p (пакет), args (паспорт: 1 жанр, 2 зерно, 3 cre, 4 plot,
-- 5 char, 6 вдохновение, 7 резерв, 8 dia, 9 sty, 10 опыт жанра, 11 заметки, 12 профессия,
-- 13–15 выборы, 16 формат, 17 уклон финала −1..1). Выход: v с первой развилкой.
--------------------------------------------------------------------------------
function M.new(p,args)
 local v={engine='e3.1',args=args,history={},world={},knowledge={lead={},other={}},learned={},
  nodes={},edges={},lived={},path={},picks={},choices={},syn={},options={},
  spent={},tried={},alarm={},cost={},fates={},clashes={},motive={},stepNode={},due={},nextStep=1,beat=0,
  hero=p.lead.name,enemy=p.other.name,heroG=p.lead.g or 'm',enemyG=p.other.g or 'm',title=p.title,intro=p.intro,ending='-',packVersion=p.version,
  format=p.format,visualSeed=(args[2]*97+41)%2147483647,exposure=0,conflicts=0,design={}}
 for _,c in ipairs(p.lead.needs) do v.spent[c[1]]=0 end
 v.good=actor(v,p.lead,'герой',p.lead.needs)
 local keys={}
 for k=1,3 do keys[k]={'plan'..k,p.other.steps[k].name} end
 v.bad=actor(v,p.other,p.other.role,keys)
 -- Глубина замысла по Сюжету и Персонажам: что автор вписал в паспорт до симуляции.
 P.design(v,p)
 Q.design(v,p)
 W.design(v,p)   -- размер мира по навыкам (e3web): исход не меняет
 -- Исходные сведения паспорта — от отдельного корня «мир», а не от противника.
 local root=node(v,'premise','мир','Исходные обстоятельства',p.intro)
 v.premise=root.id
 for _,f in ipairs(p.initial or {}) do put(v,root,f[1],f[2],f[3]) end
 offer(v,p)
 return v
end

--------------------------------------------------------------------------------
-- M.choose: выбор игрока k (1..#options) в начале акта. Прогоняет акт до следующей
-- развилки (или до финала в акте 3). Вызывает sim/e3.lua; после него — e3result.project.
--------------------------------------------------------------------------------
function M.choose(v,p,k)
 assert(v.packVersion==p.version,'E3 pack version mismatch')
 -- Идея, начатая до глубины замысла (нет v.design): продолжается как Сюжет и Персонажи < 40.
 if not v.design then
  v.design={plot=0,steps=3,backups=0,foil=false,react=false,cast=0,companions=0}
  v.preps,v.weak,v.lag,v.haste,v.backups,v.reacts,v.party,v.helps={},{},0,0,0,0,{},{}
 end
 local act=#v.path+1
 local o=assert(v.options[k],'invalid E3 choice')
 local r=p.actions[o.rule]
 assert(r.id==o.action and ready(v,r))
 local start=v.beat
 -- Расписание противника на этот акт. Шаг act в актах 1–2: через 0–2 такта от начала акта.
 -- Завершение (акт 3): через 1–4 такта, раньше на заметенные следы (до 2) и с уклоном финала.
 if act<3 then v.due[act]=start+math.floor(rnd(v,'due',act)*3) P.due(v,act,start)
 else
  -- Уклон финала (args[17]): +1 — к трагедии (противник спешит), −1 — к триумфу.
  -- Не приказ: победа остаётся возможной (решение PV 14.12.2026). Пока его никто не задаёт.
  local bias=tonumber(v.args[17]) or 0
  -- Мрачность жанра p.tone (0..1): с этой вероятностью противник успевает на такт раньше.
  local dark=(rnd(v,'tone')<(p.tone or 0) and 1 or 0)+(rnd(v,'tone',2)<(p.tone or 0)*.5 and 1 or 0)+F.due(v,p)
  v.due[3]=start+math.max(0,2+math.floor(rnd(v,'due',3)*4)-math.min(2,#v.alarm)-math.floor(bias+.5)-dark)
  -- План по Сюжету (e3plan): длинный план зреет дольше (SLACK), сорванные шаги без
  -- запасного плана задерживают развязку (lag), ответы на след торопят её (haste),
  -- выполненные подготовки приближают её (ripe).
  v.due[3]=v.due[3]+P.SLACK[v.design.plot]+v.lag-v.haste-P.ripe(v)
 end
 local a=live(v,v.nodes[o.event],r.id,r.skill)
 a.choice=act a.others={}
 for _,alt in ipairs(v.options) do
  if alt~=o then v.nodes[alt.event].status='alternative' a.others[#a.others+1]=alt.event end
 end
 for _,e in ipairs(v.edges) do if e.from==a.id then e.resolved=a.tick end end
 edge(v,v.good.goal,a.id,'need','намерение',false,'intent')
 -- Попутчики (Персонажи ≥ 40): появляются после выбора акта 1; в акте 3 решается их арка.
 if act==1 then Q.join(v,p,a) elseif act==3 then Q.act3(v,p,a,r.channel) end
 v.line=r.target   -- цель акта: по ней автор пишет сцены конца акта (e3author.actEnd)
 local state=pursue(v,p,r.target,act,r,a)
 if act<3 then
  if state~='over' then P.flush(v,p,act) end   -- подготовки акта — до его основного шага
  if state~='over' and v.nextStep<=act then step(v,p,act) end
  Q.actEnd(v,p,act,a,r.channel)                -- отношение попутчиков к выбору акта
 elseif state~='over' then
  -- Акт 3: герой сам добивается оставшихся целей, пока противник не завершит план.
  for _,c in ipairs(p.lead.needs) do
   if state=='over' then break end
   if not holds(v,c[1]) then state=pursue(v,p,c[1],act) end
  end
 end
 -- Необязательные сцены автора (вода слабого автора и т. п.) — до финала, чтобы финал
 -- оставался последней карточкой.
 -- Ткань мира (e3web): побочные линии, подручные, отклики и разговоры этого акта.
 W.act(v,p,act)
 A.actEnd(v,p,act)
 if act==3 then
  local open=false
  if not v.stepNode[3] then
   -- Все цели закрыты (или герой застрял). Если застрял — план противника доходит до конца.
   local goal=true
   for _,c in ipairs(p.lead.needs) do if not holds(v,c[1]) then goal=false end end
   -- Герой пришёл ровно в такт завершения плана: если противник настороже (заметил
   -- не меньше двух следов), исход повисает — открытый финал; если нет — внезапность решает в пользу героя.
   if not goal then step(v,p,3)
   elseif v.beat==v.due[3] then open=#v.alarm>=2
   elseif v.beat>v.due[3] then step(v,p,3) end
  end
  finale(v,p,open)
 end
 -- exposure — сколько следов заметил противник; conflicts копится в succeed/attempt (обходы).
 v.exposure=#v.alarm
 v.choices[act]=o.index v.args[12+act]=o.index
 v.picks[act]={name=a.title,skill=a.skill,tier=a.tier}
 v.path[act]={event=a.id,action=a.action,ok=a.ok,label=a.body,text=a.body}
 v.options={}
 if act<3 then offer(v,p) end
 return v
end
return M
