function love.errorhandler(e) print(e,debug.traceback()) return function() return 1 end end
if arg[#arg]=='bench' then
 function love.load() require('sim.bench')() love.event.quit() end
 return
end
local g=love.graphics
local room,ui,art,sound=require 'engine.render',require 'hud',require 'art',require 'sound'
local verify=false
local s,t,frame,film,test,editor,paint,hidden={},0,0
local session=require 'sim.session'
local overlay=require 'overlay'
local preview,qa,seasonOffset,handCursor
hidden=false
local C,homes=require 'engine.camera',require 'world.homes'
local h,idx,empty,debugging,pan,edge,inspect,drag
local states,arts={},{}
local function focus(now)
 C.focus(s.x+215-836,now) C.update(0,0)
end
local function selectRoom(i)
 if idx then states[idx]={x=s.x,plant=s.plant,desk=s.desk} end
 idx=i h=homes[i] C.width=h.width s.hasStove=false
 for _,obj in ipairs(h.objects) do if obj[1]=="stove" then s.hasStove=true end end
 local state=states[i] or {x=h.work,plant=h.plant,desk=i-1}
 s.x,s.plant,s.desk=state.x,state.plant,state.desk
 if not arts[i] then
  local a=love.filesystem.load('art.lua')()
  a.width=h.width a.file=h.id..'-props.txt'
  if not test and not film then a.load() end
  arts[i]=a
 end
 art=arts[i] drag=nil pan=nil focus(true)
 if s.date and not film and not test then sound(s,false) end
end
local calendar=require 'calendar'
local visit,previous
local function sync()
 s.date=calendar.at(s.days)
 s.weather=s.mode==4 and s.date.weather or s.mode
 if s.weather~=previous and not film and not test then sound(s,false) end
 previous=s.weather
end
local phase,auto=.25,true
local msg,untilTime,awake,offset=nil,0,0
local function applyAudio()
 if love.audio then love.audio.setVolume(s.sound) end
end
local function toggleAudio()
 s.sound=s.sound==0 and 1 or 0
 applyAudio()
 if not love.filesystem.write('audio-enabled.txt',tostring(s.sound)) then session.notify('error') end
 if not film and not test then sound(s,false) end
end
local function reset()
 s={fixture=1,lamp2=.86,days=275,speed=1,mode=4,weather=1,x=648,plant=1320,desk=0,age=0,coat=0,dusk=0,lamp=.94,ambient=.62,fire=.75,sound=s.sound or 1}
end
local function note(m) msg=m untilTime=love.timer.getTime()+1.6 end
local function save()
 local txt=''
 for k,v in pairs(s) do if type(v)=='number' and k~='secret' then txt=txt..k..' '..v..'\n' end end
 states[idx]={x=s.x,plant=s.plant,desk=s.desk}
 txt=txt..'home '..idx..'\n'
 for i,v in pairs(states) do
  txt=txt..string.format('layout %d %d %d %d\n',i,v.x,v.plant,v.desk)
  if not arts[i].save() then note('Ошибка записи') return end
 end
 note(love.filesystem.write('scene.txt',txt) and 'Сцена сохранена' or 'Ошибка записи')
end
function love.load(args)
 film=args[1]=='film' test=args[1]=='test' verify=args[1]=='verify'
 preview=args[1]=='hudtest'
 qa=verify or preview or film or test
 if qa then
  assert(not love.audio,'QA must run without audio output')
  love.filesystem.setIdentity('StoryTale07QA')
 end
 hidden=film or test
 seasonOffset=0
 session.load(qa)
 g.setDefaultFilter('nearest','nearest')
 idx=nil states={} arts={}
 reset()
 if qa then
  love.window.setVSync(0) selectRoom(1)
  if film then sound(s,false,true) end
  return
 end
 local raw=love.filesystem.read('scene.txt') or ''
 for k,v in raw:gmatch('(%a+) ([%d.]+)') do
  local n=tonumber(v)
  if n and s[k] and n>=0 and n<=(({days=36400,speed=4,mode=4,weather=3})[k] or 1) then s[k]=n end
 end
 local audio=love.filesystem.read('audio-enabled.txt')
 if audio=='0' or audio=='1' then s.sound=tonumber(audio) end
 applyAudio()
 for i,x,p,d in raw:gmatch('layout (%d+) (%d+) (%d+) (%d+)') do
  i,x,p,d=tonumber(i),tonumber(x),tonumber(p),tonumber(d)
  if homes[i] and x>=homes[i].workMin and p<=homes[i].plantMax and p-x>=635 then
   states[i]={x=x,plant=p,desk=d}
   selectRoom(i)
  end
 end
 selectRoom(math.min(#homes,math.max(1,tonumber(raw:match('home (%d+)')) or 1)))
 s.days=session.c.day+session.c.frac
 sync()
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
 if paint then return end
 local function over(a,b,w,h) return x>=a and x<a+w and y>=b and y<b+h end
 if editor and over(28,113,377,634) then
  if over(310,120,90,65) then return 'close' end
  for i,k in ipairs({'lamp','ambient','fire','dusk'}) do if over(45,250+(i-1)*70,345,37) then return k..'Bar' end end
  for i,k in ipairs({'weather','sound','reset','save'}) do
   if over(52+(i-1)%2*166,i<3 and 532 or 602,154,54) then return k end
  end
  return
 end
 if editor then
 if over(32,30,287,62) then return 'pause' end
 for i,k in ipairs({'desk','weather','dusk','age','coat'}) do if over(632+(i-1)*84,839,72,80) then return k end end
 end
 if empty then return end
 x,y=C.world(x,y)
 for _,o in ipairs(h.objects) do
  if o[1]=='bed' and over(o[2]+285,o[3]-250,143,117) then return 'cat' end
  if o[1]=='lamp' and over(o[2]-75,o[3]-196,155,195) then return 'lamp2' end
 end
 if s.fixture==1 and over(s.x+357,428,81,177) then return 'light' end
 if editor and over(s.plant-90,546,180,260) then return 'plant' end
 if editor and over(s.x,350,552,480) then return 'x' end
end
local function act(k)
 if k=='sound' then return toggleAudio()
 elseif k=='close' then editor=false
 elseif k=='weather' then s.mode=s.mode%4+1 sync()
 elseif k=='pause' then session.action('pause')
 elseif k=='reset' then reset() s.x=h.work s.plant=h.plant selectRoom(idx) sync()
 elseif k=='save' then save()
 elseif k=='light' then s.lamp=s.lamp>.01 and 0 or 1
 elseif k=='cat' then awake=t+3
 elseif k and s[k] then s[k]=s[k]>.5 and 0 or 1 end
 if not film and not test then sound(s,false) end
end
function love.textinput(value) if not preview then session.input(value) end end
function love.keypressed(k)
 if preview then return end
 if session.draft and k~='f11' then return session.key(k) end
 drag=nil
 if k=='m' and not session.draft then return toggleAudio() end
 if session.panel=='ideas' and k~='f11' then
  local id=({escape='back',f9='close',right='next',left='prev',pagedown='next',pageup='prev'})[k]
  if k=='space' then id='skip' end
  if id then session.action(id) end
  return
 end
 if k=='f9' and not editor and not paint then hidden=false session.action('ideas')
 elseif k=='n' and not editor and not paint and not session.panel then
  session.step()
 elseif k=='o' and love.keyboard.isDown('lshift','rshift') then visit=t
 elseif k=='up' or k=='down' then
  if editor then seasonOffset=seasonOffset+(k=='up' and 91 or -91) end
 elseif k=='=' or k=='kp+' or k=='-' or k=='kp-' then
  session.action('speed'..math.min(4,math.max(1,session.c.speed+((k=='-' or k=='kp-') and -1 or 1))))
 elseif k=='right' or k=='left' then phase=(phase+(k=='left' and -.05 or .05))%1
 elseif k=='t' then auto=not auto
 elseif k=='tab' then selectRoom(idx%#homes+1)
 elseif k=='home' then focus(false)
 elseif k=='b' then empty=not empty
 elseif k=='v' then debugging=not debugging
 elseif k=='e' then edge=not edge
 elseif k=='r' then act('fixture')
 elseif k=='j' then act('lamp2')
 elseif k=='f11' then love.window.setFullscreen(not love.window.getFullscreen(),'desktop')
 elseif k=='f2' then editor=not editor paint=false hidden=false session.action('close')
 elseif k=='f3' then paint=not paint editor=false hidden=false session.action('close')
 elseif k=='h' then hidden=not hidden editor=false paint=false session.action('close')
 elseif k=='escape' then
  session.action((editor or paint or hidden or session.panel) and 'close' or 'menu')
  hidden=false editor=false paint=false
 elseif not editor and not paint and ({f5='author',f6='budget',f7='journal',f8='mail'})[k] then
  hidden=false session.action(({f5='author',f6='budget',f7='journal',f8='mail'})[k])
 elseif k=='s' and love.keyboard.isDown('lctrl','rctrl') then save() session.save(true)
 else act(({space='pause',l='light',['1']='desk',['2']='weather',['3']='dusk',['4']='age',['5']='coat'})[k]) end
end
local function move(x,y,b)
 if not drag then return end
 local function clamp(v,a,m) return math.min(m,math.max(a,v)) end
 if drag=='paint' and x<470 or drag=='move' and x>470 then art.input(x,y,b)
 elseif drag=='x' then s.x=clamp(math.floor(C.world(x,y)-offset),h.workMin,s.plant-635)
 elseif drag=='plant' then s.plant=clamp(math.floor(C.world(x,y)-offset),s.x+635,h.plantMax)
 elseif drag:match('Bar$') then s[drag:sub(1,-4)]=clamp((x-56)/320,0,1) end
end
function love.mousepressed(px,py,b,_,clicks)
 if preview then return end
 local x,y=pos(px,py)
 if session.draft or session.panel=='ideas' then
  local book=session.book
  if book and book.screen=='story' and book.mode=='end' and not book.read and b==2 then book.pan=true return end
  if b==1 then session.action(overlay.hit(x,y) or 'block') end
  return
 end
 if b==2 and not editor and not paint then
  hidden=false pan=nil overlay.wheel(x,y) return
 end
 if b==3 then pan=x return end
 if not hidden and not editor and not paint and b==1 then
  local id=overlay.hit(x,y)
  if id=='sound' then toggleAudio() return end
  if id then session.action(id) return end
 end
 if b==1 and clicks==2 and not editor and not paint and not hit(x,y) then focus(false) return end
 if paint then
  if x>380 and x<470 and y>112 and y<182 then paint=false return end
  drag=art.input(x,y,b,true) return
 end
 if b~=1 then return end
 local k=hit(x,y)
 if k and (k=='plant' or k=='x' or k:match('Bar$')) then drag=k offset=C.world(x,y)-(s[k] or 0) move(x,y)
 else act(k) end
end
function love.mousemoved(px,py,dx,dy)
 local x,y=pos(px,py)
 local book=session.book
 if book and book.pan then
  local z=view()
  book.dx=book.dx+dx/z book.dy=book.dy+dy/z return
 end
 if pan then C.pan((pan-x)/C.zoom) pan=x return end
 local b=love.mouse.isDown(2) and 2 or 1
 if drag=='paint' then
  local ox,oy=pos(px-dx,py-dy)
  local steps=math.max(1,math.ceil(math.max(math.abs(ox-x),math.abs(oy-y))/6))
  for i=1,steps do move(ox+(x-ox)*i/steps,oy+(y-oy)*i/steps,b) end
 else move(x,y,b) end
end
function love.wheelmoved(dx,dy)
 if session.panel=='ideas' then session.action(dy>0 and 'prev' or 'next') return end
 if session.draft then return end
 if not editor and not paint then C.wheel(dy,pos(love.mouse.getPosition())) end
end
function love.mousereleased()
 if session.book then session.book.pan=nil end
 if session.book then session.book.dragging=nil end
 pan=nil
 drag=nil
 if not test and not film then sound(s,false) end
end
function love.update(dt)
 t=t+dt if auto then phase=(phase+dt/90)%1 end
 local dir=(love.keyboard.isDown('d') and 1 or 0)-(love.keyboard.isDown('a') and 1 or 0)
 if edge and not drag and not pan and not editor and not paint and not session.panel and love.window.hasMouseFocus() then
  local x=pos(love.mouse.getPosition())
  if x<24 then dir=-1 elseif x>1648 then dir=1 end
 end
 C.update(dt,(session.draft or session.panel=='ideas') and 0 or dir)
 if film or test then
  t=frame/24
  require('engine.tour')(frame,test,C,s,idx,selectRoom)
  empty=test and frame%5==3
  debugging=test and frame%5==4
  phase=(frame>=5 and test) and .74 or (film and .27+.43*math.min(1,math.max(0,(frame-212)/160)) or .27)
 else
  if not editor and not paint and not qa then session.update(dt,s.sound) end
  if preview then
   t=frame/24 phase=.25
   if frame==1 then session.step() end
   session.message=nil
   session.panel=({nil,'budget','author','journal','menu','budget','mail'})[frame+1]
   if frame>=7 and frame<13 then
    session.face=(frame-7)%3+1
    session.panel='menu'
    session.c.day=284
   end
   if frame>=10 and frame<13 then
    session.panel=frame==11 and 'author' or 'budget'
    session.c.money=frame==11 and -987654321098.52 or frame==10 and 11000000 or 11500
    session.c.insp=frame==10 and 11000 or 123456789 session.c.inspCap=frame==10 and 80000 or 999999999
   end
   session.c.lang=(frame==5 or frame==12) and 2 or 1
   if frame==13 then session.face=1 session.c=session.sim.new() session.c.day=284 overlay.wheel(836,460) end
   if frame==15 then selectRoom(2) elseif frame==16 then selectRoom(1) C.wheel(5,720) C.update(3,0) end
   if frame==17 then session.action('reset') session.draft.editing=false session.draft.first=true end
   if frame>=18 and frame<=26 then
    local d=session.draft
    d.first=false d.name='Егор Бланский' d.genre=math.min(frame-16,8) d.crown=(frame-17)%5+1
    d.shown=nil d.confirm=frame==26
   end
   if frame==27 then
    session.draft=nil session.action('ideas')
   elseif frame==28 then session.action('pack2') session.book.shift=nil
   elseif frame==29 then session.action('pack3') session.book.shift=nil
   elseif frame==30 then session.action('records')
   elseif frame==31 then session.action('close') session.action('menu') s.sound=0
   elseif frame==32 then
    session.action('close') session.action('ideas')
    love.math.setRandomSeed(973) session.book.genre=2
    local old=session.save
    session.save=function() return true end
    session.action('generate')
    session.save=old
    session.alternate=session.c.ideas[1]
    session.book.clock=1 session.book.hover=2 session.book.since=.5
   elseif frame>=33 and frame<=35 then
    session.panel='ideas'
    local old=session.save
    session.save=function() return true end
    session.book.mode='choose' session.book.clock=1
    session.action('choice1')
    session.save=old
    session.book.clock=session.book.duration*.75
    if frame==35 then session.book.mode='end' session.book.clock=2 end
   elseif frame==38 or frame==39 then
    session.panel='ideas'
    local ideas=require 'sim.ideas'
    local v=session.alternate
    for j=1,3 do v=ideas.choose(v,frame==39 and j~=2 and 1 or #v.options) end
    session.c.ideas[1]=v
   elseif frame==37 then session.panel='ideas' session.book.read=nil
   elseif frame==36 then session.panel='ideas' session.action('read')
   end
   session.slide=1
  end
  s.days=math.max(0,session.c.day+session.c.frac+(editor and seasonOffset or 0))
 end
 if visit and t-visit>12 then visit=nil end
 s.secret=visit and .26+(t-visit)*.049 or nil
 sync()

end
function love.draw()
 local z,a,b=view()
 g.clear(.02,.02,.04)
 g.push() g.translate(a,b) g.scale(z)
 room(h,s,t,t<awake,art,phase,empty,debugging)
 local pointing=false
 if not hidden and not editor and not paint then
  local x,y=pos(love.mouse.getPosition())
  if preview then x,y=-1,-1 if frame==16 then x,y=720,400 elseif frame==25 then x,y=465,346 elseif frame==32 then x,y=944,355 elseif frame==37 then local p=session.book.board.main[math.min(8,session.book.board.count)] x,y=p.x,p.y end end -- кадр 37: мышь на 8-й карточке доски (story_stage.lua, масштаб 1)
  local alt=preview and (frame==14 or frame==15) or love.keyboard.isDown('lalt','ralt')
  overlay.draw(s.date,x,y,not empty and h,s,t,alt)
  local id=overlay.hit(x,y)
  pointing=id and id~='close' and id~='block'
 elseif not hidden then
  ui.draw(s,editor,session.paused,hit(pos(love.mouse.getPosition())),love.timer.getTime()<untilTime and msg)
  if paint then art.draw() end
  ui.label(h.name..'    ·    Tab',744,43,21)
  ui.label('A / D   Камера     Home   К столу',1300,877,19,true)
 end
 g.pop()
 if not film and not test then
  handCursor=handCursor or love.mouse.getSystemCursor('hand')
  local desired=pointing and handCursor or nil
  if love.mouse.getCursor()~=desired then love.mouse.setCursor(desired) end
 end
 if verify then
  require('engine.check')(C,s,h,focus,selectRoom,save,function() love.load({}) return s,idx end)
  love.event.quit() return
 end
 if not film and not test and not preview then return end
 local j=frame
 frame=frame+1
 g.captureScreenshot(function(im)
  local function write(path,data,mode)
   local f=assert(io.open(path,mode or 'wb')) f:write(data) f:close()
  end
  if film then write('tour.rgba',im:getString(),j==0 and 'wb' or 'ab') end
  if preview then write('hud'..j..'.png',im:encode('png'):getString()) end
  if test then write('room'..j..'.png',im:encode('png'):getString()) end
  if j==(preview and 39 or test and 9 or 479) then love.event.quit() end
 end)
end

function love.quit()
 if package.loaded['sim.closeE2'] then package.loaded['sim.closeE2']() end
 if not qa and session.c then session.save() end
end
function love.focus(active)
 if not active and not qa and session.c then session.pause(true) end
end
