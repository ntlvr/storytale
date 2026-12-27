-- География материка. На входе поле с шестью соседями и поток случайных
-- чисел текущей попытки. Результат остаётся в гексах. Никаких пикселей:
-- coast — расстояние до берега со знаком, inland — шаги до океана.
local M={}
local abs,sin,cos,min,max,exp=math.abs,math.sin,math.cos,math.min,math.max,math.exp

-- Обход нужен дважды. Сначала проверяем, что океан один и нет отрезанных
-- участков суши. Затем от всех морских клеток считаем глубину суши.
local function flood(start)
 local list,seen={start},{[start]=true}
 local i=1
 while list[i] do
  for d=1,6 do
   local v=list[i].adj[d]
   if v and not seen[v] and v.ocean==start.ocean then
    seen[v]=true list[#list+1]=v
   end
  end
  i=i+1
 end
 return #list
end

function M.coast(b,roll)
 -- Сглаженный прямоугольник вписан в поле шириной около 28 гексов.
 -- Две частоты на каждую ось смещают мысы, отдельные бухты врезаются
 -- в берег на 2–4 гекса. У соседних зёрен разные фазы и положение бухт.
 local a,c,e,f=roll(628)*.01,roll(628)*.01,roll(628)*.01,roll(628)*.01
 local bays={}
 for i=1,6 do
  local angle=i*1.047+roll(70)*.01+a
  local dx,dy=cos(angle),sin(angle)
  local radius=13/(dx^4+dy^4)^.25
  local bay={x=dx*radius,y=dy*radius,depth=1.4+.45*roll(6),width=4+roll(9)}
  -- Два более глубоких залива разной ширины. Один вытянутый, второй
  -- округлый. Устья направлены к краю, центр остаётся на материке.
  if i==1 or i==4 then
   bay.c,bay.s=dx,dy
   bay.length=i==1 and 3.65+.64*bay.depth or 2.7+.55*bay.depth
   bay.span=i==1 and 1.35+.09*bay.width or 1.95+.14*bay.width
  end
  bays[i]=bay
 end
 -- Ось мыса проходит по центрам гексов. Пара встречных бухт оставляет
 -- один сухой шаг через перешеек. Поворот меняется на 60 градусов.
 local axis=(roll(6)-1)*math.pi/3
 local ca,sa=cos(axis),sin(axis)
 b.axis=axis
 if b.layout=='gulf' then
  -- Залив открыт в море. Его глубина достигает восьми гексов, между
  -- оконечностями берегов остаётся широкая вода.
  local gulf=bays[1]
  gulf.length=7.1+.18*roll(7)
  gulf.span=3.7+.2*roll(7)
  gulf.x,gulf.y=13*gulf.c,13*gulf.s
 elseif b.layout=='cape' then
  -- По обе стороны будущей косы берег формирует одна пара бухт.
  bays={}
 end
 local queue,land={},nil
 for _,n in ipairs(b.cells) do
  local x,y=n.u,n.v
  local u=x+1.1*sin(y*.42+a)+.48*sin(y*1.17+c)
  local v=y+1.1*sin(x*.36+e)+.56*sin(x*1.21+f)
  local h=13.35-(u^4+v^4)^.25
  for _,bay in ipairs(bays) do
   local dx,dy=x-bay.x,y-bay.y
   if bay.length then
    local along=(dx*bay.c+dy*bay.s)/bay.length
    local across=(dy*bay.c-dx*bay.s+.68*sin(along*4+a))/bay.span
    h=min(h,(math.sqrt(along^2+across^2)-1)*bay.span)
   else
    h=h-bay.depth*exp(-(dx*dx+dy*dy)/bay.width)
   end
  end
  if b.layout=='cape' then
   local p=(x-.25)*ca+y*sa
   local w=y*ca-(x-.25)*sa
   local cut=6.35+.115*w*w+.3*sin(w+a)-p
   local spit=min(.46-abs(w+.09*sin(p)),p-5,11-p)
   local point=2.22-math.sqrt(((p-10.95)*1.14)^2+(w+.35*sin(p))^2)
   h=max(min(h,cut),spit,point)
   if p>6 and p<9.1 and abs(w)<.5 then n.neck=true end
   if abs(p-8)<.01 and abs(w)<.01 then b.neck=n end
   if abs(p-11)<.01 and abs(w)<.01 then b.tip=n end
   if p>6 and abs(w)<3 then n.cape=true end
  end
  -- Даже в глубине залива оставляем ядро суши радиусом шесть гексов.
  h=max(h,6-math.sqrt(x*x+y*y))
  -- У внешнего ряда весь гекс должен остаться в воде, включая углы.
  h=min(h,13-abs(x),13-abs(y))
  if n.exit then h=min(h,-1.1) end
  n.ocean=h<0
  n.coast=n.ocean and min(-.18,h) or max(.18,h)
  if n.ocean then
   n.inland=0 queue[#queue+1]=n
  else land=n end
 end
 if not land or flood(land)+flood(queue[1])~=#b.cells then return false end
 b.shore={}
 local i=1
 while queue[i] do
  local n=queue[i]
  for d=1,6 do
   local v=n.adj[d]
   if v and not v.inland then
    v.inland=n.inland+1
    queue[#queue+1]=v
    if v.inland==1 then
     b.shore[#b.shore+1]=v
     v.outlet=(d+2)%6+1
    end
   end
  end
  i=i+1
 end
 return true
end

-- Один небольшой след пожара. Начинаем строго в точке, где к побережью
-- спускается горный хребет. Расширяем пятно по соседям, не перешагивая
-- через реку, скалы или залив. Четыре шага от моря — предел для пепла.
function M.burn(b,roll)
 local candidates={}
 local function allowed(n)
  return n and not n.pass and not n.cape and n.inland<=4 and not n.flow and (n.kind=='field' or n.kind=='hill')
 end
 for _,n in ipairs(b.shore) do
  if allowed(n) then
   for d=1,6 do
    local k=n.adj[d].kind
    if k=='mountain' or k=='snow' then
     candidates[#candidates+1]=n break
    end
   end
  end
 end
 if #candidates==0 then return false end
 -- Избегаем узких полос, которые целиком скрылись бы за хребтом.
 -- Считаем открытую площадь в радиусе трёх гексов от начала пожара.
 local root,best=nil,-math.huge
 for _,v in ipairs(candidates) do
  local score=roll(60)*.1
  for _,n in ipairs(b.cells) do
   local dx,dy=n.u-v.u,n.v-v.v
   if dx*dx+dy*dy<10 and allowed(n) then score=score+1 end
   if abs(dx)<1.1 and dy>0 and dy<4 and n.rock>.55 then score=score-2 end
  end
  if score>best then root,best=v,score end
 end
 local edge,seen={root},{[root]=true}
 local size=14+roll(12)
 for step=1,size do
  if #edge==0 then return step>12 end
  local best,cost=1,math.huge
  for i,n in ipairs(edge) do
   local d=(n.u-root.u)^2+(n.v-root.v)^2+5*n.noise
   if d<cost then best,cost=i,d end
  end
  -- Длинный шлейф пепла вокруг всего берега уже не локальная беда.
  if cost>31 then return step>12 end
  local n=table.remove(edge,best)
  n.kind='ash' n.ash=.56+.4*n.noise n.rock=n.rock*.48
  for d=1,6 do
   local v=n.adj[d]
   if allowed(v) and not seen[v] then
    edge[#edge+1]=v seen[v]=true
   end
  end
 end
 return true
end

-- У каждой рощи своя ось, наклон и поляна чуть в стороне от центра.
-- Чем ближе вторая роща, тем реже деревья на стыке. Так две соседние
-- рощи не сливаются в один тёмный массив через тонкую перемычку.
function M.woods(b,roll)
 local sites,groves={},{}
 for _,n in ipairs(b.cells) do
  if (n.kind=='field' or n.kind=='hill') and not n.neck and not n.pass then sites[#sites+1]=n end
  n.forest=0
 end
 while #groves<16 and #sites>0 do
  local n=table.remove(sites,roll(#sites))
  local free=not n.flow and n.inland>1
  for _,g in ipairs(groves) do
   if (n.u-g.x)^2+(n.v-g.y)^2<19 then free=false break end
  end
  if free then
   local t=roll(314)*.01
   groves[#groves+1]={x=n.u,y=n.v,c=cos(t),s=sin(t),
    w=2.65+.16*roll(7),h=1.85+.14*roll(6),
    gap=(roll(2)==1 and -1 or 1)*(.3+.1*roll(10)),radius=.65+roll(7)*.1}
  end
 end
 for _,n in ipairs(b.cells) do
  if (n.kind=='hill' or n.kind=='field') and not n.neck and not n.pass then
   local first,second,opening=0,0,0
   for _,g in ipairs(groves) do
    local dx,dy=n.u-g.x,n.v-g.y
    local x,y=dx*g.c+dy*g.s,dy*g.c-dx*g.s
    local weight=exp(-(x/g.w)^2-(y/g.h)^2)
    if weight>first then
     first,second=weight,first
     opening=exp(-((x-g.gap)^2+y*y)/g.radius)
    else second=max(second,weight) end
   end
   n.forest=max(0,first-.78*opening-.57*second+.26*(n.noise-.5))
   if n.forest>.4 then n.kind='forest' end
  end
 end
end
-- Рельеф под растительностью. У леса на склоне остаётся своя крона.
-- От подножия до луга три шага, от выжженной почвы до травы два.
-- Передаём вес через соседей, чтобы холмы не перескакивали через
-- воду или топь. Небольшой разброс разрывает ровные кольца.
local function spread(b,field,source,weights)
 local queue={}
 for _,n in ipairs(b.cells) do
  n[field]=source(n) and 1 or 0
  if n[field]==1 then queue[#queue+1]=n end
 end
 local first=1
 for _,weight in ipairs(weights) do
  local last=#queue
  for i=first,last do
   for d=1,6 do
    local v=queue[i].adj[d]
    if v and v[field]==0 and not v.ocean and not v.flow
      and v.kind~='water' and v.kind~='marsh' then
     v[field]=weight*(.76+.35*v.noise)
     queue[#queue+1]=v
    end
   end
  end
  first=last+1
 end
end

function M.foothills(b)
 -- Снег оставляем на верхней половине прежнего ледника. Относительная
 -- граница подходит и коротким хребтам. На самых низких оставляем
 -- четыре вершины, как требует проверка биомов в генераторе.
 local caps={}
 for _,n in ipairs(b.cells) do
  if n.kind=='snow' then caps[#caps+1]=n.rock end
 end
 table.sort(caps,function(a,c) return a>c end)
 b.snowline=caps[max(4,math.ceil(#caps*.5))]
 spread(b,'upland',function(n) return n.kind=='mountain' or n.kind=='snow' end,{.84,.48,.16})
 spread(b,'scorch',function(n) return n.kind=='ash' end,{.72,.27})
 for _,n in ipairs(b.cells) do
  local k=n.kind
  if k=='snow' and n.rock<b.snowline then n.kind='mountain'
  elseif k=='field' and max(n.upland,n.scorch)>.34 then n.kind='hill' end
  if k~=n.kind then
   b.counts[k]=b.counts[k]-1
   b.counts[n.kind]=b.counts[n.kind]+1
  end
 end
end
return M
