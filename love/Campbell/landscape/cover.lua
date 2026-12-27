-- Повторно используем кусты и кроны из утверждённого крупного плана.
-- Собираем атлас в памяти один раз на весь сеанс. У экземпляров разное
-- ветвление и наклон, дополнительно различаются ширина, высота и оттенок.
local W,E,B=require 'study.woods',require 'study.earth',require 'study.brush'
local world,random=require 'landscape.world',require('rng').random
local fen=require 'landscape.fen'
local g=love.graphics
local M={}
local width,view=world.width,world.view
local box,line,oval=B.box,B.line,B.oval
local floor,abs,sin=math.floor,math.abs,math.sin
function M.atlas()
 local rng=random(64,17)
 local a={}
 a.canvas=B.canvas(function()
  for i=1,108 do
   local x,y=(i-1)%12*80,floor((i-1)/12)*96
   local h=55+rng(22)
   local pine=i<=54
   local shrub=i>90
   local hue=pine and 1+i%3 or 1+i%5
   local draw=shrub and W.shrub or pine and W.fir or W.oak
   draw{x=x+39,y=y+87,w=shrub and 8+rng(5) or floor(h*(pine and .18 or .31))+rng(5),
    h=h,lean=rng(11)-6,shape=rng(38),tone=rng(20)*.1-1,hue=hue}
   a[i]=g.newQuad(x,y,80,96,960,864)
  end
 end,960,864)
 return a
end
local function snag(x,y,h,rng)
 local t=rng(7)-4
 line(0x291d32,x,y,x+t,y-h,4)
 line(0x86503a,x-2,y-2,x+t-2,y-h)
 for i=1,3 do
  local u=i%2==1 and -1 or 1
  local a=y-4-i*h*.17
  local w=3+rng(6)
  line(0x382131,x+t*.5,a,x+u*w,a-4,2)
  line(0x382131,x+u*w,a-4,x+u*(w+1),a-9)
 end
end
-- Разреженная сетка только для отбора корней. Выборка высоты из
-- фактической точки под стволом оставляет его стоять на склоне.
function M.place(b,s)
 local rng=random(b.seed,22)
 local list={}
 -- Нельзя заслонять центр просвета одинокой случайной елью. Берём
 -- только узкую середину, боковые кроны могут нависать над травой.
 local gaps={b.glade}
 for _,n in ipairs(b.pass) do gaps[#gaps+1]=n end
 if b.neck then gaps[#gaps+1]=b.neck end
 if b.valley then gaps[#gaps+1]=b.valley.centre end
 local function clear(u,v)
  for _,n in ipairs(gaps) do
   local radius=n.valley and 74 or n.glade and 54 or 30
   if (u-n.x)^2+3.3*(v-n.y)^2<radius^2 then return true end
  end
 end
 for y=view.y,view.y+view.h,11 do for x=view.x,view.x+view.w,15 do
  local u,v=x+rng(14),y+rng(10)
  local p=s.data[v*width+u]
  if p.tag>0 and p.flow>(p.tag==2 and 21 or 6) and p.snow<20 and p.stone<180 and s.front[(v-floor(p.z+.5))*width+u]==v then
   local d=p.forest/255
   local cluster=s.noise(u*.013,v*.018)
   local copse=(d*d*.58+.012+.022*cluster)*math.max(0,1-p.wet/210-p.stone/250-p.coal/220)
   local tree=rng(1000)<1000*copse
   local scale=math.min(.37+d*.31+rng(43)*.01,(v-p.z-view.y-6)/87)
   local kind
   if tree then
    local pine=rng(10)<=6+d+cluster*2 or p.stone>50
    kind=pine and rng(54) or 54+rng(36)
    if not pine and rng(4)==1 then kind=54+rng(7)*5 end
   elseif rng(100)<6 and p.snow<40 and p.coal<100 then
    kind=90+rng(18)
   end
   if kind and not clear(u,v) then
    list[#list+1]={id=kind,x=u,y=v-floor(p.z+.5),foot=v,sx=scale*(.82+rng(34)*.01),
     sy=scale,tint=rng(22)*.01+.79}
   end
  end
 end end
 table.sort(list,function(a,c) return a.foot<c.foot or a.foot==c.foot and a.x<c.x end)
 return list
end
-- Камыш по границам проток. По мере затопления от кочки остаётся
-- только пара верхушек и тёмная полоска отражения на воде.
local function tussock(x,y,d,moss,rng)
 local w=3+rng(6)
 oval(0x151f24,x+1,y+1,w+1,1,.69)
 if d>-3 then
  oval(0x44332a,x,y-1,w,2)
  oval(B.mix(0x625634,0x8d9445,moss),x-1,y-2,w-1,1)
 end
 for k=1,3+rng(4) do
  local u=x+rng(2*w)-w
  local h=4+rng(9)
  local tilt=rng(9)-4
  line(k%2==0 and 0x37422c or 0x909044,u,y-1,u+tilt,y-h)
  if k==1 then
   box(0x55301f,u+tilt-1,y-h-4,2,5)
   box(0xbc7638,u+tilt-1,y-h-4,1,3)
  end
 end
end

-- Ствол сломан в двух местах. Слева светлый край сухой коры, с веток
-- свисают пряди мха. Высота 25–53 пикселя, ниже живых деревьев леса.
local function skeleton(t)
 local rng=random(t.seed,193)
 local x,y=t.x,t.y
 local h=24+rng(29)
 local lean=(rng(2)==1 and 1 or -1)*(3+rng(12))
 local u,v=x+lean*.4,y-h*.46
 local a,b=x+lean,y-h*.77
 local function limb(x1,y1,x2,y2,w)
  line(0x201c24,x1,y1,x2,y2,w)
  line(0x675041,x1-1,y1,x2-1,y2,w-2)
  line(0xb79761,x1-floor(w/2),y1,x2-floor(w/2),y2)
 end
 for dir=-1,1,2 do
  line(0x2e2529,x,y-6,x+dir*(4+rng(4)),y,3)
 end
 limb(x,y-1,u,v,6)
 limb(u,v,a,b,4)
 limb(a,b,a+lean*.28+rng(9)-5,y-h,3)
 for dir=-1,1,2 do
  local sx,sy=u,v
  if dir==1 then sx,sy=(u+a)*.5,(v+b)*.5 end
  local ex,ey=sx+dir*(5+rng(7)),sy-rng(7)
  limb(sx,sy,ex,ey,3)
  line(0x2e2426,ex,ey,ex+dir*rng(6),ey-3-rng(8),2)
  line(0x473830,ex,ey,ex+dir*(4+rng(5)),ey+rng(3))
  if rng(3)~=1 then
   for k=1,rng(3) do box(0x565435,ex-dir*k,ey+1,1,2+rng(7)) end
  end
 end
end

local function mire(x,y,d,moss,rng,bare)
 if d<-9 then
  if rng(6)==1 then box(0x879477,x,y,rng(9),1,.32) end
  return
 end
 if d<17 and rng(120)==1 then
  -- Просвет вокруг каждого силуэта сохраняет читаемость в обзоре.
  for _,v in ipairs(bare) do
   if (x-v.x)^2+2*(y-v.y)^2<44^2 then return end
  end
  bare[#bare+1]={x=x,y=y,seed=rng(1000000)}
  oval(0x131c25,x+3,y,11,3,.68)
  for j=1,5 do box(0x1f1e26,x+rng(6)-4,y+2*j,3+rng(4),1,.62) end
  box(0xbab589,x-7,y,9,1,.73)
 elseif d<8 and rng(6)==1 then
  tussock(x,y,d,moss,rng)
 elseif d>4 and rng(6)==1 then
  E.sprig(x,y,rng,B.mix(0x53603a,0x9a943f,moss))
 end
end

function M.floor(b,s,list)
 local bare={}
 list.bare=bare
 local fenRoll=random(b.seed,194)
 local rng=random(b.seed,8)
 -- Одна попытка на 26 пикселей поверхности, как в первом макете.
 for i=1,floor(view.w*view.h/26) do
  local x,j=view.x+rng(view.w),view.y+rng(view.h)
  local p=s.data[j*width+x]
  local y=j-floor(p.z+.5)
  if p.tag>0 and s.front[y*width+x]==j then
   local d=p.flow
   if p.tag==2 then
    -- На пляже встречаются валуны и тёмная галька. На море оставляем
    -- место для анимированных гребней волн, без речного камыша.
    if d>-6 and d<18 and rng(8)==1 then
     E.rock(x,y,rng(6)+1,rng(6),rng(3)-2,rng(7)/8)
    elseif d>0 then box(0x825343,x,y,rng(4),1,.32) end
   elseif p.wet>85 and d>-26 then
    local depth,_,moss=fen(p,x,j,s.noise)
    mire(x,y,depth,moss,fenRoll,bare)
   elseif d<-4 then
    if rng(4)==1 then box(rng(2)==1 and 0x94d8cc or 0x143960,x,y,rng(7),1,.28) end
   elseif d<6 then
    if rng(4)==1 then E.rock(x,y,rng(4)+1,rng(5),rng(3)-2,rng(7)/8)
    elseif rng(3)==2 then
     for k=1,5 do
      local h,u=3+rng(8),x+rng(9)-5
      E.stalk(u,y,h,k%2==0 and 0x324f37 or 0x949641)
      if k==2 then box(0xa5552b,u+floor(h/2),y-h-2,2,4) end
     end
    end
   elseif p.stone>76 or p.snow>30 or p.coal>110 then
    if p.coal>130 and rng(60)==1 then snag(x,y,rng(16)+9,rng)
    elseif rng(28)==1 and p.snow<90 then E.rock(x,y,2+rng(7),rng(9),rng(5)-3,rng(9)/10) end
   else
    local c=B.mix(0xc4c569,0x24594a,p.forest/255)
    box(i%2==1 and c or 0x30382f,x,y,rng(5),1,.26)
    if i%5==0 then E.sprig(x,y,rng,c) end
    if i%39==0 then
     for k=1,3 do
      local u,v=x+rng(8)-4,y+rng(4)-2
      box(0x3b5e41,u,v-3,1,3)
      box(i%3==0 and 0xe17036 or 0xf3dc91,u,v-3,2,1)
     end
    end
   end
  end
 end
 for _,t in ipairs(list) do
  local h=t.id>90 and 8 or 60*t.sy
  local w=t.sx*(t.id>90 and 8 or 16)
  local dx,dy=(t.x-view.x-94)/view.w,(t.y-view.y-79)/view.h
  for j=1,5 do
   local a=j/6
   oval(0x141934,t.x+a*h*dx,t.y+a*h*dy*.54,w*(1-a*.5),w*.36,.165)
  end
  B.contact(t.x,t.y,w*.74)
 end
end
function M.canopy(a,list)
 -- Сухостой идёт на тот же прозрачный слой, что и кроны. Вода
 -- продолжает рябить за ветками, их контур сохраняется и в PAPER.
 table.sort(list.bare,function(a,b) return a.y<b.y end)
 for _,t in ipairs(list.bare) do skeleton(t) end
 g.setBlendMode('alpha','premultiplied')
 for _,t in ipairs(list) do
  local c=t.tint
  g.setColor(c,c+.05,1,1)
  g.draw(a.canvas,a[t.id],t.x,t.y,0,t.sx,t.sy,39,87)
 end
end
return M
