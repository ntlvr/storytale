-- ЗАМОРОЖЕНО 14.12.2026: контрольная версия E3.0 (копия e3text.lua до E3.1).
-- Не править. Нужна для продолжения старых снимков quest-2/lab-2 и для сравнительных испытаний E3 vs E3.1.
-- Read the completed story only. No calls into the simulation RNG.
local M={}
local function variant(v,n,items)
 local seed=((v.args[2]+n.id*7919)*48271)%2147483647
 return items[1+math.floor((seed*69621%2147483647)/2147483647*#items)]
end
local function eligible(v,n)
 if not n.card or n.status~='lived' then return false end
 for _,id in ipairs(n.reads) do
  local f=v.history[id]
  if not f or f.tick>=n.tick or v.nodes[f.source].status=='alternative' then return false end
 end
 return true
end
local function selectScenes(v,act)
 local candidates={}
 for _,id in ipairs(v.lived) do
  local n=v.nodes[id]
  if n.act==act then
   assert(eligible(v,n),'E3 missing narrative cause')
   local required=n.choice or n.turn or n.kind=='final'
   local rank=required and 100 or n.kind=='payoff' and 95 or n.paid and 90 or n.mistaken and 85
      or n.coin and 80 or n.conflict and n.route and 75 or n.route and 50 or 0
   candidates[#candidates+1]={n=n,rank=rank}
  end
 end
 table.sort(candidates,function(a,b)
  if a.rank==b.rank then return a.n.tick<b.n.tick end
  return a.rank>b.rank
 end)
 local used={}
 for i,x in ipairs(candidates) do
  if i<=2 or (x.rank>0 and i<=4) then used[#used+1]=x.n end
 end
 -- Don't mention a workaround in isolation. Keep its obstacle or
 -- omit the optional workaround if the paragraph is already full.
 local included={}
 for _,n in ipairs(used) do included[n.id]=true end
 for i=#used,1,-1 do
  local n=used[i]
  if n.kind=='bypass' and n.reads[1] then
   local cause=v.nodes[v.history[n.reads[1]].source]
   if not included[cause.id] and cause.act==act then
    if #used<4 then used[#used+1]=cause else table.remove(used,i) end
   end
  end
 end
 table.sort(used,function(a,b) return a.tick<b.tick end)
 return used
end
local function combine(v,a,b)
 if not b or b.turn or b.kind=='final' or b.mistaken then return end
 local prefix=v.hero..' '
 if a.who==b.who and a.body:sub(1,#prefix)==prefix and b.body:sub(1,#prefix)==prefix then
  return a.body:gsub('%.$','')..variant(v,b,{' и ', ', а затем '})..b.body:sub(#prefix+1)
 end
 -- A deliberately short list of grammatical joins. Never invent a motive.
 if b.kind=='bypass' and a.kind=='block' then
  return a.body:gsub('%.$','')..' — '..b.body
 end
end
function M.render(v)
 v.fragments={} v.syn={}
 for act=1,3 do
  local seq=selectScenes(v,act)
  local paragraph={}
  local j=1
  while j<=#seq do
   local n=seq[j]
   local fragment={act=act,id=n.id,ids={},facts={},body=n.body}
   local function attach(x)
    fragment.ids[#fragment.ids+1]=x.id
    for _,id in ipairs(x.reads) do fragment.facts[#fragment.facts+1]=id end
    x.sentence=#v.fragments+1
   end
   attach(n)
   if v.args[9]>=65 and #seq>=3 and #paragraph<3 then
    local joined=combine(v,n,seq[j+1])
    if joined then
     j=j+1 attach(seq[j]) fragment.body=joined
    end
   end
   v.fragments[#v.fragments+1]=fragment
   for _,id in ipairs(fragment.ids) do v.cards[v.nodes[id].card].syn=fragment.body end
   paragraph[#paragraph+1]=fragment.body
   j=j+1
  end
  v.syn[act]=table.concat(paragraph,' ')
 end
end
return M
