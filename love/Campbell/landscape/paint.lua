-- Цвет и свет на рельефе. Два массива байтов живут до загрузки в Canvas.
-- Во втором слое красный канал задаёт воду, зелёный — туман, синий —
-- лаву на суше или глубину океана на воде, альфа отделяет стол от земли. Все координаты в пикселях.
local ffi=require 'ffi'
local G=require 'landscape.world'
local fen=require 'landscape.fen'
local W,H=G.width,G.height
local M={}
local min,max,abs,sin,floor=math.min,math.max,math.abs,math.sin,math.floor
local function mix(a,b,t) return a+(b-a)*t end
local function byte(t) return max(0,min(255,floor(t+.5))) end
local function sat(t) return max(0,min(1,t)) end
function M.layer(land)
 local grid,f=land.data,land.noise
 local img=love.image.newImageData(W,H)
 local mask=love.image.newImageData(W,H)
 local rgba=ffi.cast('uint8_t*',img:getFFIPointer())
 local wet=ffi.cast('uint8_t*',mask:getFFIPointer())
 -- В последнем проходе останется только видимый пиксель каждого столбца.
 -- Трава за гребнем не должна проступать на скале поверх снега.
 land.visible=love.data.newByteData(2*W*H)
 local front=ffi.cast('uint16_t*',land.visible:getFFIPointer())
 ffi.fill(front,land.visible:getSize(),0)
 land.front=front
 local last=ffi.new('int[?]',W)
 -- На боковом краю из-за сдвига рядов один столбец может несколько раз
 -- выходить за край земли. Рисуем торец сразу за каждой такой кромкой,
 -- иначе цвет следующего гекса растянется на всю высоту просвета.
 local function rim(x,y,start,p)
   for j=start,y+30 do
    local i=(j*W+x)*4
    local h=j-y
    local t=(x-20)%80
    local f=sin(t*.078)*.1+.47
    local r,g,b=58+67*f,36+32*f,42+13*f
    if h<=0 then r=74+8*sin(j*.31) g=49 b=47 end
    if h==2 or h==19 then r,g,b=208,137,68 end
    if h>=14 and h<=17 or h>24 then r,g,b=37,23,37 end
    if t==0 or t==39 then r,g,b=r*.72,g*.72,b*.72 end
    if p.flow<0 and h<13 then
     local a=abs(sin(x*123.14))
     r,g,b=29+a*21,60+a*53,95+a*60
    end
    if h>26 then r,g,b=16,14,29 end
    front[j*W+x]=0
    wet[i]=0 wet[i+1]=0 wet[i+2]=0 wet[i+3]=h<13 and 64 or 0
    rgba[i]=r rgba[i+1]=g rgba[i+2]=b rgba[i+3]=255
   end
 end
 -- Вторая поверхность держит горизонт тени в направлении света лампы.
 local shade=ffi.new('float[?]',W)
 for y=G.view.y,G.view.y+G.view.h-1 do
  local height=0
  for x=G.view.x,G.view.x+G.view.w-1 do
   local k=y*W+x
   local p=grid[k]
   if p.tag>0 then
    local z=p.z
    local d=p.flow
    local ry=y-floor(z+.5)
    local first=ry
    if last[x]>0 then first=min(first,last[x]+1) end
    last[x]=ry
    local forest,rock,ice,ash,marsh=p.forest/255,p.stone/255,p.snow/255,p.coal/255,p.wet/255
    local v=p.patch/255
    local chip=f(x*.29,y*.38)
    local fleck=f(x*.11,y*.21)
    local grain=sin(.07*x+sin(y*.25))+sin(x*.19+y*.33)+sin(.14*x-y*.17)
    local t=12*(v-.5)+grain*2.4+chip*3.8+fleck*3
    local red,green,blue=155-111*forest+t,156-86*forest+t,73-8*forest+t*.72
    local grass=sat(.66+(.45-v)*1.4+fleck*.3)*p.hill/255
    red,green,blue=red-44*grass,green-17*grass,blue+4*grass
    -- Два плана: освещённые сухие травы и охристый луговой подлесок.
    local meadow=sat((v-.44)*3)*sat(1-forest*2-p.hill/250)
    red=red+38*meadow green=green+10*meadow blue=blue+3*meadow
    -- Нормаль по двум соседним точкам. На внешнем срезе не притягиваем
    -- горизонт к несуществующей земле за пределами макета.
    local left,back=grid[k-1],grid[k-W]
    local dx=left.tag>0 and z-left.z or 0
    local dy=back.tag>0 and z-back.z or 0
    local slope=(dx*.88+dy*.4)/math.sqrt(.36+dx*dx+dy*dy)
    height=max(z,height-.68)
    local sh=max(0,height-z,shade[x]-z)
    shade[x]=max(shade[x]-1.22,z)
    local delta=sat(sh*.036)
    local hot=0
    if marsh>0 and p.tag~=2 then
     -- Мокрый торф в ложбинах и более светлый мох на пятачках суши.
     local moss
     d,marsh,moss=fen(p,x,y,f)
     red=mix(red,51+40*moss+t,marsh)
     green=mix(green,49+58*moss+t,marsh)
     blue=mix(blue,39+12*moss+t*.7,marsh)
    else marsh=0 end
    if ash>0 then
     -- На внешнем склоне гари среди охристой травы проступают
     -- рыжие осыпи. Угольный тон начинается за этим сухим поясом.
     local straw=sat(ash*3.3)*(1-forest*.8)
     red=mix(red,156+t,straw)
     green=mix(green,108+t,straw)
     blue=mix(blue,63+t*.6,straw)
     ash=sat((ash-.18)/.72)
     local crack=abs(f(x*.026,y*.044)+.14*fleck+.065*chip)
     hot=sat((.074-crack)*18)*sat((ash-.57)*4)*sat((.57-v)*6)
     red=mix(red,88+51*fleck+18*chip+28*v,ash)+hot*129
     green=mix(green,49+19*fleck+10*chip,ash)+hot*44
     blue=mix(blue,53+11*fleck+4*chip,ash)-hot*14
    end
    if rock>0 then
     -- Нижние склоны теплее скал. Между валунами остаются полосы
     -- зелени. Контраст растёт с высотой, сохраняя отдельные гребни.
     local gravel=sat(rock*2.8)
     red=mix(red,133+19*fleck+t,gravel)
     green=mix(green,123+14*fleck+t,gravel)
     blue=mix(blue,87+10*fleck+t,gravel)
     rock=sat((rock-.18)/.82)
     local facet=math.floor(2.5*slope+3)*6-18
     red=mix(red,104+facet+12*fleck+6*chip,rock)
     green=mix(green,99+facet+11*fleck+6*chip,rock)
     blue=mix(blue,107+facet*.37+12*fleck+6*chip,rock)
     if ice>0 then
      local edge=f(x*.043+y*.012,y*.058)
      ice=sat((ice+.28*edge+.12*chip+.14*slope-.33)*2.64)
      red=mix(red,218+15*fleck,ice)
      green=mix(green,229+10*fleck,ice)
      blue=mix(blue,235+7*fleck,ice)
     end
    end
    -- На снегу светлее отражённый свет. Сжимаем перепад яркости
    -- и синхронно ослабляем синий канал в глубоких тенях.
    if rock>.32 then slope=floor(slope*5+.5)/5 end
    local gain=1+slope*(.50-.23*rock+.20*(p.hill/255)*(1-rock))-delta*(.36-.16*rock)
    local penumbra=delta*.4+max(0,-slope)*.43
    red=red*gain green=green*(gain+.10*penumbra)
    blue=blue*(1+slope*.24-delta*.19)+penumbra*18
    if p.tag==2 then
     -- Сухой песок у травы, влажный охристый край, пена и бирюзовая
     -- отмель. Вдали от берега цвет переходит в глубокий синий.
     if d>0 then
      local sand=sat((23-d+fleck*9+v*6)/13)
      local sun=sat(d/10)
      red=mix(red,157+57*sun+t,sand)
      green=mix(green,120+61*sun+t,sand)
      blue=mix(blue,77+35*sun+t,sand)
     else
      local depth=sat(-d/105)
      local shelf=(1-depth)^2
      local crest=sat(1+d/5+.23*fleck)
      local shine=3*sin(y*.59+x*.07)+5*fleck+chip*4+v*17
      red=14+50*shelf+shine+144*crest
      green=46+114*shelf+shine+84*crest
      blue=85+65*shelf+shine+80*crest
      hot=.06+.94*depth
     end
    elseif d<8 then
     local rim=sat((8-d)/6)
     red=mix(red,87+t-31*marsh,rim)
     green=mix(green,96+t-43*marsh,rim)
     blue=mix(blue,73+t-34*marsh,rim)
    end
    if d<=0 and p.tag~=2 then
     hot=0
     local edge=sat((d+17)/17)
     local shine=6*sin(y*.7+x*.08)+6*fleck+5*chip+8*v
     red=27+edge*47+shine green=70+edge*78+shine blue=117+edge*34+shine
     if d>-1.7 then red=red+48 green=green+35 blue=blue+24 end
     if marsh>0 then
      local slick=shine*.56+11*edge
      red=mix(red,19+slick,marsh)
      green=mix(green,41+slick+7*edge,marsh)
      blue=mix(blue,42+slick-4*edge,marsh)
     end
    end
    local r,g,b=byte(red),byte(green),byte(blue)
    local water=byte(sat(-d/3)*255)
    local fog=byte(marsh*255)
    for yy=first,ry do
     front[yy*W+x]=y
     local i=(yy*W+x)*4
     rgba[i]=r rgba[i+1]=g rgba[i+2]=b rgba[i+3]=255
     wet[i]=water wet[i+1]=fog wet[i+2]=byte(hot*255) wet[i+3]=255
    end
    if grid[k+W].tag==0 then
     rim(x,y,ry+1,p)
     last[x]=0
    end
   end
  end
 end
 return img,mask
end
return M
