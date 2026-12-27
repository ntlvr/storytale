-- Записанный ввод в обычный screen, без прямых правок модели. На первом
-- зерне идём через трактир с Верой. Место отдыха добавляем на ходу.
-- Один update на один кадр, без вырезанных ожиданий, боёв и возвращения.
local C=require 'camera'
local g=love.graphics
return function(v,S,video)
 local raw=video and assert(io.open('nature.rgba','wb'))
 local frame,after,armed,placed=0,0,false,false
 local shots={}
 local save,active,x,y
 local function mouse(op,u,w)
  x,y=u,w
  S.input(v,op,x,y,1)
 end
 local function button(id,press)
  for _,b in ipairs(v.buttons) do
   if b.id==id then
    local x,y=b.x+b.w/2,b.y+b.h/2
    mouse('move',x,y) mouse('down',x,y)
    if not press then mouse('up',x,y) end
    return
   end
  end
  error('Нет кнопки '..id)
 end
 local function drag(k,id,j)
  local n=v.s.board.cells[id]
  if j==0 then button('piece:'..k,true) end
  local tx,ty=C.pos(v,n.site and n.site.x or n.px,n.site and n.site.y-37 or n.py)
  if j<=12 then mouse('move',x+(tx-x)/(13-j),y+(ty-y)/(13-j)) end
  if j==13 then
   mouse('up',tx,ty)
   assert(k=='erase' and not v.s.places[id] or k=='flag' and v.s.flags[#v.s.flags]==id or v.s.places[id]==k,'Не поставлено '..k..' '..id..' '..tostring(v.hover))
  end
 end
 local function shot(key)
  if not shots[key] then shots[key]=true save=key end
 end
 local plan={{'rescue',425},{'ally',314},{'flag',314},{'fire',457},{'raid',628},{'flag',628},{'medic',740}}
 local nextStage
 local ticks=0
 local function update()
  ticks=ticks+1
  if v.loading then
   assert(ticks<2450,'Истекло ожидание первого зерна')
   S.update(v,1/24) love.timer.sleep(.01) return
  end
  -- После последнего кадра книги проверяем настоящую кнопку перехода,
  -- выбор следующего зерна и обратимую расстановку на пустом лугу.
  if nextStage then
   local s=v.s
   if nextStage=='create' then
    button('create') nextStage='load'
   elseif nextStage=='load' then
    assert(s.board.seed==2 and s.state=='build')
    S.input(v,'key',0,0,'home') nextStage=0
   else
    local n
    for _,cell in ipairs(s.board.slots) do
     if cell.depth==4 and cell.x>1100 and cell.x<2200 then n=cell break end
    end
    assert(n)
    if nextStage==0 then button('paper') assert(v.map.paper) end
    if nextStage>=25 and nextStage<=38 then drag('fire',n.id,nextStage-25) end
    if nextStage==39 then
     assert(#s.spurs==4) shot('trail')
    end
    if nextStage>=40 and nextStage<=53 then drag('erase',n.id,nextStage-40) end
    if nextStage==54 then
     assert(#s.spurs==0 and not s.places[n.id])
     print('next seed, add and remove 4-hex trail, PAPER ok')
     love.event.quit() return
    end
    nextStage=nextStage+1
   end
   S.update(v,1/24)
   return
  end
  if not armed then armed=true S.update(v,1/24) return end
  frame=frame+1
  assert(frame<3600,'Забег затянулся')
  save=nil
  local s=v.s
  if frame==67 then button('zoom') end
  local j=frame-85
  if j>=0 and j<24*#plan then
   local step=plan[math.floor(j/24)+1]
   if j%24<=13 then drag(step[1],step[2],j%24) end
   if j==10 then shot('drag') end
  elseif j==24*#plan then
   mouse('move',705,619) shot('setup')
  elseif j==24*#plan+27 then button('start')
  elseif j==24*#plan+45 then button('two') mouse('move',790,646) end
  if s.state=='think' and s.at==398 and v.progress>.58 then shot('thought') end
  if not placed and s.state=='walk' and s.to==457 then active=0 placed=true end
  if active then
   drag('inn',514,active)
   if active==10 then shot('edit') end
   active=active+1
   if active>13 then active=nil mouse('move',515,635) end
  end
  if s.fight and s.tick==4 and v.progress>.16 then shot(s.fight.boss and 'boss' or 'battle') end
  if s.state=='return' then
   if s.reverse==3 and s.ending~='tent' then button('piece:tent') mouse('move',526,635) end
   if s.reverse>=12 then shot('home') end
  end
  if s.state=='done' then
   after=after+1
   if after==2 then shot('book') end
   if after>27 and after<57 and after%3==0 then S.input(v,'wheel',0,0,-1) end
   if after==75 then shot('finale') end
   if after==100 then
    print('film',frame-1,s.result.hero.fate,s.result.score,#s.chapters,#s.log)
    if raw then raw:close() raw=nil end
    assert(s.victory and s.ending=='tent' and placed and s.consumed[514] and shots.thought and shots.battle)
    button('new') assert(v.input.seed==2 and v.page=='setup')
    if video then love.event.quit() else nextStage='create' end
    return
   end
  end
  S.update(v,1/24)
 end
 local function draw()
  if not armed or frame==0 or after>=100 and (video or not save) then return end
  if video and x and y then
   g.setColor(.1,.06,.06) g.polygon('fill',x,y,x+3,y+24,x+9,y+17,x+18,y+16)
   g.setColor(1,.93,.74) g.polygon('fill',x+2,y+4,x+4,y+20,x+9,y+15,x+14,y+15)
  end
  if raw or save then
   local key=save save=nil
   g.captureScreenshot(function(img)
    if raw then assert(raw:write(img:getString()))
    elseif key then
     local f=assert(io.open('run-'..key..'.png','wb'))
     f:write(img:encode('png'):getString()) f:close()
    end
   end)
  end
 end
 return {update=update,draw=draw}
end
