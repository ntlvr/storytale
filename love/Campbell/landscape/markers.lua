-- Подвижный слой размещения. Ввод проверяет расстояние в той же
-- проекции, что и рисунок. На готовом поселении событие отмечается
-- маленьким знаком, а сам дом остаётся на неподвижном холсте.
local T=require 'landscape.tracks'
local Token=require 'landscape.tokens'
local A=require 'paint'
local g=love.graphics
local M={}
local function pin(n)
 local v=n.site
 if v then return v.x,v.y-37 end
 return n.px,n.py
end
function M.hit(s,x,y,selected)
 local id,dist=nil,math.huge
 for _,n in ipairs(s.board.slots) do
  local u,v=pin(n)
  local dy=y-v
  local d=((x-u)/40)^2+(dy/24)^2
  if n.site then d=math.min(d,((x-n.site.x)/47)^2+((y-n.site.y+12)/30)^2) end
  if s.places[n.id] and not selected then d=math.min(d,((x-u)/31)^2+((dy+28)/30)^2) end
  if d<dist and d<1.29 then id,dist=n.id,d end
 end
 return id
end

local function outline(n,hot)
 local x,y=pin(n)
 local a={x,y-21,x+35,y-10,x+35,y+10,x,y+21,x-35,y+10,x-35,y-10}
 A.c(hot and 0xffdd65 or 0x62eaca,hot and .61 or .23)
 g.polygon('fill',a)
 g.setLineWidth(hot and 4 or 1.6)
 A.c(hot and 0xfff4aa or 0xd2ffdc,hot and 1 or .87)
 g.polygon('line',a)
end

function M.draw(v)
 local s,t=v.s,v.time
 for _,edge in ipairs(s.spurs) do T.trail(edge[1].branchPath,v.map.paper) end
 if v.pick and v.hover and v.valid and v.valid[v.hover] then
  local n=s.board.cells[v.hover]
  while n.parent do T.trail(n.branchPath,v.map.paper) n=n.parent end
 end
 for _,n in ipairs(s.board.slots) do
  local k=s.places[n.id]
  if k and not s.consumed[n.id] then
   local x,y=pin(n)
   g.setColor(1,1,1)
   Token.draw(v.tokens,k,x,y,1,t,n.site~=nil)
  end
 end
 for j,i in ipairs(s.flags) do
  local n=s.board.cells[i]
  local x,y=pin(n)
  if s.places[i] then x=x+27 end
  g.setColor(1,1,1)
  Token.draw(v.tokens,'flag',x,y,.92,t)
  A.oval(0x481921,x+10,y-48,12,12)
  A.txt(j,x+10,y-48,19,0xffedaf,.5,'bold')
 end
 if v.pick and v.valid then
  for _,n in ipairs(s.board.slots) do
   if v.valid[n.id] then outline(n,n.id==v.hover) end
  end
 end
end
return M
