local g=love.graphics
local writer=require 'writer'
local desk=require 'desk'
local R,L=writer.box,writer.stroke
local sin,floor=math.sin,math.floor
local function cat(t,awake)
 g.push() g.translate(278+require("interior").bedOffset,554) g.scale(5)
 local ink,fur,warm,cream=0x201d2e,0x514155,0x946055,0xffd093
 local y=floor(1+sin(t*2))
 R(ink,0,8,21,4) R(ink,3,5+y,15,5)
 R(fur,4,5+y,13,5) R(warm,6,5+y,10,1)
 for i=1,3 do R(ink,5+i*2,6+y,1,2) end
 local h=awake and -4 or 2
 R(ink,15,h+1,9,8) R(ink,16,h+8,7,2)
 for _,x in ipairs({15,22}) do R(ink,x,h-2,2,4) R(warm,x,h-2,1,2) end
 R(fur,17,h+2,7,5) R(warm,23,h+2,1,4)
 R(cream,20,h+6,3,2)
 for _,x in ipairs({18,22}) do R(awake and 0xffdb68 or ink,x,h+4,2,awake and 2 or 1) end
 R(cream,16,11,4,1) R(cream,21,11,3,1)
 local x=0
 for i=0,13 do
  x=x+sin(t*(awake and 5 or 1.6)+i*.22)*.46
  R(i>10 and cream or ink,x,10+i,3,2)
 end
 g.pop()
end
local function plant(x,t)
 g.push() g.translate(x,803) g.scale(5)
 R(0x211b25,-10,-13,20,13) R(0x793b31,-9,-13,17,12)
 R(0xaf603b,-9,-13,4,11) R(0x371f25,-12,-16,24,5)
 R(0xc27642,-12,-16,19,2) R(0x783536,5,-16,6,2)
 for i=1,10 do
  local dir=i%2==0 and 1 or -1
  local a=dir*(3+i%5*2)+sin(t*.8+i)*.8
  local b=-51+i*3
  L(0x42615a,0,-16,a,b,1)
  for j=0,10 do
   local w=floor(sin(j*.3)*3)
   local y=b+j*j*.07-j*.45
   R(i%3==0 and 0x204448 or 0x305851,a+dir*j,y-w,1,w*2+1)
   R(dir<0 and 0x94a456 or 0x648161,a+dir*j,y-w,1,1)
  end
 end
 g.pop()
end
local function weather(t,k)
 if k==3 then return end
 local snow=k==2
 for i=1,158 do
  local y=141+(i*91.27+t*(snow and 28+i%11*3 or 330+i%11*20))%303
  local x=494+(i*131.7-y*.05+(snow and 16*sin(t+i) or 0))%676
  if (y<200 or y>235) and math.abs(x-669)>11 and math.abs(x-836)>11 and math.abs(x-1007)>11 then
   g.setColor(.74,.88,1,(snow and .38 or .14)+i%5*.064)
   g.rectangle('fill',floor(x),floor(y),snow and i%4+2 or 2,snow and i%4+2 or 9+i%9)
  end
 end
end
local original=require 'original'
local detail=require 'details'
local bg,shader,canvas,subject
return function(s,t,awake,art,split,phase)
 if split==1 then return original(s,t,awake,art) end
 if not bg then
  bg=g.newImage('window.png')
  shader=g.newShader('night.glsl')
  subject=g.newCanvas(1672,941)
  canvas=g.newCanvas(1672,941)
 end
 g.push('all') g.origin() g.setCanvas(canvas)
 g.setColor(1,1,1) g.draw(bg,0,0,0,1672/bg:getWidth(),941/bg:getHeight())
 require("interior").draw(bg)
 local dawn=math.max(0,math.min(1,(phase-.53)*6,(.96-phase)*6))
 local evening=math.max(0,1-math.min(phase,1-phase)*5)
 local day=math.max(dawn,evening)
 local mx,my=require('skyline')(t,phase,day,s.date.weights)
 weather(t,s.weather)
 detail.glass(t,s.weather==1)
 cat(t,awake or s.secret~=nil)
 plant(s.plant,t)
 for i=0,2 do
  g.setColor(1,.68,.22,.49)
  g.rectangle('fill',1504+i*21,684-8*sin(t*7+i*6.7),14,10)
 end
 g.setColor(.035,.025,.075,.51) g.ellipse('fill',s.x+246,825,316,16)
 g.setCanvas(subject) g.clear(0,0,0,0)
 g.push() g.translate(s.x,396) g.scale(6)
 desk(s.desk==1,s.lamp>.01,t)
 writer.paint(t,s.coat+1,s.age==1)
 R(0x361e23,24,40,3,32) R(0x71402a,25,42,1,28)
 g.pop()
 g.setCanvas(canvas)
 for i=1,55 do
  g.setColor(1,.85,.59,s.lamp*(.28+.23*sin(i+t*1.5)))
  g.rectangle('fill',s.x+145+i*7+21*sin(t*.6+i),603-(i*31+t*9)%296,3,3)
 end
 art.scene()
 g.pop()
 shader:send('season',s.date.weights)
 shader:send('subject',subject)
 shader:send('sunrise',dawn)
 shader:send('moon',{mx,my})
 shader:send('phase',phase)
 shader:send('lampX',s.x+399)
 shader:send('lamp',s.lamp*(1+.03*sin(11*t)+.025*sin(4*t)))
 shader:send('fire',s.fire*(1+.13*sin(t*8)+.08*sin(t*19)))
 shader:send('ambient',s.ambient)
 shader:send('dusk',math.max(s.dusk,evening*.92))
 g.setShader(shader) g.setColor(1,1,1) g.draw(canvas) g.setShader()
 if s.secret then require('post')(t,s.secret) end
 detail.foreground(t)
 if split and split>0 then
  local x,y=g.transformPoint(1672*split,0)
  g.setScissor(0,0,x,love.graphics.getHeight())
  original(s,t,awake,art)
  g.setScissor()
  g.setColor(1,.83,.52,.95) g.rectangle('fill',1672*split,0,2,941)
 end
end



