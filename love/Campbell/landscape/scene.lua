-- Просмотр обжитой карты. Смена зерна обновляет землю, дороги и строения.
local District=require 'landscape.district'
local G,R,V=require 'landscape.world',require 'landscape.relief',require 'landscape.cover'
local B,N,A=require 'study.brush',require 'night',require 'paint'
local Sights,Life=require 'landscape.sights',require 'landscape.life'
local T=require 'landscape.tracks'
local g=love.graphics
local S={}
local view=G.view
local w,h=view.w,view.h
-- Кнопка живёт в координатах интерфейса, независимо от положения камеры.
local toggle={x=1546,y=21,w=168,h=48}
local function overPaper(u,v)
 local x,y=u*1920-toggle.x,v*1080-toggle.y
 return x>=0 and x<toggle.w and y>=0 and y<toggle.h
end
local function paperButton(s)
 local b=toggle
 local hover=s.mx and overPaper(s.mx,s.my)
 g.push() g.translate(b.x,b.y)
 A.plate(0,0,b.w,b.h,hover,s.paper)
 local gold=s.paper and 0xffcf79 or 0xe6c698
 -- Лист с загнутым уголком и две строки тушью.
 A.poly(gold,16,11,31,11,38,18,38,36,16,36)
 A.poly(0x885536,30,11,30,19,38,19)
 A.rect(0x68413a,20,22,14,2) A.rect(0x68413a,20,27,10,2)
 A.txt('PAPER',80,24,21,0xffe6ba,.5,'book')
 A.rect(0x090d1e,121,14,34,20,8)
 A.rect(s.paper and 0xc8843f or 0x444257,123,16,30,16,7)
 A.oval(s.paper and 0xffefbd or 0xa5a2ab,s.paper and 145 or 131,24,6,6)
 g.pop()
end
local function clamp(x,a,b) return math.min(b,math.max(a,x)) end
local function limit(x,y,z)
 local dx,dy=w*.5/z,h*.5/z
 return clamp(x,view.x+dx,view.x+w-dx),clamp(y,view.y+dy,view.y+h-dy)
end
local function overview(s)
 s.tx,s.ty,s.tz=G.width*.5,G.height*.5,1
 s.anchor=nil
end
local function request(s,seed)
 s.start=love.timer.getTime()
 s.building=seed
 s.thread=love.thread.newThread('landscape/worker.lua')
 s.thread:start(seed,s.queue)
end
local function upload(data)
 local img=g.newImage(data)
 img:setFilter('nearest','nearest')
 return img
end
local function rebuild(s,pack)
 local seed=pack.seed
 local b=G.make(seed)
 local z=R.read(pack,seed)
 local floor,mask=upload(pack.pixels),upload(pack.mask)
 local list=V.place(b,z)
 Sights.prepare(b,z,list)
 District.prepare(b,z,list)
 -- Плотный буфер высот нужен только при загрузке. Сохраняем отдельно
 -- изгиб каждого возможного ответвления, включая склоны и стык с трактом.
 for _,n in ipairs(b.cells) do
  if n.parent then n.branchPath=T.path(n,n.parent,z,seed) end
  local pts=n.branchPath or n.road and T.path(n,n.road[1],z,seed)
  local p=pts and pts[1]
  n.px=p and p.x or n.x
  n.py=p and p.y or n.y-z.data[n.y*G.width+n.x].z
 end
 s.decor=Life.make(b,z,list)
 s.canopy=list
 -- Деревья остаются на прозрачном слое. Пиксели в местах прозрачности
 -- показывают фон. При приближении выключаем сглаживание.
 local land=B.canvas(function()
  g.push() g.translate(view.x,view.y) g.scale(w/1192,h/700) N.desk(true) g.pop()
  g.setColor(1,1,1) g.draw(floor)
  V.floor(b,z,list)
  District.ground(b,z,list)
  Sights.draw(b,z)
 end,G.width,G.height)
 floor:release()
 local trees=B.canvas(function() V.canopy(s.atlas,list) end,G.width,G.height)
 local ink=g.newCanvas(G.width,G.height,{format='r8'})
 ink:setFilter('nearest','nearest')
 g.push('all') g.origin() g.setCanvas(ink) g.clear(0,0,0,1)
 T.mask(b)
 g.pop()
 s.shader:send('roadInk',ink)
 if s.ink then s.ink:release() end
 s.ink=ink
 local houses=B.canvas(function() District.draw(b,z) end,G.width,G.height)
 s.shader:send('houses',houses)
 s.shader:send('trees',trees) s.shader:send('mask',mask)
 if s.land then s.land:release() s.mask:release() s.trees:release() s.houses:release() end
 s.houses=houses
 s.land,s.mask,s.trees=land,mask,trees
 s.world=b s.seed=seed s.time=0
 overview(s)
 s.x,s.y,s.z=s.tx,s.ty,s.tz
 s.keys={} s.drag=nil s.edge=nil
 print('map',seed,#b.cells,#list,string.format('build %.2fs',love.timer.getTime()-s.start))
end
-- Перерисовываем только прозрачный слой деревьев. На месте здания
-- очищается пятно застройки, на тропе лишь узкая полоса под ногами.
-- Источник не меняется, поэтому после отмены дерево выглядит как прежде.
function S.clearings(s,game)
 local holes={}
 for i in pairs(game.places) do
  local n=s.world.cells[i]
  if not n.site then
   holes[#holes+1]={x=n.px,y=n.py,w=i==game.boss and 100 or 38}
  end
 end
 for _,branch in ipairs(game.spurs) do
  local points=branch[1].branchPath
  for i=1,#points,12 do
   holes[#holes+1]={x=points[i].x,y=points[i].y,w=10}
  end
 end
 local list={bare=s.canopy.bare}
 for _,t in ipairs(s.canopy) do
  local hidden=false
  for _,h in ipairs(holes) do
   if math.abs(t.x-h.x)<h.w+8 and t.y>h.y-h.w*.63 and t.y<h.y+48*t.sy+h.w*.28 then
    hidden=true break
   end
  end
  if not hidden then list[#list+1]=t end
 end
 g.push('all') g.origin() g.setScissor() g.setCanvas(s.trees) g.clear(0,0,0,0)
 V.canopy(s.atlas,list)
 g.pop()
end
function S.open(seed)
 local shader=g.newShader(love.filesystem.read('landscape/paper.glsl')..'\n'..love.filesystem.read('landscape/light.glsl'))
 local s={keys={},seed=1,time=0,paper=false,queue=love.thread.newChannel(),atlas=V.atlas(),shader=shader}
 s.shader:send('view',{view.x,view.y,w,h})
 request(s,seed or 1)
 return s
end
function S.update(s,dt)
 -- Не копим очередь при быстром перелистывании. После завершения
 -- текущей работы запрашиваем только последнее выбранное зерно.
 if s.thread then
  local pack=s.queue:pop()
  if pack then
   assert(not pack.error,pack.error)
   s.thread:wait() s.thread=nil s.building=nil
   if not s.pending or pack.seed==s.pending then rebuild(s,pack) s.pending=nil end
  end
 end
 if not s.thread and s.pending then
  if not s.land or s.seed~=s.pending then request(s,s.pending) end
  s.pending=nil
 end
 if not s.land then return end
 s.time=s.time+dt
 local k=s.keys
 local dx=((k.d or k.right) and 1 or 0)-((k.a or k.left) and 1 or 0)
 local dy=((k.s or k.down) and 1 or 0)-((k.w or k.up) and 1 or 0)
 if s.edge and not s.drag then
  if s.mx<.009 then dx=dx-1 elseif s.mx>.991 then dx=dx+1 end
  if s.my<.014 then dy=dy-1 elseif s.my>.986 then dy=dy+1 end
 end
 if dx~=0 or dy~=0 then
  s.anchor=nil
  s.tx,s.ty=limit(s.tx+dx*dt*1530/s.tz,s.ty+dy*dt*1530/s.tz,s.tz)
 end
 local f=1-math.exp(-dt*(s.drag and 25 or 10))
 s.z=s.z+(s.tz-s.z)*f
 if math.abs(s.z-s.tz)<.0004 then s.z=s.tz end
 if s.anchor then
  local a=s.anchor
  s.x,s.y=limit(a[1]-a[3]/s.z,a[2]-a[4]/s.z,s.z)
  if s.z==s.tz then s.anchor=nil end
 else
  s.x,s.y=limit(s.x+(s.tx-s.x)*f,s.y+(s.ty-s.y)*f,s.z)
 end
end
function S.input(s,kind,x,y,key)
 if kind=='blur' then s.keys={} s.drag=nil s.edge=false return end
 if kind=='key' then
  if key=='escape' then s.closed=true
  elseif key=='p' then s.paper=not s.paper
  elseif (key=='home' or key=='space') and s.land then overview(s)
  elseif key:match('^[1-9]$') then s.pending=tonumber(key)
  elseif key=='pageup' then s.pending=math.max(1,(s.pending or s.building or s.seed)-1)
  elseif key=='pagedown' then s.pending=((s.pending or s.building or s.seed)+1)%4294967296
  else s.keys[key]=true end
  return
 end
 if kind=='keyUp' then s.keys[key]=nil return end
 if not s.land then return end
 -- Входные координаты от общего адаптера StoryTale.
 local u,v=x/1672,y/941
 if kind=='down' and key==1 and overPaper(u,v) then
  s.paper=not s.paper
  return
 end
 if kind=='wheel' then
  local a,b=(u-.5)*w,(v-.5)*h
  local x0,y0=s.x+a/s.z,s.y+b/s.z
  s.tz=clamp(s.tz*1.22^key,1,8)
  s.anchor={x0,y0,a,b}
  s.tx,s.ty=limit(x0-a/s.tz,y0-b/s.tz,s.tz)
 elseif kind=='down' then s.drag={u,v} s.anchor=nil
 elseif kind=='up' then s.drag=nil
 elseif kind=='move' then
  s.mx,s.my=u,v s.edge=u>=0 and u<=1 and v>=0 and v<=1
  if s.drag then
   s.tx,s.ty=limit(s.tx+(s.drag[1]-u)*w/s.tz,s.ty+(s.drag[2]-v)*h/s.tz,s.tz)
   s.drag={u,v}
  end
 end
end
-- Координаты мира, чтобы и в просмотрщике, и у игрового экрана
-- использовался один кэш рельефа, шейдер и набор живых деталей.
function S.surface(s)
 g.setColor(1,1,1)
 s.shader:send('time',s.time)
 s.shader:send('paper',s.paper)
 g.setShader(s.shader) g.draw(s.land) g.setShader()
 Sights.animate(s.world,s.time,s.paper)
 District.animate(s.world,s.time,s.paper)
 Life.draw(s.decor,s.time,s.paper,s.z)
end
function S.draw(s)
 g.push('all') g.origin() g.clear(.04,.04,.085)
 local W,H=g.getDimensions()
 local k=math.min(W/w,H/h)
 g.setScissor((W-k*w)*.5,(H-k*h)*.5,k*w,k*h)
 if s.land then
 g.translate(W*.5,H*.5) g.scale(k*s.z) g.translate(-s.x,-s.y)
 S.surface(s)
 end
 g.origin() g.translate((W-k*w)*.5,(H-k*h)*.5) g.scale(k*w/1920)
 if s.land then
  paperButton(s)
  A.plate(1728,21,164,48)
  A.txt('Зерно '..s.seed,1810,45,23,0xffdfaa,.5,'book')
 end
 if s.building then
  local x,y=s.land and 1732 or 960,s.land and 1010 or 540
  A.plate(x-170,y-34,340,68)
  A.txt('Рисую карту '..(s.pending or s.building)..string.rep('.',1+math.floor(love.timer.getTime()*3)%3),x,y,25,0xffdfaa,.5,'book')
 end
 g.pop()
end
function S.close(s)
 if s.thread then s.thread:wait() end
 if s.land then s.land:release() s.trees:release() s.mask:release() s.houses:release() end
 if s.ink then s.ink:release() end
 s.shader:release() s.atlas.canvas:release()
end
return S
