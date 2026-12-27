-- Встраиваемый экран. Хозяин передаёт координаты уже в пространстве
-- 1672×941. Ничего не подписываем на love.* и не управляем окном.
-- Экран владеет только своей сессией, временем показа и камерой.
local C=require 'camera'
local Core,Book=require 'core',require 'book'
local A,D,F=require 'paint',require 'tabletop',require 'pieces'
local Scene=require 'landscape.scene'
local Tokens=require 'landscape.tokens'
local g=love.graphics
local r,l,o,t=A.rect,A.line,A.oval,A.txt
local M={}
local gold,white,ink,red,muted=0xf2b964,0xffeaca,0x382c29,0x9f3227,0x765d47
local errors={terrain='Ищи сухой участок в четырёх шагах от дороги.',creative='Склеп откроется при Креативности 35.',anchors='Сначала выбери зов. Флажки укажут дорогу после него.',
 locked='Эта страница уже написана.',blocked='Так Эдвину придётся идти по кругу.',
 limit='Больше флажков нет. Сними прежний.',unique='Вера уже на карте.',
 stock='Места закончились. Сними одно впереди.',occupied='Здесь уже стоит главное место.',
 empty='Здесь пока пусто.'}
local function reset(v)
 v.loading=false
 local map=v.map
 v.s=Core.new(v.input,v.p,map.world)
 v.time=0 v.progress=0 v.speed=1 v.pause=false v.page=nil
 v.mx=-1 v.my=-1 v.buttons={} v.reminded={} v.message=nil
 v.pick=nil v.drag=nil v.valid=nil v.scroll=0 v.maximum=0
 v.note='Уже собрался в путь? А что его гонит из дома?'
 v.dir=1 v.last=nil v.leg=nil
 C.load(v) D.sync(v)
end
local function request(v)
 v.editSeed=nil v.page=nil v.pick=nil v.drag=nil v.buttons={}
 if v.map.world and v.map.seed==v.input.seed then reset(v)
 else v.loading=true v.map.pending=v.input.seed end
end
function M.open(input,p)
 local v={input=Core.copy(input),p=p or require 'fantasy.prose',buttons={},time=0,
   mx=-1,my=-1,map=Scene.open(input.seed),loading=true,tokens=Tokens.new()}
 D.load(v)
 return v
end
function M.close(v)
 local result=v.s and v.s.result
 D.close(v) Scene.close(v.map) Tokens.close(v.tokens)
 return result
end
local function over(v,x,y,w,h) return v.mx>=x and v.mx<x+w and v.my>=y and v.my<y+h end
local function zone(v,id,x,y,w,h)
 v.buttons[#v.buttons+1]={id=id,x=x,y=y,w=w,h=h}
 return over(v,x,y,w,h)
end
local function hit(v)
 for i=#v.buttons,1,-1 do
  local b=v.buttons[i]
  if over(v,b.x,b.y,b.w,b.h) then return b.id end
 end
end
local function button(v,id,label,x,y,w,h,on)
 local hot=zone(v,id,x,y,w,h)
 A.plate(x,y,w,h,hot,on)
 t(label,x+w/2,y+h/2,22,hot and 0xffffff or white,.5,'heavy')
end
-- Каждое замечание показывается лишь раз. Новая фраза остаётся на полях,
-- чтобы при ускорении её можно было прочитать на паузе.
local function remark(v,a)
 local s=v.s
 local counts,danger,total={},0,0
 for _,k in pairs(s.places) do
  counts[k]=(counts[k] or 0)+1
  if v.p.places[k].enemy and k~='lair' then danger=danger+1 end
  total=total+1
 end
 local why=s.fallen and 'lost' or danger>=3 and not counts.inn and not counts.medic and 'hard'
  or (counts.raid or 0)>1 and 'same'
  or a.kind=='medic' and 'care' or a.op=='flag' and 'flag' or a.kind=='ally' and 'ally'
  or a.kind=='medic' and not danger and 'close'
  or total>=6 and danger==0 and 'quiet' or total>9 and 'plain' or total>=7 and not counts.ally and 'alone'
 for _,pair in ipairs(v.p.remarks) do
  if pair[1]==why and not v.reminded[why] then v.note=pair[2] v.reminded[why]=true return end
 end
 if total==3 and Core.ready(s) and not v.reminded.start then
  v.reminded.start=true v.note='А между первой и последней страницей что будет?'
 end
end
local function refresh(v)
 v.progress=0 v.last=nil v.leg=nil D.sync(v)
 if v.s.state=='done' then v.page='book' v.scroll=0 end
end
local function act(v,a)
 local s=v.s
 local previous=s.plan
 local ok,why=Core.apply(s,a)
 if not ok then v.message=errors[why] or why v.untilTime=v.time+3 return false end
 v.message=nil D.sync(v)
 if a.op=='start' then
  v.pick=nil v.valid=nil refresh(v)
  local x,y=D.hero(v) C.find(v,x,y,true)
 elseif s.state=='think' and (previous.next~=s.plan.next or previous.reason~=s.plan.reason) then
  -- Отдадим игроку полное время на прочтение новой, уже изменившейся мысли.
  v.progress=0
 end
 remark(v,a)
 return true
end
local function place(v,k,n)
 local op=k=='flag' and 'flag' or k=='erase' and 'remove' or 'put'
 if act(v,{op=op,node=n,kind=k}) then v.pick=nil end
end
-- Тонкая верхняя панель оставляет карте прямоугольник 16:9.
-- Дом и логово несъёмные. На полке два зова, шесть мест и инструменты.
local function controls(v)
 local s=v.s
 r(0x0c1122,0,0,1344,64)
 t('Кэмпбелл',24,30,27,gold,0,'book')
 t('Зерно '..s.input.seed,184,32,19,white)
 if s.state=='build' then
  button(v,'config','Автор',325,8,125,46)
  button(v,'start',s.call and 'Пуск' or 'Выбери зов',470,8,188,46,Core.ready(s))
 elseif s.state=='done' then button(v,'book','Читать книгу',350,8,222,46,true)
 else
  t('Эдвин',324,32,20,white)
  r(0x342333,398,24,114,16,3) r(0x61bf97,399,25,112*s.hp/v.p.max,14,3)
  t(s.hp,523,32,19,white)
  button(v,'pause',v.pause and 'Дальше' or 'Пауза',568,8,120,46,v.pause)
  for j,k in ipairs{'one','two','four'} do
   local speed=2^(j-1)
   button(v,k,'×'..speed,694+(j-1)*62,8,58,46,v.speed==speed)
  end
 end
 button(v,'center','Герой',894,8,102,46,v.cam.follow)
 button(v,'zoom','Обзор',1006,8,105,46,v.cam.tz==1)
 button(v,'paper','PAPER',1122,8,114,46,v.map.paper)
 button(v,'plus','+',1247,8,74,46)
 A.plate(12,822,1320,110)
 if s.state=='done' then button(v,'new','Новая идея',483,850,318,52,true) return end
 local returning=s.state=='return'
 local order=returning and v.p.endings or v.p.order
 local dx=returning and 146 or 130
 for i,k in ipairs(order) do
  local x=22+dx*(i-1)
  local spec=v.p.places[k]
  local rare=(spec.unlock or 1)>s.input.skills.creative
  local disabled=rare or spec.role and s.state~='build' or k=='ally' and s.met or k=='flag' and s.limit==0
  local hot=zone(v,disabled and 'disabled' or 'piece:'..k,x,826,dx-2,100)
  local on=v.pick==k or returning and s.ending==k
  if on or (hot and not disabled) then r(on and 0x713d31 or 0x384056,x+2,829,dx-6,93,5) end
  if not returning and (i==3 or i==9) then l(0x826844,1,x-1,835,x-1,918) end
  g.setColor(1,1,1,disabled and .38 or 1)
  Tokens.draw(v.tokens,k,x+dx/2,899,hot and 1.04 or .92,v.time)
  t(spec.label,x+dx/2,910,17,disabled and 0x998b81 or white,.5,'ui')
  if hot then v.hint=spec.label..'  ·  '..(rare and errors.creative or spec.tip) end
 end
 if returning then
  t('Что ждёт Эдвина дома?',503,857,26,gold,0,'bold')
  t('Выбери до возвращения. Смысл подскажет его путь.',503,898,22,white)
 end
end
-- Указатель лежит на пересечении луча от центра поля с внутренней
-- рамкой видимой части. От кнопок и полки оставляем отступ под иконку.
local function pointers(v)
 local function show(id,k,x,y)
  if not x then return end
  local ax,ay=C.pos(v,x,y)
  local h=812
  if ax>18 and ax<C.width-18 and ay>64 and ay<h-15 then return end
  local cx,cy=C.cx,h*.5
  local dx,dy=ax-cx,ay-cy
  local t=math.min((cx-45)/math.max(.01,math.abs(dx)),(cy-(dy<0 and 112 or 44))/math.max(.01,math.abs(dy)))
  local u,w=cx+t*dx,cy+t*dy
  local hot=zone(v,id,u-35,w-35,70,70)
  o(0x140f26,u,w,33,33,.91)
  A.c(hot and 0xfff0ad or gold) g.setLineWidth(2) g.circle('line',u,w,32)
  g.push() g.translate(u,w) g.rotate(math.atan2(dy,dx)) A.poly(gold,29,-10,43,0,29,10) g.pop()
  g.push() g.translate(u,w+20) g.scale(.59) F.icon(k,0,0) g.pop()
 end
 local n=v.s.board.cells[v.s.boss]
 if n and not (v.s.fight and v.s.at==v.s.boss) then show('boss','lair',n.px,n.py-25) end
 show('center',v.s.fight and 'raid' or 'knight',D.hero(v))
end
-- Живая и целевая линии в одном масштабе. В книге — вся история.
local function tension(v,x,y,w,h)
 local s=v.s
 local goal=v.p.calls[s.quest].line
 t('Напряжение',x,y-17,18,gold)
 t('цель  · · ·',x+w,y-17,16,white,1)
 for i=0,99,2 do
  l(0xe3c99b,1.6,x+i*w/100,y+h*(1-Book.sample(goal,i/100)/100),x+(i+1)*w/100,y+h*(1-Book.sample(goal,(i+1)/100)/100))
 end
 local prev
 for i,a in ipairs(s.curve) do
  local px=x+w*(s.victory and .89 or 1)*(i-1)/math.max(1,#s.curve-1)
  local py=y+h*(1-a.value/100)
  if prev then l(0x70dfbe,2.6,prev.x,prev.y,px,py) end
  o(0x98ffdd,px,py,3,3)
  prev={x=px,y=py}
 end
 if s.victory and prev then l(0x70dfbe,2.6,prev.x,prev.y,x+w,y+h*.75) end
end
local function paper(x,y,w,h)
 r(0x130f18,x-5,y+9,w+12,h,5,.66)
 r(0xbd9160,x-4,y+5,w+4,h,3)
 r(0xe3be87,x+3,y+2,w,h+1)
 r(0xf1d8a7,x,y,w,h,2)
 for i=0,12 do r(0xffedc3,x+i*3,y+i*4,w-i*6,h-i*8,nil,.063) end
 l(0xb88e5c,1,x+12,y+14,x+w-12,y+14,x+w-12,y+h-14,x+12,y+h-14,x+12,y+14)
end
local function manuscript(v)
 local s=v.s
 local x=1352
 local ink,muted=0xffeaca,0xb7c1d5
 r(0x171628,x-8,0,330,941)
 A.plate(x,16,305,910)
 A.poly(0x9e342c,x+245,10,x+274,10,x+274,76,x+260,64,x+245,76)
 t('РУКОПИСЬ   /   '..string.format('%02d',#s.chapters),x+23,58,17,muted,0,'heavy')
 local call=s.quest or s.places[s.call]
 local q=call and v.p.calls[call]
 t(q and q.title or 'Без названия',x+21,108,32,ink,0,'book')
 t(q and q.goal or 'Фэнтези   ·   Рыцарь Эдвин',x+22,149,19,muted,0,'italic')
 l(0x735438,1,x+20,179,x+284,179)
 if s.state=='build' then
  local anchors={{s.home,'Дом героя'},{s.call,'Зов в дорогу'},{s.boss,'Логово князя'}}
  for i,a in ipairs(anchors) do
   local y=201+49*(i-1)
   o(a[1] and 0x245353 or 0x8f6642,x+38,y+15,13,13)
   if a[1] then l(0x97f1cb,3,x+31,y+14,x+36,y+20,x+46,y+8) else t(i,x+38,y+15,19,white,.5,'heavy') end
   t(i==1 and ('Дом · '..s.names[s.home]) or a[1] and v.p.places[s.places[a[1]]].label or a[2],x+67,y+14,22,ink)
  end
  l(0x584351,1,x+20,360,x+284,360)
  A.wrap(s.call and 'Флажки задают путь после зова. Пока Эдвин идёт, впереди можно всё менять.' or
   'Перетащи похищение или пожар на карту. Без зова Эдвин останется дома.',x+24,386,258,20,ink)
  A.wrap('Колесо — масштаб\nWASD или мышь — сдвиг\nПробел — к герою\nP — бумажная карта',x+24,534,262,18,muted,'ui')
 else
  local y=198
  for i=#s.chapters,1,-1 do
   local ch=s.chapters[i]
   local _,a=A.font(18,'bold'):getWrap(ch.title,260)
   local _,b=A.font(18):getWrap(ch.text,260)
   if y+#a*23+#b*23+12>505 and i~=#s.chapters then break end
   y=y+A.wrap(ch.title,x+22,y,260,18,ink,'bold')+7
   y=y+A.wrap(ch.text,x+22,y,260,18,ink)+20
  end
 end
 if s.quest then tension(v,x+24,552,257,70) end
 g.push() g.translate(x+152,710) g.rotate(-.029)
 r(0x070b18,-131,-52,273,127) r(0xa77d57,-135,-58,277,127)
 r(0xf4d698,-137,-62,277,127)
 for i=1,3 do r(0xc59877,-130,-28+i*24,262,1,0,.56) end
 r(0xbd8462,-119,-62,1,127)
 o(0x713f37,6,-48,9,6) o(0xab3530,3,-53,8,8) o(0xff9368,1,-56,3,3)
 A.wrap(v.note,-110,-33,239,18,red,'red')
 g.pop()
 t('Мест '..s.used..' / '..v.p.budget,x+22,809,18,ink,0,'heavy')
 t('Флажки '..(#s.flags+s.spent)..' / '..s.limit,x+151,809,18,ink,0,'heavy')
 button(v,'journal','Журнал',x+20,850,127,46)
 button(v,'book','Главы',x+155,850,127,46)
end
local function setup(v)
 r(0x0b101c,0,0,1672,941,nil,.52)
 local ink,muted,red=white,0xb7c1d5,gold
 A.plate(442,67,788,805)
 l(0x695137,1,472,311,1198,311)
 l(0x695137,1,472,651,1198,651)
 t('Новая идея',836,133,45,gold,.5,'book')
 g.push() g.translate(578,279) g.scale(1.66) F.icon('knight',0,0) g.pop()
 t('Рыцарь Эдвин',655,207,29,ink,0,'bold')
 A.wrap('Помогает тем, кто в беде. Щадит побеждённых. Если указать путь флажками, пройдёт их по порядку.',655,235,482,22,muted)
 for i,k in ipairs(v.p.skills) do
  local y=310+i*62
  local n=v.input.skills[k[1]]
  t(k[2],506,y,24,ink)
  r(0x393850,723,y-4,370,8,0)
  local w=370*(n-1)/99
  r(red,723,y-4,w,8,4) o(red,723+w,y,10,10)
  t(n,1160,y,22,red,1,'bold')
  local reason=({'Склеп от 35','Флажков '..math.floor((n+10)/20),'Доверие от 40','Слово вместо меча','Голос рассказчика'})[i]
  t(reason,506,y+21,15,muted,0,'ui')
  zone(v,'skill:'..k[1],707,y-22,403,44)
 end
 t('Зерно',506,691,24,ink)
 button(v,'less','−',719,670,51,44)
 button(v,'more','+',1048,670,51,44)
 zone(v,'seed',775,668,267,46)
 t((v.editSeed or tostring(v.input.seed))..(v.editSeed and '|' or ''),906,693,26,red,.5,'bold')
 button(v,'create','Разложить карту',644,762,388,63,true)
end
local function reader(v)
 local s=v.s
 local log=v.page=='journal'
 r(0x0a0d18,0,0,1672,941,nil,.72)
 local ink,muted,red=white,0xb7c1d5,gold
 A.plate(125,38,1421,850)
 local q=v.p.calls[s.quest or s.places[s.call]]
 if not log then
  paper(154,62,935,800)
  -- Поля тетради и тень от корешка. Оценка остаётся справа,
  -- а прокручивается только написанное на листе.
  for j=1,14 do r(0x673d29,155+j*1.4,63,2,798,nil,.11-j*.006) end
  r(0xb26f46,203,166,1,652,nil,.45)
  t((q and q.title or 'Чистый лист'),211,109,41,0x6b3425,0,'book')
  t('Зерно '..s.input.seed,1040,114,20,0x80532f,1,'italic')
 end
 if log then t(log and 'Журнал пути' or (q and q.title or 'Чистый лист'),175,108,42,red,0,'book') end
 button(v,'switch',log and 'Главы' or 'Журнал',1110,78,164,52)
 button(v,'close','К карте',1290,78,192,52)
 l(0xba9268,2,170,153,1496,153)
 local X,Y=g.transformPoint(162,167)
 local H,W=g.transformPoint(log and 1498 or 1090,817)
 g.push('all') g.intersectScissor(X,Y,H-X,W-Y)
 local y=177-v.scroll
 if log then
  for _,e in ipairs(s.log) do
   local enemy=v.p.enemies[e.actor]
   local who=enemy and enemy.name or v.p.nick[e.actor]
   local target=v.p.enemies[e.target]
   local detail=e.location or e.reason and v.p.thought(e) or e.tool and (v.p.moves[e.tool] or enemy and enemy.weapon)
    or e.price and (e.price=='sword' and 'Меч' or 'Щит')
    or e.kind and v.p.places[e.kind] and v.p.places[e.kind].label or e.result or ''
   t(e.id,185,y+16,16,red,0,'heavy')
   t('№'..e.node..'  ·  '..e.tick,241,y+16,16,muted)
   t(who,330,y+16,17,ink) t(v.p.action[e.action],497,y+16,18,ink,0,'bold')
   t(detail,648,y+16,14,ink)
   t(target and target.name or v.p.nick[e.target] or (e.target and '№'..e.target or ''),1007,y+16,16,muted)
   t(e.damage>0 and '−'..e.damage or e.heal and '+'..e.heal or '',1160,y+16,17,red)
   t('♥ '..e.hp..(e.enemyHp and ' / '..e.enemyHp or '')..(e.wound and '   рана' or ''),1212,y+16,16,ink,0,'ui')
   t(e.cause and '← '..e.cause or '',1420,y+16,16,muted,0,'ui')
   y=y+34
  end
 else
  for _,c in ipairs(s.chapters) do
   y=y+A.wrap(c.title,221,y,827,25,0x842f20,'book')+8
   y=y+A.wrap(c.text,221,y,827,23,0x312426)+26
  end
 end
 g.pop()
 v.maximum=math.max(0,y+v.scroll-807)
 if v.maximum>0 then
  local x=log and 1505 or 1060
  r(0xc39760,x,172,4,640)
  r(log and red or 0x9b3c27,x-2,172+v.scroll/v.maximum*555,8,85,4)
 end
 if not log then
  local b=s.result and s.result.breakdown
  if b then
   t(s.victory and 'Возвращение' or 'Трагедия',1144,197,26,red,0,'italic')
   t(b.total..' / 100',1144,267,47,ink,0,'bold')
   for i,z in ipairs{{'Ритм',b.rhythm},{'Цена',b.price},{'Последствия',b.echo},{'Повторы',-b.repeats},{'Обрыв или скука',-b.shortcut},{'Фальшивый финал',-b.ending}} do
    t(z[1],1144,300+i*43,21,muted) t(z[2]==0 and '0' or z[2],1470,300+i*43,22,ink,1,'bold')
   end
   tension(v,1143,602,320,52)
   paper(1120,668,380,72)
   A.wrap(b.repeats>0 and 'Одна и та же беда пугает всё меньше.' or b.price>=25 and 'За такое приключение пришлось дорого заплатить.' or 'Мог бы и сильнее помучить рыцаря.',1144,680,332,17,0x9f3227,'red')
   button(v,'new','Новая идея',1141,755,333,58,true)
  else t('Работа ещё идёт',1150,234,25,muted,0,'italic') end
 end
 t('Листай колёсиком или стрелками',210,833,17,log and muted or 0x704932,0,'italic')
end
-- Всплывающая мысль и подписи ударов получают только готовые события.
local function annotations(v)
 local s=v.s
 local px,py=D.hero(v)
 if px then
  local x,y=D.pos(v,px,py)
  if x>0 and x<C.width and y>64 and y<820 and (s.state=='think' or s.state=='battle' or s.state=='return' and s.reverse<=4) then
   local str
   if s.state=='think' then str=v.p.thought(s.plan)
   elseif s.state=='return' then str='Домой. Кто там меня ждёт?'
   else
    local e=s.log[#s.log]
    str=s.tick==0 and 'Я выйду первым!' or e.action=='hurt' and 'Ранен!' or 'Держусь!'
    local damage=0
    for i=#s.log,1,-1 do
     local u=s.log[i]
     if u.tick~=s.tick or u.action=='enter' then break end
     if u.action=='death' then str='Вера погибла, прикрыв Эдвина' break
     elseif u.action=='cover' and u.target==v.p.hero then str='Вера прикрыла!' break
     elseif u.action=='strike' and u.actor==v.p.hero and e.action~='hurt' then
      str=v.p.moves[u.tool]..'  −'..u.damage..'   /   ответ  −'..damage
     elseif u.action=='strike' then damage=u.damage end
    end
   end
   local width=math.min(350,A.font(20):getWidth(str)+36)
   local _,lines=A.font(20):getWrap(str,width-24)
   local h=24+#lines*24
   local ax=math.max(12,math.min(1338-width,x-width/2))
   local ay=math.max(75,y-(s.fight and 118 or 101)*v.cam.z*C.unit-h)
   A.plate(ax,ay,width,h)
   local cx=math.max(ax+18,math.min(ax+width-18,x))
   A.poly(0xd6ac71,cx-10,ay+h-2,cx,ay+h+11,cx+10,ay+h-2)
   A.wrap(str,ax+12,ay+10,width-24,20,white,nil,'center')
  end
 end
 if v.hover and not v.drag then
  local k=s.places[v.hover]
  if k then v.hint=v.p.places[k].label..'  ·  '..v.p.places[k].tip
  elseif s.names[v.hover] then v.hint=s.names[v.hover]..'  ·  Здесь можно поставить событие' end
 end
 if v.pick and not v.hint then v.hint=v.p.places[v.pick].label..'  ·  Выбери светлый участок' end
 local hint=v.message or v.hint
 if hint then
  local w=math.min(1135,A.font(18,'ui'):getWidth(hint)+42)
  local top=767
  r(0x191723,676-w/2,top,w,39,6,.96) t(hint,676,top+20,18,v.message and 0xff9e80 or white,.5,'ui')
 end
 if v.drag and v.drag.kind=='piece' then g.setColor(1,1,1,.87) Tokens.draw(v.tokens,v.pick,v.mx,v.my,1.05,v.time) end
end
function M.draw(v)
 if v.loading then
  r(0x101528,0,0,1672,941)
  t('Разворачиваю карту',836,450,36,gold,.5)
  t('Зерно '..v.input.seed..string.rep('.',1+math.floor(v.time*2)%3),836,506,22,white,.5)
  return
 end
 g.push('all')
 v.buttons={} v.hint=nil
 D.draw(v)
 manuscript(v) controls(v)

 pointers(v) annotations(v)
 if v.page then
  v.buttons={}
  if v.page=='setup' then setup(v) else reader(v) end
 end
 g.pop()
end
local function clamp(n,lo,hi) return math.max(lo,math.min(hi,n)) end
local function slider(v,key,x)
 v.input.skills[key]=1+math.floor(.5+99*clamp((x-723)/370,0,1))
end
local function command(v,id)
 if id=='start' then
  if not Core.ready(v.s) then v.message='Перетащи похищение или пожар на карту.' v.untilTime=v.time+3
  else act(v,{op='start'}) end
 elseif id=='pause' then v.pause=not v.pause
 elseif id=='one' then v.speed=1
 elseif id=='two' then v.speed=2
 elseif id=='paper' then v.map.paper=not v.map.paper
 elseif id=='four' then v.speed=4
 elseif id=='plus' then C.wheel(v,1.18)
 elseif id=='minus' then C.wheel(v,1/1.18)
 elseif id=='zoom' then C.overview(v)
 elseif id=='center' then
  local a,b=D.hero(v)
  if a then C.find(v,a,b,true) end
 elseif id=='boss' and v.s.boss then
  local n=v.s.board.cells[v.s.boss] C.find(v,n.px,n.py-10,false)
 elseif id=='new' or id=='config' then
  if id=='new' then v.input.seed=(v.input.seed+1)%4294967296 end
  v.page='setup' v.pick=nil v.editSeed=nil
 elseif id=='more' or id=='less' then
  v.input.seed=clamp(v.input.seed+(id=='more' and 1 or -1),0,4294967295)
  v.editSeed=nil
 elseif id=='seed' then v.editSeed=''
 elseif id=='create' then
  if v.editSeed and tonumber(v.editSeed) then v.input.seed=tonumber(v.editSeed) end
  request(v)
 elseif id=='book' or id=='journal' then v.page=id v.scroll=0
 elseif id=='switch' then v.page=v.page=='book' and 'journal' or 'book' v.scroll=0
 elseif id=='close' then v.page=nil end
end
-- Отпускание клавиши обрабатываем даже при открытом журнале. Так после
-- потери фокуса камера не едет сама. Долгое нажатие не зависит от повтора ОС.
function M.input(v,kind,x,y,key)
 if v.loading then return end
 local c=v.cam
 if kind=='blur' then c.keys={} c.edge=false v.drag=nil return end
 if kind=='keyUp' then c.keys[key]=nil return end
 if kind=='key' then
  if v.page=='setup' and v.editSeed and key:match('^%d$') then
   if tonumber(v.editSeed..key)<=4294967295 and #v.editSeed<10 then v.editSeed=v.editSeed..key end
  elseif v.page=='setup' and key=='backspace' and v.editSeed then v.editSeed=v.editSeed:sub(1,-2)
  elseif key=='escape' then
   if not v.page and not v.pick and not v.drag then v.closed=true end
   if v.page=='setup' then v.input=Core.copy(v.s.input) end
   v.pick=nil v.drag=nil v.page=nil v.valid=nil
  elseif key=='return' and v.page=='setup' then command(v,'create')
  elseif v.page and (key=='up' or key=='down') then M.input(v,'wheel',0,0,key=='up' and 1 or -1)
  elseif not v.page then
   if key=='home' then command(v,'zoom')
   elseif key=='space' then command(v,'center')
   elseif key=='p' then command(v,'paper')
   elseif key=='pause' then command(v,'pause')
   elseif key=='j' then command(v,'journal')
   else c.keys[key]=true end
  end
  return
 end
 if kind=='wheel' then
  if v.page then v.scroll=clamp(v.scroll-key*82,0,v.maximum or 0)
  elseif x<C.width and y<C.height then C.wheel(v,1.16^key,x,y) end
  return
 end
 v.mx,v.my=x,y
 v.hover=not v.page and D.hit(v,x,y) or nil
 local drag=v.drag
 if kind=='move' then
  c.edge=not v.page
  if drag then
   if drag.kind=='pan' then
    C.pan(v,drag.x-x,drag.y-y)
    drag.x,drag.y=x,y
   elseif drag.kind=='skill' then slider(v,drag.key,x)
   elseif drag.kind=='piece' and y<C.height-48 then drag.entered=true end
  end
 elseif kind=='up' then
  if drag and drag.kind=='piece' and v.hover then place(v,v.pick,v.hover) end
  v.drag=nil
  if not v.pick then v.valid=nil end
 elseif kind=='down' then
  if not v.page and C.skip(v) then return end
  local id=hit(v)
  local blank=not id and not v.pick and not v.s.places[v.hover]
  if (key==2 or key==3 or blank) and not v.page and x<C.width and y<C.height then
   v.pick=nil v.drag={kind='pan',x=x,y=y}
   return
  end
  if key~=1 then return end
  if id then
   local k=id:match('^piece:(%w+)')
   local skill=id:match('^skill:(%w+)')
   if k then
    if v.s.state=='return' then act(v,{op='ending',kind=k})
    else
     v.pick=k v.drag={kind='piece'} v.valid={}
     local op=k=='flag' and 'flag' or k=='erase' and 'remove' or 'put'
     for _,n in ipairs(v.s.board.slots) do
      v.valid[n.id]=Core.apply(v.s,{op=op,node=n.id,kind=k},true)
     end
    end
   elseif skill then v.drag={kind='skill',key=skill} slider(v,skill,x)
   else command(v,id) end
  elseif v.hover and v.pick then place(v,v.pick,v.hover) end
 end
end
function M.update(v,dt)
 v.time=v.time+dt
 Scene.update(v.map,dt)
 if v.loading then
  if not v.map.thread and v.map.world and v.map.seed==v.input.seed then
   reset(v)
   if not v.started then v.started=true v.page=v.input.setup and 'setup' or nil end
  end
  return
 end
 if v.message and v.time>v.untilTime then v.message=nil end
 local s=v.s
 local big=s.fight and (s.fight.boss or s.hp<23)
 local tx,ty=D.hero(v)
 if s.fight then tx=tx+v.dir*5 end
 C.update(v,dt,tx,ty,big)
 if not v.page then v.hover=D.hit(v,v.mx,v.my) end
 if v.page or v.pause or v.drag or s.state=='build' or s.state=='done' then return end
 local sec=({think=2.45,walk=1,battle=big and .85 or .59,['return']=.49})[s.state]
 -- При ×4 всё равно оставляем время на прочтение мысли и решение дома.
 sec=sec/v.speed
 if s.state=='think' then sec=math.max(1.55,sec) end
 if s.state=='return' then sec=math.max(.23,sec) end
 v.progress=v.progress+dt/sec
 if v.progress>=1 then
  Core.step(s) refresh(v)
  if s.fallen then remark(v,{}) end
  if s.state=='return' or s.state=='done' then v.pick=nil v.valid=nil end
 end
end
return M
