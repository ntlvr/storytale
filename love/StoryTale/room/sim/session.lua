local sim=require 'sim.career'
local M={sim=sim}
local fs=love.filesystem
local file='career-07.dat'
local function read(name)
 if fs.getInfo(name) then return sim.decode(fs.read(name)) end
end
function M.notify(id)
 M.message=id M.untilTime=love.timer.getTime()+2.6
end
function M.save(manual)
 if M.draft then return false end
 if M.locked then M.notify('error') return false end
 local previous=read(file)
 if previous and not fs.write(file..'.bak',sim.encode(previous)) then M.notify('error') return false end
 if not fs.write(file,sim.encode(M.c)) or not read(file) then M.notify('error') return false end
 if manual then M.notify('saved') end
 return true
end
local utf8=require 'utf8'
local pen=require 'penname'
local function create(first)
 M.draft={name='',crown=1,genre=1,first=first,editing=true}
 M.panel='create'
 love.keyboard.setTextInput(true)
end
function M.input(value)
 local d=M.draft
 if not d or not d.editing then return end
 d.typed=nil
 value=value:gsub('%c','')
 if not utf8.len(value) then return end
 if d.selected then d.name='' d.selected=false end
 local name=d.name..value
 d.name=name:sub(1,(utf8.offset(name,41) or #name+1)-1)
end
function M.key(k)
 local d=M.draft
 if d.confirm then
  if k=='escape' then M.action('back') end
  return
 end
 if k=='escape' then M.action('cancel')
 elseif k=='return' or k=='kpenter' then M.action('begin')
 elseif d.editing then
  if k=='backspace' then
   d.name=d.selected and '' or d.name:sub(1,(utf8.offset(d.name,-1) or 1)-1)
   d.selected=false
  elseif love.keyboard.isDown('lctrl','rctrl') then
   if k=='v' then M.input(love.system.getClipboardText() or '')
   elseif k=='a' then d.selected=true end
  end
 end
end
local function draftAction(id)
 local d=M.draft
 if d.confirm then
  if id=='back' then d.confirm=false return end
  if id~='replace' then return end
  d.confirm=false
 elseif id=='replace' or id=='back' then return end
 d.typed=nil
 if id=='roll' then pen.roll(d)
 elseif id=='cancel' and not d.first then
  M.panel=nil M.draft=nil
 elseif id=='begin' and not d.first then
  d.confirm=true
 elseif id=='begin' or id=='replace' then
  local name=d.name:match('^%s*(.-)%s*$')
  if name=='' then name='Аноним' end
  local old,locked=M.c,M.locked
  M.c=sim.new(nil,name,d.crown,sim.genres[d.genre])
  M.c.lang=old.lang M.draft=nil M.locked=false
  if M.save(true) then M.panel=nil M.paused=true
  else M.c=old M.locked=locked M.draft=d d.error=true end
 elseif id:match('^talent[1-5]$') then d.crown=tonumber(id:sub(-1))
 elseif id:match('^genre[1-8]$') then d.genre=tonumber(id:sub(-1))
 elseif id=='signature' then d.editing=true
 else return end
 if M.draft and id~='signature' then d.editing=false d.selected=false end
 love.keyboard.setTextInput(M.draft~=nil and d.editing)
end
function M.load(fresh)
 M.draft=nil
 M.locked=false M.paused=true M.panel=nil M.message=nil M.slide=0
 local face=not fresh and fs.getInfo('display-font.txt') and tonumber((fs.read('display-font.txt')))
 M.face=(face==2 or face==3) and face or 1
 M.c=not fresh and read(file) or nil
 if not fresh and not M.c then
  M.c=read(file..'.bak')
  if M.c then M.notify('restored') elseif fs.getInfo(file) or fs.getInfo(file..'.bak') then M.locked=true M.notify('error') end
 end
 if not M.c then
  M.c=sim.new()
  if not fresh and not M.locked then create(true) end
 end
end
function M.pause(v)
 M.paused=v or M.c.day>=sim.limit
 if M.paused then M.save() end
end
local function week(event)
 if event=='debt' or event=='low' or event=='end' then
  M.paused=true M.notify(event) return true
 end
 M.notify(event)
end
function M.step()
 M.paused=true
 M.panel=nil
 sim.advance(M.c,7,week)
 M.save()
end
function M.update(dt,volume)
 if M.panel=='ideas' and M.book and M.book.screen=='story' then
  require('sim.notebook').update(M.book,dt)
 end
 if M.panel=='ideas' and M.book and M.book.shift then
  local b=M.book
  b.shift=b.shift*math.exp(-16*dt)
  if math.abs(b.shift)<.002 then b.shift=nil end
 end
 if M.draft then pen.update(M.draft,dt,volume) end
 M.slide=math.min(1,M.slide+dt*6)
 if M.paused or M.panel then return end
 local w=sim.week(M.c)
 sim.advance(M.c,dt*7/sim.speeds[M.c.speed],week)
 if w~=sim.week(M.c) and not M.save() then M.paused=true end
end
function M.action(id)
 if M.draft then return draftAction(id) end
 if M.panel=='ideas' then return require('sim.notebook').action(M,id) end
 if id=='ideas' then return require('sim.notebook').open(M) end
 local c=M.c
 if id=='hold' then M.panel=nil M.pause(true)
 elseif id=='pause' then M.panel=nil M.pause(not M.paused)
 elseif id=='close' then M.panel=nil
 elseif id=='save' then M.save(true)
 elseif id=='reset' then
  create(false)
 elseif id:match('^face[123]$') then
  M.face=tonumber(id:sub(-1))
  if not fs.write('display-font.txt',tostring(M.face)) then M.notify('error') end
 elseif id=='lang' then c.lang=3-c.lang M.save()
 elseif id:match('^speed') then c.speed=tonumber(id:sub(-1)) M.panel=nil M.pause(false)
 elseif id:match('^job') then c.job=tonumber(id:sub(-1)) M.save()
 elseif id:match('^food') then c.food=tonumber(id:sub(-1)) M.save()
 elseif id~='block' then
  if M.panel==id then M.panel=nil else M.panel=id M.slide=0 end

 end
end
return M
