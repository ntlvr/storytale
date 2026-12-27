-- Фигурки автора. У каждой две независимые гравюры: целая сценка для
-- пустого участка и маленький знак для события среди существующих домов.
-- Начало координат в обоих случаях под ногами, поэтому камеру и высоту
-- рельефа учитывает только экран. Ни игра, ни сеть дорог здесь не меняются.
local B=require 'study.brush'
local Town=require 'landscape.town'
local g=love.graphics
local box,line,oval,mix=B.box,B.line,B.oval,B.mix
local sin,cos,abs,floor=math.sin,math.cos,math.abs,math.floor
local ink,coal,wood,oak=0x191729,0x352331,0x6c3930,0xb76436
local gold,honey,sun,white=0xd78a35,0xffbe52,0xffde88,0xfff2c0
local blood,red,rose=0x7a2033,0xd62e2a,0xff6633
local steel,silver,frost=0x526080,0x90aac1,0xcde3dd
local sea,sage,mint=0x174447,0x228770,0x83db99
local M={}

-- Замкнутые многоугольники рисуем полосами в один целый пиксель.
-- Так косые грани металла, ткани и камня совпадают при любом зуме.
local function fill(c,p)
 local ymax,ymin=-100,100
 for j=2,#p,2 do ymax=math.max(ymax,p[j]) ymin=math.min(ymin,p[j]) end
 for y=math.ceil(ymin),floor(ymax) do
  local hits={}
  local u,v=p[#p-1],p[#p]
  for j=1,#p,2 do
   local a,b=p[j],p[j+1]
   if (v<=y and b>y) or (b<=y and v>y) then
    hits[#hits+1]=B.round(u+(a-u)*(y-v)/(b-v))
   end
   u,v=a,b
  end
  table.sort(hits)
  for j=1,#hits-1,2 do box(c,hits[j],y,hits[j+1]-hits[j]+1,1) end
 end
end
local function bar(x,y,u,v,w)
 line(ink,x,y,u,v,w)
 line(wood,x,y-1,u,v-1,w-2)
 line(gold,x-1,y-2,u-1,v-2)
end
local function grit(x,y,w)
 B.contact(x,y,w)
 for i=1,17 do
  local u=x+sin(i*8.7)*w
  local v=y+cos(i*7.6)*4
  box(ink,u,v,2+i%3,2,.66)
  box(i%2==0 and 0xb3a179 or 0x7c8364,u,v-1,2+i%3,1)
 end
end
local function tuft(x,y,size)
 for i=1,12 do
  local u=x+cos(i*2.4)*size
  local v=y-abs(sin(i*1.3))*size
  oval(0x203532,u,v,4,4)
  oval(i%3==1 and 0x396630 or 0x528439,u-1,v-1,4,3)
  box(i%2==0 and 0xc1bd50 or 0x92af3e,u-4,v-3,4,2)
 end
end
local function bolt(x,y)
 oval(ink,x,y,2,2) box(gold,x-1,y-1,3,3) box(white,x-1,y-1,2,1)
end
local function star(x,y,r)
 line(sun,x-r,y,x+r,y)
 line(sun,x,y-r,x,y+r)
 box(white,x-1,y-1,3,3)
end

-- Огонь имеет наружный рваный силуэт, две тонкие кромки и белое ядро.
-- Все языки остаются в кэше, на кадре добавляем только несколько искр.
local function flame(x,y,w,h)
 local function tongue(c,a,b,r,k,lean)
  for j=0,k do
   local t=j/k
   local z=math.max(0,B.round(r*(1-t*t)*(.4+.63*sin(t*3.6))))
   local u=a+lean*t+sin(t*7.5)*t*r*.6
   box(c,u-z,b-j,z*2+1,1)
  end
 end
 for j=1,2 do
  local c=j==1 and blood or rose
  local a=y+3-j*2
  local r=w+3-j*2
  tongue(c,x,a,r*.65,h,-w*.27)
  tongue(c,x-w*.47,a,r*.54,floor(h*.63),-w*.5)
  tongue(c,x+w*.5,a,r*.52,floor(h*.76),w*.42)
 end
 tongue(0xff9e16,x,y-1,w*.69,floor(h*.75),w*.31)
 tongue(0xffef61,x,y,w*.47,floor(h*.54),-w*.36)
 tongue(white,x,y,w*.28,floor(h*.26),0)
end
local function wheel(x,y,r)
 oval(ink,x,y,r+1,r+1) oval(oak,x,y,r,r)
 oval(honey,x-1,y-1,r-1,r-1) oval(coal,x,y,r-2,r-2)
 for j=0,3 do
  local dx,dy=(r-2)*cos(j*.7854),(r-2)*sin(j*.7854)
  line(wood,x-dx,y-dy,x+dx,y+dy,3)
  line(0xcd8947,x-dx,y-dy-1,x+dx,y+dy-1)
 end
 bolt(x,y)
end

local function alarm(x,y)
 for i=0,2 do
  local w=6-i*2
  local a=y-34+i*2
  local c=({ink,0xbd4d20,0xffdd5a})[i+1]
  fill(c,{x-w,a,x+w,a,x+w-2,y-9-i,x-w+2,y-9-i})
  oval(c,x,y-4,w,w)
 end
 box(white,x-2,y-30,2,9)
end
local function rescue()
 -- Кузов перевёрнут набок, ось сломана. Пурпурная лента зацепилась
 -- за оглоблю. Над повозкой тот же знак тревоги, что и над деревней.
 grit(0,-2,30)
 tuft(-25,-1,6)
 bar(-15,-6,30,-36,6)
 bar(-8,-3,34,-20,4)
 fill(ink,{-29,-17,3,-32,19,-13,-13,1})
 for j=0,4 do
  local x,y=-26+j*3,-17+j*3
  line(j%2==0 and oak or wood,x,y,x+28,y-12,4)
  line(0xe19452,x,y-2,x+27,y-14)
 end
 bar(-21,-21,-9,-6,4) bar(-1,-29,11,-14,4)
 wheel(-17,-25,11)
 wheel(16,-9,9)
 fill(0x58235f,{24,-34,29,-37,35,-26,30,-17,30,-25})
 line(0xed7ab2,25,-35,32,-26,2)
 line(0xfa9cb8,31,-26,30,-20)
 alarm(6,-31)
end
local function revenge()
 grit(0,-2,32)
 fill(ink,{-21,0,-14,-42,8,-42,15,0})
 for i=-15,10,5 do bar(i,-2,i*.70,-38+sin(i)*5,5) end
 bar(-16,-12,12,-14,5) bar(-15,-33,11,-29,5)
 flame(13,-7,15,45)
 flame(-21,-6,8,28)
 -- У обгоревшего крыла уцелели только продольные рейки.
 for j=0,3 do
  local a=j*math.pi*.5+.61
  local dx,dy=cos(a),sin(a)
  local x,y=-6,-38
  local length=j==0 and 18 or 30
  bar(x,y,x+dx*length,y+dy*length,5)
  for i=10,length-1,3 do
   local u,v=x+dx*i,y+dy*i
   local w=j==0 and 3 or 8-i%3
   line(ink,u,v,u+dy*w,v-dx*w,3)
   line(i%2==0 and 0x925437 or 0x603027,u,v-1,u+dy*w,v-1-dx*w,2)
  end
 end
 bolt(-6,-38)
 oval(ink,6,-6,15,8) oval(0x615969,6,-8,15,7)
 oval(0xb4a08a,6,-10,15,5) oval(coal,6,-10,5,2)
 line(0x7c624e,10,-10,17,-14)
 box(0xfbd692,-5,-13,8,1)
end

-- Клыки на переднем плане, за ними скулы. Каска имеет холодную правую
-- грань и узкую полоску тёплого отражения со стороны лампы.
local function orc(x,y)
 oval(ink,x,y,15,15)
 box(ink,x-11,y+3,23,13)
 for _,d in ipairs{-1,1} do
  line(ink,x+d*10,y+6,x+d*18,y-1,5)
  line(0x8caa48,x+d*10,y+6,x+d*17,y-1,2)
 end
 box(0x4e682e,x-11,y,23,9)
 box(0x85a540,x-10,y+1,12,7)
 box(0x5f7926,x-9,y+8,19,6)
 box(0x9baf3c,x-9,y+9,10,5)
 line(ink,x-9,y+8,x+9,y+8,3)
 for d=-1,1,2 do
  line(ink,x+8*d,y+10,x+7*d,y+5,4)
  line(white,x+8*d,y+10,x+7*d,y+5,2)
  line(ink,x+11*d,y-6,x+18*d,y-13,5)
  line(ink,x+18*d,y-13,x+17*d,y-18,4)
  line(sun,x+11*d,y-6,x+18*d,y-13,3)
  line(white,x+18*d,y-13,x+17*d,y-18,2)
 end
 oval(ink,x,y-7,14,9) oval(steel,x,y-7,12,8)
 oval(silver,x-5,y-10,6,4) box(ink,x-14,y-6,29,7)
 box(oak,x-13,y-5,27,4) box(honey,x-12,y-5,17,1)
 box(oak,x-2,y-15,5,16) box(sun,x-2,y-15,2,14)
 bolt(x,y-3)
 for d=-1,1,2 do
  line(ink,x+3*d,y+3,x+10*d,y+1,4)
  box(rose,x+6*d-1,y+2,3,2)
  box(sun,x+6*d,y+2,2,1)
 end
end
local function fire()
 grit(0,-1,32)
 flame(-19,-11,10,42) flame(14,-17,14,44)
 for i=-3,3 do
  local x=i*9
  local t=-31+sin(i*19)*10
  bar(x,-3,x,t,9)
  fill(ink,{x-5,t,x,t-10,x+4,t})
  fill(gold,{x-4,t,x,t-8,x,t})
 end
 bar(-30,-7,30,-13,6)
 orc(0,-24)
 flame(23,-2,10,23)
end

local function skull(x,y)
 oval(ink,x,y-1,12,10)
 oval(0xb39172,x,y-2,10,8) oval(white,x-2,y-3,8,7)
 box(ink,x-7,y+3,15,8) box(0xf0d696,x-6,y+2,13,7)
 for d=-1,1,2 do
  oval(ink,x+5*d,y,3,3)
  box(0x6cf4bb,x+5*d-1,y,2,1)
 end
 box(coal,x-1,y+2,3,3)
 for i=-4,4,4 do box(wood,x+i,y+7,1,3) end
end
local function crypt()
 grit(0,0,32)
 box(ink,-25,-34,51,31)
 box(sea,-12,-26,25,23)
 for j=0,6 do oval(0x25c19d,0,-9,13-j,15-2*j,.21) end
 for i=-6,6,4 do box(coal,i,-24,2,21) end
 for d=-1,1,2 do
  local x=19*d
  box(ink,x-7,-33,15,31)
  for j=1,4 do
   box(steel,x-6,-36+j*7,13,6) box(silver,x-6,-36+j*7,6,6)
   box(frost,x-6,-36+j*7,11,1)
  end
  box(ink,x-9,-8,19,7) box(steel,x-8,-7,17,5)
  box(silver,x-8,-7,16,2)
 end
 box(ink,-29,-39,59,7) box(silver,-28,-38,57,3)
 box(ink,-4,-65,9,19) box(ink,-10,-60,21,7)
 box(silver,-2,-64,5,18) box(frost,-9,-59,18,3)
 fill(ink,{-31,-38,0,-57,31,-38})
 fill(steel,{-27,-39,0,-54,27,-39})
 line(frost,-30,-39,0,-56,2)
 line(silver,0,-56,30,-39,2)
 skull(0,-40)
 for j=1,3 do
  box(ink,-9-j*3,-9+3*j,18+j*6,4)
  box(steel,-8-j*3,-9+3*j,16+j*6,3)
  box(0x71c3bb,-7-j*3,-9+3*j,14+j*6,1)
 end
 tuft(25,-3,5) tuft(-23,-1,6)
end

local function hood(x,y)
 fill(ink,{x-18,y+14,x-15,y-9,x-8,y-16,x+5,y-19,x+14,y-9,x+17,y+14,x,y+18})
 fill(blood,{x-16,y+13,x-13,y-9,x-7,y-15,x+4,y-17,x+12,y-8,x+15,y+11,x,y+16})
 fill(red,{x-15,y+6,x-12,y-9,x-5,y-14,x+3,y-16,x+8,y-10,x,y-11})
 line(rose,x-11,y-9,x-5,y-14,2)
 fill(ink,{x-13,y+5,x-9,y-6,x,y-11,x+10,y-6,x+13,y+5,x,y+13})
 for d=-1,1,2 do
  line(0xff9724,x+d*4,y,x+d*9,y-3,2)
  box(white,x+d*6-1,y-2,2,2)
 end
 fill(0x513442,{x-10,y+4,x,y+2,x+10,y+4,x+2,y+10})
 line(0x9e5251,x-8,y+3,x+5,y+6)
end
local function raid()
 B.contact(0,0,32)
 tuft(21,-12,9)
 bar(-25,-14,-12,-26,5)
 fill(ink,{-22,-22,-35,-39,-30,-61,-23,-43,-13,-30})
 fill(steel,{-22,-25,-33,-39,-30,-56,-25,-42,-15,-30})
 line(white,-32,-39,-30,-55,2)
 line(silver,-31,-39,-21,-27,3)
 bar(-26,-23,-12,-34,4)
 fill(ink,{-24,-3,-20,-24,-5,-37,13,-36,24,-19,22,-3})
 fill(wood,{-8,-4,-12,-23,13,-30,20,-4})
 line(oak,-12,-23,14,-6,4)
 hood(1,-41)
 oval(ink,-18,-18,8,7) oval(oak,-19,-19,5,5)
 tuft(-24,-3,8) tuft(19,-4,10) tuft(4,0,6)
end

local function mug(x,y)
 box(ink,x+6,y-9,14,19) box(honey,x+7,y-7,11,15)
 box(ink,x+8,y-4,7,9)
 box(ink,x-13,y-14,25,30) box(oak,x-11,y-11,21,25)
 for j=0,2 do
  box(j==2 and gold or honey,x-10+j*7,y-9,5,19)
  box(j==2 and oak or sun,x-10+j*7,y-8,2,17)
 end
 for j=-8,11,19 do
  box(ink,x-12,y+j,23,4)
  box(silver,x-11,y+j+1,18,2)
  box(white,x-11,y+j+1,9,1)
 end
 oval(ink,x-6,y-12,8,6) oval(ink,x+5,y-13,8,6)
 oval(white,x-6,y-12,7,5) oval(white,x+5,y-13,7,5)
 oval(white,x-2,y-15,5,5) oval(white,x-7,y-9,3,6)
end
local function inn()
 grit(0,-2,29)
 Town.cottage(-7,-6,54,52,96)
 bar(8,-43,31,-43,5) bar(10,-42,10,-25,5)
 line(ink,14,-43,14,-30,2) line(ink,26,-43,26,-30,2)
 -- Деревянная вывеска повторяет форму кружки над трактиром.
 mug(15,-20)
 for i=0,1 do
  local x,y=-27+i*11,-1-4*i
  oval(ink,x,y,7,3) box(wood,x-6,y-11,13,11)
  box(oak,x-5,y-11,6,11) box(honey,x-4,y-11,2,11)
  for j=-10,-3,7 do box(ink,x-6,y+j,13,2) end
  oval(ink,x,y-12,6,2) oval(gold,x,y-13,5,1)
 end
end
local function cross(x,y)
 for j,c in ipairs{ink,sea,mint,white} do
  local w,r=9-j*2,20-j*2
  box(c,x-w,y-r,2*w+1,2*r+1)
  box(c,x-r,y-w,2*r+1,2*w+1)
 end
end
local function medic()
 grit(0,-1,31)
 box(ink,-23,-28,46,27)
 box(0xeab778,-21,-25,42,22) box(0xb47d55,6,-25,15,22)
 for _,x in ipairs{-20,-7,6,18} do box(wood,x,-26,3,24) end
 box(ink,-12,-19,13,18) box(sea,-10,-18,9,15)
 box(gold,-4,-12,2,2)
 for j=0,29 do
  local w=floor(6+j*.89)
  box(ink,-w-1,j-57,2*w+3,3)
  box(j%5==0 and 0x47946a or sage,-w,j-57,2*w,1)
  box(j%5==0 and sage or sea,4,j-57,w-3,1)
  box(mint,-w,j-57,4,1)
 end
 box(wood,-6,-60,13,4) box(sun,-6,-60,9,1)
 cross(-5,-38)
 tuft(-23,-1,7) tuft(22,-1,7)
 -- Красный настой в пузатом флаконе у входа.
 oval(ink,13,-11,10,10) oval(0xb5e9cd,13,-11,8,8)
 oval(blood,13,-9,7,6) oval(red,11,-10,5,5)
 box(ink,8,-26,11,11) box(mint,10,-25,7,9)
 box(white,10,-24,2,7) box(gold,9,-27,9,4)
 box(white,7,-14,2,5)
end

local function shield(x,y)
 for j,c in ipairs{ink,honey,oak,0x26375b} do
  local a,b=17-j,20-j
  fill(c,{x-a,y-b+3,x,y-b-1,x+a,y-b+3,x+a-1,y+4,x+a-6,y+b-5,
    x,y+b+1,x-a+6,y+b-5,x-a+1,y+4})
 end
 fill(steel,{x-12,y-11,x,y-15,x,y+15,x-10,y+9})
 for j=0,7 do
  local a=j*math.pi*.25
  line(gold,x,y-1,x+cos(a)*10,y-1+sin(a)*10,2)
 end
 oval(honey,x,y-1,6,6) oval(sun,x-1,y-2,4,4)
 box(white,x-2,y-4,3,2)
end
local function ally()
 B.contact(0,0,25)
 fill(ink,{-26,-2,-11,-41,8,-44,26,-2})
 fill(sea,{-24,-4,-11,-37,5,-31,19,-4})
 for d=-1,1,2 do
  box(ink,8*d-5,-21,12,22) box(steel,8*d-3,-17,6,14)
  box(wood,8*d-4,-5,9,4)
 end
 oval(ink,0,-26,19,18) oval(steel,-2,-27,16,14)
 oval(silver,-6,-31,10,8)
 -- Рыжая коса выходит из-под воротника. Голова чуть повёрнута
 -- вправо, в сторону щита. Стальное остриё остаётся на свету слева.
 oval(ink,-1,-49,15,16) oval(0x9f3d29,-1,-50,14,14)
 oval(0xef8f36,-5,-53,9,9)
 oval(wood,2,-47,11,12) oval(0xf1ae6d,3,-47,10,11)
 fill(0xb84125,{-12,-45,-8,-58,5,-62,13,-52,5,-56,-4,-49})
 box(ink,0,-48,3,4) box(ink,9,-48,2,4)
 box(white,0,-48,1,1) box(white,9,-48,1,1)
 box(wood,4,-40,4,1)
 line(sea,-10,-37,4,-32,6) line(mint,-8,-39,4,-34,2)
 for i=1,6 do
  local x,y=-12-i%2*3,-47+i*4
  oval(ink,x,y,4,4) oval(0xc95425,x,y,3,3) box(honey,x-2,y-2,3,2)
 end
 bar(-23,-12,-23,-24,5)
 fill(ink,{-27,-19,-27,-44,-23,-55,-19,-44,-19,-19})
 box(silver,-26,-44,6,24) box(white,-26,-44,2,23)
 line(white,-26,-44,-23,-52)
 bar(-31,-20,-15,-20,4)
 bolt(-23,-16)
 shield(14,-19)
end

local function pennon(x,y,w,h)
 bar(x,y,x,y-h,5)
 bolt(x,y-h-1)
 for j=0,w do
  local t=j/w
  local u=y-h+5+sin(t*7)*2+t*2
  local r=h*.46*(1-t*.67)
  if t>.8 then r=r+abs((t-.9)*10)*3 end
  box(blood,x+j,u,1,r+2)
  box(j<w*.44 and rose or red,x+j,u,1,r-1)
  box(honey,x+j,u,1,1)
  box(gold,x+j,u+r-1,1,1)
 end
 star(x+floor(w*.32),y-h+5+h*.21,math.ceil(h*.07))
end
local function flag()
 grit(-10,-1,18)
 pennon(-12,-3,42,58)
 tuft(-20,0,4)
end
local function erase()
 -- Перо с вычеркнутой строкой. Игрок убирает уже поставленное место.
 B.contact(0,-1,26)
 line(ink,-21,-6,23,-6,6) line(honey,-20,-7,22,-7,2)
 fill(ink,{-20,-11,-12,-41,2,-56,29,-65,23,-37,6,-20})
 for i=1,38 do
  local t=i/38
  local x,y=-14+40*t,-18-43*t
  local w=math.min(1,t*3,(1-t)*6)*11
  if i%8==0 then w=w*.45 end
  line(white,x,y,x-w,y-w*.75,2)
  line(silver,x,y,x+w,y+w*.72,2)
 end
 line(wood,-24,-4,24,-60,3)
 line(sun,-25,-5,24,-61)
 line(ink,-24,-52,24,-13,9)
 line(red,-24,-52,24,-13,6)
 line(rose,-24,-54,24,-15,2)
end
local function grave()
 grit(0,-2,32)
 oval(wood,1,-1,27,6) oval(0xb47d4b,-3,-3,24,5)
 oval(ink,-2,-38,20,20) box(ink,-22,-39,41,34)
 oval(steel,-2,-38,18,18) box(steel,-20,-39,37,31)
 oval(silver,-5,-37,15,18) box(silver,-20,-39,31,31)
 oval(steel,-5,-36,13,15) box(steel,-18,-36,27,26)
 box(frost,-7,-46,5,24) box(frost,-14,-39,19,5)
 for i=1,2 do box(ink,-14,-21+i*4,17,2) end
 box(ink,-25,-9,47,8) box(steel,-24,-7,45,5)
 box(silver,-24,-8,41,2)
 line(coal,8,-54,4,-46) line(coal,4,-46,6,-40) line(coal,6,-40,2,-36)
 line(frost,-18,-49,-12,-54)
 for j=0,14 do
  local x=-18+(j*43)%32
  box(j%2==0 and coal or frost,x,-28+j,2,1,.39)
 end
 tuft(-23,-2,5)
 for i=1,4 do
  local x,y=6+i*4,-6-abs(sin(i))*12
  line(sea,23,0,x,y,2)
  oval(blood,x,y,4,4) oval(red,x-1,y-1,3,3) box(rose,x-2,y-3,3,2)
 end
end
local function rings()
 for j=-1,1,2 do
  local x,y=j*7,-17+j*3
  for i=0,6 do
   local r=11+(3-i)*.79
   local c=({ink,oak,honey,white,honey,gold,ink})[i+1]
   for k=1,99 do
    local a=k*.064
    if j<0 or a<2.3 or a>3.4 then box(c,x+cos(a)*r,y+sin(a)*r,2,2) end
   end
  end
 end
 star(10,-29,6)
end
local function tent()
 B.contact(0,0,32)
 bar(0,-42,0,-62,4)
 line(rose,1,-62,14,-59,4)
 for d=-1,1,2 do
  bar(d*28,-1,d*28,-30,4)
  fill(blood,{d*4,-26,d*28,-30,d*29,0,d*19,-1,d*24,-9})
  line(0xff9181,d*7,-24,d*26,-9,3)
  bolt(d*25,-8)
  tuft(d*25,0,4)
 end
 for i=0,24 do
  local w=4+floor((i/24)^1.35*29)
  for k=-w,w do
   local band=floor(k*3.5/w+.5)
   local c=band%2==0 and (k<0 and white or sun) or (k<0 and rose or red)
   box(c,k,-51+i,1,2)
  end
 end
 for j=-3,3 do
  oval(wood,j*9,-27,5,5)
  oval(j%2==0 and white or red,j*9,-28,5,4)
 end
 box(honey,-33,-29,67,2)
 star(0,-52,4)
 for j=-3,3 do
  local y=-16-abs(j)^2
  line(wood,j*7-4,y-1,j*7+4,y,2)
  oval(honey,j*7,y,2,3) box(white,j*7-1,y-1,2,3)
 end
end
local function plain()
 grit(0,-2,28)
 bar(18,-4,17,-36,6)
 bar(18,-20,30,-32,3)
 for i=1,4 do tuft(18+cos(i*3.8)*9,-40+i*3,7) end
 Town.cottage(-7,-6,54,56,20)
 tuft(24,-1,5)
end

-- Квадраты одинаковы, но точка опоры сдвинута вниз. 74 пикселя
-- сверху вмещают самый высокий флаг с навершием, 22 снизу — тень.
local figures={
 {'rescue',rescue,function() alarm(0,-4) end},
 {'revenge',revenge,function() flame(0,-2,15,38) end},
 {'fire',fire,function() orc(0,-18) end},
 {'crypt',crypt,function() skull(0,-17) end},
 {'raid',raid,function() hood(0,-20) end},
 {'inn',inn,function() mug(-3,-18) end},
 {'medic',medic,function() cross(0,-20) end},
 {'ally',ally,function() shield(0,-21) end},
 {'flag',flag,function() pennon(-10,-2,29,37) end},
 {'erase',erase,function()
  for i=-1,1,2 do
   line(ink,-13,-19-14*i,13,-19+14*i,10)
   line(red,-13,-19-14*i,13,-19+14*i,7)
   line(rose,-13,-20-14*i,13,-20+14*i,2)
  end
 end},
 {'grave',grave,function()
  box(ink,-6,-39,13,38) box(ink,-15,-30,31,11)
  box(silver,-4,-37,9,34) box(silver,-13,-28,27,7)
  box(frost,-4,-37,3,34) box(frost,-13,-28,27,3)
 end},
 {'tent',tent,rings},
 {'plain',plain,function() Town.cottage(0,-6,35,35,20) end}
}
local cw,ch,ox,oy=96,96,48,74
function M.new()
 local cols=7
 local w,h=cw*cols,ch*4
 local atlas={full={},sign={}}
 atlas.canvas=B.canvas(function()
  g.setBlendMode('alpha','alphamultiply')
  for i,f in ipairs(figures) do
   for j=0,1 do
    local u,v=((i-1)%cols)*cw,(floor((i-1)/cols)+j*2)*ch
    g.push() g.translate(u+ox,v+oy)
    f[2+j]()
    g.pop()
    local group=j==1 and atlas.sign or atlas.full
    group[f[1]]=g.newQuad(u,v,cw,ch,w,h)
   end
  end
 end,w,h)
 return atlas
end
function M.draw(atlas,k,x,y,scale,time,signOnly)
 local q=(signOnly and atlas.sign or atlas.full)[k]
 if not q then return end
 local r,gc,b,a=g.getColor()
 g.push('all')
 g.translate(x,y) g.scale(scale or 1)
 -- Цвет перетаскиваемой полупрозрачной копии приходит от экрана.
 -- В атласе альфа уже умножена, поэтому гасим и цветовые компоненты.
 g.setColor(r*a,gc*a,b*a,a)
 g.setBlendMode('alpha','premultiplied')
 g.draw(atlas.canvas,q,-ox,-oy)
 if a>.95 and time then
  g.setBlendMode('alpha','alphamultiply')
  if k=='revenge' or k=='fire' and not signOnly then
   local x0=signOnly and 0 or 16
   for i=1,6 do
    local t=(time*.81+i*.39)%1
    local u=x0+sin(i*5+t*4)*9
    box(i%2==1 and honey or rose,u,-19-t*(signOnly and 24 or 44),2,3,1-t)
   end
  elseif k=='crypt' and not signOnly then
   oval(0x74ffb9,0,-11,13,9,.1+.08*sin(time*2))
  end
 end
 g.pop()
end
function M.close(atlas)
 for _,group in ipairs{atlas.full,atlas.sign} do
  for _,q in pairs(group) do q:release() end
 end
 atlas.canvas:release()
end
return M
