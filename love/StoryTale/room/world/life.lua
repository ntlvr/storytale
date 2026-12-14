local g=love.graphics
local writer=require 'writer'

local R,L=writer.box,writer.stroke
local sin,floor=math.sin,math.floor
local function cat(t,awake)
 g.push() g.translate(0,0) g.scale(5)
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
return {cat=cat,plant=plant}