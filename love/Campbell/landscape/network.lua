-- Поселения и дороги. Чистая логика поверх готовой географии: тот же
-- номер карты сохраняет берег и лес, выбор домов не расходует их генератор.
-- У дороги общая сторона соседей и настоящий граф. Рисунок сглаживает
-- колею, не меняя ни развилок, ни концов моста.
local rng=require('rng').random
local M={}
local routes=require 'landscape.routes'
local abs,min,max,sqrt=math.abs,math.min,math.max,math.sqrt
local function gap(a,b)
 return sqrt((a.u-b.u)^2+(a.v-b.v)^2)
end
local function nextTo(n,f)
 for _,v in ipairs(n.adj) do if f(v) then return true end end
end
local function rock(n) return n.kind=='mountain' or n.kind=='snow' end
local function clear(n)
 return n and not n.flow and n.kind~='water' and not n.ocean and
        not rock(n) and n.kind~='ash' and not n.reserved
end
local function meadow(n)
 return clear(n) and not n.neck and not n.pass and n.fen<.26 and n.lake<.22
end

-- Мост занимает один гекс реки. Противоположные съезды должны быть
-- сухими. Направление настила выбираем по касательной русла, иначе на
-- излучине мост может тянуться вдоль одного и того же берега.
local function crossings(b)
 local ways={}
 for i=3,#b.path-2 do
  local n=b.path[i]
  if n.lake<.26 and n~=b.fork and n.inland>=2 and not n.reserved then
   local p,q=b.path[i-1],b.path[i+1]
   local dx,dy=q.u-p.u,q.v-p.v
   for d=1,3 do
    local a,c=n.adj[d],n.adj[d+3]
    if clear(a) and clear(c) and a.lake<.32 and c.lake<.32 then
     local skew=abs(dx*(a.u-n.u)+dy*(a.v-n.v))/gap(p,q)
     if skew<.58 then
      local cost=skew*3+abs(i/#b.path-.49)*3+n.fen*3+a.rock+c.rock+n.noise*.75
      if a.inland<2 or c.inland<2 then cost=cost+3 end
      if nextTo(n,function(v) return v.flow and v~=p and v~=q end) then cost=cost+5 end
      ways[#ways+1]={a=a,c=c,cell=n,cost=cost}
     end
    end
   end
  end
 end
 table.sort(ways,function(a,b) return a.cost<b.cost end)
 return ways
end

-- Поиск от нескольких источников. В лесу приходится расчищать просеку,
-- в топи класть гать. Перевал годится для повозки, вершина непроходима.
-- used — уже построенная часть сети, её можно удешевить для подъездов
-- или удорожить для поиска обходного пути между двумя сёлами.
local function search(starts,used,target,limit)
 -- Соседей всего шесть, цены близки. Очередь повторно открывает лишь
 -- те клетки, к которым позже нашёлся более дешёвый путь. Не нужно
 -- каждый раз просматривать всю границу и сдвигать её хвост.
 local open,dist,prev,queued={},{},{},{}
 local cap=limit or math.huge
 for _,v in ipairs(starts) do open[#open+1]=v dist[v]=0 queued[v]=true end
 local i=1
 while open[i] do
  local n=open[i] queued[n]=nil i=i+1
  for _,v in ipairs(n.adj) do
   if v.fare or v.bridge and (n==v.bridge.a or n==v.bridge.c) then
    if not n.bridge or v==n.bridge.a or v==n.bridge.c then
     local weight=(v.fare or 1.7)*(v.road and used or 1)
     local score=dist[n]+weight
     -- Когда нужен один выход, нет смысла обходить весь материк:
     -- после первой находки оставляем в поиске только более дешёвые пути.
     if score<cap and (not dist[v] or score<dist[v]) then
      if target==v then cap=score end
      if not queued[v] then open[#open+1]=v queued[v]=true end
      dist[v],prev[v]=score,n
     end
    end
   end
  end
 end
 return dist,prev
end

local function join(b,a,c,highway)
 for d,v in ipairs(a.adj) do
  if v==c then
   local e=a.sides[d]
   if not e.road then
    a.road=a.road or {} c.road=c.road or {}
    a.road[#a.road+1]=c c.road[#c.road+1]=a
    e.road={a=a,c=c}
    b.roads[#b.roads+1]=e.road
   end
   if highway then e.road.highway=true end
   return
  end
 end
 error('Разрыв тракта')
end
local function connect(b,v,prev,highway)
 while prev[v] do
  join(b,v,prev[v],highway)
  v=prev[v]
 end
end
local function available(n)
 return n.fare and meadow(n) and not n.site and not n.glade and n.rock<.39 and n.scorch<.58
end
-- Проекция сплющена, поэтому зазор вдоль вертикали проверяем отдельно.
local function space(b,n)
 local near=99
 for _,m in ipairs(b.landmarks) do
  local d=gap(n,m.cell)
  near=min(near,d+1)
  if abs(n.x-m.cell.x)<145 and abs(n.y-m.cell.y)<152 then return 0 end
 end
 for _,s in ipairs(b.places) do
  local d=gap(n,s.cell)
  if s.kind=='capital' then d=d-1 end
  near=min(near,d)
 end
 return near
end
local function add(b,n,kind)
 local v={cell=n,kind=kind,variant=b.roll(1000000)}
 b.places[#b.places+1]=v n.site=v
 return v
end
local function ground(n)
 return n.forest*2.1+n.rock*3+n.upland*1.1+n.plain*.7+n.fen*4
end
local function choose(b,kind,dist)
 local best,rank,sea=nil,-math.huge,nil
 for _,n in ipairs(b.cells) do
  if dist[n] and available(n) and (kind=='fish' or n.inland>=2) then
   local open=space(b,n)
   local coast
   local s=b.roll(1000)*.002-ground(n)
   if kind=='capital' then
    if n.inland<3 or n.y<560 or open<3.5 or n.distance<2 then s=nil
    else
     s=s-.32*sqrt(n.u^2+n.v^2)-.47*abs(dist[n]-5)
     for _,v in ipairs(n.adj) do
      if not meadow(v) then s=s-4 else s=s+.4-.17*ground(v) end
     end
    end
   elseif kind=='mine' then
    if open<2.6 or (not nextTo(n,rock) and n.upland<.37) then s=nil
    elseif not nextTo(n,rock) then s=s-14+n.upland
    else
     for d,v in ipairs(n.adj) do
      if rock(v) then s=s+(d>=5 and 3 or (d==2 or d==3) and -2 or .5) end
     end
     s=s+3*n.rock+min(open,6)*.35-(open<3.25 and 8 or 0)
    end
   elseif kind=='fish' then
    if n.inland~=1 or n.coast<.27 or open<4.3 or n.y<510 then s=nil
    else
     local q=-100
     for d,v in ipairs(n.adj) do
      if v.ocean then
       local score=(d>=5 and -5 or (d==1 or d==4) and 1 or 1.3)-v.coast
       if score>q then q,coast=score,v end
      end
     end
     s=s+q+min(open,10)*.38+min(n.coast,.7)*2
     if n.cape then s=s+3 end
    end
   elseif kind=='village' then
    if n.distance<2 or open<4.25 then s=nil
    else
     s=s+min(open,10)*.65-abs(n.inland-4)*.22
     for _,v in ipairs(n.adj) do if meadow(v) then s=s+.35 end end
    end
   end
   if s and s>rank then best,rank,sea=n,s,coast end
  end
 end
 if best then
  local v=add(b,best,kind) v.sea=sea
  return v
 end
end

-- Один тракт пересекает реку. Присоединяем ближние места в первую
-- очередь: дальние получают общие отрезки, а не собственный луч из
-- столицы. Для каждого нового посёлка ищем ближайший выход на тракт.
local function spine(b,cross,prices)
 join(b,cross.a,cross.cell,true) join(b,cross.cell,cross.c,true)
 local order={}
 for _,s in ipairs(b.places) do order[#order+1]=s end
 table.sort(order,function(a,c)
  local x,y=prices[a.cell],prices[c.cell]
  return x<y or x==y and a.cell.id<c.cell.id
 end)
 for _,s in ipairs(order) do
  if not s.cell.road then
   local settled={}
   for _,n in ipairs(b.cells) do if n.road then settled[#settled+1]=n end end
   local _,prev=search(settled,1,s.cell)
   connect(b,s.cell,prev,s.kind=='capital' or s.kind=='village')
  end
 end
end
local function along(start)
 local route,d={start},{[start]=0}
 local i=1
 while route[i] do
  local u=route[i]
  for _,v in ipairs(u.road) do
   if not d[v] then route[#route+1]=v d[v]=d[u]+1 end
  end
  i=i+1
 end
 return d
end

-- Сравниваем обход по готовой дороге с ценой перемычки. На втором
-- берегу избегаем сдвоенных мостов, разводим переправы по течению.
local function links(b,ways)
 local via=b.bridges[1]
 local orig,goal,extra,best=nil,nil,nil,0
 local roads={}
 for _,n in ipairs(b.cells) do if n.road then roads[#roads+1]=n end end
 local d,prev=search(roads,1)
 for _,v in ipairs(ways) do
  if gap(v.cell,via.cell)>4.5 and v.cost<5 and d[v.a] and d[v.c] then
   local a,c=v.a,v.c
   while prev[a] do a=prev[a] end
   while prev[c] do c=prev[c] end
   local saved=along(a)[c]-(d[v.a]+d[v.c]+2)*.85-v.cost*.55
   if saved>best then best,extra=saved,v end
  end
 end
 if extra and best>2 then
  b.bridges[2]=extra extra.cell.bridge=extra
  connect(b,extra.a,prev,false) connect(b,extra.c,prev,false)
  join(b,extra.a,extra.cell) join(b,extra.cell,extra.c)
 end
 -- Дополнительный просёлок даёт хотя бы один путь в обход центральной
 -- развилки. Короткие треугольники и «параллельный рельс» исключаем.
 for _=1,2 do
  orig,goal,best=nil,nil,-math.huge
  for i,s in ipairs(b.places) do
   local old=along(s.cell)
   local cost,back=search({s.cell},1.08,nil,17)
   for j=i+1,#b.places do
    local t=b.places[j].cell
    local gain=cost[t] and old[t]-cost[t]*.75
    if gain and gain>best and old[t]>=10 then
     local n,spare,near=t,0,0
     while back[n] do
      if not n.road then
       spare=spare+1
       if nextTo(n,function(z) return z.road end) then near=near+1 end
      end
      n=back[n]
     end
     if spare>=4 and near<=spare*.55 then
      orig,goal,best=back,t,gain
     end
    end
   end
  end
  if goal and best>1.65 then connect(b,goal,orig) else break end
 end
end
-- Если деревни всё ещё связаны деревом, ищем проход через соседнюю
-- долину. Выгоднее всего соединить точки, до которых сейчас приходится
-- ехать в объезд. Новый путь не должен прилипать к существующей дороге.
local function bypass(b,secondary)
 local old=along(b.capital.cell)
 local nodes=0
 for _,n in ipairs(b.cells) do if old[n] then nodes=nodes+1 end end
 if #b.roads>=nodes then return end
 local back,score=nil,-math.huge
 for _,s in ipairs(b.places) do
  local root=s.cell
  local steps=along(root)
  local queue,prev,dist={root},{},{[root]=0}
  local i=1
  while queue[i] do
   local v=queue[i]
   if dist[v]<(secondary and 18 or 14) then
    for _,n in ipairs(v.adj) do
     if n.fare and not dist[n] and not n.site then
      if n.road then
       local benefit=steps[n]-dist[v]*.68
       if dist[v]>=5 and steps[n]>=(secondary and 7 or 9)
         and benefit>score and #n.road<=2 then
        local path,u={n,v},v
        while prev[u] do u=prev[u] path[#path+1]=u end
        back,score=path,benefit
       end
      elseif n.fare<(secondary and 3.4 or 2.45) and n.inland>(secondary and 0 or 1) then
       local crowded=nextTo(n,function(a) return a.road end)
       if not crowded or v==root or (secondary and dist[v]>=3) or dist[v]>=4 and
           nextTo(n,function(a) return a.road and steps[a]>=9 end) then
        queue[#queue+1]=n prev[n]=v dist[n]=dist[v]+1
       end
      end
     end
    end
   end
   i=i+1
  end
 end
 if back and (score>0 or secondary) then
  for j=2,#back do join(b,back[j-1],back[j]) end
 elseif not secondary then
  -- У тесной бухты второстепенная тропа может идти у самой воды.
  bypass(b,true)
 end
end

-- Трактир нужен на длинном перегоне или развилке. Ищем уже
-- существующую дорогу и оставляем место под вывеску перед домом.
local function inn(b,through)
 local best,top=nil,-math.huge
 for _,n in ipairs(b.cells) do
  if n.road and (not through or #n.road==2) and not n.site and not n.bridge and clear(n) and n.fen<.33 and not n.neck then
   local r=space(b,n)
   local score=min(6,r)+n.noise-.7*ground(n)
   if #n.road>=3 then score=score+2.4 end
   if r>=2.75 and n.inland>1 and score>top then best,top=n,score end
  end
 end
 if best then return add(b,best,'inn') end
end
-- Ближние угодья имеют хозяина. Не допускаем дорогу или реку под
-- пашней. Ветровое колесо оставляем на одной-двух открытых делянках.
local function fields(b,wide)
 local mills=0
 for _,s in ipairs(b.places) do
  if s.kind=='village' or s.kind=='capital' then
   local best,top=nil,-math.huge
   for _,n in ipairs(b.cells) do
    local d=gap(n,s.cell)
    if d>=2 and d<=(wide and 6 or 3.7) and n.inland>=2 and available(n) and not n.road
        and n.distance>=2 and n.forest<(wide and .52 or .36) and n.upland<.54 and n.lake<.09 and
        not nextTo(n,function(v) return v.road or not meadow(v) end) then
     local score=2*n.noise-ground(n)-d*.65
     local space=true
     for _,other in ipairs(b.places) do
      local a=other.cell
      if abs(a.x-n.x)<(other.kind=='capital' and 193 or 153)
       and abs(a.y-n.y)<(other.kind=='farm' and 82 or 110) then space=false break end
     end
     if space and score>top then best,top=n,score end
    end
   end
   if best then
    local v=add(b,best,'farm')
    v.owner=s
    if mills==0 or mills==1 and b.roll(3)==1 then v.mill=true mills=mills+1 end
   end
  end
 end
end

-- Подъезды к полям не являются развилками для путешественника.
-- До ближайшей дороги ведёт лёгкая тележная колея без настила.
local function lanes(b)
 local function walk(s)
  local q,prev={s.cell},{[s.cell]=s.cell}
  local i=1
  while q[i] do
   local n=q[i]
   if n.road then
    local path={n}
    while n~=s.cell do n=prev[n] path[#path+1]=n end
    return path
   end
   for _,v in ipairs(n.adj) do
    if v.fare and not prev[v] and (not v.site or v.road) and v.fen<.31 then
     prev[v]=n q[#q+1]=v
    end
   end
   i=i+1
  end
 end
 -- Через заболоченную петлю или изолированный мыс дорожку не тянем.
 -- Угодья, до которых нельзя добраться за несколько шагов, пропускаем.
 local hasMill=false
 local first
 for i=#b.places,1,-1 do
  local v=b.places[i]
  if v.kind=='farm' then
   v.lane=walk(v)
   if not v.lane or #v.lane>6 then
    table.remove(b.places,i) v.cell.site=nil
   else
    first=v
    if v.mill then hasMill=true end
   end
  end
 end
 if first and not hasMill then first.mill=true end
 return first~=nil
end

function M.place(b)
 b.roll=rng(b.seed,785)
 b.places,b.roads,b.bridges={},{},{}
 for _,v in ipairs(b.landmarks) do v.cell.reserved=true end
 for _,n in ipairs(b.cells) do
  if clear(n) and n.lake<.49 then
   n.fare=1+.84*n.forest+.25*n.plain+.28*n.noise+n.rock*1.6+3.6*n.fen
    +(n.kind=='marsh' and 3 or 0)+(n.inland==1 and .48 or 0)
   if n.pass then n.fare=1.24 end
  end
 end
 local ways=crossings(b)
 for i=#ways,1,-1 do
  if not ways[i].a.fare or not ways[i].c.fare then table.remove(ways,i) end
 end
 -- Сухой берег может быть тупиком между двумя рукавами. Оцениваем
 -- фактический охват с обоих концов, а не только ширину реки.
 local best,via,prices=-math.huge
 for _,cross in ipairs(ways) do
  cross.cell.bridge=cross
  local reach,parent=search({cross.cell},1)
  cross.cell.bridge=nil
  local a,c=0,0
  for _,n in ipairs(b.cells) do
   if reach[n] and available(n) and n.inland>=2 then
    local v=n
    while parent[v]~=cross.cell do v=parent[v] end
    if v==cross.a then a=a+1 else c=c+1 end
   end
  end
  local rating=min(a,c,22)+min(220,a+c)*.15-cross.cost
  if rating>best then best,via,prices=rating,cross,reach end
  if a+c>219 and min(a,c)>=22 then break end
 end
 if not via then return false end
 b.bridges[1]=via via.cell.bridge=via
 b.capital=choose(b,'capital',prices)
 if not b.capital then return false end
 if not choose(b,'mine',prices) or not choose(b,'fish',prices) then return false end
 for i=1,2+b.roll(2) do choose(b,'village',prices) end
 if b.roll(2)==1 then choose(b,'fish',prices) end
 spine(b,via,prices)
 links(b,ways)
 -- Если все основные места оказались с одной стороны, на дальнем
 -- берегу нужна цель. Ищем ближайшую доступную деревню за переправой.
 for _,root in ipairs{via.a,via.c} do
  if #root.road==1 and not root.site then
   local _,prev=search({root},8)
   local choice,top=nil,-math.huge
   for _,n in ipairs(b.cells) do
    if prev[n] and available(n) and not n.road and n.inland>1 and space(b,n)>2.6 then
     local v,steps=n,0
     while prev[v] and not v.road do v=prev[v] steps=steps+1 end
     local score=-ground(n)-abs(steps-4)
     if v==root and score>top then choice,top=n,score end
    end
   end
   if choice then
    connect(b,choice,prev,true) add(b,choice,'village')
   else add(b,root,'inn') end
  end
 end
 bypass(b)
 if not inn(b) then return false end
 if #b.roads>65 then inn(b) end
 if not routes.extend(b,join) then return false end
 -- На редкой сети добавляем отдых на перегоне, но не размещаем
 -- трактиры вплотную. Когда места не хватило, лучше сменить рельеф.
 local nodes=routes.nodes(b)
 local inns=0
 for _,v in ipairs(b.places) do if v.kind=='inn' then inns=inns+1 end end
 if nodes>17 or 12-nodes+inns>3 then return false end
 for i=nodes+1,12 do
  if not inn(b,true) then return false end
 end
 fields(b)
 if b.places[#b.places].kind~='farm' then fields(b,true) end
 if b.places[#b.places].kind~='farm' then return false end
 local style=b.roll(3)
 for _,s in ipairs(b.places) do
  if s.kind=='village' then s.style=style style=style%3+1 end
 end
 if not lanes(b) then return false end
 b.roll=nil
 return true
end
return M
