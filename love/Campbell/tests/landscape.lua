-- Первые шесть карт подряд. Крупный план фиксируем на первой карте,
-- на трети пути реки. Переключение зёрен через обычный ввод экрана.
local view=require('landscape.world').view
return function(s,S,quick)
 local frame,begin=0,0
 local close={'capital','village','inn','mine','fish','farm','bridge'}
 local function detail(kind)
  local v
  if kind=='bridge' then v=s.world.bridges[1] else
   for _,t in ipairs(s.world.places) do if t.kind==kind then v=t break end end
  end
  if v then
   local zoom=kind=='capital' and 3.4 or 4.25
   local function centre(p,origin,length)
    return math.max(origin+length*.5/zoom,math.min(origin+length-length*.5/zoom,p))
   end
   s.x=centre(v.x,view.x,view.w)
   s.y=centre(v.y-(kind=='capital' and 44 or 18),view.y,view.h)
   s.anchor=nil s.tx,s.ty,s.tz,s.z=s.x,s.y,zoom,zoom
  end
 end
 local function shot(name)
  love.graphics.captureScreenshot(function(image)
   assert(image:getWidth()==1920 and image:getHeight()==1080)
   local file=assert(io.open(name..'.png','wb'))
   file:write(image:encode('png'):getString()) file:close()
  end)
 end
 local function update()
  if s.thread then
   -- Во время следующей загрузки старая карта по-прежнему интерактивна.
   if s.building==2 and not s.checked then
    S.input(s,'wheel',830,470,3) S.update(s,.1)
    assert(s.z>1,'zoom')
    S.input(s,'key',0,0,'d') S.update(s,.1) S.input(s,'keyUp',0,0,'d')
    assert(s.x>1680,'pan')
    S.input(s,'down',800,400,1) S.input(s,'move',1050,400) S.input(s,'up',1050,400,1)
    assert(s.tx<1680,'drag')
    S.input(s,'key',0,0,'home') s.checked=true
   end
   S.update(s,.02) love.timer.sleep(.01) return
  end
  frame=frame+1
  if frame==4 then
   local world=s.world
   S.input(s,'down',1630/1920*1672,45/1080*941,1)
   assert(s.paper and not s.drag and s.world==world and not s.thread)
   S.input(s,'up',1630/1920*1672,45/1080*941,1)
  end
  if frame==5 then
   S.input(s,'key',0,0,'p')
   assert(not s.paper)
  end
  if frame==5 and s.seed==1 then
   local u=s.world.path[math.floor(#s.world.path/3)]
   S.input(s,'wheel',(u.x-view.x)/view.w*1672,(u.y-view.y)/view.h*941,math.log(3.75)/math.log(1.22))
  end
  if frame==16 and s.seed==1 then S.input(s,'key',0,0,'p') end
  if frame==17 and s.seed==1 then
   S.input(s,'key',0,0,'p')
   S.input(s,'key',0,0,'home')
  end
  -- Реальное время полных кадров после прогрева. Отдельно от записи
  -- PNG, начальной сборки и пересоздания ландшафта.
  if s.seed==1 and frame==29 then begin=love.timer.getTime() end
  if s.seed==1 and frame==209 then
   print('fps overview',180/(love.timer.getTime()-begin))
  end
  if s.seed==1 and frame==210 then S.input(s,'key',0,0,'p') end
  if s.seed==1 and frame==215 then begin=love.timer.getTime() end
  if s.seed==1 and frame==395 then
   print('fps paper',180/(love.timer.getTime()-begin))
   S.input(s,'key',0,0,'p')
  end
  if s.seed==1 and close[frame-395] then detail(close[frame-395]) end
  if (frame==396+#close and s.seed==1) or (s.seed>1 and frame==5) then
   if quick or s.seed==6 then love.event.quit() return end
   S.input(s,'key',0,0,'home') S.update(s,1)
   S.input(s,'key',0,0,tostring(s.seed+1)) frame=0
  end
  S.update(s,.1)
 end
 return {update=update,draw=function()
  if s.seed==1 and close[frame-395] then shot('place-'..close[frame-395]) end
  if frame==3 then
   assert(s.z==1 and not s.thread and #s.world.cells==900)
   shot('land-'..s.seed)
  end
  if frame==4 then shot('paper-'..s.seed) end
  if frame==15 and s.seed==1 then shot('land-close') end
  if frame==16 and s.seed==1 then shot('paper-close') end
 end}
end
