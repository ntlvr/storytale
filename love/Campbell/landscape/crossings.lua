-- Только рельеф. Ищем седловину поперёк фактического хребта, луг
-- за рекой и окно в густом лесу. Дорог и заданного маршрута здесь нет.
local M={}
local function open(n)
 return n and (n.kind=='field' or n.kind=='hill') and not n.flow and not n.neck
end
local function cliff(n)
 return n and (n.kind=='mountain' or n.kind=='snow')
end

function M.pass(b)
 local best,path=-math.huge,nil
 -- С двух сторон нужны выходы на сушу. Перебираем лишь три оси,
 -- обратное направление даёт те же склоны. Предпочитаем понижение
 -- в середине цепи и короткий переход с высокими боковыми стенами.
 for _,n in ipairs(b.cells) do
  if open(n) and n.inland>=2 then
   for d=1,3 do
    local v=n.adj[d]
    if cliff(v) then
     local cut={n}
     local depth,walls=0,0
     while cliff(v) and not v.flow and v~=b.peak and v.inland>=2 and #cut<=9 do
      cut[#cut+1]=v
      depth=depth+v.rock
      local l,r=v.adj[(d+4)%6+1],v.adj[d+1]
      if cliff(l) and cliff(r) then walls=walls+math.min(l.rock,r.rock) end
      v=v.adj[d]
     end
     if #cut>=3 and walls>1 and open(v) and v.inland>=2 then
      local score=walls*2-depth-.2*math.abs(#cut-6)+.6*n.noise
      if score>best then
       cut[#cut+1]=v
       best,path=score,cut
      end
     end
    end
   end
  end
 end
 if not path then return false end
 -- Сохраняем осыпи по сторонам прохода, в центре оставляем траву.
 for i,n in ipairs(path) do
  n.pass=true
  n.opening=.90
  n.kind='hill'
  n.rock=.18+.16*math.sin(math.pi*(i-1)/(#path-1))
  n.plain=.32
 end
 b.pass=path
 return true
end

-- Поляна занимает центр и часть соседних гексов. Её край оставляем
-- густым, с одной стороны просвет под выход из леса.
function M.glade(b)
 local centre,score=nil,-1
 for _,n in ipairs(b.cells) do
  if (open(n) or n.kind=='forest') and n.inland>=3 and n.distance>=2 and not n.pass then
   local count,trees=0,0
   for _,v in ipairs(n.adj) do
    if v.kind=='forest' then count=count+1 trees=trees+v.forest end
   end
   local value=count+trees*.55-n.forest*.6+n.noise*.17
   if count>=4 and value>score then centre,score=n,value end
  end
 end
 if not centre then return false end
 centre.glade=true centre.opening=1 centre.forest=0 centre.kind='field'
 local exit
 for _,v in ipairs(centre.adj) do
  if v.kind=='forest' then
   v.forest=math.max(v.forest,.72)
   if not exit or v.noise<exit.noise then exit=v end
  end
 end
 exit.forest=.33 exit.opening=.53 exit.kind='field'
 b.glade=centre
 return true
end

-- По обе стороны изгиба ищем сухие берега. Выбираем пологую сторону
-- с просторным тылом и оставляем там пойменный луг. Участок за водой
-- должен быть пригоден и для маленького привала, и для целой деревни.
function M.valley(b)
 local best,score=nil,-math.huge
 for j=4,#b.path-3 do
  local n=b.path[j]
  if n.kind~='marsh' and n.lake<.32 then
   for d=1,6 do
    local bank=n.adj[d]
    local far=n.adj[(d+2)%6+1]
    if open(bank) and (open(far) or far.kind=='forest') and not far.flow then
     local centre=bank.adj[d]
     if open(centre) and centre.inland>1 and centre.distance>=2 and not centre.pass then
      local count=0
      for _,v in ipairs(centre.adj) do
       if open(v) and not v.pass then count=count+1 end
      end
      local value=count+1.5*centre.noise-3*centre.rock-2*centre.fen
      if count>=3 and value>score then
       best,score={centre=centre,bank=bank,across=far,river=n},value
      end
     end
    end
   end
  end
 end
 if not best then return false end
 local function lower(v,weight)
  v.plain=v.plain*(1-weight)
  v.opening=math.max(v.opening or 0,weight)
  v.forest=v.forest*(1-weight)
 end
 best.centre.valley=true
 lower(best.centre,1)
 for _,v in ipairs(best.centre.adj) do
  if open(v) and not v.pass then lower(v,.65) end
 end
 b.valley=best
 return true
end

-- Считаем связность по суше без озёр. У мыса дополнительно убираем
-- перешеек из обхода и убеждаемся, что кончик становится недоступен.
function M.connected(b)
 local function dry(n) return n and not n.ocean and n.kind~='water' end
 local function flood(block)
  local q,seen={b.peak},{[b.peak]=true}
  local i=1
  while q[i] do
   for _,v in ipairs(q[i].adj) do
    if v~=block and dry(v) and not seen[v] then
     q[#q+1]=v seen[v]=true
    end
   end
   i=i+1
  end
  return #q,seen
 end
 local count=flood()
 if count~=#b.cells-b.counts.ocean-(b.counts.water or 0) then return false end
 if b.neck then
  if not dry(b.tip) or not dry(b.neck) then return false end
  local _,seen=flood(b.neck)
  if seen[b.tip] then return false end
 end
 return true
end
return M
