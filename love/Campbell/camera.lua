-- Видимая часть стола измеряется в тех же единицах, что и экран StoryTale.
-- Мышь и клавиши задают цель, графика читает фактическую позицию.
-- Никакой зависимости игры от частоты кадра или движения камеры.
local G=require 'landscape.world'
-- Полный макет 2400×1350 умещается между шапкой и полкой без
-- искажения гексов. Внутри камеры координаты отсчитываем от центра.
local C={width=1344,height=820,cx=672,cy=442,base=1.9,far=1,close=6,unit=.56}
local function clamp(x,lo,hi) return math.max(lo,math.min(x,hi)) end
local function limit(x,y,z)
 local w,h=1200*(1-1/z),675*(1-1/z)
 return clamp(x,-w,w),clamp(y,-h,h)
end
local function aim(v,x,y,z)
 local c=v.cam
 c.tz=clamp(z or c.tz,C.far,C.close)
 c.tx,c.ty=limit(x,y,c.tz)
end
function C.matrix(v)
 local c=v.cam
 local k=c.z*C.unit
 return C.cx-(G.width*.5+c.x)*k,C.cy-(G.height*.5+c.y)*k,k
end
function C.pos(v,x,y)
 local dx,dy,z=C.matrix(v)
 return dx+x*z,dy+y*z
end
function C.world(v,x,y)
 local dx,dy,z=C.matrix(v)
 return (x-dx)/z,(y-dy)/z
end
local function point(v,i)
 local n=v.s.board.cells[i]
 return n.px-G.width*.5,n.py-G.height*.5-(i==v.s.boss and 80 or 20)
end
local function snap(c)
 c.x,c.y,c.z=c.tx,c.ty,c.tz
end
function C.load(v)
 local x,y=point(v,v.s.boss)
 v.cam={keys={},intro=0,follow=false,zoom=C.base}
 aim(v,x,y,C.base)
 snap(v.cam)
end
function C.skip(v)
 local c=v.cam
 if c.intro then
  c.intro=nil
  local x,y=point(v,v.s.home)
  aim(v,x,y,C.base) snap(c)
  return true
 end
end
function C.manual(v)
 local c=v.cam
 c.intro=nil c.follow=false c.anchor=nil c.edge=false
end
function C.find(v,x,y,follow)
 C.manual(v)
 local c=v.cam
 c.follow=follow
 c.zoom=math.max(c.tz,1.7)
 aim(v,x-G.width*.5,y-G.height*.5-35,c.zoom)
end
function C.overview(v)
 C.manual(v) v.cam.zoom=1
 aim(v,0,0,1)
end
-- Колесо сохраняет мировую точку под мышью на каждом кадре приближения.
-- У рамки стола ограничение на выезд имеет приоритет над привязкой.
function C.wheel(v,k,x,y)
 C.manual(v)
 local c=v.cam
 x,y=x or C.cx,y or C.cy
 local a,b=C.world(v,x,y)
 c.zoom=clamp(c.tz*k,C.far,C.close)
 a,b=a-G.width*.5,b-G.height*.5
 local dx,dy=(x-C.cx)/C.unit,(y-C.cy)/C.unit
 c.anchor={a,b,dx,dy}
 aim(v,a-dx/c.zoom,b-dy/c.zoom,c.zoom)
end
function C.pan(v,dx,dy)
 local c=v.cam
 C.manual(v)
 aim(v,c.tx+dx/c.tz/C.unit,c.ty+dy/c.tz/C.unit)
end
function C.update(v,dt,hx,hy,big)
 local c=v.cam
 if v.page then return end
 local k=c.keys
 local dx=((k.right or k.d) and 1 or 0)-((k.left or k.a) and 1 or 0)
 local dy=((k.down or k.s) and 1 or 0)-((k.up or k.w) and 1 or 0)
 if c.intro and dx==0 and dy==0 then
  c.intro=c.intro+dt
  local t=clamp((c.intro-.24)/2.15,0,1)
  local ease=t*t*(3-2*t)
  local x,y=point(v,v.s.boss)
  local a,b=point(v,v.s.home)
  -- Проезд за 2,5 с. В середине немного отдаляемся, чтобы увидеть развилки.
  aim(v,x+(a-x)*ease,y+(b-y)*ease,C.base-.46*math.sin(math.pi*t))
  snap(c)
  if c.intro>=2.5 then c.intro=nil end
  return
 end
 -- В обычном режиме только самая кромка окна. Фигурку можно поднести
 -- к любому краю поля, в том числе к стыку с рукописью и полкой.
 local drag=v.drag and v.drag.kind=='piece'
 if (drag or not v.drag) and v.mx>=0 and v.my>=0 and c.edge then
  local margin=drag and 48 or 13
  local function edge(u,w)
   if u<margin then return -1 elseif u>w-margin then return 1 else return 0 end
  end
  dx=dx+edge(v.mx,drag and C.width or 1672)
  if not drag or v.drag.entered then dy=dy+edge(v.my-(drag and 64 or 0),drag and C.height-64 or 941) end
 end
 if (dx~=0 or dy~=0) and c.tz>1 then
  C.pan(v,dx*dt*810,dy*dt*810) c.edge=true
 elseif c.follow and hx then
  local battle=v.s.state=='battle'
  local z=battle and (big and 3.6 or 3) or v.s.state=='return' and 1.55 or c.zoom
  aim(v,hx-G.width*.5,hy-G.height*.5-41,z)
 end
 -- Экспоненциальный доезд. У ручного перетаскивания запаздывание меньше.
 local f=1-math.exp(-dt*(v.drag and 24 or c.follow and 6.8 or 10))
 c.z=c.z+(c.tz-c.z)*f
 if math.abs(c.z-c.tz)<.001 then c.z=c.tz end
 if c.anchor then
  local a=c.anchor
  c.x,c.y=limit(a[1]-a[3]/c.z,a[2]-a[4]/c.z,c.z)
  if c.z==c.tz then c.anchor=nil end
 else
  c.x,c.y=limit(c.x+(c.tx-c.x)*f,c.y+(c.ty-c.y)*f,c.z)
 end
end
return C
