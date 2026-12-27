local M=require 'landscape.world'
-- Силуэт задаётся геометрией поля. Проверяем ширину каждого ряда и
-- видимость всего основания с торцом при максимальном отдалении.
local function checkFrame(b)
 local rows={}
 local v=M.view
 local left,right=M.width,0
 for _,n in ipairs(b.cells) do
  rows[n.r]=(rows[n.r] or 0)+1
  left=math.min(left,n.x-40)
  right=math.max(right,n.x+40)
  assert(n.y-24>v.y and n.y+24+30<v.y+v.h)
 end
 for r=-16,16 do
  assert(rows[r]==28-2*math.max(0,math.abs(r)-13))
 end
 assert(left>v.x and right<v.x+v.w and right-left>=.94*v.w)
end
local function inspect(b)
 local sig={b.layout}
 assert(#b.cells==900 and #b.path>=18)
 assert(b.path[1].rock>.4 and b.path[#b.path]==b.mouth and b.outflow.ocean)
 for i,n in ipairs(b.cells) do
  local flow=0
  for d=1,6 do
   local v=n.adj[d]
   local e=assert(n.sides[d])
   if v then assert(v.sides[(d+2)%6+1]==e) end
   if e.river then flow=flow+1 end
   sig[#sig+1]=e.kind
  end
  assert(flow==((n==b.outflow or n==b.discharge) and 1 or n==b.fork and 3 or not n.flow and 0 or n.flow==1 and 1 or 2))
  sig[#sig+1]=n.kind..(n.flow or '')
 end
 for _,m in ipairs(b.landmarks) do sig[#sig+1]=m.kind..m.cell.id..m.variant end
 return table.concat(sig)
end
-- Считаем только связные рощи от трёх гексов. Одиночное дерево или
-- пара клеток не должны улучшать статистику числа массивов.
local function groups(b,accept,threshold)
 local seen={}
 local count,largest=0,0
 for _,n in ipairs(b.cells) do
  if accept(n) and not seen[n] then
   local group={n}
   seen[n]=true
   local i=1
   while group[i] do
    for d=1,6 do
     local v=group[i].adj[d]
     if v and accept(v) and not seen[v] then
      seen[v]=true group[#group+1]=v
     end
    end
    i=i+1
   end
   if #group>=threshold then count=count+1 end
   largest=math.max(largest,#group)
  end
 end
 return count,largest
end
-- Ни одна морская клетка не отделена от края. Озеро внутри материка
-- остаётся другим биомом. Пожар примыкает сразу к морю и горам.
local function checkRegions(b)
 local ocean=groups(b,function(n) return n.kind=='ocean' end,1)
 local mainland=groups(b,function(n) return n.kind~='ocean' and n.kind~='water' end,1)
 local burns=groups(b,function(n) return n.kind=='ash' end,1)
 assert(ocean==1 and mainland==1 and burns==1,b.seed)
 assert(b.counts.ash>=12 and b.counts.ash<=26)
 local shoreFire=false
 local coast={}
 for _,n in ipairs(b.cells) do
  assert((n.kind=='ocean')==(n.coast<0))
  if n.exit then assert(n.kind=='ocean') end
  if n.kind=='ocean' then
   assert(math.max(math.abs(n.u),math.abs(n.v))>4)
   coast[#coast+1]=n.id
  end
  if n.kind=='water' then assert(n.inland>1) end
  if n.flow then assert(n.inland>1 or n==b.mouth or b.branch and n==b.branch[#b.branch]) end
  if n.kind=='ash' then
   assert(n.inland<=4 and not n.flow)
   if n.inland==1 then
    for d=1,6 do
     local v=n.adj[d]
     if v.kind=='snow' or v.kind=='mountain' then shoreFire=true end
    end
   end
  end
 end
 assert(shoreFire and b.outflow==b.mouth.adj[b.mouth.outlet])
 return table.concat(coast,',')
end
-- У подножий проверяем именно соседство, а не только рост общего
-- количества холмов. На склоне может остаться роща либо русло.
local function checkRelief(b)
 local hills,snow,high=0,0,0
 for _,n in ipairs(b.cells) do
  if n.kind=='hill' then hills=hills+1 end
  if n.kind=='snow' then
   snow=snow+1
   assert(n.rock>=b.snowline)
  end
  if n.kind=='ocean' or n.kind=='water' or n.kind=='marsh' then
   assert(n.upland==0 and n.scorch==0)
  elseif n.kind=='mountain' or n.kind=='snow' or n.kind=='ash' then
   if n.rock>.8 then high=high+1 end
   local field=n.kind=='ash' and 'scorch' or 'upland'
   assert(n[field]==1)
   for _,v in ipairs(n.adj) do
    if not v.flow and v.kind~='water' and v.kind~='ocean' and v.kind~='marsh' then
     assert(v[field]>.5 and v.kind~='field',b.seed)
    end
   end
  end
 end
 assert(snow==b.counts.snow and hills==b.counts.hill)
 assert(snow>=4 and snow<=math.max(4,math.ceil(high*.5)))
end
-- Дополнительно проверяем, что заявленные места действительно имеют
-- нужное окружение, а обе ветви дельты можно проследить до океана.
local features={}
local function tally(name)
 features[name]=(features[name] or 0)+1
end
local function adjacent(a,b)
 for d=1,6 do if a.adj[d]==b then return true end end
 return false
end
local function checkPlaces(b)
 assert(#b.landmarks>=2 and #b.landmarks<=4)
 local used={}
 for _,m in ipairs(b.landmarks) do
  local n=m.cell
  assert(not used[m.kind] and not n.ocean and not n.glade and not n.neck and not n.pass)
  if m.kind=='falls' then assert(n==b.path[1]) else assert(not n.flow) end
  used[m.kind]=true tally(m.kind)
 end
 local wood=0
 for _,n in ipairs(b.glade.adj) do if n.kind=='forest' then wood=wood+1 end end
 assert(b.glade.glade and b.glade.forest==0 and wood>=3)
 assert(#b.pass>=4)
 for i,n in ipairs(b.pass) do
  assert(n.pass and not n.flow and n.kind=='hill' and n.rock<=.35)
  if i>1 then assert(adjacent(b.pass[i-1],n)) end
 end
 if b.valley then
  local v=b.valley
  assert(v.river.flow and adjacent(v.bank,v.river) and adjacent(v.across,v.river))
  assert(v.centre.valley and not v.centre.flow and adjacent(v.centre,v.bank))
  tally('meadow')
 end
 if b.layout=='cape' then
  assert(b.neck.neck and not b.neck.flow and b.tip.inland>0)
  assert(groups(b,function(n) return not n.ocean and n.kind~='water' and n~=b.neck end,1)>1)
 end
 if b.layout=='lakes' then assert(#b.lakes>=2) end
 for _,m in ipairs(b.lakes) do assert(m.kind=='water') end
 if b.layout=='delta' then
  assert(b.branch[1]==b.fork and b.discharge.ocean and b.outflow~=b.discharge)
  assert(adjacent(b.branch[#b.branch],b.discharge))
  for i=2,#b.branch do
   assert(b.branch[i].branch and adjacent(b.branch[i-1],b.branch[i]))
  end
 end
end
local stats={}
local function track(k,n)
 local row=stats[k] or {sum=0,min=900,max=0}
 row.min=math.min(row.min,n) row.max=math.max(row.max,n)
 row.sum=row.sum+n stats[k]=row
end
local layouts={}
local max,previous=0,nil
for seed=1,1000 do
 local b=M.make(seed)
 if seed<=6 then
  local marks={}
  for _,m in ipairs(b.landmarks) do marks[#marks+1]=m.kind end
  print(seed,b.layout,#b.lakes,#b.pass,b.branch and #b.branch or '-',table.concat(marks,','))
 end
 layouts[b.layout]=(layouts[b.layout] or 0)+1
 local s=inspect(b)
 checkRelief(b)
 checkPlaces(b)
 local coastline=checkRegions(b)
 assert(previous~=coastline,'Одинаковый берег на соседних зёрнах')
 previous=coastline
 local groves,largest=groups(b,function(n) return n.kind=='forest' end,3)
 assert(b.counts.forest<=200 and groves>=6 and largest<=85,b.seed)
 track('groves',groves) track('largest',largest)
 track('forest',b.counts.forest) track('ash',b.counts.ash)
 track('ocean',b.counts.ocean)
 track('snow',b.counts.snow) track('hill',b.counts.hill)
 max=math.max(max,b.attempt)
 if seed<=6 then
  checkFrame(b)
  print(seed,b.attempt,b.peak.q,b.peak.r,b.mouth.q,b.mouth.r,#b.path,b.counts.forest,b.counts.ash,b.counts.snow)
  assert(s==inspect(M.make(seed)))
 end
end
for _,k in ipairs{'groves','largest','forest','ash','ocean','snow','hill'} do
 local v=stats[k]
 print(k,'min/avg/max',v.min,v.sum/1000,v.max)
end
for _,k in ipairs{'cape','lakes','delta','valley','gulf'} do assert(layouts[k]) print(k,layouts[k]) end
for _,k in ipairs{'ancient','gorge','spire','spring','falls','meadow'} do assert(features[k]) print(k,features[k]) end
print('terrain ok, max attempts',max)
