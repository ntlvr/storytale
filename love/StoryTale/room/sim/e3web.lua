-- E3.1 · «Ткань мира»: насколько большой мир автор вписал в замысел (решение PV 15.12.2026:
-- «новичок не сможет огромный мир сделать, профессионал легко»; цель 12 / ~35 / ~90 сцен при
-- навыках 20 / 50 / 90).
--
-- Зачем: навык решает, ЧТО автор вписал в паспорт до симуляции — сколько вокруг героя живых
-- людей со своими заботами, сколько подручных у противника, как громко мир откликается на
-- события и сколько разговоров между лицами из разных линий. Дальше всё это живёт само, по
-- ключевой случайности (rnd с префиксом 'web'), как попутчики (e3party) и план злодея (e3plan).
--
-- ИСХОД НЕ МЕНЯЕТСЯ. Сцены этого модуля пишут только факты 'web/…', которые ни герой, ни
-- противник, ни судьбы не читают; они лишь опираются на факты главной линии (рёбра «был
-- рядом», «отклик», «по плану»). Поэтому доля побед от навыков не зависит (lab.lua stats,
-- python e3.py --stats), а при всех четырёх навыках < 40 истории совпадают с прежними.
--
-- Источники сцен (ступени как у e3plan.tier: < 40 / 40–69 / ≥ 70):
--   Персонажи (args[5]) → побочные линии: второстепенное лицо со своим желанием и 6 сценами
--                         (завязка, 4 шага, развязка). 0 / 2 / 4 + 1 за каждые 10 выше 70 (до 6).
--   Сюжет (args[4])     → подручные противника: по куску плана на акт (3 сцены).
--                         0 / 1 / 2 + 1 за каждые 15 выше 70 (до 3).
--   Креативность (args[3]) → отклики мира на события акта. 0 / 1 / 2 + 1 за каждые 10 выше 70 (до 4) на акт.
--   Диалоги (args[8])   → разговоры лиц из разных линий. 0 / 1 / 2 + 1 за каждые 15 выше 70 (до 3) на акт.
-- Итого при всех 90: 36 + 9 + 12 + 9 ≈ 66 сцен сверх главной линии (~18).
--
-- Связи: вызывается из sim/e3core.lua — W.design (M.new), W.act (M.choose, конец акта, до
-- необязательных сцен автора), W.final (finale: развязки линий и подручных — часть ответа
-- «чем всё кончилось», поэтому они на красной нити, а отклики, которые никто не прочёл, —
-- вода). Тексты — sim/e3webdata.lua. Автор (e3author.room) этих сцен не считает: его
-- необязательные сцены остаются такими же, как без ткани мира.
-- Поля: v.web = {lines, crew, echo, talk, n}; узлы — флаг n.web. См. docs/e3-contract.md.
local W={}
local function C() return require 'sim.e3core' end
local function rnd(v,...) return C().rnd(v,'web',...) end
local floor,min=math.floor,math.min
local DATA=require 'sim.e3webdata'

-- Число по ступени навыка s: 0 ниже 40, mid при 40–69, top + шаг выше 70 (до cap).
local function count(s,mid,top,step,cap)
 s=tonumber(s) or 0
 if s<40 then return 0 elseif s<70 then return mid end
 return min(cap,top+floor((s-70)/step))
end
W.count=count

--------------------------------------------------------------------------------
-- W.design: что автор вписал в мир (из M.new, после P/Q.design). Порядок лиц и подручных —
-- по ключу 'web','pick' (одинаков во всех ветках). Пишет v.web; сцен ещё нет.
--   lines[i] = {d=номер лица в наборе, start=акт завязки, done=сколько сцен прожито,
--               last=последний факт линии, talk=факт разговора, который прочтёт следующая сцена}
--   crew[i]  = {d=номер подручного, last=последний факт}
--------------------------------------------------------------------------------
function W.design(v,p)
 local a=v.args
 local pool=DATA[a[1]]
 v.web={lines={},crew={},echo=0,talk=0,n=0}
 -- Короткая форма (№33, args[16]='short') — одна проблема без побочных линий.
 if not pool or p.format=='short' then return end
 local w=v.web
 local nl=count(a[5],2,4,10,6)
 local nc=count(a[4],1,2,15,3)
 w.echo=count(a[3],1,2,10,4)
 w.talk=count(a[8],1,2,15,3)
 local function order(list,salt)
  local o={}
  for i=1,#list do o[i]={i=i,w=rnd(v,'pick',salt,i)} end
  table.sort(o,function(x,y) if x.w==y.w then return x.i<y.i end return x.w>y.w end)
  return o
 end
 local fo=order(pool.folk,'folk')
 -- Нечётные линии завязываются в акте 1, чётные — в акте 2 (мир разрастается по ходу).
 for i=1,min(nl,#fo) do w.lines[i]={d=fo[i].i,start=i%2==1 and 1 or 2,done=0} end
 local co=order(pool.crew,'crew')
 for i=1,min(nc,#co) do w.crew[i]={d=co[i].i} end
 v.design.web=#w.lines v.design.crew=#w.crew v.design.echo=w.echo v.design.talk=w.talk
end

-- Акт каждой из 6 сцен линии: завязка в акте 1 → {1,1,2,2,3,3}; в акте 2 → {2,2,2,3,3,3}.
local STAGES={[1]={1,1,2,2,3,3},[2]={2,2,2,3,3,3}}

-- Прожить сцену ткани мира: узел, тир (качество подачи — по навыку источника), счётчик.
local function scene(v,kind,who,title,body,key,skill,why)
 local c=C()
 local n=c.live(v,c.node(v,kind,who,title,body),'web/'..key,skill)
 n.web=true n.why=why
 v.web.n=v.web.n+1
 return n
end

-- Сцены главной линии этого акта, которые что-то записали (на них опирается отклик мира).
local function mainScenes(v,act)
 local list={}
 for _,id in ipairs(v.lived) do
  local n=v.nodes[id]
  if n.act==act and not n.web and n.kind~='final' and n.writes[1] then list[#list+1]=n end
 end
 return list
end
local function pick(v,list,...) if #list==0 then return nil end return list[1+floor(rnd(v,...)*#list)%#list] end

--------------------------------------------------------------------------------
-- W.act: сцены ткани мира в конце акта act (после хода противника и попутчиков).
-- Порядок: завязки линий этого акта → отклики мира → разговоры → остальные сцены линий →
-- кусок плана каждого подручного. Каждая сцена опирается на прошлое (use: причина раньше).
--------------------------------------------------------------------------------
function W.act(v,p,act)
 local w=v.web
 if not w or (#w.lines==0 and #w.crew==0 and w.echo==0 and w.talk==0) then return end
 local c=C()
 local pool=DATA[v.args[1]]
 local main=mainScenes(v,act)
 local echoes={}
 -- Одна сцена линии i. Завязка опирается на сцену главной линии («был рядом»), шаги — на
 -- прошлую сцену своей линии, разговор и иногда на отклик мира или главную сцену акта.
 local function stage(i,L)
  local d=pool.folk[L.d]
  local k=L.done+1
  local last=k==6
  local text,title
  if last then
   local good=rnd(v,'end',i)<.6
   text=good and d[5] or d[6] title=good and 'Удача: '..d[2] or 'Неудача: '..d[2]
  else
   text=d[4][k] title=k==1 and d[1] or d[2]..': '..d[3]
  end
  local n=scene(v,'side','персонаж',title,text,'line/'..L.d..'/'..k,'char',k==1 and 'завязка побочной линии' or last and 'развязка побочной линии' or 'побочная линия')
  n.line=i
  if k==1 then
   local m=pick(v,main,'cause',i)
   if m then c.use(v,n,v.history[m.writes[1]],'trace','был рядом') end
  else
   c.use(v,n,v.history[L.last],'need',d[2])
   if L.talk then c.use(v,n,v.history[L.talk],'trace','разговор') L.talk=nil
   elseif #echoes>0 and rnd(v,'echo-read',i,k)<.5 then c.use(v,n,pick(v,echoes,'echo-pick',i,k),'trace','отклик')
   elseif rnd(v,'main-read',i,k)<.35 then
    local m=pick(v,main,'main',i,k)
    if m then c.use(v,n,v.history[m.writes[1]],'trace','слышал') end
   end
  end
  local f=c.put(v,n,'web/line/'..i..'/'..k,last and (title:match('^Удача') and 'удача' or 'неудача') or true,{'lead'})
  L.last=f.id L.done=k
 end
 -- 1. Завязки линий этого акта.
 for i,L in ipairs(w.lines) do if L.start==act and L.done==0 then stage(i,L) end end
 -- 2. Отклики мира на события акта (Креативность).
 for k=1,w.echo do
  local m=pick(v,main,'echo',act,k)
  if m then
   local idx=1+floor(rnd(v,'echo-text',act,k)*#pool.echo)%#pool.echo
   local n=scene(v,'echo','мир','Отклик мира',pool.echo[idx]:format(m.title),'echo/'..act..'/'..k,'cre','отклик мира')
   c.use(v,n,v.history[m.writes[1]],'trace','отклик')
   echoes[#echoes+1]=c.put(v,n,'web/echo/'..act..'/'..k,m.title,{'lead'})
  end
 end
 -- 3. Разговоры лиц из разных линий, которые уже начались и ещё не кончились (Диалоги).
 for k=1,w.talk do
  local open={}
  for i,L in ipairs(w.lines) do if L.done>=1 and L.done<6 then open[#open+1]=i end end
  if #open>=2 then
   local x=1+floor(rnd(v,'talk-a',act,k)*#open)%#open
   local y=1+floor(rnd(v,'talk-b',act,k)*(#open-1))%(#open-1)
   if y>=x then y=y+1 end
   local A,B=w.lines[open[x]],w.lines[open[y]]
   local da,db=pool.folk[A.d],pool.folk[B.d]
   local idx=1+floor(rnd(v,'talk-text',act,k)*#DATA.talk)%#DATA.talk
   local n=scene(v,'talk','персонаж','Разговор: '..da[2]..' и '..db[2],DATA.talk[idx]:format(da[2],db[2]),'talk/'..act..'/'..k,'dia','разговор лиц')
   c.use(v,n,v.history[A.last],'need',da[2])
   c.use(v,n,v.history[B.last],'need',db[2])
   local f=c.put(v,n,'web/talk/'..act..'/'..k,true,{'lead'})
   A.talk=f.id B.talk=f.id
  end
 end
 -- 4. Остальные сцены линий, назначенные на этот акт.
 for i,L in ipairs(w.lines) do
  local acts=STAGES[L.start]
  while L.done<6 and acts[L.done+1]==act do stage(i,L) end
 end
 -- 5. Подручные противника: по куску плана на акт (Сюжет). Опираются на свой прошлый
 -- кусок и на последний случившийся шаг плана противника («по плану»).
 for i,R in ipairs(w.crew) do
  local d=pool.crew[R.d]
  local n=scene(v,'action',p.other.role,d[1],d[2][act],'crew/'..R.d..'/'..act,'plot','подручный')
  n.crew=i
  if R.last then c.use(v,n,v.history[R.last],'need',d[1]) end
  for k=min(act,3),1,-1 do
   local f=c.knows(v,'plan'..k)
   if f and f.tick<n.tick then c.use(v,n,f,'trace','по плану') break end
  end
  R.last=c.put(v,n,'web/crew/'..i..'/'..act,true,{'other'}).id
 end
end

--------------------------------------------------------------------------------
-- W.final: финал читает развязки побочных линий и последний кусок каждого подручного —
-- эпилог «что стало со всеми». Иначе целые линии были бы водой.
--------------------------------------------------------------------------------
function W.final(v,p,n)
 local w=v.web
 if not w then return end
 local pool=DATA[v.args[1]]
 local c=C()
 for _,L in ipairs(w.lines) do
  if L.last then c.use(v,n,v.history[L.last],'trace','что стало: '..pool.folk[L.d][2]) end
 end
 for _,R in ipairs(w.crew) do
  if R.last then c.use(v,n,v.history[R.last],'trace','подручный: '..pool.crew[R.d][1]) end
 end
end

return W
