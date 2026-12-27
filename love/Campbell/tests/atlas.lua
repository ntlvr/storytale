-- Шесть реальных последовательных генераций. В обзорном кадре
-- прокладываем оба проверенных пути поверх той же геометрии дорог.
local D=require 'tabletop'
local Scene=require 'landscape.scene'
local g=love.graphics
return function(map,S)
 local v={map=map,time=0}
 D.load(v)
 local frame=0
 return {
  update=function()
   if map.thread then S.update(map,.01) love.timer.sleep(.01) return end
   frame=frame+1
   if frame==3 then
    if map.seed==6 then love.event.quit() return end
    S.input(map,'key',0,0,tostring(map.seed+1)) frame=0
   end
   S.update(map,.04)
  end,
  draw=function()
   if frame~=2 then return end
   v.s={board=map.world,state='build'}
   local b=map.world
   g.push('all') g.origin() g.scale(1920/2400)
   g.translate(-480,-270)
   D.routes(b) D.landmarks(v)
   g.pop()
   local name='paths-'..map.seed..'.png'
   g.captureScreenshot(function(img)
    local f=assert(io.open(name,'wb'))
    f:write(img:encode('png'):getString()) f:close()
   end)
  end,
  close=function() D.close(v) end
 }
end
