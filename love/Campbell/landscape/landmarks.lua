-- Естественные ориентиры выбираем после рельефа. Вход — готовый мир,
-- выход — b.landmarks. Ячейки и поток случайных чисел географии не меняем.
-- Карта может быть прочитана в LuaJIT, без окна и графических библиотек.
local random=require('rng').random
local abs=math.abs
local M={}

local function free(n)
 return not (n.pass or n.neck or n.glade or n.valley or n.ocean)
end

-- Предпочитаем опушку для дерева, сухой луг для одинокой скалы,
-- предгорья для расщелины и горячей воды. На широких подушках
-- из камня или пепла тёмные силуэты терялись бы рядом с вершинами.
local function suitability(n,kind)
 if n.kind~='field' and n.kind~='hill' and n.kind~='forest' then return end
 if n.flow or n.inland<2 or n.lake>.24 or n.fen>.23 then return end
 local score=0
 if kind=='ancient' then
  if n.kind~='forest' or n.y<505 then return end
  score=1.2-abs(n.forest-.52)*2-n.scorch-n.upland*.6
 elseif kind=='spire' then
  if n.kind=='forest' or n.y<505 then return end
  score=1.3-n.upland-n.forest-.1*abs(n.inland-3)
 elseif kind=='gorge' then
  if n.upland<.30 or n.kind=='forest' then return end
  score=n.upland+1.2*n.rock-n.scorch
 elseif kind=='spring' then
  if n.kind=='forest' then return end
  score=1-abs(n.upland-.39)+.48*n.scorch-.5*n.plain
 end
 for d=1,6 do
  local m=n.adj[d]
  if not free(m) then score=score-.7 end
  if m.y>n.y and m.rock>.52 then score=score-1.4 end
  if m.flow or m.kind=='water' then score=score-.6 end
 end
 return score
end

-- На гексах стороны равны. В проекции вертикаль сжата примерно вдвое.
-- Помимо четырёх шагов по земле проверяем зазор между силуэтами.
local function apart(n,others)
 for _,item in ipairs(others) do
  local m=item.cell
  if (n.u-m.u)^2+(n.v-m.v)^2<16 or
     (abs(n.x-m.x)<160 and abs(n.y-m.y)<215) then return false end
 end
 return true
end

function M.place(b)
 local rng=random(b.seed,563)
 local kinds={'ancient','spire','spring','falls','gorge'}
 local result={}
 local wanted=1+rng(3)
 for i=#kinds,2,-1 do
  local j=rng(i)
  kinds[i],kinds[j]=kinds[j],kinds[i]
 end
 for _,kind in ipairs(kinds) do
  local best,score=nil,-math.huge
  if kind=='falls' then
   -- Начало потока — единственная точка, где струя может выйти из
   -- скалы. Если река уходит за склон, каскад закрыл бы её русло.
   local n=b.path[1]
   if free(n) and apart(n,result) and b.path[2].y>=n.y and n.y>480 then best=n end
  else
   for _,n in ipairs(b.cells) do
    if free(n) and apart(n,result) then
     local value=suitability(n,kind)
     if value then
      value=value+rng(1000)*.001
      if value>score then best,score=n,value end
     end
    end
   end
  end
  if best then
   result[#result+1]={cell=best,kind=kind,variant=rng(65535)}
   if #result>=wanted then break end
  end
 end
 b.landmarks=result
 return result
end
return M
