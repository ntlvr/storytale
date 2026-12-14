-- Writer selection. Hover previews never commit a choice.
local g=love.graphics
local ink,gold,cream,dim,teal=0x101729,0xf2b964,0xffeaca,0xa3aec8,0x7cd6d1
local sim=require 'sim.career'
local craft={
 {'Умение найти необычную идею и увидеть','знакомую историю с новой стороны.'},
 {'Умение связать причины и последствия,','подвести читателя к развязке.'},
 {'Умение дать героям свои цели и характер,','чтобы читатель верил их поступкам.'},
 {'Умение передать характер героя в речи,','чтобы его узнавали с первой реплики.'},
 {'Умение подобрать точные слова и задать','ритм фразы — от погони до тихой сцены.'},
}
local stories={
 {'Магия меняет ход событий. Читатель ждёт,','что даже у чудес будут свои правила.'},
 {'В центре истории — расследование. Улики','дают читателю шанс опередить сыщика.'},
 {'Герой идёт к цели через череду испытаний.','Темп задают опасности и смелые решения.'},
 {'В центре истории — отношения двух людей.','Каждый выбор сближает их или отдаляет.'},
 {'Читатель чувствует угрозу раньше героя.','Страх растёт в ожидании худшего.'},
 {'Герой выбирает между тем, что ему дорого.','Главное — последствия этого выбора.'},
 {'Изобретение или открытие меняет мир.','Читатель видит, как меняется жизнь людей.'},
 {'Общество подчиняет себе личность. Герой','решает, чем готов заплатить за свободу.'},
}
local art,icons,fade,key
local function load()
 art=g.newImage('chapters.png')
 icons=g.newImage('symbols.png')
 art:setFilter('linear','linear')
 icons:setFilter('linear','linear')
 fade=g.newShader[[
  extern vec4 crop;
  vec4 effect(vec4 tint,Image img,vec2 uv,vec2 pixel){
   vec2 p=(uv-crop.xy)/crop.zw;
   float a=smoothstep(0.,.25,p.x)*(1.-smoothstep(.62,.95,p.y));
   return Texel(img,uv)*tint*vec4(1.,1.,1.,a*.74);
  }
 ]]
 key=g.newShader[[
  vec4 effect(vec4 tint,Image img,vec2 uv,vec2 pixel){
   vec4 c=Texel(img,uv);
   c.a*=smoothstep(.045,.16,max(max(c.r,c.g),c.b));
   return c*tint;
  }
 ]]
end
local quads={}
local function sprite(img,id,rows,x,y,w,h,alpha)
 local iw,ih=img:getDimensions()
 local col,row=(id-1)%4,math.floor((id-1)/4)
 local k=rows*100+id
 if not quads[k] then
  local pad=rows==2 and 7 or 4
  quads[k]=g.newQuad(col*iw/4+pad,row*ih/rows+pad,iw/4-2*pad,ih/rows-2*pad,iw,ih)
 end
 local q=quads[k]
 local u,v,a,b=q:getViewport()
 if rows==2 then
  fade:send('crop',{u/iw,v/ih,a/iw,b/ih})
  g.setShader(fade)
 else g.setShader(key) end
 g.setColor(1,1,1,alpha or 1)
 g.draw(img,q,x,y,0,w/a,h/b)
 g.setShader()
end
return function(ui)
 local text,rect,area=ui.text,ui.rect,ui.area
 local function rule(y)
  rect(0x434963,64,y,386,2)
  rect(0x434963,484,y,386,2)
  for i=-5,5 do rect(0x8587a0,461+math.abs(i),y+i,12-2*math.abs(i),1) end
 end
 local function scene(d,t,i)
  -- Ignore genres crossed in passing on the way to another control.
  if d.pending~=i then d.pending=i d.hoverAt=t end
  if i~=d.genre and t-d.hoverAt<.12 then i=d.genre end
  if d.shown~=i then
   d.last,d.shown,d.since=d.shown,i,t
  end
  local a=math.min(1,(t-d.since)*3.6)
  if d.last and a<1 then sprite(art,d.last,2,885,0,787,760,1-a*a) end
  sprite(art,i,2,885,0,787,760,d.last and a or 1)
  if i==4 then
   for j=1,90 do
    local y=(j*137+t*(300+j%4*50))%625
    local x=1036+(j*141-y*.18)%630
    for k=0,3 do rect(0xc4d6ff,math.floor(x)-k,math.floor(y)+k*4,1,4,.22) end
   end
  elseif i==6 then
   for j=1,36 do
    local y=(j*107-t*12)%445
    local x=1290+math.sin(t*.5+j*12)*(36+y*.22)
    rect(0xffdc8c,math.floor(x),math.floor(y),3,3,.24+.2*math.sin(t+j))
   end
  end
  -- Snow on the embankment, fireflies in the forest, distant stars in space.
  if i==1 or i==2 or i==7 then
   for j=1,64 do
    local snow=i==2
    local y=(j*173.21+(snow and t*(26+j%5*8) or 6*math.sin(t+j)))%620
    local x=1030+(j*259.61+math.sin(t*.7+j)*14)%640
    local opacity=(.4+.3*math.sin(j+t*1.8))*math.min(1,(620-y)/100)
    rect(i==1 and 0xffdc8c or 0xd6eaff,math.floor(x),math.floor(y),2+j%3,2+j%3,opacity)
   end
  end
  return i
 end
 local pen=require 'penname'
 local writer=require 'writer'
 local function portrait(x,y)
  g.push() g.translate(x,y) g.scale(6)
  local box=writer.box
  box(0xb68d5c,-.4,-.4,23,26)
  box(0x29385a,0,0,22,25)
  box(0x40577c,1,1,20,19)
  box(0x637ca1,1,1,20,7)
  box(0x283859,15,12,6,11)
  box(0xf1b979,2,13,1,2)
  box(0x1b2946,1,10,4,12)
  box(0x1b2946,1,17,20,7)
  box(0xbf754d,9,12,5,6)
  box(0xe2b48c,6,17,9,7)
  box(0xd6a180,4,19,13,6)
  box(0xffdfa7,7,16,7,2)
  box(0xffdfa7,14,18,2,3)
  box(0x73403c,7,18,2,7)
  box(0x502f38,6,20,1,5)
  box(0xf6cc99,16,21,2,4)
  writer.face(4,2,false)
  g.pop()
 end
 local function card(d)
  local name=d.name:match('^%s*(.-)%s*$')
  if name=='' then name='Аноним' end
  local x=978
  
  rect(0x635548,x,615,624,2)
  portrait(x,644)
  ui.signature(name,1141,662,460,cream,4)
  local short=pen.initial(name)
  text('20 лет   ·   Январь 1930',1141,703,22,dim)
  if short~='' then ui.signature(short,1141,755,455,gold,4) end
  text('Коронный навык',x,829,23,dim)
  text(ui.talents[d.crown],x+624,829,25,gold,1)
  text('Первый жанр',x,866,23,dim)
  text(ui.genres[d.genre],x+624,866,25,gold,1)
  text(pen.motto(d),x,917,22,cream,nil,4)
 end
 local function die(hot,t,rolling)
  g.push() g.translate(838,198)
  if rolling then g.rotate(t*11) elseif hot then g.rotate(.16) end
  rect(0x926144,-19,-18,38,40)
  rect(0x926144,-22,-15,44,34)
  local c=hot and 0xffdb94 or 0xe6bb7d
  rect(c,-19,-21,38,38) rect(c,-22,-18,44,32)
  for _,v in ipairs({{-11,-13},{10,-13},{0,-2},{-11,9},{10,9}}) do
   rect(ink,v[1]-3,v[2]-3,6,6)
  end
  g.pop()
 end
 local function confirm(c)
  rect(ink,-200,-150,2100,1300,.84)
  area('block',-200,-150,2100,1300)
  ui.plate(450,304,772,333)
  text('Заменить текущую карьеру?',836,365,38,gold,.5)
  ui.signature(c.name or 'Текущая карьера',510,429,494,cream,4)
  text((1930+math.floor(c.day/364))..' г.',1162,429,25,dim,1)
  text('Прогресс этой карьеры будет перезаписан.',510,477,24,cream)
  ui.button('back','Вернуться',510,544,283)
  ui.button('replace','Заменить и начать',816,544,346,true)
 end
 local function tip(title,lines,index,extra)
  ui.plate(960,396,660,194)
  sprite(icons,index,4,978,404,87,87)
  text(title,1073,450,30,teal)
  if extra then text(extra,1590,450,20,cream,1) end
  for j,line in ipairs(lines) do text(line,994,474+33*j,ui.fit(line,596,24),cream) end
 end
 local function highlight(x,y,t)
  for i=1,16 do
   g.setColor(1,.62,.21,(.011+i*.0015)*(1+.09*math.sin(t*2)))
   g.ellipse('fill',x,y,91-i*4,62-i*2.6)
  end
 end
 local function stroke(x,y)
  g.setColor(1,.74,.39,.93)
  g.setLineWidth(2.5)
  g.line(x-57,y+3,x-21,y,x+16,y-1,x+56,y)
  g.setLineWidth(1)
  g.polygon('fill',x-26,y+5,x+19,y+1,x+47,y+2)
 end
 return function(d,t,layout,c)
  if not art then load() end
  rect(ink,0,0,1672,941)
  g.push() g.applyTransform(layout)
  local talent,genre=d.crown,d.genre
  local hovered
  for i=0,39 do
   rect(0x354464,0,i*21,930-i*19,21,.034)
  end
  local function option(label,id,index,selected,x,y,w)
   local skill=index<=5
   local hot=area(id,x-w/2,y,w,skill and 156 or 136)
   local n=selected and gold or hot and teal or 0xd8d6d5
   local size=ui.fit(label,w-8,25)
   if hot and not d.confirm then hovered=index end
   local sizes={1.07,1,1.04,1.04,1.04,1,1,1,1.01,1.03,1,1,1.07,1,1,1.04}
   local side=(selected and 144 or hot and 137 or 124)*sizes[index]
   local cy=y+50-(hot and not selected and 3 or 0)
   if selected then highlight(x,cy,t) end
   sprite(icons,index,4,x-side/2,cy-side/2,side,side,(hot or selected) and 1 or .88)
   text(label,x,y+109,size,n,.5)
   if skill then
    text(sim.startSkill(index,d.crown),x,y+138,23,selected and gold or dim,.5)
   elseif selected then stroke(x,y+130) end
   return hot
  end
  sprite(icons,6,4,42,18,144,144)
  text('Первая глава',197,92,74,gold)
  local roll=area('roll',806,164,66,69)
  die(roll,t,d.typed~=nil)
  local hot=area('signature',68,169,727,64)
  text('Псевдоним',69,199,23,dim)
  local accent=d.editing and gold or hot and teal or 0x575976
  rect(d.selected and 0x344361 or hot and 0x24324c or 0x1b2740,212,168,580,62)
  rect(accent,212,229,580,2)
  local empty=d.name==''
  local label=empty and 'Введите псевдоним' or pen.display(d)
  local width=ui.signature(label,237,198,452,empty and dim or cream,4)
  if d.typed or d.editing and not d.selected and t%1<.58 then
   rect(gold,empty and 222 or 241+width,183,7,31)
  end
  text(require('utf8').len(d.name)..' / 40',779,200,18,dim,1)
  text('Выбери коронный навык',67,264,24,gold)
  for i,v in ipairs(ui.talents) do
   if option(v,'talent'..i,i,i==d.crown,47+(i-.5)*168,278,168) then talent=i end
  end
  rule(455)
  text('Выбери первый жанр',67,476,24,gold)
  for i,v in ipairs(ui.genres) do
   if option(v,'genre'..i,8+i,i==d.genre,47+((i-1)%4+.5)*210,501+143*math.floor((i-1)/4),210) then genre=i end
  end
  g.pop()
  genre=scene(d,t,genre)
  g.push() g.applyTransform(layout)
  card(d)
  if roll then
   ui.plate(600,91,321,60)
   text('Случайный псевдоним',760,121,23,cream,.5)
  elseif hovered and hovered<=5 then
   local chosen=talent==d.crown
   tip(ui.talents[talent],craft[talent],hovered,
    chosen and ('На старте  '..sim.startSkill(talent,talent)) or
    ('При выборе  '..sim.startSkill(talent,d.crown)..' → '..sim.startSkill(talent,talent)))
  elseif hovered and genre==hovered-8 then
   tip(ui.genres[genre],stories[genre],hovered)
  end
  local bx=d.first and 202 or 320
  local start=area('begin',bx,819,530,69)
  local n=start and 0xffda91 or gold
  ui.plate(bx,819,530,69,true)
  if start then
   local u=(t*.72)%1
   rect(n,bx+18+u*400,819,89,2,math.sin(u*math.pi))
  end
  g.push() g.translate(bx+97,870) g.rotate(-.09)
  for j=0,13 do
   rect(n,j*3,-j*3,3,3)
   if j>2 and j<13 and j~=8 then
    local w=math.min(j-2,13-j,4)
    rect(0xd49a61,j*3-w*3,-j*3,3*w,3)
    rect(0xffeaca,j*3+3,-j*3,2*w,3)
   end
  end
  g.pop()
  text('Начать карьеру',bx+292,852,33,n,.5)
  if not d.first then ui.button('cancel','Отмена',68,831,216) end
  if d.error then text('Не удалось сохранить',466,914,22,0xff927e,.5) end
  if d.confirm then confirm(c) end
  g.pop()
 end
end
