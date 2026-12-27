-- Поселения на макете. При сборке карты draw один раз рисует весь
-- камень, дерево и фонари, сохраняет лишь координаты источников дыма,
-- вымпелов и огня. На каждом кадре animate работает с этим коротким
-- списком. Центр (x, y) уже учитывает высоту грунта и положение дороги.
local B=require 'study.brush'
local random=require('rng').random
local box,line,oval,mix=B.box,B.line,B.oval,B.mix
local round,floor,sin,abs=B.round,math.floor,math.sin,math.abs
local M={}
local ink,beam,oak,grain=0x261e30,0x532f2b,0xa25b35,0xedac56
local sun,stone,shade,night=0xffe5ac,0xdbb68a,0x986d63,0x504052
local gold,lit=0xffb52c,0xfff6a1
local roofs={0xc74b27,0xab342a,0xe36626,0x923031,0xac6a2a,0xb94722}

local function effect(v,kind,x,y,size)
 v.fx[#v.fx+1]={kind=kind,x=x,y=y,size=size,phase=(v.variant+3*x+7*y)%71*.1}
end

-- Лампа в левом верхнем углу. Под стеной контактная тень гуще,
-- дальняя часть тени распадается и пропускает рисунок травы.
local function shadow(x,y,w,h)
 for i=5,1,-1 do
  oval(0x14152a,x+i*h*.092,y+i*h*.034,w*(1-.04*i),w*.37,.13)
 end
 B.contact(x,y,w)
end

local function window(x,y,w,h,on)
 box(beam,x-1,y-1,w+2,h+2)
 box(ink,x,y,w,h)
 if on then
  box(0xf47629,x,y+1,w,h-1)
  box(lit,x,y+1,math.min(w,2),h-2)
 elseif w>2 then box(night,x+1,y+1,1,h-1) end
 if w>=5 then
  box(beam,x+floor(w/2),y,1,h)
  box(beam,x,y+floor(h*.38),w,1)
 end
 box(grain,x-1,y+h,w+2,1)
end

-- Фронтон со стропилами на тёплой штукатурке. У большого дома
-- под коньком помещается комната с окном, у малого — слуховая щель.
local function gable(x,y,r,h)
 for j=1,h do
  local w=round(j*r/h)
  box(0xe7ac69,x-w,y+j,2*w+1,1)
 end
 box(beam,x-1,y+1,2,h)
 box(beam,x-r,y+h-1,2*r+1,2)
 for d=-1,1,2 do
  line(ink,x,y+1,x+d*r,y+h+1,3)
  line(beam,x,y,x+d*r,y+h,2)
  line(d<0 and sun or grain,x,y-1,x+d*r,y+h-1)
 end
 if h>16 then window(x-3,y+h-11,7,8,true)
 else window(x-1,y+h-6,3,4,false) end
end

-- x,y — середина основания у земли, w,h — полная ширина и высота.
-- Длина конька зависит от ширины фасада. Скаты видны с разных сторон,
-- но левые всегда светлее. Кирпичная труба возвращает точку для дыма.
local function house(x,y,w,h,seed,c,inn)
 local rng=random(seed,156)
 local d=inn and 1 or (rng(2)*2-3)
 local r=round(w*(inn and .215 or .24+rng(4)*.013))
 local depth=w-2*r
 local lift=round(depth*.31)
 local u=x-d*round(depth*.5)
 local bottom=y+round(lift*.45)
 local top=bottom-h+lift
 local rise=round((h-lift)*(inn and .42 or .47))
 local eave=top+rise
 local wall=inn and 0xffd298 or mix(0xe2ab64,0xffebbe,rng(10)/10)
 local side=d==1 and 0x9f6653 or 0xd9a063
 local roof=mix(c,0xffb34d,d==1 and .03 or .17)
 shadow(x,y,w*.52,h)
 -- Сначала теневая стена, поверх неё стойки и узкие окна.
 for i=0,depth-2 do
  local step=round(i*lift/depth)
  local a=u+(r-2+i)*d
  box(ink,a,eave-step,1,bottom-eave+1)
  box(side,a,eave-step+2,1,bottom-eave-5)
  box(beam,a,eave-step+2,1,round(depth*.155),.48)
  box(beam,a,bottom-step-6,1,4,.27)
  if i%9==0 then box(beam,a,eave-step+3,1,bottom-eave-4) end
  if i%6==1 then box(shade,a,bottom-step-2,4,1) end
 end
 for i=5,depth-4,9 do
  window(u+(r-2+i)*d-1,bottom-round(i*lift/depth)-(inn and 13 or 9),
    inn and 5 or 3,inn and 8 or 5,rng(4)~=1)
 end
 box(ink,u-r+1,eave,2*r-1,bottom-eave+1)
 box(wall,u-r+3,eave+1,2*r-5,bottom-eave-3)
 box(shade,u-r+2,bottom-2,2*r-3,2)
 for _,a in ipairs{u-r+2,u+r-2} do
  box(beam,a-1,eave,2,bottom-eave-1)
  box(oak,a-1,eave,1,bottom-eave-1)
 end
 -- Неровный цоколь, тень карниза и следы кирпича под штукатуркой.
 box(beam,u-r+2,eave,2*r-3,3,.35)
 for j=1,round(h/6) do
  local a,b=u-r+2+rng(r*2-8),eave+1+rng(bottom-eave-5)
  box(j%2==0 and shade or sun,a,b,rng(3),1,.55)
 end
 line(oak,u-r+2,eave+3,u-r+5,eave,2)
 line(oak,u+r-2,eave+3,u+r-5,eave,2)
 if not inn and bottom-eave>=16 then
  box(beam,u-r+1,bottom-11,2*r-1,2)
  box(grain,u-r+2,bottom-11,2*r-3,1)
  if bottom-eave>=20 then
   for i=-1,1 do window(u+i*round((r-3)*.62)-1,bottom-18,3,6,i~=1) end
  else
   for i=-1,1 do box(beam,u+i*round((r-3)*.59)-1,eave+1,2,bottom-eave-12) end
  end
 end
 local door=inn and 9 or 4
 box(ink,u-round(door*.5),bottom-door-4,door+1,door+4)
 box(beam,u-round(door*.5)+1,bottom-door-2,door-1,door+2)
 box(grain,u+1,bottom-4,1,1)
 box(stone,u-round(door*.5)-1,bottom,door+3,1)
 if r>=9 and not inn then
  window(u-7,bottom-9,3,5,true)
  if rng(3)~=1 then
   box(0x546235,u-8,bottom-5,6,2)
   box(0xff6642,u-8,bottom-6,2,2) box(lit,u-5,bottom-5,2,1)
  end
  if r>=11 then window(u+4,bottom-9,3,5,false) end
 end
 if inn then
  for i=1,depth-3 do
   box(beam,u+r+i-2,eave+10-round(i*lift/depth),1,2)
  end
  for _,a in ipairs{u-12,u+6} do window(a,bottom-14,6,8,true) end
  box(beam,u-r+1,bottom-17,r*2-1,3)
  for _,a in ipairs{u-10,u+6} do window(a,bottom-25,5,6,true) end
  box(beam,u-2,bottom-26,3,10)
  line(beam,u-6,bottom-24,u-1,bottom-17,2)
  line(beam,u+5,bottom-24,u,bottom-17,2)
  for i=-1,1,2 do
   box(beam,u+6*i-1,bottom-15,2,14)
   box(0x5f6423,u+i*9-4,bottom-7,8,2)
   box(0xef4f36,u+i*9-2,bottom-8,2,2)
   box(lit,u+i*9+1,bottom-8,2,1)
  end
  line(beam,u+r+4,eave+9,u+r+10,eave+1,2)
 end
 -- В каждом ряду стыки черепицы сдвинуты на полплитки.
 local tile=inn and 5 or 4
 for i=depth,0,-1 do
  local j=round(i*lift/depth)
  local x0,y0=u+d*i,top-j
  box(ink,x0+d*r,y0+rise,1,3)
  for k=0,rise do
   local step=round(k*r/rise)
   local row=floor(k/tile)
   local off=i+3*(row%2)
   local shadeTile=.13+.10*sin(row*9+floor(off/6)*19+seed)
   if k%tile==tile-1 then shadeTile=.44
   elseif off%6==0 then shadeTile=.26 end
   local color=k%tile==0 and mix(roof,0xffbc65,.34) or mix(roof,0x5c2031,shadeTile)
   box(color,x0+d*step,y0+k,2,2)
  end
 end
 line(beam,u,top,u+d*depth,top-lift,3)
 line(0xffb664,u,top-1,u+d*depth,top-lift-1)
 line(ink,u+d*r,eave+2,u+d*(depth+r),eave-lift+2,2)
 line(oak,u+d*r,eave+1,u+d*(depth+r),eave-lift+1)
 gable(u,top,r,rise)
 -- Труба врастает в скат чуть ниже конька.
 local tx,ty=u+d*round(depth*.72+r*.18),top-round(lift*.7)
 local tw=inn and 7 or 4
 box(ink,tx-round(tw*.5),ty-tw,tw,tw+round(rise*.33))
 box(shade,tx-round(tw*.5)+1,ty-tw,tw-2,tw+round(rise*.33))
 box(stone,tx-round(tw*.5),ty-tw,round(tw*.46),tw+round(rise*.33))
 box(beam,tx-round(tw*.5)-1,ty-tw-1,tw+2,3)
 box(sun,tx-round(tw*.5)-1,ty-tw-1,tw,1)
 return tx,ty-tw-2
end

function M.cottage(x,y,w,h,variant)
 return house(round(x),round(y),w,h,variant,roofs[1+variant%#roofs])
end

-- Белый камень, тёмная сторона в холодном отражённом свете. Вертикали
-- башен не наклоняются, глубину дают многогранный пояс и конус шпиля.
local function tower(v,x,y,r,h,roof,flag)
 shadow(x,y,r+2,h)
 local a=y-h
 for i=-r,r do
  local f=i/r
  local z=round((1-f*f)*r*.29)
  local c=f<-.77 and stone or f<-.21 and sun or f<.35 and stone or f<.78 and shade or night
  box(ink,x+i,a+z,1,h)
  if abs(i)<r then
   box(c,x+i,a+z+1,1,h-4)
   box(mix(c,ink,.4),x+i,y+z-7,1,5)
   box(mix(c,ink,.33),x+i,a+z+2,1,6)
  end
  for j=6,h-7,4 do
   local inRow=(i+floor(j/4)*3)%7
   if inRow==2 then box(night,x+i,a+z+j,1,3,.18)
   elseif inRow<3 then box(sun,x+i,a+z+j,1,1,.36)
   else box(night,x+i,a+z+j,1,1,.18) end
  end
  for k=14,h-8,14 do
   box(night,x+i,a+z+k,1,2)
   box(mix(c,sun,.55),x+i,a+z+k-1,1,1)
  end
 end
 for k=14,h-5,14 do
  for i=-1,1 do
   local f=i*.6
   local z=round((1-f*f)*r*.29)
   window(x+round(r*f)-1,a+z+k-8,r>=12 and 3 or 2,7,(i+k)%3==0)
  end
 end
 if roof==0 then
  oval(ink,x,a,r+2,4) oval(shade,x,a-1,r+1,3)
  for i=-r,r-2,6 do
   local z=round((1-(i/r)^2)*r*.3)
   box(night,x+i,a+z-5,5,7)
   box(i>4 and shade or stone,x+i,a+z-5,3,6)
   box(sun,x+i,a+z-6,4,2)
  end
  return
 end
 local tip=a-roof
 for j=0,roof+3 do
  local t=j/roof
  local w=round((r+2)*(.68*t+.32*t^3))
  if j>roof then w=r+3 end
  local c=j>roof and 0x1b213c or 0x25466a
  box(c,x-w,tip+j,2*w+1,1)
  if j<=roof then
   local hi=j%5==4
   box(hi and 0x25618a or 0x318aa2,x-w+1,tip+j,w,1)
   box(hi and 0x1c344f or 0x235574,x,tip+j,w*.59,1)
   box(hi and 0x539397 or 0x88cacc,x-w+1,tip+j,w*.35,1)
   if j%3==1 then box(0x1e425b,x+round(sin(j*13)*w*.76),tip+j,2,1) end
  end
 end
 box(ink,x-1,tip-(flag or 4),2,flag or 5)
 oval(oak,x,tip-2,2,2) box(gold,x-1,tip-4,2,3) box(sun,x-1,tip-4,1,1)
 if flag then
  box(gold,x-1,tip-flag-1,2,2)
  effect(v,'banner',x,tip-flag,flag)
 end
end

-- Два фасада стены поворачивают к зрителю. Ворота находятся точно
-- на оси тракта. Верх стены идёт ступеньками вдоль уклона кладки.
local function wall(x,y,u,v)
 local n=abs(u-x)
 local d=u>x and 1 or -1
 for j=0,n do
  local a,b=x+j*d,round(y+(v-y)*j/n)
  local c=d<0 and 0xe1c298 or 0xb18876
  box(ink,a,b-22,1,24)
  box(c,a,b-20,1,16)
  box(shade,a,b-4,1,4)
  box(beam,a,b-16,1,4,.21)
  for k=4,16,4 do
   local chip=(j+floor(k/4)*3)%7
   if chip==0 then box(night,a,b-k-3,1,3,.21)
   else box(chip<4 and night or sun,a,b-k-1,1,1,.22) end
  end
  box(night,a,b-18,1,2)
  if j%7<5 then
   box(night,a,b-26,1,7)
   box(c,a,b-26,1,5)
   box(sun,a,b-26,1,1)
  end
  if j%12==2 then box(night,a,b-13,2,6)
  elseif j%5==1 then box(shade,a,b-(j*7)%11-5,3,1,.63) end
 end
end

-- В глубине двора между башнями идёт парадная галерея. Её крыша
-- шире, чем у домов, и расходится от золочёного конька к двум карнизам.
local function hall(x,y)
 for i=-46,46 do
  local a=x+i
  local z=round(abs(i)*.16)
  box(night,a,y-35-z,1,42)
  box(i<0 and stone or 0xb28979,a,y-33-z,1,28)
  box(shade,a,y-33-z,1,5)
  box(sun,a,y-26-z,1,2)
  box(night,a,y-10-z,1,3)
  box(sun,a,y-11-z,1,1)
 end
 for i=-4,4 do
  local a=x+i*10
  local j=y-abs(i)*1.6
  window(a-2,j-22,5,11,i%3~=0)
  box(ink,a-1,j-24,3,2)
  box(sun,a-4,j-24,1,13)
  box(shade,a+3,j-24,1,12)
 end
 for j=0,22 do
  local w=round(26+j*.97)
  for i=-w,w do
   local a=x+i
   local b=y-55+j-round(abs(i)*.16)
   local c=i<0 and 0x336289 or 0x223959
   local t=sin(floor(i/4)*13+j)
   local tile=mix(c,0x59c2c6,.11+.09*t)
   if j%4==0 then tile=mix(tile,0x121630,.40) end
   if j<2 then tile=j==1 and oak or 0xffc969 end
   if abs(i)<=1 then tile=i<0 and 0x9ae0d4 or 0x376485 end
   box(tile,a,b,1,1)
  end
 end
 -- С крыльца в арке ступени расширяются к выходу на площадь.
 for j=0,8 do
  local w=6+round(j*.76)
  box(night,x-w,y+j*2,2*w+1,2)
  box(j%2==0 and stone or shade,x-w,y+j*2,2*w+1,1)
 end
 oval(night,x,y-8,6,5) box(night,x-6,y-8,13,10)
 oval(ink,x,y-7,4,4) box(ink,x-4,y-7,9,8)
 for d=-1,1,2 do
  local a=x+d*12
  box(beam,a-2,y-12,5,13)
  box(0xb82a31,a-2,y-12,4,12)
  box(grain,a-2,y-12,5,1) box(gold,a-1,y-9,2,4)
 end
 -- В центральном фронтоне часы в золочёной раме.
 gable(x,y-57,10,18)
 oval(beam,x,y-45,5,5) oval(gold,x,y-45,4,4)
 box(beam,x-2,y-45,3,1) box(beam,x,y-48,1,4)
 box(grain,x,y-63,1,6) oval(gold,x,y-62,1,1)
end

-- Подножия башен и заборов. Светлая листва только на левом крае
-- каждой ветви, чтобы нарисованные кусты не спорили с кронами леса.
local function hedge(x,y,rng)
 B.contact(x,y,9)
 for i=1,7 do
  local u,v=x+rng(16)-9,y-rng(6)
  local w=1+rng(3)
  oval(0x31332d,u,v,w+1,w)
  oval(0x5a701f,u,v-1,w,w-1)
  box(0xa6b53e,u-w+1,v-w,w,1)
  if i%3==0 then box(0xffc746,u,v-w,1,1) end
 end
end
local function capital(v,x,y,rng)
 shadow(x,y+6,97,85)
 -- Ближние кровли тёплые, а холодный силуэт цитадели читается в глубине.
 local side=rng(2)*2-3
 local king=x+side*8
 -- Галерея соединяет жилые этажи и отделяет двор от задней стены.
 box(night,x-72,y-26,144,32)
 box(shade,x-64,y-34,128,21)
 box(stone,x-64,y-34,128,2)
 for a=-60,60,8 do
  box(ink,x+a,y-28,5,12) box(stone,x+a,y-29,5,1)
 end
 tower(v,x-side*45,y-21,10,50+rng(8),27,15)
 tower(v,x+side*51,y-18,9,48,25)
 tower(v,king,y-17,15,69,37,18)
 tower(v,king+side*21,y-11,8,56,23)
 hall(x,y-3)
 tower(v,x-side*25,y-3,11,42+rng(7),26)
 tower(v,x+side*28,y-4,10,35+rng(5),21)
 for _,d in ipairs{-1,1} do
  tower(v,x+d*73,y-9,11,31,22)
  for i=1,3 do
   M.cottage(x+d*(95-i*14),y-11+i*9,32+rng(10),31+rng(11),rng(9999))
  end
  M.cottage(x+d*29,y+17,35,33,rng(9999))
  M.cottage(x+d*70,y+12,30,33,rng(9999))
 end
 for d=-1,1,2 do
  wall(x+d*96,y+9,x+d*57,y+27)
  wall(x+d*57,y+27,x+d*19,y+37)
  tower(v,x+d*96,y+9,10,25,0)
  tower(v,x+d*57,y+27,11,30,0)
 end
 wall(x-19,y+37,x+19,y+37)
 box(ink,x-8,y+19,17,20) oval(ink,x,y+20,8,7)
 box(shade,x-7,y+20,15,16) oval(shade,x,y+20,7,6)
 box(ink,x-6,y+21,13,17) oval(ink,x,y+21,6,6)
 for j=-4,4,2 do box(beam,x+j,y+17,1,6) end
 box(grain,x-5,y+20,11,1)
 for d=-1,1,2 do
  tower(v,x+d*18,y+36,10,35,23)
  box(0x952630,x+d*18-3,y+14,7,13)
  box(0xffc558,x+d*18-1,y+18,3,5)
  box(0xffc558,x+d*18-2,y+19,5,2)
  box(gold,x+d*8-1,y+28,3,4)
  box(lit,x+d*8,y+28,1,3)
  hedge(x+d*76,y+23,rng)
  hedge(x+d*48,y+33,rng)
  hedge(x+d*37,y+37,rng)
 end
end

local function fence(x,y,w,dy)
 for i=0,1 do
  line(beam,x,y-i*4,x+w,y+dy-i*4,2)
  line(grain,x,y-i*4-1,x+w,y+dy-i*4-1)
 end
 for i=0,w,8 do
  local h=y+i*dy/w
  box(ink,x+i-1,h-7,3,10)
  box(oak,x+i-1,h-7,2,9)
  box(sun,x+i-1,h-7,2,1)
 end
end

local function barrel(x,y)
 B.contact(x,y,5)
 box(ink,x-4,y-9,9,10)
 box(oak,x-3,y-9,6,9)
 box(grain,x-2,y-9,2,9)
 for i=-1,-6,-5 do box(beam,x-4,y+i,9,1) end
 oval(beam,x,y-9,4,2) oval(grain,x,y-10,3,1)
end

-- Хозяйства вытянуты вдоль дороги. Крыша амбара шире, солома
-- свисает неровной бахромой. По стене идёт ряд потемневших досок.
local function thatch(x,y,rng,barn)
 local w,h=barn and 25 or 15+rng(3),barn and 20 or 12
 local e=y-h
 shadow(x,y,w+3,h*2)
 -- Правый торец амбара развёрнут к полю, стойки уходят в тень.
 for i=0,8 do
  local a,b=x+w+i,y-round(i*.47)
  box(ink,a,b-h-2,1,h+2)
  box(i%5==1 and beam or 0x795032,a,b-h,1,h-2)
  box(beam,a,b-h-7,1,7)
 end
 box(ink,x-w,e,w*2,h+1)
 for i=-w+1,w-2 do
  local c=barn and mix(0x813e26,0xbe703c,rng(9)*.1) or 0xedc37a
  box(i%9==0 and beam or c,x+i,e,1,h-2)
 end
 for i=-1,1,2 do
  if barn then
   local a=x+i*5
   box(ink,a-5,e+3,10,h-2)
   box(beam,a-4,e+4,8,h-5)
   line(oak,a-4,e+5,a+3,y-2)
   line(oak,a+3,e+5,a-4,y-2)
  else
   window(x+i*10-1,y-8,3,4,true)
   box(ink,x-3,y-8,6,8) box(beam,x-2,y-7,4,6)
  end
 end
 local c=mix(0xcd8026,0xe8b948,rng(9)*.1)
 for i=-w-3,w+3 do
  local top=e-h+math.max(0,abs(i)-w+10)*h/14
  local bottom=e+rng(3)
  box(beam,x+i,top-1,1,bottom-top+2)
  local tone=mix(c,beam,rng(5)*.045+math.max(0,i/w)*.25)
  line(tone,x+i,top,x+i,bottom-1)
  box(sun,x+i,top,1,rng(3))
  box(grain,x+i,bottom-rng(6),1,2)
 end
 -- Более тёмная связка соломы на теневом торце, слева пучки
 -- выхватывает свет. Край снопов выступает над стенами.
 for j=0,h do
  local a=x+w-9+round(j*12/h)
  local b=e-h+j
  box(beam,a,b-2,10,4)
  box(0xa4602c,a,b-1,9,2)
  box(grain,a,b-1,2,2)
  box(0x784124,a+5,b-2,1,2)
 end
 box(beam,x-w+9,e-h-2,2*w-18,2)
 if barn then
  gable(x,e-14,10,13)
  box(ink,x-5,e-7,10,7)
  oval(grain,x,e-2,4,2)
  for i=-1,1,2 do window(x+i*16-2,e+5,4,6,false) end
  barrel(x+20,y+2)
 else
  box(beam,x+5,e-h-5,4,8) box(stone,x+5,e-h-5,2,7)
  box(ink,x+4,e-h-6,6,2)
  return x+7,e-h-7
 end
end

-- Боковые окна под красным скатом и открытая звонница над входом.
local function chapel(x,y)
 shadow(x,y,25,52)
 local a=x-11
 for i=0,34 do
  local u,t=a+i,y-round(i*.28)
  box(ink,u,t-23,1,25)
  box(0xe2b697,u,t-20,1,19)
  if i%9==0 then box(sun,u,t-18,2,16) end
  box(ink,u,t-38,1,18)
  box(i%6==1 and 0x99232e or 0xc03a2a,u,t-37,1,15)
  for k=0,3 do box(k==0 and 0xffbd68 or 0xe76939,u,t-37+k*4,1,1) end
 end
 for i=1,3 do
  local u,t=a+4+9*i,y-16-i*2
  oval(ink,u,t,2,2) window(u-1,t,3,9,i~=2)
 end
 box(ink,a-10,y-48,21,51)
 box(0xffedc6,a-9,y-46,15,47)
 box(0xc28c78,a+6,y-46,4,47)
 box(beam,a-10,y-29,21,2)
 box(grain,a-9,y-28,17,1)
 oval(ink,a-1,y-10,5,6) box(ink,a-6,y-10,11,12)
 box(beam,a-4,y-11,7,12) box(stone,a-8,y+1,16,2)
 oval(0xa33425,a-1,y-22,4,4) oval(gold,a-1,y-22,2,2)
 oval(ink,a-1,y-40,4,4) box(ink,a-5,y-40,9,10)
 box(oak,a-2,y-40,2,4) oval(gold,a-1,y-36,2,3)
 box(grain,a-4,y-34,7,2)
 box(beam,a-1,y-67,2,14) box(beam,a-4,y-64,8,2)
 box(gold,a-1,y-66,1,9) box(gold,a-4,y-64,7,1)
 for j=0,13 do
  box(ink,a-j,y-59+j,j*2+1,3)
  box(0xe94d2c,a-j,y-59+j,j,1)
  box(0x96212a,a,y-59+j,j,1)
  box(grain,a-j,y-59+j,1,1)
 end
end

local function village(v,x,y,rng)
 local d=rng(2)*2-3
 if v.style==2 then
  thatch(x-44*d,y-5,rng)
  thatch(x+9*d,y-9,rng,true)
  for i=0,2 do
   local a=x+d*(45+i*6)
   oval(0x81542b,a,y-i*2,7,9)
   oval(0xe9ab37,a-1,y-i*2-1,6,8)
   line(sun,a-4,y-i*2-5,a-2,y-i*2-8)
  end
  fence(x-46*d-24,y+12+d*4,48,-8*d)
  hedge(x-65*d,y+17,rng)
  thatch(x-32*d,y+19,rng)
  local sx,sy=thatch(x+35*d,y+12,rng)
  if rng(3)~=1 then effect(v,'smoke',sx,sy,.85) end
  barrel(x+58*d,y+16)
  hedge(x+62*d,y+20,rng)
  return
 elseif v.style==3 then
  M.cottage(x-45*d,y-14,38,35,rng(65535))
  M.cottage(x+47*d,y-12,33,31,rng(65535))
  chapel(x+7*d,y-5)
  local sx,sy=M.cottage(x-31*d,y+5,43,36,rng(65535))
  if rng(2)==1 then effect(v,'smoke',sx,sy,.75) end
  M.cottage(x+41*d,y+13,38,32,rng(65535))
  fence(x+46*d-22,y+25+d*4,40,-8*d)
  hedge(x-51*d,y+10,rng)
  hedge(x+60*d,y+19,rng)
  hedge(x-34*d,y+16,rng)
 else
  tower(v,x+d*11,y-12,8,35,23)
  for side=-1,1,2 do
   local a=x+side*(37+rng(6))
   M.cottage(a,y-12+rng(4),34+rng(8),35+rng(7),rng(65535))
   local sx,sy=M.cottage(x+side*(26+rng(5)),y+6+rng(5),40+rng(6),35+rng(10),rng(65535))
   if d==side then effect(v,'smoke',sx,sy,1) end
   if side==d or rng(3)==1 then
    M.cottage(x+side*59,y+11+rng(6),32+rng(4),28+rng(7),rng(65535))
   else
    fence(x+side*58-12,y+11,24,-side*4)
    for j=1,3 do
     oval(0x81542b,x+side*58+j*4-9,y+2-j*2,5,6)
     oval(0xecac38,x+side*58+j*4-10,y-j*2,4,5)
    end
   end
   local f=x+side*45
   fence(f-20,y+23+side*4,40,-8*side)
   barrel(f-15*side,y+18)
   hedge(f+side*21,y+23,rng)
  end
  return
 end
 -- На площади перед часовней стоит колодец под дощатым навесом.
 local a=x-d*14
 y=y+7
 shadow(a,y+13,7,15)
 oval(ink,a,y+13,7,3) box(shade,a-6,y+8,13,5)
 oval(stone,a,y+8,6,2) oval(ink,a,y+8,4,1)
 for j=-1,1,2 do box(beam,a+j*5-1,y-2,2,11) end
 for j=0,5 do box(j==5 and beam or oak,a-j-3,y+j-5,7+2*j,1) end
 box(grain,a-3,y-5,7,1)
end

local function inn(v,x,y,rng)
 local tx,ty=house(x,y+5,76,62,v.variant,roofs[rng(3)],true)
 effect(v,'smoke',tx,ty,1.35)
 -- Над входом выходит второй щипец. Порог расположен прямо на тропе,
 -- справа от него горит фонарь и висит вывеска с кружкой.
 box(beam,x-10,y-15,21,26)
 box(0xf1bd7a,x-8,y-14,17,19)
 gable(x,y-37,12,19)
 window(x-4,y-14,9,8,true)
 box(ink,x-6,y-3,13,16)
 box(beam,x-4,y,9,12)
 box(grain,x+2,y+6,2,2)
 box(shade,x-8,y+12,17,3) box(sun,x-8,y+12,17,1)
 box(ink,x-12,y-4,25,3) box(grain,x-12,y-5,25,1)
 barrel(x-33,y+13) barrel(x-24,y+15)
 fence(x+18,y+10,24,-4)
 hedge(x+33,y+11,rng)
 line(ink,x+22,y-16,x+33,y-26,2)
 box(ink,x+20,y-28,26,3) box(grain,x+20,y-28,24,1)
 for i=33,41,8 do box(ink,x+i,y-26,1,6) end
 box(ink,x+29,y-21,17,15)
 box(grain,x+30,y-20,15,13)
 box(ink,x+31,y-19,13,11)
 box(gold,x+33,y-16,7,7) box(lit,x+33,y-17,7,2) box(lit,x+34,y-18,4,1) box(oak,x+35,y-14,3,5)
 box(gold,x+40,y-15,3,1) box(gold,x+42,y-15,1,5) box(gold,x+40,y-11,3,1)
 box(ink,x+8,y-5,7,12) box(0xf57426,x+9,y-3,5,7)
 box(lit,x+10,y-2,3,5) effect(v,'lamp',x+11,y,1)
end

local draw={capital=capital,village=village,inn=inn}
function M.draw(v)
 v.fx={}
 draw[v.kind](v,round(v.x),round(v.y),random(v.variant,872))
end

-- Ветер слева направо. Фазу задают координаты, у соседних труб
-- клубы поднимаются неодновременно. Над бумагой остаются чернила.
function M.animate(v,time,paper)
 for _,e in ipairs(v.fx) do
  local x,y=e.x,e.y
  if e.kind=='smoke' then
   for i=0,6 do
    local t=(time*.28+e.phase+i/7)%1
    local u=x+(t*t*28+sin(t*10+e.phase)*2)*e.size
    local r=(1.5+t*3)*e.size
    oval(paper and 0x655042 or 0xffecd2,u,y-t*31*e.size,r,r*.78,.44*(1-t))
   end
  elseif e.kind=='banner' then
   for i=0,e.size do
    local j=y+round(sin(time*3+e.phase-i*.38)*1.5*i/e.size)
    local h=round((e.size-i)*.4)
    box(paper and 0x7b3324 or 0x9f1632,x+i,j+1,1,h+2)
    box(paper and 0xac4e28 or 0xff4c20,x+i,j,1,1+h*.66)
   end
  elseif not paper then
   local lum=1+.13*sin(time*4+e.phase)+.09*sin(time*7)
   for j=1,4 do oval(0xff8321,x,y,j*4,j*3,.12*lum) end
   box(lit,x-1,y-2,3,5)
  end
 end
end
return M
