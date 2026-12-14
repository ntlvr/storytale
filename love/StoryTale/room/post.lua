local g=love.graphics
local R,L=require('writer').box,require('writer').stroke
local sin,floor=math.sin,math.floor
local ink,mid,lit,pale,gold=0x19172a,0x513942,0xb87a53,0xf4d9a7,0xffb63f
return function(t,phase,v)
 if phase<.26 or phase>.85 then return end
 local v=math.max(0,1-(phase-.26)*10,(phase-.75)*10)
 local x=v.x+68-125*v*v
 local y=v.y+v.h+18-564*v*v-32*v+v*11*sin(t*17)
 g.push() g.translate(floor(x),floor(y)) g.scale(4)
 if v<.01 then g.setColor(.04,.05,.12,.68) g.ellipse("fill",0,0,11,1) end
 local flap=math.floor(13*sin(t*18))
 if v>.02 then
  for _,d in ipairs({-1,1}) do
   for i=0,21 do
    local a=d*(5+i)
    local b=-15+flap*i/21-5*sin(i*.18)
    local w=floor(10-i*.39)
    R(ink,a,b,1,w+i%3) R(mid,a,b,1,w-1) R(lit,a,b,1,2)
   end
  end
 end
 for _,j in ipairs({-5,2}) do R(gold,j,-2,4,2) end
 R(ink,-7,-16,15,14) R(mid,-6,-16,13,13)
 R(lit,-4,-14,9,11) R(pale,-3,-13,7,9)
 for _,d in ipairs({-1,1}) do
  R(ink,d*7-1,-15,3,10) R(mid,d*7,-14,1,7)
  R(lit,d*6,-13,1,4)
 end
 local off=floor(sin(t*.95)+.5)
 g.push() g.translate(off,floor(.6+sin(t*2)*.6))
 R(ink,-8,-24,17,10) R(mid,-7,-25,15,11)
 R(ink,-6,-15,13,3) R(lit,-5,-15,11,2)
 R(0x819bc7,-8,-23,1,8) R(0x819bc7,-7,-25,2,1)
 R(lit,-6,-26,13,1)
 for _,d in ipairs({-1,1}) do
  local a=4*d
  R(ink,a*2,-28,1,7) R(mid,a*2-d,-27,1,6)
  R(pale,a-3,-22,7,6) R(pale,a-2,-23,5,1) R(pale,a-2,-16,5,1)
  if t%3.7<.17 then R(ink,a-2,-20,5,1)
  else
   R(ink,a-2,-21,5,4) R(ink,a-1,-22,3,1) R(gold,a-1,-21,3,3)
   R(ink,a,-21,2,3) R(0xffffff,a,-21,1,1)
  end
 end
 R(ink,-1,-19,3,4) R(gold,0,-18,1,3)
 g.pop()
 R(0x8c6049,-5,-13,11,10)
 R(ink,-6,-12,14,10) R(0xebbb88,-5,-12,12,9)
 L(0x935740,-5,-12,0,-7,1) L(0x935740,1,-7,6,-12,1)
 R(mid,-8,-13,3,7) R(mid,6,-13,3,7) R(lit,-7,-8,2,2) R(lit,6,-8,2,2)
 R(0xa1202f,-1,-9,4,3) R(0xff6752,0,-9,2,1)
 g.pop()
end
