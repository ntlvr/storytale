-- Все штрихи переводим на целую сетку в самом конце. Масштабирует
-- готовый Canvas только экран. Линию диагональной кладки не сглаживаем.
local g=love.graphics
local A=require 'paint'
local floor=math.floor
local B={ink=0x13131e,brass=0xe5a158,wood=0x56312e,edge=0x8c5140}
local function near(n) return floor(n+.5) end
B.round=near
function B.box(c,x,y,w,h,a)
 A.c(c,a)
 g.rectangle('fill',near(x),near(y),near(w),near(h))
end
function B.line(c,x,y,u,v,w,a)
 A.c(c,a)
 local dx,dy=u-x,v-y
 local n=math.max(1,near(math.max(math.abs(dx),math.abs(dy))))
 local h=floor((w or 1)/2)
 for i=0,n do g.rectangle('fill',near(x+i*dx/n)-h,near(y+i*dy/n)-h,w or 1,w or 1) end
end
function B.oval(c,x,y,w,h,a)
 A.c(c,a)
 h=math.max(1,near(h))
 for j=-h,h do
  local r=near(w*math.sqrt(1-(j/(h+.25))^2))
  g.rectangle('fill',near(x)-r,near(y)+j,r*2+1,1)
 end
end
function B.mix(a,b,t)
 t=math.min(1,math.max(0,t))
 local function part(k)
  local x=floor(a/k)%256
  return near(x+(floor(b/k)%256-x)*t)
 end
 return part(65536)*65536+part(256)*256+part(1)
end
function B.canvas(draw,w,h)
 local c=g.newCanvas(w or 640,h or 360)
 c:setFilter('nearest','nearest')
 g.push('all') g.origin() g.setCanvas(c) g.setLineStyle('rough')
 g.clear(0,0,0,0)
 draw()
 g.pop()
 return c
end
function B.contact(x,y,w)
 B.oval(0x141325,x+w*.19,y+1,w*1.12,w*.28,.29)
 B.oval(0x110e21,x,y,w*.87,w*.15,.61)
end
return B
