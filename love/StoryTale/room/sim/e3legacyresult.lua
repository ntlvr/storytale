-- Project the resolved graph into the manuscript, independently of layout.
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
   elseif p.kind=='condition' or p.kind=='turn' then sources(p.id,dst,p.title) end
  end
 end
 for _,id in ipairs(v.lived) do sources(id,v.nodes[id]) end
end
local function synopsis(v)
 v.syn={} v.fragments={}
 for act=1,3 do
  local pool,used={},{}
  for _,id in ipairs(v.lived) do
   local n=v.nodes[id]
   if n.act==act then
    pool[#pool+1]=n
    if n.choice or n.turn or n.kind=='final' then used[id]=true end
   end
  end
  local count=0
  for _,n in ipairs(pool) do if used[n.id] then count=count+1 end end
  for _,n in ipairs(pool) do
   if not used[n.id] and n.route and count<4 then used[n.id]=true count=count+1 end
  end
  if count<2 then
   for _,n in ipairs(pool) do if not used[n.id] then used[n.id]=true break end end
  end
  local paragraph={}
  for _,n in ipairs(pool) do
   if used[n.id] then
    paragraph[#paragraph+1]=n.body
    v.fragments[#v.fragments+1]={act=act,id=n.id,ids={n.id,n.twist},body=n.body}
    if n.twist then v.nodes[n.twist].sentence=#v.fragments end
    n.sentence=#v.fragments
    v.cards[n.card].syn=n.body
   end
  end
  v.syn[act]=table.concat(paragraph,' ')
 end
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
 synopsis(v)
end
return M
