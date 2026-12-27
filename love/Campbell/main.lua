-- Единственный адаптер LÖVE. При включении как экрана в StoryTale
-- достаточно вызвать API screen из его существующего цикла и view/pos.
local Screen
local g=love.graphics
local screen,qa,study
local function view()
 local w,h=g.getDimensions()
 local z=math.min(w/1672,h/941)
 return z,(w-1672*z)/2,(h-941*z)/2
end
local function mouse(kind,x,y,k)
 local z,a,b=view()
 Screen.input(screen,kind,(x-a)/z,(y-b)/z,k)
end
-- На скрытом стенде ошибка должна попасть в журнал проверки.
local review={atlas=true,towns=true,nature=true,terrain=true,quick=true,play=true,film=true,study=true}
if review[arg[#arg]] then
 function love.errorhandler(msg)
  print(debug.traceback(msg)) io.stdout:flush()
  return function() return 1 end
 end
end
function love.load(args)
 local mode=args[1]
 if mode=='towns' or mode=='landscape' or mode=='nature' or mode=='terrain' or mode=='quick' or mode=='atlas' then
  study=true
  Screen=require 'landscape.scene'
  screen=Screen.open()
  if mode=='nature' or mode=='towns' then qa=require('tests.nature')(screen,Screen,mode)
  elseif mode=='atlas' then qa=require('tests.atlas')(screen,Screen)
  elseif mode~='landscape' then qa=require('tests.landscape')(screen,Screen,mode=='quick') end
  return
 end
 if mode=='grove' or mode=='study' then
  study=true
  Screen=require 'study.scene'
  screen=Screen.open()
  if mode=='study' then qa=require('tests.study')(screen,Screen) end
  return
 end
 Screen=require 'screen'
 screen=Screen.open{genre='fantasy',seed=1,heroes={'knight'},setup=not review[mode],
   skills={creative=50,plot=55,cast=55,talk=50,style=50}}
 if mode=='play' or mode=='film' then qa=require('tests.play')(screen,Screen,mode=='film') end
end
function love.draw()
 if not screen then return end
 if study then
  Screen.draw(screen)
  if qa then qa.draw() end
  return
 end
 local z,a,b=view()
 g.clear(.02,.02,.04)
 g.push() g.translate(a,b) g.scale(z) Screen.draw(screen) g.pop()
 if qa then qa.draw() end
end
function love.update(dt)
 if not screen then return end
 if screen.closed then love.event.quit() return end
 if qa then qa.update() else Screen.update(screen,math.min(dt,.1)) end
end
function love.mousepressed(x,y,b) if screen and not qa then mouse('down',x,y,b) end end
function love.mousereleased(x,y,b) if screen and not qa then mouse('up',x,y,b) end end
function love.mousemoved(x,y) if screen and not qa then mouse('move',x,y) end end
function love.wheelmoved(_,dy) if screen and not qa then local x,y=love.mouse.getPosition() mouse('wheel',x,y,dy) end end
function love.keypressed(k) if screen and not qa then Screen.input(screen,'key',0,0,k) end end
function love.keyreleased(k) if screen and not qa then Screen.input(screen,'keyUp',0,0,k) end end
function love.focus(on) if screen and not on then Screen.input(screen,'blur') end end
function love.quit()
 if qa and qa.close then qa.close() end
 if screen then Screen.close(screen) end
end
