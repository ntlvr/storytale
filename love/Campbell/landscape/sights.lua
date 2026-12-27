-- Особые места макета. Один раз на зерно переводим выбранные в ядре
-- гексы на видимую поверхность, рисуем вместе с землёй и кэшируем.
-- В живом слое остаются только пар и капли воды. Масштаб и палитра
-- совпадают с кистями этюда, источник света слева сверху.
local B,E=require 'study.brush',require 'study.earth'
local random=require('rng').random
local width=require('landscape.world').width
local box,line,oval,mix=B.box,B.line,B.oval,B.mix
local floor,abs,sin,cos,sqrt=math.floor,math.abs,math.sin,math.cos,math.sqrt
local min,max=math.min,math.max
local M={}

-- Ядро знает только центр клетки. Ищем опору ближе к этому центру,
-- без перекрытия склоном, а для струи — именно пиксель русла. Если
-- исток закрыт гребнем, ищем ближайший видимый участок того же ручья.
local function anchor(v,b,z)
 v.x,v.y=nil,nil
 local water=v.kind=='falls'
 local n=v.cell
 local score=math.huge
 local function probe(x,y)
  local p=z.data[y*width+x]
  if (water and p.flow>-4) or (not water and p.flow<16) then return end
  local h=floor(p.z+.5)
  if z.front[(y-h)*width+x]~=y then return end
  local cost=abs(x-n.x)+abs(y-n.y)*1.7
  if not water then
   cost=cost+abs(z.data[y*width+x-16].z-z.data[y*width+x+16].z)*2
   cost=cost+abs(z.data[(y-9)*width+x].z-z.data[(y+9)*width+x].z)*2
  end
  if cost<score then v.x,v.y,score=x,y-h,cost end
 end
 for i=1,water and 3 or 1 do
  local a=water and b.path[i] or n
  for y=a.y-16,a.y+16,4 do
   for x=a.x-32,a.x+32,4 do probe(x,y) end
  end
  if v.x then break end
 end
 if not v.x then
  v.x=n.x
  v.y=n.y-floor(z.data[n.y*width+n.x].z+.5)
 end
end

-- Не вырубаем рощу целиком. Удаляем только силуэты, которые рисовались
-- бы прямо поперёк ствола, чаши источника или каменной стенки.
local limits={ancient={68,135},spire={43,110},spring={61,48},falls={43,76},gorge={61,50}}
function M.prepare(b,z,list)
 for _,v in ipairs(b.landmarks) do
  anchor(v,b,z)
  local size=limits[v.kind]
  for i=#list,1,-1 do
   local t=list[i]
   local dx,dy=abs(t.x-v.x),t.y-v.y
   if dx<size[1] and dy>-size[2] and dy<(t.id>90 and 14 or 66*t.sy)+14 then
    table.remove(list,i)
   end
  end
 end
end

local function shadow(x,y,w,length)
 for j=1,6 do
  local f=j/6
  oval(0x131b2b,x+length*f,y+length*.36*f,w*(1-.28*f),w*.39,.13)
 end
 B.contact(x,y,w*.78)
end

-- Светлая сердцевина и тёмный кант на стволе. Ствол раздваивается
-- задолго до кроны, широкие корни уходят в траву на треть гекса.
local function bough(x,y,u,v,w)
 line(0x291b29,x,y,u,v,w+2)
 line(0x673833,x-1,y,u-1,v,w)
 line(0xc58245,x-w*.36,y,u-w*.36,v,max(1,floor(w*.20)))
end

-- Крона разложена на отдельные группы мелких золотистых листьев.
-- Верх и левый край ловят свет, нижняя сторона остаётся багряной.
local function foliage(x,y,r,rng,lit)
 local pal={0x401f37,0x723137,0xbf4d32,0xe78032,0xf0ac3f,0xffdb69,0xffecaa}
 for i=1,65 do
  local t=2.4*i
  local u,w=cos(t)*sqrt(i/67),sin(t)*sqrt(i/67)
  local a,b=x+r*u,y+r*w*.67
  local k=min(6,max(1,floor(3.8+lit-u-1.85*w+rng(3)*.45-.75)))
  local size=2+rng(4)
  oval(pal[max(1,k-1)],a,b+1,size,3)
  oval(pal[k],a-1,b-1,size-1,2)
  box(pal[k+1],a-3,b-3,rng(4),1)
  if w>0 and rng(8)==1 then
   for j=1,rng(6) do box(pal[k+1],a+sin(j),b+3*j,2,2) end
  end
 end
end

local function ancient(x,y,rng)
 local lean=rng(15)-8
 shadow(x,y,53,61)
 for i=1,8 do
  local u,v=cos(i*2.4)*34,sin(i*2.4)*9
  bough(x,y-15,x+u*.42,y+v-4,8)
  bough(x+u*.42,y+v-4,x+u,y+v,3)
 end
 bough(x,y-7,x+5,y-30,20)
 bough(x+4,y-29,x-4,y-53,15)
 bough(x-3,y-48,x+lean,y-97,11)
 for _,side in ipairs{-1,1} do
  local u,v=x+side*30+lean,y-51-rng(9)
  bough(x+1,y-37,u,v,9)
  bough(u,v,u+side*14,v-29,5)
  bough(u,v,u-side*10,v-33,6)
  for j=1,4 do
   local a=u+side*(2*j-6)
   line(0x4c552a,a,v-7,a+2,v+6+rng(12))
  end
 end
 oval(0x291624,x+3,y-19,4,9)
 for _,t in ipairs{{-48,-80,21,-1},{47,-83,21,-1},{23,-105,25,0},
                    {-25,-108,26,0},{-8,-125,18,1},{-17,-84,24,0},{16,-89,20,1}} do
  foliage(x+lean+t[1]+rng(7)-4,y+t[2]+rng(9)-5,t[3],rng,t[4])
 end
 for i=1,58 do
  local a=x+rng(113)-57
  local h=i%4==0 and y-rng(56)-12 or y+rng(21)-12
  box(i%3==0 and 0xffcc57 or 0xd57a28,a,h,1+rng(3),1+rng(2))
 end
end

-- Ломаная задаёт верхний контур скалы в долях размера. Грани спускаются
-- веером, в основании тают в траве. Шум тот же, что у хребтов.
local function profile(outline,t)
 for i=2,#outline do
  local a,b=outline[i-1],outline[i]
  if t<=b[1] then return a[2]+(b[2]-a[2])*(t-a[1])/(b[1]-a[1]) end
 end
 return outline[#outline][2]
end

local monolith={{-1,0},{-.78,.31},{-.57,.46},{-.51,.71},{-.22,.86},
                {.27,.99},{.45,.74},{.64,.61},{.74,.29},{1,0}}
local ledge={{-1,0},{-.7,.35},{-.55,.68},{-.29,1},{-.17,.85},{.05,.80},
             {.32,.99},{.55,.81},{.8,.29},{1,0}}
local function crag(x,y,w,h,outline,f,rng)
 local phase=rng(42)
 for i=-w,w do
  local t=i/w
  local u=x+i
  local top=profile(outline,t)*h+3*f(u*.19,phase)+1.4*f(u*.92,phase+3)
  local base=y+6*(1-t*t)+2*f(u*.16,phase+1)
  for j=0,floor(top) do
   local v=base-j
   local p=j/max(top,1)
   local grain=f(.38*u,.49*v)
   local q=t+.18*p+.042*f(u*.09,v*.08)
   -- Несколько больших плоскостей, на каждой более мелкая крошка.
   -- К лампе обращены верхняя грань и сколы слева.
   local stone=q<-.46 and .61 or q<-.08 and .82 or q<.26 and .34 or q<.64 and .21 or .44
   local seam=f(.12*u-.04*j,.026*v)
   local tint=stone+seam*.21+grain*.12-.22*(1-p)
   local color=mix(0x322f42,0xa2978b,tint)
   local cap=p+.11*t+.034*grain
   if cap>.92 then color=mix(0x756e68,0xd3bb98,.63+grain*.3+seam*.2) end
   if cap>1.01 or j+2>top and t<.31 then color=mix(color,0xe2d3af,.55) end
   local opacity=min(1,(j+2)/11,max(.14,(1-abs(t))*6))
   if outline==ledge then opacity=opacity*.87*(1-.65*max(0,p-.79)/.21) end
   box(color,u,v,1,1,opacity)
  end
 end
end

local function spire(x,y,rng,f)
 shadow(x,y,47,48)
 crag(x,y-2,53+rng(7),73+rng(14),monolith,f,rng)
 for i=1,17 do
  local t=rng(108)-54
  E.rock(x+t,y+7-abs(t)*.09+rng(7),rng(7)+1,rng(8)+2,rng(7)-4,.5)
 end
 for i=1,11 do E.sprig(x+rng(105)-53,y+rng(8)+8,rng,0x989246) end
end

-- Контуры чаш следуют слоистой породе. В каждом столбце своё дно,
-- ширина и высота минеральной корки. В местах перелива край исчезает.
local function basin(x,y,w,h,rng,f)
 local seed=rng(121)
 for j=-h-8,h+11 do
  for i=-w-10,w+10 do
   local u,v=x+i,y+j
   local vein=f(u*.075+seed,v*.13)
   local speck=f(u*.35,v*.46)
   local dy=j+3.4*sin(i*.083+seed)+.11*i
   local d=1-((i/w)^2+(dy/h)^2)+.48*vein+.15*speck
   if d>-.81 then
    local c
    if d<-.4 then c=mix(0x403646,0x806353,.48+speck*.37)
    elseif d<-.16 then c=mix(0x8d7353,0xc99d69,.62+speck*.43)
    elseif d<0 then c=mix(0x9f8d6e,0xe3d6a5,.66+vein*.62)
    else
     local glint=f(.13*u,.85*v)
     c=mix(0x77d7c5,0x18596c,d*.83+glint*.21)
     if glint>.51 and d>.07 then c=mix(c,0xe2fdd7,.68) end
    end
    box(c,u,v,1,1,min(1,(d+.81)*1.68))
   end
  end
 end
end
local function spring(x,y,rng,f)
 shadow(x,y,49,8)
 for i=1,19 do
  E.rock(x+rng(85)-43,y-rng(11)-18,rng(7)+3,rng(12)+3,rng(7)-4,.6)
 end
 basin(x-7,y-19,30,9,rng,f)
 basin(x+15,y-6,35,12,rng,f)
 basin(x-19,y+8,31,10,rng,f)
 -- Каменные языки заходят прямо в воду, разрывая светлую кайму.
 for _,spot in ipairs{{-42,-13},{34,-23},{-5,2},{30,9},{-36,17},{12,16}} do
  for i=1,6 do
   E.rock(x+spot[1]+rng(20)-10,y+spot[2]+rng(9)-5,rng(5)+1,rng(6)+2,rng(6)-3,.7)
  end
 end
end

local function falls(x,y,rng,f)
 -- Вода начинается узкой трещиной, огибает скол породы и только
 -- у подножия расширяется в облако брызг на оси русла.
 crag(x,y-8,54,72,ledge,f,rng)
 for j=-12,55 do
  local t=j/55
  local lip=min(1,(j+13)/18)
  local w=(8+7*t*t)*lip+rng(2)*.59
  local u=x+sin(t*5)*1.8+(1-lip)*sin(.28*j)*7
  local v=y-56+j
  box(0x28507c,u-w-2,v,2*w+3,1,.59)
  box(0x469bb7,u-w,v,2*w,1)
  box(0x8bd3d3,u-w,v,w*(.89+.2*sin(.44*j)),1)
  box(0xe1f6df,u-w+1,v,1+lip*rng(3),1,.8)
  if lip>.62 then box(0xc4edec,u-2,v,rng(4)+1,1,lip) end
  if j%4~=0 then box(0x9ce3dd,u+w-2,v,2,1,lip) end
 end
 for i=1,8 do
  local t=i%2==0 and -1 or 1
  E.rock(x+t*(17+rng(16)),y-rng(9),rng(5)+2,rng(11)+1,t*3,.5)
 end
 for i=1,35 do
  oval(i%2==0 and 0x83c7c6 or 0xd7f1de,x+rng(38)-20,y+rng(10)-6,rng(6),rng(3),.82)
 end
end

local function gorge(x,y,rng,f)
 -- Тёмное дно видно узкой полосой. Верхний край не возвышается
 -- над лугом, а обнажённая теневая стенка уходит вглубь земли.
 local sign=rng(2)*2-3
 local phase=rng(50)*.1
 local function cleft(cx,cy,length,shift,depth)
  for i=0,length do
   local t=i/length
   local u=cx+i
   local v=cy+shift*t+3*f(.16*u,phase)+5*sin(13*t+phase)
   local w=sin(t*math.pi)^.8*(depth+4*f(.095*u,phase+1))
   if w>.5 then
    local chip=f(.21*u,.45*v)
    local back=v-w*.62+chip*2
    local front=v+w*.52+f(.18*u,.18*v)*3
    local span=max(1,front-back)
    box(0x463531,u,back-4,1,span+8,.17)
    box(0x41373d,u,back,1,span+1)
    box(mix(0x514042,0x897364,.53+chip*.4),u,back,1,span*(.36+.15*chip))
    box(0x141425,u,back+span*.36,1,span*.65)
    box(0x060d1b,u,back+span*.74,1,span*.28)
    if chip>.28 then box(0xcfb77d,u,front,1,1,.79) end
    if rng(5)==1 then
     local a=rng(2)==1 and front+3 or back-1
     E.rock(u,a+rng(4)-2,rng(4)+1,rng(5)+1,rng(4)-2,.75)
    end
   end
  end
 end
 cleft(x-47,y+sign*25,48,-sign*28,5)
 cleft(x+8,y+sign*3,42,sign*7,4)
 cleft(x-64,y-sign*23,128,sign*46,14)
end

local draw={ancient=ancient,spire=spire,spring=spring,gorge=gorge,falls=falls}
function M.draw(b,z)
 for _,v in ipairs(b.landmarks) do
  draw[v.kind](v.x,v.y,random(v.variant,586),z.noise)
 end
end

-- Все частицы привязаны ко времени и положению ориентира. Новых
-- случайных чисел здесь нет. В PAPER оставляем тонкие блики на туши.
function M.animate(b,time,paper)
 local opacity=paper and .48 or 1
 local color=paper and 0xffebc6 or 0xe8fff1
 for _,v in ipairs(b.landmarks) do
  local x,y=v.x,v.y
  if v.kind=='spring' then
   for j=1,3 do
    for i=1,8 do
     local t=(time*.44+j*.41+i/8)%1
     local u=x+22*(j-2)+sin(t*7+j)*5+9*t
     local a=opacity*.15*sin(t*math.pi)
     oval(color,u,y-9-(j%2)*8-48*t,4+8*t,5+7*t,a)
    end
   end
  elseif v.kind=='falls' then
   for j=1,15 do
    local t=(time*1.25+j*.61)%1
    local u=x+((j*13)%19-9)*(1+.48*t)+sin(5*t)*1.8
    box(color,u,y-55+48*t*t,1+j%2,2+6*t,opacity*.81)
    local a=(time*1.7+.47*j)%1
    box(color,x+((j*17)%39-19)*(1+a*.6),y-12*sin(a*math.pi),2,2,opacity*(1-a))
   end
  end
 end
end
return M
