-- Готовые дороги принадлежат материку. Ответвления к местам принадлежат
-- рукописи. Удаление места заново собирает только списки соседей, поэтому
-- общий путь к двум событиям не исчезает, пока нужен второму.
local M={}
local allow={village=true,inn=true,mine=true,fish=true}
local function dry(n)
 return n and n.fare and not n.flow and not n.reserved and not n.site
    and n.kind~='marsh' and n.lake<.26 and n.fen<.24 and n.coast>.21
end
local function near(a,b,w,h)
 return math.abs(a.x-b.x)<w and math.abs(a.y-b.y)<h
end
local function free(b,n)
 if n==b.home or n==b.lair or n.bridge then return false end
 if n.site then return allow[n.site.kind] end
 if not dry(n) or near(n,b.lair,145,104) then return false end
 for _,m in ipairs(b.landmarks) do
  if near(n,m.cell,101,86) then return false end
 end
 for _,s in ipairs(b.places) do
  local w=s.kind=='capital' and 149 or s.kind=='inn' and 82 or 114
  local h=s.kind=='capital' and 135 or 76
  if near(n,s.cell,w,h) then return false end
 end
 return true
end

-- Поиск одновременно от всех сухих отрезков сети. Глубина волны
-- равна настоящей длине тропы, через озеро или хребет не прыгаем.
-- Логово до развязки закрыто. Участки за ним не предлагаем.
function M.prepare(b)
 local q={b.home}
 local i=1
 b.home.depth=0
 while q[i] do
  local n=q[i]
  for _,v in ipairs(n.road) do
   if v~=b.lair and not v.depth then q[#q+1]=v v.depth=0 end
  end
  i=i+1
 end
 i=1
 while q[i] do
  local n=q[i]
  if not n.bridge and n.depth<4 then
   for _,v in ipairs(n.adj) do
    if not v.depth and not v.road and dry(v) then
     v.depth=n.depth+1 v.parent=n q[#q+1]=v
    end
   end
  end
  i=i+1
 end
 local freeCount=0
 b.slots={}
 for _,n in ipairs(b.cells) do
  if n.depth and free(b,n) then
   if not n.site then freeCount=freeCount+1 end
   n.buildable=true
   b.slots[#b.slots+1]=n
  end
 end
 return freeCount>=14
end

-- В состоянии партии хранятся только номера клеток. У тропы нет
-- собственного события. Флажок на пустом лугу тоже прокладывает её.
function M.connect(b,places,flags,from,to)
 local graph,paths={},{}
 for _,n in ipairs(b.cells) do
  if n.road then
   local links={}
   for i,c in ipairs(n.road) do links[i]=c.id end
   graph[n.id]=links
  end
 end
 local linked={}
 local function spur(i)
  local n=b.cells[i]
  while n and n.parent and not linked[n] do
   linked[n]=true
   local v=n.parent
   local a,c=n.id,v.id
   paths[#paths+1]={n,v}
   graph[a]=graph[a] or {} graph[c]=graph[c] or {}
   table.insert(graph[a],c) table.insert(graph[c],a)
   n=v
  end
 end
 -- Номер клетки задаёт устойчивый порядок даже при общей тропе.
 for _,n in ipairs(b.slots) do if places[n.id] then spur(n.id) end end
 for _,n in ipairs(flags) do spur(n) end
 -- При снятии флажка из-под ног сохраняется возможность выйти к дороге.
 if from then spur(from) end
 if to then spur(to) end
 return graph,paths
end

-- Путь в обе стороны, включая начало и конец. Запрещена только
-- преждевременная встреча с боссом. Посещённые гексы проходимы.
function M.path(graph,from,to,blocked)
 if from==to then return {from} end
 local q,prev={from},{[from]=from}
 local i=1
 while q[i] do
  for _,v in ipairs(graph[q[i]] or {}) do
   if not prev[v] and (v~=blocked or v==to) then
    prev[v]=q[i] q[#q+1]=v
    if v==to then
     local path={v}
     while v~=from do v=prev[v] table.insert(path,1,v) end
     return path
    end
   end
  end
  i=i+1
 end
end
return M
