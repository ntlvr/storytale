-- ===================== ЭКРАН ИДЕИ: «СТРУКТУРА ПРОИЗВЕДЕНИЯ» (14.12.2026, причинный граф на ходу) =====================
-- Зачем: фаза 2 рождения идеи — сбор карточек книги. PV: «процесс написания истории анимирован: игрок видит,
--   какие карточки появляются и каким образом, может сразу их прочитать и видит их связи».
--   Поэтому акт пишется ПО ОДНОЙ карточке, в порядке тактов E2:
--     1) карточка вылетает крупно из своей ячейки доски — вид как в колесе историй (картинка, название, редкость);
--        над ней плашка «как появилась» (твой выбор / ход героя / ход злодея / поворот / случайность / связка);
--        клик по ней — синопсис прямо под ней, время стоит, пока не кликнешь снова (sim/notebook.lua 'bigN');
--     2) карточка уменьшается и прикалывается в свою ячейку;
--     3) к ней тянутся КРАСНЫЕ ПРИЧИННЫЕ НИТКИ от карточек, из-за которых она случилась, с подписью — какой факт
--        передан («знает логово», «физическая улика», «шаг плана злодея»…).
--   К концу из процесса сама собой вырастает схема: на готовой доске наведение/клик по карточке подсвечивает её нитки.
-- ДОСТОВЕРНОСТЬ (PV: «хочу реальные связи, конкретный причинно-следственный граф»): всё — из прогона E2 в идее
--   (sim/ideas.lua parse):
--     K — карточка = такт E2 (тир, текст событий), Y — предложение синопсиса о ней,
--     W — как появилась (кто сделал событие, удача, случайность, такт), R — причинные нитки (src событий E2 → факты),
--     A — невыбранный ход (у карты выбора — другие варианты тройки, у автоматического шага — другой ход движка).
--   Расчёт W/R — tools/e2adapter.js (блок «W/R», копия в room/e2.txt). Не из данных только геометрия:
--   высота карточки в колонке (правило 0.7.7f), сторона, где висит альтернатива, и изгиб ниток.
-- Слои (b.hide[k], правая панель): 1 причинные нитки, 2 золотая нитка «ход времени», 3 варианты твоих развилок,
--   4 другие ходы движка.
-- Режимы b.mode (sim/notebook.lua): 'choose' — доска под затемнением и три большие карты выбора акта;
--   'grow' — пишется акт #v.path (тайминг M.GROW там же); 'end' — готовая доска: наведение/клик выбирают карточку,
--   ± и колесо — масштаб, ПКМ — сдвиг (main.lua двигает b.dx/b.dy), «Синопсис» — текст по актам.
-- Геометрия доски — sim/storyroute.lua M.board (порядок по тактам, links). Рисование карточек — story_card.lua.
-- Клики: id областей ('pinN', 'altN_K', 'bigK', 'selprev', 'selnext', 'layerN', 'read', 'skip', 'choiceN', 'back',
--   'prev'/'next' = масштаб) обрабатывает sim/notebook.lua M.action.
-- Координаты: интерфейс 1672×941 (overlay.lua масштабирует его под окно).
local g=love.graphics
local route=require 'sim.storyroute'
local skillNames=require('sim.ideas').skills
local NB=require 'sim.notebook'
local GROW=NB.GROW
local ease=route.smooth
local function clamp(x,l,h) return math.max(l,math.min(x,h)) end
local gold,cream,dim,violet=0xffbf60,0xffe7bc,0xb3a7c6,0xa292ba
local red,redHi=0xe03c34,0xff6b57               -- цвет причинных ниток (как красная нить на доске следователя)
local roman={'I','II','III'}
local actName={'Завязка','Развитие','Развязка'}
local LINK='Связка: на этом такте в прогоне E2 событий нет.'

-- ---------- фазы одной карточки (секунды от её старта; старт k-й — GROW.lead+(k−1)·GROW.step) ----------
-- RISE — вылет из ячейки в крупный вид; SHOW — до этого момента крупно на виду (время прочитать название,
--   редкость и «как появилась»); LAND — приколота (уменьшение SHOW…LAND); дальше нитки CAUSE с, ходы-альтернативы ALTS.
--   LAND+.05+CAUSE = 2,9 < GROW.step 3,2: следующая вылетает, когда нитки к этой дотянулись; пока она вылетает (RISE),
--   фокус и подписи ещё у прежней — успеть прочитать, какие факты к ней пришли.
local RISE,SHOW,LAND=.45,1.75,2.25
local PIN,LINE,CAUSE,ALTS=.22,.3,.6,.4
local function start(k) return GROW.lead+(k-1)*GROW.step end
-- масштабы: «фото» 180×232 — основная 90×116, альтернатива ≈68×88, нижняя панель ≈108×139;
--   большая карта 360×532: крупно .6 ≈216×319; .25 — большая карта размером с «фото» (90 px)
local MAIN,ALT,BIG,BIGS,SMALL=.5,.38,.6,.6,.25
-- рамка доски и её центр (вокруг центра работает масштаб ±)
local FX,FY,FW,FH=24,112,1624,560
local CX,CY=836,430

return function(ui)
 local drawCard,card=require('story_card')(ui)
 local t,r,area,plate=ui.text,ui.rect,ui.area,ui.plate
 -- r(цвет,0,0,0,0,альфа) — приём из прежнего кода: только выставить цвет для g.line / g.circle
 local function ink(col,a) r(col,0,0,0,0,a) end
 local function control(id,label,x,y,w)
  local hot=area(id,x,y,w,52)
  plate(x,y,w,52,hot)
  t(label,x+w/2,y+25,23,hot and cream or gold,.5)
 end
 -- Связка — основная карточка без события в прогоне (K с event −1, источник «Связка»)
 local function isLink(c) return (c.event or -1)<0 end
 -- текст под карточкой: строка синопсиса Y; у старых идей без Y — текст события; у связки — пояснение
 local function synLine(c) if isLink(c) then return LINK end return c.syn or c.txt or '' end
 -- «Каким образом появилась» — из записи W (кто сделал событие такта) и K (карта выбора, связка).
 --   nil — у старых идей без W (тогда панель пишет «Сцена k из 5», как раньше).
 local function how(c)
  if c.water then return c.editor end
  if isLink(c) then return 'Связка: в этом такте E2 ничего не произошло' end
  if (c.choice or 0)>0 then return 'Твой выбор на развилке' end
  if c.coin then return 'Случайность: автор выручает героя' end
  local w=c.who
  if w=='герой' then return c.ok==false and 'Ход героя — неудача' or 'Ход героя' end
  if w=='злодей' then return 'Ход злодея' end
  if w=='режиссёр' then return 'Вмешательство режиссёра' end
  if w=='автор' then return 'Поворот сюжета' end
  if w=='мир' then return 'Завязка: так устроен мир' end
  if w=='бой' then return c.ok==false and 'Схватка — герой проигрывает' or 'Схватка' end
 end

 -- ---------- фон экрана и пустая доска ----------
 local function backdrop()
  r(0x0e1022,-2500,-2500,6800,6200)
  for i=1,250 do                                  -- редкие «звёзды»-пылинки, раскладка детерминирована
   local x=(i*153.73+i*i*31.73)%1820-74
   local y=(i*53.12+i*i*17.4)%1010-37
   r(0xcba5d8,x,y,i%3==0 and 2 or 1,2,.15)
  end
 end
 -- Доска: тёмно-лиловое поле в золотой рамке, силуэт города по низу (как на рефе), пунктир между актами,
 --   плашки актов. started — сколько актов уже начато: их подписи яркие, будущие — приглушены.
 local function board(started,extra)
  r(0x05040c,FX+5,FY+8,FW,FH,.6)
  r(0x161024,FX,FY,FW,FH,.98)
  for i=1,14 do r(0x3b2552,FX+FW/2-i*52,FY+FH/2-i*18,i*104,i*36,.016) end  -- мягкое пятно света в центре
  -- силуэт города: башни разной высоты; высота — псевдослучайная от номера, окна — редкие огоньки
  for k=0,59 do
   local x=FX+8+k*27
   local h=18+(k*37)%53+((k%7==3) and 40 or 0)
   r(0x0b0815,x,FY+FH-h-4,24,h+2,.95)
   if k%7==3 then r(0x0b0815,x+9,FY+FH-h-22,6,20,.95) end
   if k%4==1 then r(0xffb35a,x+8,FY+FH-h+8,3,4,.45) end
  end
  for _,o in ipairs({0,5}) do                     -- двойная золотая рамка
   r(0xb8895a,FX+o,FY+o,FW-2*o,2) r(0xb8895a,FX+o,FY+FH-2-o,FW-2*o,2)
   r(0xb8895a,FX+o,FY+o,2,FH-2*o) r(0xb8895a,FX+FW-2-o,FY+o,2,FH-2*o)
  end
  for i=0,1 do for j=0,1 do
   local x,y=FX+i*FW,FY+j*FH
   r(0xffd99a,x-6,y-6,12,12) r(0x161024,x-3,y-3,6,6) r(0xb8895a,x-1,y-1,2,2)
  end end
  local B=route.BOARD
  for a=1,2 do                                    -- пунктир между колонками актов
   local x=B.left+a*B.width/3
   for y=FY+18,FY+FH-14,18 do r(0x8a6f9e,x-1,y,2,10,.55) end
  end
  for a=1,3 do                                    -- плашки актов
   local x=B.left+(a-.5)*B.width/3
   plate(x-118,FY+16,236,60,false)
   local col=a<=started and cream or 0x6f6680
   t(roman[a]..' акт',x,FY+36,21,col,.5)
   t(actName[a],x,FY+59,20,col,.5)
  end
  if extra>0 then t('Бонусные карточки   +'..extra,FX+FW-22,FY+FH-20,18,gold,1) end
 end

 -- ---------- линии и мелочи ----------
 -- Золотая нитка «ход времени»: тонкий отрезок P→Q на долю prog (0..1) — просто порядок тактов, НЕ причина.
 local function timeline(P,Q,prog)
  if prog<=0 then return end
  local x,y=P.x+(Q.x-P.x)*prog,P.y+(Q.y-P.y)*prog
  ink(0xff882c,.08) g.setLineWidth(7) g.line(P.x,P.y,x,y)
  g.setLineWidth(2) ink(gold,.55) g.line(P.x,P.y,x,y)
  if prog<1 then ink(cream,.9) g.circle('fill',x,y,3) end
 end
 -- Причинная нитка: квадратичная Безье P→Q с вершиной, поднятой/опущенной на bend (px, «−» — вверх).
 --   pointAt(s) — точка кривой при s 0..1 (её же берёт подпись — середина s=.5).
 local function bezier(P,Q,bend)
  local mx,my=(P.x+Q.x)/2,(P.y+Q.y)/2+bend
  return function(s)
   local u=1-s
   return u*u*P.x+2*u*s*mx+s*s*Q.x, u*u*P.y+2*u*s*my+s*s*Q.y
  end
 end
 -- Изгиб нитки i→j: соседние почти прямые, дальние выгибаются сильнее (до 190 px); вверх или вниз — по чётности
 --   пары номеров, чтобы встречные пучки расходились. Чисто геометрия, на смысл не влияет.
 local function bendOf(l,P,Q)
  local d=math.abs(Q.x-P.x)
  local b=d<200 and 26 or 30+math.min(160,d*.2)
  return ((l.from+l.to)%2==0) and -b or b
 end
 -- Рисует нитку на долю prog; alpha — яркость (в фокусе 1, остальные приглушены), focus — толще и со свечением.
 --   Стрелка — у края фото-следствия (90×116 при масштабе 1): там, где кривая выходит из прямоугольника фото.
 local function causal(P,Q,bend,prog,alpha,focus)
  if prog<=0 or alpha<=0 then return end
  local at=bezier(P,Q,bend)
  local N=36
  local pts={}
  for k=0,N do local x,y=at(k/N*prog) pts[#pts+1]=x pts[#pts+1]=y end
  if focus then for j=1,3 do ink(redHi,.10*alpha) g.setLineWidth(3+j*4) g.line(pts) end end
  g.setLineWidth(focus and 3 or 1.8) ink(focus and redHi or red,alpha) g.line(pts)
  if prog>=1 then
   local s=1                                         -- ищем выход из фото-следствия, идя от конца
   for k=N,0,-1 do
    local x,y=at(k/N)
    if math.abs(x-Q.x)>48 or math.abs(y-Q.y)>61 then s=k/N break end
   end
   local x,y=at(s)
   local x0,y0=at(math.max(0,s-.04))
   local dx,dy=x-x0,y-y0
   local len=math.sqrt(dx*dx+dy*dy)
   if len>0 then
    dx,dy=dx/len,dy/len
    local w=focus and 9 or 6
    ink(focus and redHi or red,alpha)
    g.polygon('fill',x,y,x-dx*w*1.6-dy*w,y-dy*w*1.6+dx*w,x-dx*w*1.6+dy*w,y-dy*w*1.6-dx*w)
   end
   local x1,y1=at(0)                                  -- узелок у причины
   g.circle('fill',x1,y1,focus and 4 or 2.5)
  end
 end
 -- Подпись нитки — переданный факт (запись R), на тёмной плашке в середине кривой.
 local function label(txt,P,Q,bend,alpha)
  if not txt or alpha<=0 then return end
  local x,y=bezier(P,Q,bend)(.5)
  local size=math.max(11,ui.fit(txt,250,15))
  local w=math.min(250,ui.font(size):getWidth(txt))
  r(0x0c0814,x-w/2-8,y-12,w+16,24,.92*alpha)
  r(red,x-w/2-8,y-12,w+16,1,alpha) r(red,x-w/2-8,y+11,w+16,1,alpha)
  t(txt,x,y,size,0xffd9c8,.5,nil,alpha)
 end
 -- Пунктирная S-кривая P→A к невыбранному ходу (тупик), нарисованная на долю prog.
 -- Кубическая Безье с опорами на середине по x: выходит и входит горизонтально.
 local function dashes(P,A,prog,alpha)
  if prog<=0 then return end
  local mx=(P.x+A.x)/2
  local pts={}
  for k=0,40 do
   local s=k/40 local u=1-s
   pts[#pts+1]={u*u*u*P.x+3*u*u*s*mx+3*u*s*s*mx+s*s*s*A.x, u*u*u*P.y+3*u*u*s*P.y+3*u*s*s*A.y+s*s*s*A.y}
  end
  local total=0
  for k=2,#pts do total=total+math.sqrt((pts[k][1]-pts[k-1][1])^2+(pts[k][2]-pts[k-1][2])^2) end
  local limit,run=total*prog,0
  g.setLineWidth(2.2) ink(violet,alpha or .75)
  for k=2,#pts do
   local a,b=pts[k-1],pts[k]
   if run>limit then break end
   if (run%15)<9 then g.line(a[1],a[2],b[1],b[2]) end   -- штрих 9 px, промежуток 6 px
   run=run+math.sqrt((b[1]-a[1])^2+(b[2]-a[2])^2)
  end
 end
 -- Булавка у верхнего края фото. pop 0..1 — «щелчок», muted — серая (невыбранный ход, связка).
 local function pin(x,y,s,pop,muted)
  if pop<=0 then return end
  local k=1+.6*math.sin(clamp(pop,0,1)*math.pi)
  ink(0x05040c,.45) g.circle('fill',x+2,y+3,7*s/MAIN)
  ink(muted and 0x7d728d or 0xd8553a,1) g.circle('fill',x,y,6.5*k*s/MAIN)
  ink(muted and 0xb3a9c2 or 0xffb39a,1) g.circle('fill',x-2*s/MAIN,y-2*s/MAIN,2.2*k*s/MAIN)
 end
 -- Свечение вокруг выделенного фото
 local function glow(x,y,s,a)
  local w,h=180*s,232*s
  for k=1,6 do r(0xffa040,x-w/2-k*3,y-h/2-k*3,w+k*6,h+k*6,.075*a) end
 end
 -- Пустая ячейка ещё не написанной карточки растущего акта: пунктирная рамка размером с фото и «?».
 local function slot(x,y,a)
  local w,h=90,116
  ink(0x8a6f9e,.5*a) g.setLineWidth(1.5)
  for s=0,w-8,12 do g.line(x-w/2+s,y-h/2,x-w/2+s+6,y-h/2) g.line(x-w/2+s,y+h/2,x-w/2+s+6,y+h/2) end
  for s=0,h-8,12 do g.line(x-w/2,y-h/2+s,x-w/2,y-h/2+s+6) g.line(x+w/2,y-h/2+s,x+w/2,y-h/2+s+6) end
  t('?',x,y,30,0x6f6680,.5,nil,a)
 end
 -- Текст с переносом по ширине; возвращает число строк. align .5 — по центру.
 local function para(txt,x,y,w,size,col,maxLines,align,alpha)
  local _,lines=ui.font(size):getWrap(txt,w)
  local n=math.min(maxLines,#lines)
  for k=1,n do
   local s=lines[k]
   if k==n and #lines>n then s=s:gsub('%s*%S*$','')..'…' end
   t(s,x,y+(size+5)*(k-1),size,col,align,nil,alpha)
  end
  return n
 end

 -- ---------- синопсис (как в 0.7.7c: страницы по 14 строк, акт в заголовке) ----------
 local function synopsis(b,v)
  local pages={}
  for act,txt in ipairs(v.syn) do
   local _,lines=ui.font(25):getWrap(txt,1000)
   for j=1,#lines,14 do pages[#pages+1]={lines=lines,start=j,act=act} end
  end
  b.pages=#pages
  local p=pages[b.read]
  plate(274,119,1124,691)
  t('Синопсис    ·    Акт '..roman[p.act],836,174,35,cream,.5)
  for i=p.start,math.min(p.start+13,#p.lines) do t(p.lines[i],336,235+34*(i-p.start),25,cream) end
  if b.read>1 then control('prev','‹',334,725,55) end
  if b.read<#pages then control('next','›',1285,725,55) end
  control('back','К истории',720,725,232)
 end

 -- ---------- состояние основной карточки в данный момент ----------
 -- Для карточки i: p — приколота ли (0/1), q — время от её старта (только растущий акт), k — её номер в акте по
 --   времени, pop — булавка, line — доля золотой нитки к ней, cause — доля причинных ниток к ней, alt — её ходы.
 local function states(b,v,B)
  local grow=b.mode=='grow'
  local act=#v.path                           -- в grow пишется акт, выбор которого только что сделан
  local clock=b.clock
  local S={}
  for i,n in ipairs(B.main) do
   if not grow or n.act<act then
    S[i]={p=1,line=1,cause=1,alt=1,land=-10,pop=1}
   elseif n.act>act then
    S[i]={p=0,line=0,cause=0,alt=0,land=1e9,pop=0}
   else
    local k
    for j,idx in ipairs(B.acts[n.act]) do if idx==i then k=j end end
    local q=clock-start(k)+(v.e3 and LAND or 0)
    S[i]={k=k,q=q,land=start(k)+(v.e3 and 0 or LAND),p=q>=LAND and 1 or 0,pop=clamp((q-LAND)/PIN,0,1),
     line=clamp((q-LAND+.1)/LINE,0,1),cause=clamp((q-LAND-.05)/CAUSE,0,1),alt=clamp((q-LAND-.1)/ALTS,0,1)}
   end
  end
  return S
 end

 -- ---------- нижняя панель: фото, «как появилась», синопсис карточки и её причины ----------
 -- item = {c=карточка или ход, i=номер основной, alt=пара {pick=…} для невыбранного хода}
 local function panel(item,v,B,arrows)
  plate(240,690,1062,236)
  if not item then return end
  local c=item.c
  local n=B.main[item.i]
  local title,desc=card.describe(c,v)
  local muted=item.alt or isLink(c) or c.water
  card.photo(c,v,320,810,BIG,1,muted,-.03)
  pin(320,810-232*BIG/2+8,BIG,1,muted)
  t(title,400,722,ui.fit(title,740,28),muted and 0xd4cbe0 or cream)
  local role
  if item.alt then role=item.alt.pick and 'Не выбрано: вариант твоей развилки' or 'Не выбрано: другой ход движка'
  else
   role=how(c)
   if not role then
    local k=1
    for j,idx in ipairs(B.acts[n.act]) do if idx==item.i then k=j end end
    role='Сцена '..k..' из '..#B.acts[n.act]
   end
   if c.takt then role=role..'   ·   такт '..(c.takt+1) end
  end
  local meta=roman[n.act]..' акт   ·   '..role
  if card.tier(c.tier) then meta=meta..'   ·   '..card.tier(c.tier) end
  if c.skill and skillNames[c.skill] then meta=meta..'   ·   '..skillNames[c.skill] end
  if not item.alt and c.chain then meta=meta..'   ·   на главной линии' end
  t(meta,400,752,ui.fit(meta,880,18),dim)
  if item.alt then
   para(desc,400,784,760,21,0xe9dcc8,3)
   t('Движок предлагал этот ход здесь, но не прогонял его дальше, поэтому продолжения на схеме нет.',400,880,17,dim)
  else
   para(synLine(c),400,784,880,20,0xe9dcc8,3)
   -- причины (R в эту карточку) и сколько карточек она сама вызвала (R из неё)
   local from,outs={},0
   for _,l in ipairs(B.links) do
    if l.to==item.i then
     local tt=card.describe(B.main[l.from].c,v)
     from[#from+1]='«'..tt..'»'..(l.facts and ' ('..l.facts..')' or '')
    elseif l.from==item.i then outs=outs+1 end
   end
   local line
   if #from>0 then line='Из-за: '..table.concat(from,';  ')
   elseif not isLink(c) and B.links[1] then line='Причин в прошлых тактах нет: это начало цепочки.' end
   if line then
    if outs>0 then line=line..'   →  повлияла на '..outs end
    para(line,400,862,arrows and 750 or 880,16,0xffb8a6,2)   -- справа внизу стрелки ‹ › (готовая доска)
   elseif outs>0 then t('Повлияла на карточек: '..outs,400,870,16,0xffb8a6) end
  end
  if arrows then control('selprev','‹',1168,862,52) control('selnext','›',1228,862,52) end
 end

 -- ---------- правая панель «Структура»: слои ----------
 -- b.hide[k]=true скрывает слой: 1 — причинные нитки, 2 — золотая нитка времени,
 --   3 — невыбранные варианты твоих развилок, 4 — другие ходы движка на автоматических шагах.
 local function layers(b,B,picks,moves)
  plate(1326,690,292,142)
  t('Структура',1472,708,22,gold,.5)
  local rows={'Причинные связи ('..#B.links..')','Ход времени ('..B.count..')','Твои развилки ('..picks..')','Другие ходы движка ('..moves..')'}
  local v=B.idea
  if v.e3 then
   rows[3]='Выборы автора   '..#v.path..' / 3'
   rows[4]=b.mode=='end' and ('Вне сюжета   '..v.score.water..' / '..B.count) or ('Карточек   '..B.count)
  end
  for k,label in ipairs(rows) do
   local y=738+24*(k-1)
   if v.e3 and k>2 then
    t(label,1344,y,17,dim)
   else
   local hot=area('layer'..k,1340,y-12,270,24)
   r(hot and 0x3a2d44 or 0x241b2e,1344,y-8,16,16) r(0xb8895a,1344,y-8,16,1) r(0xb8895a,1344,y+7,16,1)
   r(0xb8895a,1344,y-8,1,16) r(0xb8895a,1359,y-8,1,16)
   if not b.hide[k] then
    g.setLineWidth(3) ink(k==1 and redHi or 0xff7b4a,1) g.line(1347,y,1351,y+4) g.line(1351,y+4,1359,y-6)
   end
   t(label,1370,y,ui.fit(label,240,17),b.hide[k] and 0x8c8399 or cream)
   end
  end
 end

 -- ======================= КАДР =======================
 return function(b,v,mx,my)
  local choose,grow=b.mode=='choose',b.mode=='grow'
  local final=not choose and not grow
  local clock=b.clock
  b.hide=b.hide or (v.e3 and {[2]=true} or {})
  local B=b.board
  if not B or B.idea~=v then B=route.board(v) B.idea=v b.board=B b.pathView=B.route end
  local S=states(b,v,B)
  local main=B.main
  local growAct=grow and #v.path or nil
  local Z,dx,dy=1,0,0
  if final then
   Z=b.zoom
   local xcap,ycap=(Z-1)*FW/2,(Z-1)*FH/2
   b.dx=clamp(b.dx,-xcap,xcap) b.dy=clamp(b.dy,-ycap,ycap)
   dx,dy=b.dx,b.dy
  end
  local function screen(x,y) return CX+(x-CX)*Z+dx,CY+(y-CY)*Z+dy end
  -- слой невыбранного хода: 3 — вариант твоей развилки, 4 — другой ход движка
  local function altLayer(a) return a.pick and 3 or 4 end
  -- карточка, которая пишется сейчас (растущий акт): последняя стартовавшая. Она в фокусе ниток и нижней панели.
  local cur
  if grow then for _,i in ipairs(B.acts[growAct] or {}) do if S[i].q>=0 then cur=i end end end

  backdrop()
  t('Структура произведения',836,40,34,cream,.5)
  r(gold,836-420,40,170,1,.6) r(gold,836+250,40,170,1,.6)
  local sub='Рабочее название: «'..(v.title or v.hero)..'»    ·    Жанр: '..(ui.genres[v.genre] or '')
  if final and v.score then sub=sub..'    ·    Сюжет '..math.floor(v.score.total+.5)..' / 100' end
  if grow then
   local list=B.acts[growAct] or {}
   sub='Пишется '..roman[growAct]..' акт · '..actName[growAct]..'    ·    карточка '..(cur and S[cur].k or 0)..' из '..#list
  end
  t(sub,836,80,ui.fit(sub,1100,19),grow and gold or dim,.5)
  board(grow and #v.path or (choose and #v.path+1 or 3),final and B.extra or 0)

  -- ---------- содержимое доски (в своих координатах, обрезано рамкой) ----------
  local picks,moves=0,0
  for _,n in ipairs(main) do for _,a in ipairs(n.alts) do if a.pick then picks=picks+1 else moves=moves+1 end end end
  for _,n in ipairs(main) do card.prepare(n.c,v) for _,a in ipairs(n.alts) do card.prepare(a.a,v) end end
  -- фокус на готовой доске: карточка под мышью, иначе выбранная (b.sel); наведение ищем до рисования ниток
  local hot
  if final and not b.read then
   for i,n in ipairs(main) do
    local u,w=screen(n.x,n.y)
    local hw,hh=90*MAIN*Z,116*MAIN*Z
    if u>FX and u<FX+FW and w>FY and w<FY+FH and area('pin'..i,u-hw,w-hh,hw*2,hh*2) then hot={c=n.c,i=i} end
   end
  end
  local focus=cur
  -- пока новая карточка только вылетает, нитки с подписями ещё показывают прежнюю (её уже приколотую соседку слева)
  if grow and cur and S[cur].q<RISE and S[cur].k>1 then focus=B.acts[growAct][S[cur].k-1] end
  if final then focus=hot and hot.i or tonumber((b.sel or 'pin1'):match('^pin(%d+)$')) end
  g.push('all')
  local x1,y1=g.transformPoint(FX+2,FY+2)
  local x2,y2=g.transformPoint(FX+FW-2,FY+FH-2)
  g.intersectScissor(x1,y1,math.max(0,x2-x1),math.max(0,y2-y1))
  g.translate(CX+dx,CY+dy) g.scale(Z) g.translate(-CX,-CY)
  -- точка решения для невыбранного хода карточки i: предыдущая по времени (у самой первой — точка левее неё)
  local prevOf={}
  for j=2,#B.order do prevOf[B.order[j]]=main[B.order[j-1]] end
  local function origin(i) if v.e3 then return {x=main[i].x-36,y=main[i].y+52} end return prevOf[i] or {x=main[i].x-62,y=main[i].y} end
  -- 0) пустые ячейки ещё не написанных карточек растущего акта
  if grow then
   for _,i in ipairs(B.acts[growAct] or {}) do if S[i].p==0 then slot(main[i].x,main[i].y,.8) end end
  end
  -- 1) тупиковые пунктиры к невыбранным ходам (без продолжения)
  for i,n in ipairs(main) do
   for _,a in ipairs(n.alts) do
    if not (v.e3 and final) and not b.hide[altLayer(a)] then dashes(origin(i),a,clamp(S[i].alt*1.6,0,1),.6) end
   end
  end
  -- 2) золотая нитка «ход времени» — по порядку тактов (B.order)
  if not b.hide[2] then
   for j=2,#B.order do local i=B.order[j] timeline(main[B.order[j-1]],main[i],S[i].line) end
  end
  -- 3) причинные нитки: сначала фоновые, потом нитки карточки в фокусе (входящие и исходящие) — поверх
  local lit={}
  if not b.hide[1] then
   for pass=1,2 do
    for li,l in ipairs(B.links) do
     local P,Q=main[l.from],main[l.to]
     local on=focus and (l.to==focus or l.from==focus)
     if (pass==2)==(on and true or false) then
      local prog=math.min(S[l.to].cause,S[l.from].p)
      local alpha=final and v.e3 and not l.route and .14 or final and l.route and .94 or choose and .4 or (focus and (on and 1 or .3) or .6)
      causal(P,Q,bendOf(l,P,Q),prog,alpha,on)
      if on and prog>=1 then lit[#lit+1]=li end
     end
    end
   end
  end
  -- 4) фото невыбранных ходов: бледные, серые булавки, подпись «не выбрано» / «мог бы»
  for i,n in ipairs(main) do
   for k,a in ipairs(n.alts) do
    local alpha=clamp(S[i].alt*1.6-.6,0,1)
    if not (v.e3 and final) and alpha>0 and not b.hide[altLayer(a)] then
     local id='alt'..i..'_'..k
     local over=false
     if final and not b.read and not hot then
      local u,w=screen(a.x,a.y)
      local hw,hh=90*ALT*Z,116*ALT*Z
      if u>FX and u<FX+FW and w>FY and w<FY+FH then over=area(id,u-hw,w-hh,hw*2,hh*2) end
      if over then hot={c=a.a,i=i,alt=a} end
     end
     if over or b.sel==id then glow(a.x,a.y,ALT,.7) end
     card.photo(a.a,v,a.x,a.y,ALT*(over and 1.08 or 1),alpha*(focus and focus~=i and .6 or 1),true,((i+k)%3-1)*.02)
     pin(a.x,a.y-232*ALT/2+6,ALT,alpha,true)
     t(a.pick and 'не выбрано' or 'мог бы',a.x,a.y+232*ALT/2+10,13,0x9d93ad,.5,nil,alpha)
    end
   end
  end
  -- 5) основные фото на доске (растущий акт — только уже приколотые)
  for i,n in ipairs(main) do
   local st=S[i]
   if st.p>0 then
    local rot=((i*37)%7-3)*.008                    -- лёгкий «ручной» наклон, свой у каждой
    local over=hot and not hot.alt and hot.i==i
    local link=isLink(n.c) or (final and n.c.water)
    if focus==i then glow(n.x,n.y,MAIN,1) end
    card.photo(n.c,v,n.x,n.y,MAIN*(over and 1.06 or 1),link and .7 or 1,link,rot)
    pin(n.x,n.y-232*MAIN/2+7,MAIN,st.pop,link)
    local q=clock-st.land
    if grow and q>0 and q<.5 then                    -- кольцо от «удара» булавки
     g.setLineWidth(2) ink(gold,.5*(1-q/.5)) g.circle('line',n.x,n.y,20+120*q)
    end
   end
  end
  -- 6) подписи ниток карточки в фокусе — поверх фото, чтобы читались
  for _,li in ipairs(lit) do
   local l=B.links[li]
   local P,Q=main[l.from],main[l.to]
   local a=grow and clamp((S[l.to].cause-.5)*2,0,1) or 1
   label(l.facts,P,Q,bendOf(l,P,Q),a)
  end
  g.pop()

  -- ---------- карточка, которая пишется сейчас: вылет из ячейки крупно, клик — синопсис под ней ----------
  if grow and not v.e3 and cur and S[cur].q<LAND then
   local n,st=main[cur],S[cur]
   local c,k,q=n.c,st.k,st.q
   local open=b.open==k
   local bx,by=clamp(n.x,215,1457),open and 330 or 390   -- 215: полкарты 108 + пол-листа синопсиса 186 − запас, не вылезать за экран
   local x,y,sc,a
   if q<RISE then                                     -- вылет: из ячейки (карта выбора — из тройки выбора)
    local f=ease(q/RISE)
    local sx,sy,s0=n.x,n.y,SMALL
    if (c.choice or 0)>0 and b.depart then sx,sy,s0=b.depart.x,455,.9 end
    x,y,sc,a=sx+(bx-sx)*f,sy+(by-sy)*f,s0+(BIGS-s0)*f,f
   elseif q<SHOW or open then x,y,sc,a=bx,by,BIGS,1
   else                                               -- уменьшается и садится в ячейку
    local f=ease((q-SHOW)/(LAND-SHOW))
    x,y,sc,a=bx+(n.x-bx)*f,by+(n.y-by)*f,BIGS+(SMALL-BIGS)*f,1
   end
   local view=(q<SHOW or open) and clamp(q/RISE,0,1) or 1-clamp((q-SHOW)/(LAND-SHOW),0,1)
   r(0x08091b,FX,FY,FW,FH,.45*view)                    -- приглушить доску, пока карточка крупно
   local light=((q-RISE)*1.1)%3-.2
   drawCard(c,v,x,y,sc,0,0,(q>=RISE and q<SHOW) and light or nil,isLink(c))
   if q<=SHOW or open then
    -- плашка «как появилась» над карточкой
    local hw=how(c) or ('Сцена '..k)
    local chip=hw..(c.takt and '   ·   такт '..(c.takt+1) or '')
    local w=ui.font(18):getWidth(chip)+40
    plate(bx-w/2,by-208,w,40,false)
    t(chip,bx,by-188,18,(c.choice or 0)>0 and gold or cream,.5,nil,view)
    area('big'..k,bx-110,by-162,220,324)
    if open then
     -- синопсис под карточкой на «бумаге», как в колесе историй
     local _,lines=ui.font(18):getWrap(synLine(c),340)
     local h=math.min(7,#lines)*23+50
     r(0x05040c,bx-182,by+172,372,h,.5)
     r(0xc9ad80,bx-186,by+166,372,h) r(0xf1dcb0,bx-184,by+168,368,h-4)
     para(synLine(c),bx,by+184,340,18,0x3a2630,7,.5)
     t('нажми ещё раз — писать дальше',bx,by+166+h-18,15,red,.5)
    else
     t('нажми, чтобы прочитать',bx,by+178,16,red,.5,nil,view)
    end
   end
  end

  -- ---------- экран выбора поверх доски (прежний: три большие карты с наклоном и бликом) ----------
  if choose then
   r(0x08091b,-2500,-2500,6800,6200,.75)
   local k=#v.path+1
   t('Акт '..roman[k]..'    ·    '..actName[k],836,83,32,gold,.5)
   local opts=v.options
   local hotc
   for i=1,#opts do
    local x=836+(i-(#opts+1)/2)*465
    if clock>.36 and area('choice'..i,x-184,190,368,567) then hotc=i end
   end
   if hotc~=b.hover then b.hover=hotc b.since=clock end
   for i,c in ipairs(opts) do
    local entry=ease((clock-.105*(i-1))/.46)
    local h=i==hotc and ease((clock-(b.since or 0))/.16) or 0
    local x=836+(i-(#opts+1)/2)*465
    local y=477+680*(1-entry)-22*h
    local tx=h*clamp((mx-x)/182,-1,1)
    local ty=h*clamp((my-y)/274,-1,1)
    drawCard(c,v,x,y,1.08+.065*h,tx,ty,hotc==i and ((clock-b.since)*1.96-.24+tx*.16)%3-.18 or nil)
   end
   if clock>.48 then
    t(v.hero,836,811,25,cream,.5)
    if k==1 then
     local size=ui.fit(v.intro,1390,20)
     local _,lines=ui.font(math.max(size,17)):getWrap(v.intro,1420)
     for i=1,math.min(3,#lines) do t(lines[i],836,832+22*i,math.max(size,17),dim,.5) end
    end
   end
  elseif grow then
   -- внизу — карточка, которая пишется сейчас: читать можно сразу, не дожидаясь конца акта
   panel(cur and {c=main[cur].c,i=cur},v,B,false)
   layers(b,B,picks,moves)
   control('skip','Пропустить акт   ›',1355,846,252)
  elseif not b.read then
   local item=hot
   if not item then
    local sel=b.sel or 'pin1'
    local i=tonumber(sel:match('^pin(%d+)$'))
    local ai,ak=sel:match('^alt(%d+)_(%d+)$')
    ai,ak=tonumber(ai),tonumber(ak)
    if i and main[i] then item={c=main[i].c,i=i}
    elseif ai and main[ai] and main[ai].alts[ak] then item={c=main[ai].alts[ak].a,i=ai,alt=main[ai].alts[ak]}
    elseif main[1] then item={c=main[1].c,i=1} end
   end
   panel(item,v,B,true)
   layers(b,B,picks,moves)
   control('next','−',68,842,61) control('prev','+',143,842,61)
   t('Наведи на карточку — увидишь её причины    ·    колесо — масштаб    ·    ПКМ — перемещение',FX+20,FY+FH-20,16,dim)
   control('read','Синопсис',1326,843,274)
  end
  if not b.read then
   if not grow then control('back','‹  К записям',48,42,185) end
  else
   r(0x07081a,-2500,-2500,6800,6200,.86)
   area('block',0,0,1672,941) synopsis(b,v)
  end
  if b.error then plate(270,851,1132,64) t(b.error,836,883,22,0xffb697,.5) end
 end
end
