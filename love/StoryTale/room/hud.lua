local g=love.graphics
local R,L=require('writer').box,require('writer').stroke
local cream,gold,red,ink=0xffe4ae,0xd9994d,0xb04d3c,0x302330
local function icon(i,x,y)
 g.push() g.translate(x,y) g.scale(3)
 if i==1 then
  R(gold,1,0,11,13) R(cream,2,10,10,2) R(0x914839,2,1,10,9)
  R(gold,3,1,1,9) R(cream,6,3,4,2) R(red,8,10,2,4)
 elseif i==2 then
  R(gold,0,3,14,9) R(cream,0,2,14,8)
  L(0x9e6043,0,3,6,8,1) L(0x9e6043,7,8,13,3,1) R(red,6,7,3,3)
 elseif i==3 then
  R(gold,0,3,14,9) R(cream,0,2,6,9) R(cream,8,2,6,9)
  for k=4,8,2 do R(0xc08b58,1,k,4,1) R(0xc08b58,9,k,4,1) end
  R(red,10,9,2,5)
 elseif i==4 then
  R(gold,0,4,13,9) R(cream,2,1,12,11) R(ink,3,2,10,2) R(red,3,5,4,4)
  for k=5,9,2 do R(ink,8,k,5,1) end R(ink,3,10,10,1)
 elseif i==5 then
  R(gold,2,1,10,12) R(ink,3,2,8,10) R(cream,5,4,4,5)
  R(red,4,3,5,2) R(red,4,4,2,3) R(gold,4,9,6,3) R(cream,6,9,2,2)
 elseif i==6 then
  R(gold,1,4,11,7) R(gold,3,2,7,11) R(cream,2,4,2,5) R(0x95502b,6,5,2,5)
 else
  L(gold,1,13,11,3,1) L(cream,5,7,10,2,4) R(cream,10,0,3,3) L(0xc98d54,5,9,11,3,1)
 end
 g.pop()
end
local fonts={}
local function label(v,x,y,size,dim)
 if not fonts[size] then
  local file=io.open('C:/Windows/Fonts/'..(size>=26 and 'georgia' or 'segoeui')..'.ttf','rb')
  if file then fonts[size]=g.newFont(love.filesystem.newFileData(file:read('*a'),'font.ttf'),size) file:close()
  else fonts[size]=g.newFont(size) end
 end
 g.setFont(fonts[size])
 if dim then g.setColor(.78,.72,.65) else g.setColor(1,.9,.73) end
 g.print(v,x,y)
end
local function panel(x,y,w,h,hot)
 g.setColor(.025,.03,.072,.6) g.rectangle('fill',x,y+5,w,h,7)
 if hot then g.setColor(.26,.17,.16,.99) else g.setColor(.059,.075,.124,.97) end
 g.rectangle('fill',x,y,w,h,6)
 g.setLineWidth(1.6) g.setColor(.96,.69,.34,hot and 1 or .55)
 g.rectangle('line',x+1,y+1,w-2,h-2,6)
end
local names={'Рабочее место','Погода','Освещение','Годы писателя','Гардероб'}
local buttons={'desk','weather','dusk','age','coat'}
local weather={'Дождь','Снег','Ясно','Сезон'}
local sliders={{'lamp','Лампа'},{'ambient','Общий свет'},{'fire','Отблеск огня'},{'dusk','Закат'}}
local function draw(s,editor,paused,hover,msg)
 panel(32,30,287,62) label(s.date.name,49,45,25)
 R(gold,261,44,1,33)
 if paused then g.setColor(1,.79,.42) g.polygon('fill',281,51,281,72,298,61)
 else R(cream,281,52,5,19) R(cream,291,52,5,19) end
 panel(1372,30,268,62) icon(6,1390,39) label(string.format('%.1f',require('sim.session').c.money),1443,44,27)
 R(gold,1530,44,1,33) icon(7,1543,39) label(math.floor(require('sim.session').c.insp),1597,44,27)
 for i,key in ipairs(buttons) do
  local x=632+(i-1)*84
  local y=hover==key and 839 or 847
  panel(x,y,72,70,hover==key) icon(i,x+15,y+14)
  if hover==key then msg=names[i] end
 end
 if msg then
  local width=math.max(240,#msg*6.3+42)
  panel(836-width/2,777,width,47)
  label('',0,0,21)
  g.printf(msg,836-width/2,786,width,'center')
 end
 label('F2   Мастерская      F3   Пиксели',38,877,21,true)
 if not editor then return end
 panel(28,113,377,634)
 label('Мастерская',54,134,32) label('F2   ×',325,143,19,true)
 label('Перетащи стол или растение',54,189,21,true)
 for i,v in ipairs(sliders) do
  local y=244+(i-1)*70
  label(v[2],54,y-15,21) label(math.floor(s[v[1]]*100+.5)..'%',310,y-15,20,true)
  R(0x403947,56,y+24,320,5) R(gold,56,y+24,s[v[1]]*320,5) R(cream,51+s[v[1]]*320,y+19,10,15)
 end
 for i,k in ipairs({'weather','sound','reset','save'}) do
  local x=52+(i-1)%2*166 local y=i<3 and 532 or 602
  panel(x,y,154,54,hover==k)
  label(({weather[s.mode],s.sound==1 and 'Звук вкл.' or 'Звук выкл.','Сбросить','Сохранить'})[i],x+17,y+12,21)
 end
 label('H   Скрыть интерфейс',54,683,20,true)
end

return {icon=icon,draw=draw,label=label,panel=panel}
