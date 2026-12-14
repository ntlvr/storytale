-- E3.1 · Попутчики по навыку Персонажи (решение PV 14.12.2026, пороги «Го»).
--
-- Зачем: Персонажи решают, кого автор вписал рядом с героем ДО симуляции. Дальше
-- попутчик живёт по правилам мира: его отношение к герою складывается из выборов
-- игрока на развилках (совпал ли поступок с тем, что попутчику по душе — канал liked).
--   Персонажи < 40   — попутчиков нет (мир как в E3.1 до этого модуля);
--   Персонажи 40–69  — один попутчик со своим желанием. Он выручает героя при срыве,
--                      который мир и так исправляет (подача: кто именно помог), и уходит,
--                      если два акта подряд игрок выбирает не то, что ему по душе;
--   Персонажи ≥ 70   — до двух попутчиков с характером. На каждый поступок не по душе
--                      попутчик спорит с героем (сцена «спор»). В начале акта 3, после
--                      третьего выбора, арка решается из конфликта (отношение rel = +1 за
--                      поступок по душе, −1 за спор, за три акта выходит −3, −1, +1 или +3):
--                        rel = +3 — верен: подмога (срок развязки на такт позже, у героя
--                                   есть лишний час); в стычке акта 3 может закрыть героя
--                                   собой (жертва, невосполнимая потеря 'союзник');
--                        rel = +1 — остаётся рядом, как был (выручает при срывах);
--                        rel = −1 — уходит своей дорогой после споров;
--                        rel = −3 — предаёт: злодей узнаёт план, развязка на такт раньше,
--                                   невосполнимая потеря 'предательство'.
-- По душе попутчику два канала из четырёх, поэтому крайние исходы (все три по душе / ни
-- одного) примерно равновероятны: подмога и предательство уравновешивают друг друга по доле
-- побед (lab.lua depthStats, python e3.py --depth).
--
-- Связи: вызывается из sim/e3core.lua — Q.design (M.new), Q.join (после выбора акта 1),
-- Q.help (поправимый срыв в attempt, вместо подачи автора), Q.actEnd (конец актов 1–2),
-- Q.act3 (после выбора акта 3), Q.clash (стычка в succeed), Q.reserve (запас карточек).
-- Тексты — sim/e3arcs.lua (p.party). Поля — docs/e3-contract.md, «Глубина замысла».
--------------------------------------------------------------------------------
local Q={}
local function C() return require 'sim.e3core' end
local function rnd(v,...) return C().rnd(v,'party',...) end
local floor=math.floor
local tier=require('sim.e3plan').tier

local function data(p,id) for _,c in ipairs(p.party or {}) do if c.id==id then return c end end end

--------------------------------------------------------------------------------
-- Q.design: кто идёт с героем (Персонажи = args[5]). Пишет v.design.cast/companions и
-- v.party[i] = {id, rel, ignored, state, fact}. state: planned → with → left / loyal /
-- betrayed / dead. Порядок кандидатов — по ключу 'party','pick' (одинаков во всех ветках).
--------------------------------------------------------------------------------
function Q.design(v,p)
 local d=v.design
 local t=tier(v.args[5])
 d.cast=t d.companions=0
 v.party={} v.helps={}
 if t==0 or not p.party or #p.party==0 then return end
 -- Ступень 1 — один попутчик; ступень 2 — два с шансом 0,7, иначе один («до двух»).
 local count=t==1 and 1 or (rnd(v,'count')<.7 and 2 or 1)
 local order={}
 for i,c in ipairs(p.party) do order[i]={i=i,id=c.id,w=rnd(v,'pick',c.id)} end
 table.sort(order,function(a,b) if a.w==b.w then return a.i<b.i end return a.w>b.w end)
 for i=1,math.min(count,#order) do v.party[i]={id=order[i].id,rel=0,ignored=0,state='planned'} end
 d.companions=#v.party
end

-- Попутчики рядом с героем (верный тоже рядом).
local function near(m) return m.state=='with' or m.state=='loyal' end

-- Q.join: попутчики появляются сразу после выбора акта 1 (узел a). Одна сцена на всех,
-- ребро «встреча» от выбора; факт party/<id>='с героем' знает герой.
function Q.join(v,p,a)
 if #v.party==0 then return end
 local core=C()
 local names,bodies={},{}
 for _,m in ipairs(v.party) do
  local c=data(p,m.id)
  names[#names+1]=c.name bodies[#bodies+1]=c.join
 end
 local n=core.extra(v,p,core.node(v,'companion','попутчик',#names==1 and names[1] or 'Попутчики',table.concat(bodies,' ')),'party/join','char')
 n.why='встреча' n.party=true
 core.edge(v,a.id,n.id,'trace','встреча',true)
 for _,m in ipairs(v.party) do
  m.state='with'
  m.fact=core.put(v,n,'party/'..m.id,'с героем',{'lead','party/'..m.id}).id
 end
 v.joined=true
end

-- Q.help: поправимый срыв (мир уже решил, что цель будет достигнута в этот же такт) подаёт
-- попутчик, а не случай: «Выручает Ивар.» и ребро «помощь» от его появления. Мир тот же.
-- Вход: n — сцена попытки. Выход: n или nil (попутчика нет — подачу решает автор).
function Q.help(v,p,n)
 local core=C()
 for _,m in ipairs(v.party or {}) do
  local f=near(m) and v.history[m.fact]
  if f and f.tick<n.tick then
   n.body=n.body..' '..data(p,m.id).help
   n.helped=m.id n.why='помощь попутчика'
   core.use(v,n,f,'need','помощь')
   return n
  end
 end
end

-- Сцена попутчика (уход, спор, подмога, предательство). pair — {название, текст}.
local function scene(v,p,m,pair,key,why,a)
 local core=C()
 local n=core.extra(v,p,core.node(v,'companion','попутчик',pair[1],pair[2]),'party/'..key..'/'..m.id,'char')
 n.why=why n.party=true
 if a then core.edge(v,a.id,n.id,'trace',why,true) end
 core.use(v,n,v.history[m.fact],'need','был рядом')
 return n
end

-- Отношение попутчика к выбору акта: +1, если канал поступка ему по душе, иначе −1.
local function judge(p,m,channel)
 local c=data(p,m.id)
 local liked=false
 for _,x in ipairs(c.liked) do if x==channel then liked=true end end
 if liked then m.rel=m.rel+1 m.ignored=0 return true end
 m.rel=m.rel-1 m.ignored=m.ignored+1
 return false
end

--------------------------------------------------------------------------------
-- Q.actEnd: конец актов 1–2 (вызов из e3core.M.choose; a — сцена выбора, channel — его канал).
-- Ступень 1: попутчик уходит, если его игнорировали два акта подряд.
-- Ступень 2: на поступок не по душе — спор (сцена и факт отношения party/<id>/rel).
--------------------------------------------------------------------------------
function Q.actEnd(v,p,act,a,channel)
 local core=C()
 for _,m in ipairs(v.party or {}) do
  if m.state=='with' then
   local c=data(p,m.id)
   local liked=judge(p,m,channel)
   if v.design.cast==1 then
    if m.ignored>=2 then
     local n=scene(v,p,m,c.leave,'leave','уход',a)
     core.put(v,n,'party/'..m.id,'ушёл',{'lead'})
     m.state='left'
    end
   elseif not liked then
    local old=core.knows(v,'party/'..m.id..'/rel')
    local n=scene(v,p,m,c.argue,'argue'..act,'спор',a)
    if old then core.use(v,n,old,'trace','старый спор') end
    core.put(v,n,'party/'..m.id..'/rel',m.rel,{'lead','party/'..m.id})
   end
  end
 end
end

--------------------------------------------------------------------------------
-- Q.act3: после выбора акта 3 (a, channel) арка попутчика решается из конфликта
-- (ступень 2). Срок развязки v.due[3] к этому моменту уже назначен — подмога и
-- предательство сдвигают его на такт. Вызов из e3core.M.choose до погони акта 3.
--------------------------------------------------------------------------------
function Q.act3(v,p,a,channel)
 if v.design.cast~=2 then return end
 local core=C()
 for _,m in ipairs(v.party) do
  if m.state=='with' then
   local c=data(p,m.id)
   judge(p,m,channel)
   local grudge=core.knows(v,'party/'..m.id..'/rel')
   if m.rel>=3 then
    local n=scene(v,p,m,c.rescue,'rescue','подмога',a)
    v.due[3]=v.due[3]+1
    m.state='loyal'
    v.helps[#v.helps+1]=core.put(v,n,'party/'..m.id,'подмога',{'lead'}).id
   elseif m.rel<=-3 then
    local n=scene(v,p,m,c.betray,'betray','предательство',a)
    if grudge then core.use(v,n,grudge,'trace','обида') end
    v.due[3]=v.due[3]-1
    m.state='betrayed'
    core.lose(v,p,n,'party/'..m.id,'предательство')
   elseif m.rel<=-1 then
    local n=scene(v,p,m,c.leave,'leave','уход',a)
    if grudge then core.use(v,n,grudge,'trace','обида') end
    core.put(v,n,'party/'..m.id,'ушёл',{'lead'})
    m.state='left'
   end
   -- rel = +1: попутчик остаётся рядом без отдельной сцены.
  end
 end
end

-- Q.clash: стычка (обход преграды x) в акте 3 — верный попутчик закрывает героя собой с
-- шансом 0,5 (ключ по попутчику). Тогда рана не пишется. Вызов из e3core.succeed.
function Q.clash(v,p,x)
 if #v.path~=2 then return false end
 for _,m in ipairs(v.party or {}) do
  if m.state=='loyal' and rnd(v,'sacrifice',m.id)<.5 then
   local core=C()
   x.body=x.body..' '..data(p,m.id).sacrifice
   x.sacrifice=m.id
   m.state='dead'
   core.lose(v,p,x,'party/'..m.id,'союзник')
   return true
  end
 end
 return false
end

-- Q.final: финал (узел n) читает, где теперь каждый попутчик — последняя версия
-- party/<id> (с героем, ушёл, подмога). Предательство и жертва уже в потерях (v.cost).
-- Так сцены попутчиков ложатся на красную нить, а не в воду. Вызов из e3core.finale.
function Q.final(v,p,n)
 local core=C()
 for _,m in ipairs(v.party or {}) do
  local f=m.state~='betrayed' and m.state~='dead' and core.knows(v,'party/'..m.id)
  if f and f.tick<n.tick then core.use(v,n,f,'trace','попутчик') end
 end
end

-- Запас карточек: сцена появления (если ещё не было) и по одной сцене развязки арки
-- (уход, подмога или предательство) на каждого попутчика, чья арка не решена (верхняя граница).
function Q.reserve(v)
 local r=0
 for _,m in ipairs(v.party or {}) do
  if m.state=='planned' or m.state=='with' then r=r+1 end
 end
 if #(v.party or {})>0 and not v.joined then r=r+1 end
 return r
end

return Q
