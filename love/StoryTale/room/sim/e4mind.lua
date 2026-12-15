-- E4 · Разум персонажа: упрощённый GOAP (планирование от цели) по СОБСТВЕННЫМ знаниям.
--
-- Зачем: каждый агент сам решает, что делать дальше. Планировщик идёт назад от цели:
-- «чтобы X, нужно Y; чтобы Y, нужно Z», выбирает самый дешёвый способ и возвращает ПЕРВЫЙ
-- шаг. План пересчитывается каждый такт, поэтому он ломается и перестраивается сам, когда
-- мир меняется (украли, соврали, схватили, умер нужный человек).
--
-- Главное: планирует по убеждениям agent.bel, а не по правде мира. Кто поверил лжи — идёт
-- не туда; кто не знает — спрашивает. Поэтому обман и устаревшие сведения реально влияют.
-- (Исключение — то, что персонаж держит в руках, и общеизвестное: где кто живёт, что в
-- сокровищнице хранят под ключом.)
--
-- Связи (кто зовёт → что отдаёт):
--   sim/e4sim.lua — зовёт M.decide(W,a) каждый такт → шаг {act=..., ..., why=..., cause={...}};
--   sim/e4act.lua — исполняет шаг; там же ответы других (продать ли, соврать ли);
--   sim/e4world.lua — цели a.goals, черты a.t, знания a.bel (формат там же, M.know).
--
-- Формат шага: act — имя действия из e4act.ACT; поля зависят от act (who, item, loc, pay...);
-- why — человекочитаемое «зачем» (идёт в журнал); cause — номера событий, из которых
-- взяты использованные знания (причинность для будущего графа, как reads/writes в E3).
--
-- Стоимость = такты пути + такты действия + «цена совести и риска» из черт характера.
-- Числа ниже — стартовые прикидки эксперимента, не баланс.

local U=require 'sim.e4util'
local M={}

local DEPTH=3        -- глубина разворачивания предусловий (цель → ключ → деньги на ключ)
local UNKNOWN=7      -- надбавка к цене, если неизвестно, где вещь: «сначала узнать» стоит ~7 тактов
local GUARD_FEAR=12  -- надбавка разыскиваемому за вход туда, где стража

--------------------------------------------------------------------------------
-- Мелкие чтения знаний.
--------------------------------------------------------------------------------
-- Где агент a думает, что лежит предмет it: 'a<id>' (у кого), 'l<loc>' (где), nil — не знает.
function M.where(a,it) local b=a.bel['it:'..it] return b and b.v,b end
local function holderOf(v) if v and v:sub(1,1)=='a' then return tonumber(v:sub(2)) end end
local function locIn(v) if v and v:sub(1,1)=='l' then return tonumber(v:sub(2)) end end
M.holderOf,M.locIn=holderOf,locIn

-- Где a думает найти агента x (локация) или nil, если потерял след.
function M.posOf(a,x)
 local b=a.bel['pos:'..x.id]
 if b then return b.v>0 and b.v or nil end
 return x.home
end

-- Нужен ли предмет it агенту x самому (тогда он не продаст и не отдаст).
-- Источник: цели x (item/items), заказ x.job, «не продаётся» x.hold.
function M.needs(W,x,it)
 if x.hold and x.hold[it] then
  -- «держу, пока не получу X» (маг держит Эликсир, пока не добудет Свиток): получил — уже не держит
  local f=x.holdFor and x.holdFor[it]
  if not (f and W.items[f].holder==x.id) then return true end
 end
 if x.job and x.job.item==it then return true end
 for _,g in ipairs(x.goals) do
  if not g.done then
   if g.item==it then return true end
   if g.items then for _,y in ipairs(g.items) do if y==it then return true end end end
  end
 end
 return false
end

-- Нужна ли вещь x для его собственной цели (а не «храню по долгу»). Для подкупа.
function M.goalNeeds(x,it)
 for _,g in ipairs(x.goals) do
  if not g.done and (g.item==it) then return true end
  if not g.done and g.items then for _,y in ipairs(g.items) do if y==it then return true end end end
 end
 return x.job and x.job.item==it
end

-- Рычаг давления a на x: долг x перед a, известное a преступление x, тайный замысел x.
-- Выход: строка для журнала («долг», «знает о краже», …) или nil.
function M.leverage(W,a,x)
 local d=a.bel['debt:'..x.id]
 if d and d.v==a.id then return 'долг' end
 if a.bel['killer:'..x.id] then return 'знает об убийстве' end
 if a.bel['assault:'..x.id] then return 'знает о нападении' end
 if a.bel['thief:'..x.id] then return 'знает о краже' end
 if a.bel['secret:'..x.id] then return 'знает тайну прошлого' end -- e4world (и): глубина лиц
 local g=a.bel['goal:'..x.id]
 if g and U.main(x) and U.main(x).secret and U.main(x).kind==g.v then return 'знает тайну' end
end

-- Выгнали ли a из локации l за последние 10 тактов (ставит e4act ACT.search, a.shoo).
function M.shooed(W,a,l) return a.shoo and a.shoo[l] and a.shoo[l]>W.tick-10 end

-- Цена, за которую x продаст предмет: стоимость × (0,6 + жадность) → от 60% до 160%.
function M.price(W,x,item) return math.ceil(item.value*(.6+x.t.greed)) end
-- Плата наёмнику: 40% стоимости вещи + 4 (кража) или 15 (убийство).
function M.fee(item) return item and math.ceil(item.value*.4)+4 or 15 end

-- Держит ли a предмет вида kind (оружие, карта…).
function M.hasKind(W,a,kind)
 for _,it in ipairs(W.items) do if it.holder==a.id and it.kind==kind then return it end end
end
-- Сила в драке: база + 2 за оружие + 1, если цел; ранения ослабляют.
function M.power(W,a) return a.str+(M.hasKind(W,a,'weapon') and 2 or 0)+(a.hp-2) end

-- Знает ли a, кто тут вор (роль) — для найма. Вор известен всем по слухам: «в таверне сидит».
local function thiefFor(W,a,exclude)
 local t=W.byRole.thief
 if t and t~=a and t.alive and not t.jailed and not t.job and t.id~=exclude then return t end
end

-- Цена дороги для a до локации L (с учётом страха стражи, если a в розыске и знает это).
function M.reach(W,a,L)
 if not L then return 999 end
 if a.loc==L then return 0 end
 local d=U.dist(W.map,a.cell,W.locs[L].cell)
 if a.wanted and a.bel['wanted:'..a.id] and W.locs[L].guards then d=d+GUARD_FEAR end
 return d
end

--------------------------------------------------------------------------------
-- Ядро: решить предикат pred для агента a. Выход: цена (nil — не может) и первый шаг
-- (nil при цене 0 — уже выполнено). Предикаты:
--   {'have',it}       — держать предмет;
--   {'gold',n}        — иметь ≥ n монет;
--   {'removed',x}     — агент x мёртв или в темнице (способ зависит от совести a);
-- Выбор: из всех способов берём самый дешёвый. Каждый способ — «нужно быть в L, нужны
-- предусловия pre, затем действие step». Если a не в L — первый шаг «идти в L».
--------------------------------------------------------------------------------
local solve

-- Собрать способ: L — где выполнять (nil — где угодно), pre — список предикатов,
-- base — своя цена действия, step — само действие. Возвращает цену и первый шаг.
local function way(W,a,d,L,pre,base,step)
 local cost,first=base,nil
 for _,p in ipairs(pre or {}) do
  local c,s=solve(W,a,p,d+1)
  if not c then return nil end
  cost=cost+c
  if s and not first then first=s end
 end
 local r=M.reach(W,a,L)
 if r>=999 then return nil end
 cost=cost+r
 if not first then
  if L and a.loc~=L then first={act='go',loc=L,why=step.why,cause=step.cause,next=step}
  else first=step end
 end
 return cost,first
end

local function best(list)
 local bc,bs
 for _,o in ipairs(list) do if o[1] and (not bc or o[1]<bc) then bc,bs=o[1],o[2] end end
 return bc,bs
end

-- Предикат «держать предмет».
local function solveHave(W,a,it,d)
 local item=W.items[it]
 if item.holder==a.id then return 0 end
 if d>DEPTH then return nil end
 local v,b=M.where(a,it)
 local cause=b and b.ev>0 and {b.ev} or nil
 local opts={}
 local function add(c,s) if c then opts[#opts+1]={c,s} end end
 local h,l=holderOf(v),locIn(v)
 local T=a.t

 if not v then
  -- Не знает, где вещь: спросить того, кто рядом; послушать слухи в месте сведений;
  -- обыскать тайник (опасное место/убежище/башню), где ещё не искал.
  for _,x in ipairs(W.agents) do
   if x~=a and x.alive and not x.jailed and x.loc and x.loc==a.loc and not a.asked[x.id..':'..it] then
    add(1+UNKNOWN,{act='ask',who=x.id,item=it,why='узнать, где '..item.nom})
   end
  end
  -- E4.6: никого рядом — сходить расспросить того, кого ещё не спрашивал (раньше герой в таком
  -- случае «ждал вестей» десятки тактов: в варианте замысла «через сокровищницу» побеждал в 5% книг).
  -- Дороже, чем спросить рядом: +3 и путь. Только тех, чьё место знает (M.posOf).
  for _,x in ipairs(W.agents) do
   if x~=a and x.alive and not x.jailed and not a.asked[x.id..':'..it] then
    local L=M.posOf(a,x)
    if L and L~=a.loc then add(way(W,a,d,L,nil,4+UNKNOWN,{act='ask',who=x.id,item=it,why='расспросить '..U.decl(x.name,x.sex,'a')..', где '..item.nom})) end
   end
  end
  for _,L in ipairs(W.locs) do
   if L.type=='info' and (a.heard[L.id] or -99)<W.tick-12 then
    add(way(W,a,d,L.id,nil,1+UNKNOWN,{act='listen',loc=L.id,item=it,why='разузнать, где '..item.nom}))
   end
   if L.hide and not a.searched[L.id..':'..it] and (T.courage>.4 or not L.danger) and not M.shooed(W,a,L.id) then
    add(way(W,a,d,L.id,nil,3+UNKNOWN+(L.danger and 3 or 0),{act='search',loc=L.id,item=it,why='поискать '..item.acc..' наугад'}))
   end
  end
  -- Магия (блок 5): маг видит в зеркале воды, где вещь, — но колдовство отнимает силы (рана, e4act
  -- ACT.scry). Сам маг гадает, пока у него больше 1 здоровья; чужому — за 3 монеты и если не враг.
  -- Цена 3+UNKNOWN (+путь к магу): дороже, чем спросить того, кто рядом, дешевле обыска наугад.
  local mg=W.byRole.mage
  if mg and mg.alive and not mg.jailed and mg.hp>1 and not a.asked['scry:'..it] then
   if a==mg then add(2+UNKNOWN,{act='scry',item=it,why='увидеть в зеркале воды, где '..item.nom})
   elseif a.gold>=3 and (mg.rel[a.id] or 0)>-.3 then
    local L=M.posOf(a,mg)
    if L then add(way(W,a,d,L,nil,3+UNKNOWN,{act='scry',who=mg.id,item=it,why='просить '..U.decl(mg.name,mg.sex,'a')..' поворожить, где '..item.nom})) end
   end
  end
  return best(opts)
 end

 if l then
  local L=W.locs[l]
  if item.vault and l==item.loc and L.vault then
   -- В сокровищнице: свой человек (казначей, правитель) берёт сам, прочим нужен ключ.
   if a.role=='keeper' or a.id==W.rulerId then
    add(way(W,a,d,l,nil,1,{act='take',item=it,loc=l,why='взять '..item.acc..' из сокровищницы',cause=cause}))
   else
    local key=W.byKey.key
    if key and key.id~=it then
     add(way(W,a,d,l,{{'have',key.id}},2,{act='take',item=it,loc=l,why='открыть сокровищницу и взять '..item.acc,cause=cause}))
    end
   end
  elseif (b and b.hidden or (item.hidden and item.loc==l)) and M.shooed(W,a,l) then
   -- Отсюда только что выгнали: ждём (или ищем другой путь — кража у владельца и т.п.).
  elseif b and b.hidden or (item.hidden and item.loc==l) then
   add(way(W,a,d,l,nil,3+(L.danger and 3 or 0),{act='search',loc=l,item=it,why='найти '..item.acc,cause=cause}))
  else
   add(way(W,a,d,l,nil,1,{act='take',item=it,loc=l,why='забрать '..item.acc,cause=cause}))
  end
  return best(opts)
 end

 -- У агента x.
 local x=W.agents[h]
 if not x or x==a then return nil end
 local L=M.posOf(a,x)
 if not L or x.jailed then
  -- потерял след владельца: расспросить, где он (как «не знаю где вещь», но о человеке)
  for _,y in ipairs(W.agents) do
   if y~=a and y~=x and y.alive and y.loc==a.loc and not a.asked[y.id..':p'..x.id] then
    add(2+UNKNOWN,{act='askpos',who=y.id,target=x.id,why='узнать, где '..x.name})
   end
  end
  if #opts==0 then add(UNKNOWN+6,{act='wait',why='ищет след '..U.decl(x.name,x.sex,'g')}) end
  return best(opts)
 end
 local need=M.needs(W,x,it)
 local mine=a.rel[x.id] or 0
 -- 1) Обмен: у a есть то, что нужно x (и не нужно самому a).
 for _,g in ipairs(W.items) do
  if g.holder==a.id and M.needs(W,x,g.id) and not M.needs(W,a,g.id) then
   add(way(W,a,d,L,nil,1,{act='swap',who=x.id,item=it,give=g.id,why='выменять '..item.acc..' на '..g.acc,cause=cause}))
  end
 end
 -- 1б) Обмен «сначала добуду то, что ему нужно»: x держится за вещь, пока не получит g
 -- (маг: Эликсир — за Свиток). Предусловие — добыть g (по своим знаниям), затем обменять.
 for _,g in ipairs(W.items) do
  if g.id~=it and not g.gone and g.holder~=a.id and g.holder~=x.id and M.needs(W,x,g.id) and not M.needs(W,a,g.id) and (x.hold or {})[it] then
   add(way(W,a,d,L,{{'have',g.id}},2,{act='swap',who=x.id,item=it,give=g.id,why='выменять '..item.acc..' на '..g.acc,cause=cause}))
  end
 end
 -- Правитель не продаёт и не даёт в долг королевскую печать и регалии (ревью PV: «выкупил у
 -- короля печать» — так не бывает): у него их можно только украсть или выманить подлогом.
 if x.id==W.rulerId and (item.kind=='seal' or item.kind=='regalia') then need=true end
 if not need then
  -- 2) Купить.
  local p=M.price(W,x,item)
  add(way(W,a,d,L,{{'gold',p}},1+p/8,{act='buy',who=x.id,item=it,price=p,why='купить '..item.acc,cause=cause}))
  -- 2б) Взять в долг под обещание (денег нет, но x хоть немного доверяет): заплатить через 15 тактов.
  -- Бесчестный обещает легко и часто не платит — так рождается предательство доверия (e4sim promises).
  if a.gold<p and (x.rel[a.id] or 0)>=0 and not (a.promises and a.promises[x.id]) then
   add(way(W,a,d,L,nil,3+T.honesty*3,{act='promise',who=x.id,item=it,price=p+3,why='выпросить '..item.acc..' под обещание заплатить',cause=cause}))
  end
  -- 3) Попросить по дружбе.
  if mine>=.4 then add(way(W,a,d,L,nil,2,{act='beg',who=x.id,item=it,why='попросить '..item.acc,cause=cause})) end
 elseif x.hold and x.hold[it] and not M.goalNeeds(x,it) then
  -- 2в) Подкуп: вещь x хранит по долгу (ключ, печать), а не для своей цели. Плата — стоимость ×
  -- (1 + 2·верность): верного купить дорого. Согласие решает жадность против верности (e4act bribe).
  local p=math.ceil(item.value*(1+2*x.t.loyalty))
  if T.honesty<.6 then add(way(W,a,d,L,{{'gold',p}},3+p/8,{act='bribe',who=x.id,item=it,price=p,why='подкупить '..U.decl(x.name,x.sex,'a')..' ради '..item.gen,cause=cause})) end
 end
 -- 4) Шантаж: долг x передо мной или известное мне преступление/тайна x (рычаг M.leverage).
 local lev=M.leverage(W,a,x)
 if lev and T.honesty<.6 then
  add(way(W,a,d,L,nil,2+T.honesty*4,{act='press',who=x.id,item=it,lev=lev,why='надавить на '..U.decl(x.name,x.sex,'a')..' ('..lev..') и забрать '..item.acc,cause=cause}))
 end
 -- 4б) Угроза: сильный и бесчестный запугивает слабого без драки (не там, где стража).
 if T.honesty<.5 and M.power(W,a)-M.power(W,x)>=1 and not W.locs[L].guards then
  add(way(W,a,d,L,nil,3+T.honesty*6+(1-T.courage)*3,{act='threaten',who=x.id,item=it,why='запугать '..U.decl(x.name,x.sex,'a')..' и забрать '..item.acc,cause=cause}))
 end
 -- 5) Украсть (совесть: честность < 0,5). Цена растёт с честностью и под стражей.
 if T.honesty<.5 then
  local g=W.locs[L].guards and 3 or 0
  -- Каждый провал с этой жертвой дорожает на 5: дважды пойманный переходит к силе или найму.
  local f=(a.fails and a.fails[x.id] or 0)*5
  add(way(W,a,d,L,nil,2+T.honesty*10+g+f,{act='steal',who=x.id,item=it,why='украсть '..item.acc,cause=cause}))
 end
 -- 6) Отнять силой: бесчестный и смелый, или смелый против врага (a.rel < −0,5).
 if (T.honesty<.45 and T.courage>.45) or (mine<-.5 and T.courage>.6) then
  local edge=M.power(W,a)-M.power(W,x)
  if edge>=0 then
   local g=W.locs[L].guards and 6 or 0
   add(way(W,a,d,L,nil,3+(1-T.courage)*6+T.honesty*6+g,{act='rob',who=x.id,item=it,why='отнять '..item.acc..' силой',cause=cause}))
  end
 end
 -- 7) Нанять вора.
 local t=T.honesty<.5 and thiefFor(W,a,x.id)
 if t then
  local fee=M.fee(item)
  add(way(W,a,d,M.posOf(a,t),{{'gold',math.ceil(fee/2)}},2+fee/6,{act='hire',who=t.id,kind='fetch',item=it,victim=x.id,pay=fee,why='нанять '..U.decl(t.name,t.sex,'a')..' добыть '..item.acc,cause=cause}))
 end
 return best(opts)
end

-- Предикат «монет ≥ n».
local function solveGold(W,a,n,d)
 if a.gold>=n then return 0 end
 if d>DEPTH then return nil end
 local short=n-a.gold
 local opts={}
 local function add(c,s) if c then opts[#opts+1]={c,s} end end
 -- Заработать: купец на рынке (+2/такт), трактирщик дома (+1), прочие дома/на рынке (+1 за 2 такта).
 local rate=(a.role=='merchant' and 2) or (a.role=='innkeeper' and 1) or .5
 local where=a.home
 add(way(W,a,d,where,nil,short/rate,{act='work',loc=where,why='подзаработать денег'}))
 -- Продать ненужную вещь купцу.
 local m=W.byRole.merchant
 if m and m~=a and m.alive and not m.jailed then
  for _,it in ipairs(W.items) do
   if it.holder==a.id and not M.needs(W,a,it.id) and math.floor(it.value/2)>=math.min(short,4) then
    add(way(W,a,d,M.posOf(a,m),nil,1,{act='sell',who=m.id,item=it.id,why='продать '..it.acc..' ради денег'}))
   end
  end
 end
 -- Вымогательство: знаю чужую тайну/преступление — требую 8 монет за молчание.
 if a.t.honesty<.5 then
  for _,x in ipairs(W.agents) do
   if x~=a and x.alive and not x.jailed and x.gold>=8 and M.leverage(W,a,x) and W.tick-(a.asked['ext'..x.id] or -99)>=15 then
    local L=M.posOf(a,x)
    if L then add(way(W,a,d,L,nil,3+a.t.honesty*6,{act='extort',who=x.id,why='вытрясти из '..U.decl(x.name,x.sex,'g')..' плату за молчание'})) end
   end
  end
 end
 -- Обчистить богатого: ремесло вора; прочие — только совсем бесчестные (честность < 0,25).
 if a.role=='thief' or a.t.honesty<.25 then
  local rich
  for _,x in ipairs(W.agents) do if x~=a and x.alive and not x.jailed and x.gold>=math.min(short,4) and W.tick-(a.asked['pick'..x.id] or -99)>=10 and (not rich or x.gold>rich.gold) then rich=x end end
  if rich then
   local L=M.posOf(a,rich)
   if L then add(way(W,a,d,L,nil,2+a.t.honesty*10+(W.locs[L].guards and 3 or 0),{act='pick',who=rich.id,why='обчистить кошель '..U.decl(rich.name,rich.sex,'g')})) end
  end
 end
 return best(opts)
end

-- Предикат «x устранён» (мёртв или в темнице). Способ зависит от совести:
--   честные — только разоблачение (улика правителю) или открытый бой с врагом;
--   бесчестные — яд, убийство, наёмник, подлог (подложное письмо с печатью).
local function solveRemoved(W,a,x,d)
 if not x.alive or x.jailed then return 0 end
 if d>DEPTH then return nil end
 local opts={}
 local function add(c,s) if c then opts[#opts+1]={c,s} end end
 local T=a.t
 local R=W.rulerId and W.agents[W.rulerId]
 local L=M.posOf(a,x)
 -- Разоблачение: улика (подлинное письмо о замысле x) → правителю. Если x уже в розыске
 -- (и a это знает) — обвинять снова незачем: остаются только силовые способы.
 local accused=x.wanted and a.bel['wanted:'..x.id]
 if R and R~=x and R~=a and R.alive and not R.jailed and not accused then
  for _,it in ipairs(W.items) do
   if it.kind=='proof' and it.content and it.content.about==x.id then
    local v=M.where(a,it.id)
    if (it.holder==a.id or v) and not it.gone and not a.told[R.id..':'..x.id] then
     add(way(W,a,d,M.posOf(a,R),{{'have',it.id}},2,{act='show',who=R.id,item=it.id,target=x.id,why='показать правителю улику против '..U.decl(x.name,x.sex,'g')}))
    end
   end
  end
  -- Донос без улики: дёшево, но правитель поверит только тому, кому доверяет (e4act).
  if (a.bel['goal:'..x.id] or a.bel['killer:'..x.id] or a.bel['thief:'..x.id]) and not a.told[R.id..':'..x.id] then
   add(way(W,a,d,M.posOf(a,R),nil,6,{act='denounce',who=R.id,target=x.id,why='донести на '..U.decl(x.name,x.sex,'a')}))
  end
  -- Улики нет или её не достать: расспросить людей о x (кто что видел, где бумаги).
  local known=false
  for _,it in ipairs(W.items) do if it.kind=='proof' and it.content and it.content.about==x.id and M.where(a,it.id) and not it.gone then known=true end end
  if not known then
   for _,y in ipairs(W.agents) do
    if y~=a and y~=x and y.alive and not y.jailed and not a.asked[y.id..':x'..x.id] then
     local Ly=M.posOf(a,y)
     if Ly then add(way(W,a,d,Ly,nil,5,{act='inquire',who=y.id,target=x.id,why='расспросить '..U.decl(y.name,y.sex,'a')..' о '..U.decl(x.name,x.sex,'d')})) end
    end
   end
   for _,Lc in ipairs(W.locs) do
    if Lc.type=='info' and (a.heard[Lc.id] or -99)<W.tick-12 then
     add(way(W,a,d,Lc.id,nil,6,{act='listen',loc=Lc.id,why='собрать слухи о '..U.decl(x.name,x.sex,'d')}))
    end
   end
  end
  -- Улика в руках, но к правителю не пробиться (в розыске): доверить её союзнику.
  if a.wanted then
   for _,it in ipairs(W.items) do
    if it.holder==a.id and it.kind=='proof' and it.content and it.content.about==x.id then
     for _,y in ipairs(W.agents) do
      if y~=a and y~=x and y.alive and not y.jailed and not y.wanted and (a.rel[y.id] or 0)>=.3 and y.t.honesty>.5 then
       local Ly=M.posOf(a,y)
       if Ly then add(way(W,a,d,Ly,nil,2,{act='give',who=y.id,item=it.id,why='доверить '..it.acc..' '..U.decl(y.name,y.sex,'d')})) end
      end
     end
    end
   end
  end
  -- Подлог: бесчестный с печатью пишет подложное письмо против x и показывает правителю.
  if T.honesty<.3 and W.byKey.seal and not a.told[R.id..':'..x.id] then -- один подлог на пару (ACT.forge ставит told)
   add(way(W,a,d,M.posOf(a,R),{{'have',W.byKey.seal.id}},4,{act='forge',who=R.id,target=x.id,why='подделать письмо против '..U.decl(x.name,x.sex,'g')}))
  end
 end
 if L then
  local edge=M.power(W,a)-M.power(W,x)
  local g=W.locs[L].guards and 6 or 0
  -- Яд: тихо, нужен флакон.
  if T.honesty<.35 and W.byKey.poison then
   add(way(W,a,d,L,{{'have',W.byKey.poison.id}},2,{act='poison',who=x.id,why='отравить '..U.decl(x.name,x.sex,'a')}))
  end
  -- Бой насмерть: бесчестный или против заклятого врага (rel < −0,6), только при перевесе.
  -- Перевеса нет, но есть оружие, которое его даст (+2) — сначала добыть оружие.
  if (T.honesty<.35 or ((a.rel[x.id] or 0)<-.6 and T.courage>.6)) then
   local wpn=W.byKey.sword
   local fight={act='attack',who=x.id,why=(T.honesty<.35 and 'убить ' or 'сразиться с ')..U.decl(x.name,x.sex,T.honesty<.35 and 'a' or 'i')}
   if edge>=1 then add(way(W,a,d,L,nil,4+(1-T.courage)*8+g,fight))
   elseif edge>=-1 and wpn and not wpn.gone and wpn.holder~=a.id then
    add(way(W,a,d,L,{{'have',wpn.id}},6+(1-T.courage)*8+g,fight))
   end
  end
 end
 -- Наёмный убийца.
 local t=T.honesty<.35 and thiefFor(W,a,x.id)
 if t then add(way(W,a,d,M.posOf(a,t),{{'gold',8}},6,{act='hire',who=t.id,kind='kill',victim=x.id,pay=M.fee(nil),why='нанять '..U.decl(t.name,t.sex,'a')..' убить '..U.decl(x.name,x.sex,'a')})) end
 return best(opts)
end

function solve(W,a,p,d)
 if p[1]=='have' then return solveHave(W,a,p[2],d)
 elseif p[1]=='gold' then return solveGold(W,a,p[2],d)
 elseif p[1]=='removed' then return solveRemoved(W,a,W.agents[p[2]],d) end
end
M.solve=solve

--------------------------------------------------------------------------------
-- Цель → (итог, цена, первый шаг). Вызывает M.decide.
-- Итог (E4.2, ревью Codex 3.3): false — цель активна; true — ДОСТИГНУТА (желаемое состояние мира
-- наступило); FAILED — провалена (больше невозможна: вещь уничтожена, адресат мёртв);
-- OBSOLETE — потеряла смысл (жертву заказа посадили раньше, кредитор умер). Закрытую цель
-- e4mind M.decide помечает g.status = 'achieved' | 'failed' | 'obsolete' (+ 'abandoned' ставит
-- e4act M.nextGoal/часы мира, когда персонаж сам бросает цель). Сводка считает успехом ТОЛЬКО achieved.
--------------------------------------------------------------------------------
local FAILED,OBSOLETE='failed','obsolete'
M.FAILED,M.OBSOLETE=FAILED,OBSOLETE
local function goalStep(W,a,g)
 local k=g.kind
 if k=='usurp' then
  if W.rulerId==a.id then return true end
  if W.items[g.item].gone then return FAILED end -- корону уничтожили — трон не взять
  local c1,s1=solve(W,a,{'have',g.item},0)
  local c2,s2=solve(W,a,{'removed',g.target},0)
  if not c1 or not c2 then return false end
  -- Связь замысла sword (e4world): без Меча Рассвета коронацию не признают — добыть и меч.
  local c3,s3=0,nil
  if g.sword then
   if W.items[g.sword].gone then return FAILED end
   c3,s3=solve(W,a,{'have',g.sword},0)
   if not c3 then return false end
  end
  -- Сначала убрать правителя, потом брать корону: кража регалии до переворота подняла бы тревогу.
  local s=s2 or s3 or s1
  c1=c1+c3
  if not s then
   if a.loc~=g.loc then s={act='go',loc=g.loc,why='вернуться ко двору с короной'} else s={act='crown',why='короноваться'} end
  end
  return false,c1+c2,s
 elseif k=='rite' then
  if W.doom then return true end
  for _,x in ipairs(g.items) do if W.items[x].gone then return FAILED end end
  local c,s=0,nil
  for _,it in ipairs(g.items) do
   local ci,si=solve(W,a,{'have',it},0)
   if not ci then return false end
   c=c+ci s=s or si
  end
  if not s then
   -- Ритуал возможен только в Ночь Пепла (часы мира W.clock.rite, e4sim M.clocks): ждать на месте.
   if a.loc~=g.loc then s={act='go',loc=g.loc,why='нести всё к месту ритуала'}
   elseif W.clock.rite and W.tick<W.clock.rite then s={act='wait',why='ждёт Ночи Пепла'}
   else s={act='rite',why='провести ритуал'} end
  end
  return false,c,s
 elseif k=='place' then
  local it=W.items[g.item]
  -- keep: хранитель (настоятельница) не «выполняет» цель раз и навсегда — следит, чтобы вещь была на месте
  if it.gone then return FAILED end
  if it.loc==g.loc and not it.holder then if g.keep then return false end return true end
  local c,s=solve(W,a,{'have',g.item},0)
  if not c then return false end
  if not s then
   if a.loc~=g.loc then s={act='go',loc=g.loc,why='доставить '..it.acc}
   else s={act='drop',item=g.item,loc=g.loc,why='оставить '..it.acc..' на месте'} end
  end
  return false,c,s
 elseif k=='own' then
  local it=W.items[g.item]
  -- Уничтожение выполняет только цель «сжечь» (g.burn); цель «владеть» оно проваливает.
  if it.gone then if g.burn then return true end return FAILED end
  if it.holder==a.id then
   if g.burn then return false,1,{act='burn',item=g.item,why='сжечь '..it.acc} end
   return true
  end
  local c,s=solve(W,a,{'have',g.item},0)
  return false,c,s
 elseif k=='expose' or k=='remove' then
  local x=W.agents[g.target]
  -- remove: врага нет (мёртв или в темнице) — достигнуто. expose: в темнице — достигнуто;
  -- умер, не разоблачённый, — разоблачать некого (потеряла смысл).
  if x.jailed then return true end
  if not x.alive then if k=='remove' then return true end return OBSOLETE end
  -- разоблачение исполнено, когда правитель отдал приказ схватить (дальше дело стражи)
  if k=='expose' and x.wanted and x.wantedEv and W.events[x.wantedEv].kind=='decree' then return true end
  local c,s=solve(W,a,{'removed',g.target},0)
  return false,c,s
 elseif k=='slay' then
  -- Защитить дом от чудовища (блок 5): добыть Меч Рассвета (только он ранит чудовище, e4act
  -- ACT.slay), прийти в логово и сразиться. Чудовище мертво — достигнуто; деревня сожжена (три
  -- набега на дом героя, e4sim M.raid) или меч уничтожен — провал.
  local m=W.monster
  if not m or not m.alive then return true end
  if m.ruined then return FAILED end
  local sw=W.byKey.sword
  if not sw or sw.gone then return FAILED end
  local c,s=solve(W,a,{'have',sw.id},0)
  if not c then return false end
  if not s then
   if a.hp<2 then s={act='rest',why='залечить раны перед схваткой'}
   elseif a.loc~=m.lair then s={act='go',loc=m.lair,why='идти к логову '..m.gen}
   else s={act='slay',why='сразиться с чудовищем'} end
   c=c+M.reach(W,a,m.lair)+2
  end
  return false,c,s
 elseif k=='wealth' then
  if a.gold>=g.n then return true end
  local c,s=solve(W,a,{'gold',g.n},0)
  return false,c,s
 elseif k=='debt' then
  if g.paid then return true end
  local cr=g.to and W.agents[g.to]
  if not cr or not cr.alive then return OBSOLETE end -- платить некому
  local c,s=solve(W,a,{'gold',g.n},0)
  if not c then return false end
  if not s then s={act='pay',who=cr.id,n=g.n,why='вернуть долг'} local L=M.posOf(a,cr) if L and a.loc~=L then s={act='go',loc=L,why='отнести долг',next=s} end end
  return false,c,s
 elseif k=='deliver' then
  local it=W.items[g.item] local to=W.agents[g.to]
  if it.holder==to.id then return true end
  if it.gone or not to or not to.alive or to.jailed then return FAILED end -- доставить некому/нечего
  local c,s=solve(W,a,{'have',g.item},0)
  if not c then return false end
  if not s then
   local L=M.posOf(a,to)
   if not L then return false end
   s={act='give',who=to.id,item=g.item,why='сдать '..it.acc..' заказчику'}
   if a.loc~=L then s={act='go',loc=L,why='нести '..it.acc..' заказчику',next=s} end
  end
  return false,c,s
 elseif k=='kill' then
  local x=W.agents[g.target]
  if not x.alive then return true end
  if x.jailed then return OBSOLETE end -- в темнице не достать: заказ не исполнен, но и не нужен
  local L=M.posOf(a,x)
  if not L then return false end
  local s={act='attack',who=x.id,why='выполнить заказ на '..U.decl(x.name,x.sex,'a')}
  if a.loc~=L then s={act='go',loc=L,why='выследить '..U.decl(x.name,x.sex,'a'),next=s} end
  return false,M.reach(W,a,L)+2,s
 elseif k=='report' then
  -- Донести правителю о преступлении/заговоре x (реакция свидетеля, e4act M.react).
  local R=W.rulerId and W.agents[W.rulerId]
  local x=W.agents[g.target]
  if a.told[R.id..':'..x.id] then return true end
  if not R or not R.alive or R.jailed or R==x or R==a or not x.alive or x.jailed or x.wanted then return OBSOLETE end
  local L=M.posOf(a,R)
  if not L then return false end
  local s={act='denounce',who=R.id,target=x.id,why='рассказать правителю про '..U.decl(x.name,x.sex,'a')}
  if a.loc~=L then s={act='go',loc=L,why=s.why,next=s} end
  return false,M.reach(W,a,L)+1,s
 elseif k=='hide' then
  -- Разыскиваемый ищет укрытия: в убежище (настоятельница пустит) — дальше от стражи.
  if not a.wanted or W.tick>=(g.till or 0) then return true end
  if a.sheltered then return false,0,{act='wait',why='прячется '..(W.locs[a.loc] and W.locs[a.loc].inn or 'в пути')} end
  local L,ld
  for _,l in ipairs(W.locs) do if l.type=='refuge' and not a.asked['shelter'..l.id] then local dd=M.reach(W,a,l.id) if not ld or dd<ld then L,ld=l.id,dd end end end
  if not L then return FAILED end -- укрыться негде
  local host
  for _,y in ipairs(W.agents) do if y.home==L and y.alive and not y.jailed and y~=a then host=y end end
  if a.loc~=L then return false,ld,{act='go',loc=L,why='укрыться от стражи'} end
  return false,1,{act='shelter',who=host and host.id,loc=L,why='просить укрытия'}
 elseif k=='guard' then
  -- Сторожить вещь на месте (герой у святыни). Пока вещь там — быть рядом и ждать.
  local it=W.items[g.item]
  -- угрозы больше нет — достигнуто; вещь унесли или уничтожили — не устерёг (провал)
  if g.until_ and (not W.agents[g.until_].alive or W.agents[g.until_].jailed) then return true end
  if it.loc~=g.loc or it.holder or it.gone then return FAILED end
  if a.loc~=g.loc then return false,M.reach(W,a,g.loc),{act='go',loc=g.loc,why='стеречь '..it.acc} end
  return false,0,{act='wait',why='стережёт '..it.acc}
 elseif k=='rule' then
  -- Правитель: реагирует на знания. Улика или донос, которому верит → приказ схватить.
  for _,x in ipairs(W.agents) do
   if x~=a and x.alive and not x.jailed and not x.wanted and a.accuse and a.accuse[x.id] then
    return false,1,{act='decree',target=x.id,why=a.accuse[x.id]}
   end
  end
  return false -- правитель не «достигает» цели: он просто ждёт вестей
 end
 return false
end

M.goalStep=goalStep

--------------------------------------------------------------------------------
-- Решение на такт. Вход: мир W, агент a. Выход: шаг (см. формат в шапке).
-- Порядок целей = приоритет (реактивные цели вставляются в начало, см. e4act M.react*).
-- Берём первую НЕвыполненную цель, у которой есть план; если плана нет ни у одной —
-- «ждать» дома (жить своей жизнью). Распорядков дня нет (решение PV 15.12.2026).
--------------------------------------------------------------------------------
function M.decide(W,a)
 if a.hp<=1 then
  -- тяжело ранен: отлежаться в убежище или дома
  local L=W.byRole.priest and W.byRole.priest.home or a.home
  for _,l in ipairs(W.locs) do if l.type=='refuge' then L=l.id end end
  if a.loc~=L and not a.wanted then return {act='go',loc=L,why='доползти до места, где лечат'} end
  return {act='rest',why='залечить раны'}
 end
 for gi,g in ipairs(a.goals) do
  if not g.done then
   local done,c,s=goalStep(W,a,g)
   if done==true then g.done=true g.doneAt=W.tick g.status='achieved'
    if not g.react and not g.job and g.kind~='report' then W.goalDone(W,a,g) end
   elseif done then g.done=true g.doneAt=W.tick g.status=done
    if g.main or g.main2 then W.goalLost(W,a,g) end
   elseif s then s.goal=gi return s end
  end
 end
 -- Нечем заняться: работать дома (монеты), а если в розыске — отсидеться в убежище.
 if a.loc~=a.home and not a.wanted then return {act='go',loc=a.home,why='вернуться домой'} end
 if a.role=='merchant' or a.role=='innkeeper' then return {act='work',loc=a.home,why='торговать'} end
 return {act='wait',why='ждать вестей'}
end

return M
