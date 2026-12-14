-- Проекция прожитой истории в рукопись: красная нить, карточки, связи, оценка.
--
-- Зачем: решения №33 (карточка = прожитая сцена, среднее по всем, штраф за воду >30%)
-- и №49 (причинность). Не зависит от раскладки на экране.
-- Вход: v после e3core.new/choose. Выход (поля для визуализации, docs/e3-contract.md):
--   v.route — узлы, достижимые обратным проходом от финала по активным рёбрам;
--   v.cards — карточки в порядке прожитого (chain/water, value, alts, syn…);
--   v.links — причинные нитки между карточками (служебные узлы-условия схлопнуты);
--   v.score, v.rar/v.rarity, v.warnings; затем текст — sim/e3text.lua.
-- E3.1: рёбра слоя целей (layer='intent') неактивны и в нить не входят. Финал читает всё,
-- на чём держится класс исхода (e3core.finale), поэтому и в поражении путь героя на нити.
-- Вызывается из sim/e3.lua snapshot. Замороженная версия для E3.0 — sim/e3v0result.lua.
local M={}
local ranks={'Мусорная','Банальная','Обычная','Необычная','Редкая','Эпическая','Легендарная','Уникальная','Шедевральная'}
local function trace(v)
 local incoming={}
 for _,e in ipairs(v.edges) do
  if e.active then
   local list=incoming[e.to] or {}
   list[#list+1]=e
   incoming[e.to]=list
  end
 end
 local function visit(id)
  local n=v.nodes[id]
  if n.route then return end
  n.route=true
  for _,e in ipairs(incoming[id] or {}) do e.route=true visit(e.from) end
 end
 if v.final then visit(v.final) end
 v.route={}
 for _,n in ipairs(v.nodes) do if n.route then v.route[#v.route+1]=n.id end end
 -- Collapse intermediate fact nodes only in the card view.
 local seen={}
 v.links={}
 local function sources(id,dst,label)
  for _,e in ipairs(incoming[id] or {}) do
   local p=v.nodes[e.from]
   if p.card then
    local key=p.card..'/'..dst.card
    if not seen[key] then
     seen[key]=true
     local long=dst.act-p.act>=2
     v.links[#v.links+1]={from=p.card,to=dst.card,facts=label or e.label,kind=e.kind,
       long=long,route=dst.route and p.route or false}
     p.effect=true dst.reason=true
     if long then p.long=true end
    end
   elseif p.kind=='condition' or p.kind=='turn' then sources(p.id,dst,p.title)
   -- Сцена за кадром (e3core.extra) — не карточка: нить идёт сквозь неё к её причинам.
   elseif p.status=='offstage' then sources(p.id,dst,label or e.label) end
  end
 end
 for _,id in ipairs(v.lived) do sources(id,v.nodes[id]) end
end
function M.score(sum,size,water)
 local scale=math.min(.05,math.max(0,size-6)/240)
 local penalty=water/size>.3 and .1 or 0
 return {mean=sum/size,water=water,scale=scale,penalty=penalty,
  total=math.min(100,sum/size*(1+scale)*(1-penalty))}
end
function M.project(v)
 v.cards={}
 for i,id in ipairs(v.lived) do
  local n=v.nodes[id]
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
 trace(v)
 if not v.final then return end
 local sum,water,tiers=0,0,0
 for i,c in ipairs(v.cards) do
  local n=v.nodes[c.event]
  c.chain=n.route==true
  c.water=not c.chain
  if c.water then water=water+1 c.editor='К сюжету не относится' end
  c.value=math.max(0,25+(n.reason and 15 or 0)+((n.effect or v.final==n.id) and 20 or 0)
    +(n.long and 12 or 0)-(n.coin and 20 or 0)+3*c.tier)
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
