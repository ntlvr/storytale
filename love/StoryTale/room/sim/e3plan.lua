-- E3.1 · План злодея по навыку Сюжет (решение PV 14.12.2026, пороги «Го»).
--
-- Зачем: Сюжет решает, какой план у злодея автор вписал в паспорт ДО симуляции.
-- Это не бросок «повезёт или нет»: уровень навыка задаёт устройство плана, а дальше
-- мир играет его честно (ключевая случайность, тот же код для всех уровней).
--   Сюжет < 40   — три шага по расписанию, как в E3.1 до этого модуля (мир не меняется);
--   Сюжет 40–69  — 4–5 шагов: к трём основным добавляются 1–2 «подготовки» (акты 1–2),
--                  и один запасной план на случай, если герой сорвал шаг;
--   Сюжет ≥ 70   — 5–6 шагов (2–3 подготовки), два запасных плана, и злодей отвечает на
--                  следы героя: торопит развязку, ставит засаду или меняет замысел.
--
-- Как герой срывает шаг. У каждого сорвабельного шага (подготовки и основные шаги 1–2;
-- завершение плана — нет) есть «слабое место» — одна из целей героя (v.weak, выбирается
-- ключом при старте). Если к моменту шага герой уже добился этой цели, шаг сорван: ребро
-- block «сорвал» от сцены героя к шагу. Дальше — запасной план (если остался) или
-- отставание: развязка плана наступает на такт позже (v.lag).
--
-- Баланс (главное правило E3.1: доля побед от навыка не зависит). Отставания помогают
-- герою, реакции на следы — злодею. Остаток выравнивает SLACK — «длинный план зреет
-- дольше» (поправка к сроку развязки), подобран по lab.lua plotStats() (python e3.py --skills).
--
-- Связи: вызывается из sim/e3core.lua — P.design (M.new), P.due/P.clock/P.flush (часы
-- противника), P.foil/P.after (шаги 1–2 в core.step), P.completion (шаг 3), P.react (след
-- в core.succeed), P.trap (попытка героя в core.attempt), P.reserve (запас карточек).
-- Тексты — sim/e3arcs.lua через пакет p (p.other.preps/backup/foil/trap/ambush/haste/retarget).
-- Поля для визуализации — docs/e3-contract.md, раздел «Глубина замысла».
--------------------------------------------------------------------------------
local P={}
local function C() return require 'sim.e3core' end      -- ленивая ссылка (e3core грузит этот модуль)
local function rnd(v,...) return C().rnd(v,'plan',...) end -- свои ключи: чужие броски не сдвигаются
local floor,min=math.floor,math.min

-- Порог навыка → ступень 0/1/2 (<40, 40–69, ≥70). Общая для Сюжета и Персонажей (e3party).
function P.tier(x) x=tonumber(x) or 0 return x>=70 and 2 or x>=40 and 1 or 0 end

-- В каком акте идёт каждая подготовка (по их числу 1..3): одна — в акте 2 (середина
-- нагнетает), две — по одной в актах 1 и 2, три — одна в акте 1 и две в акте 2.
local ACTS={{2},{1,2},{1,2,2}}

-- Поправка к сроку развязки по ступени Сюжета (в тактах). Смысл: план из 5–6 шагов
-- созревает дольше трёхшагового, зато злодей отвечает на следы. Подбор — по статистике.
local SLACK={[0]=0,[1]=0,[2]=1}
P.SLACK=SLACK

-- Шаблон шага подготовки из пакета по id.
local function prep(p,id)
 for _,s in ipairs(p.other.preps or {}) do if s.id==id then return s end end
end

--------------------------------------------------------------------------------
-- P.design: устройство плана по Сюжету (args[4]). Вызывает e3core.M.new до первой развилки.
-- Пишет v.design.plot/steps/backups/foil/react и служебные v.preps (подготовки: id, акт,
-- срок, сделана ли), v.weak (шаг → слабое место), v.lag/v.haste/v.backups/v.reacts.
-- При Сюжете < 40 ничего не меняется: E3.1 играет прежний трёхшаговый план.
--------------------------------------------------------------------------------
function P.design(v,p)
 local d=v.design
 local t=P.tier(v.args[4])
 d.plot=t d.steps=3 d.backups=0 d.foil=false d.react=false
 v.preps={} v.weak={} v.lag=0 v.haste=0 v.backups=0 v.reacts=0
 if t==0 then return end
 local pool=p.other.preps or {}
 -- Число подготовок: ступень 1 — 1 или 2 (итого 4–5 шагов), ступень 2 — 2 или 3 (5–6).
 local extra=min(#pool,(t==1 and 1 or 2)+floor(rnd(v,'steps')*2))
 d.steps=3+extra d.backups=t d.foil=true d.react=t==2
 v.backups=t
 -- Какие подготовки взять — по ключу, но в порядке данных (в e3arcs они идут по смыслу).
 local order={}
 for i,s in ipairs(pool) do order[i]={i=i,id=s.id,w=rnd(v,'prep',s.id)} end
 table.sort(order,function(a,b) if a.w==b.w then return a.i<b.i end return a.w>b.w end)
 local chosen={}
 for j=1,extra do chosen[j]=order[j] end
 table.sort(chosen,function(a,b) return a.i<b.i end)
 for j,x in ipairs(chosen) do v.preps[j]={id=x.id,act=ACTS[extra][j]} end
 -- Слабое место шага — одна из целей героя (ключ 'weak'+шаг, от выборов не зависит).
 local needs=p.lead.needs
 local function weak(id) return needs[1+floor(rnd(v,'weak',id)*#needs)][1] end
 for _,e in ipairs(v.preps) do v.weak['prep/'..e.id]=weak(e.id) end
 v.weak.plan1=weak('plan1') v.weak.plan2=weak('plan2')
end

-- P.due: сроки подготовок акта act (вызов из e3core.M.choose в начале акта, start — такт
-- начала). Подготовка идёт через 0–1 такт после начала акта, до основного шага акта.
function P.due(v,act,start)
 for _,e in ipairs(v.preps) do
  if e.act==act then e.due=start+floor(rnd(v,'due',e.id)*2) end
 end
end

-- P.ripe: на сколько тактов готовые подготовки приближают развязку. Каждая подготовка,
-- которая к акту 3 выполнена (факт prep/<id> истинен, в том числе запасным ходом), с шансом
-- RIPE делает развязку на такт ближе (ключ 'ripe'+id). Так герой, сорвавший подготовку,
-- честно выигрывает время, а несорванная подготовка — работает на злодея. Вызов из
-- e3core.M.choose при назначении срока акта 3. Шанс подобран по lab.lua depthStats.
P.RIPE={[0]=0,[1]=.5,[2]=.3}
function P.ripe(v)
 local core=C()
 local r=0
 for _,e in ipairs(v.preps) do
  if core.holds(v,'prep/'..e.id) and rnd(v,'ripe',e.id)<P.RIPE[v.design.plot] then r=r+1 end
 end
 v.ripe=r
 return r
end

-- P.foil: сорван ли шаг key (сцена n) героем. Если да — пометки на узле, текст, ребро
-- block «сорвал» от сцены, где герой добился слабого места. Возвращает true/false.
function P.foil(v,p,n,key)
 local core=C()
 local w=v.weak[key]
 if not v.design.foil or not w or not core.holds(v,w) then return false end
 n.ok=false n.foiled=true
 -- Текст: варианты по кругу (начало — по ключу истории), чтобы подряд не повторялись.
 local fs=p.other.foil
 v.foilN=(v.foilN or 0)+1
 n.body=n.body..' '..(type(fs)=='table' and fs[1+(floor(rnd(v,'foiltext')*#fs)+v.foilN)%#fs] or fs)
 core.use(v,n,core.knows(v,w),'block','сорвал')
 return true
end

-- P.after: что злодей делает после сорванного шага key (сцена n, fail — факт «шаг
-- сорван»). pair — {название, текст} запасного хода. Если запасной план остался —
-- отдельная сцена злодея, которая восстанавливает факт шага (возвращает её). Если нет —
-- план отстаёт: развязка на такт позже (v.lag, учитывается в e3core.M.choose, акт 3).
function P.after(v,p,n,key,fail,pair,audience)
 local core=C()
 if v.backups<=0 then
  -- Отставание — только от сорванного основного шага: без него злодею нечем продолжать.
  -- Сорванная подготовка без запасного хода просто остаётся невыполненной (факт false).
  if key:match('^plan') then v.lag=v.lag+1 end
  return nil
 end
 v.backups=v.backups-1
 local b=core.extra(v,p,core.node(v,'action',p.other.role,pair[1],pair[2]),'backup/'..key,'plot')
 b.backup=true b.why='запасной план'
 core.use(v,b,fail,'need','сорвано')
 core.put(v,b,key,true,audience)
 return b
end

-- Подготовка e: сцена злодея (может уйти за кадр, если карточкам нет места — e3core.extra).
local function fire(v,p,e)
 local core=C()
 e.done=true
 local s=prep(p,e.id)
 local key='prep/'..e.id
 local n=core.extra(v,p,core.node(v,'action',p.other.role,s.name,s.text),key,'plot')
 n.prep=e.id n.why='подготовка плана'
 if v.bad.goal then core.edge(v,v.bad.goal,n.id,'need','план',false,'intent') end
 -- Слух о подготовке доходит до героя (как публичные шаги), иначе знает только злодей.
 local audience=s.rumor and {'lead','other'} or {'other'}
 if P.foil(v,p,n,key) then
  local fail=core.put(v,n,key,false,audience)
  P.after(v,p,n,key,fail,{s.backup[1],s.backup[2]},audience)
 else
  core.put(v,n,key,true,audience)
 end
end

-- P.clock: подготовки, чей срок наступил (вызов из e3core.clock перед ходом героя).
function P.clock(v,p,act)
 for _,e in ipairs(v.preps) do
  if not e.done and e.act<=act and e.due and v.beat>e.due then fire(v,p,e) end
 end
end
-- P.flush: все несделанные подготовки до конца акта act (вызов перед основным шагом акта).
function P.flush(v,p,act)
 for _,e in ipairs(v.preps) do
  if not e.done and e.act<=act then fire(v,p,e) end
 end
end

-- P.stage: основной шаг k (1–2, узел n) опирается на подготовки своего акта, уже сделанные
-- (в том числе сорванные: «не вышло с зеркалом — значит, иначе»). Вызов из e3core.step.
function P.stage(v,p,n,k)
 local core=C()
 for _,e in ipairs(v.preps) do
  local f=e.done and e.act==k and core.knows(v,'prep/'..e.id)
  if f and f.tick<n.tick then core.use(v,n,f,'need',prep(p,e.id).name) end
 end
end

-- P.final: финал (узел n) читает итог каждой подготовки, которой нет на пути к развязке
-- плана: сорванные (false) — «сорвано» (почему у героя было время), выполненные, если
-- развязки не было, — «не пригодилось». Вызов из e3core.finale.
function P.final(v,p,n)
 local core=C()
 for _,e in ipairs(v.preps) do
  local f=e.done and core.knows(v,'prep/'..e.id)
  if f and f.value==false then core.use(v,n,f,'bypass','сорвано')
  elseif f and not v.stepNode[3] then core.use(v,n,f,'trace','не пригодилось') end
 end
end

-- P.completion: завершение плана (шаг 3, узел n) опирается на все подготовки — так их
-- сцены попадают на красную нить, если план сработал.
function P.completion(v,p,n)
 local core=C()
 for _,e in ipairs(v.preps) do
  local f=e.done and core.knows(v,'prep/'..e.id)
  if f then core.use(v,n,f,'need',prep(p,e.id).name) end
 end
end

--------------------------------------------------------------------------------
-- P.react: ответ злодея на замеченный след героя (Сюжет ≥ 70; вызов из e3core.succeed,
-- trace — факт следа, key — цель героя). Не больше двух ответов за историю. Вид — по ключу:
--   haste    (40%) — торопит развязку: срок развязки на такт раньше (v.haste);
--   trap     (30%) — засада в его канале: следующая попытка героя этим каналом сорвётся (P.trap);
--   retarget (30%) — меняет замысел: у ближайшего шага, который герой мог бы сорвать,
--                    слабое место переносится на цель, которой у героя ещё нет.
-- Нет подходящего шага для retarget или засада уже стоит — тогда haste.
--------------------------------------------------------------------------------
function P.react(v,p,trace,key)
 if not v.design.react or v.reacts>=2 then return end
 local core=C()
 v.reacts=v.reacts+1
 local x=rnd(v,'react',key)
 local kind=x<.4 and 'haste' or x<.7 and 'trap' or 'retarget'
 local target,new
 if kind=='retarget' then
  -- Ближайший несделанный шаг, слабое место которого у героя уже есть.
  local queue={}
  for _,e in ipairs(v.preps) do if not e.done then queue[#queue+1]='prep/'..e.id end end
  for k=v.nextStep,2 do queue[#queue+1]='plan'..k end
  for _,s in ipairs(queue) do if core.holds(v,v.weak[s]) then target=s break end end
  if target then
   local open={}
   for _,c in ipairs(p.lead.needs) do if not core.holds(v,c[1]) then open[#open+1]=c[1] end end
   if #open>0 then new=open[1+floor(rnd(v,'retarget',target)*#open)] end
  end
  if not new then kind='haste' end
 end
 if kind=='trap' and v.trap then kind='haste' end
 local pair=kind=='haste' and p.other.haste or kind=='trap' and p.other.ambush or p.other.retarget
 local n=core.extra(v,p,core.node(v,'action',p.other.role,pair[1],pair[2]),'react/'..v.reacts,'plot')
 n.why='ответ на след' n.reactKind=kind
 core.use(v,n,trace,'trace','заметил след')
 if kind=='haste' then
  v.haste=v.haste+1
  -- В акте 3 срок уже назначен — сдвигаем его сразу; в актах 1–2 v.haste учтёт M.choose.
  if v.due[3] then v.due[3]=v.due[3]-1 end
  core.put(v,n,'haste/'..v.reacts,true,{'other'})
 elseif kind=='trap' then
  v.trap=core.put(v,n,'trap',p.other.channel,{'other'}).id
 else
  v.weak[target]=new
  core.put(v,n,'retarget/'..target,new,{'other'})
 end
end

-- P.trap: попытка героя r (сцена n) попала в засаду? Засада ловит первый поступок в канале
-- злодея (кроме unlock — контакт, добытый в игре). Вызов из e3core.attempt перед броском
-- срыва. Возвращает факт засады (тогда attempt пишет честную неудачу) или nil.
function P.trap(v,p,r,n)
 if not v.trap or r.unlock or r.channel~=p.other.channel then return nil end
 local core=C()
 local t=v.history[v.trap]
 v.trap=nil
 n.ok=false n.failed=true n.trapped=true
 n.body=n.body..' '..p.other.trap
 core.use(v,n,t,'block','засада')
 return t
end

-- Запас карточек: несделанные подготовки (запасные планы и ответы на след необязательны
-- для места: при нехватке уходят за кадр, см. e3core.extra).
function P.reserve(v)
 local r=0
 for _,e in ipairs(v.preps or {}) do if not e.done then r=r+1 end end
 return r
end

return P
