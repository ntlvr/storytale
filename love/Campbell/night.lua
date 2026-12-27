-- Ночной стол. Дальний план в мелкой сетке, лампа и книги собраны
-- крупными штрихами. Палитра и пропорции керосинки по чердаку StoryTale.
local A=require 'paint'
local R=require 'rng'
local g=love.graphics
local r,l,o,p=A.rect,A.line,A.oval,A.poly
local N={}
local function books(x,y)
 g.push() g.translate(x,y)
 for i,c in ipairs{0x744239,0x315069,0x944440} do
  local X,Y=(i%2)*14,-23*i
  r(0x120e21,X,Y,126,28) r(c,X+3,Y+3,120,21)
  r(0xd7a46b,X+12,Y+7,109,12) r(0x74504c,X+96,Y+9,25,10)
  r(0xf3c075,X+16,Y+7,84,3) r(0x351b2b,X+4,Y+3,4,21)
  r(0xe89251,X+3,Y+1,94,3) r(0x542939,X+8,Y+24,112,3)
 end
 g.pop()
end
local function lamp()
 -- Та же форма колбы, что у лампы на столе в world/desk.lua.
 g.push() g.translate(136,225) g.scale(6)
 r(0x1f1524,-10,-3,21,4) r(0x66343a,-9,-4,19,3)
 r(0xbd642f,-8,-5,17,3) r(0xffca63,-7,-5,14,1)
 r(0x4d252a,-3,-13,6,8) r(0xf79436,-2,-12,3,7)
 r(0xffdc70,-2,-12,1,7) r(0x251921,-7,-15,15,3)
 r(0xbd6e26,-6,-14,13,1) r(0xffcb60,-5,-14,7,1)
 for i=-32,-16 do
  local w=i<-25 and 4 or math.min(8,8-math.floor(math.abs(i+19)*.75))
  r(0xffbf4b,-w,i,2*w+1,1)
  r(i<-26 and 0x9c5350 or 0xe67528,-w+1,i,2*w-1,1)
  r(0xffecac,-w,i,1,1)
 end
 r(0xffed95,-4,-33,9,1) r(0xffeb92,-4,-22,9,7)
 r(0xffffff,-2,-22,5,6) r(0xffffdb,-1,-25,2,4)
 g.pop()
end
function N.desk(compact)
 -- На большой карте видны только углы стола. Умещаем в них прежние
 -- предметы, сохраняя их размеры и расположение в остальных режимах.
 if compact then g.push() g.translate(0,-88) end
 local rand=R.random(143,5)
 -- За краем стола виден холодный свет ночного окна и крыши города.
 r(0x111933,0,0,1672,941)
 for y=0,154,2 do
  r(0x528ad9,0,y,1672,2,0,.1+y*.004)
 end
 for i=1,90 do
  local x,y=rand(1680),rand(140)
  r(0x9ccffe,x,y,2,2,0,.6)
 end
 A.glow(798,40,277,144,0x498ef9,.69)
 A.glow(798,40,127,112,0x5fc8ff,.86)
 A.glow(798,40,70,66,0x76e0ff,.75)
 o(0xcff8ff,798,40,18,18)
 r(0xb7e0f4,780,38,40,2,0,.8)
 for i=1,32 do r(0x8db8f2,rand(402)+650,rand(97),rand(88),2,0,.24) end
 for k=1,2 do
  for x=-20,1650,36 do
   local y=rand(45)+43+k*14
   r(k==1 and 0x294877 or 0x18284d,x,y,38,100)
   if rand(3)==2 then r(0x233963,x+10,y-18,6,20) end
   r(0x5482b9,x,y,37,3)
   for j=1,3 do for z=1,3 do if rand(4)==1 then
    r(rand(2)==1 and 0xfdb879 or 0x78b8e4,x+j*10-6,y+z*11,4,6)
   end end end
  end
 end
 for _,x in ipairs{0,220,648,1030,1176} do
  r(0x0b1125,x,0,20,148) r(0x344370,x,0,4,148) r(0x222847,x+6,0,10,148)
 end
 r(0x14152d,0,113,1672,828)
 r(0x444365,0,114,1672,4) r(0x20213a,0,118,1672,9)
 r(0x87606a,0,128,1672,4)
 for y=136,930,72 do
  r(({0x322337,0x362637,0x2f2438})[rand(3)],0,y,1672,69)
  r(0x654151,0,y,1672,2,nil,.4)
  for j=1,95 do
   local x,v=rand(1700)-90,y+rand(62)
   r(j%2==0 and 0xb76551 or 0x130e24,x,v,rand(176),rand(3),0,.17)
  end
 end
 A.glow(939,119,670,378,0x455caf,.51)
 if compact then
  g.pop() g.push() g.translate(-7,-4) g.scale(.4)
 end
 -- Следы тёплого света на столешнице и отражение в чернильнице.
 A.glow(182,210,600,455,0xf27842,.70)
 A.glow(160,204,384,130,0xffb158,.55)
 o(0x31182a,143,225,94,14,.67)
 books(-40,242)
 lamp()
 A.glow(136,110,203,197,0xff922e,.8)
 A.glow(136,105,100,100,0xffda57,.68)
 A.glow(136,109,58,62,0xfffa8d,.84)
 if compact then
  g.pop() g.push() g.translate(-5,700*(1-.41)+8) g.scale(.41)
 end
 -- В нижнем углу — книги, сложенный конверт и сургучная печать.
 books(25,648)
 p(0x190f22,26,563,154,539,176,616,48,642)
 p(0xb97e65,23,557,152,533,172,609,42,634)
 p(0xe0b288,24,556,151,532,95,591)
 l(0x844948,3,25,559,95,591,150,534)
 r(0x9a3035,82,579,22,18,3) r(0xf97552,86,580,10,4)
 if compact then
  g.pop() g.push() g.translate(1192*(1-.40),700*(1-.40)+4) g.scale(.40)
 end
 o(0x160f20,1113,639,68,21,.6)
 r(0x0d1022,1070,583,81,56,6) r(0x272749,1076,584,70,45,5)
 r(0x454580,1082,590,7,33) r(0xb68757,1074,598,73,5)
 r(0xbc8054,1082,576,55,11) r(0x17172c,1086,574,46,6)
 p(0xd5b18d,1115,565,1131,509,1180,452,1174,492,1163,504,1174,501,1151,540)
 p(0xffedb1,1116,565,1130,509,1138,502,1137,519,1143,493,1180,452)
 l(0x99593a,3,1108,584,1132,533,1168,473)
 if compact then g.pop() end
end
function N.fx(time)
 local warm=.29+.044*math.sin(time*4.2)+.028*math.sin(time*7.2)
 A.glow(136,108,136,140,0xffad55,warm)
 for i=1,12 do
  local y=(i*63-time*8)%144
  r(0xffe498,82+i*10+math.sin(time+i)*10,y+25,2,2,0,.36)
 end
end
return N
