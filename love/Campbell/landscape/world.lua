-- География без графики. Вход — целое зерно, выход — 900 гексов,
-- общие стороны и русло. Масштаб земли остался как в этюде. Меняется
-- только то, какая часть всего стола помещается в камеру.
local random=require('rng').random
local regions=require 'landscape.regions'
local water=require 'landscape.water'
local crossing=require 'landscape.crossings'
local marks=require 'landscape.landmarks'
local network=require 'landscape.network'
local slots=require 'landscape.slots'
local M={width=3360,height=1890,dx=80,dy=36}
-- Кадр обзора оставляет место для верхушек, торца и тонкой полосы стола.
-- За кадром есть запас холста для изгибов реки у внешних сторон.
M.view={w=2400,h=1350}
M.view.x=(M.width-M.view.w)/2
M.view.y=(M.height-M.view.h)/2
local pi,sin,cos,abs,exp,floor=math.pi,math.sin,math.cos,math.abs,math.exp,math.floor
local dirs={{1,0},{0,1},{-1,1},{-1,0},{0,-1},{1,-1}}
local function key(q,r) return q+64*r end
local function dist(a,b)
 local u,v=a.q-b.q,a.r-b.r
 return math.max(abs(u),abs(v),abs(u+v))
end
local function grid(seed)
 local b={seed=seed,cells={},byKey={},rim={}}
 -- 28 × 33, у каждого угла снято 3 + 2 + 1 клетки. Остаётся 900.
 -- Столбцы считаем по горизонтали, соседей по-прежнему ищем в осях q,r.
 -- Четверть шага уравнивает поля слева и справа у смещённых рядов.
 for r=-16,16 do
  local trim=math.max(0,abs(r)-13)
  for col=trim,27-trim do
   local q=col-14-floor(r/2)
   local u=q+.5*r+.25
   local id=#b.cells+1
   local n={id=id,q=q,r=r,x=M.width/2+M.dx*u,y=M.height/2+29+M.dy*r,
     u=u,v=r*.8660254,adj={},sides={},river={}}
   b.cells[id]=n b.byKey[key(q,r)]=n
  end
 end
 for _,n in ipairs(b.cells) do
  for d,o in ipairs(dirs) do
   local v=b.byKey[key(n.q+o[1],n.r+o[2])]
   n.adj[d]=v
   if not v then n.exit=d end
  end
  if n.exit then b.rim[#b.rim+1]=n end
 end
 return b
end
-- Зёрна задают не только угол. У каждого массива независимы смещение,
-- ширина, число предгорий и излом центрального гребня.
local function blob(x,y,w,h,angle)
 local a,b=cos(angle),sin(angle)
 return function(n)
  local dx,dy=n.u-x,n.v-y
  local p,q=(dx*a+dy*b)/w,(dx*b-dy*a)/h
  return exp(-p*p-q*q)
 end
end
local function geography(b,roll)
 local theta=roll(6283)*.001
 if b.layout=='cape' then theta=b.axis+pi+(roll(200)-100)*.01 end
 local function focus(angle,r)
  return r*cos(angle),r*sin(angle)
 end
 local mx,my=focus(theta,6+roll(4))
 local angle=theta+pi*.5+(roll(17)-9)*.065
 local ridge=blob(mx,my,6+roll(5),2+roll(2),angle)
 local spurs,plains={},{}
 for i=-3,3 do
  local dx=2.4*i
  local x=mx+dx*cos(angle)+roll(3)-2
  local y=my+dx*sin(angle)+roll(4)-2
  spurs[#spurs+1]=blob(x,y,2+roll(3),1+roll(2),angle+(roll(15)-8)*.1)
 end
 for i=1,4 do
  local x,y=focus(theta+i*1.57,roll(14))
  plains[i]=blob(x,y,5+roll(4),3+roll(3),roll(314)*.01)
 end
 -- У долины два независимых хребта. Параллельные оси с небольшим
 -- разворотом оставляют между ними полосу низин и выход к побережью.
 local other
 if b.layout=='valley' then
  local x,y=focus(theta+pi+(roll(40)-20)*.01,6+roll(2))
  other=blob(x,y,6+roll(3),2+.25*roll(3),angle+(roll(80)-40)*.01)
 end
 local highest=-1
 for _,n in ipairs(b.cells) do
  n.noise=roll(1000)/1000
  local rock=ridge(n)*.67
  for _,f in ipairs(spurs) do rock=rock+f(n)*.23 end
  if other then rock=math.max(rock,other(n)*1.18) end
  if n.cape then rock=rock*.1 end
  n.rock=math.min(1.3,rock*(.83+.36*n.noise))
  n.plain=0
  for _,f in ipairs(plains) do n.plain=math.max(n.plain,f(n)) end
  n.ash=0
  if n.ocean then n.rock=0 n.plain=0 end
  if n.inland>=2 and n.rock>highest then highest,b.peak=n.rock,n end
 end
 -- Из всех далёких участков побережья берём один с невысоким берегом.
 local ends={}
 for _,n in ipairs(b.shore) do
  if dist(n,b.peak)>=19 and n.rock<.15 and not n.cape then ends[#ends+1]=n end
 end
 if #ends==0 then return false end
 b.mouth=ends[roll(#ends)]
 return true
end
-- Идём к устью через смещённые точки долины. Высокие скалы дороги,
-- а подъём обратно к истоку дороже спуска. Сторона выхода любая.
local function stream(b,roll)
 local a,z=b.peak,b.mouth
 local dx,dy=z.u-a.u,z.v-a.v
 local length=math.sqrt(dx*dx+dy*dy)
 local amp=(roll(2)==1 and -1 or 1)*(2+roll(4))
 local freq=roll(2)+1
 local start
 for _,n in ipairs(b.cells) do
  local x,y=n.u-a.u,n.v-a.v
  local t=(x*dx+y*dy)/(length*length)
  local offset=(x*dy-y*dx)/length
  local bend=amp*sin(pi*t*freq)+1.4*sin(pi*t*5)
  n.cost=1+2.8*n.noise+math.min(15,.73*(offset-bend)^2)+3*n.rock+(n.inland==2 and 3 or 0)
  if dist(n,a)<=3 and t>0 and n.rock>.41 and n.inland>=2 and
    (not start or dist(n,z)<dist(start,z)) then start=n end
 end
 start=start or a
 local weight,prev,open={[start]=0},{},{start}
 while #open>0 do
  local k=1
  for i=2,#open do if weight[open[i]]<weight[open[k]] then k=i end end
  local u=table.remove(open,k)
  if u==z then break end
  for i=1,6 do
   local v=u.adj[i]
   if v and not v.cape and (v.inland>=2 or v==z) then
    local score=weight[u]+v.cost+math.max(0,v.rock-u.rock)*21
    if not weight[v] or score<weight[v] then
     if not weight[v] then open[#open+1]=v end
     prev[v],weight[v]=u,score
    end
   end
  end
 end
 local path={}
 while z do table.insert(path,1,z) z=prev[z] end
 if #path<18 or path[1]~=start then return false end
 b.path=path
 for j,n in ipairs(path) do
  n.flow=j
  for i=1,6 do
   if n.adj[i] and (n.adj[i]==path[j+1] or n.adj[i]==path[j-1]) then n.river[i]=true end
  end
 end
 -- Устье — последний гекс суши. У него общая сторона с водой.
 local exit=b.mouth.outlet
 b.mouth.river[exit]=true
 b.outflow=b.mouth.adj[exit]
 b.outflow.river[(exit+2)%6+1]=true
 if b.layout=='delta' and not water.fork(b,roll) then return false end
 return water.pools(b,roll,blob)
end
-- У двух соседей один экземпляр ребра. Цвет клина определяется им,
-- высоты в вершинах усредняются по трём прилегающим клеткам.
local function join(b)
 for _,n in ipairs(b.cells) do
  for i=1,6 do if not n.sides[i] then
   local v=n.adj[i]
   local kind=n.kind
   if v and v.kind~=n.kind then
    kind=(n.noise+v.noise)%1>.5 and n.kind or v.kind
   end
   local e={kind=kind,river=not not n.river[i]}
   n.sides[i]=e
   if v then v.sides[(i+2)%6+1]=e end
  end end
 end
end
-- Назначение рельефа фиксируется до первой попытки. Повтор меняет
-- конкретную форму и русло, сохраняя тип местности для данного зерна.
local layouts={'valley','gulf','lakes','cape','delta'}
local function populate(b,roll)
 if not regions.coast(b,roll) or not geography(b,roll) or not stream(b,roll) then return false end
 if not crossing.pass(b) or not regions.burn(b,roll) then return false end
 regions.woods(b,roll)
 if not crossing.glade(b) then return false end
 crossing.valley(b)
 local sizes={water=0}
 for _,n in ipairs(b.cells) do
  sizes[n.kind]=(sizes[n.kind] or 0)+1
  n.opening=n.opening or (n.neck and 1 or 0)
 end
 if b.path[1].rock<=.4 or (sizes.forest or 0)>200 then return false end
 for _,kind in ipairs{'ocean','forest','field','hill','marsh','ash','mountain','snow'} do
  if (sizes[kind] or 0)<(kind=='forest' and 85 or 4) then return false end
 end
 b.counts=sizes
 if not crossing.connected(b) then return false end
 regions.foothills(b)
 marks.place(b)
 if #b.landmarks<2 then return false end
 join(b)
 return network.place(b) and slots.prepare(b)
end
function M.make(seed)
 local roll=random(seed,347)
 local layout=layouts[random(seed,515)(#layouts)]
 for attempt=1,48 do
  local b=grid(seed)
  b.layout=layout b.attempt=attempt
  if populate(b,roll) then return b end
 end
 error('Не удалось собрать рельеф '..layout..' для зерна '..seed)
end
M.dirs=dirs
return M
