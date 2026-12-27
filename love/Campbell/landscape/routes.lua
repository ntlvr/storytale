-- Две дороги к логову. На входе готовая сеть посёлков, на выходе
-- b.home и b.lair (гексы) и два массива гексов b.paths от дома к логову.
-- Не ставим крепость в b.places. Для карты это конечная точка маршрута,
-- а не поселение на поверхности.
local M={}
local min,max,abs=math.min,math.max,math.abs
local function gap(a,c)
 local q,r=a.q-c.q,a.r-c.r
 return max(abs(q),abs(r),abs(q+r))
end
-- Дороже обычной дороги в лесу, дешевле гати. Вводим цену только
-- теперь: при постройке деревенских улиц через гарь никто не срезает.
local function lairs(b)
 local list={}
 for _,n in ipairs(b.cells) do
  if n.kind=='ash' then
   n.fare=2.65+n.ash*.55
   local count=0
   for _,v in ipairs(n.adj) do if v.kind=='ash' then count=count+1 end end
   list[#list+1]={cell=n,count=count,score=count+n.noise*.25+min(n.inland,3)*.2}
  end
 end
 table.sort(list,function(a,c)
  return a.score>c.score or a.score==c.score and a.cell.id<c.cell.id
 end)
 return list
end

-- Обход от дома по готовой сети. Цены уже не нужны, считаем шаги
-- героя. Для каждой возможной точки присоединения будет ровно одна
-- кратчайшая дорога из каждой деревни. Их общая часть — общий префикс.
local function village(root)
 local depth,parent,queue={[root]=0},{},{root}
 local i=1
 while queue[i] do
  local n=queue[i]
  for _,v in ipairs(n.road) do
   if not depth[v] then
    depth[v]=depth[n]+1 parent[v]=n queue[#queue+1]=v
   end
  end
  i=i+1
 end
 return {root=root,depth=depth,parent=parent}
end

local function common(h,a,c)
 local d,p=h.depth,h.parent
 while d[a]>d[c] do a=p[a] end
 while d[c]>d[a] do c=p[c] end
 while a~=c do a=p[a] c=p[c] end
 -- Корень дерева и точка встречи у логова тоже входят в пересечение.
 return d[a]+2
end

-- Из логова растим дерево до первого касания существующих дорог.
-- Только свободные гексы с ценой прохода. Чуть дороже тянуть тропинку
-- вдоль чужой дороги. При повторном поиске уже выбранная ветка закрыта.
local function arms(root,blocked)
 local q,queued,dist,prev={root},{},{[root]=0},{}
 local first,steps,ends={},{[root]=0},{}
 local i=1
 while q[i] do
  local n=q[i]
  queued[n]=nil
  for _,v in ipairs(n.adj) do
   if v.fare and not blocked[v] then
    local cost=dist[n]+v.fare
    if not v.road and v.nearRoad then cost=cost+1.4 end
    if not dist[v] or cost<dist[v] then
     if v.road then
      if not dist[v] then ends[#ends+1]=v end
     elseif not queued[v] then
      q[#q+1]=v queued[v]=true
     end
     steps[v]=steps[n]+1
     prev[v],dist[v]=n,cost
     first[v]=first[n] or v
    end
   end
  end
  i=i+1
 end
 local paths={}
 for _,v in ipairs(ends) do
  local path={v}
  local u=v
  while prev[u] do u=prev[u] path[#path+1]=u end
  paths[#paths+1]={head=v,entry=first[v],steps=steps[v],path=path,cost=dist[v]}
 end
 table.sort(paths,function(a,c)
  return a.cost<c.cost or a.cost==c.cost and a.head.id<c.head.id
 end)
 return paths
end

-- Нужны две разные точки присоединения. Оба пути проверяем с запасом:
-- 14–34 перехода означают 15–35 гексов с учётом начала и конца.
local function assess(best,left,right,homes,budget)
 local a,c=left.head,right.head
 if left.entry==right.entry or gap(a,c)<4 then return best end
 local extra=0
 if not a.site and #a.road==2 then extra=extra+1 end
 if not c.site and #c.road==2 then extra=extra+1 end
 if extra>budget then return best end
 for _,h in ipairs(homes) do
  local l=h.depth[a]+left.steps
  local r=h.depth[c]+right.steps
  local short,long=min(l,r),max(l,r)
  if short>=14 and long<=34 then
   local overlap=common(h,a,c)
   if 2*overlap<=short+1 then
    local spread=(left.entry.u-right.entry.u)^2+(left.entry.v-right.entry.v)^2
    -- Предпочитаем разные стороны света, раннюю развилку и короткие
    -- подъезды к тракту. Не выпрямляем старые дороги до логова.
    local score=spread*1.9+min(10,gap(a,c))*.8-overlap*.91
      -(left.cost+right.cost)*.63-abs(22-short)*.44-(long-short)*.37
    if not best or score>best.score then best={score=score,left=left,right=right,home=h} end
   end
  end
 end
 return best
end
local function pair(root,homes,budget)
 local list=arms(root,{})
 if #list<2 then return end
 local best
 for i=1,#list-1 do
  for j=i+1,#list do best=assess(best,list[i],list[j],homes,budget) end
 end
 if best then return best end
 -- Две кратчайшие ветки иногда начинаются в одну сторону. Закрываем
 -- ближнюю ветку и разрешаем второй обогнуть её, сохраняя общий конец.
 for i=1,min(3,#list) do
  local a=list[i]
  local blocked={}
  for _,v in ipairs(a.path) do blocked[v]=true end
  local alt=arms(root,blocked)
  for _,c in ipairs(alt) do best=assess(best,a,c,homes,budget) end
  if best then return best end
 end
end
local function build(b,join,h,arm)
 local route={arm.head}
 local n=arm.head
 while h.parent[n] do
  n=h.parent[n] table.insert(route,1,n)
 end
 for i=2,#arm.path do
  local v=arm.path[i]
  join(b,arm.path[i-1],v)
  route[#route+1]=v
 end
 return route
end
function M.nodes(b)
 local count=0
 for _,n in ipairs(b.cells) do
  if n.road and (n.site or #n.road>=3) then count=count+1 end
 end
 return count
end
function M.extend(b,join)
 local budget=17-M.nodes(b)
 if budget<0 then return false end
 local homes={}
 for _,s in ipairs(b.places) do
  if s.kind=='village' then homes[#homes+1]=village(s.cell) end
 end
 if #homes<2 then return false end
 -- У существующей сети уже должно быть кольцо. Второе добавят
 -- подходы к логову. Число независимых колец связного графа — E−V+1.
 local used=0
 for _,n in ipairs(b.cells) do if n.road then used=used+1 end end
 if #b.roads<used then return false end
 local list=lairs(b)
 for _,n in ipairs(b.cells) do
  if n.road then for _,v in ipairs(n.adj) do v.nearRoad=true end end
 end
 -- Ставим логово только в самую глубокую часть гари. Если в ней
 -- ни одна точка не даёт два пути, заново собираем карту от зерна.
 for i=1,#list do
  if list[i].count<list[1].count then break end
  local root=list[i].cell
  local p=pair(root,homes,budget)
  if p then
   b.home,b.lair=p.home.root,root
   b.paths={build(b,join,p.home,p.left),build(b,join,p.home,p.right)}
   if #b.paths[1]>#b.paths[2] then b.paths[1],b.paths[2]=b.paths[2],b.paths[1] end
   for _,n in ipairs(b.cells) do n.nearRoad=nil end
   return true
  end
 end
 return false
end
return M
