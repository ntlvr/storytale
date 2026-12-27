-- Только движение над готовым рельефом. make получает карту, её высоты
-- и список крон, а возвращает несколько траекторий и параметры рисунка.
-- Большие буферы высот и деревья остаются у сборщика карты. draw зависит
-- от времени, а не частоты кадров. Ничто здесь не меняет географию.
local World=require 'landscape.world'
local B=require 'study.brush'
local random=require('rng').random
local W,view=World.width,World.view
local floor,sin,abs,min,max=math.floor,math.sin,math.abs,math.min,math.max
local box,oval,line=B.box,B.oval,B.line
local M={}
local function clamp(x,a,b) return min(b,max(a,x)) end

-- У воды высота равна двум пикселям. Сверяем с фактическим передним
-- планом: над скрытым участком русла может нависать берег или скала.
-- Проверка ведётся с запасом под поворот листа и рябь за ним.
local function visible(x,y,z,trees,marks)
 for dy=-4,4,4 do
  for dx=-8,8,4 do
   local p=z.data[(y+dy)*W+x+dx]
   if p.tag~=1 or p.flow>=-2 or z.front[(y+dy-2)*W+x+dx]~=y+dy then return false end
  end
 end
 for _,t in ipairs(trees) do
  -- Учитываем наклон, ветер и размер исходной ячейки атласа 80×96.
  if abs(x-t.x)<40*t.sx+10 and y<t.y+9*t.sy+7 and y>t.y-87*t.sy-4 then return false end
 end
 for _,m in ipairs(marks) do
  if m.kind=='falls' and m.x and abs(m.x-x)<34 and y>m.y-84 and y<m.y+20 then return false end
 end
 return true
end

-- От истока к морю. На каждом поперечном сечении ищем середину потока
-- по удалению от берега. Так не нужно повторять зависящие от рельефа
-- изгибы реки. На озере слабая тяга к оси не даёт листу метаться.
local function course(b,z,trees)
 local path={}
 for i=1,#b.path-1 do
  local a,c=b.path[i],b.path[i+1]
  local dx,dy=c.x-a.x,(c.y-a.y)*1.82
  local width=math.sqrt(dx*dx+dy*dy)
  local steps=floor(width/2)
  for j=0,steps-1 do
   local u,v=a.x+dx*j/steps,a.y+(c.y-a.y)*j/steps
   local prev=path[#path]
   local x,y,cost=nil,nil,math.huge
   for offset=-26,26,2 do
    local xx=B.round(u-dy*offset/width)
    local yy=B.round(v+dx*offset/width/1.82)
    local score=z.data[yy*W+xx].flow+.017*offset*offset
    if prev then score=score+.044*((xx-prev.x)^2+3*(yy-prev.y-2)^2) end
    if score<cost then x,y,cost=xx,yy,score end
   end
   -- Под настилом лист исчезает и показывается ниже по течению.
   local covered=false
   for _,span in ipairs(b.bridges) do
    local dx=(span.a.x-span.cell.x)/80
    local dy=(span.a.y-span.cell.y)/41.6
    local gap=(x-span.cell.x)*dy-(y-span.cell.y+11)*dx/.52
    if abs(gap)<32 and abs(span.x-x)<92 and abs(span.y-y)<62 then covered=true end
   end
   path[#path+1]={x=x,y=y-2,alpha=not covered and visible(x,y,z,trees,b.landmarks) and 1 or 0}
  end
 end
 -- Плавное погружение в тень кроны и выход из неё на другом берегу.
 -- Отсеиваются и просветы, в которых лист мелькнул бы на один кадр.
 for i=1,#path do
  local p=path[i]
  p.alpha=min(p.alpha,i==1 and 0 or path[i-1].alpha+.11)
 end
 for i=#path,1,-1 do
  local p=path[i]
  p.alpha=min(p.alpha,i==#path and 0 or path[i+1].alpha+.11)
  if p.alpha<.31 then p.hidden=true end
 end
 return path
end

-- Углы доски скошены. На верхнем и нижнем краях полоса пролёта уже.
-- Радиус включает и боковой разлёт птиц, и последние клочья облака.
local function pass(x,y,radius)
 local inset=(y<535 or y>1400) and 350 or 148
 return clamp(x,view.x+inset+radius,view.x+view.w-inset-radius)
end

function M.make(b,z,trees)
 local decor={river=course(b,z,trees or {}),leaves={},flights={},clouds={}}
 local rng=random(b.seed,673)
 local count=clamp(floor(#decor.river/175),3,7)
 for i=1,count do
  decor.leaves[i]={offset=(i-.8+rng(38)*.01)/count,phase=rng(628)*.01,red=rng(3)==1}
 end
 local forest,peaks={},{}
 for _,n in ipairs(b.cells) do
  if n.kind=='forest' and n.inland>=2 then forest[#forest+1]=n end
  if n.kind=='snow' then peaks[#peaks+1]=n end
 end
 -- Стая пролетает над разными участками леса. Между пролётами пауза.
 for i=1,min(4,#forest) do
  local n=table.remove(forest,rng(#forest))
  local y=clamp(n.y-z.data[n.y*W+n.x].z-68,453,1475)
  local flight={x=pass(n.x,y,285),y=y,dir=rng(2)==1 and 1 or -1,tilt=rng(53)-27,birds={}}
  for j=1,3+rng(3) do
   local rank=floor(j/2)
   flight.birds[j]={lag=rank*19+rng(6),side=rank*(j%2==0 and 11 or -11)+rng(5),
    beat=10+rng(40)*.1,phase=rng(628)*.01}
  end
  decor.flights[i]=flight
 end
 -- Два вытянутых слоя водяной пыли на разных высотах. Рваные края
 -- набраны короткими полупрозрачными мазками с тёплой верхушкой.
 for i=1,min(2,#peaks) do
  local n=table.remove(peaks,rng(#peaks))
  local y=clamp(n.y-z.data[n.y*W+n.x].z+22,419,1490)
  local cloud={x=pass(n.x,y,278),y=y,period=33+rng(11),puffs={}}
  for j=1,16 do
   local x=rng(138)-69
   local h=1-abs(x)/98
   cloud.puffs[j]={x=x,y=(rng(19)-12)*h,w=11+rng(32),h=(4+rng(9))*h,phase=rng(628)*.01}
  end
  decor.clouds[i]=cloud
 end
 return decor
end

local function leaves(d,t,paper)
 local path=d.river
 for _,leaf in ipairs(d.leaves) do
  -- При шаге выборки около двух пикселей это 17 пикселей за секунду.
  local p=path[1+floor((leaf.offset*#path+t*8.5)%#path)]
  if p and not p.hidden then
   local x,y,a=p.x,p.y,(p.alpha-.30)/.70
   local roll=sin(t*1.7+leaf.phase)
   local edge=paper and 0x55321d or 0x762e19
   local color=leaf.red and 0xd55923 or 0xf6ae2f
   if paper then color=leaf.red and 0x9e4829 or 0xcd873e end
   box(0x152839,x-4,y+1,9,2,.5*a)
   box(0xffefbd,x-6,y+3,4+roll,.9,.5*a)
   box(edge,x-3,y-1,7,3,a)
   box(color,x-2,y-2,5,3,a)
   line(edge,x-3,y,x-6,y+roll*2,1,a)
   box(paper and 0xf0c674 or 0xffe88f,x-1,y-2,3,1,a)
   box(color,x+2,y-roll,3,1,a)
  end
 end
end

local function mist(d,t,paper)
 for i,c in ipairs(d.clouds) do
  local u=(t/c.period+.33+(i-1)*.52)%1
  local a=clamp(min(u,.78-u)*6,0,1)*(paper and .54 or 1)
  if a>0 then
   local x,y=c.x+(u-.39)*408,c.y+sin(6*u+i)*6
   for _,h in ipairs(c.puffs) do
    local phase=h.phase+t*.34
    local xx,yy=x+h.x+sin(phase)*4,y+h.y+sin(phase*.64)*2
    oval(paper and 0xffefc9 or 0xcce1ef,xx,yy,h.w,h.h,.095*a)
    oval(paper and 0xffefc9 or 0xfff4dc,xx-3,yy-h.h*.44,h.w*.84,h.h*.48,.095*a)
    box(0xffedce,xx-h.w,yy+h.h+3,h.w*1.23,1,.14*a)
   end
  end
 end
end

local function birds(d,t,paper)
 if #d.flights==0 then return end
 local beat=(t+5.4)/17
 local f=d.flights[1+floor(beat)%#d.flights]
 local u=(beat%1)*1.5
 if u>=1 then return end
 local opacity=clamp(min(u,1-u)*7,0,1)
 local ink=paper and 0x33221a or 0x161828
 local sun=paper and 0xfbe7bc or 0xffefd1
 local x=f.x+f.dir*(u-.5)*398
 local y=f.y+f.tilt*(2*u-1)+sin(u*6.28)*12
 for _,b in ipairs(f.birds) do
  local phase=b.phase+b.beat*t
  local glide=clamp(1+1.2*sin(.22*phase),0,1)
  local lift=sin(phase)*glide
  local xx=B.round(x-f.dir*b.lag+sin(.7*t+b.phase)*2)
  local yy=B.round(y+b.side+sin(.8*t+b.phase)*2-lift)
  local tip=B.round(-1-4*lift)
  local span=8-floor(2*abs(lift))
  -- Два излома крыла, затем спинка и точка света на голове.
  for side=-1,1,2 do
   local elbow=xx+side*4
   local h=yy-2-lift*2
   line(ink,xx,yy,elbow,h,2,opacity)
   line(ink,elbow,h,xx+side*span,yy+tip,1,opacity)
   line(sun,xx+side*2,yy-2,elbow,h-1,1,.82*opacity)
  end
  box(ink,xx-2,yy-1,5,3,opacity)
  box(sun,xx+f.dir,yy-1,2,1,opacity)
 end
end

function M.draw(decor,time,paper,zoom)
 leaves(decor,time,paper)
 mist(decor,time,paper)
 birds(decor,time,paper)
end
return M
