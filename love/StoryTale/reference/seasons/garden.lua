local g=love.graphics
local sin,floor=math.sin,math.floor
local W=require 'writer'
local R,L=W.box,W.stroke
-- Snow, blossom, leaves and copper in shadow and sun.
local palettes={{0x343b58,0x964c6b,0x103d42,0x772c31},{0x7486b3,0xe289a0,0x226c55,0xce5024},{0xc2ddfd,0xffb7bd,0x56a46b,0xff9428},{0xfff5ed,0xffe3c1,0xb2da73,0xffcf58}}
local function palette(w)
 local cols={}
 for k,p in ipairs(palettes) do
  local r,b,h=0,0,0
  for i,c in ipairs(p) do
   r=r+w[i]*floor(c/65536) b=b+w[i]*(c%256) h=h+w[i]*(floor(c/256)%256)
  end
  cols[k]=floor(r)*65536+floor(h)*256+floor(b)
 end
 return cols
end
local function cluster(x,y,r,c,win,seed)
 local rad=r*(1-.67*win)
 for i=-r,r do
  local u=math.sqrt(r*r-i*i)
  local h=floor(rad*u/r+sin(i*12.27+seed)*1.6)
  if h>0 then
   R(c[1],x+i,y-h,1,h*2+1)
   R(c[2],x+i,y-h,1,math.max(1,h+floor(sin(i)*2)))
   R(c[3],x+i,y-h,1,1+floor(h*.4))
   if i%3==0 then R(c[4],x+i,y-h,2,1) end
  end
 end
end
local moonlit={0x10142b,0x1b2241,0x282f50,0x393f60}
return function(t,w,day)
 local petals=palette(w)
 -- In moonlight, match the roof silhouettes. Only the tips retain local colour.
 local c={}
 local daylight=day*day*(3-2*day)
 local keep=.64+.06*day
 for i,tone in ipairs(petals) do
  local moon=moonlit[i]
  local tint=(i==4 and .15 or i==3 and .065 or .02)
  local blend=tint+(1-tint)*daylight
  local snow=w[1]*math.max(0,i-2)*15
  local function channel(n,d)
   return floor((n+snow)*(1-blend)+d*blend+.5)
  end
  local r=channel(floor(moon/65536),floor(tone/65536)*keep+12+15*w[2])
  local green=channel(floor(moon/256)%256,(floor(tone/256)%256)*keep+18)
  local blue=channel(moon%256,(tone%256)*keep+32)
  c[i]=r*65536+green*256+blue
 end
 for side=0,1 do
  local d=side==0 and 1 or -1
  local root=side==0 and 1 or 226
  local gust=sin(t*1.45+side)*1.1+.52*sin(t*3.2)
  for i=0,7 do
   local x=root+d*(9+i%3*12+gust+4*sin(i*3.4+side*4))
   local y=46+i*8+side*12+sin(i*7.13)*6
   local a=root+d*(11+sin(i)*3)
   L(0x151828,a,107,a+d*4,y+12,3)
   L(0x23203a,a+d*4,y+12,x,y,2)
   L(0x23203a,x,y,x+d*7,y-6,1)
   cluster(x+d*5,y-5,7+i%3,c,w[1],i)
   cluster(x-d*6,y+2,11,c,w[1],i+4)
   if i%2==0 then
    L(0x271d35,a,108,x,y+1,2)
    L(0x271d35,x,y+1,x+d*3,y-3,1)
    L(0x271d35,x-d*2,y+5,x-d*7,y,1)
   end
   for j=1,28 do
    local dx=math.floor(10*sin(j*213+i*127))
    local dy=math.floor(7*sin(j*17+i*18))
    if w[1]<.55 then R(c[1+(j%4)],x+dx,y+dy,2,1) end
   end
  end
 end
 for i=0,43 do
  local x=(i*37+t*(6+i%6)+sin(i+t*1.2)*6)%228
  local y=(i*17+t*(8+i%9)+sin(t+i)*3)%108
  if i<35*(w[2]+w[4]) then
   R(petals[i%2+3],x,y,2,1)
   if w[4]>.3 then R(petals[2],x+1,y+1,1,1) end
  elseif i<23*w[3] then
   g.setColor(1,.96,.47,(.5+.5*sin(i+t*2))*(1-day*.65))
   g.rectangle('fill',floor(i*91%226+4*sin(i+t)),floor(82+19*sin(i+t*.53)),2,2)
  end
 end
end
