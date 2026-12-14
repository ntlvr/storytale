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
local function glass(t,wet)
 if wet then
  for i=1,95 do
   local dt=t*(.18+.08*sin(i))+i*98.132
   local a=dt%1
   local x=floor(492+(i*223.4+floor(dt)*73)%678)
   local y=floor(147+(i*39.87+floor(dt)*139)%240+57*a^4)
   if (y<210 or y>255) and math.abs(x-669)>10 and math.abs(x-836)>11 and math.abs(x-1007)>11 then
    g.setColor(.56,.86,.99,.14*sin(a*3.14))
    local top=math.max(y>255 and 235 or 137,y-43*a^4)
    g.rectangle('fill',x,top,3,y-top+1)
    g.setColor(.08,.2,.42,.67*sin(a*3.14)) g.rectangle('fill',x,y,4,6)
    g.setColor(.78,.94,1,.75*sin(a*3.14)) g.rectangle('fill',x,y+4,3,2)
   end
  end
 end
 g.push() g.scale(3)
 for i=0,3 do
  R(0x10182b,164,46+5*i,111,3)
  R(0x455875,164,48+5*i,111,1)
 end
 R(0x12192a,270,44,1,51) R(0x967849,269,93,3,4)
 vine(133,18,81,t,1) vine(142,17,52,t,1) vine(155,15,29,t,-1)
 vine(419,19,51,t,-1) vine(432,18,74,t,-1)
 g.pop()
end
local function foreground(t)
 g.push() g.scale(3)
 for i=1,16 do
  local x=i%2==0 and 0 or 551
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
return {glass=glass,foreground=foreground}
