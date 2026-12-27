-- Из сети гексов получаем мягкую кривую по земле. Отрезок между
-- соседями хранится один раз, развилка и подход к мосту имеют общие
-- координаты. Заранее вычисляем, какие деревья мешают проезду.
local B=require 'study.brush'
local W=require('landscape.world').width
local random=require('rng').random
local max,min,abs,sqrt,sin,pi=math.max,math.min,math.abs,math.sqrt,math.sin,math.pi
local box,oval,line,r=B.box,B.oval,B.line,B.round
local T={}
local function at(z,x,y) return z.data[r(y)*W+r(x)] end

local function bridge(q,z)
 local n,a,c=q.cell,q.a,q.c
 if a.y>c.y or a.y==c.y and a.x>c.x then a,c=c,a end
 local dx,dy=(c.x-n.x)/80,(c.y-n.y)/80
 -- Единица длины на плоскости, поперечная ось сплющена так же,
 -- как шесть сторон гекса. Перила идут вдоль настила даже по диагонали.
 local vx,vy=-dy/.52,dx*.52
 if vy<0 then vx,vy=-vx,-vy end
 local function sample(i) return at(z,n.x+dx*i,n.y+dy*i) end
 local lo,hi=-34,34
 while lo>-73 and sample(lo).flow<8 do lo=lo-1 end
 while hi<73 and sample(hi).flow<8 do hi=hi+1 end
 local za,zc=sample(lo).z,sample(hi).z
 local function deck(i,j,lift)
  local t=(i-lo)/(hi-lo)
  local height=za+(zc-za)*t+11*4*t*(1-t)
  return n.x+dx*i+vx*j,n.y+dy*i+vy*j-height-(lift or 0)
 end
 q.deck,q.lo,q.hi=deck,lo,hi
 q.first=a
 q.x,q.y=deck((lo+hi)/2,0)
end

-- Приподнятая деревянная переправа. Просвет между сваями оставляет
-- воду видимой, нижняя обвязка темнее досок, торцы ловят свет лампы.
local function drawBridge(q)
 local pos,lo,hi=q.deck,q.lo,q.hi
 local function beam(a,b,i,j,k,l,color,w)
  local x,y=pos(a,b,i)
  local u,v=pos(j,k,l)
  line(color,x,y,u,v,w)
 end
 local spans=math.ceil((hi-lo)/19)
 local function rails(side)
  for m=0,spans do
   local i=lo+(hi-lo)*m/spans
   local x,y=pos(i,side)
   local top=9+(m%spans==0 and 3 or 0)
   if side<0 or m%2==0 then
    box(0x392532,x-2,y-top,5,top+6)
    box(0x9e5930,x-1,y-top,2,top+4)
    box(0xffcc7b,x-2,y-top,4,2)
   end
   if m>0 then
    local k=i-(hi-lo)/spans
    beam(k,side,7,i,side,7,0x35222b,3)
    beam(k,side,8,i,side,8,0xd19659,1)
   end
  end
 end
 for m=1,spans-1 do
  local i=lo+(hi-lo)*m/spans
  for _,side in ipairs{-8,8} do
   local x,y=pos(i,side)
   local h=4+q.cell.y+(q.c.y==q.a.y and 0 or .45*i)-y
   oval(0x171b28,x,y+h,10,2,.64)
   box(0x271d29,x-3,y,7,h)
   box(0x98613a,x-2,y,2,h-3)
   box(0xc0decd,x-4,y+h+1,7,1,.77)
  end
 end
 rails(-11)
 for i=lo,hi,1 do
  local x,y=pos(i,10)
  box(0x301e20,x-1,y,3,6)
  box(0x764330,x-1,y+2,2,2)
  local color=i%5==0 and 0x543023 or i%5==1 and 0xf6c783 or i%3==1 and 0xba7343 or 0xd49056
  beam(i,-11,0,i,11,0,color,2)
 end
 rails(11)
end

local function knot(n)
 if n.knot then return n.knot end
 local x,y=n.x,n.y
 if n.site and not n.landing then
  -- Вынесенная вперёд площадь оставляет видимую колею у самих ворот.
  local feet={capital=26,village=15,inn=11,mine=9,fish=0}
  y=y+(feet[n.site.kind] or 0)
 elseif not n.bridge and not n.landing and not n.site then
  x=x+16*(n.noise-.5)
  y=y+6*sin(n.id*2.71)
  if n.road and #n.road==2 then
   local a,c=n.road[1],n.road[2]
   local pull=n.distance==1 and .09 or .19
   x=x+(a.x+c.x-2*n.x)*pull
   y=y+(a.y+c.y-2*n.y)*pull
  end
 end
 local a={x=x,y=y}
 n.knot=a
 return a
end
-- Для промежуточной точки берём общую касательную двух отрезков.
-- Изгибы намеренно несимметричны, в пределах 1/7 ширины гекса.
local function tangent(n,v)
 local a,c=knot(n),knot(v)
 local u=n.road
 if u and #u==2 and (u[1]==v or u[2]==v) and not n.site and not n.bridge and not v.bridge then
  local b=knot(u[1]==v and u[2] or u[1])
  return .52*(c.x-b.x),.52*(c.y-b.y)
 end
 return c.x-a.x,c.y-a.y
end

-- При пересечении крутого склона сдвиг по земле на пиксель может
-- изменить высоту на пять-шесть пикселей. Узкое окно в два шага
-- убирает зернистость. Начало и конец отрезка оставляем на месте.
-- Повторная выборка через равные расстояния выравнивает темп шага.
local function walkable(raw,water)
 local path,lengths={raw[1]},{0}
 local total=0
 for i=2,#raw do
  local p=raw[i]
  local y=p.y
  if not water and i<#raw then
   local reach=min(2,i-1,#raw-i)
   for j=1,reach do
    y=y+(raw[i-j].y+raw[i+j].y-2*p.y)*(3-j)/9
   end
  end
  local a=path[i-1]
  total=total+sqrt((p.x-a.x)^2+(y-a.y)^2)
  lengths[i]=total
  path[i]={x=p.x,y=y}
 end
 local steps,j={path[1]},2
 for i=2,#path-1 do
  local dist=total*(i-1)/(#path-1)
  while j<#path and lengths[j]<dist do j=j+1 end
  local p,q=path[j-1],path[j]
  local k=(dist-lengths[j-1])/max(.000001,lengths[j]-lengths[j-1])
  steps[i]={x=p.x+(q.x-p.x)*k,y=p.y+(q.y-p.y)*k}
 end
 steps[#path]=path[#path]
 return steps,path
end
-- У каждого ребра свой поток. Поэтому путь, который открыли уже во
-- время игры, можно нарисовать независимо от порядка обхода карты.
-- Знак поправки у обратного хода меняется вместе с нормалью.
local function curve(e,z,seed)
 local lo,hi=min(e.a.id,e.c.id),max(e.a.id,e.c.id)
 local rng=random(seed,654+lo*997+hi)
 local a,c=knot(e.a),knot(e.c)
 local dx,dy=tangent(e.a,e.c)
 local ux,uy=tangent(e.c,e.a)
 local water=e.a.bridge or e.c.bridge
 local start,finish
 if water then
  if not water.deck then bridge(water,z) end
  -- Середина видимого моста может быть сдвинута к пологому берегу.
  -- Оба участка должны встретиться в одной точке настила.
  local function station(n)
   if n==water.cell then return (water.lo+water.hi)/2 end
   return n==water.first and -80 or 80
  end
  start,finish=station(e.a),station(e.c)
  a,c=e.a,e.c
  dx,dy=c.x-a.x,c.y-a.y
  ux,uy=-dx,-dy
 end
 local wave=water and 0 or (rng(23)-12)*.47
 local points,walk,hidden={},{},{}
 local radius=(e.lane or e.trail) and 1.6 or e.highway and 8.25 or 4.7
 for i=0,64 do
  local t=i/64
  local k=t*t*(3-2*t)
  local h=t*(1-t)
  local bend=wave*(sin(pi*t)^2+(e.a.id==lo and .22 or -.22)*sin(2*pi*t))
  if e.a.id~=lo then bend=-bend end
  if i==0 or i==64 then bend=0 end
  local x=a.x+(c.x-a.x)*k+h*((1-t)*dx+t*ux)-bend*(c.y-a.y)/42
  local y=a.y+(c.y-a.y)*k+h*((1-t)*dy+t*uy)+bend*(c.x-a.x)/153
  local p=at(z,x,y)
  local j=r(y-p.z)
  local visible=p.flow>=0 and (not z.front or z.front[j*W+r(x)]<=y+3)
  local u,v=x,y-p.z
  if water then
   local k=start+(finish-start)*t
   if k>=water.lo and k<=water.hi then u,v=water.deck(k,0)
   else
    u=water.cell.x+(water.first.x-water.cell.x)*k/(-80)
    local ground=water.cell.y+(water.first.y-water.cell.y)*k/(-80)
    v=ground-at(z,u,ground).z
   end
  end
  -- Массив для перемещения непрерывен даже на коротких участках,
  -- которые скрыты передним склоном. На земле рисуем только видимое.
  walk[#walk+1]={x=u,y=v}
  hidden[#walk]=not visible and p.flow>=0 and not water
  if visible then
   points[#points+1]={x=r(x),y=j,foot=y,d=p.flow,
    w=radius+.47*sin(x*.21+y*.1)+rng(3)*.28,
    light=at(z,x-3,y-2).z-p.z}
  end
 end
 local steps,ground=walkable(walk,water)
 e.points,e.walk,e.behind=points,steps,{}
 -- Собираем отрезки, скрытые ближней стенкой перевала. Через воду
 -- пунктир не прокладываем. На ней за непрерывность отвечает настил.
 local first
 for i=1,#walk+1 do
  if hidden[i] then first=first or i
  elseif first then
   if i-first>=4 then
    local part={}
    for j=max(first-1,1),min(i,#walk) do part[#part+1]=ground[j] end
    e.behind[#e.behind+1]=part
   end
   first=nil
  end
 end
end

-- 65 точек в мировых координатах, включая оба конца. У существующей
-- дороги уже есть полный ход, после подготовки ей буфер высот не нужен.
function T.path(a,c,z,seed)
 local e=a.tracks and a.tracks[c]
 if not e then
  e={a=a,c=c,trail=true}
  curve(e,z,seed)
 end
 if a==e.a then return e.walk end
 local result={}
 for i=#e.walk,1,-1 do result[#result+1]=e.walk[i] end
 return result
end
function T.prepare(b,z,list)
 for _,q in ipairs(b.bridges) do
  q.a.landing=true q.c.landing=true
  bridge(q,z)
 end
 b.tracks={}
 for _,e in ipairs(b.roads) do b.tracks[#b.tracks+1]=e end
 for _,v in ipairs(b.places) do
  if v.lane then
   for i=2,#v.lane do
    b.tracks[#b.tracks+1]={a=v.lane[i-1],c=v.lane[i],lane=true}
   end
  end
 end
 for _,e in ipairs(b.tracks) do
  curve(e,z,b.seed)
  e.a.tracks=e.a.tracks or {}
  e.c.tracks=e.c.tracks or {}
  e.a.tracks[e.c],e.c.tracks[e.a]=e,e
  for i=#list,1,-1 do
   local t=list[i]
   if abs(t.x-e.a.x)<115 and abs(t.foot-e.a.y)<66 then
    for j=1,#e.points,4 do
     local p=e.points[j]
     local front=t.foot-p.foot
     local crown=t.id<=90 and 55*t.sy or 0
     if (p.x-t.x)^2+3.6*front^2<(p.w+10)^2 or
        (not e.lane and front>0 and front<crown and abs(p.x-t.x)<10*t.sx+4) then
      table.remove(list,i) break
     end
    end
   end
  end
 end
end

-- Пешеходный след. Штрихи отмеряем по длине пути в проекции, поэтому
-- шаг не зависит от плотности точек и наклона гекса. Пропускаем разрыв
-- между видимыми фрагментами в тех местах, где дорога уходит за склон.
local function dashes(points,paper,mask,behind)
 local distance=0
 local step,ink=behind and 10 or 13,behind and 4.5 or 8
 for i=2,#points do
  local a,c=points[i-1],points[i]
  local dx,dy=c.x-a.x,c.y-a.y
  local len=sqrt(dx*dx+dy*dy)
  if distance%step<ink and len>0 and (not a.foot or len<6) then
   if mask then line(0x610000,a.x,a.y,c.x,c.y,behind and 2 or 3)
   elseif behind then
    line(0x32212a,a.x,a.y,c.x,c.y,4,.75)
    line(0xffcd76,a.x,a.y,c.x,c.y,2)
   elseif paper then line(0x4e2e22,a.x,a.y,c.x,c.y,3,.91)
   else
    line(0x583524,a.x,a.y+.8,c.x,c.y+.8,3,.76)
    line(0xf8ca83,a.x,a.y,c.x,c.y,2,.95)
   end
  end
  distance=distance+len
 end
end

-- Непостоянная тропа поверх готового кэша. Цвет подбираем вручную,
-- так как динамический слой отображается уже после бумажного фильтра.
function T.trail(points,paper)
 dashes(points,paper,false)
end

-- Отдельная красная компонента для бумажного оттиска. Оттенки означают
-- обводку, штрих тропы, середину просёлка и сердцевину тракта. Обводим
-- сначала всю сеть, иначе каждая ветка перечеркнула бы соседнюю.
function T.mask(b)
 for _,e in ipairs(b.tracks) do
  for _,part in ipairs(e.behind) do dashes(part,false,true,true) end
  if e.lane or e.trail then dashes(e.points,false,true) end
 end
 for pass=1,3 do
  for _,e in ipairs(b.roads) do
   if not e.trail and not e.lane and (pass==1 or pass==(e.highway and 3 or 2)) then
    local color=pass==1 and 0x250000 or pass==2 and 0xa50000 or 0xff0000
    for _,p in ipairs(e.points) do
     local w=min(p.w,p.d+2)
     if pass==1 then oval(color,p.x,p.y,w+1.2,w*.5+1)
     else oval(color,p.x,p.y,w-.75,w*.5-.55) end
    end
   end
  end
 end
end

-- В центре просёлка трава прорастает там, где колёса телеги её не
-- примяли. По краям травы две колеи, на развилках они растворяются.
local function verge(e,i,x,y,w,dx,dy,rng)
 local strength=min(1,(i-1)/8,(#e.points-i)/8)
 if strength<=0 then return end
 local grass=.56+.24*sin(x*.18+y*.14)+.12*sin(x*.34-y*.23)
 oval(0x697631,x,y,2,1,strength*grass)
 if rng(5)==1 then
  box(0x464b28,x,y,2,1,.62*strength)
  box(0xb8b64c,x+1,y-1,1,1,.8*strength)
 end
 for k=-1,1,2 do
  local side=k*w*.57
  box(0xf4ce86,x+side*dy-1,y-side*dx*.52,3,1,.57*strength)
 end
end

-- Общие слои сразу для всех дорог. У развилки обочина не разрезает
-- соседний просёлок. Мелкую щебёнку и обрывистые колеи кладём сверху.
function T.draw(b)
 local rng=random(b.seed,459)
 for _,e in ipairs(b.tracks) do
  for _,part in ipairs(e.behind) do dashes(part,false,false,true) end
  if e.lane or e.trail then T.trail(e.points) end
 end
 for j=1,4 do
  for _,e in ipairs(b.roads) do
   if not e.trail and not e.lane then for i,p in ipairs(e.points) do
    local x,y,w=p.x,p.y,min(p.w,p.d+2)
    if j==1 then oval(0x62391f,x,y+1,w+3,w*.51+2,.053)
    elseif j==2 then oval(0x764125,x,y,w+1,w*.51+.6,.25)
    elseif j==3 then
     local grain=.057*sin(x*.13+y*.2)+.029*rng(4)
     local c=e.highway and B.mix(0xaa683c,0xffdf9c,.8-.072*p.light+grain)
          or B.mix(0x92502e,0xe7b773,.63-.14*p.light+grain)
     oval(c,x,y,w-.6,w*.49,.74)
    elseif i>1 then
     local a=e.points[max(1,i-3)]
     local dx,dy=x-a.x,(y-a.y)*1.9
     local len=max(1,sqrt(dx*dx+dy*dy))
     if not e.highway then verge(e,i,x,y,w,dx/len,dy/len,rng) end
     if rng(4)==1 then
      local side=(rng(2)*2-3)*(w+.4*rng(9))
      local u,v=x+side*dy/len,y-side*dx/len*.52
      box(0x5d5629,u-1,v,rng(4),1,.62)
      box(0xb2ae4b,u,v-2,1,rng(3),.8)
      if rng(5)==1 then box(0xe2ce66,u+1,v-1,2,1) end
     end
     if rng(5)<4 then
      local side=(rng(2)*2-3)*w*.56
      box(0x71391f,x+side*dy/len,y-side*dx/len*.52,2,1,.36)
     end
     if rng(3)==1 then
      local f=(rng(2)*2-3)*w*(.08*rng(16))
      local u,v=x+f*dy/len,y-f*dx/len*.52
      box(0x512e2c,u,v+1,rng(3),1,.48)
      box(0xffeba4,u,v,rng(3),1,.72)
     end
    end
   end end
  end
 end
end
-- У развилки ставим деревянный указатель на свободной обочине.
-- Доски направлены вдоль двух дорог. Рядом с трактиром достаточно вывески.
local function sign(n,z)
 local k=knot(n)
 local best,x,y=0
 for j=0,11 do
  local a=pi*j/6
  local u,v=r(k.x+22*math.cos(a)),r(k.y+12*sin(a))
  local p=at(z,u,v)
  local clear=math.huge
  for _,m in ipairs(n.road) do
   local w=knot(m)
   clear=min(clear,(u-k.x*.72-w.x*.28)^2+3.7*(v-k.y*.72-w.y*.28)^2)
  end
  if clear>best and p.flow>5 then x,y,best=u,v-r(p.z),clear end
 end
 if not x then return end
 B.contact(x,y,6)
 line(0x392229,x,y,x+13,y+4,3,.42)
 box(0x412129,x-2,y-25,4,26)
 box(0xb67138,x-1,y-25,2,24)
 box(0xffd787,x-2,y-25,4,2)
 for i=1,2 do
  local a=y-29+i*7
  local d=i==1 and 1 or -1
  box(0x421f25,x-7+d*4,a,16,6)
  box(i==1 and 0xc27537 or 0xa84a28,x-7+d*4,a+1,16,4)
  box(0xffda84,x-7+d*4,a+1,15,1)
  for j=1,3 do box(0xe8aa57,x+d*(11+j),a+j,1,7-2*j) end
  box(0x271526,x,a+3,2,2)
 end
end
function T.bridges(b,z)
 for _,n in ipairs(b.cells) do
  if n.road and #n.road>=3 and not n.site and not n.landing then sign(n,z) end
 end
 for _,q in ipairs(b.bridges) do drawBridge(q) end
end
return T
