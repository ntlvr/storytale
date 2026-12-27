-- Прибрежные и горные промыслы. В модель не добавляют жителей, добычу
-- или суда на маршрутах. География задаёт адрес и направление к морю,
-- здесь находим видимую кромку воды и подгоняем причал под этот берег.
-- Статика рисуется один раз в общий кэш поселений. Остаются лишь блики.
local B,E=require 'study.brush',require 'study.earth'
local random=require('rng').random
local width=require('landscape.world').width
local box,line,oval,mix=B.box,B.line,B.oval,B.mix
local floor,abs,sin,cos,sqrt=math.floor,math.abs,math.sin,math.cos,math.sqrt
local ink,oak,bark,sun=0x211925,0xa5653d,0x5e3430,0xffc878
local M={}

-- Грубый тесаный брус. Узкий светлый срез вдоль левой или верхней стороны.
local function beam(x,y,u,v,w)
 line(ink,x,y,u,v,w)
 line(oak,x,y,u,v,w-2)
 line(0xefad63,x-1,y-1,u-1,v-1)
end
local function lamp(x,y)
 box(ink,x-3,y-4,7,9)
 box(0xea7327,x-2,y-3,5,6)
 box(0xffed7b,x-1,y-2,3,4)
 box(0xffface,x-1,y-2,2,2)
 oval(0xff9923,x,y,9,7,.14)
end
local function barrel(x,y)
 oval(ink,x+2,y+1,6,2,.7)
 box(bark,x-4,y-8,9,9)
 box(oak,x-3,y-8,4,8)
 box(0xe9ab60,x-3,y-7,1,8)
 for i=-6,-2,4 do box(ink,x-4,y+i,9,1) end
 oval(ink,x,y-9,4,1)
 oval(0xd59046,x,y-10,4,1)
 box(bark,x-2,y-10,4,1)
end

-- Ряды досок перпендикулярны оси пирса в плане. По вертикали исходная
-- плоскость сжата вдвое. Длину берём от фактической ватерлинии.
local function pier(x,y,dx,dy,length,rng)
 local steps=math.ceil(length/4)
 local function at(i,side)
  return x+dx*i-dy*side,y+(dy*i+dx*side)*.5
 end
 for i=0,steps do
  local u,v=at(i*length/steps,0)
  oval(0x132337,u+4,v+7,10,5,.50)
 end
 local piles={}
 for d=0,steps,4 do
  for j=-1,1,2 do
   local u,v=at(d*length/steps,8*j)
   box(ink,u-2,v-3,5,12)
   box(oak,u-1,v-2,2,10)
   box(0xbad9c6,u-2,v+8,5,1,.5)
   piles[#piles+1]={u,v}
  end
 end
 for i=0,steps do
  local d=i*length/steps
  local u,v=at(d,-8)
  local a,b=at(d,8)
  line(ink,u,v+2,a,b+2,5)
  line(mix(0x935032,0xe19856,rng(8)/9),u,v,a,b,4)
  line(0xf3bd75,u,v-1,a,b-1)
  if i%3==0 then line(bark,u,v,(a+u)*.5,(b+v)*.5) end
 end
 for _,p in ipairs(piles) do
  local u,v=p[1],p[2]
  box(ink,u-2,v-6,5,8) box(oak,u-1,v-5,2,6)
  box(sun,u-2,v-6,4,2)
 end
end
-- Проверяем экранный пиксель по таблице ближайших поверхностей. Нулевой
-- индекс у края макета значит, что за водой уже виден стол.
local function sea(z,x,y)
 local u,v=B.round(x),B.round(y)
 local row=z.front[v*width+u]
 if row==0 then return false end
 local p=z.data[row*width+u]
 return p.tag==2 and p.flow<0
end
-- Белый парус со швами и тёплой тенью. Соседняя лодка лежит под вёслами.
local function boat(x,y,sail,sign)
 local w=sail and 17 or 12
 oval(0x102841,x+2,y+2,w+2,4,.73)
 box(0x93dccc,x-w-1,y+2,w+3,1)
 for i=-w,w do
  local f=i/w
  local h=1-f*f
  local a=y-5-4*f*f
  box(ink,x+i,a,1,3+4*h)
  box(bark,x+i,a+1,1,1+3*h)
  box(0xe49447,x+i,a+1,1,1)
  box(i<0 and 0xa35431 or 0x773231,x+i,a+3,1,1)
  if h>.35 then box(0x50302c,x+i,a-2,1,3) end
 end
 if not sail then
  line(0xf6c470,x-8,y-11,x+7,y-3)
  line(0xe29757,x-7,y-5,x+7,y-11)
  return
 end
 local a=y-34
 line(ink,x,y-7,x,a,2)
 line(sun,x-1,y-11,x-1,a+1)
 line(bark,x,a+3,x+sign*15,y-7)
 line(ink,x,a+3,x-sign*14,y-8)
 for j=0,19 do
  local t=j/19
  local extent=B.round(15*t+3*sin(t*math.pi))
  local u=x+sign*2
  local v=a+4+j
  line(j==19 and 0xb87642 or 0xffedb9,u,v,u+sign*extent,v)
  if j>2 then line(0xe3ae6d,u,v,u+sign*extent*.30,v) end
  if j==5 or j==14 then line(0xd99455,u,v,u+sign*extent,v) end
  if j>5 then line(0xf8d995,x-sign*2,v,x-sign*(j-5)*.85,v) end
 end
 line(0xcb3730,x,a,x+sign*9,a+1,3)
 line(0xffad4d,x,a-1,x+sign*6,a)
end
local function dock(v,z,rng)
 local dx,dy=v.sea.x-v.x,(v.sea.y-2-v.y)*2
 local length=sqrt(dx*dx+dy*dy)
 dx,dy=dx/length,dy/length
 local shore=0
 while shore<length and not sea(z,v.x+dx*shore,v.y+dy*shore*.5) do shore=shore+1 end
 local start=math.max(0,shore-17)
 local finish=math.min(length+12,shore+34)
 -- Вытоптанный спуск от домиков к первой паре свай. Без него при
 -- широкой полосе песка настил казался бы оторванным от посёлка.
 for i=0,start,3 do
  local x,y=v.x+dx*i,v.y+dy*i*.5
  oval(0x6b452f,x,y,7,4,.36)
  oval(0xecbd78,x,y-1,5,3,.59)
  box(0xffda97,x+rng(9)-5,y+rng(4)-3,3,1,.64)
 end
 pier(v.x+dx*start,v.y+dy*start*.5,dx,dy,finish-start,rng)
 -- Ищем стоянку вдоль пирса. Обе оконечности, борта и киль обязаны
 -- приходиться на море. У обреза макета может уместиться лишь шлюпка.
 v.boats={}
 for i=1,2 do
  local best,score=nil,math.huge
  local w=i==1 and 18 or 13
  local side=i==1 and 1 or -1
  local tipX,tipY=v.x+finish*dx,v.y+finish*dy*.5
  for y=tipY-32,tipY+32,3 do
   for x=tipX-44,tipX+44,3 do
    local ax,ay=x-v.x,2*(y-v.y)
    local cross=dx*ay-dy*ax
    local along=dx*ax+dy*ay
    local distance=math.max(0,along-finish)
    local cost=(along-finish-8)^2+(cross-30*side)^2
    if cost<score and side*cross>7 and cross^2+distance^2>(w+13)^2
      and ax*ax+ay*ay>61^2 and sea(z,x-w,y) and sea(z,x+w,y) and sea(z,x,y)
      and sea(z,x,y-5) and sea(z,x,y+4) and (i==2 or y>325) then
     best,score={x=x,y=y},cost
    end
   end
  end
  if best then
   boat(best.x,best.y,i==1,rng(2)*2-3)
   v.boats[#v.boats+1]=best
  end
 end
end

-- У сигнальной башенки три грани, красная полоса и крытый фонарь.
-- Её хорошо видно с дальнего берега даже при масштабе обзора.
local function beacon(v,x,y,h)
 B.contact(x,y,13)
 for j=0,h do
  local r=10-floor(4*j/h)
  local stripe=j<5 or j>h*.45 and j<h*.70
  box(ink,x-r-1,y-j,r*2+3,1)
  box(stripe and 0xbb4232 or 0xe8c68a,x-r,y-j,r*2,1)
  box(stripe and 0x732735 or 0x87736b,x+1,y-j,r,1)
  box(stripe and 0xfc7433 or 0xffefbd,x-r,y-j,3,1)
 end
 box(ink,x-4,y-9,6,10)
 box(oak,x-3,y-8,3,8)
 box(ink,x-2,y-h+3,3,5)
 y=y-h
 box(ink,x-10,y-4,21,5) box(sun,x-10,y-4,13,1)
 box(ink,x-7,y-14,15,10)
 box(0xff9120,x-5,y-13,11,8)
 box(0xfff1a5,x-4,y-12,6,6)
 box(bark,x+1,y-13,1,8)
 for j=0,8 do
  box(0x20304a,x-9+j,y-14-j,19-2*j,1)
  box(0x368486,x-8+j,y-15-j,9-j,1)
 end
 box(sun,x-1,y-25,2,4)
 v.lightX,v.lightY=x,y-9
end
local function fish(v,z,rng)
 local x,y=v.x,v.y
 local side=v.sea.x>x and 1 or -1
 local cottage=require('landscape.town').cottage
 oval(0x201e2b,x+3,y+3,50,15,.27)
 dock(v,z,rng)
 -- Хижины отодвинуты от причала. Узор сети и серебро улова перед
 -- дверью различимы при приближении, издалека остаются парус и маяк.
 local a=x-side*28
 cottage(a,y-7,36+rng(5),30+rng(9),v.variant)
 beacon(v,x+side*9,y-5,31+rng(7))
 cottage(a-side*11,y+11,28+rng(6),24+rng(6),v.variant+19)
 barrel(a+side*8,y+8)
 barrel(a+side*16,y+10)
 local u=x-side*15
 for j=-1,1,2 do beam(u+10*j,y+18,u+10*j,y+7,3) end
 for j=-10,10 do
  local b=y+11-j*j*.03
  box(0x4f332e,u+j,b,1,1)
  if j%4==0 then
   box(ink,u+j,b+1,2,5)
   box(0xc0d8c5,u+j,b+1,1,4)
  end
 end
end

-- Рудник. Тёмный проём в грубой породе, стянутой деревянной крепью.
-- В отличие от одиночных валунов здесь сколы собираются вокруг арки.
local function ore(x,y,rng)
 local w=3+rng(5)
 E.rock(x,y,w,3+rng(7),rng(5)-3,.45)
 if rng(3)==1 then
  box(0xba6129,x-3,y-5,5,3)
  box(0xffc467,x-2,y-5,2,2)
 end
end

-- Камень над штольней: светлая плоскость скола, косой разлом и
-- несколько вкраплений окисленной руды. Меняем наклон для каждой глыбы.
local function boulder(x,y,w,h,rng)
 local shift=rng(14)-7
 local face=.16+rng(8)*.035
 local hue=rng(8)*.07
 local base=mix(0x3a3243,0x584740,hue)
 for j=0,h do
  local t=j/h
  local a=x+shift*(1-t)
  local l=a-floor(w*(.3+.7*t))-floor(1.2*sin(j*.29))
  local r=a+floor(w*(.55+.45*t))+floor(sin(j*.45))
  local k=l+floor((r-l)*(.63-face*t))
  local u=y+j-h
  local c=mix(base,0xc7b69f,.17+.16*(1-t)+.05*sin(u*.21)+hue*.07)
  box(base,l,u,r-l+1,1)
  box(c,l,u,k-l,1)
  if j<3 then box(0xb89f78,l,u,r-l+1,1)
  elseif j<h*.7 then box(0xdbc098,l,u,1,1,.52) end
  if j%4==1 then
   local dx=rng(r-l)
   box(j%3==0 and 0x191830 or 0xd9b07c,l+dx,u,2,1,.34)
  end
  if j>5 and j<15 then
   box(0x883d26,k+1,u,2,1)
   if j%4<2 then box(0xe68e41,k,u,2,1) end
  end
 end
end
local function hoist(x,y,h,side)
 -- Наклонная пара опор и приподнятая площадка с канатным колесом.
 local top=y-h
 for j=-1,1,2 do
  beam(x+j*17,y,x+j*8,top,5)
 end
 for j=1,2 do
  local a,b=top+h*(j-1)/2,top+h*j/2
  local u=7+4*j
  beam(x-u,b,x+u-4,a,3)
  beam(x+u,b,x-u+4,a,3)
  beam(x-u-3,b,x+u+3,b,4)
 end
 beam(x-15,top,x+15,top,6)
 for j=-1,1,2 do beam(x+9*j,top,x+9*j,top-19,4) end
 for j=0,7 do
  box(j%3==0 and 0x602427 or 0xa3412c,x-17+j,top-18-j,34-j*2,1)
  box(0xe6733a,x-17+j,top-18-j,9,1)
 end
 box(0xffb645,x-10,top-26,20,2)
 local u=top-10
 oval(ink,x,u,9,9)
 oval(0xa65d2e,x,u,8,8)
 oval(0x30222c,x,u,6,6)
 for j=0,3 do
  local a,b=cos(j*.7854)*7,sin(j*.7854)*7
  line(0xd29147,x-a,u-b,x+a,u+b)
 end
 oval(sun,x,u,2,2)
 -- Трос к подвесному бадейному подъёмнику.
 beam(x,u+11,x+side*23,u+11,4)
 line(ink,x+side*6,u-5,x+side*23,u+9,2)
 line(ink,x+side*23,u+9,x+side*23,u+25,2)
 local a=x+side*23
 box(ink,a-5,u+24,11,10)
 box(oak,a-4,u+25,5,7)
 box(sun,a-4,u+25,8,1)
 box(ink,a-5,u+29,9,1)
end
local function portal(x,y)
 oval(0x221b29,x,y-18,17,14)
 box(0x150f1b,x-16,y-20,33,21)
 for j=-1,1,2 do
  beam(x+j*16,y,x+j*14,y-26,6)
  beam(x+j*16,y-12,x+j*5,y-25,4)
  box(0x56312a,x+9*j-1,y-15,2,12)
 end
 box(0x4a2624,x-10,y-16,21,2)
 beam(x-21,y-26,x+21,y-26,7)
 for i=-1,1,2 do
  box(ink,x+14*i-2,y-28,4,5)
  box(0xc4ac83,x+14*i-1,y-27,2,2)
 end
 oval(0xef721a,x-3,y-8,6,6,.12)
 box(0xffb04b,x-5,y-10,2,3)
end
local function track(x,y,side,rng)
 local function at(t)
  return x+side*(12*t+35*t*t),y+20*t
 end
 for i=0,10 do
  local a,b=at(i*.1)
  line(ink,a-9,b+2,a+9,b-2,3)
  line(0xc08146,a-9,b+1,a+9,b-3)
 end
 for j=-1,1,2 do
  for i=1,18 do
   local a,b=at((i-1)/18)
   local u,v=at(i/18)
   line(ink,a+6*j,b-j,u+6*j,v-j,3)
  end
  for i=1,18 do
   local a,b=at((i-1)/18)
   local u,v=at(i/18)
   line(0xbdb49f,a+6*j,b-j-1,u+6*j,v-j-1)
  end
 end
 local a,b=at(.74)
 oval(0x111022,a+2,b,13,4,.75)
 for j=-1,1,2 do
  oval(ink,a+j*6,b-1,4,4)
  oval(0xad9577,a+j*6,b-2,2,2)
 end
 for j=1,7 do ore(a+rng(13)-7,b-9,rng) end
 for j=0,9 do
  local w=12-floor(j*.4)
  box(ink,a-w,b-12+j,2*w+1,1)
  box(j%4==0 and 0x4a3031 or 0xbc6a34,a-w+1,b-12+j,w+3,1)
  box(0x65312a,a+4,b-12+j,w-4,1)
 end
 box(sun,a-10,b-12,18,1)
 for j=-1,1,2 do box(0x31232a,a+j*6,b-11,2,8) end
end
local function mine(v,rng)
 local x,y=v.x,v.y
 local side=rng(2)*2-3
 -- За воротами выработка в уступе скалы. Гребень поднимается
 -- в сторону ближайшей вершины, остаётся место под колесо копра.
 local ledge=random(v.variant,910)
 local sign=-side
 local highest=0
 for _,n in ipairs(v.cell.adj) do
  if n.rock>highest then highest=n.rock sign=n.x>x and 1 or -1 end
 end
 for j=1,5 do oval(0x221b30,x+10*j*sign,y-13,35,16,.13) end
 for i=1,11 do
  local u=(i*11-55)+ledge(5)
  local t=1-abs(u-14)/72
  local k=ledge(14)+t*51
  boulder(x+u*sign,y-15+ledge(8),11+ledge(7),12+k,ledge)
 end
 for j=1,32 do
  local u=ledge(24)+46
  local a=j%3==0 and -sign or sign
  E.rock(x+a*u,y-15+ledge(22),2+ledge(7),2+ledge(9),a*ledge(4),.41)
 end
 B.contact(x,y,46)
 for j=1,4 do oval(0x151a29,x+6*j,y+2*j,42,14,.12) end
 oval(0x6a4d38,x,y+8,49,14,.58)
 for j=1,60 do
  local u,w=x+rng(105)-53,y+rng(22)-4
  box(j%2==0 and 0x322334 or 0xe5b970,u,w,rng(5),1,.53)
 end
 for j=1,19 do
  local u=rng(80)-41
  local h=15+rng(16)+22*(1-abs(u)/42)
  boulder(x+u,y-8+j*.56,rng(7)+7,h,rng)
 end
 hoist(x+side*26,y-1,39+rng(8),side)
 for j=1,26 do
  local a=j%2==0 and 1 or -1
  ore(x+(21+rng(24))*a,y-5+j*.59,rng)
 end
 portal(x,y+5)
 track(x,y+3,-side,rng)
 barrel(x+side*22,y+15)
 barrel(x+side*31,y+18)
 v.lightX,v.lightY=x+side*15,y-11
 lamp(v.lightX,v.lightY)
end

function M.draw(v,z)
 local rng=random(v.variant,849)
 if v.kind=='fish' then fish(v,z,rng)
 elseif v.kind=='mine' then mine(v,rng) end
end
function M.animate(v,time,paper)
 -- Дымка вокруг огня накладывается поверх общего освещения макета.
 -- На бумаге остаётся только соответствующая краска на статичном слое.
 if paper or not v.lightX then return end
 local fishery=v.kind=='fish'
 local t=time+v.variant*.031
 local k=fishery and 1.3+.55*sin(2*t) or .72+.18*sin(5*t)
 for j=1,3 do oval(0xff891d,v.lightX,v.lightY,6*j,4*j,k*.085) end
 box(0xffef95,v.lightX-1,v.lightY-1,3,3,math.min(.96,k))
 if fishery then
  for _,p in ipairs(v.boats) do
   for i=1,4 do
    local f=(time*.69+i*.25)%1
    box(0xa9e2e4,p.x+i*6-19+5*f,p.y+3+4*f,3+i,1,.7*sin(f*math.pi))
   end
  end
 end
end
return M
