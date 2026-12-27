-- Живые фигурки на макете. У каждой позы общая точка опоры между
-- ботинками. Тело при шаге переносит вес с одной ноги на другую, при
-- ударе колено сгибается, плечо, кисть и оружие уходят вперёд вместе.
-- Художественные кадры независимы от тактов боя, вводов и журнала.
local B=require 'study.brush'
local g=love.graphics
local box,oval,line,mix=B.box,B.oval,B.line,B.mix
local round,sin,cos,abs,max,min=B.round,math.sin,math.cos,math.abs,math.max,math.min
local ink,dark,hide,leather=0x131426,0x322136,0x603638,0x9e5435
local bronze,gold,sun,light=0xad642f,0xf4a638,0xfedd7c,0xffefbc
local steel,silver,shine=0x565f80,0x9daec4,0xe2f0e5
local deep,blue,sea=0x182852,0x2555ae,0x26919a
local blood,red,poppy=0x762238,0xbb282e,0xff7031
local salt,ice=0x81ccdf,0xb5faf6
local A={}

-- Головки заклёпок и пластины доспехов получают одинаковый свет слева.
local function rivet(x,y)
 oval(ink,x,y,3,3) oval(gold,x,y,2,2) box(light,x-1,y-1,2,2)
end
local function plate(x,y,w,h,c)
 oval(ink,x,y,w,h) oval(c,x,y-1,w-1,h-2)
 oval(mix(c,shine,.45),x-w*.24,y-h*.34,w*.56,h*.38)
 box(shine,x-w*.56,y-h*.61,w*.7,2)
 line(dark,x-w+2,y+h-3,x+w-2,y+h-3,2)
end
local function cloth(x,y,k,c,w,swish)
 local back=mix(c,ink,.49)
 for j=0,w do
  local t=j/w
  local left=x-10-16*t-3*sin(t*4)+t*swish
  local span=15+t*11
  local u=y+j
  box(ink,left-2,u,span+4,1)
  box(back,left,u,span+1,1)
  box(c,left,u,5+t*4,1)
  box(mix(c,shine,.35),left,u,2,1)
  box(mix(c,ink,.22),left+span*.65,u,3,1)
  if j==w-3 and k=='duke' then box(salt,left,u,span,1) end
 end
end

-- На опорной половине шага стопа едет назад относительно пояса,
-- на переносе идёт вперёд по дуге. Колено выступает на подъёме стопы.
local function leg(k,side,stride,lift,hit,bob,moving)
 local bone=k=='bones'
 -- В стойке стопы расставлены, на шаге каждая проходит под центром
 -- корпуса. Иначе одна нога всё время опережала бы вторую.
 local x=side*(moving and 1 or 7+hit*5)+stride
 local y=-lift-(side>0 and 2 or 0)
 local hip=hit*5+side*5
 local knee=(x+hip)*.5+lift*.72+2+hit*4
 local h=-12-lift*.73+bob*.62
 local armor=k=='knight' or k=='ally' or k=='duke'
 local c=bone and light or armor and steel or hide
 line(ink,hip,-24+bob,knee,h,bone and 7 or 11)
 line(c,hip,-24+bob,knee,h,bone and 3 or 7)
 line(ink,knee,h,x,y-3,bone and 6 or 10)
 line(c,knee,h,x,y-3,bone and 3 or 7)
 line(armor and silver or bone and sun or leather,knee-2,h,x-2,y-4,2)
 oval(ink,knee,h,5,4)
 oval(bone and light or c,knee-1,h-1,4,2)
 box(armor and shine or gold,knee-3,h-2,4,1)
 box(ink,x-5,y-6,15,6)
 box(c,x-4,y-5,11,3)
 box(armor and silver or bone and light or leather,x,y-5,7,1)
end

local function helmet(x,y,wave)
 -- Забрало с узкой прорезью, шарнир, холодная кромка у подбородка.
 oval(ink,x,y,15,14) oval(steel,x,y,13,13)
 oval(silver,x-3,y-2,10,10) oval(shine,x-6,y-4,6,7)
 box(light,x-8,y-9,3,5)
 box(ink,x-2,y-3,19,15)
 box(deep,x,y,15,4)
 box(sun,x+5,y,4,2) box(sun,x+13,y,2,2)
 box(ink,x-14,y-6,32,5)
 box(silver,x-13,y-5,29,2) box(light,x-11,y-5,14,2)
 box(steel,x+1,y+5,14,6)
 for i=2,14,4 do box(i>10 and shine or silver,x+i,y+5,2,6) end
 rivet(x-6,y+3)
 box(ink,x-6,y-17,7,6) box(gold,x-5,y-16,5,5)
 -- Перо изгибается сильнее на конце, основание закреплено на шлеме.
 for i=0,25 do
  local u=x-3-i
  local v=y-15-6*sin(i*.17)+.015*i*i+wave*i/30
  local r=round(1+4*sin(i*.12))
  box(ink,u,v-r-1,1,2*r+3)
  box(blood,u,v-r,1,2*r+1)
  box(red,u,v-r,1,r+3)
  box(poppy,u,v-r,1,2)
  if i<15 then box(sun,u,v-r,1,1) end
 end
end
local function vera(x,y,wave)
 oval(ink,x-1,y,14,15) oval(0xa03726,x-1,y-1,13,13)
 oval(0xe47b2c,x-5,y-4,9,9) oval(hide,x+3,y+2,10,12)
 oval(0xf4ab67,x+4,y+2,9,11)
 for i=0,15 do
  local a=x-8+i
  local b=y-10+sin(i*.2)*1.5
  box(0xc54d22,a,b,1,14-i*.69)
  box(0xfc8b2d,a,b+1,1,3)
 end
 line(ink,x+1,y-1,x+4,y,2)
 box(ink,x+2,y,3,4) box(ink,x+10,y,2,4)
 box(shine,x+3,y,1,1) box(hide,x+6,y+8,4,1)
 for i=1,6 do
  local a=x-11-i%2*3+wave*i*.24
  local b=y-2+i*4
  oval(ink,a,b,4,4) oval(0xd34d20,a,b,3,3) box(gold,a-2,b-2,3,2)
 end
end
local function hood(x,y)
 for j=0,30 do
  local r=min(17,6+round(j*.66))
  local a=x-6+min(j,12)*.46
  local u=y+j-16
  box(ink,a-r,u,2*r+1,1)
  if j>1 then
   box(blood,a-r+2,u,2*r-3,1)
   box(red,a-r+2,u,r*.62,1)
   box(poppy,a-r+2,u,2,1)
  end
 end
 oval(ink,x+4,y+2,11,11)
 line(0xff962a,x+1,y-2,x+5,y,2)
 line(0xff962a,x+10,y,x+13,y-2,2)
 box(sun,x+3,y-1,2,2) box(sun,x+11,y-1,2,2)
 line(hide,x-4,y+4,x+11,y+7,5)
 line(leather,x,y+2,x+12,y+5)
end
local function orc(x,y)
 oval(ink,x,y,17,16)
 box(ink,x-9,y,27,16)
 box(0x4f692d,x-10,y-6,26,16)
 box(0x91aa3c,x-4,y-4,14,11)
 box(0x7d9428,x-7,y+8,23,6)
 line(ink,x-9,y+6,x-21,y-3,7)
 line(0x8ba342,x-11,y+5,x-21,y-3,3)
 line(ink,x-4,y+7,x+16,y+7,3)
 for i=1,2 do
  local u=x+(i==1 and 1 or 13)
  line(ink,u,y+10,u+1,y+4,5)
  line(light,u,y+10,u+1,y+4,3)
  line(ink,u-2,y-2,u+3,y+1,4)
  box(poppy,u,y,3,2)
  box(sun,u+1,y,1,2)
  local d=i==1 and -1 or 1
  line(ink,x+11*d,y-6,x+19*d,y-14,6)
  line(ink,x+19*d,y-14,x+17*d,y-22,4)
  line(sun,x+11*d,y-6,x+19*d,y-14,4)
  line(light,x+19*d,y-14,x+17*d,y-22,2)
 end
 oval(ink,x,y-9,16,8) oval(steel,x,y-10,14,6)
 oval(silver,x-5,y-11,8,4)
 box(ink,x-16,y-7,33,5) box(bronze,x-15,y-6,31,3)
 box(gold,x-14,y-6,15,1)
 box(bronze,x-4,y-17,5,15) box(sun,x-4,y-16,2,12)
 rivet(x-6,y-4)
end
local function skull(x,y)
 oval(ink,x,y-3,14,12) oval(0xb69a76,x,y-4,12,10)
 oval(light,x-2,y-4,10,9) box(ink,x-4,y+2,17,13)
 box(0xf1d18e,x-3,y+5,14,7)
 for j=0,2 do box(hide,x+j*4,y+8,1,5) end
 for j=0,1 do
  oval(ink,x+1+j*10,y,4-j,4)
  box(0x65efc7,x+j*10,y,3,2)
 end
 box(ink,x+5,y+4,2,3) line(steel,x-7,y-12,x-4,y-7)
end
local function crystal(x,y,h,w)
 for i=0,h do
  local f=i/h
  local a=x-f*h*.22
  local r=math.ceil(w*min(1,(1-f)*4))
  box(deep,a-r-1,y-i,r*2+3,1)
  box(salt,a-r,y-i,r*2,1)
  box(ice,a-r,y-i,r,1)
  box(shine,a-r,y-i,1,1)
 end
end
local function crown(x,y)
 oval(ink,x,y,19,20) oval(deep,x+1,y,16,18)
 for i=-1,1 do
  crystal(x-11+i*6,y+14,25+4*i,5)
 end
 for d=-1,1,2 do
  line(ink,x+5+d*3,y+4,x+5+d*10,y+1,6)
  line(0x2079af,x+5+d*3,y+4,x+5+d*10,y+1,4)
  line(ice,x+5+d*3,y+4,x+5+d*9,y+1,2)
 end
 for i=0,6 do
  local u=x-1+i*3
  local h=21-abs(i-2)*3
  box(i%2==1 and salt or silver,u,y+7,3,h)
  box(shine,u,y+7,1,h-3)
 end
 for i=-2,2 do
  local u=x+i*8
  local h=14+(i==0 and 10 or abs(i)==2 and 4 or 0)
  for j=0,h do
   local r=round(6-6*j/h)
   local a=u+i*j*.13
   box(ink,a-r-1,y-9-j,2*r+3,1)
   box(bronze,a-r,y-9-j,2*r+1,1)
   if r>0 then box(i%2==0 and sun or gold,a-r,y-9-j,r+1,1) end
  end
 end
 box(ink,x-20,y-10,41,9) box(gold,x-18,y-9,37,6)
 box(light,x-18,y-9,31,2)
 oval(ink,x+4,y-7,5,6) oval(sea,x+4,y-7,4,5)
 box(ice,x+2,y-10,3,5)
end

local function shield(x,y,ally)
 -- Каплевидный щит Эдвина несёт крест, на щите Веры чеканный солнечный диск.
 for j=0,31 do
  local r=round(13*min(1,(33-j)/16))
  local a=x+round(j*.09)
  local u=y-17+j
  box(ink,a-r-1,u,2*r+3,1)
  if j>0 and j<31 then box(gold,a-r,u,2*r+1,1) end
  if r>2 and j>2 then
   box(deep,a-r+2,u,2*r-3,1)
   box(ally and steel or blue,a-r+2,u,r-1,1)
   box(silver,a-r+2,u,1,1)
   box(light,a-r,u,1,1)
  end
 end
 if ally then
  for j=0,7 do
   local a=j*math.pi*.25
   line(gold,x+1,y-3,x+1+cos(a)*9,y-3+sin(a)*9,2)
  end
  oval(gold,x+1,y-3,5,5) oval(sun,x,y-4,3,3)
 else
  box(sun,x-1,y-11,5,19) box(sun,x-6,y-6,15,5)
  box(light,x-1,y-11,2,17)
 end
 for i=-1,1,2 do box(light,x+i*10,y-13,2,2) end
end
local function weapon(k,x,y,a,armed)
 local dx,dy=cos(a),sin(a)
 local function at(len,off) return x+dx*len-dy*off,y+dy*len+dx*off end
 local function edge(c,s,t,u,v,w)
  local ax,ay=at(s,t)
  local bx,by=at(u,v)
  line(c,ax,ay,bx,by,w)
 end
 if armed then
  local blade=k=='knight' or k=='ally'
  local reach=blade and 9 or k=='robber' and 16 or 31
  edge(ink,-9,0,reach,0,6) edge(hide,-8,0,reach,0,4)
  edge(gold,-8,-1,reach,-1,1)
  if blade then
   edge(ink,6,0,37,0,8)
   edge(steel,7,0,39,0,6)
   edge(shine,8,-2,37,-2,2) edge(silver,9,1,38,1,2)
   edge(steel,36,2,43,0,2)
   edge(light,36,-3,43,0,2)
   edge(ink,9,-9,9,9,5) edge(gold,9,-9,9,9,3) edge(light,8,-8,8,7,1)
  elseif k=='orc' then
   -- Тяжёлое лезвие расширяется к режущей кромке.
   edge(ink,26,-8,26,17,12)
   for i=0,17 do
    local r=round(5+i*.52)
    edge(ink,26-r,i,26+r,i,3)
   end
   for i=0,17 do
    local r=round(5+i*.52)
    edge(i>13 and silver or steel,26-r,i,26+r,i,2)
    if i<14 then edge(i<6 and steel or silver,26-r,i,26-r+4,i,2) end
   end
   edge(shine,13,17,39,17,2)
   edge(gold,24,-7,24,6,3)
  elseif k=='robber' then
   -- Кистень отстаёт от руки в покое и вытягивается при замахе.
   for i=0,4 do
    local u,v=at(16+i*3,3*i)
    oval(ink,u,v,3,3) oval(silver,u,v,2,1)
   end
   local u,v=at(30,15)
   for i=1,7 do line(ink,u,v,u+cos(i*.897)*12,v+sin(i*.897)*12,3) end
   plate(u,v,10,10,steel)
   rivet(u,v)
  elseif k=='bones' then
   edge(ink,-23,0,31,0,4) edge(leather,-22,0,31,0,2)
   for pass=1,3 do
    for i=0,28 do
     local h=29-(i-7)^2*.035
     local w=math.ceil(7*(1-i/28))
     if pass==1 then edge(ink,h-w,i,h+1,i,3)
     elseif pass==2 then edge(steel,h-w,i,h,i,2)
     else edge(ice,h-w,i,h-w+1,i,1) end
    end
   end
  else
   edge(ink,-26,0,27,0,6) edge(bronze,-25,0,27,0,4)
   edge(shine,-23,-1,23,-1,1)
   for j=-1,1 do
    edge(ink,24,0,33,8*j,6) edge(gold,24,0,33,8*j,4)
    edge(ink,33,8*j,41,9*j,5) edge(light,33,8*j,41,9*j,3)
   end
   for pass=1,3 do
    for i=0,19 do
     local w=round(7-abs(i-9)*.69)
     if pass==1 then edge(deep,28+i,-w-1,28+i,w+1,3)
     elseif pass==2 then edge(salt,28+i,-w,28+i,w,2)
     else edge(ice,28+i,-w,28+i,0,2) end
    end
   end
   edge(shine,37,-6,44,0,2)
  end
 end
 local c=k=='orc' and 0x87a439 or k=='bones' and light or steel
 oval(ink,x,y,7,7) oval(c,x,y-1,5,5)
 for i=0,2 do box(k=='orc' and 0xc9ce5f or shine,x-4+i*3,y-4+i,2,4) end
end

local heads={knight=helmet,ally=vera,robber=hood,orc=orc,bones=skull,duke=crown}
local function pose(k,phase,hit,sword,guard)
 local boss,brute=k=='duke',k=='orc'
 local bone,ally=k=='bones',k=='ally'
 local thug=k=='robber'
 local stride=phase and sin(phase)*11 or 0
 local rise=phase and cos(phase)*7 or 0
 local bob=round(hit*4+(phase and abs(sin(phase))*2 or 0))
 local x=round(hit*8)
 local y=(boss and -70 or brute and -56 or ally and -49 or thug and -48 or -54)+bob
 local c=boss and 0x592670 or brute and 0x845127 or bone and sea or ally and 0x11726d or thug and blood or blue
 local swish=round(-hit*6+stride*.49)
 if not brute then cloth(x,y+9,k,c,-y-17,swish) end
 for i=1,-1,-2 do leg(k,i,stride*i,max(0,rise*i),hit,bob,phase~=nil) end
 local wide=boss and 19 or brute and 17 or 12
 local top=y+9
 local base=-20+bob
 for j=top,base do
  local t=(j-top)/(base-top)
  local w=round(wide*(1-.18*t))
  local u=round(x*(1-t*.36))
  box(ink,u-w-1,j,w*2+3,1)
  box(brute and 0x586128 or bone and ink or mix(c,ink,.38),u-w+1,j,2*w-1,1)
  box(brute and 0x879c39 or c,u-w+2,j,w,1)
  if not brute and not bone then box(mix(c,light,.22),u-w+3,j,2,1) end
 end
 if bone then
  for j=0,3 do
   line(ink,x-7,top+4*j,x+10,top+4*j+2,5)
   line(light,x-7,top+4*j,x+10,top+4*j+2,2)
  end
  box(light,x+3,top,2,15)
 elseif boss then
  for i=1,3 do
   line(gold,x-17,y+7*i,x+3,y+13+i*7,2)
   line(gold,x+3,y+13+i*7,x+16,y+7*i,2)
  end
  for j=0,19 do
   box(j>16 and gold or c,x-14-j*.44,base+j,32+j*.55,1)
   box(0x322247,x+4,base+j,9,1)
   box(gold,x+1,base+j,2,1)
  end
 elseif brute or thug then
  line(ink,x-10,y+8,x+10,base-6,8)
  line(hide,x-10,y+8,x+10,base-6,6)
  line(leather,x-10,y+6,x+10,base-8,2)
 else
  box(deep,x+3,top,4,base-top)
 end
 local belt=x*.74
 box(ink,belt-wide,base-6,wide*2+3,6)
 box(hide,belt-wide+1,base-5,wide*2,4)
 box(gold,belt,base-6,7,6) box(sun,belt,base-6,5,2)

 -- Корпус наклонён над передней ногой. Направление лезвия зависит
 -- от фазы выпада; у бойца без меча до той же цели летит кулак.
 local hand=x+wide+6+hit*(sword and 16 or 24)-stride*.23
 if boss then hand=hand+7*(1-hit) end
 local level=y+25-hit*11+rise*.31
 local armor=brute and 0x63525e or thug and hide or boss and silver or steel
 line(ink,x+wide-2,top+5,hand,level,12)
 line(bone and light or armor,x+wide-2,top+5,hand,level,8)
 plate(x+wide-2,top+5,9,8,armor)
 local angle=-1.23+hit*1.22+stride*.016
 if boss then angle=angle-.17 end
 weapon(k,hand,level,angle,sword)
 heads[k](x,y,swish)
 if not brute and not boss and not bone then
  local scarf=ally and sea or thug and hide or red
  line(ink,x-11,y+8,x+9,y+13,6)
  line(scarf,x-10,y+7,x+9,y+12,4)
  line(mix(scarf,sun,.44),x-9,y+6,x+4,y+9)
 end
 local shoulder=x-wide+2
 if boss then
  for j=0,2 do crystal(shoulder-7+j*7,top+4,18-j*4,5) end
  crystal(x+19,top+4,17,5)
 end
 plate(shoulder,top+5,boss and 14 or brute and 12 or 9,boss and 11 or 8,armor)
 if guard then
  shield(shoulder-4+stride*.3,top+18+rise*.19,ally)
 else
  local a,b=shoulder-4+stride*.52-hit*9,top+18-hit*2
  line(ink,shoulder,top+9,a,b,11)
  line(armor,shoulder,top+8,a,b,8)
  oval(ink,a,b,7,6) oval(bone and sun or armor,a,b-1,5,4)
  if brute or boss then rivet(shoulder,top+5) end
 end
end

-- 9 строк: у рыцаря четыре сочетания снаряжения, остальные сохраняют
-- своё. Первый столбец — стойка, затем восемь шаговых поз и пять ударных.
-- Окно 144×128 оставляет по краям запас под вытянутую руку и обводку.
local rows={'knight','knight','knight','knight','ally','robber','orc','bones','duke'}
local rowOf={ally=5,robber=6,orc=7,bones=8,duke=9}
local cw,ch,ox,oy=144,128,40,115
local cols=14
function A.new()
 local w,h=cw*cols,ch*#rows
 local atlas={}
 local body=B.canvas(function()
  g.setBlendMode('alpha','alphamultiply')
  for i,k in ipairs(rows) do
   atlas[i]={}
   for j=1,cols do
    local u,v=(j-1)*cw,(i-1)*ch
    local phase=j>=2 and j<=9 and (j-2)*math.pi/4 or nil
    local hit=max(0,j-9)/5
    g.push() g.translate(u+ox,v+oy)
    pose(k,phase,hit,i~=2 and i~=4,i==1 or i==2 or i==5)
    g.pop()
    atlas[i][j]=g.newQuad(u,v,cw,ch,w,h)
   end
  end
 end,w,h)
 -- Обводим силуэт после сборки поз, иначе на стыках рук с плечами
 -- появятся светлые щели. Двойной тёплый кант выделяет героя на фоне листвы.
 local rim=g.newShader([[
 extern vec2 pixel;
 vec4 effect(vec4 tint,Image img,vec2 uv,vec2 screen){
  vec4 src=Texel(img,uv);
  if(src.a>.5) return src;
  float m=0.;
  bool knight=uv.y<4./9.;
  for(int x=-2;x<=2;x++) for(int y=-2;y<=2;y++){
   if(x*x+y*y<=(knight ? 5 : 2))
    m=max(m,Texel(img,uv+pixel*vec2(float(x),float(y))).a);
  }
  vec3 edge=knight ? vec3(1.,.92,.63) : vec3(.96,.77,.52);
  return vec4(edge*m,m);
 }
 ]])
 rim:send('pixel',{1/w,1/h})
 atlas.canvas=B.canvas(function()
  g.setColor(1,1,1) g.setBlendMode('replace','premultiplied')
  g.setShader(rim) g.draw(body)
 end,w,h)
 rim:release() body:release()
 return atlas
end

function A.draw(atlas,k,x,y,dir,time,moving,attack,sword,shieldOn)
 local row=rowOf[k]
 if k=='knight' then row=1+(sword==false and 1 or 0)+(shieldOn==false and 2 or 0) end
 if not row then return end
 local frame=1
 local strike=round(min(1,max(0,attack or 0))*5)
 if strike>0 then frame=9+strike
 elseif moving then
  -- Два шага за цикл. Берём фазу по времени экрана, без новых бросков зерна.
  frame=2+math.floor((time or 0)*12)%8
 end
 g.push('all')
 g.setBlendMode('alpha','alphamultiply')
 B.contact(x,y,k=='duke' and 31 or 21)
 g.setBlendMode('alpha','premultiplied')
 g.setColor(1,1,1,1)
 g.draw(atlas.canvas,atlas[row][frame],x,y,0,dir==-1 and -1 or 1,1,ox,oy)
 g.pop()
end
function A.close(atlas)
 for _,row in ipairs(atlas) do
  for _,q in ipairs(row) do q:release() end
 end
 atlas.canvas:release()
end
return A
