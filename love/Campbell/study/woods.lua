-- Растительность рисуем от корня. Под пологом кроны смыкаются,
-- у опушки расходятся. Направление ветвей, высота и оттенок зависят
-- от экземпляра. Случайных вызовов в draw нет, ветер движет готовый слой.
local B=require 'study.brush'
local E=require 'study.earth'
local noise=require('study.patch').noise
local box,oval,line,mix=B.box,B.oval,B.line,B.mix
local floor,sin=math.floor,math.sin
local W={}
local palettes={
 {0x12273a,0x174044,0x296051,0x679057,0xb4b365},
 {0x122438,0x19354a,0x245753,0x457d63,0x91b26f},
 {0x1e2c38,0x25453d,0x40683e,0x849749,0xcbbb5b},
 {0x312038,0x613338,0xa74e32,0xd57836,0xe3a64f},
 {0x172739,0x293c39,0x5e6739,0xa38b41,0xe1b64f}}
local function colors(p,tint)
 local out={}
 for i,c in ipairs(palettes[p]) do out[i]=mix(c,tint<0 and 0x101b38 or 0xc39b62,math.abs(tint)*.14) end
 return out
end
local function trunk(x,y,h,lean)
 local w=h>52 and 4 or 3
 line(0x26192a,x,y,x+lean,y-h,w+1)
 line(0x764431,x-1,y,x+lean-1,y-h,w-2)
 line(0x4a292b,x,y-4,x-5,y)
 box(0xb7733f,x-2,y-h*.29,1,h*.18)
end
-- Ступень одной ветви получается несколькими поперечными срезами.
-- Зубцы снизу вырезаны по разному шуму на соседних ярусах.
local function fir(t)
 local x,y,h,s,lean=t.x,t.y,t.h,t.shape,t.lean
 local pal=colors(t.hue,t.tone)
 local fat=t.w*1.12
 trunk(x,y,h*.74,lean*.68)
 local levels=4+s%3
 for i=levels,1,-1 do
  local a=(i-1)/(levels-1)
  local w=fat*(.31+.69*a^.75)
  local u=x+lean*(1-a*.76)
  local v=y-h+h*(.21+.61*a)
  local length=h*(.21+.13*a)
  for j=-floor(w),floor(w) do
   local f=j/w
   local drop=math.abs(f)^.76
   local twig=noise(floor(j/2)+s,i+t.x)
   local top=v-length*(1-drop)+sin(j*.84+s)*1.18
   local bot=v-3+4*drop+twig*3+sin(j*1.52+s)*1.26
   local light=math.max(0,math.min(1,(-f*.61+.43)+.18*sin(j*.66+s)+.10*twig))
   local face=light>.75 and 4 or light>.37 and 3 or 2
   local height=math.max(2,bot-top)
   box(pal[1],u+j,top,1,height)
   box(pal[math.max(2,face-1)],u+j,top,1,height*.75)
   box(pal[face],u+j,top,1,height*(.44+.28*twig))
   if twig>.27 and f<.07 then
    box(pal[f<-.35 and 5 or 4],u+j,top,1,1+twig)
   end
   if j%3==0 then box(pal[math.max(2,face-1)],u+j,bot-3,1,3) end
  end
  -- Слой за слоем, на лапах слева тёплая узкая кромка.
  for m=-1,1,2 do
   local A=u+(w-1)*m
   line(pal[m<0 and 4 or 2],u+m*w*.18,v-length*.62,A,v-2,2)
   line(pal[m<0 and 5 or 3],u+m*w*.46,v-length*.39,A,v-3)
   for j=1,3 do
    local e=A-m*j*w*.16
    line(pal[m<0 and 3 or 2],e,v-j*2,e-m*3,v-j+1,2)
   end
  end
 end
 line(pal[4],x+lean-1,y-h+3,x+lean,y-h-2)
 box(pal[5],x+lean-1,y-h-2,2,2)
end
-- Округлые кроны собраны из направленных пучков листьев.
local function tuft(x,y,w,h,pal,shade,seed)
 local function tier(n) return pal[math.max(1,math.min(5,n+shade))] end
 for j=-h,h do
  local f=j/h
  local u=math.sqrt(math.max(0,1-f*f))
  local n=noise(j+seed,x)
  local a=x-w*u-n*2
  local b=x+w*u+sin(j*1.83+seed)*1.47
  local length=math.max(2,b-a)
  box(pal[1],a,y+j,length+1,2)
  box(tier(2),a,y+j,length*.88,1)
  if f<.49 then box(tier(3),a,y+j,length*(.63-.35*f+n*.08),1) end
  if f<.04 then box(tier(4),a,y+j,length*(.18-.39*f+n*.21),1) end
  if f<-.32 and n>.27 then box(tier(5),a,y+j,2+n*3,1) end
 end
 for i=1,w do
  local a=noise(seed,i)*1.54-.81
  local b=noise(y,i)*1.44-.73
  local k=a+b<-.67 and 5 or a+b>.47 and 2 or 3
  box(tier(k),x+w*a,y+h*b,2+i%3,1+i%2)
 end
end
local function oak(t)
 local x,y,h,w=t.x,t.y,t.h,t.w
 local pal=colors(t.hue,t.tone)
 local u=x+t.lean
 local v=y-h+w*.9
 trunk(x,y,h*.88,t.lean)
 line(0x39232c,x,y-h*.25,u+w*.78,v+w*.54,3)
 line(0x835239,x-1,y-h*.33,u-w*.76,v+w*.54,2)
 oval(pal[1],u,v+2,w,w*.84)
 for i,p in ipairs{{.53,.24,.54,-1},{-.54,.33,.57,0},{.13,.54,.52,-1},
    {.5,-.27,.54,0},{-.15,.07,.68,0},{-.64,-.19,.49,0},{-.11,-.41,.55,0}} do
  local f=w*p[3]
  tuft(u+w*p[1]+sin(t.shape+i)*1.9,v+w*p[2],floor(f),floor(f*.8),pal,p[4],i+x)
 end
end
local function shrub(t)
 local pal=colors(t.hue,t.tone)
 for i=1,3 do
  tuft(t.x+(i-2)*t.w*.61,t.y-3-(i==2 and 4 or 0),floor(t.w*.5),3+i%2,pal,0,t.x+i)
 end
end
local function free(b,x,y,w,h)
 local pt=b.get(x,y)
 if not pt or pt.cleared or pt.path<5+w*.27 or pt.water<w*.43 then return false end
 if x>360-w and x<508+w and y<172+h then return false end
 if x>165-w and x<241+w and y>142 and y-h<244 then return false end
 if x>259-w and x<380+w and y>126 and y-h<213 then return false end
 return true
end
function W.plant(b,rng)
 local items={}
 local function add(x,y,k,w,h,hue)
  local place={x=x,y=y,h=h,w=w,lean=rng(9)-5,shape=rng(39),hue=hue,tone=(rng(21)-11)*.1,
     draw=k,tree=true}
  items[#items+1]=place
 end
 for i=1,1700 do
  local x,y=44+rng(550),64+rng(257)
  local pt=b.get(x,y)
  if pt and pt.density>rng(110)*.008+.075 then
   local cone=rng(5)<4
   local h=math.min(y-12,26+rng(34)+floor(pt.density*21))
   if y>230 then h=math.floor(h*.79) end
   local w=math.floor(h*(cone and .185 or .31))+rng(4)
   local ok=free(b,x,y,w,h)
   if ok then
    for _,t in ipairs(items) do
     local min=(w+t.w)*(.92-.39*pt.density)
     if ((t.x-x)/min)^2+((t.y-y)/(.59*min))^2<1 then ok=false break end
    end
   end
   if ok then
    local color=cone and rng(3) or (rng(3)==1 and 3 or rng(2)+3)
    add(x,y,cone and fir or oak,w,h,color)
   end
  end
 end
 for i=1,130 do
  local x,y=45+rng(550),65+rng(256)
  local pt=b.get(x,y)
  if free(b,x,y,6,10) and pt.density>.12 then
   if i%4==0 then
    add(x,y,function(t) E.rock(t.x,t.y,t.w,t.h,t.lean,.6) end,rng(6)+3,rng(7)+4,1)
   else add(x,y,shrub,5+rng(5),10,rng(5)) end
  end
 end
 -- Не заслоняем полотно дороги у ближнего среза. Укороченные деревья
 -- у кромки заменяет молодой подлесок. Рисунок всего остального сохраняется.
 for _,t in ipairs(items) do
  if t.x<199 and t.y>229 and t.y-t.h<237 or t.x>385 and t.y>232 and t.y-t.h<233 then
   local cluster=sin(t.x*.111)*.5+.5
   local trim=(.52+cluster*.46)*(.69+.41*noise(t.x,t.y))
   t.h=math.max(9,math.floor((t.y-235)*trim))
   t.w=math.min(t.w,math.max(6,t.h*.29))
   if t.h<22 then t.draw=shrub t.h=9 end
  end
 end
 table.sort(items,function(a,c) return a.y<c.y or a.y==c.y and a.x<c.x end)
 b.trees=items
end
function W.shadows(b)
 for _,t in ipairs(b.trees) do
  -- След тени на земле направлен от настольной лампы (54,57).
  local x,y=t.x,t.y
  local len=t.h*.75
  local fall=math.max(.14,(y-57)/440)
  for j=1,5 do
   local a=j/6
   if b.get(x+a*len,y+a*len*fall) then
    oval(0x141934,x+a*len,y+a*len*fall,t.w*(1-a*.5),t.w*.36,.165)
   end
  end
  B.contact(x,y,t.w*.77)
 end
end
-- Полноразмерный стол берёт тот же рисунок, но сам решает, где лес.
W.fir,W.oak,W.shrub=fir,oak,shrub
return W
