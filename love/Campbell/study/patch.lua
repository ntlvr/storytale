-- Этюд на 37 гексах. Размеры здесь в пикселях крупного плана.
-- На общем плане единица равна 0,5375 px, ширина гекса 43 px вместо 129.
-- Не генератор мира. Композиция задана явно, чтобы сравнивать свет и форму
-- на одной сцене. В отрисовку передаём клетки, а не готовый рисунок.
local P={step=80,rise=36}
local directions={{1,0},{0,1},{-1,1},{-1,0},{0,-1},{1,-1}}
local function key(q,r) return q+32*r end
local function project(q,r) return 320+80*q+40*r,194+36*r end
local function noise(x,y)
 local a=math.sin(x*127.1+y*311.7)*43758.5453
 return a-math.floor(a)
end
P.noise=noise
-- Ключ клетки — координаты, а не положение в массиве. Дорога и река
-- описаны направленными лучами. Концы соседних лучей совпадают в середине
-- ребра. Для плавности кривая проходит через общий узел границы.
local function ribbon(b,kind,path,width)
 local points={}
 local function add(x,y) points[#points+1]={x=x,y=y} end
 local prev
 for j,p in ipairs(path) do
  local x,y=project(p[1],p[2])
  local n=b.at[key(p[1],p[2])]
  if j>1 then
   local old=path[j-1]
   local dx,dy=p[1]-old[1],p[2]-old[2]
   local dir
   for i,d in ipairs(directions) do if d[1]==dx and d[2]==dy then dir=i end end
   assert(dir,'Пропущено ребро')
   if prev then prev[kind][dir]=true end
   if n then n[kind][(dir+2)%6+1]=true end
   local u,v=project(old[1],old[2])
   add((u+x)*.5,(v+y)*.5)
  end
  if n then add(x,y) end
  prev=n
 end
 local samples={}
 for j=1,#points-1 do
  local a,u,v,d=points[math.max(1,j-1)],points[j],points[j+1],points[math.min(#points,j+2)]
  for i=0,39 do
   local t=i/40
   -- Кубическая интерполяция с общей касательной в каждом стыке.
   local function eval(k)
    return u[k]+(v[k]-u[k])*t*t*(3-2*t)+
     .5*t*(1-t)*((v[k]-a[k])*(1-t)-(d[k]-u[k])*t)
   end
   local x,y=eval('x'),eval('y')
   local w=width*(1+.083*math.sin(x*.047+y*.15)+.042*math.sin(y*.31-x*.13))
   samples[#samples+1]={x=x,y=y,w=w}
  end
 end
 b[kind][#b[kind]+1]=samples
end
function P.new()
 local b={cells={},at={},river={},road={}}
 for r=-3,3 do for q=-3,3 do if math.abs(q+r)<=3 then
  local x,y=project(q,r)
  local forest=x<228 and r<0 or x>=480 and r<2 or r>=2 and (x<=200 or x>=360) or r==3 and x<230
  local n={x=x,y=y,q=q,r=r,tree=forest,biome=forest and 'forest' or 'field',
    sides={},road={},river={}}
  b.cells[#b.cells+1]=n b.at[key(q,r)]=n
 end end end
 b.inn={q=2,r=-1,footprint={{0,0},{0,-1},{1,-1}},entry={0,0},arrival={-1,1}}
 local inn=b.inn
 for _,p in ipairs(inn.footprint) do
  local n=b.at[key(inn.q+p[1],inn.r+p[2])]
  n.cleared=true n.biome='field' n.tree=false
 end
 inn.x,inn.y=project(inn.q,inn.r)
 for _,n in ipairs(b.cells) do
  for i,d in ipairs(directions) do
   local v=b.at[key(n.q+d[1],n.r+d[2])]
   local side=n.biome
   if v then
    local other=(i+2)%6+1
    -- Для перехода лес/луг выбор детерминированно зависит от САМОЙ грани.
    if v.biome~=n.biome then
     side=noise(v.x+n.x,v.y+n.y)<.49 and 'forest' or 'field'
    end
    n.sides[i]=side
    if v.sides[other] then assert(v.sides[other]==side) end
   else n.sides[i]=side end
  end
 end
 ribbon(b,'river',{{2,-4},{2,-3},{1,-2},{0,-1},{0,0},{-1,1},{-2,2},{-2,3},{-2,4}},24)
 ribbon(b,'road',{{-4,1},{-3,1},{-2,1},{-1,0},{0,0},{1,0},{2,-1}},13)
 ribbon(b,'road',{{1,0},{1,1},{2,1},{3,1}},8)
 b.bridge=b.at[0]
 assert(next(b.bridge.river) and next(b.bridge.road))
 local entry=b.at[key(inn.q+inn.entry[1],inn.r+inn.entry[2])]
 assert(entry.cleared and next(entry.road))
 return b
end
return P
