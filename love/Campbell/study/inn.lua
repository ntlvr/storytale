-- Трактир и переправа. Якорь здания — порог двери, а не центр крыши.
-- Ширина, высота ската, наклон конька и цвет черепицы меняют силуэт.
local B=require 'study.brush'
local g=love.graphics
local box,line,oval,mix=B.box,B.line,B.oval,B.mix
local floor,sin=math.floor,math.sin
local ink,dark,wood,rust,oak,gold=B.ink,0x392332,B.wood,0x9d4934,0xc78145,B.brass
local I={}
local function lantern(x,y)
 box(ink,x-4,y-6,9,13) box(0xab5730,x-3,y-5,7,9)
 box(0xffad34,x-2,y-4,5,7) box(0xfff5aa,x-1,y-3,3,5)
 box(dark,x-5,y-6,11,2) box(gold,x-4,y-6,6,1)
 box(dark,x-2,y-8,5,2) box(gold,x-2,y-8,2,1)
 box(oak,x-3,y+4,7,1) box(gold,x-4,y+4,3,1)
 box(ink,x-1,y+7,3,2)
end
local function sign()
 line(ink,24,-49,24,-27,3) line(ink,25,-37,39,-48,3)
 box(ink,23,-49,29,4) box(oak,24,-49,28,1)
 for _,x in ipairs{34,46} do box(ink,x,-47,2,9) box(gold,x,-44,1,3) end
 box(ink,28,-39,24,19) box(ink,30,-41,20,23)
 box(0xad6034,29,-38,22,17) box(0xecac59,31,-40,18,20)
 box(0x612f29,30,-37,20,15) box(wood,32,-39,16,19)
 box(0xe1aa62,35,-35,9,11)
 box(0xa95729,37,-33,4,8) box(0xffdeb0,35,-35,8,2)
 box(0xffe6ae,37,-36,3,1) box(gold,43,-33,4,2)
 box(oak,45,-32,2,5) box(gold,43,-28,3,2)
end
local function window(x,y,w,h)
 box(ink,x-2,y-2,w+4,h+5)
 box(0xa24623,x,y,w,h) box(0xfc8c29,x+1,y+1,w-2,h-2)
 box(0xffcf54,x+1,y+2,w-2,h-4)
 box(0xffeca2,x+2,y+3,2,h-6)
 box(wood,x+floor(w/2),y-1,2,h+2)
 box(wood,x,y+floor(h*.42),w,2)
 box(oak,x-3,y+h+1,w+6,2) box(gold,x-3,y+h+1,w*.51,1)
end
local function stone(x,y,w,h)
 box(0x402e38,x,y,w,h)
 for j=1,h,4 do for i=0,w-7,8 do
  local a=i+(j%8==1 and 0 or 3)
  box(mix(0x66505a,0xc7976b,.37+.18*sin(i*7+j)),x+a,y+j,7,3)
  box(0xc39162,x+a,y+j,5,1)
 end end
end
-- Крутая крыша с двумя скатами и выходящими за них карнизами.
local function roof(x,y,w,h,depth,slope,c)
 for j=0,h do
  local a=j/h
  local dx=floor(w*a)
  box(dark,x+depth+dx,y+j-slope,3,3)
  for i=0,depth do
   local f=i/depth
   local row=floor(j/5)
   local k=floor((i+row%2*4)/8)
   local v=y+j-floor(f*slope)
   local tile=mix(c,0x4c2133,.21+.22*math.sin(k*42+row*7))
   if j%5==4 then tile=0x572234
   elseif j%5==0 then tile=mix(tile,0xffad56,.36)
   elseif (i+row%2*4)%8==0 then tile=mix(tile,dark,.31) end
   box(tile,x+dx+i,v,1,2)
  end
 end
 local function beam(a,b,u,v)
  line(ink,a,b,u,v,7) line(wood,a,b-1,u,v-1,5)
  line(oak,a-1,b-2,u-1,v-2,3) line(0xf8c06d,a-1,b-3,u-1,v-3)
 end
 -- Торец из белёных досок и стропил.
 for i=0,h do
  local dx=floor(w*i/h)
  box(0xb07451,x-dx,y+i,dx*2+1,2)
  if dx>7 then box(0xe5af73,x-dx+4,y+i,dx*2-8,2) end
 end
 line(wood,x,y,x,y+h,4)
 line(dark,x-w,y+h,x+w,y+h,4)
 line(dark,x+w,y+h+1,x+w+depth,y+h-slope+1,6)
 line(oak,x+w,y+h-1,x+w+depth,y+h-slope-1)
 beam(x-w,y+h+1,x,y) beam(x,y,x+w,y+h+1)
 line(0x692c2e,x,y-1,x+depth,y-slope-1,3)
 line(0xffae64,x,y-3,x+depth,y-slope-3)
end
local function barrel(x,y)
 oval(ink,x+1,y+1,7,2)
 box(dark,x-6,y-12,13,13) box(wood,x-5,y-12,10,12)
 box(oak,x-4,y-12,3,11) box(0x955232,x,y-11,2,11)
 for _,j in ipairs{-10,-3} do box(ink,x-6,y+j,13,2) box(0xb89664,x-5,y+j,4,1) end
 oval(0x58332a,x,y-13,6,2) oval(0xb07139,x,y-14,5,1)
end
function I.house(x,y,h,w,shape,slope,tone)
 g.push() g.translate(x,y)
 local c=mix(0x9d3531,0xca5b33,tone)
 local overhang=21+shape
 local l,r=-w*.46,w*.54
 box(ink,l,-h,w,49)
 box(0x6a3936,21,-h,r-20,45)
 box(0xa56647,22,-h+6,r-24,24)
 box(0xcf9061,l+2,-h+2,-l+17,h-8)
 stone(l,-11,w,9)
 box(dark,l,-28,w,5)
 for _,i in ipairs{l,l+21,-15,16,32,r-5} do
  box(0x36222c,i,-h+3,5,h-5)
  box(0x94512f,i,-h+3,2,h-6)
 end
 window(-43,-24,12,14)
 window(-26,-24,8,14)
 window(42,-27,11,13)
 box(0x432736,-12,-32,26,32)
 box(dark,-15,-3,32,6) box(oak,-14,-3,30,2)
 box(0x684342,-19,3,39,5) box(0xc39868,-19,3,39,2)
 box(0x563331,-22,8,44,4) box(0xaf7d4c,-22,8,44,2)
 for i=0,3 do
  box(mix(wood,0x301d29,i*.17),l+1,-h+7+i*3,w-5,2)
 end
 -- Дымовая труба за коньком, светлая кладка на стороне лампы.
 stone(21,-109,16,37)
 box(ink,17,-111,23,6) box(0xa37059,18,-110,21,3) box(0xe4ac74,18,-110,11,1)
 roof(-30,-h-31,28,34,69,slope,c)
 window(-35,-65,10,12)
 -- Над дверью поперечный фахверковый фронтон.
 box(dark,-18,-64,39,31) box(0xd99d69,-15,-63,32,26)
 roof(0,-84,overhang,28,17,4,0x9d3d34)
 line(wood,-14,-54,-5,-38,3) line(wood,15,-54,6,-38,3)
 window(-6,-54,13,13)
 box(ink,-22,-38,46,6) box(0x794035,-21,-38,44,3)
 box(0xde9355,-22,-38,35,1)
 sign()
 -- Глухие доски двери и свет через маленькое верхнее стекло.
 box(ink,-10,-31,22,29)
 box(0x563032,-8,-29,18,25)
 for i=-7,7,4 do box(0x8f4b2b,i,-27,3,22) box(0xa76338,i,-25,1,19) end
 box(0x301d25,-6,-26,14,8) box(0xff9f39,-5,-25,12,6)
 box(0xffd772,-4,-25,10,3)
 box(wood,0,-26,2,7)
 for _,j in ipairs{-16,-7} do box(0x301c28,-8,j,8,2) box(oak,-3,j,1,1) end
 box(0x44222c,4,-15,5,5) box(gold,5,-14,3,3)
 box(0xffdea2,6,-14,1,1)
 line(dark,22,-36,22,-31,2)
 lantern(22,-24)
 barrel(l-1,0) barrel(l+11,3) barrel(r-2,-1)
 g.pop()
end
local function rail(x,y,w)
 for j=0,1 do
  line(ink,x,y+j*6,x+w,y+j*6,3)
  line(0xc78949,x,y-1+j*6,x+w,y-1+j*6)
 end
 for u=x,x+w,13 do
  box(dark,u-2,y-4,5,18)
  box(oak,u-1,y-3,2,16) box(gold,u-2,y-4,4,2)
 end
end
function I.fences()
 rail(100,208,39)
 rail(134,239,32)
 rail(477,174,52)
 rail(403,215,39)
 rail(414,263,52)
end
function I.bridge(x,y)
 g.push() g.translate(x,y)
 local function high(u) return math.floor(8*(1-(u/47)^2)) end
 oval(0x101831,4,9,48,12,.57)
 for _,u in ipairs{-43,37} do
  stone(u-7,-6,19,21)
  box(0x24192b,u-8,-6,22,3)
 end
 for i=-46,46 do
  local k=high(i)
  box(0x37202a,i,-9-k,1,27)
  box(0x945638,i,11-k,1,4)
  box(0x603327,i,15-k,1,2)
  box(0x915537,i,-11-k,1,21)
  if (i+46)%6==0 then box(0x623638,i,-10-k,1,20)
  elseif (i+46)%6==1 then box(0xc78953,i,-10-k,1,20)
  elseif i%5==0 then box(0x71322a,i,-3-k,1,8) end
  box(0xffbd60,i,10-k,1,1)
 end
 for _,d in ipairs{-10,11} do
  for i=-46,46 do
   local k=high(i)
   box(ink,i,d-12-k,1,4)
   box(0xcb7a38,i,d-12-k,1,2)
   box(0xffce74,i,d-12-k,1,1)
  end
  for i=-45,45,15 do
   local k=high(i)
   box(0x392433,i-2,d-16-k,5,19) box(0x9c5231,i-1,d-14-k,2,16)
   box(ink,i-3,d-17-k,7,4) box(gold,i-3,d-17-k,6,2)
   box(0xffe38c,i-3,d-17-k,3,1)
  end
 end
 for _,i in ipairs{-45,45} do
  box(wood,i-2,-34,5,12) box(oak,i-2,-34,2,12)
  lantern(i,-38)
 end
 g.pop()
end
return I
