local M={}
function M.wrap(i) return (i-1)%8+1 end
function M.available(i) return i==1 or i==2 end
local function move(b,delta)
 b.genre=M.wrap(b.genre+delta)
 b.shift=math.max(-2,math.min(2,(b.shift or 0)+delta))
 b.error=nil
end
function M.cost(c,g)
 local previous=c.ideas and c.ideas[1]
 return (c.work and c.work.lastGenre or c.lastGenre or previous and previous.genre)==g and 60 or 30
end
function M.open(s)
 s.panel='ideas'
 s.book={screen='list',page=1,genre=s.c.genre=='detective' and 2 or 1}
end
local engine=require 'sim.ideas'
local function enter(b,i,v,mode)
 b.screen='story' b.index=i b.mode=mode or (#v.path==3 and 'end' or 'choose')
 b.depart=nil b.clock=0 b.zoom=1 b.dx=0 b.dy=0 b.error=nil b.hover=nil b.read=nil b.pan=nil
 b.hold=nil b.open=nil  -- пауза на крупной карточке и её раскрытый синопсис (режим grow, story_stage.lua)
 b.rate=1
 if v.e3 and mode=='grow' then
  local count=0
  for _,c in ipairs(v.cards) do if c.act==#v.path then count=count+1 end end
  b.rate=M.growEnd(count)/2.3 b.duration=M.growEnd(count)
 else b.duration=nil end
 b.sel=nil b.board=nil  -- выбранная карточка нижней панели и кэш раскладки доски (story_stage.lua)
end
-- Тайминг акта в режиме grow (14.12.2026, PV: «процесс написания анимирован, карточки появляются по одной»;
--   рисует story_stage.lua). Карточки акта пишутся по одной в порядке тактов E2 (c.takt, запись W):
--   карточка k (1..5) стартует в lead+(k−1)·step и за step секунд проходит фазы (числа — story_stage.lua PHASE):
--   вылет крупно из своей ячейки (.45) → крупно на виду (до 1.75: редкость, название, «как появилась») →
--   уменьшается и прикалывается (до 2.25) → к ней тянутся причинные нитки от карточек-причин (до 2.9), подписи фактов видны до вылета следующей.
--   Конец акта — M.growEnd(n): lead+n·step+tail, затем выбор следующего акта или финал.
--   b.hold — игрок кликнул по крупной карточке и читает её синопсис: часы стоят (M.update), пока не кликнет снова.
M.GROW={lead=.35,step=3.2,tail=.9}
function M.growEnd(n) return M.GROW.lead+n*M.GROW.step+M.GROW.tail end
function M.update(b,dt)
 if b.mode=='grow' and b.hold then return end
 b.clock=b.clock+dt*(b.mode=='grow' and b.rate or 1)
 if b.mode=='grow' and b.clock>=(b.duration or M.growEnd(5)) then
  b.mode=b.finished and 'end' or 'choose' b.clock=0 b.hold=nil b.open=nil
 end
end
local function commit(s,i,v)
 local c,b=s.c,s.book
 local old=c.ideas
 local list={}
 for j,item in ipairs(old or {}) do list[j]=item end
 local last,note,insp=c.lastGenre,c.note,c.insp
 local prev=c.work and c.work.lastGenre
 if i then list[i]=v else
  c.insp=insp-M.cost(c,b.genre) c.note=0 c.lastGenre=b.genre
  if c.work then c.work.lastGenre=b.genre end
  table.insert(list,1,v)
 end
 c.ideas=list
 if not s.save() then
  c.ideas=old c.insp=insp c.note=note c.lastGenre=last
  if c.work then c.work.lastGenre=prev end
  b.error='Не удалось сохранить идею.' return
 end
 enter(b,i or 1,v,i and 'grow' or 'choose')
 b.finished=#v.path==3
end
function M.action(s,id)
 local b=s.book
 if b.screen=='story' then
  local v=s.c.ideas[b.index]
  if id=='close' or id=='ideas' then s.panel=nil s.book=nil
  elseif id=='back' and b.read then b.read=nil
  elseif id=='back' then b.screen='list' b.records=true b.page=math.ceil(b.index/5) b.pan=nil b.error=nil
  elseif b.read then
   if id=='prev' or id=='next' then b.read=math.max(1,math.min(b.pages,b.read+(id=='next' and 1 or -1))) end
  -- 14.12.2026, доска «Структура произведения» (story_stage.lua):
  --   'layerN' — флажки слоёв справа (1 нитка, 2 альтернативы, 3 связи альтернатив с ниткой), работают и в анимации;
  elseif id:match('^layer%d$') and b.mode~='choose' then
   local k=tonumber(id:sub(6)) b.hide=b.hide or {} b.hide[k]=not b.hide[k] or nil
  --   'pinN' / 'altN_K' — клик по фото на готовой доске: карточка остаётся в нижней панели (b.sel);
  elseif b.mode=='end' and (id:match('^pin%d+$') or id:match('^alt%d+_%d+$')) then b.sel=id
  --   'selprev' / 'selnext' — стрелки нижней панели: соседняя основная карточка (с альтернативы — её такт ±1).
  elseif b.mode=='end' and (id=='selprev' or id=='selnext') then
   local i=tonumber((b.sel or 'pin1'):match('^%a+(%d+)')) or 1
   local count=b.board and b.board.count or #v.cards
   i=math.max(1,math.min(count,i+(id=='selnext' and 1 or -1)))
   b.sel='pin'..i
  elseif b.mode=='grow' then
   -- «Пропустить акт» / пробел: дописать акт сразу (все карточки и нитки на доске) и перейти дальше.
   if id=='skip' then b.hold=nil b.open=nil M.update(b,99)
   -- 'big' — клик по крупной карточке, которая сейчас пишется: раскрыть её синопсис под ней и держать
   --   (b.open — номер такой карточки в акте, b.hold — часы стоят); повторный клик — закрыть и писать дальше.
   elseif not v.e3 and id:match('^big%d$') then
    local k=tonumber(id:sub(4))
    if b.open==k then b.open=nil b.hold=nil else b.open=k b.hold=true end
   end
  elseif b.mode=='choose' then
   local i=tonumber(id:match('^choice([123])$'))
   if i and v.options[i] and b.clock>.36 then
    local ok,nextIdea=pcall(engine.choose,v,i)
    if ok then
     commit(s,b.index,nextIdea)
     if b.mode=='grow' then b.depart={card=v.options[i],x=836+(i-(#v.options+1)/2)*465} end
    else print(nextIdea) b.error='Не удалось продолжить историю. Попробуй ещё раз.' end
   end
  elseif id=='read' then b.read=1 b.pages=1
  elseif id=='prev' or id=='next' then
   local old=b.zoom
   b.zoom=math.max(1,math.min(3,old+(id=='prev' and .25 or -.25)))
   b.dx=b.dx*b.zoom/old b.dy=b.dy*b.zoom/old
  end
  return
 end
 if id=='generate' and not b.records and M.available(b.genre) and s.c.insp>=M.cost(s.c,b.genre) then
  local ok,v=pcall(engine.new,s.c,b.genre)
  if ok then commit(s,nil,v) else print(v) b.error='Не удалось создать идею.' end
  return
 end
 if id=='close' or id=='ideas' or (id=='back' and not b.records) then
  s.panel=nil s.book=nil
 elseif id=='records' then b.records=true b.page=1
 elseif b.records then
  local i=tonumber(id:match('^record(%d+)$'))
  if i and (s.c.ideas or {})[i] then enter(b,i,s.c.ideas[i]) return end
  if id=='back' or id=='newIdea' then b.records=false
  elseif id=='prev' or id=='next' then
   b.page=math.max(1,math.min(b.pages or 1,b.page+(id=='next' and 1 or -1)))
  end
 elseif id=='prev' or id=='next' then move(b,id=='next' and 1 or -1)
 else
  local dst=tonumber(id:match('^pack([1-8])$'))
  if dst then move(b,(dst-b.genre+4)%8-4) end
 end
end
return M
