-- Стенд E3: проверки, эталон, аудит развилок и статистика без игры.
--
-- Зачем: e3.py (Python + LuaJIT из LÖVE) вызывает отсюда глобальные функции:
--   begin/select_card — пошаговая история (--interactive и обычный запуск);
--   run      — история целиком по строке выборов (--compare, --demo);
--   verify   — автотесты структуры и сохранений (--test);
--   baseline — постоянный эталон хэшей E3.0 и E3.1 (--test сверяет, --rebase пишет);
--   audit    — аудит развилок одного паспорта (--audit) и auditAll — сводка (--audit-all);
--   stats    — статистика исходов, длины и воды по уровням навыка (--stats).
-- Движок — те же модули, что в игре: sim/e3.lua и далее (копии из StoryTale/room/sim,
-- пересобираются StoryTale/tools/build_e3.py; править только там).
local engine=require 'sim.e3'

-- Паспорт стенда: навыки a..e (Креативность, Сюжет, Персонажи, Диалоги, Стиль),
-- вдохновение 60, резерв 99, опыт, заметки и профессия нулевые (как README).
local function passport(g,seed,s,form)
 local args={g,seed,s[1],s[2],s[3],60,99,s[4],s[5],0,0,0}
 args[16]=form=='short' and 'short' or nil
 return args
end
local function start(g,seed,s,form,version) return engine.new(passport(g,seed,s,form),version) end
local function hash(raw)
 local h=0
 for j=1,#raw do h=(h*31+raw:byte(j))%2147483647 end
 return h
end

--------------------------------------------------------------------------------
-- check: структурные инварианты снимка (обе версии; часть — только E3.1).
--------------------------------------------------------------------------------
local CLASSES={['победа']=1,['пиррова победа']=1,['поражение']=1,['трагедия']=1,['открытый финал']=1}
local function check(v)
 assert(#v.nodes<=60 and #v.cards<=20 and #v.timeline==#v.cards+1)
 for _,n in ipairs(v.nodes) do
  for _,id in ipairs(n.reads) do
   local f=v.history[id]
   assert(f.tick==v.nodes[f.source].tick)
   assert(f.tick<n.tick and v.nodes[f.source] and v.nodes[f.source].status~='alternative')
  end
  if n.mistaken then assert(not n.ok) end
  if n.status=='alternative' then assert(not n.card and not n.route) end
 end
 local pairsSeen={}
 for _,e in ipairs(v.edges) do
  local a,b=v.nodes[e.from],v.nodes[e.to]
  -- Одна связь — одно ребро (E3.1, ревью Codex: двойные линии give на доске).
  if v.engine=='e3.1' and e.kind=='give' then
   local k=e.from..'>'..e.to..':'..e.kind..':'..(e.layer or '')
   assert(not pairsSeen[k],'duplicate edge '..k) pairsSeen[k]=true
  end
  if e.active and a.card and b.card then assert(a.tick<b.tick) end
  if v.engine=='e3.1' and e.layer=='intent' then assert(not e.active and not e.route) end
 end
 if not v.final then return end
 local counts={0,0,0}
 for _,c in ipairs(v.cards) do
  counts[c.act]=counts[c.act]+1
  assert(c.water~=c.chain)
 end
 for i=1,3 do assert(counts[i]>=2 and #v.syn[i]>0) end
 for _,n in ipairs(v.nodes) do
  if n.turn or n.choice or n.id==v.final then assert(n.sentence) end
 end
 for _,f in ipairs(v.fragments) do for _,id in ipairs(f.ids) do assert(v.nodes[id].card) end end
 if v.engine=='e3.1' then
  assert(CLASSES[v.ending] and v.outcome.class==v.ending)
  assert(v.cards[#v.cards].event==v.final,'final is the last card')
  -- Причинность финала: на красной нити есть хотя бы один выбор игрока.
  local choice=false
  for _,c in ipairs(v.cards) do if c.choice>0 and c.chain then choice=true end end
  assert(choice,'no player choice on the red thread')
  -- Шаблоны текста заполнены (sim/e3words.lua): ни одной «{hero…}» в сценах и синопсисе.
  for _,n in ipairs(v.nodes) do assert(not (n.body or ''):find('{',1,true),'unfilled template: '..(n.body or '')) end
  for i=1,3 do assert(not v.syn[i]:find('{',1,true)) end
 end
end

local live
function begin(g,seed,a,b,c,d,e,form,version)
 live=start(g,seed,{a,b,c,d,e},form,version)
 return live.raw
end
function select_card(k)
 live=engine.choose(live,k)
 check(live)
 return live.raw
end
function run(g,seed,a,b,c,d,e,choices,form,version)
 local v=start(g,seed,{a,b,c,d,e},form,version)
 for k in choices:gmatch('.') do v=engine.choose(v,tonumber(k)) end
 check(v)
 return v.raw
end

--------------------------------------------------------------------------------
-- baseline: постоянный эталон. Матрица паспортов × обе версии → хэш итогового снимка.
-- Выборы k = 1 + (акт + зерно) mod число вариантов. Строка: «версия мир,зерно,навык,формат,выборы хэш».
-- E3.0 обязан совпадать с эталоном всегда (он заморожен); E3.1 — до осознанного --rebase.
--------------------------------------------------------------------------------
function baseline()
 local out={}
 for _,ver in ipairs({'0','1'}) do
  for g=1,5 do for _,seed in ipairs({1,973,40961,777777}) do for _,s in ipairs({10,55,90}) do for _,form in ipairs({'open','short'}) do
   local v=start(g,seed,{s,s,s,s,s},form,ver)
   local ch=''
   for act=1,3 do local k=1+(act+seed)%#v.options ch=ch..k v=engine.choose(v,k) end
   out[#out+1]=('%s %d,%d,%d,%s,%s %d'):format(ver,g,seed,s,form,ch,hash(v.raw))
  end end end end
 end
 return table.concat(out,'\n')
end

-- Состояние мира: значения всех фактов, кроме следов автора (их мир не читает).
-- Нужен verify (независимость мира от навыка) и аудиту развилок.
local function worldState(v)
 local t={}
 for key,id in pairs(v.world) do
  if not key:match('^aside/') and not key:match('^quiet/') and not key:match('^promise/')
   and not key:match('^refused/') and not key:match('^motive/') and key~='setup' then
   t[#t+1]=key..'='..tostring(v.history[id].value)
  end
 end
 table.sort(t)
 return table.concat(t,';')
end

--------------------------------------------------------------------------------
-- skillInvariance (ревью Codex 14.12.2026): одно зерно, одни и те же поступки героя,
-- разные навыки автора → мир обязан совпасть ПОШТУЧНО: факты мира, такт, срок противника,
-- класс финала, судьбы, потери. Средний процент побед такие утечки не ловит.
-- Поступок выбирается по id: первый (с поворотом по зерну) из вариантов слабого автора,
-- который есть и у сильного (ширина развилки и minChar зависят от навыка). Нет общего — пропуск.
-- Возвращает число сравненных пар.
--------------------------------------------------------------------------------
local function fingerprint(v)
 local cost={}
 for _,id in ipairs(v.cost) do cost[#cost+1]=v.history[id].key..'='..tostring(v.history[id].value) end
 local steps={}
 for k=1,3 do steps[k]=v.stepNode[k] and 1 or 0 end
 return table.concat({worldState(v),'beat='..v.beat,'due='..tostring(v.due[3]),v.ending,
  table.concat(v.fates,','),table.concat(cost,','),table.concat(steps)},'|')
end
local function skillInvariance()
 local pairsDone=0
 local skills={{{0,0,0,0,0},{100,100,100,100,100}},{{10,90,10,90,10},{90,10,90,10,90}},{{30,30,30,30,30},{70,70,70,70,70}}}
 for g=1,5 do for seed=1,40 do for _,sp in ipairs(skills) do
  local a,b=start(g,seed*131,sp[1],'open'),start(g,seed*131,sp[2],'open')
  local ok=true
  for act=1,3 do
   local ka,kb
   for j=0,#a.options-1 do
    local i=1+(j+seed+act)%#a.options
    for k,o in ipairs(b.options) do if o.action==a.options[i].action then ka,kb=i,k end end
    if ka then break end
   end
   if not ka then ok=false break end
   a,b=engine.choose(a,ka),engine.choose(b,kb)
  end
  if ok then
   local fa,fb=fingerprint(a),fingerprint(b)
   assert(fa==fb,('skill changes the world: g%d seed %d\n%s\n%s'):format(g,seed*131,fa,fb))
   pairsDone=pairsDone+1
  end
 end end end
 return pairsDone
end

-- Потолок 20 карточек на крайних сочетаниях навыков и форматов (check проверяет #cards<=20).
local function ceilingExtremes()
 local most=0
 local skills={{0,0,0,0,0},{100,100,100,100,100},{100,0,100,100,0},{0,100,0,0,100},{100,100,0,100,100},{0,0,100,0,0}}
 for g=1,5 do for seed=1,60 do for _,s in ipairs(skills) do for _,form in ipairs({'open','short'}) do
  local v=start(g,seed*7919,s,form)
  for act=1,3 do v=engine.choose(v,1+(act*seed)%#v.options) end
  check(v)
  if #v.cards>most then most=#v.cards end
 end end end end
 return most
end

-- Падежи имён (sim/e3words.lua): все имена двух игровых миров и типичные русские.
-- Формат: имя, род, родительный, дательный, винительный, творительный, предложный.
local DECLENSION={
 {'Мара Сойер','f','Мары Сойер','Маре Сойер','Мару Сойер','Марой Сойер','Маре Сойер'},
 {'Томас Грей','m','Томаса Грея','Томасу Грею','Томаса Грея','Томасом Греем','Томасе Грее'},
 {'Сэр Эдвин','m','Сэра Эдвина','Сэру Эдвину','Сэра Эдвина','Сэром Эдвином','Сэре Эдвине'},
 {'Чёрный Ульрих','m','Чёрного Ульриха','Чёрному Ульриху','Чёрного Ульриха','Чёрным Ульрихом','Чёрном Ульрихе'},
 {'Морвен','f','Морвен','Морвен','Морвен','Морвен','Морвен'},
 {'Гроннак','m','Гроннака','Гроннаку','Гроннака','Гроннаком','Гроннаке'},
 {'Инспектор Рид','m','Инспектора Рида','Инспектору Риду','Инспектора Рида','Инспектором Ридом','Инспекторе Риде'},
 {'Элис Уорд','f','Элис Уорд','Элис Уорд','Элис Уорд','Элис Уорд','Элис Уорд'},
 {'Джо Кросс','m','Джо Кросса','Джо Кроссу','Джо Кросса','Джо Кроссом','Джо Кроссе'},
 {'Эленор Блэк','f','Эленор Блэк','Эленор Блэк','Эленор Блэк','Эленор Блэк','Эленор Блэк'},
 {'Банкир Хольт','m','Банкира Хольта','Банкиру Хольту','Банкира Хольта','Банкиром Хольтом','Банкире Хольте'},
 {'Профессор Кесслер','m','Профессора Кесслера','Профессору Кесслеру','Профессора Кесслера','Профессором Кесслером','Профессоре Кесслере'},
 {'Лиза','f','Лизы','Лизе','Лизу','Лизой','Лизе'},
 {'Иван Петров','m','Ивана Петрова','Ивану Петрову','Ивана Петрова','Иваном Петровым','Иване Петрове'},
 {'Мария','f','Марии','Марии','Марию','Марией','Марии'},
 {'Ольга','f','Ольги','Ольге','Ольгу','Ольгой','Ольге'},
 {'Игорь','m','Игоря','Игорю','Игоря','Игорем','Игоре'},
 {'Никита','m','Никиты','Никите','Никиту','Никитой','Никите'}}
local function declension()
 local W=require 'sim.e3words'
 for _,d in ipairs(DECLENSION) do
  local f=W.forms(d[1],d[2])
  local got={f.gen,f.dat,f.acc,f.ins,f.pre}
  for i=1,5 do assert(got[i]==d[2+i],('declension %s case %d: %s ~= %s'):format(d[1],i,got[i],d[2+i])) end
 end
 assert(W.fill('{hero?рыцарь|воительница} {hero.gen}',{hero=W.forms('Мара Сойер','f')})=='воительница Мары Сойер')
 return #DECLENSION
end

--------------------------------------------------------------------------------
-- verify: автотесты. Полный обход ветвей для первых зёрен, случайные прохождения,
-- равенство снимка после сохранения/загрузки, разнообразие порядка целей.
--------------------------------------------------------------------------------
function verify()
 local total,branches,mistakes=0,0,0
 local function walk(v)
  check(v)
  if v.final then
   branches=branches+1
   for _,n in ipairs(v.nodes) do if n.mistaken then mistakes=mistakes+1 end end
   return
  end
  local seen={}
  for k,o in ipairs(v.options) do
   local x=engine.choose(v,k)
   assert(not seen[o.action] and x.path[#x.path].event==o.event)
   seen[o.action]=true
   assert(engine.choose(engine.restore(v.raw),k).raw==x.raw)
   walk(x)
  end
 end
 for _,g in ipairs({3,4,5,1,2}) do
  local orders={}
  for seed=1,100 do
   local s=({10,50,100})[1+seed%3]
   local v=start(g,seed*997,{s,s,s,s,s})
   if seed<=3 then walk(v) end
   local order={}
   for j=1,3 do
    local o=1+(seed+j)%#v.options
    order[j]=v.nodes[v.options[o].event].target
    v=engine.choose(v,o)
   end
   orders[table.concat(order,',')]=true
   check(v)
   assert(v.raw==engine.restore(v.raw).raw)
   total=total+1
  end
  assert(next(orders,next(orders)),'fixed order in pack '..g)
 end
 assert(mistakes>0,'missing false belief test')
 local names=declension()
 local same=skillInvariance()
 local most=ceilingExtremes()
 local key=hash(run(2,973,10,10,10,10,10,'121','open'))
 return ('E3 OK %d stories, %d branch leaves, %d outdated beliefs, %d skill pairs same world, max %d cards, %d names declined, parity=%d'):format(total,branches,mistakes,same,most,names,key)
end

--------------------------------------------------------------------------------
-- Аудит развилок (решение PV по ревью E3: «декоративные развилки»).
-- Обходит ВСЕ комбинации выборов одного паспорта. Случайность ключевая, поэтому любые
-- различия между ветками вызваны решениями игрока, а не сдвигом бросков.
-- Событие ветки = вид сцены + устойчивый ключ (n.action: 'act/<поступок>', 'step/2/...', 'block/<цель>'...).
--------------------------------------------------------------------------------
local function events(v,skipChoices)
 local list={}
 for _,id in ipairs(v.lived) do
  local n=v.nodes[id]
  if not (skipChoices and n.choice) then list[#list+1]=n.kind..':'..n.action end
 end
 return list
end
local function tree(v,prefix,leaves,points)
 if v.final then
  leaves[#leaves+1]={path=prefix,v=v,story=table.concat(events(v),'>'),world=table.concat(events(v,true),'>'),class=v.ending}
  return
 end
 local point={prefix=prefix,act=#v.path+1,options={}}
 points[#points+1]=point
 for k,o in ipairs(v.options) do
  local x=engine.choose(v,k)
  point.options[k]={name=o.name,after=worldState(x),first=#leaves+1}
  tree(x,prefix..k,leaves,points)
  point.options[k].last=#leaves
 end
end
local function auditTree(g,seed,s,form,version)
 local leaves,points={},{}
 tree(start(g,seed,s,form,version),'',leaves,points)
 local stories,worlds,classes={},{},{}
 local nStories,nWorlds=0,0
 for _,l in ipairs(leaves) do
  if not stories[l.story] then stories[l.story]=true nStories=nStories+1 end
  if not worlds[l.world] then worlds[l.world]=true nWorlds=nWorlds+1 end
  classes[l.class]=(classes[l.class] or 0)+1
 end
 -- Декоративная развилка: все варианты дают одинаковые множества продолжений
 -- (события без самих выборов + класс финала). Схождение: два варианта приводят
 -- к одинаковому состоянию мира сразу после акта.
 for _,pt in ipairs(points) do
  local sets={}
  for k,o in ipairs(pt.options) do
   local t={}
   for i=o.first,o.last do t[#t+1]=leaves[i].world..'#'..leaves[i].class end
   table.sort(t)
   sets[k]=table.concat(t,'|')
  end
  pt.decorative=true pt.converge=false
  for k=2,#sets do if sets[k]~=sets[1] then pt.decorative=false end end
  if #sets<2 then pt.decorative=false end
  for a=1,#pt.options do for b=a+1,#pt.options do
   if pt.options[a].after==pt.options[b].after then pt.converge=true end
  end end
 end
 -- События, зависящие от выбора: встречаются не во всех листьях.
 local count={}
 for _,l in ipairs(leaves) do
  local seen={}
  for _,e in ipairs(events(l.v,true)) do if not seen[e] then seen[e]=true count[e]=(count[e] or 0)+1 end end
 end
 local always,depends=0,0
 for _,c in pairs(count) do if c==#leaves then always=always+1 else depends=depends+1 end end
 return {leaves=leaves,points=points,stories=nStories,worlds=nWorlds,classes=classes,always=always,depends=depends,count=count}
end
function audit(g,seed,a,b,c,d,e,form,version)
 local r=auditTree(g,seed,{a,b,c,d,e},form,version)
 local out={('Аудит развилок · мир %d · зерно %d · навыки %d,%d,%d,%d,%d · версия E3.%s'):format(g,seed,a,b,c,d,e,version or '1'),
  ('Листьев %d · уникальных историй %d · уникальных по событиям мира (без самих выборов) %d'):format(#r.leaves,r.stories,r.worlds)}
 local cl={}
 for k,n in pairs(r.classes) do cl[#cl+1]=k..' '..n end
 table.sort(cl)
 out[#out+1]='Финалы: '..table.concat(cl,', ')
 local dec,conv=0,0
 for _,pt in ipairs(r.points) do
  if pt.decorative then dec=dec+1 end
  if pt.converge then conv=conv+1 end
 end
 out[#out+1]=('Развилок %d · декоративных %d · со схождением после акта %d'):format(#r.points,dec,conv)
 out[#out+1]=('Событий во всех ветках %d · зависящих от выбора %d'):format(r.always,r.depends)
 out[#out+1]=''
 for _,pt in ipairs(r.points) do
  local names={}
  for _,o in ipairs(pt.options) do names[#names+1]=o.name end
  out[#out+1]=('%-4s акт %d: %s%s%s'):format(pt.prefix=='' and '·' or pt.prefix,pt.act,table.concat(names,' / '),
   pt.decorative and '   [ДЕКОРАТИВНАЯ]' or '',pt.converge and '   [сходятся]' or '')
 end
 out[#out+1]=''
 for _,l in ipairs(r.leaves) do
  out[#out+1]=('%s  %-16s  сцен %2d  вода %d  оценка %.1f'):format(l.path,l.class,#l.v.cards,l.v.score.water,l.v.score.total)
 end
 out[#out+1]=''
 out[#out+1]='Зависящие от выбора события (в скольких листьях из '..#r.leaves..'):'
 local dep={}
 for e,n in pairs(r.count) do if n<#r.leaves then dep[#dep+1]=('%3d  %s'):format(n,e) end end
 table.sort(dep)
 for _,line in ipairs(dep) do out[#out+1]=line end
 return table.concat(out,'\n')
end
-- Сводка аудита по многим паспортам: доля декоративных развилок и разнообразие.
function auditAll(version,seeds)
 seeds=seeds or 30
 local out={'Сводка аудита развилок · версия E3.'..(version or '1')..' · '..seeds..' паспортов на клетку'}
 for _,g in ipairs({1,2,3,4,5}) do
  for _,s in ipairs({10,50,90}) do
   local points,dec,conv,stories,leaves,endings=0,0,0,0,0,0
   for seed=1,seeds do
    local r=auditTree(g,seed*7919,{s,s,s,s,s},'open',version)
    for _,pt in ipairs(r.points) do
     points=points+1
     if pt.decorative then dec=dec+1 end
     if pt.converge then conv=conv+1 end
    end
    stories=stories+r.worlds leaves=leaves+#r.leaves
    for _ in pairs(r.classes) do endings=endings+1 end
   end
   out[#out+1]=('мир %d навык %2d: декоративных развилок %3.0f%% · сходятся %3.0f%% · уникальных историй %.1f из %.1f · разных финалов %.2f'):format(
    g,s,100*dec/points,100*conv/points,stories/seeds,leaves/seeds,endings/seeds)
  end
 end
 return table.concat(out,'\n')
end

--------------------------------------------------------------------------------
-- stats: исходы, длина и вода по уровням навыка. Политика выбора зависит только от
-- зерна и акта (одинакова для всех уровней навыка), поэтому разница — от навыков.
-- Главная проверка E3.1: доля побед почти не зависит от навыков (строка «итог»).
--------------------------------------------------------------------------------
function stats(version,n)
 n=n or 300
 local out={'Статистика · версия E3.'..(version or '1')..' · '..n..' историй на клетку'}
 local skillWins={}
 for _,g in ipairs({1,2,3,4,5}) do
  for _,s in ipairs({10,30,50,70,90}) do
   local W,cards,minC,maxC,water,pen,coin,warn,lossW,lossC,score=0,0,99,0,0,0,0,0,0,0,0
   local cls={}
   for seed=1,n do
    local v=start(g,seed*104729,{s,s,s,s,s},'open',version)
    for act=1,3 do v=engine.choose(v,1+(seed*7+act*13)%#v.options) end
    local win=v.outcome and v.outcome.win or v.ending=='победа'
    if win then W=W+1 else lossW=lossW+v.score.water lossC=lossC+#v.cards end
    cls[v.ending]=(cls[v.ending] or 0)+1
    cards=cards+#v.cards minC=math.min(minC,#v.cards) maxC=math.max(maxC,#v.cards)
    water=water+v.score.water score=score+v.score.total
    if v.score.penalty>0 then pen=pen+1 end
    for _,c in ipairs(v.cards) do if c.coin then coin=coin+1 end end
    warn=warn+#v.warnings
   end
   skillWins[s]=(skillWins[s] or 0)+W
   local c={}
   for k,x in pairs(cls) do c[#c+1]=('%s %d%%'):format(k,math.floor(100*x/n+.5)) end
   table.sort(c)
   out[#out+1]=('мир %d навык %2d: побед %3.0f%% · карточек %.1f [%d–%d] · вода %2.0f%% (в поражениях %2.0f%%) · штраф %3.0f%% · роялей %.2f · оценка %.1f · %s'):format(
    g,s,100*W/n,cards/n,minC,maxC,100*water/cards,lossC>0 and 100*lossW/lossC or 0,100*pen/n,coin/n,score/n,table.concat(c,', '))
  end
 end
 local lo,hi=1,0
 for _,w in pairs(skillWins) do lo=math.min(lo,w/(5*n)) hi=math.max(hi,w/(5*n)) end
 out[#out+1]=('итог: доля побед по уровням навыка от %.0f%% до %.0f%% (разброс %.0f п.п.)'):format(100*lo,100*hi,100*(hi-lo))
 return table.concat(out,'\n')
end
