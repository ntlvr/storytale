local g=love.graphics
local sin,cos,floor=math.sin,math.cos,math.floor
local R,L=require('writer').box,require('writer').stroke
local function leaf(x,y,dir,down,tone)
 for k=0,8 do
  local w=math.floor(3.5*sin(k*.37))
  local a=x+dir*k local b=y+down*k
  R(tone,a,b-w,1,2*w+1)
  R(0x30556a,a,b-w,1,1)
 end
end
local function vine(x,y,n,t,d)
 for k=0,n do
  local a=x+d*(4*sin(k*.17)+k*.19)+sin(t*.7+k*.062)*k*.04
  R(0x192939,a,y+k,2,2)
  if k%5==0 then leaf(a,y+k,k%10==0 and 1 or -1,.6,k%3==0 and 0x234a54 or 0x122f40) end
 end
end
local function foreground(t,x0)
 g.push() g.scale(3)
 for i=1,16 do
  local x=x0/3
  local d=i%2==0 and 1 or -1
  local reach=36+28*sin(i*4.22)+2*sin(t*.36+i)
  local h=14+9*(i%7)
  for k=0,72 do
   local v=k/72
   local a=x+d*reach*v
   local b=315-h*v-15*sin(v*3.14)
   local w=math.floor((3+3*math.abs(sin(i)))*sin(v*3.14))
   R(0x080e20,a-w,b,w*2+1,3)
   R(0x193449,a+d*w,b,1,2)
   R(0x101c30,a,b,1,2)
  end
 end
 g.pop()
end
return {vine=vine,foreground=foreground}
