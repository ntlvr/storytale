-- Короткая запись из самого экрана. Время идёт равномерно с шагом
-- 1/24 с. Загрузку очередного зерна и переходные кадры не записываем.
local g=love.graphics
local view=require('landscape.world').view
local function clamp(x,a,b) return math.max(a,math.min(x,b)) end
local function find(b,name)
 for _,m in ipairs(b.landmarks) do if m.kind==name then return m end end
 return b.glade
end
return function(s,S,mode)
 local raw=assert(io.open('nature.rgba','wb'))
 local clips={
  {1,5,function(b,d,t)
   local tree=find(b,'ancient')
   local k=1+1.61*t
   return tree.x+140,tree.y+34,k
  end},
  {1,4,function(b,d,t)
   local m=b.lake or b.glade
   return m.x-120+225*t,m.y-14,2.48
  end},
  {2,4,function(b,d,t)
   local birds=d.flights[1]
   return birds.x+birds.dir*(105*t-12),birds.y+18,2.88
  end},
  {3,4,function(b,d,t)
   local m=find(b,'falls')
   return m.x-46+66*t,m.y-36,3.1-.86*t
  end},
  {3,3,function(b,d,t)
   local m=b.neck or b.glade
   return m.x,m.y,2.22-1.22*t
  end},
  {5,4,function(b,d,t)
   local m=b.fork or b.glade
   return m.x,m.y+70,2.03-1.03*t
  end,true}
 }
 if mode=='towns' then
  -- Координаты берём из той же карты, что видна игроку. Для общего
  -- плана и приближений не создаём специальных тестовых поселений.
  local function place(b,kind)
   for _,v in ipairs(b.places) do if v.kind==kind then return v end end
   return b.capital
  end
  local function pan(kind,a,c,z)
   return function(b,d,t)
    local v=place(b,kind)
    return v.x+a+(c-a)*t,v.y-15,z
   end
  end
  clips={
   {1,5,function(b,d,t)
    local c=b.capital
    return c.x+35,c.y-10,1+2.7*t
   end},
   {1,5,pan('farm',-90,215,4.2)},
   {1,3,pan('fish',-50,45,4.8)},
   {1,3,pan('inn',-50,33,5)},
   {1,3,pan('mine',-68,14,4.9)},
   {3,5,function(b,d,t)
    local c=b.capital
    return c.x,c.y-20,3.7-2.7*t
   end,true}
  }
 end
 local index,frame,record=1,0,false
 local function update()
  record=false
  if s.thread then S.update(s,.025) love.timer.sleep(.01) return end
  local clip=clips[index]
  if not clip then raw:close() love.event.quit() return end
  if s.seed~=clip[1] then
   S.input(s,'key',0,0,tostring(clip[1])) S.update(s,0)
   return
  end
  if frame==0 then
   s.time=.15
   if s.paper~=(clip[4] or false) then S.input(s,'key',0,0,'p') end
  end
  local length=clip[2]*24
  local f=frame/(length-1)
  local x,y,z=clip[3](s.world,s.decor,f*f*(3-2*f))
  local w,h=view.w*.5/z,view.h*.5/z
  s.x=clamp(x,view.x+w,view.x+view.w-w)
  s.y=clamp(y,view.y+h,view.y+view.h-h)
  s.tx,s.ty,s.tz,s.z=s.x,s.y,z,z
  S.update(s,1/24)
  record=true
  frame=frame+1
  if frame==length then index=index+1 frame=0 end
 end
 return {update=update,draw=function()
  if record then
   g.captureScreenshot(function(img) assert(raw:write(img:getString())) end)
  end
 end}
end
