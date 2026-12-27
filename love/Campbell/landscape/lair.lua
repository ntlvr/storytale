-- Логово Соляного князя. Обе версии замка собраны кистями комнаты
-- на целочисленной сетке один раз. На каждом кадре меняются только
-- вымпелы, огонь и искры. Начало координат — середина нижней ступени.
local B=require 'study.brush'
local random=require('rng').random
local g=love.graphics
local box,line,oval,mix,round=B.box,B.line,B.oval,B.mix,B.round
local abs,sin,floor=math.abs,math.sin,math.floor
local A={}
local soot,night,slate,mauve=0x0c0b1b,0x1c162c,0x373049,0x60536a
local rust,brass,ivory=0x884031,0xca7742,0xffedc5
local ruby,flame,hot=0xb4112a,0xff3e13,0xffc049
local ox,oy=128,190

-- Многогранная соль у основания. Тёмная сторона прозрачного камня
-- отражает стену, левое ребро обращено прямо к настольной лампе.
local function salt(x,y,w,h,lean,lit)
 for j=0,h do
  local t=j/h
  local a=x+round(t*lean)
  local k=math.max(1,round(w*math.min(.71+t*.52,(1-t)*4.1)))
  box(0x352942,a-k-1,y-j,2*k+3,1)
  box(0x685479,a-k,y-j,2*k+1,1)
  box(t>.77 and 0xffe9ce or 0xb3abcb,a-k,y-j,k+1,1)
  box(0xf9e2d8,a-k,y-j,math.max(1,k*.36),1)
  if j%6==0 then box(0xddc6e1,a,y-j,k*.7,1,.42) end
  if lit then box(0xef3b2e,a-k,y-j,2*k+1,1,(1-t)^3*.87) end
 end
end

-- Чёрный сланец обрывается уступами. Под каждым выступом есть
-- вертикальный скол, освещённая грань и трещина с тлеющим углём.
local function crag(x,y,w,h,rng,lit)
 local lean=rng(11)-6
 for j=0,h do
  local t=j/h
  local u=x+round(lean*t)
  local k=math.max(1,round(w*(1-.39*t-.44*t^6)+sin(j*.37)*.78))
  box(night,u-k,y-j,2*k+1,1)
  for i=-k,k do
   local q=i/k+t*.13+sin(j*.35)*.06
   local f=q<-.84 and .35 or q<-.38 and .71 or q<-.15 and .48 or
     q<.13 and .08 or q<.34 and .23 or q<.73 and .02 or .38
   local tone=f*(.5+.5*t)+.28*math.max(0,(t-.84)*6)+rng(8)*.014
   box(mix(0x151024,0x896079,tone),u+i,y-j,1,1)
  end
  if j>4 and j<h-2 and lit then
   box(0x91192a,u+round(k*.28+sin(j*.5)),y-j,2,1)
   if t<.7 then box(0xff5621,u+round(k*.28+sin(j*.5)),y-j,1,1) end
  end
 end
end

-- Заострённое окно с тонкой светящейся щелью. Гаснет вместе
-- с окном-розеткой над аркой, оставляя глубокий чёрный проём.
local function slit(x,y,h,lit)
 box(soot,x-2,y+2,5,h-2) box(soot,x-1,y,3,4)
 box(mauve,x-2,y+h,5,1)
 if lit then
  box(ruby,x-1,y+2,3,h-2)
  box(flame,x,y+1,1,h-2)
  box(hot,x,y+h-4,1,3)
  oval(flame,x,y+h-4,5,7,.14)
 end
end

-- Шпиль с неровным обгоревшим краем. На дальних башнях холодный
-- отсвет, на зубцах над бойницами — закопчённая медная обшивка.
local function tower(x,y,r,h,spike,rng,lit)
 local a=y-h
 for i=-r,r do
  local f=i/r
  local z=round((1-abs(f))*.28*r)
  local c=f<-.82 and slate or f<-.31 and mauve or f<.32 and 0x44394d or f<.72 and night or 0x30233c
  box(soot,x+i,a+z,1,h)
  if abs(i)<r then
   box(c,x+i,a+z+2,1,h-5)
   for j=4,h-5,4 do
    local chip=(i+floor(j/4)*3)%8
    if chip==0 then box(soot,x+i,a+z+j,1,3,.34)
    else box(chip<4 and ivory or soot,x+i,a+z+j,1,1,.16) end
   end
   for j=3,h-3,18 do
    box(soot,x+i,a+z+j,1,3)
    box(f<-.2 and brass or rust,x+i,a+z+j,1,1)
   end
  end
 end
 for j=9,h-8,18 do
  slit(x,a+j+1,10,lit)
  if r>8 then
   slit(x-round(r*.62),a+j,9,lit)
   slit(x+round(r*.62),a+j,9,lit)
  end
 end
 for d=-1,1,2 do
  local u=x+d*r
  line(soot,u,a+7,u+d*3,a-8,3)
  line(d<0 and brass or rust,u-1,a+4,u+d*3-1,a-9)
 end
 for j=0,spike do
  local t=j/spike
  local w=round((r+1)*(.62*t+.38*t^4))
  local v=a-spike+j
  local row=j%6==0
  box(soot,x-w-1,v,2*w+3,1)
  box(row and 0x302039 or 0x241b35,x-w,v,round(w*1.54),1)
  box(row and 0x724656 or 0x453347,x-w,v,w,1)
  if j%5~=4 then box(j%6==1 and brass or mauve,x-w,v,math.max(1,w*.28),1) end
  if w>6 and rng(3)==1 then box(night,x-rng(w)+1,v,2,1) end
 end
 box(soot,x-r-2,a+1,2*r+5,2)
 box(rust,x-r-2,a,2*r+5,1)
 box(brass,x-r-2,a,r+2,1)
end

-- Два крыла сходятся к воротам. Арки в перспективе поднимаются
-- к краям пропасти, бойницы чередуются с ребрами жёсткости.
local function wing(d,lit)
 for i=10,85 do
  local x=d*i
  local y=-24-round(i*.23)
  local h=49-round(i*.21)
  local c=d<0 and 0x4e394a or 0x2c2138
  box(soot,x,y-h-1,1,h+1)
  box(c,x,y-h+2,1,h-4)
  for j=6,h-2,4 do
   box((floor(j/4)*3+i)%7<2 and mauve or night,x,y-j,1,1,.54)
  end
  if i%10<5 then
   box(night,x,y-h-6,1,10)
   box(d<0 and brass or rust,x,y-h-6,1,1)
  end
  if i%10==6 then
   box(soot,x,y-h+2,2,h-4)
   box(mauve,x-1,y-h+3,1,h-5)
  end
  box(soot,x,y-h+3,1,3)
  box(rust,x,y-h+3,1,1)
 end
 for i=21,71,10 do slit(d*i,-63,14,lit) end
end

local function gate(lit)
 -- Круглая розетка с соляным ромбом в центре.
 oval(soot,0,-66,17,17) oval(mauve,0,-66,15,15)
 oval(0x170e24,0,-66,13,13)
 for j=-10,10 do
  local k=round((10-abs(j))*.72)
  box(lit and ruby or slate,-k-1,-66+j,k*2+3,1)
  box(lit and flame or night,-k,-66+j,2*k+1,1)
  box(lit and hot or mauve,-k,-66+j,k,1)
 end
 for d=-1,1,2 do
  line(brass,d*12,-72,d*16,-83,2)
  line(rust,d*11,-73,d*4,-89,2)
 end
 -- Свет из глубины падает на порог, ниже видны отдельные ступени.
 for j=0,33 do
  local w=round(math.min(1,j/12)*12)
  box(soot,-w-4,-49+j,2*w+9,1)
  box(mauve,-w-3,-49+j,3,1)
  box(0x352537,w+1,-49+j,3,1)
  if lit then
   box(mix(0x530819,flame,(j/33)^1.8),-w,-49+j,2*w+1,1)
   box(mix(0x120a18,0xff9b28,(j/33)^3),-w*.72,-49+j,w*1.42,1)
  end
 end
 for j=-8,8,4 do
  box(soot,j-1,-39,2,7+abs(j))
 end
 for j=0,7 do
  local w=13+j
  box(soot,-w,-15+2*j,2*w+1,2)
  box(lit and mix(0xef6e35,mauve,j/8) or mauve,-w,-15+j*2,2*w+1,1)
 end
end
-- Ширина силуэта 234, высота 175. Вместо отдельного фундамента
-- передние башни уходят в скалу. Оставляем ось x=0 для входа.
local function build(lit)
 return B.canvas(function()
  g.translate(ox,oy)
  local rng=random(836,144)
  for j=1,5 do oval(soot,4,-35,112-j*2,34-j,.16) end
  for i=-4,4 do crag(i*19,-35,17,41+rng(23),rng,lit) end
  for d=-1,1,2 do
   salt(d*79,-50,10,48,17*d,lit)
   salt(d*90,-48,7,36,20*d,lit)
   tower(58*d,-46,10,46+d*5,30,rng,lit)
  end
  tower(-32,-55,11,54,33,rng,lit)
  tower(32,-54,12,48,36,rng,lit)
  tower(0,-51,17,74,49,rng,lit)
  for d=-1,1,2 do
   wing(d,lit)
   tower(d*80,-40,10,36,22,rng,lit)
   tower(d*44,-32,11,42,30,rng,lit)
   tower(d*21,-17,10,59,26,rng,lit)
   for i=1,5 do
    local j=13+i*17
    crag(d*j,-6-round(j*.22),11+rng(5),16+rng(15),rng,lit)
   end
   salt(d*98,-22,7,39,12*d,lit)
   salt(d*87,-21,8,28,-3*d,lit)
   salt(d*103,-21,5,17,9*d,lit)
   salt(d*39,-12,6,25,11*d,lit)
   salt(d*32,-11,5,17,-3*d,lit)
   crag(d*41,-10,13,9,rng,lit)
   crag(d*96,-20,15,10,rng,lit)
   -- Висячие штандарты с выцветшим гербом.
   local u=62*d
   box(soot,u-6,-64,13,23)
   box(lit and ruby or slate,u-5,-63,11,19)
   box(rust,u-7,-65,15,2)
   for j=-4,4 do
    local k=4-abs(j)
    box(lit and ivory or mauve,u-k,-54+j,2*k+1,1)
   end
   box(night,u-1,-56,3,5)
   for j=0,5 do box(lit and ruby or slate,u-5+j,-44+j,11-2*j,1) end
   box(soot,d*32-1,-155,2,22)
   if lit then box(brass,d*32-1,-155,1,12) end
  end
  gate(lit)
 end,256,192)
end

function A.new()
 return {bright=build(true),dark=build(false)}
end

local function flag(x,y,t)
 for j=0,26 do
  local wave=round(sin(j*.3-t*3)*j*.14)
  local h=round((1-j/30)*12)
  local k=j>15 and round((j-15)*.33) or 0
  local u,v=x+j,y+wave
  box(soot,u,v,1,h+1)
  box(j%12<5 and 0xa41633 or 0x81142d,u,v,1,h)
  box(0xeb3921,u,v,1,1)
  if j>4 and j<12 then
   local a=4-abs(8-j)
   box(ivory,u,v+5-a,1,2*a)
  end
  if k>0 then box(soot,u,v+h+2,1,1) end
 end
end

-- При победе и флаги, и жар исчезают. Никаких случайных частиц
-- в обновлении, в фазе пламени участвуют только часы экрана.
function A.draw(atlas,x,y,time,defeated)
 g.push('all')
 g.translate(round(x),round(y))
 g.setColor(1,1,1,1)
 g.setBlendMode('alpha','premultiplied')
 g.draw(defeated and atlas.dark or atlas.bright,-ox,-oy)
 if not defeated then
  g.setBlendMode('alpha','alphamultiply')
  for d=-1,1,2 do
   flag(d*32,-155,time+d)
   for j=1,13 do
    local t=(time*.5+j*.651)%1
    local u=d*(15+j%5*16)+sin(t*6+j)*7+t*8
    local v=-20-j%3*7-t*(35+j%7*6)
    box(j%2==1 and hot or flame,u,v,1+j%2,2,sin(t*math.pi))
   end
  end
  local pulse=.96+.12*sin(time*4)+.10*sin(time*8.6)
  for j=1,5 do
   oval(0xff4310,0,-23,j*6,j*4,pulse*.093)
   oval(0xff3713,0,-66,j*4,j*4,pulse*.086)
  end
 end
 g.pop()
end
function A.close(atlas)
 atlas.bright:release() atlas.dark:release()
end
return A
