local g=love.graphics
local icon=require 'ornaments'
local model=require 'sim.notebook'
local gold,pale,ink=0xe4a25c,0xffe0a2,0x15162b
return function(ui,art)
 local r,t,area,plate=ui.rect,ui.text,ui.area,ui.plate
 local function frame(x,y,w,h,base,trim)
  r(0x060917,x+6,y+10,w-8,h-3,.75)
  r(base,x+6,y,w-12,h)
  r(base,x,y+6,w,h-12)
  for i=0,1 do
   r(trim,x+8,y+i*(h-3),w-16,3)
   r(trim,x+i*(w-3),y+8,3,h-16)
   r(0x885539,x+14,y+6+i*(h-14),w-28,2)
   for j=0,1 do
    g.push() g.translate(x+i*w,y+j*h) g.scale(1-2*i,1-2*j)
    r(trim,3,3,9,5) r(trim,3,4,5,8) r(pale,9,9,4,4)
    g.pop()
   end
  end
 end
 local function action(id,label,x,y,w,h,size,primary)
  local hot=area(id,x,y,w,h)
  frame(x,y,w,h,primary and (hot and 0x943945 or 0x702638) or hot and 0x573643 or 0x302332,hot and pale or gold)
  t(label,x+w/2,y+h/2-1,size,hot and 0xffffff or pale,.5)
 end
 local function back()
  r(0x1b233c,10,10,220,300)
  for i=0,1 do
   for j=0,1 do
    g.push() g.translate(120,160) g.scale(1-2*i,1-2*j)
    for k=0,30 do
     r(0xaf744b,k*3,k*4-120,4,5)
     if k<27 then r(0x704538,k*3,k*4-106,3,4) end
    end
    for k=0,8 do
     r(gold,86-4*k,-126,4,3)
     r(gold,86,-126+4*k,3,4)
     r(0xa66a46,82-3*k,-94-3*k,4,4)
    end
    for k=0,5 do
     r(0x976040,14+k*9,-127,4,4)
     r(0x976040,94,-12-k*11,4,4)
    end
    r(gold,0,-126,6,12) r(gold,5,-122,5,5)
    r(pale,0,-123,3,6)
    g.pop()
   end
  end
  t('?',120,153,102,gold,.5)
 end
 local function volume(id,x,s,center,alpha)
  local y=376-160*s
  local hot=area('pack'..id,x-122*s,y,244*s,320*s)
  g.push() g.translate(x-120*s,y-(hot and not center and 6 or 0)) g.scale(s)
  if center then
   for i=16,2,-2 do r(0xff9618,-i,-i,240+i*2,320+i*2,.06) end
  end
  r(0x100f20,-14,16,30,294)
  r(0x754433,-11,20,17,284)
  r(0xb16f42,-9,24,4,276)
  for _,a in ipairs({32,64,254,286}) do r(gold,-14,a,24,7) r(pale,-10,a,10,3) end
  frame(0,0,240,320,0x392439,center and 0xffed92 or hot and pale or gold)
  if model.available(id) then
   art(id,9,10,222,248)
   frame(6,249,228,64,0x2c2031,center and pale or gold)
   t(ui.genres[id],120,280,32,pale,.5)
  else back() end
  if center then
   for _,i in ipairs({0,1}) do
    r(0xffae28,8,-3+i*324,224,3)
    r(0xffae28,-3+i*244,8,3,304)
   end
  end
  if alpha<1 then r(ink,-14,0,256,320,1-alpha) end
  g.pop()
 end
 local descriptions={'За перевалом спит дракон. В столице об этом уже забыли.',
  'Часы на вокзале спешат на минуту. Этой минуты хватило для алиби.'}
 return function(b,c,insp,cap)
  frame(194,111,1284,737,ink,gold)
  r(0x754644,204,183,1264,3)
  frame(250,84,424,91,0x302332,gold)
  icon(7,269,100,59) t('Новая идея',347,128,47,pale)
  action('records','Записная книжка',1080,121,293,54,27)
  action('close','×',1396,121,57,54,37)
  local shift=b.shift or 0
  for k=-3,3 do
   local d=k+shift
   local a=math.abs(d)
   if a<2.5 then
    local scale=1-.165*a
    local x=836+d*(273-25*a)
    volume(model.wrap(b.genre+k),x,scale,k==0,math.min(1,(2.5-a)*2))
   end
  end
  action('prev','‹',217,338,57,80,54)
  action('next','›',1398,338,57,80,54)
  frame(235,567,1202,163,0xedbe88,0xad6c42)
  r(0xf6cd99,249,582,1174,131)
  r(0xbb815a,399,591,2,113)
  local id=b.genre
  local known=model.available(id)
  if known then
   local dark=0x422937
   g.push() g.translate(265,592)
   if id==1 then
    for i=0,5 do r(dark,4+i*6,102-i*4,99-i*12,5) end
    r(dark,23,69,64,22)
    for _,p in ipairs({{15,51},{43,22},{71,46}}) do
     local x,y=p[1],p[2]
     r(dark,x,y,19,92-y)
     for j=0,6 do r(dark,x-3+2*j,y-4*j,25-j*4,4) end
     r(0xf6cd99,x+8,y+10,4,10)
    end
    r(0xf6cd99,48,77,10,15)
   else
    for j=0,6 do r(dark,59+j*5,61+j*5,12,12) end
    for j=-30,30,3 do
     local w=math.floor(math.sqrt(31*31-j*j)/3)*3
     r(dark,43-w,41+j,w*2,3)
     if math.abs(j)<24 then
      w=math.floor(math.sqrt(24*24-j*j)/3)*3
      r(0xf6cd99,43-w,41+j,w*2,3)
     end
    end
   end
   g.pop()
   t(ui.genres[id],430,617,38,0x302032)
   t(descriptions[id],430,675,26,0x382535)
  else
   t('?',320,643,76,0x744831,.5)
   t('Жанр закрыт',430,645,35,0x382535)
  end
  icon(7,250,759,58) t('Вдохновение',314,790,29,pale)
  plate(523,765,372,50)
  local w=math.floor(math.min(1,math.max(0,c.insp/cap))*350)
  r(0x574292,534,775,w,30) r(0x9075d0,534,775,w,5)
  t(insp,709,789,26,0xffeed6,.5)
  local cost=known and model.cost(c,id)
  if cost and c.insp>=cost then
   action('generate','Создать идею          −'..cost,962,755,463,69,32,true)
   icon(7,1262,769,39)
  else
   plate(962,755,463,69)
   if cost then
   t('Создать идею          −'..cost,1193,789,32,0xb2a8a6,.5)
   icon(7,1262,769,39)
  else t('Жанр закрыт',1193,789,26,0xb2a8a6,.5) end
  end
  local warning=b.error
  if not warning and c.genre and c.genre~='fantasy' and c.genre~='detective' then
   warning='Для первого жанра пока нет пакета E2. Профиль останется прежним.'
  end
  if warning then plate(300,858,1072,50) t(warning,836,882,22,0xffb3a6,.5) end
 end
end
