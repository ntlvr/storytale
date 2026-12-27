-- Рельеф целиком строится в момент смены зерна. Гекс = сердцевина и
-- шесть клиньев. Для каждого клина берём общую с соседом сторону и
-- вершины. Вблизи остаётся пиксельный рисунок, при отдалении виден
-- цельный массив с освещёнными склонами, без обводки отдельных гексов.
local ffi=require 'ffi'
local World=require 'landscape.world'
local random=require('rng').random
local W,H=World.width,World.height
local abs,sin,cos,max,min,sqrt,floor=math.abs,math.sin,math.cos,math.max,math.min,math.sqrt,math.floor
local M={}
local view=World.view
-- Плотный буфер только на время рисования. По таблице на точку потребовался
-- бы гигабайт памяти. flow хранит расстояние до водной кромки со знаком.
local cell=ffi.typeof('struct {float z,flow; unsigned char tag,forest,wet,coal,snow,stone,hill,patch;}')
local function clamp(x) return min(1,max(0,x)) end
local function byte(x) return floor(255*clamp(x)+.5) end
local function smooth(t) return t*t*(3-2*t) end
-- Непериодический в пределах поля шум от одного зерна. Плавный на
-- больших расстояниях, дробный на уступах и у самой линии воды.
local function lattice(seed)
 local roll=random(seed,72)
 local a=ffi.new('float[?]',512*512)
 for i=0,512*512-1 do a[i]=roll(16384)/8192-1 end
 return function(x,y)
  local i,j=floor(x),floor(y)
  local u,v=smooth(x-i),smooth(y-j)
  local k=(i%510)+(j%510)*512
  return (a[k]*(1-u)+a[k+1]*u)*(1-v)+(a[k+512]*(1-u)+a[k+513]*u)*v
 end
end
-- На повороте касательная общая. Каждый отрезок идёт между центром
-- и серединой грани, в точках стыка координаты совпадают без округления.
local function river(path,outflow,grid,branch)
 local p={}
 local function add(x,y) p[#p+1]={x=x,y=y} end
 for i,n in ipairs(path) do
  if i>1 then
   local v=path[i-1] add((v.x+n.x)/2,(v.y+n.y)/2)
  end
  add(n.x,n.y)
 end
 -- Окончание русла спрятано под прибрежным мелководьем.
 add(outflow.x,outflow.y)
 for j=1,#p-1 do
  local a,u,v,c=p[max(j-1,1)],p[j],p[j+1],p[min(j+2,#p)]
  for s=0,15 do
   local t=s/16
   local function value(k)
    return u[k]+(v[k]-u[k])*smooth(t)+.5*t*(1-t)*((v[k]-a[k])*(1-t)-(c[k]-u[k])*t)
   end
   local x,y=value('x'),value('y')
   -- Меандр не сдвигает концы. На прямых участках русло свободно
   -- гуляет внутри полосы, на изгибах сохраняет непрерывность.
   local along=j+t
   local envelope=math.min(1,(along-1)/4,(#p-along)/4)
   x=x+envelope*(10*sin(along*.83)+8*sin(along*.49))
   y=y+envelope*(7*sin(along*.74)+5*sin(along*.34))
   local width=13+17*min(1,j/24)+2.2*sin(.05*x+y*.09)+2*sin(x*.11-y*.04)
   if branch then width=math.min(24,width+5) end
   for yy=floor(y)-57,floor(y)+57 do
    local dy=(yy-y)*1.82
    for xx=floor(x)-103,floor(x)+103 do
     local k=yy*W+xx
     local dist=sqrt((xx-x)^2+dy*dy)-width
     if dist<grid[k].flow then grid[k].flow=dist end
    end
   end
  end
 end
end
-- Внутренние точки удалены от внешней границы на 1/2 гекса. По этим
-- долям сглаживаем переход между типами, не сдвигая границы макета.
local function wedge(dx,dy)
 local u,v=abs(dx)/40,abs(dy)/24
 local r=max(u,v+u*.5)
 if r>1 then return end
 if v<=u*.5 then return dx>0 and 1 or 4,r,(dx>0 and dy or -dy)/12 end
 if dy>0 then return dx>0 and 2 or 3,r,r-abs(dx)/20 end
 return dx>0 and 6 or 5,r,r-abs(dx)/20
end
local function blend(a,b,c,t,u) return a+(b-a)*t+(c-a)*u end
-- Каждый холм — пологий эллиптический купол шириной 2–3 гекса.
-- Сдвиг и наклон осей прячут сетку. Склон сходит к нулю с горизонтальной
-- касательной. На пересечении сохраняем более высокий склон и слегка
-- скругляем седловину. До прохода по клиньям поле z свободно.
local function knolls(b,grid)
 local rng=random(b.seed,238)
 for _,n in ipairs(b.cells) do
  local influence=max(n.upland,n.scorch)
  if influence>.16 and not n.flow and n.kind~='snow' and rng(100)<=62 then
   local cx,cy=n.x+rng(61)-31,n.y+rng(35)-18
   local rx,ry=74+rng(53),44+rng(24)
   local skew=(rng(15)-8)*.09
   local rise=(25+rng(29))*(.42+.58*influence)
   for y=cy-ry,cy+ry do
    local v=(y-cy)/ry
    local center=floor(cx+(y-cy)*skew)
    for x=center-rx,center+rx do
     local u=(x-center)/rx
     local t=1-u*u-v*v
     if t>0 then
      local p=grid[y*W+x]
      local z=t*t*rise
      local rounding=max(0,1-abs(z-p.z)/10)
      p.z=max(z,p.z)+min(z,p.z,2.5)*rounding^2
     end
    end
   end
  end
 end
end
local ptr=ffi.typeof('$*',cell)
-- Хранилище ByteData остаётся владельцем памяти до конца рисования.
-- Поток не передаёт сырых указателей, второй LuaJIT получает те же байты.
function M.read(pack,seed)
 return {buffer=pack.buffer,visible=pack.visible,
  data=ffi.cast(ptr,pack.buffer:getFFIPointer()),
  front=ffi.cast('uint16_t*',pack.visible:getFFIPointer()),noise=lattice(seed)}
end
function M.build(b)
 local storage=love.data.newByteData(ffi.sizeof(cell)*W*H)
 local data=ffi.cast(ptr,storage:getFFIPointer())
 ffi.fill(data,storage:getSize(),0)
 -- Далёкий от русла берег. Для воды резервируем и прибрежный запас,
 -- в пределах которого склон сводится к нулю без вертикальной стенки.
 for i=0,W*H-1 do data[i].flow=110 end
 local f=lattice(b.seed)
 river(b.path,b.outflow,data)
 if b.branch then river(b.branch,b.discharge,data,true) end
 knolls(b,data)
 for _,n in ipairs(b.cells) do
  for y=n.y-24,n.y+24 do
   local span=min(40,floor((24-abs(y-n.y))*40/12))
   for x=n.x-span,n.x+span do
    local k=y*W+x
    local p=data[k]
    if p.tag==0 then
     local side,r,l=wedge(x-n.x,y-n.y)
     if side then
      local a=n.adj[side] or n
      if side==3 or side==6 then l=-l end
      local j=(side-1+(l>0 and 1 or 5))%6+1
      local c=n.adj[j] or n
      -- Барицентрические веса середины, точки на ребре и общей вершины.
      local u=abs(l)/3
      local t=.5*(r-abs(l))+u
      local broad=f(x*.0064,y*.011)
      local grain=f(x*.032,y*.051)
      local detail=f(x*.126,y*.193)
      local crag=blend(n.rock,a.rock,c.rock,t,u)
      local hill=blend(n.plain,a.plain,c.plain,t,u)
      local upland=blend(n.upland,a.upland,c.upland,t,u)
      local scorch=blend(n.scorch,a.scorch,c.scorch,t,u)
      local coal=blend(n.ash,a.ash,c.ash,t,u)
      local wet=blend(n.fen,a.fen,c.fen,t,u)
      local pool=blend(n.lake,a.lake,c.lake,t,u)
      -- Общая доля открытого места в клине. Убираем растительность
      -- только со дна прохода и поляны, на стенках остаются ели.
      local opening=smooth(clamp(blend(n.opening,a.opening,c.opening,t,u)*1.56))
      local woods=blend(n.forest,a.forest,c.forest,t,u)
      local shore=(.54-pool)*172+grain*11+detail*3
      local flow=min(shore,p.flow+grain*4+sin(x*.12-y*.17)*1.3+detail*2.4)
      -- Ноль высоты берега задаёт уровень моря. Крупные очертания
      -- приходят из географии, три масштаба шума размывают прямые
      -- участки на стыках клиньев. В центре клеток знак сохраняется.
      local coast=blend(n.coast,a.coast,c.coast,t,u)
      local sea=coast*76+(broad*14+grain*7+detail*3)*(.43+.57*r)
      local shoreBand=sea<32 and (sea<0 or sea<flow-3)
      flow=min(flow,sea)
      local typeEdge=n.sides[side].kind
      local seam=.078*smooth(r)*(1-abs(l))
      woods=woods+seam*(typeEdge=='forest' and 1 or -1)
      wet=wet+seam*(typeEdge=='marsh' and .6 or 0)
      local dry=smooth(clamp(flow/75))
      local swamp=clamp((wet+broad*.09+grain*.06-.20)*3.65)*clamp(sea/34)
      local lava=clamp((coal+broad*.078+grain*.051-.165)*4.3)*clamp(sea/36)
      local meadow=clamp((hill+.37*broad-.26)*1.45)*(1-swamp)
      local spur=f(x*.012+y*.009,y*.016)
      local face=1-abs(spur+.24*grain+.065*detail)
      -- На последних двух гексах перед морем хребет распадается на
      -- отроги. К линии прибоя спускается уже травянистая часть холма.
      local inland=smooth(clamp(sea/148))
      crag=crag*(.41+.59*inland)
      local apron=max(upland,.86*scorch)*(1-swamp)
      local mound=p.z*(1-swamp)*clamp(1.45-crag)*(1-.89*opening)
      local hills=apron*(11+6*broad+1.5*grain)*(1-.46*opening)+mound
      local foothill=max(meadow*(1-apron),clamp(.52*apron+mound/52))
      -- Плавный травяной склон, каменистый перевал, затем узкий пик.
      -- Только верхний ярус получает острые грани. Пепел покрывает
      -- холмы, его высота не обрывается на границе красного цвета.
      local peak=smooth(clamp((crag+.11*broad-.57)/.68))
      local slope=peak*(54+78*face+14*broad+6*grain+detail)
      local lowland=meadow*(17+21*max(0,broad)+6*spur)*(1-apron)
      local z=3+dry*(5+3*broad+1.1*grain+lowland+hills+slope
       +coal*(6+15*face+6*broad+3*grain)+swamp*2*grain)
      if flow<0 then z=2 end
      -- Сохраняем снег и изломы гребня даже на дальнем плане. Там
      -- пропорционально уменьшаем весь перепад, чтобы вершины разной
      -- высоты не слипались у рамки. 260 — высота с запасом на скалы.
      local altitude=z
      local room=y-view.y-14
      local far=min(1,(room-12)/260)
      -- С боков и спереди склон сходит к кромке за полтора гекса:
      -- над тонким торцом не должно оставаться отвесного среза горы.
      local border=min((min(x-view.x,view.x+view.w-x)-60)/120,
                       (view.y+view.h-y-46)/66)
      local grade=min(far,.09+.91*smooth(clamp(border)))
      if z>12 then z=12+(z-12)*grade end
      p.z=z p.flow=flow p.tag=shoreBand and 2 or 1
      -- Ближе к гари трава сначала высыхает, потом темнеет. Только
      -- плотный слой золы может светиться в трещинах (см. paint.lua).
      local burnt=scorch*clamp(.45+.18*broad+.15*grain+.12*detail)*dry
      p.wet=byte(swamp) p.hill=byte(foothill) p.coal=byte(max(lava,burnt))
      local scree=crag+.16*broad+.09*grain+.048*detail-.12*clamp(mound/43)
      p.stone=byte(smooth(clamp((scree-.40)/.44))*dry)
      local snow=crag-b.snowline+.002*(altitude-95)+.085*grain+.085*detail+.06*broad
      p.snow=byte(clamp(.44+4.5*snow)*dry)
      -- Ниже осыпей хвоя спускается вдоль лощин между холмами,
      -- оставляя освещённые гребни травянистыми.
      local pines=apron*clamp(.52-.47*spur-.008*mound+.16*grain)
      p.forest=byte(clamp((max(woods,pines)+.22*broad+.11*grain+.05*detail-.21)*1.76)
         *(1-p.stone/255)*(1-.9*lava)*(1-.95*swamp)*clamp(sea/40)*(1-opening))
      p.patch=byte(.51+.28*broad+.17*grain+.08*detail)
     end
    end
   end
  end
 end
 return {data=data,buffer=storage,noise=f}
end
return M
