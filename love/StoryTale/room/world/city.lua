local g=love.graphics
local sin,cos,floor,abs=math.sin,math.cos,math.floor,math.abs
local R,L=require('writer').box,require('writer').stroke
local function mist(c,x,y,w,h,a)
 g.setColor(floor(c/65536)/255,floor(c/256)%256/255,c%256/255,a)
 g.rectangle('fill',floor(x),floor(y),w,h)
end
local function round(x,y,r,c,a)
 for j=-r,r do
  local w=floor(math.sqrt(r*r-j*j))
  mist(c,x-w,y+j,1+2*w,1,a or 1)
 end
end
local canvas,clip
local function init()
 canvas=g.newCanvas(228,108) canvas:setFilter('nearest','nearest')
end
local function tower(time)
 local c,b,h=0x22294a,0x101b39,0x60668a
 R(c,75,40,20,55) R(b,88,40,7,50)
 for j=0,2 do
  R(b,77+j*4,55,2,12) R(0xf2ad71,77+j*4,56,1,9)
 end
 R(b,74,51,22,3) R(h,74,51,14,1)
 R(c,73,34,24,7) R(b,90,34,7,7) R(h,73,35,17,1)
 for j=0,17 do
  local w=math.floor(1+j*j*.031)
  R(c,84-w,16+j,2*w+1,1) R(b,84,16+j,w+1,1) R(h,84-w,16+j,1,1)
 end
 R(b,84,9,1,11) R(0xffd588,83,11,3,2)
 for _,x in ipairs({74,94}) do R(b,x,25,2,11) R(h,x,27,1,6) end
 round(84,43,8,b) round(84,43,6,0xdf9358) round(84,43,5,0xffe8a4)
 for i=0,3 do R(c,84+5*cos(i*1.57),43+5*sin(i*1.57),1,1) end
 L(c,84,43,84+4*sin(time*6.28),43-4*cos(time*6.28),1)
 L(c,84,43,84+3*sin(time*.523),43-3*cos(time*.523),1)
end
local function clouds(t,p)
 for i=0,5 do
  local x=(t*(1.8+i*.31)+i*57)%354-114
  for j=0,103 do
   local k=j+i*117
   local edge=sin(j*.0305)
   local h=math.max(1,floor(edge*(12+7*sin(k*.11)+3*sin(k*.27)+sin(k*1.71))))
   local y=48-i*6-h+floor(2*sin(k*.1))
   mist(0x6179b5,x+j,y,1,h,.24)
   mist(0xffddd7,x+j,y,1,1,.18+.21*p)
  end
 end
end
return function(t,phase,day,w,v,center,weather)
 if not canvas then init() end
 g.push('all') g.setCanvas(canvas)
 local scale=math.max(v.w/228,v.h/108)
 local parallax=0.15
 local dx=(center-v.x-v.w/2)*parallax/scale
 local seed=v.side and 82 or (v.drape and 17 or 0)
 for y=0,107 do
  local v=floor(y/4)/23
  g.setColor(.068+.39*v+w[4]*.18+w[2]*.09+w[1]*.12,.09+.41*v+w[3]*.14+w[1]*.18,.29+.49*v+w[1]*.18-w[4]*.12)
  g.rectangle('fill',0,y,228,1)
 end
 for i=0,117 do mist(0xfff5cd,(i*87+dx*.94)%228,i*139%64,1,1,(.62+.35*sin(i+t*1.4))*(1-day)) end
 local mx,my=(v.side and -400 or (v.drape and 143 or 134))+.92*dx+12*sin(phase*6.28-1.2),16+math.max(0,(phase-.46)*196)
 for j=4,1,-1 do round(mx,my,j*5,0x84c8ff,.065*(1-day)) end
 round(mx,my,8,0xfff4da,1-day)
 clouds(t+dx*.28,day)
 for layer=1,2 do
  for i=-1,25 do
   local w=7+layer*3
   local x=(i*w+dx*(.9-layer*.18)+seed)%((26)*w)-w
   local y=floor(48+layer*12+9*sin(i*3.78+layer*7)+6*sin(i*23))
   local c=layer==1 and 0x495a8f or 0x2e396b
   R(c,x,y,w,110-y) R(c,x+3,y-3,w-6,4)
   R(c,x+4,y-7,2,6)
   for j=1,w-2,3 do for k=y+2,102,5 do
    local n=j*7+k*29+i*3+layer*77
    local on=sin(n)>.59+.21*sin(t*.35+n*5)+day*.31
    mist(on and 0xffb165 or 0x879ada,x+j,k,2,layer,on and .93 or .19)
   end end
  end
 end
 if not v.side then
 g.push() g.translate(floor(dx*.51)+(v.drape and -12 or 12),0)
 tower(18+phase*18) g.pop() end
 -- elevated railway
 R(0x151f40,0,78,228,3)
 for j=-1,12 do local x=j*22+(dx*.4)%22
  R(0x172145,x,80,4,28)
  for j=0,4 do R(0x172145,x+j+4,80,1,5-j) R(0x172145,x-j,80,1,5-j) end
 end
 local train=math.floor((t*22+dx*.4+seed)%419)-114
 for i=0,3 do
  local x=train+i*28
  R(0x202946,x,69,27,9) R(0xb95342,x,75,27,2)
  R(0x6b7698,x+1,68,25,1)
  for j=0,5 do R(0xffcc72,x+2+j*4,71,3,3) end
 end
 round(train+111,74,2,0xffdf91)
 for i=0,11 do
  local x=(i*24+dx*.27+seed)%288-24 local y=89+floor(5*sin(i*3.84))
  R(0x131731,x,y,24,29)
  for j=0,23 do R(0x182343,x+j,y-8+abs(floor(j/2)-6),1,9) end
  R(0x121933,x+17,y-13,4,13) R(0x182142,x+16,y-13,6,2)
  for j=0,3 do R(j%3==i%3 and 0xfab979 or 0x343c64,x+2+5*j,y+1,3,5) end
  if w[1]>.01 then
   for j=0,23 do mist(0xd5eaff,x+j,y-8+abs(floor(j/2)-6),1,3,w[1]) end
   mist(0xf2fdff,x+16,y-14,6,2,w[1])
  end
  if i%3==1 then
   for j=1,14 do
    local a=(j+t*3)%14
    round(x+18+a*.6+sin(a*.3+t)*2,y-14-a*1.2,floor(1+a*.25),0x9ba4d6,.18-a*.012)
   end
  end
 end
 for x=0,227 do
  R(0x13172d,x,60-(x-99)^2*.00135,1,1)
  R(0x13172d,x,64-(x-99)^2*.0014,1,1)
 end
 for i=1,8 do
  local x=(t*17)%390-76+i*6
  local y=36+sin(i*2.83)*8+3*sin(i+t)
  local h=2*sin(i+floor(t*9))
  L(0x202344,x-3,y+h,x,y,1) L(0x202344,x,y,x+3,y+h,1)
 end
 g.push() g.translate(floor(dx*.09),0) require('garden')(t,w,day) g.pop()
 if weather~=3 then
  for i=1,108 do
   local snow=weather==2
   local y=(t*(snow and 12+i%9 or 125+i%12*6)+i*47.33)%110
   local x=(i*103.65-y*.1+(snow and sin(i+t)*5 or 0))%228
   mist(0xc0e4ff,x,y,1,snow and 1+i%2 or 4+i%4,snow and .68 or .33)
   if not snow then mist(0xa5cdff,i*93.5%227,(i*47+6*t)%108,1,2,.28+.19*sin(i+t)) end
  end
 end
 g.pop()
 local ax=v.x+(v.w-228*scale)/2 local ay=v.y+v.h-108*scale
 g.setScissor(v.x,v.y,v.w,v.h)
 g.setColor(1,1,1) g.draw(canvas,ax,ay,0,scale)
 g.setScissor()
 return ax+mx*scale,ay+my*scale
end
