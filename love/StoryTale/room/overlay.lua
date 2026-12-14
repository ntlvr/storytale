local g=love.graphics
local S=require 'sim.session'
local icon=require 'ornaments'
local dock=require 'dock'
local M={}
local fonts,boxes={},{}
local ink,edge,cream,gold,dim,teal,rose=0x101729,0x495066,0xffeaca,0xf2b964,0xa3aec8,0x7cd6d1,0xff927e
local function color(n,a) g.setColor(math.floor(n/65536)/255,math.floor(n/256)%256/255,n%256/255,a or 1) end
local function rect(n,x,y,w,h,a) color(n,a) g.rectangle('fill',x,y,w,h) end
local faces={'cambria.ttc','georgia.ttf','constan.ttf','georgiai.ttf'}
local function font(size,face)
 local serif=face or S.face
 local key=size+100*(serif or 0)
 if not fonts[key] then
  local f=io.open('C:/Windows/Fonts/'..(faces[serif] or faces[1]),'rb')
  if f then fonts[key]=g.newFont(love.filesystem.newFileData(f:read('*a'),'ui.ttf'),size,'normal',2) f:close()
  else fonts[key]=g.newFont(size) end
  fonts[key]:setFilter("linear","linear")
 end
 return fonts[key]
end
local function text(t,x,y,size,n,align,face,alpha)
 local f=font(size,face) g.setFont(f) color(n or cream,alpha)
 t=tostring(t)
 g.print(t,math.floor(x-f:getWidth(t)*(align or 0)),math.floor(y-f:getHeight()/2+((face or S.face)==3 and size*.16 or 0)))
end
local function plate(x,y,w,h,hot)
 local bg=hot and 0x2d2530 or 0x111521
 local trim=hot and 0xffdd91 or 0xd6ac71
 rect(0x060812,x+4,y+7,w-8,h-3,.68)
 rect(bg,x,y+10,w,h-20,.99)
 rect(bg,x+10,y,w-20,10) rect(bg,x+10,y+h-10,w-20,10)
 for _,i in ipairs({0,1}) do
  rect(trim,x+10,y+i*(h-2),w-20,2)
  rect(trim,x+i*(w-2),y+10,2,h-20)
  rect(0x554132,x+14,y+3+i*(h-7),w-28,1)
  for _,j in ipairs({0,1}) do
   g.push() g.translate(x+i*w,y+j*h) g.scale(1-i*2,1-j*2)
   rect(bg,4,4,9,9)
   rect(trim,10,0,2,7) rect(trim,7,6,5,2)
   rect(trim,6,7,2,5) rect(trim,0,10,7,2)
   rect(0xffdb94,4,4,3,3) rect(0x9c7446,11,11,2,2)
   g.pop()
  end
 end
end

local mx,my
local layout
local function area(id,x,y,w,h)
 if layout then
  local right,bottom=layout:transformPoint(x+w,y+h)
  x,y=layout:transformPoint(x,y)
  w,h=right-x,bottom-y
 end
 boxes[#boxes+1]={id,x,y,w,h}
 return mx>=x and mx<x+w and my>=y and my<y+h
end
local sectorAt
function M.hit(x,y)
 if S.panel=="wheel" then return sectorAt(x,y) end
 for i=#boxes,1,-1 do
  local b=boxes[i]
  if x>=b[2] and x<b[2]+b[4] and y>=b[3] and y<b[3]+b[5] then return b[1] end
 end
 if S.panel then return 'close' end
end
local function button(id,title,x,y,w,active,face)
 local hot=area(id,x,y,w,46)
 rect(active and 0x514031 or hot and 0x33425f or 0x202b43,x,y,w,46)
 if active or hot then rect(active and gold or teal,x,y+44,w,2) end
 text(title,x+w/2,y+22,22,active and gold or cream,.5,face)
end
local function tr(ru,en) return S.c.lang==1 and ru or en end
local function money(v) return string.format('%.2f',v)..tr(' кр',' cr') end
local function signed(v) return (v>0 and '+' or '')..money(v) end
local function compact(v,cash)
 local a=math.abs(v)
 local sign=v<0 and '−' or ''
 local units={'','K','M','B','T'}
 local i=1
 while a>=999.5 and i<#units do a=a/1000 i=i+1 end
 if a>=999.5 then return string.format('%.1e',v) end
 local digits=i==1 and (cash and a<1 and a>0 and 2 or 0) or (a<99.95 and 1 or 0)
 local num=string.format('%.'..digits..'f',a):gsub('%.0+$','')
 if S.c.lang==1 then num=num:gsub('%.',',') end
 return sign..num..units[i]
end
local function fit(t,w,size)
 while size>14 and font(size):getWidth(t)>w do size=size-1 end
 return size
end
local function resources(c)
 local cap=S.sim.inspirationCap(c)
 local cash=compact(c.money,true)..tr(' кр',' cr')
 local current,limit=compact(c.insp),compact(cap)
 local ink=current..' / '..limit

 return cash,ink,cap,fit(cash,112,29),fit(ink,322,27)
end
M.resources=resources
function M.verifySizes()
 for _,face in ipairs({1,2,3}) do
  for _,lang in ipairs({1,2}) do
   local oldFace,oldLang=S.face,S.c.lang
   S.face=face S.c.lang=lang
   assert(compact(11000)=='11K' and compact(11000000)=='11M')
   assert(compact(11500)==tr('11,5K','11.5K') and compact(999999)=='1M')
   for _,v in ipairs({0,120,999,1000,11500,99899,999900,99999999,99876543210,999999999999}) do
    local a,b,_,sz1,sz2=resources({money=-v,insp=v,inspCap=v})
    assert(font(sz1):getWidth(a)<=112 and font(sz2):getWidth(b)<=322,a..' '..b)
   end
   S.face=oldFace S.c.lang=oldLang
  end
 end
end
local function message(k,c)
 local msgs={
  low=tr('Через неделю денег не хватит. Проверь бюджет.','Next week’s bills exceed your funds.'),
  debt=tr('Баланс ушёл в минус. Время остановлено.','In debt. Time paused.'),
  gift=tr('Родные прислали денег!','Family sent money!'),
  saved=tr('Игра сохранена','Game saved'),restored=tr('Загружена резервная копия','Backup restored'),
  error=tr('Ошибка сохранения','Save error'),['end']=tr('1990 год. Карьера завершена.','1990. Career complete.')}
 if k=='week' and c.ledger[1] then local l=c.ledger[1] return tr('Неделя ','Week ')..l[1]..'    '..signed(l[2]-l[3]+l[4]) end
 return msgs[k]
end
local function date(c,d)
 local m=tr({'ЯНВ','ФЕВ','МАР','АПР','МАЙ','ИЮН','ИЮЛ','АВГ','СЕН','ОКТ','НОЯ','ДЕК'},
 {'JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC'})
 return d.name:match('^%d+')..' '..m[d.month]..' '..d.name:sub(-4)
end
local ids={'author','budget','journal','menu','mail'}
local order={4,5,2,3,1}
local function tooltip(t,x,y)
 local w=math.max(150,font(20):getWidth(t)+44)
 x=math.max(12,math.min(1660-w,x-w/2))
 plate(x,y,w,48) text(t,x+w/2,y+23,20,cream,.5)
end
local C=require 'engine.camera'
local wheelX,wheelY=836,470
function M.wheel(x,y)
 if S.panel=='wheel' then S.action('close') return end
 wheelX=math.max(188,math.min(1484,x))
 wheelY=math.max(205,math.min(732,y))
 S.action('wheel')
end
sectorAt=function(x,y)
 local dx,dy=x-wheelX,y-wheelY
 local radius=math.sqrt(dx*dx+dy*dy)
 if radius<56 or radius>159 then return 'close' end
 local sector=math.floor((math.atan2(dy,dx)+math.pi/2)*5/(2*math.pi)+.5)%5+1
 return ids[order[sector]]
end
local function radial(titles)
 local cx,cy=wheelX,wheelY
 color(0x080c1a,.85) g.circle('fill',cx,cy,156)
 g.setLineWidth(2) color(0xb08756) g.circle('line',cx,cy,151)
 local label=tr('Закрыть','Close')
 local selected=sectorAt(mx,my)
 for i,k in ipairs(order) do
  local angle=2*math.pi*(i-1)/5-math.pi/2
  local hot=selected==ids[k]
  local x=math.floor(cx+math.cos(angle)*103+.5)
  local y=math.floor(cy+math.sin(angle)*103+.5)
  dock(i,x-50,y-44,hot,rect)
  if hot then label=titles[k] end
 end
 plate(cx-66,cy-21,132,42)
 text(label,cx,cy-1,21,cream,.5)
end
local outline=require 'engine.outline'
local function targets(h,s,titles,alt,t)
 local list={}
 local function add(k,x,y,w,h)
  list[#list+1]={k,(x-C.left)*C.zoom,(y-C.top)*C.zoom,w*C.zoom,h*C.zoom}
 end
 for _,o in ipairs(h.objects) do
  local kind,x,y=unpack(o)
  if kind=='board' then add(5,x-99,y-89,198,178)
  elseif kind=='case' then add(2,x,y-129,199,129)
  end
 end
 add(1,s.x+25,380,185,221)
 add(3,s.x+163,605,385,40)
 for _,item in ipairs(list) do
  local k,x,y,w,h=unpack(item)
  local hot=area(ids[k],x,y,w,h)
  if hot or alt then
   local a,b=math.max(0,x),math.min(1672,x+w)
   if b-a>46 and y+h>90 and y<864 then
    outline(k,C.left+x/C.zoom,C.top+y/C.zoom,s,t)
    local u=math.min(1580,math.max(92,(a+b)/2))
    local v=k==3 and math.min(785,y+h+8) or math.max(75,y-54)
    tooltip(titles[k],u,v)
    area(ids[k],u-75,v,150,48)
   end
  end
 end
end
local last,impulse=nil,-100
local function inkbar(c,cap,insp,size,t)
 local level=math.max(0,math.min(1,c.insp/math.max(cap,1)))
 if last and last>level+.00001 then impulse=t end
 last=level
 local surge=math.exp(-math.max(0,t-impulse)*3)
 local dim=level<.16
 plate(642,864,388,57)
 rect(0x090d1e,656,874,362,37)
 local fill=math.floor(level*358)
 for i=0,fill-1,3 do
  local w=math.min(3,fill-i)
  local wave=math.sin(t*1.9+i*.044)+.7*math.sin(t*2.6-i*.081)+surge*6*math.sin(i*.088-t*12)
  local y=math.max(875,879+math.floor(wave+.5))
  rect(dim and 0x383159 or 0x43377e,658+i,y,w,909-y)
  rect(dim and 0x4f466f or 0x6051b1,658+i,y,w,6)
  rect(dim and 0x75628b or 0xa799ef,658+i,y,w,2)
  rect(0x28204c,658+i,904,w,5)
 end
 text(insp,838,894,size,0x110f28,.5)
 text(insp,837,892,size,cream,.5)
 -- Inkwell and quill at the left end of the gauge.
 local x,y=620,879
 rect(0x100f20,x-4,y+6,47,35)
 rect(0x120f20,x+3,y-6,33,18)
 rect(0xc79153,x+4,y-4,30,6)
 rect(0xffdf8e,x+6,y-4,20,2)
 rect(0x34305e,x,y+10,39,26)
 rect(dim and 0x433451 or 0x6852ac,x+4,y+17,31,16)
 rect(0x252043,x+8,y+20,23,10)
 rect(0xb3a7ee,x+4,y+11,5,12)
 rect(0xb68c63,x,y+35,39,3)
 icon(7,x+12,y-50,52)
end

local talentNames={'Креативность','Сюжет','Персонажи','Диалоги','Стиль'}
local genreNames={'Фэнтези','Детектив','Приключения','Любовный роман','Хоррор','Драма','Фантастика','Антиутопия'}
local function signature(name,x,y,w,n,face)
 local size=fit(name,w,28)
 local scale=math.min(1,w/math.max(1,font(size,face):getWidth(name)))
 g.push() g.translate(x,y) g.scale(scale,1) text(name,0,0,size,n,nil,face) g.pop()
 return font(size,face):getWidth(name)*scale
end
local notebook=require('notebook')({text=text,rect=rect,area=area,fit=fit,font=font,button=button,plate=plate,genres=genreNames})
local creator=require('creator')({
 text=text,rect=rect,area=area,fit=fit,button=button,plate=plate,signature=signature,
 talents=talentNames,genres=genreNames,
})
function M.draw(d,x,y,h,s,t,alt)
 g.push('all') mx,my=x,y boxes={}
 if S.panel=='ideas' and (S.book.screen~='list' or S.book.records) then notebook(nil,nil,x,y) g.pop() return end
 if S.draft then
  -- Insets grow with the physical viewport, capped to keep small windows legible.
  local w,h=g.getDimensions()
  local scale=math.max(.86,math.min(.94,1.10-.16*math.min(w/1280,h/720)))
  layout=love.math.newTransform(836,470.5,0,scale,scale,836,470.5)
  creator(S.draft,t or 0,layout,S.c)
  layout=nil
  g.pop() return
 end
 local c=S.c local w=S.sim.week(c) local b=S.sim.budget(c)
 local stop=S.paused or S.panel
 local titles={tr('Писатель','Writer'),tr('Бюджет','Budget'),tr('Журнал','Journal'),tr('Система','System'),tr('Почта','Mail')}
 if h and not S.panel then targets(h,s,titles,alt,t) end
 local hint,hx
 plate(11,10,412,57)
 if area('pause',11,10,230,57) then hint=tr('Неделя ','Week ')..(w%52+1)..'   /   '..(stop and tr('Пауза','Paused') or tr('Скорость ','Speed ')..c.speed) hx=133 end
 text(date(c,d),126,38,29,cream,.5)
 rect(gold,241,23,2,31)
 for i=1,3 do
  local u=287+(i-1)*51
  local nextSpeed=stop and math.max(2,c.speed) or math.max(2,c.speed%4+1)
  local hot=area(({'hold','speed1','speed'..nextSpeed})[i],u-25,11,50,55)
  local active=i==(stop and 1 or c.speed==1 and 2 or 3)
  local col=hot and 0xfffcdb or active and 0xffca75 or 0xead3ac
  if hot then
   hint=({tr('Пауза','Pause'),tr('Обычная скорость','Normal speed'),tr('Скорость ','Speed ')..nextSpeed..' / 4'})[i] hx=u
  end
  if i==1 then rect(col,u-9,28,7,21) rect(col,u+2,28,7,21)
  else
   color(col)
   for j=1,i-1 do
    local l=u-8+(j-1)*14-(i-2)*7
    g.polygon('fill',l,28,l,49,l+15,38)
   end
  end
  if active and i==3 then
   for j=1,c.speed-1 do rect(col,u+6*j-3*c.speed-1,53,3,2) end
  end
 end
 local cash,insp,cap,cashSize,inkSize=resources(c)
 plate(1476,10,185,57)
 if area('budget',1476,10,185,57) then
  hint=money(c.money)..'    /    '..signed(b.net)..tr(' в неделю',' per week') hx=1568
 end
 icon(6,1494,20,38)
 text(cash,1645,38,cashSize,c.money<0 and rose or cream,1)
 if S.panel=='ideas' then notebook(insp,cap) g.pop() return end
 inkbar(c,cap,insp,inkSize,t or 0)
 if not S.panel then
  local hot=area('ideas',18,858,268,61)
  plate(18,858,268,61,hot)
  icon(7,39,866,43)
  text('Идеи',99,888,28,hot and gold or cream)
  text('F9',262,888,20,dim,1)
 end
 local tip,tx,index
 if area('author',615,855,415,68) then
  tip=tr('Вдохновение   ','Inspiration   ')..string.format('%.2f / %.0f',c.insp,cap) tx=836
 end
 for i,id in ipairs(ids) do if S.panel==id then index=i end end
 if index then
  local a=math.floor(42-36*(1-S.slide)^3)
  local l,r=a+28,a+508
  plate(a,144,536,635) area('block',a,144,536,635)
  text(titles[index],l,200,38) button('close','×',r-46,176,46)
  rect(edge,l,244,480,2)
  local function row(k,v,y,n)
   local size=23
   while size>15 and font(size):getWidth(tostring(v))+font(22):getWidth(k)>464 do size=size-1 end
   text(k,l,y,22,dim) text(v,r,y,size,n or cream,1)
  end
  if index==1 then
   row(tr('Возраст','Age'),20+math.floor(w/52),280)
   row(tr('Вдохновение','Inspiration'),string.format('%.0f / %.0f',c.insp,cap),322,teal)
   row(tr('Известность','Fame'),c.fame,364)
   text(tr('МАСТЕРСТВО','CRAFT'),l,429,18,gold)
   local names=tr(talentNames,{'Creativity','Plot','Characters','Dialogue','Style'})
   for i,k in ipairs(names) do
    local yy=432+52*i
    row(k,c.skills[i],yy,i==c.crown and gold or cream)
    rect(edge,l+185,yy-3,238,7) rect(i==c.crown and gold or teal,l+185,yy-3,238*c.skills[i]/100,7)
   end
   if c.name then
    signature(c.name,l,716,480,gold)
    for i,id in ipairs(S.sim.genres) do
     if id==c.genre then text('Первый жанр  ·  '..genreNames[i],l,752,20,dim) end
    end
   end
  elseif index==2 then
   text(tr('ЗАНЯТОСТЬ','WORK')..'    /    '..b.hours..tr(' ч в неделю',' h per week'),l,278,18,gold)
   for i,k in ipairs(tr({'Нет работы','Подёнщина','Завод'},{'No job','Odd jobs','Factory'})) do button('job'..i,k,l+(i-1)*162,305,156,c.job==i) end
   text(tr('ПИТАНИЕ','FOOD'),l,391,18,gold)
   for i,k in ipairs(tr({'Бедно','Нормально','Хорошо'},{'Basic','Regular','Good'})) do button('food'..i,k,l+(i-1)*162,416,156,c.food==i) end
   row(tr('Зарплата','Pay'),signed(b.pay),508,teal)
   row(tr('Мансарда','Attic rent'),money(-b.rent),550)
   row(tr('Еда','Food'),money(-b.food),592)
   row(tr('Прочие расходы','Other expenses'),money(-b.other),634)
   if b.ink>0 then row('Бумага и чернила',money(-b.ink),670) end
   rect(edge,l,688,480,2)
   row(tr('За следующую неделю','Next week'),signed(b.net),718,b.net>=0 and teal or rose)
  elseif index==3 then
   row(tr('Доход за всё время','Lifetime income'),money(c.earned),282,teal)
   row(tr('Всего потрачено','Total expenses'),money(c.spent),326,rose)
   for i,k in ipairs(tr({'Нед.','Доход','Расход','Баланс'},{'Wk','Income','Expenses','Balance'})) do text(k,l+({0,186,320,480})[i],393,19,gold,i==1 and 0 or 1) end
   if #c.ledger==0 then text(tr('Первая запись появится через неделю.','First entry after a week.'),l,458,21,dim) end
   for i,v in ipairs(c.ledger) do
    local yy=399+35*i
    text(v[1],l,yy,20,dim)
    for j,n in ipairs({v[2]+v[4],v[3],v[5]}) do text(math.abs(n)>=100000 and compact(n) or string.format('%.2f',n),l+({186,320,480})[j],yy,21,({teal,rose,cream})[j],1) end
   end
   button('ideas','Записная книжка  ·  F9',l,707,480)
  elseif index==5 then
   text(tr('ОТ ХОЗЯЙКИ МАНСАРДЫ','FROM YOUR LANDLADY'),l,288,18,gold)
   local lines=tr({'Добро пожаловать! Ключ от двери','оставила на столе. Плату за жильё беру','раз в неделю.','', 'Если задержитесь с оплатой,','лучше предупредите заранее.'},
    {'Welcome! I left the key on the desk.','I collect the rent once a week.','','If you expect to pay late, please','let me know in advance.'})
   for i,v in ipairs(lines) do text(v,l,309+i*36,font(23):getWidth(v)>480 and 21 or 23,cream) end
   rect(edge,l,580,480,1)
   row(tr('Ближайшая плата за жильё','Next rent payment'),money(b.rent),620)
   button('budget',tr('Открыть бюджет','View budget'),l,690,480)
  else
   button('save',tr('Сохранить игру','Save game'),l,277,480)
   button('lang',tr('Язык   /   Русский','Language   /   English'),l,339,243)
   local enabled=(s and s.sound or 1)>0
   button('sound',tr('Звук','Sound')..'   /   '..(enabled and tr('Вкл.','On') or tr('Выкл.','Off'))..'    M',l+252,339,228,enabled)
   text(tr('ШРИФТ ИНТЕРФЕЙСА','DISPLAY FONT'),l,414,17,gold)
   for j,name in ipairs({'Cambria','Georgia','Constantia'}) do
    button('face'..j,name,l+(j-1)*162,434,156,S.face==j,j)
   end
   row(tr('Пауза','Pause'),tr('Пробел','Space'),510)
   row(tr('Пройти неделю','Advance one week'),'N',547)
   row(tr('Камера','Camera'),'A   /   D',584)
   row(tr('Скрыть интерфейс','Hide HUD'),'H',621)
   text(tr('Alt   Подсказки       ПКМ   Быстрое меню','Alt   Labels       Right click   Quick menu'),l,659,19,dim)
   button('reset',tr('Новая карьера','Start over'),l,690,480)
  end
 end
 local msg=S.message and love.timer.getTime()<S.untilTime and message(S.message,c)
 if S.locked then msg=tr('Файл повреждён. Запись отключена.','Damaged save. Saving disabled.')
 elseif c.day>=S.sim.limit then msg=message('end',c) end
 if S.panel=='wheel' then radial(titles)
 elseif hint then tooltip(hint,hx,79) end
 if S.panel~='wheel' and tip then tooltip(tip,tx,792) elseif msg and S.panel~='wheel' then
  local yy=math.floor(759+math.max(0,(S.untilTime or 0)-love.timer.getTime()-2.4)*60)
  local width=math.max(522,font(20):getWidth(msg)+48)
  plate(836-width/2,yy,width,54) text(msg,836,yy+26,20,gold,.5)
 end
 g.pop()
end
return M
