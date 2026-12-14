-- A single parent for every move. A rejected option is always a leaf.
local M={}
local function smooth(v) v=math.max(0,math.min(1,v)) return v*v*(3-2*v) end
M.smooth=smooth
-- The first and last offers climb and descend respectively. The middle
-- offer continues the previous slope. Old snapshots only have the E2 index.
local function slot(c,v,count)
 if c.offerSlot and c.offerSlot>0 then return c.offerSlot end
 local idx=v.args[12+(c.choice or 0)] or 0
 return math.min(count,idx+1)
end
local function noise(c,seed,i)
 local h=(seed+i*1117)%65521
 local s=c.action or c.txt or c.name or ''
 for j=1,#s do h=(h*31+s:byte(j))%65521 end
 return h/32760-1
end
local function direction(k,count)
 if k==1 then return -1 elseif k==count then return 1 end
 return 0
end
local function slope(a,b)
 if a*b<=0 then return 0 end
 return 2*a*b/(a+b)
end
-- E3: chronological placement only. All connections come from the graph.
local function graphLayout(v)
 local path={main={},nodes={},length=#v.cards,edges=v.edges}
 for i,c in ipairs(v.cards) do
  local offset=c.who=='герой' and -95 or c.who=='злодей' and 95 or 0
  local n={c=c,index=i,y=offset,x=i}
  path.main[i]=n
  path.nodes[#path.nodes+1]=n
  do
   for _,alt in ipairs(c.alts) do
    path.nodes[#path.nodes+1]={other=true,c=alt,index=i,y=offset+130}
   end
  end
 end
 return path
end
function M.build(v)
 if v.e3 then return graphLayout(v) end
 local root={x=0,y=0,index=0,cam=0}
 local path={root=root,main={},nodes={},low=0,high=0}
 local prev=root
 local seed=v.args[2]
 local function add(c,i,y,other)
  local n={x=226*i,y=y,c=c,index=i,parent=prev,other=other}
  path.nodes[#path.nodes+1]=n
  path.low=math.min(path.low,y)
  path.high=math.max(path.high,y)
  return n
 end
 local count=v.linear and math.min(15,#v.cards) or #v.cards
 local base,dir,height,drift=0,0,0,0
 local shapes={{.5,1,.75,.35,.1},{.5,.8,1,.86,.48},{.5,.74,.56,.05,-.27},{.5,.87,1,.63,.17}}
 local shape
 for i=1,count do
  local c=v.cards[i]
  local alts=c.alts or {}
  local pick=c.choice and c.choice>0
  local j=(i-1)%5+1
  local variation=noise(c,seed,i)
  local pos=pick and slot(c,v,#alts+1) or 1
  if j==1 then
   base=prev.y
   shape=shapes[1+(seed+math.floor((i-1)/5)+math.floor((variation+1)*2))%#shapes]
   dir=pick and direction(pos,#alts+1) or (variation>0 and 1 or -1)
   drift=prev.parent and (prev.y-prev.parent.y) or 0
   height=dir==0 and (drift<0 and -1 or 1)*(360+variation*85) or dir*(615+variation*100)
  end
  local arc=dir==0 and ({0,.49,.94,.72,.26})[j] or shape[j]
  local y=base+height*arc+variation*67
  if j==1 then y=base+(dir==0 and drift*.32 or dir*320) end
  if j==5 then y=y-base*.5 end
  local main=add(c,i,y,false)
  path.main[i]=main
  local lo,hi=math.min(prev.y,y),math.max(prev.y,y)
  for k,a in ipairs(alts) do
   local ay
   if pick then
    local d=direction(k>=pos and k+1 or k,#alts+1)
    ay=base+(d==0 and drift*.32 or d*320)
   else
    local sign=y>prev.y and -1 or 1
    ay=prev.y+sign*(222+noise(a,seed,i)*45)
   end
   add(a,i,ay,true)
   lo=math.min(lo,ay) hi=math.max(hi,ay)
  end
  main.low=lo main.high=hi
  -- Fit the current act and its leaves, never a future decision.
  local a=math.floor((i-1)/5)*5+1
  if i>a then
   main.low=math.min(lo,prev.low) main.high=math.max(hi,prev.high)
  end
  main.cam=(main.low+main.high)*.5
  main.scale=math.min(.81,790/(main.high-main.low+215))
  prev=main
 end
 path.length=count
 path.mx=count*113
 path.my=(path.low+path.high)/2
 path.fit=math.min(.78,1460/(226*count+155),705/(path.high-path.low+210))
 for _,n in ipairs(path.nodes) do
  local from=n.parent
  local dy=n.y-from.y
  local nextNode=path.main[n.index+1]
  n.entry=from.parent and slope(from.y-from.parent.y,dy) or dy*.55
  n.exit=not n.other and nextNode and n.index%5~=0 and slope(dy,nextNode.y-n.y) or 0
 end
 return path
end
-- ===================== РАСКЛАДКА ДОСКИ «СТРУКТУРА ПРОИЗВЕДЕНИЯ» (14.12.2026) =====================
-- Зачем: экран идеи (story_stage.lua) по рефу PV показывает книгу на неподвижной доске:
--   три колонки-акта, в каждой основные карточки слева направо, над/под ними бледные невыбранные ходы.
--   Здесь только геометрия, без рисования: вход — идея v (sim/ideas.lua), выход — таблица board.
-- Откуда берётся высота: из M.build выше (правило 0.7.7f: левая карта выбора ведёт дугу вверх,
--   правая вниз, средняя продолжает наклон). Значения M.build растут без предела, поэтому для доски
--   их сжимаем в полосу ±BOARD.amp вокруг BOARD.mid через tanh, отдельно для каждого акта
--   (от середины своего акта). Так раскладка уже показанных актов не прыгает, когда добавляется новый.
-- Координаты — в пикселях экрана интерфейса 1672×941 (как у overlay.lua) при масштабе доски 1.
-- Выход board:
--   main[i] = {c=карточка, i, act 1..3, x, y, alts={{a=ход, k, x, y}}}  — основные карточки по порядку
--   acts[a] = {список индексов main этого акта по времени (такт E2)}, count — число основных карточек
--   order — все индексы по времени, links — причинные нитки {from,to,facts} (записи R, см. sim/ideas.lua)
--   cols[a] = {x0, x1} — границы колонки акта; extra — число бонусных карточек сверх основных
-- Вызывается: story_stage.lua (один раз на идею, кэш b.board) и main.lua (кадр hudtest 37 наводит мышь).
-- left/width — колонки актов внутри рамки доски (story_stage.lua: рамка x 24..1648, y 112..672);
-- mid±amp — полоса центров основных карточек; altGap — отступ альтернативы от своей карточки;
-- top/bottom — пределы центров альтернатив (полфото 44 px + булавка не заходят на плашки актов и рамку);
-- soft — «мягкость» сжатия высоты дуги (чем больше, тем ровнее нитка).
M.BOARD={left=44,width=1584,mid=434,amp=55,soft=450,altGap=135,top=244,bottom=624}
local function tanh(x) local e=math.exp(2*x) return (e-1)/(e+1) end
function M.board(v)
 local B=M.BOARD
 local route=M.build(v)                                   -- высоты дуг и стороны альтернатив
 local count=route.length                                 -- 15 у новых (V-записи), иначе все карточки
 local colW=B.width/3
 local board={main={},acts={{},{},{}},cols={},count=count,extra=#v.cards-count,route=route}
 for a=1,3 do board.cols[a]={B.left+(a-1)*colW,B.left+a*colW} end
 -- 1. Раскидать карточки по актам. У K-записи есть act; у очень старых — по порядку (по 5).
 for i=1,count do
  local c=v.cards[i]
  local a=math.max(1,math.min(3,c.act or math.ceil(i/5)))
  table.insert(board.acts[a],i)
  board.main[i]={c=c,i=i,act=a,alts={}}
 end
 -- 1б (14.12.2026). Внутри акта — по времени: по такту E2 (c.takt из записи W). Номера карточек не хронологичны:
 --   карта выбора всегда первая в акте, хотя развилка бывает на 2-м…5-м такте. В этом порядке карточки и пишутся
 --   на экране (story_stage.lua), и стоят слева направо. У старых идей без W такта нет — остаётся порядок записей.
 for a=1,3 do
  table.sort(board.acts[a],function(p,q)
   local tp,tq=v.cards[p].takt or p,v.cards[q].takt or q
   if tp~=tq then return tp<tq end
   return p<q
  end)
 end
 -- order — все основные карточки по времени (акт за актом): по нему идёт золотая нитка «ход времени».
 board.order={}
 for a=1,3 do for _,i in ipairs(board.acts[a]) do board.order[#board.order+1]=i end end
 -- links — причинные нитки из записей R (sim/ideas.lua v.links): {from=№причины, to=№следствия, facts=текст}.
 --   Обе карточки должны быть среди показанных основных (у недописанной идеи — только написанные акты).
 board.links={}
 for _,l in ipairs(v.links or {}) do
  if board.main[l.from] and board.main[l.to] then board.links[#board.links+1]=l end
 end
 -- 2. x: карточки акта равномерно по его колонке (центры ячеек). y: сжатая высота из route.
 for a=1,3 do
  local list=board.acts[a]
  local lo,hi=math.huge,-math.huge
  for _,i in ipairs(list) do local y=route.main[i].y lo=math.min(lo,y) hi=math.max(hi,y) end
  local center=(lo+hi)/2
  for k,i in ipairs(list) do
   local n=board.main[i]
   n.x=board.cols[a][1]+colW*(k-.5)/#list
   if v.e3 then n.y=B.mid+route.main[i].y+(k%2==0 and 19 or -19)
   else n.y=B.mid+B.amp*tanh((route.main[i].y-center)/B.soft) end
  end
 end
 -- 3. Альтернативы: стоят в той же колонке-такте, что и их основная карточка, на altGap выше или ниже.
 --    Первая — на ту сторону, куда её отводит M.build; вторая — на противоположную; дальше — со сдвигом по x.
 --    Полоса основных (mid±amp) и altGap подобраны так, что обе стороны всегда помещаются в top..bottom.
 for _,node in ipairs(route.nodes) do
  if node.other then
   local n=board.main[node.index]
   local k=#n.alts+1
   local side=node.y<route.main[node.index].y and -1 or 1
   if v.e3 then side=1 elseif k==2 then side=-n.alts[1].side elseif k>2 then side=n.alts[1].side end
   local y=math.max(B.top,math.min(B.bottom,n.y+side*B.altGap))
   if v.e3 then y=n.y+112*k end
   local dx=k>2 and (k%2==1 and 34 or -34) or 0
   -- pick=true — вариант развилки игрока (запись A у карты выбора: E2 реально предлагал его в тройке);
   -- pick=false — другой ход, который движок мог сделать на автоматическом шаге (otherMoves события).
   -- Продолжения у обоих нет: E2 их не прогонял, поэтому на доске это тупиковые веточки.
   n.alts[k]={a=node.c,k=k,x=n.x+dx,y=y,side=side,pick=(n.c.choice or 0)>0}
  end
 end
 return board
end
function M.camera(path,shown)
 local i=math.floor(shown)
 local a=path.main[i] or path.root
 local b=path.main[i+1] or a
 local f=smooth(math.min(1,(shown-i)*1.42))
 local z=a.scale or .81
 return a.cam+(b.cam-a.cam)*f,z+((b.scale or z)-z)*f
end
return M
