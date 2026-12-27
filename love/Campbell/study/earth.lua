-- Лицевая поверхность макета. Стоимость растеризации платим один раз,
-- при открытии сцены. Цвет фона и пятна растительности получают одну
-- оценку густоты из сердцевины и шести треугольников вокруг неё.
local B=require 'study.brush'
local P=require 'study.patch'
local box,oval,line,mix=B.box,B.oval,B.line,B.mix
local sin,abs,floor,noise=math.sin,math.abs,math.floor,P.noise
local E={}
local function field(n,x,y)
 local dx,dy=x-n.x,y-n.y
 local u,v=abs(dx)/40,abs(dy)/24
 local distance=math.max(u,v+u*.5)
 if distance>1 then return end
 local face
 if v<=u*.5 then face=dx>0 and 1 or 4
 elseif dy>0 then face=dx>0 and 2 or 3
 else face=dx>0 and 6 or 5 end
 local a=n.tree and 1 or 0
 local b=n.sides[face]=='forest' and 1 or 0
 -- Середина занимает примерно треть радиуса. На самой границе вес
 -- соседа одинаков с двух сторон, внутри ломаем линию пятнами дёрна.
 local x1=math.max(0,(distance-.26)/.74)
 local t=x1+x1*(1-x1)*.64*(sin(x*.26+y*.48)+sin(x*.61-y*.24))
 local mass=a+(b-a)*math.min(1,math.max(0,t))
 return mass
end
local function index(x,y) return y*640+x end
-- Толщина следа измеряется на земле: вертикаль проекции сжата вдвое.
-- Таблицы расстояний одновременно дают береговую полосу и свободное
-- место для корней. Никаких проверок отдельных стволов в каждом кадре.
local function stroke(ribbons)
 local map={}
 for _,samples in ipairs(ribbons) do
  for j=1,#samples,2 do
   local p=samples[j]
   local wide=p.w+15
   for y=floor(p.y-wide*.55),floor(p.y+wide*.55) do
    local dy=(y-p.y)*1.82
    for x=floor(p.x-wide),floor(p.x+wide) do
     local k=index(x,y)
     local d=math.sqrt((x-p.x)^2+dy*dy)-p.w
     if d<(map[k] or 99) then map[k]=d end
    end
   end
  end
 end
 return map
end
function E.layout(b)
 local road,river=stroke(b.road),stroke(b.river)
 local grid,edge={},{}
 for _,n in ipairs(b.cells) do
  for y=n.y-24,n.y+24 do for x=n.x-40,n.x+40 do
   local m=field(n,x,y)
   if m then
    local key=index(x,y)
    local band=.75*sin(y*1.82+x*.61)+.96*sin(x*.16-y*.52)+noise(x,y)*1.5
    local stream=(river[key] or 50)+band+sin(x*.4+y*.26)*1.9
    local path=(road[key] or 50)+band*.81
    local green=m*.72+.12+.065*sin(x*.086+y*.222)+.073*sin(y*.156-x*.23)
    grid[key]={x=x,y=y,water=stream,path=path,density=green,cleared=n.cleared}
    edge[x]=math.max(y,edge[x] or 0)
   end
  end end
 end
 b.ground=grid b.edge=edge
 b.get=function(x,y) return grid[index(B.round(x),B.round(y))] end
end
local function ground(px)
 local x,y=px.x,px.y
 local d,m,t=px.water,px.density,px.path
 local stain=sin(x*.07+sin(y*.25))+sin(x*.19+y*.33)+sin(x*.14-y*.17)
 local fleck=noise(floor(x/3),floor(y/2))
 local light=floor(2*stain+fleck*3)/30
 local c=mix(0x93954c,0x22413e,m+light)
 if m<.42 then c=mix(c,0xc2ab54,math.max(0,.12+.14*stain)) end
 if d<10 then c=mix(0x405b4d,c,d/10) end
 if t<4 then
  local soil=mix(0x94613c,0xebbd71,.56+.18*stain+.31*fleck-m*.29)
  if t>-2 then soil=mix(soil,0x855233,.42) end
  if t<-2 and t>-4 then soil=mix(soil,0xfcd089,.42) end
  c=mix(c,soil,(4-t)*.23)
 end
 if d<4 then c=mix(0x533f39,0x958051,.42+light+fleck*.21) end
 if d<1 then c=mix(0x344449,0x52827a,.4+light) end
 if d<0 then
  local h=.12*sin(y*.7+x*.08)+.12*noise(floor(x/7),y)
  c=mix(0x295582,0x56a5a2,math.max(0,(d+14)/16)+h)
  c=mix(c,0x14335b,.21+.13*sin(x*.19+y*.24))
  if d>-1.6 then c=mix(c,0xb4cfaa,.25+fleck*.32) end
 end
 return c
end
-- Камни отличаются сколом, высотой, наклоном и цветом породы. Светлая
-- грань смотрит к лампе слева. Под каждым камнем два уровня тени.
local function rock(x,y,w,h,lean,tone)
 local c=mix(0x736376,0x666b67,tone)
 oval(0x17283b,x+w*.35,y,w+1,math.ceil(w*.3),.65)
 for j=0,h do
  local a=j/h
  local l=floor(x-w*(.38+.63*a)+lean*(1-a))
  local r=floor(x+w*(.7+.39*a)+lean*(1-a))
  local f=floor(l+(r-l)*(.60-.32*a))
  box(0x333446,l,y-h+j,r-l+1,1)
  box(c,l,y-h+j,math.max(1,f-l),1)
  if j==0 or j==1 and w>4 then box(0xb6ac88,l,y-h+j,r-l,1) end
 end
end
local function stalk(x,y,w,color)
 for i=0,w do
  local u=x+math.floor(i*i/(w*1.68))
  box(color,u,y-i,1,2)
 end
end
local function sprig(x,y,rng,c)
 local hue=mix(c,0xd6c568,rng(18)/100)
 local h=rng(3)+1
 box(0x334334,x-2,y,5,1,.63)
 line(c,x,y,x-2,y-h+1) line(hue,x+1,y,x+2,y-h)
 box(rng(3)==1 and 0xd3ca74 or c,x,y-h,1,h)
end
function E.paint(b,rng)
 -- Открытая кромка из дерева и двух тонких медных полос. Рисуем срез
 -- по общему силуэту поля, чтобы внутри не проступали швы.
 for x=40,600 do
  local y=b.edge[x]
  if y then
   local z=x%80
   local warm=x<300 and .58 or .2
   local tone=mix(0x392436,0x884530,warm+sin(z*.08)*.1)
   box(0x0c0b19,x,y+8,1,19,.8)
   box(0x201627,x,y,1,22)
   box(tone,x,y,1,18)
   box(0x241727,x,y+13,1,3)
   box(mix(0x9b5d42,0xfbc673,warm),x,y+14,1,1)
   box(0x55312d,x,y+4,1,4)
   box(0xab633e,x,y+3,1,1)
   box(0x38252c,x,y+1,1,2)
   if z==0 or z==39 then box(0x191223,x,y+2,1,17,.46) end
  end
 end
 -- Полоска синей краски на торце отмечает выход русла за край.
 for x=40,600 do
  local y=b.edge[x]
  local pt=y and b.get(x,y)
  if pt and pt.water<0 and y>284 then
   local k=noise(x,4)
   box(mix(0x162c52,0x214165,k),x,y,1,12)
   box(mix(0x4184a2,0x34608d,k),x,y,1,3+8*k)
   box(0x8bbfb8,x,y+1,1,1+k*3,.72)
  end
 end
 local data=love.image.newImageData(640,360)
 for k,px in pairs(b.ground) do
  local c=ground(px)
  data:setPixel(px.x,px.y,floor(c/65536)/255,floor(c/256)%256/255,c%256/255,1)
 end
 local g=love.graphics
 local layer=g.newImage(data)
 layer:setFilter('nearest','nearest') g.setColor(1,1,1) g.draw(layer)
 -- Визуальные группы: несколько травинок, мелкая осыпь, цветы и блики.
 for i=1,5500 do
  local x,y=39+rng(561),61+rng(265)
  local pt=b.get(x,y)
  if pt then
   local d,t=pt.water,pt.path
   if d<-3 then
    if rng(3)==1 then box(rng(2)==1 and 0x94d8cc or 0x143960,x,y,rng(7),1,.23) end
   elseif d<6 then
    if rng(3)==1 then rock(x,y,rng(4)+1,rng(4),rng(3)-2,rng(7)/8) end
   elseif t<1 then
    box(rng(3)==1 and 0x945937 or 0xffda89,x,y,rng(4),1,.54)
   else
    local c=mix(0xc4c569,0x24594a,pt.density)
    box(i%2==1 and c or 0x30382f,x,y,rng(5),1,.26)
    if i%5==0 then sprig(x,y,rng,c) end
    if i%35==0 then
     for j=1,3 do
      local u,v=x+rng(8)-4,y+rng(4)-2
      box(0x3b5e41,u,v-3,1,3)
      box(i%3==0 and 0xe17036 or 0xf3dc91,u,v-3,2,1)
     end
    end
   end
  end
 end
 for i=1,300 do
  local x,y=185+rng(226),68+rng(249)
  local pt=b.get(x,y)
  if pt and pt.water>-3 and pt.water<8 and pt.path>7 then
   if i%2==0 then rock(x,y,4+rng(4),3+rng(5),rng(5)-3,rng(9)/10)
   else
    for j=1,6 do
     local h,u=3+rng(7),x+rng(9)-5
     stalk(u,y,h,j%2==0 and 0x324f37 or 0x949641)
     if j==2 then box(0xa5552b,u+floor(h/2),y-h-2,2,4) end
    end
   end
  end
 end
end
E.rock,E.sprig,E.stalk=rock,sprig,stalk
return E
