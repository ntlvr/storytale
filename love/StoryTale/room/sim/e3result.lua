-- Проекция прожитой истории в рукопись: красная нить, карточки, связи, оценка.
--
-- Зачем: решения №33 (карточка = прожитая сцена, среднее по всем, штраф за воду >30%)
-- и №49 (причинность). Не зависит от раскладки на экране.
-- Вход: v после e3core.new/choose. Выход (поля для визуализации, docs/e3-contract.md):
--   v.route — узлы, достижимые обратным проходом от финала по активным рёбрам;
--   v.cards — карточки в порядке прожитого (chain/water, value, alts, syn…); не больше
--             CARDS=20: при более длинной истории — отбор M.pick (лучшие и связные);
--   v.links — причинные нитки между карточками (служебные узлы-условия схлопнуты);
--   v.score, v.rar/v.rarity, v.warnings; затем текст — sim/e3text.lua.
-- E3.1: рёбра слоя целей (layer='intent') неактивны и в нить не входят. Финал читает всё,
-- на чём держится класс исхода (e3core.finale), поэтому и в поражении путь героя на нити.
-- Вызывается из sim/e3.lua snapshot. Замороженная версия для E3.0 — sim/e3v0result.lua.
local M={}
local ranks={'Мусорная','Банальная','Обычная','Необычная','Редкая','Эпическая','Легендарная','Уникальная','Шедевральная'}
-- Входящие активные рёбра причин (без слоя целей): incoming[id] = {рёбра}. Общие для нити и связей.
local function incomingOf(v)
 local incoming={}
 for _,e in ipairs(v.edges) do
  if e.active then
   local list=incoming[e.to] or {}
   list[#list+1]=e
   incoming[e.to]=list
  end
 end
 return incoming
end
-- Красная нить: обратный проход от финала по всем прожитым сценам (не только карточкам).
local function routeOf(v,incoming)
 local function visit(id)
  local n=v.nodes[id]
  if n.route then return end
  n.route=true
  for _,e in ipairs(incoming[id] or {}) do e.route=true visit(e.from) end
 end
 if v.final then visit(v.final) end
 v.route={}
 for _,n in ipairs(v.nodes) do if n.route then v.route[#v.route+1]=n.id end end
end
-- Связи карточек: промежуточные узлы, которые не карточки (условия, сцены вне рукописи),
-- схлопываются — нить идёт сквозь них к ближайшим карточкам-причинам.
-- Одна пара карточек = одна связь v.links (так её рисует экран). Если между парой
-- несколько разных причин (разные факты или виды рёбер), первая остаётся в facts/kind,
-- остальные копятся в link.more = {{facts=..,kind=..},...} (ревью 15.12.2026: раньше терялись).
-- Поле more появляется только при второй причине, поэтому старые истории не меняются.
local function linksOf(v,incoming)
 local seen={}   -- 'откуда/куда' (номера карточек) -> запись в v.links
 v.links={}
 local function sources(id,dst,label,depth,passed)
  for _,e in ipairs(incoming[id] or {}) do
   local p=v.nodes[e.from]
   if p.card then
    local key=p.card..'/'..dst.card
    local facts=label or e.label
    local l=seen[key]
    if not l then
     local long=dst.act-p.act>=2
     l={from=p.card,to=dst.card,facts=facts,kind=e.kind,
       long=long,route=dst.route and p.route or false}
     seen[key]=l
     v.links[#v.links+1]=l
     p.effect=true dst.reason=true
     if long then p.long=true end
    elseif not (l.facts==facts and l.kind==e.kind) then
     local dup=false
     for _,m in ipairs(l.more or {}) do if m.facts==facts and m.kind==e.kind then dup=true end end
     if not dup then l.more=l.more or {} l.more[#l.more+1]={facts=facts,kind=e.kind} end
    end
   -- Промежуточный узел (условие, поворот, сцена вне рукописи) обходится один раз на
   -- карточку-следствие (passed): сходящиеся пути не перебирают его предков повторно.
   elseif passed[p.id] then
   elseif p.kind=='condition' or p.kind=='turn' then passed[p.id]=true sources(p.id,dst,p.title,depth+1,passed)
   -- Сцена вне рукописи (e3result.pick) или за кадром (старые снимки): сквозь неё.
   elseif (p.status=='lived' or p.status=='offstage') and depth<12 then passed[p.id]=true sources(p.id,dst,label or e.label,depth+1,passed) end
  end
 end
 for _,id in ipairs(v.lived) do local n=v.nodes[id] if n.card then sources(id,n,nil,0,{}) end end
end

--------------------------------------------------------------------------------
-- pick: какие прожитые сцены становятся карточками рукописи (решение PV 14.12.2026:
-- мир и граф без лимита, в рукопись — CARDS=20 лучших и самых связных). Пока сцен не
-- больше 20, берутся все (как раньше). Иначе — по приоритету:
--   выбор игрока, шаг противника, финал       — обязательно (каркас: пол 2 карточки на акт);
--   сцены судеб и потерь (v.cost)            +3000 (цена должна быть названа);
--   на красной нити                          +1000;
--   связность: число активных причинных рёбер ×20 (вход-причина и выход-следствие);
--   редкость (тир) ×3; рояль −30; вода автора (отступление, пустой ход, отказ) −200.
-- Ничья — раньше прожитая. Выход: множество id; порядок карточек — хронология (v.lived).
-- Остальные прожитые сцены получают n.cut=true («вне рукописи»): они в графе и в timeline.
--------------------------------------------------------------------------------
local WATERY={aside=true,lead=true,refusal=true}
function M.pick(v)
 local cap=require('sim.e3core').CARDS
 local keep={}
 if #v.lived<=cap then for _,id in ipairs(v.lived) do keep[id]=true end return keep end
 local deg,loss={}, {}
 for _,e in ipairs(v.edges) do
  if e.active and e.layer~='intent' then deg[e.from]=(deg[e.from] or 0)+1 deg[e.to]=(deg[e.to] or 0)+1 end
 end
 for _,id in ipairs(v.cost or {}) do loss[v.history[id].source]=true end
 local list={}
 for _,id in ipairs(v.lived) do
  local n=v.nodes[id]
  local must=n.choice or n.turn or n.kind=='final'
  local w=(must and 1e6 or 0)+((n.fate or loss[id]) and 3000 or 0)+(n.route and 1000 or 0)
   +20*(deg[id] or 0)+3*(n.tier or 0)-(n.coin and 30 or 0)-(WATERY[n.kind] and 200 or 0)
  list[#list+1]={id=id,w=w,t=n.tick}
 end
 table.sort(list,function(a,b) if a.w==b.w then return a.t<b.t end return a.w>b.w end)
 for i=1,cap do keep[list[i].id]=true end
 return keep
end

--------------------------------------------------------------------------------
-- M.value: ценность карточки 0..100 (решение PV 15.12.2026: «при навыках 20 оценка 60 — это
-- много, мусорных историй не бывает»). Раньше база 25 + связность давали ~60 любой связной
-- сцене, а мастерство (тир) добавляло лишь 3 очка за ступень. Теперь оценку задаёт мастерство,
-- а связность её поправляет:
--   мастерство = (тир / 6,5)^0,85, не больше 1 — тир 2 → 0,37; тир 4 → 0,66; тир 6 → 0,93;
--   связность  = 0,55 + 0,45 × (причина 15 + следствие 20 + длинная связь 12 − рояль 20) / 47 —
--                голая сцена 0,55, причина и следствие ~0,88, всё вместе 1.
-- Прогон 240 историй (визуализатор): навыки 20 → медиана ~32, треть ниже 30; 50 → ~53; 90 → ~75.
-- Вход: тир карточки и флаги узла. Вызывает project (ниже). Итог истории — M.score.
--------------------------------------------------------------------------------
function M.value(tier,reason,effect,long,coin)
 local struct=(reason and 15 or 0)+(effect and 20 or 0)+(long and 12 or 0)-(coin and 20 or 0)
 struct=math.max(0,math.min(47,struct))
 return 100*math.min(1,(tier or 0)/6.5)^.85*(.55+.45*struct/47)
end

function M.score(sum,size,water)
 local scale=math.min(.05,math.max(0,size-6)/240)
 local penalty=water/size>.3 and .1 or 0
 return {mean=sum/size,water=water,scale=scale,penalty=penalty,
  total=math.min(100,sum/size*(1+scale)*(1-penalty))}
end
function M.project(v)
 v.cards={}
 local incoming=incomingOf(v)
 routeOf(v,incoming)
 local keep=M.pick(v)
 for _,id in ipairs(v.lived) do
  local n=v.nodes[id]
  n.card=nil n.cut=not keep[id] or nil   -- n.cut: прожита, но вне рукописи
  if keep[id] then
   local i=#v.cards+1
   n.card=i
   local c={event=id,act=n.act,takt=i-1,who=n.who,name=n.title,action=n.action,txt=n.body,
    choice=n.choice or 0,offerSlot=n.slot,skill=n.skill,tier=n.tier,tier0=n.tier,coin=n.coin,
    ok=n.ok,src='E3',prog=0,pts={cre=0,plot=0,char=0,dia=0,sty=0},done=false,alts={}}
   for _,other in ipairs(n.others or {}) do
    local a=v.nodes[other]
    c.alts[#c.alts+1]={name=a.title,action=a.action,label=a.body,tier=a.tier,skill=a.skill,event=other}
   end
   v.cards[i]=c
  end
 end
 linksOf(v,incoming)
 if not v.final then return end
 local sum,water,tiers=0,0,0
 for i,c in ipairs(v.cards) do
  local n=v.nodes[c.event]
  c.chain=n.route==true
  c.water=not c.chain
  if c.water then water=water+1 c.editor='К сюжету не относится' end
  c.value=M.value(c.tier,n.reason,n.effect or v.final==n.id,n.long,n.coin)
  sum=sum+c.value tiers=tiers+c.tier
 end
 local size=#v.cards
 v.score=M.score(sum,size,water)
 v.rar=math.floor(tiers/size+.5) v.rarity=ranks[v.rar+1]
 v.warnings={}
 for _,n in ipairs(v.nodes) do
  if n.pin and not n.paid or n.kind=='dialogue' and not n.route then
   v.warnings[#v.warnings+1]='Оборванная линия — '..n.title
  end
 end
 v.score.loose=#v.warnings
 v.score.total=math.max(0,v.score.total-#v.warnings)
 require('sim.e3text').render(v)
end
return M
