-- Проверка масштаба и света до смены генератора. Вход — время сцены.
-- В оперативной памяти остаются только слои, при показе не открываем PNG.
local g=love.graphics
local P,E,W,I,K,B=require 'study.patch',require 'study.earth',require 'study.woods',require 'study.inn',require 'study.knight',require 'study.brush'
local R,N=require 'rng',require 'night'
local S={}
local function floorLayer(b)
 g.push() g.translate(0,-8) g.scale(.53,.51) N.desk() g.pop()
 E.paint(b,R.random(1,8))
 W.shadows(b)
 B.oval(0x130f24,463,150,79,19,.42)
 B.contact(446,155,68)
 B.oval(0x10182c,232,236,39,8,.33)
 I.fences()
end
-- Красный канал — течение, зелёный — безопасная зона для ряби,
-- синий — подвижность концов ветвей, альфа отделяет макет от стола.
local function mask(b)
 local data=love.image.newImageData(640,360)
 local top={}
 for _,t in ipairs(b.trees) do if t.h>20 then
  for y=t.y-t.h-4,t.y do
   local f=(t.y-y)/t.h
   for x=t.x-t.w-5,t.x+t.w+5 do
    local key=y*640+x
    top[key]=math.min(1,math.max(top[key] or 0,f^.87))
   end
  end
 end end
 for k,p in pairs(b.ground) do
  data:setPixel(p.x,p.y,p.water<-2 and .87 or 0,p.water<-5 and 1 or 0,top[k] or 0,1)
 end
 for k,f in pairs(top) do
  if not b.ground[k] then data:setPixel(k%640,math.floor(k/640),0,0,f,1) end
 end
 local img=g.newImage(data) img:setFilter('nearest','nearest')
 return img
end
function S.open()
 local b=P.new()
 E.layout(b) W.plant(b,R.random(1,22))
 local knight=K.new()
 local s={time=0,land=B.canvas(function() floorLayer(b) end),
  canopy=B.canvas(function() for _,t in ipairs(b.trees) do t.draw(t) end end),
  figures=B.canvas(function()
   I.house(b.inn.x,b.inn.y,50,111,2,8,.78)
   I.bridge(b.bridge.x,b.bridge.y)
   K.draw(knight,205,228,1)
  end),ripples=mask(b),shader=g.newShader('study/light.glsl')}
 s.shader:send('canopy',s.canopy)
 s.shader:send('figures',s.figures)
 s.shader:send('ripples',s.ripples)
 s.shader:send('wick',{72,47})
 s.shader:send('door',{b.inn.x+22,b.inn.y-24})
 s.frame=g.newCanvas(640,360) s.frame:setFilter('nearest','nearest')
 print('Этюд',#b.cells,#b.trees)
 return s
end
function S.update(s,dt) s.time=s.time+dt end
function S.input(s,kind,x,y,key)
 if kind=='key' and key=='escape' then s.closed=true end
end
local function effects(t)
 for i=1,16 do
  local a=(i*3.1+t*7)%48
  local x=468+a*.56+math.sin(t+a*.18)*3
  B.oval(0xe0c9b4,x,46-a,2+a*.14,2+a*.067,.29*(1-a/48))
 end
 for i=1,38 do
  local x=20+i*4+8*math.sin(t*.6+i)
  local y=120-(i*31+t*5)%106
  B.box(0xffdf92,x,y,1,1,.4+.32*math.sin(t*1.3+i))
 end
end
function S.draw(s)
 g.push('all') g.origin() g.setColor(1,1,1)
 g.setCanvas(s.frame) g.clear()
 s.shader:send('moment',s.time) g.setShader(s.shader) g.draw(s.land)
 g.setShader() effects(s.time) g.pop()
 g.push('all')
 local w,h=g.getDimensions()
 local k=math.min(w/640,h/360)
 g.clear(.03,.04,.07)
 g.setColor(1,1,1) g.draw(s.frame,(w-640*k)*.5,(h-360*k)*.5,0,k)
 g.pop()
end
function S.close(s)
 for _,v in pairs(s) do if type(v)=='userdata' then v:release() end end
end
return S
