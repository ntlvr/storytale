-- Обжитая карта остаётся тем же кэшем, что в Landscape.bat. Экран
-- добавляет только фигуры, метки и бой. В расчётах камеры и при попадании
-- мыши используются мировые координаты, в которых нарисована колея.
local Scene=require 'landscape.scene'
local Mark=require 'landscape.markers'
local T=require 'landscape.tracks'
local L=require 'landscape.lair'
local Actors=require 'landscape.actors'
local Token=require 'landscape.tokens'
local C,A=require 'camera',require 'paint'
local g=love.graphics
local min,max,abs,sin,pi=math.min,math.max,math.abs,math.sin,math.pi
local M={pos=C.pos}
function M.load(v)
 v.actors=Actors.new() v.fort=L.new()
end
function M.close(v)
 Actors.close(v.actors) L.close(v.fort)
end
function M.hit(v,x,y)
 if x<0 or x>C.width or y<64 or y>C.height then return end
 local u,w=C.world(v,x,y)
 return Mark.hit(v.s,u,w,v.pick)
end

-- Тропа хранится от ответвления к дороге. Для хода от дороги читаем
-- точки в обратном порядке. Через мост идём вдоль его настила.
local function edge(a,b)
 if a.parent==b then return a.branchPath end
 if b.parent==a then
  local arr={}
  for j=#b.branchPath,1,-1 do arr[#arr+1]=b.branchPath[j] end
  return arr
 end
 return T.path(a,b)
end
function M.sync(v)
 local s=v.s
 if v.revision~=s.revision or v.layer~=s then
  Scene.clearings(v.map,s)
  v.revision=s.revision v.layer=s
 end
 if s.state=='walk' or s.state=='return' then
  if v.leg and v.leg.turn==s.turn then return end
  local a,b=s.board.cells[s.at],s.board.cells[s.to]
  local points=edge(a,b)
  v.leg={turn=s.turn,points=points}
  v.dir=b.px>a.px and 1 or -1
 end
end

function M.hero(v)
 local s=v.s
 local n=s.board.cells[s.at or s.home]
 if v.leg and (s.state=='walk' or s.state=='return') then
  local p=v.leg.points
  local i=1+min(.99999,v.progress)*(#p-1)
  local j=math.floor(i)
  local a,c=p[j],p[j+1]
  -- На крутой дуге направление может поменяться до следующего гекса.
  -- Берём касательную на нескольких отсчётах, чтобы не дрожать на пикселе.
  local dx=p[min(#p,j+4)].x-p[max(1,j-4)].x
  if abs(dx)>.6 then v.dir=dx>0 and 1 or -1 end
  local u=i-j
  return a.x+(c.x-a.x)*u,a.y+(c.y-a.y)*u
 end
 return n.px,n.py
end

local function bar(x,y,label,now,total,color)
 local w=math.max(105,A.font(17,'bold'):getWidth(label)+54)
 A.rect(0x110f1e,x-w/2-4,y-25,w+8,42,5,.95)
 A.txt(label..'  '..now,x,y-13,17,0xffefd2,.5,'bold')
 A.rect(0x603536,x-w/2,y+1,w,10,2)
 A.rect(color,x-w/2,y+1,w*now/total,10,2)
end
local function combat(v,x,y)
 local s=v.s
 local f=s.fight
 local dir=v.dir
 local u=v.progress
 local lunge=math.max(0,sin(2*pi*u))
 local counter=math.max(0,-sin(2*pi*u))
 local px=x-dir*(48-33*lunge)
 local qx=x+dir*(54-29*counter)
 if s.friend=='with' then
  Actors.draw(v.actors,'ally',px-dir*41,y-10,dir,v.time,false,0)
 end
 Actors.draw(v.actors,'knight',px,y,dir,v.time,false,lunge,s.sword,s.shield)
 Actors.draw(v.actors,f.enemy,qx,y,-dir,v.time,false,counter)
 if lunge>.84 or counter>.84 then
  for j=1,7 do
   local a=j*5.43+u
   local dx,dy=math.cos(a),sin(a)
   A.line(0xffda75,2,x+dx*7,y-37+dy*7,x+dx*16,y-37+dy*16)
  end
 end
end

-- Рисуем гекс под ногами, чтобы отличать дом от соседних деревень.
local function home(v)
 local s=v.s
 local n=s.board.home
 if s.state=='return' or s.victory then
  if s.ending~='plain' then
   g.setColor(1,1,1)
   Token.draw(v.tokens,s.ending,n.px+56,n.py+12,1.14,v.time)
  end
 end
 local x,y=n.px,n.py-112
 A.plate(x-53,y-16,106,34,false,true)
 A.txt('Дом',x,y,21,0xffe9b4,.5,'bold')
 A.poly(0xffce73,x-8,y+16,x,y+25,x+8,y+16)
end

-- Два хода для листа проверки. На общем участке обе линии видны,
-- поскольку разносим их на три пикселя по высоте.
function M.routes(b)
 g.push('all') g.setLineJoin('bevel')
 for j,path in ipairs(b.paths) do
  for i=2,#path do
   local poly={}
   for _,p in ipairs(edge(path[i-1],path[i])) do
    poly[#poly+1]=p.x poly[#poly+1]=p.y+(j*2-3)*4
   end
   A.c(0x101225,.88) g.setLineWidth(13) g.line(poly)
   A.c(j==1 and 0x58ffec or 0xffbd35)
   g.setLineWidth(8) g.line(poly)
  end
 end
 g.pop()
end
function M.landmarks(v)
 local s=v.s
 local n=s.board.lair
 g.setColor(1,1,1)
 L.draw(v.fort,n.px,n.py,v.time,s.victory~=nil)
 home(v)
end
function M.draw(v)
 local s=v.s
 local x,y=M.hero(v)
 local dx,dy,z=C.matrix(v)
 g.push('all')
 local left,top=g.transformPoint(0,64)
 local right,bottom=g.transformPoint(C.width,C.height)
 g.intersectScissor(left,top,right-left,bottom-top)
 g.push()
 g.translate(dx,dy) g.scale(z)
 v.map.z=v.cam.z
 Scene.surface(v.map)
 Mark.draw(v)
 M.landmarks(v)
 if s.state=='think' and s.plan then
  local n=s.board.cells[s.plan.next]
  -- Только ближайший шаг. Дальнейшие намерения могут измениться.
  local points=edge(s.board.cells[s.at],n)
  for i=6,#points,9 do
   local p=points[i]
   A.oval(0x453222,p.x,p.y,4,3)
   A.oval(0xffef96,p.x,p.y-1,3,2)
  end
 end
 if s.fight then
  A.rect(0x080919,460,252,2450,1390,0,s.fight.boss and .27 or .14)
  combat(v,x,y)
 elseif s.hp>0 then
  local moving=s.state=='walk' or s.state=='return'
  if s.friend=='with' then Actors.draw(v.actors,'ally',x-v.dir*37,y-7,v.dir,v.time,moving,0) end
  Actors.draw(v.actors,'knight',x,y,v.dir,v.time,moving,0,s.sword,s.shield)
 end
 g.pop()
 if s.fight then
  local u,w=C.pos(v,x,y)
  local d=max(76,59*z)*v.dir
  local height=min(796,w+28)
  bar(u-d,height,v.p.name,s.hp,v.p.max,0x5dc4a3)
  bar(u+d,height,v.p.enemies[s.fight.enemy].name,s.foeHp,s.fight.hp,0xe55c47)
 end
 g.pop()
end
return M
