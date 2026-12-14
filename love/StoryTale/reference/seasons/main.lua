function love.errorhandler(e) print(e,debug.traceback()) return function() return 1 end end
local g=love.graphics
local room,ui,art,sound=require 'room',require 'hud',require 'art',require 'sound'
local verify=false
local s,t,frame,film,test,editor,paint,paused,hidden={},0,0
hidden=true
local split,target=0,0
local calendar=require 'calendar'
local speeds={3,1.2,.4,.1}
local visit,link,previous
local clockPoll=0
local function sync()
 s.date=calendar.at(s.days)
 s.weather=s.mode==4 and s.date.weather or s.mode
 if s.weather~=previous and not film and not test then sound(s,paused) end
 previous=s.weather
end
local phase,auto=0,true
local msg,untilTime,awake,drag,offset=nil,0,0
local function reset()
 s={days=14,speed=1,mode=4,weather=1,x=648,plant=1320,desk=0,age=0,coat=0,dusk=0,lamp=.94,ambient=.62,fire=.75,sound=1}
end
local function note(m) msg=m untilTime=love.timer.getTime()+1.6 end
local function save()
 local txt=''
 for k,v in pairs(s) do if type(v)=='number' and k~='secret' then txt=txt..k..' '..v..'\n' end end
 note(art.save() and love.filesystem.write('scene.txt',txt) and 'Сцена сохранена' or 'Ошибка записи')
end
local sheet
function love.load(args)
 if args[1]=="standing" or args[1]=="sheet" then sheet=args[1] end
 verify=args[1]=='verify'
 if verify then love.filesystem.setIdentity('ChernilaStudioTest') end
 test=args[1]=='test' film=args[1]=='film'
 reset()
 if args[1]=="linked" then link=love.filesystem.getSourceBaseDirectory().."/season-clock.txt" hidden=false end
 if film then sound(s,false,true) end
 if test or film then love.window.setVSync(0) return end
 art.load()
 for k,v in (love.filesystem.read('scene.txt') or ''):gmatch('(%a+) ([%d.]+)') do
  local n=tonumber(v)
  if n and s[k] and n>=0 and n<=(({x=775,plant=1430,weather=3,days=36400,speed=4,mode=4})[k] or 1) then s[k]=n
  end
 end
 sound(s)
 if verify then
  for d=0,18200 do
   local a=calendar.at(d)
   assert(a.month>=1 and a.month<=12)
   local v=a.weights
   assert(math.abs(v[1]+v[2]+v[3]+v[4]-1)<.00001)
  end
  assert(calendar.at(364).name=="1 января 1931")
  assert(calendar.at(787).name=="29 февраля 1932")
  print('OK calendar')
  s.x=618 s.weather=2
  art.input(132,200,1,true)
  art.input(59,269,1,true)
  art.input(560,440,1,true)
  save()
  local a=assert(love.filesystem.read('props.txt'))
  assert(a:find('2 524 404 7'))
  assert(love.filesystem.read('scene.txt'):find('x 618'))
  art.input(59,269,2,true)
  art.load() art.save()
  assert(love.filesystem.read('props.txt')==a)
  print('OK: save and reload')
 end
end
local function view()
 local w,h=g.getDimensions()
 local z=math.min(w/1672,h/941)
 return z,(w-z*1672)/2,(h-z*941)/2
end
local function pos(x,y)
 local z,a,b=view() return (x-a)/z,(y-b)/z
end
local function hit(x,y)
 if hidden or paint then return end
 local function over(a,b,w,h) return x>=a and x<a+w and y>=b and y<b+h end
 if editor and over(28,113,377,634) then
  if over(310,120,90,65) then return 'close' end
  for i,k in ipairs({'lamp','ambient','fire','dusk'}) do if over(45,250+(i-1)*70,345,37) then return k..'Bar' end end
  for i,k in ipairs({'weather','sound','reset','save'}) do
   if over(52+(i-1)%2*166,i<3 and 532 or 602,154,54) then return k end
  end
  return
 end
 if over(32,30,287,62) then return 'pause' end
 for i,k in ipairs({'desk','weather','dusk','age','coat'}) do if over(632+(i-1)*84,839,72,80) then return k end end
 if over(275+require("interior").bedOffset,526,131,112) then return 'cat' end
 if over(s.x+357,428,81,177) then return 'light' end
 if editor and over(s.plant-90,546,180,260) then return 'plant' end
 if editor and over(s.x,350,552,480) then return 'x' end
end
local function act(k)
 if k=='close' then editor=false
 elseif k=='weather' then s.mode=s.mode%4+1 sync()
 elseif k=='pause' then paused=not paused
 elseif k=='reset' then reset()
 elseif k=='save' then save()
 elseif k=='light' then s.lamp=s.lamp>.01 and 0 or 1
 elseif k=='cat' then awake=t+3
 elseif k and s[k] then s[k]=s[k]>.5 and 0 or 1 end
 if not film and not test then sound(s,paused) end
end
function love.keypressed(k)
 drag=nil
 if k=='o' and love.keyboard.isDown('lshift','rshift') then visit=t
 elseif k=='up' or k=='down' then
  if not link then s.days=math.max(0,s.days+(k=='up' and 91 or -91)) end
 elseif k=='=' or k=='kp+' or k=='-' or k=='kp-' then
  s.speed=math.min(4,math.max(1,s.speed+((k=='-' or k=='kp-') and -1 or 1)))
  note('Скорость '..s.speed)
 elseif k=='right' or k=='left' then phase=(phase+(k=='left' and -.05 or .05))%1
 elseif k=='t' then auto=not auto
 elseif k=='b' then target=1-target
 elseif k=='f11' then love.window.setFullscreen(not love.window.getFullscreen(),'desktop')
 elseif k=='f2' then editor=not editor paint=false hidden=false
 elseif k=='f3' then paint=not paint editor=false hidden=false
 elseif k=='h' then hidden=not hidden editor=false paint=false
 elseif k=='escape' then hidden=false editor=false paint=false
 elseif k=='s' and love.keyboard.isDown('lctrl','rctrl') then save()
 else act(({space='pause',m='sound',l='light',['1']='desk',['2']='weather',['3']='dusk',['4']='age',['5']='coat'})[k]) end
end
local function move(x,y,b)
 if not drag then return end
 local function clamp(v,a,m) return math.min(m,math.max(a,v)) end
 if drag=='paint' and x<470 or drag=='move' and x>470 then art.input(x,y,b)
 elseif drag=='x' then s.x=clamp(math.floor(x-offset),542,s.plant-635)
 elseif drag=='plant' then s.plant=clamp(math.floor(x-offset),s.x+635,1410)
 elseif drag:match('Bar$') then s[drag:sub(1,-4)]=clamp((x-56)/320,0,1) end
end
function love.mousepressed(px,py,b)
 local x,y=pos(px,py)
 if paint then
  if x>380 and x<470 and y>112 and y<182 then paint=false return end
  drag=art.input(x,y,b,true) return
 end
 if b~=1 then return end
 local k=hit(x,y)
 if k and (k=='plant' or k=='x' or k:match('Bar$')) then drag=k offset=x-(s[k] or 0) move(x,y)
 else act(k) end
end
function love.mousemoved(px,py,dx,dy)
 local x,y=pos(px,py)
 local b=love.mouse.isDown(2) and 2 or 1
 if drag=='paint' then
  local ox,oy=pos(px-dx,py-dy)
  local steps=math.max(1,math.ceil(math.max(math.abs(ox-x),math.abs(oy-y))/6))
  for i=1,steps do move(ox+(x-ox)*i/steps,oy+(y-oy)*i/steps,b) end
 else move(x,y,b) end
end
function love.mousereleased()
 drag=nil
 if not test and not film then sound(s,paused) end
end
function love.update(dt)
 if not paused then t=t+dt if auto then phase=(phase+dt/90)%1 end end
 if split<target then split=math.min(1,split+dt*1.45) else split=math.max(0,split-dt*1.45) end
 if film or test then
  t=frame/24
  phase=.29+.058*math.sin(t*.52)
  s.days=14+364*frame/576
 elseif link then
  clockPoll=clockPoll-dt
  local f
  if clockPoll<=0 then f=io.open(link,'r') clockPoll=.07 end
  if f then
   local n=tonumber(f:read('*l')) f:close()
   if n and n>=0 and n<36400 then s.days=n end
  end
 elseif not paused then s.days=s.days+dt*7/speeds[s.speed]
 end
 if visit and t-visit>12 then visit=nil end
 s.secret=visit and .26+(t-visit)*.049 or nil
 sync()

end
function love.draw()
 local z,a,b=view()
 if sheet then
  g.push() g.translate(a,b) g.scale(z) require('sheet')(sheet=='standing') g.pop()
  g.captureScreenshot(function(im)
   local f=assert(io.open(sheet..'.png','wb')) f:write(im:encode('png'):getString()) f:close() love.event.quit()
  end)
  return
 end
 g.clear(.02,.02,.04)
 g.push() g.translate(a,b) g.scale(z)
 room(s,t,t<awake,art,split,phase)
 if film then
  ui.panel(32,30,280,62) ui.label(s.date.name,52,42,27)
 elseif not hidden then
  local hover=hit(pos(love.mouse.getPosition()))
  ui.draw(s,editor,paused,(not film and not test) and hover,love.timer.getTime()<untilTime and msg)
  if paint then art.draw() end
 end
 g.pop()
 if verify then love.event.quit() end
 if not film and not test then return end
 frame=frame+1
 local j=frame
 if test and j==2 then frame=144 editor=true elseif test and j==145 then frame=279 editor=false paint=true end
 g.captureScreenshot(function(im)
  local function write(path,data,mode)
   local f=assert(io.open(path,mode or 'wb')) f:write(data) f:close()
  end
  if film then write('studio.rgba',im:getString(),j==1 and 'wb' or 'ab') end
  if j==2 or j==145 or j==289 or j==433 or j==280 then write('studio'..j..'.png',im:encode('png'):getString()) end
  if j==(test and 280 or 576) then love.event.quit() end
 end)
end
function love.errorhandler(e) print(e,debug.traceback()) return function() return 1 end end

