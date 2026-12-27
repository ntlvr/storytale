-- Угодья на лугах. Вход — выделенный хозяйству гекс, отдельное зерно
-- варианта и буфер высот рельефа. Земля и постройки попадают в кэш
-- один раз. Для движущихся крыльев остаются координаты оси и фаза.
local B=require 'study.brush'
local random=require('rng').random
local width=require('landscape.world').width
local box,line,oval,mix,round=B.box,B.line,B.oval,B.mix,B.round
local sin,cos,abs,min,max=math.sin,math.cos,math.abs,math.min,math.max
local M={}

-- В палитре каждой культуры тень борозды, основная масса и верхушки.
-- Вспаханная полоса темнее даже в жёлтом свете настольной лампы.
local crops={
 {0x916024,0xe9a431,0xffde75},
 {0x987128,0xe4bc46,0xffe18b},
 {0x556025,0xa1b33f,0xd4d656},
 {0x4a5629,0x889436,0xc1bf47},
 {0x653a2b,0xa6633c,0xd99055},
 {0x9f5324,0xe18b2f,0xffc952}
}
local function harvest(rng)
 local ids={rng(2),2+rng(2),rng(3)==1 and 6 or 5,rng(4)}
 for i=#ids,2,-1 do
  local k=rng(i)
  ids[i],ids[k]=ids[k],ids[i]
 end
 local fields={}
 for j,id in ipairs(ids) do
  local p=crops[id]
  fields[j]={shade=p[1],body=p[2],sun=p[3],soil=id==5,
    across=rng(2)==1,step=5+rng(3),phase=rng(100)*.1}
 end
 return fields
end

-- Пятно хозяйства около 150 × 78 пикселей. На карте это почти два
-- шага гекса в каждую сторону целиком. Оси межей повёрнуты в плоскости
-- земли до сжатия по вертикали. Небольшой изгиб сбивает прямые углы.
local function plots(v,z,rng)
 local a=.46+rng(65)*.01
 local c,s=cos(a),sin(a)
 local w,d=49+rng(7),48+rng(6)
 local split,left,right=rng(31)-16,-24+rng(34),-9+rng(34)
 if rng(4)==1 then left=-d-9 end
 local fields=harvest(rng)
 local millx=(rng(2)==1 and -1 or 1)*(rng(19)+5)
 local n=v.cell
 local function project(x,y)
  local px,py=n.x+round(x),n.y+round(y)
  local p=z.data[py*width+px]
  return px,py-round(p.z),p
 end
 -- Ряд идёт вдоль длинного края делянки. В одном проходе по земле
 -- от дальнего плана к ближнему учитываем склон и расстояние до воды.
 for j=-42,42 do
  for i=-80,80 do
   local u=i*c+j*s/.52
   local t=j*c/.52-i*s
   local bend=3*sin(t*.051+a)
   u=u+bend
   t=t+3*sin(u*.054-a)
   local margin=min(w-abs(u),d-abs(t))
   if margin>-2 then
    local x,y,p=project(i,j)
    if p.flow>4 and (not z.front or z.front[y*width+x]==j+n.y) then
     local cross=u<split and left or right
     local f=fields[(u<split and 1 or 3)+(t<cross and 0 or 1)]
     local gap=min(abs(u-split),abs(t-cross))
     local edge=min(margin,gap-1.65)+.25*(rng(8)-4)
     local yard=v.mill and ((i-millx)^2+((j+13)*1.9)^2)<24^2
     if yard or edge<0 then
      if yard or (margin>1 and rng(5)>1) then
       box(rng(3)==1 and 0xdeac61 or 0xb58447,x,y,1,2,.71)
      end
     else
      -- Свет на гребне борозды занимает лишь часть шага. Волна с
      -- большим периодом меняет оттенок целой полосы сразу.
      local row=(f.across and u or t)+.7*sin(.083*i+.071*j)
      local wave=sin(row*6.283/f.step+f.phase)
      local tone=.45+.36*wave+.14*sin(row*.16)+.022*(rng(13)-7)
      local color=mix(f.shade,f.body,tone*1.6)
      if tone>.62 then color=mix(f.body,f.sun,(tone-.62)*1.88) end
      if edge<1.3 then color=mix(color,0x573b28,.52) end
      box(color,x,y,1,2)
      if not f.soil and wave>.1 and rng(7)==1 then
       -- Отдельные колосья выходят за контур жатвы.
       local h=rng(3)+1
       box(f.body,x,y-h,1,h)
       box(f.sun,x-1,y-h,2,1)
      end
     end
    end
   end
  end
 end
 -- Обратная проекция возвращает точки той же изогнутой межи. Снопы
 -- и ограда стоят на фактической земле, в том числе на краю склона.
 local function at(u,t)
  t=t-3*sin(u*.054-a)
  u=u-3*sin(t*.051+a)
  return project(u*c-t*s,(u*s+t*c)*.52)
 end
 return at,w,d,split,project(millx,-13)
end

local function fence(at,w,d,rng)
 local along=rng(2)==1
 local a,b
 local start=rng(20)-40
 for i=0,rng(3)+3 do
  local x,y,p
  if along then x,y,p=at(w+2,start+i*12)
  else x,y,p=at(start+i*12,d+2) end
  if p.flow<=4 then break end
  if a then
   line(0x45212a,a,b-5,x,y-5,2)
   line(0xcb8d44,a,b-6,x,y-6)
   line(0x6d4229,a,b-2,x,y-2)
  end
  line(0x35242b,x,y,x+6,y+2,2,.35)
  box(0x42232a,x-1,y-9,3,10)
  box(0xba7734,x-1,y-9,1,8)
  box(0xfbd67a,x-1,y-9,2,1)
  a,b=x,y
 end
end

local function stack(x,y,rng)
 local h=10+rng(7)
 B.contact(x,y,9)
 box(0x5b3327,x-1,y-h-4,2,6)
 for j=0,h do
  local r=2+round(7*sin(j/h*1.86))
  local u=x+1-round(2*j/h)
  box(0x6a3923,u-r,y-h+j,r*2+1,2)
  if j<h then
   box(0xc57822,u-r,y-h+j,r*1.5,1)
   box(0xedb137,u-r,y-h+j,r,1)
   box(0xffdb68,u-r+rng(3),y-h+j,rng(3),1)
  end
 end
 for k=1,9 do
  local dx=rng(15)-8
  line(dx<0 and 0xfbc454 or 0xaa5c22,x+dx,y,x+dx*.69,y-rng(7))
 end
end

local function scarecrow(x,y)
 line(0x30232b,x,y,x+12,y+5,2,.45)
 line(0x523029,x,y,x-1,y-17,2)
 line(0x502528,x-8,y-12,x+7,y-15,2)
 line(0xac3524,x-6,y-12,x+5,y-14,3)
 box(0x832a21,x-3,y-13,6,7)
 box(0xd65225,x-3,y-13,3,5)
 box(0x4e2927,x-4,y-20,6,6)
 box(0xffc96c,x-4,y-18,5,3)
 box(0x6e321f,x-7,y-20,12,2)
 box(0xe89932,x-4,y-23,6,4)
 box(0xffdb75,x-3,y-23,4,1)
end

-- Белёная мельница. Башня сужается к шатру. Дальняя сторона уходит
-- в холодную тень, древесина и камень получают разный цвет блика.
local function mill(v,x,y,rng)
 local h=43+rng(4)
 local roof=y-h
 local ink=0x38212b
 for j=1,7 do oval(0x1a1830,x+j*5,y+j*2,21-j,8,.13) end
 B.contact(x,y,22)
 oval(0x4c3335,x,y,18,6)
 oval(0x88634a,x,y-2,18,5)
 for i=0,h do
  local r=round(10+6*i/h)
  local py=roof+i
  box(ink,x-r,py,2*r+1,1)
  box(0x836055,x-r+1,py,2*r-2,1)
  box(0xc59865,x-r+1,py,1.46*r,1)
  box(0xf1cb88,x-r+1,py,1.09*r,1)
  box(0xffe5a3,x-r+2,py,r*.49,1)
  if rng(3)==1 then box(0x855044,x+rng(r)-r,py,rng(3),1,.42) end
 end
 for j=0,2 do
  oval(ink,x,roof+j,14,4)
  if j==0 then oval(0xba763d,x,roof,13,3) end
 end
 for j=0,16 do
  local r=round(15*(j/16)^.81)
  local py=roof-16+j
  box(ink,x-r,py,2*r+1,2)
  box(0x792737,x-r+1,py,2*r,1)
  box(j%4==0 and 0x90332a or 0xc24a28,x-r+1,py,r+1,1)
  box(0xff9441,x-r,py,r*.42+1,1)
 end
 box(ink,x-1,roof-20,3,6)
 box(0xffcf62,x-1,roof-20,2,2)
 -- Круговой помост, подкосы и несколько разновысоких стоек.
 for i=-2,2 do
  local drop=3-abs(i)
  line(ink,x+i*8,y-17+drop,x+i*6,y-10+drop,2)
  box(ink,x+i*8-1,y-25+drop,2,10)
  box(0xec9d55,x+i*8-1,y-26+drop,2,2)
 end
 for side=-1,1,2 do
  for _,k in ipairs{-24,-17} do
   line(ink,x,y+k+3,x+side*18,y+k,k==-17 and 4 or 2)
   line(0xc38041,x,y+k+2,x+side*18,y+k-1)
  end
 end
 box(ink,x-10,y-12,8,14)
 box(0x9c4e25,x-9,y-11,5,12)
 box(0xffba3e,x-9,y-10,4,4)
 box(ink,x-8,y-10,1,4)
 box(ink,x+4,y-33,6,8)
 box(0xff9b27,x+5,y-32,4,6)
 box(0xffdf64,x+5,y-31,2,5)
 for j=1,3 do
  local u=x+5*j
  oval(ink,u,y,4,2)
  oval(j==2 and 0xe3b168 or 0xb9824f,u,y-4,3,4)
  box(0xffdc96,u-2,y-7,2,4)
  box(ink,u-1,y-8,3,1)
 end
 v.rotor={x=x-3,y=roof+1,r=28+rng(3),phase=rng(628)*.01,speed=.41+rng(19)*.01}
end

function M.draw(v,z)
 local rng=random(v.variant,907)
 local at,w,d,split,x,y=plots(v,z,rng)
 if v.mill then mill(v,x,y,rng) else
  if rng(3)==1 then
   local u,j,p=at(split,-14)
   if p.flow>4 then scarecrow(u,j) end
  end
 end
 if rng(4)>1 then
  local u,j,p=at(-w+8,19)
  if p.flow>8 then
   stack(u,j,rng)
   if rng(2)==1 then stack(u+11,j+4,rng) end
  end
 end
 fence(at,w,d,rng)
end

-- Четыре полотняных паруса. Поперечины, ткань и ось поворачиваются
-- вместе. Рисуем в пикселях мира, чтобы диагональ не замылилась.
function M.animate(v,time,paper)
 local axis=v.rotor
 if not axis then return end
 local x,y,r=axis.x,axis.y,axis.r
 local dark=paper and 0x392519 or 0x381e22
 local light=paper and 0xe7cda0 or 0xffe7ac
 local cloth=paper and 0xc49b62 or 0xd9a65d
 for i=0,3 do
  local a=axis.phase+axis.speed*time+i*math.pi*.5
  local c,s=cos(a),sin(a)
  local function strip(j,k,u,w,color,size)
   line(color,x+.94*(j*c-k*s),y+j*s+k*c,x+.94*(u*c-w*s),y+u*s+w*c,size)
  end
  strip(0,0,r,0,dark,3)
  strip(11,1,r,1,cloth,3)
  for k=2,6 do strip(8+k,k,r-1,k,light,2) end
  strip(13,6,r,6,dark,1)
  for j=13,r,5 do strip(j,0,j,6,dark,1) end
  strip(r,0,r,6,dark,2)
  strip(0,0,r,0,dark,2)
  strip(3,-1,r,-1,cloth,1)
 end
 oval(dark,x,y,4,4)
 oval(cloth,x-1,y-1,2,2)
 box(light,x-2,y-2,2,1)
end
return M
