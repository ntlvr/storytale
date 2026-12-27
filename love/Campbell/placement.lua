-- Правки рукописи на карте из landscape/world.lua. Эти проверки общие
-- для настоящего хода, подсветки гексов и безоконного повтора. При
-- наведении создаются только таблицы предполагаемой расстановки.
local Slots=require 'landscape.slots'
local M={}
local function copy(t)
 local out={}
 for i,k in pairs(t) do out[i]=k end
 return out
end
local function index(list,n)
 for i,v in ipairs(list) do if v==n then return i end end
end

function M.link(s)
 s.graph,s.spurs=Slots.connect(s.board,s.places,s.flags,s.at,s.state=='walk' and s.to)
 s.revision=(s.revision or 0)+1
end

-- Доступность — свойство земли и проложенной дороги. Наличие поселения
-- не заменяет событие и не расходует запас. Деревню героя не трогаем.
function M.change(s,a,preview)
 local op,n,k=a.op,a.node,a.kind
 local cell=s.board.cells[n]
 if not cell or s.state=='return' or s.state=='done' or s.visited[n] or n==s.home or n==s.boss then
  return false,'locked'
 end
 if not cell.buildable then return false,'terrain' end
 local places,flags=copy(s.places),copy(s.flags)
 local mark,old=index(flags,n),places[n]
 local call=s.call
 if op=='flag' or op=='remove' and mark then
  if mark then table.remove(flags,mark)
  else
   if not call or n==call then return false,'anchors' end
   if s.spent+#flags>=s.limit then return false,'limit' end
   flags[#flags+1]=n
  end
 elseif op=='remove' then
  if not old then return false,'empty' end
  if n==call then
   if s.state~='build' then return false,'locked' end
   call=nil
  end
  places[n]=nil
 elseif op=='put' then
  local spot=s.p.places[k]
  if not spot or not index(s.p.order,k) or k=='flag' or k=='erase' then return false,'unknown' end
  if spot.unlock and s.input.skills.creative<spot.unlock then return false,'creative' end
  if spot.role then
   if spot.role~='call' or s.state~='build' then return false,'locked' end
   if mark then return false,'anchors' end
   if call then places[call]=nil end
   call=n
  elseif call==n then return false,'occupied' end
  if spot.friend then
   for i,t in pairs(places) do if t==k and i~=n then return false,'unique' end end
  end
  places[n]=k
 else return false,'unknown' end
 local used=0
 for _,t in pairs(places) do if not s.p.places[t].role then used=used+1 end end
 if used>s.p.budget then return false,'stock' end
 if preview then return true end
 s.call,s.places,s.flags,s.used=call,places,flags,used
 M.link(s)
 return true
end
return M
