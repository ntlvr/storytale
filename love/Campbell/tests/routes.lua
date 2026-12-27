local world=require 'landscape.world'
-- Гоняем в LuaJIT без окна. Номера гексов и рёбер независимы от адресов
-- таблиц. Повторяем первые карты, сверяем и типы построек, и весь маршрут.
local function signature(b)
 local sig={}
 for _,s in ipairs(b.places) do
  sig[#sig+1]=s.kind..s.cell.id..'/'..s.variant..'/'..(s.style or 0)
  if s.lane then for _,n in ipairs(s.lane) do sig[#sig+1]='f'..n.id end end
 end
 for _,e in ipairs(b.roads) do sig[#sig+1]=e.a.id..'-'..e.c.id..tostring(e.highway) end
 for _,path in ipairs(b.paths) do
  sig[#sig+1]='path'
  for _,n in ipairs(path) do sig[#sig+1]=n.id end
 end
 return table.concat(sig,'|')
end
local totals={}
local function track(k,n)
 local t=totals[k] or {lo=1000,hi=0,total=0,zero=0}
 t.lo=math.min(t.lo,n) t.hi=math.max(t.hi,n) t.total=t.total+n
 if n==0 then t.zero=t.zero+1 end
 totals[k]=t
end
-- Сверяем обещанные два пути с физическими рёбрами на карте.
-- Общими считаются и оба конца. Ограничение проверяем относительно
-- более короткого пути, а длину отдельно считаем поиском в ширину.
local function inspectPaths(b,count,seen)
 local home,lair,seed=b.home,b.lair,b.seed
 assert(seen[home] and home.site and home.site.kind=='village',seed)
 assert(seen[lair] and lair.kind=='ash' and not lair.site,seed)
 local function ash(n)
  local around=0
  for _,v in ipairs(n.adj) do if v.kind=='ash' then around=around+1 end end
  return around
 end
 local around=ash(lair)
 for _,n in ipairs(b.cells) do
  if n.kind=='ash' then assert(n.fare>0 and ash(n)<=around,seed) end
  if n.road then assert(seen[n],seed) end
 end
 count.fullAsh=around==6 and 1 or 0
 count.ashNeighbors=around
 count.approaches=#lair.road
 assert(#lair.road==2 and #b.paths==2,seed)
 local dist,q={[home]=0},{home}
 local i=1
 while q[i] do
  local n=q[i]
  for _,v in ipairs(n.road) do
   if not dist[v] then dist[v]=dist[n]+1 q[#q+1]=v end
  end
  i=i+1
 end
 count.distance=dist[lair]
 assert(count.distance>=14 and count.distance<=35,seed)
 local inFirst,shared={},0
 for j,path in ipairs(b.paths) do
  assert(path[1]==home and path[#path]==lair and #path>=15 and #path<=35,seed)
  local visited={}
  for k,n in ipairs(path) do
   assert(not visited[n] and seen[n],seed)
   visited[n]=true
   if k>1 then
    local link=false
    for _,v in ipairs(n.road) do if v==path[k-1] then link=true end end
    assert(link,seed)
   end
   if j==1 then inFirst[n]=true elseif inFirst[n] then shared=shared+1 end
  end
 end
 local a,c=b.paths[1],b.paths[2]
 assert(a[#a-1]~=c[#c-1] and #a==dist[lair]+1,seed)
 assert(shared*2<=math.min(#a,#c),seed)
 count.overlap=100*shared/math.min(#a,#c)
 count.detour=#c-1
end
local function inspect(seed)
 local b=world.make(seed)
 local count={village=0,capital=0,mine=0,fish=0,inn=0,farm=0,mill=0,bridge=#b.bridges,roads=#b.roads}
 local seen,queue={[b.capital.cell]=true},{b.capital.cell}
 local i=1
 while queue[i] do
  local n=queue[i]
  assert(not n.ocean and n.kind~='water' and not n.reserved and (not n.flow or n.bridge))
  if n.bridge then assert(n.flow and #n.road==2 and n.bridge.cell==n,seed) end
  for _,c in ipairs(n.road) do
   local side
   for d,v in ipairs(n.adj) do if v==c then side=n.sides[d] end end
   assert(side and side.road and not side.river,seed)
   if not seen[c] then seen[c]=true queue[#queue+1]=c end
  end
  i=i+1
 end
 count.dead=0 count.nodes=0 count.attempt=b.attempt
 count.loops=#b.roads-#queue+1
 for _,n in ipairs(queue) do
  if #n.road==1 and not n.site then count.dead=count.dead+1 end
  if n.site or #n.road>=3 then count.nodes=count.nodes+1 end
 end
 for _,s in ipairs(b.places) do
  count[s.kind]=count[s.kind]+1
  if s.mill then count.mill=count.mill+1 end
  assert(s.cell.site==s and not s.cell.flow and not s.cell.ocean,seed)
  if s.kind=='fish' then assert(s.cell.inland==1 and s.sea.ocean,seed) end
  if s.kind=='mine' then assert(s.cell.upland>=.37,seed) end
  if s.kind~='farm' then assert(seen[s.cell],seed..' '..s.kind)
  else
   assert(not s.cell.road and s.owner and seen[s.owner.cell],seed)
   assert(s.lane and s.lane[#s.lane]==s.cell and seen[s.lane[1]],seed..' lane')
  end
 end
 assert(count.capital==1 and count.mine==1 and count.fish>0 and count.inn>0 and count.mill>0,seed)
 assert(count.dead==0 and count.bridge>=1 and count.village>=2 and count.loops>=2,seed)
 inspectPaths(b,count,seen)
 count.withLair=count.nodes+1
 assert(count.nodes>=12 and count.withLair<=18,seed)
 local free,along,extra,site=require('tests.slots')(b)
 count.free,count.along,count.extra,count.site=free,along,extra,site
 if seed<=20 then assert(signature(b)==signature(world.make(seed)),seed) end
 for k,v in pairs(count) do track(k,v) end
 if seed<=6 then print(seed,b.layout,#b.roads,count.village,count.farm,count.inn,count.mine,count.fish,count.dead,count.loops,count.bridge) end
end
for seed=1,1000 do inspect(seed) end
for k,t in pairs(totals) do print(k,t.lo,t.total/1000,t.hi,t.zero) end
