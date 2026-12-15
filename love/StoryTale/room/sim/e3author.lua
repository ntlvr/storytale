-- E3.1 · Автор и Режиссёр: как мастерство писателя оформляет уже случившееся.
--
-- Зачем: решения Редколлегии №24 (разные функции пяти навыков) при правиле E3.1
-- «мастерство автора ≠ успех героя». Мир (sim/e3core.lua) решает, ЧТО произошло;
-- этот модуль решает, КАК это написано: сколько вариантов на развилке, будет ли
-- подготовленное ружьё, превратится ли помощь в разговор, увидит ли герой чужой след,
-- сколько пустых сцен оставит слабый автор и выглядит ли обход преграды находчивостью
-- или везением (рояль).
--
-- Инвариант (проверяется lab.lua stats(): доля побед не зависит от уровня навыков):
--   сцены автора пишут только факты, которые мир не читает (setup, promise/*, motive/*,
--   refused/*, aside/*, quiet/*), или повторяют уже истинный факт цели новой версией
--   (диалог, выстрел ружья) — значение то же, решения мира не меняются.
--   Броски автора — с префиксом 'a' в ключевой случайности, мировые ключи не трогают.
--
-- Связи: вызывается из sim/e3core.lua (width, tier, skill, afterSuccess, afterStep,
-- bypass, actEnd). Потолок карточек соблюдает A.room через core.reserve.

local A={}
local function C() return require 'sim.e3core' end   -- ленивая ссылка: e3core грузит этот модуль
-- Номера навыков в паспорте args (см. sim/ideas.lua M.new и docs/e3-contract.md).
local SKILL={cre=3,plot=4,char=5,dia=8,sty=9}
function A.skill(v,name) return v.args[SKILL[name]] or 0 end
local function roll(v,...) return C().rnd(v,'a',...) end

-- Ширина развилки: 3 карты с шансом 0,25 + Креативность/100, иначе 2 (как в E3.0).
function A.width(v,act) return roll(v,'width',act)<.25+A.skill(v,'cre')/100 and 3 or 2 end

-- Тир (редкость) карточки 0..8. Формула E3.0: свой навык карточки ×0,042, Стиль и
-- вдохновение ×0,006, жанровый опыт до +1, заметки ×0,04, профессия ×0,15, плюс до 2,8
-- случайно. key — устойчивый ключ сцены, поэтому тир не зависит от соседних бросков.
function A.tier(v,skill,key)
 local a=v.args
 local points=(a[SKILL[skill] or 5] or 0)*.042+a[9]*.006+a[6]*.006+math.min(1,a[10]*.05)+a[11]*.04+a[12]*.15
 return math.max(0,math.min(8,math.floor(points+roll(v,'tier',key)*2.8)))
end

-- Есть ли место для необязательной сцены автора: она не должна вытеснить будущие
-- мировые сцены за потолок 20 (core.reserve — строгая верхняя граница). Короткая форма
-- (№33, args[16]='short') — одна проблема без побочных линий: сцен автора нет.
local function room(v,p)
 -- Сцены ткани мира (e3web, v.web.n) не считаются: автор пишет столько же своих сцен,
 -- сколько без неё, — иначе Креативность и Диалоги через размер мира меняли бы подачу.
 return p.format~='short' and #v.lived-(v.web and v.web.n or 0)+C().reserve(v,p)<20
end
A.room=room

-- Новая сцена автора. kind/who/title/body — как у узлов ядра; key — ключ тира.
local function scene(v,kind,who,pair,key,skill)
 local core=C()
 return core.live(v,core.node(v,kind,who,pair[1],pair[2]),key,skill)
end

--------------------------------------------------------------------------------
-- После успеха героя по цели key (вызов из e3core.pursue). n — сцена, давшая результат.
--   Сюжет: в акте 1 — ружьё (подготовленная деталь, булавка №42), в акте 3 — его выстрел.
--   Диалоги: помощь превращается в разговор, который что-то меняет (обещание), или
--   собеседник отказывается (это тоже событие, но без последствий — вода).
--------------------------------------------------------------------------------
function A.afterSuccess(v,p,n,key,act)
 local core=C()
 local d=p.details[key]
 if d.talk and room(v,p) and roll(v,'talk',key)<A.skill(v,'dia')/100 then
  if roll(v,'refuse',key)<.3 then
   local s=scene(v,'refusal','герой',{d.talk[1],v.hero..' просит о помощи, но собеседник отказывается.'},'refuse/'..key,'dia')
   s.why='разговор'
   core.use(v,s,core.knows(v,key),'trace','просьба')
   core.put(v,s,'refused/'..key,true,{'lead'})
  else
   local s=scene(v,'dialogue','герой',d.talk,'talk/'..key,'dia')
   s.why='разговор'
   core.use(v,s,core.knows(v,key),'need','уговор')
   -- Обещание знает герой и сам собеседник (третья роль), но не противник (ошибка E3.0).
   core.put(v,s,'promise/'..key,true,{'lead','ally/'..key})
   core.put(v,s,key,true,{'lead'})
  end
 end
 if act==1 and not v.setup and p.gun and room(v,p) and roll(v,'setup')<A.skill(v,'plot')/100 then
  local s=scene(v,'setup','герой',{p.gun[1],p.gun[2]},'setup','plot')
  s.pin=true s.why='подготовка'
  core.use(v,s,core.knows(v,key),'trace','деталь')
  v.setup=core.put(v,s,'setup',true,{'lead'}).id
 end
 if act==3 and v.setup and not v.paid and room(v,p) then
  local f=v.history[v.setup]
  local s=scene(v,'payoff','герой',{p.gun[3],p.gun[4]},'payoff','plot')
  s.why='ружьё'
  core.use(v,s,core.knows(v,key),'need','результат')
  core.use(v,s,f,'need',p.gun[1])
  v.nodes[f.source].paid=true v.paid=true
  core.put(v,s,key,true,{'lead'})
 end
end

--------------------------------------------------------------------------------
-- После шага противника k (вызов из e3core.step). Персонажи: увидит ли герой чужой след.
-- Реакция — сцена-весть, которая становится мотивом его следующего поступка по первой
-- открытой цели (ребро «реакция на след» в e3core.pursue). Миру мотив не нужен.
--------------------------------------------------------------------------------
function A.afterStep(v,p,n,k,f)
 local s=p.other.steps[k]
 -- Сорванный шаг без запасного плана (Сюжет ≥ 40, e3plan) — слуха о нём нет: не вышло.
 if f.value==false then return end
 if k>=3 or not s.public or not room(v,p) or roll(v,'react',k)>=A.skill(v,'char')/100 then return end
 local core=C()
 for _,c in ipairs(p.lead.needs) do
  if not core.holds(v,c[1]) then
   local d=p.details[c[1]]
   local pair=s.rumor and {'Весть',s.rumor} or d.lead
   local x=scene(v,'reaction','герой',pair,'react/'..k,'char')
   x.why='реакция на след'
   core.use(v,x,f,'trace','реакция на след')
   v.motive[c[1]]=core.put(v,x,'motive/'..c[1],true,{'lead'}).id
   return
  end
 end
end

--------------------------------------------------------------------------------
-- Поправимый срыв (мир уже решил: в этот же такт цель будет достигнута; e3core.attempt).
-- Решение PV 14.12.2026: слабость автора видна не по пустым неудачам, а по наивным
-- приёмам — совпадениям и богу из машины. Шанс наивного оформления 1 − (Персонажи+Сюжет)/200.
--   наивно: та же сцена становится удачей «по счастливой случайности» (coin — рояль, −20 к
--           ценности карточки, оценка и критики это видят);
--   сильно: честная неудача + отдельная сцена смены плана (зацепка из пакета), которая
--           опирается на неудачу. Мир одинаков: такт тот же, факт цели тот же.
-- Сам срыв — факт мира slip/<цель> (пишет e3core.attempt до вызова, одинаково при любом
-- навыке; ревью Codex 14.12.2026: автор не пишет фактов, которые читает мир, в том числе
-- failed/, который читает судьба «ложный след»). Автор только подаёт его.
-- Вход: r — правило, n — сцена попытки, key — цель, slip — факт срыва. Выход: сцена, которой засчитан успех.
--------------------------------------------------------------------------------
local NAIVE={', и тут, по счастливой случайности, всё складывается само собой.',
 ', и вдруг нужное само падает в руки.',', и судьба, как по заказу, подбрасывает ответ.'}
function A.recovery(v,p,r,n,key,slip)
 local core=C()
 if roll(v,'naive',r.id)<1-(A.skill(v,'char')+A.skill(v,'plot'))/200 then
  n.coin=true n.naive=true n.why='совпадение'
  n.body=n.body:gsub('%.$','')..NAIVE[1+math.floor(roll(v,'naivetext',r.id)*#NAIVE)]
  return n
 end
 n.ok=false n.failed=true
 n.body=A.failText(v,r,n)
 local d=p.details[key]
 local x=scene(v,'action','герой',d.lead,'insight/'..r.id,'char')
 x.why='смена плана' x.target=n.target x.insight=true
 core.use(v,x,slip,'trace','после неудачи')
 return x
end
-- Текст честной неудачи: несколько вариантов вместо одного «но ничего не добивается».
local FAIL={', но след обрывается.',', но всё оказывается впустую.',', но удача отворачивается.',', но время уходит зря.'}
function A.failText(v,r,n)
 return n.body:gsub('%.$','')..FAIL[1+math.floor(roll(v,'failtext',r.id)*#FAIL)]
end

-- Обход преграды: сильные Персонажи — находчивость героя, слабые — везение (рояль,
-- №24 «низкие → тупики → рояли»). Мир одинаков, меняется только оценка карточки.
function A.bypass(v,p,x)
 if roll(v,'luck',x.action)<(1-A.skill(v,'char')/100)*.6 then
  x.coin=true x.who='режиссёр' x.why='везение'
 end
end

--------------------------------------------------------------------------------
-- Конец акта (до финала). Вода слабого автора (№33 «у новичка больше пустых ходов»):
-- отступление Режиссёра (низкий Сюжет) и пустой ход героя (низкие Персонажи). Эти сцены
-- ничего не дают дальше, поэтому обратный проход от финала честно оставит их вне нити.
--------------------------------------------------------------------------------
function A.actEnd(v,p,act)
 local core=C()
 local key=v.line
 local d=key and p.details[key]
 if not d then return end
 local base=core.knows(v,'trace/'..key) or core.knows(v,'failed/'..key)
 if room(v,p) and roll(v,'aside',act)<(1-A.skill(v,'plot')/100)*.5 then
  local s=scene(v,'aside','режиссёр',d.aside,'aside/'..act,'sty')
  s.why='отступление'
  if base then core.use(v,s,base,'trace',v.nodes[base.source].title) end
  core.put(v,s,'aside/'..act,true,{'lead'})
 end
 if room(v,p) and roll(v,'quiet',act)<(1-A.skill(v,'char')/100)*.5 then
  local s=scene(v,'lead','герой',d.quiet,'quiet/'..act,'char')
  s.why='пустой ход'
  if base then core.use(v,s,base,'trace',v.nodes[base.source].title) end
  core.put(v,s,'quiet/'..act,true,{'lead'})
 end
end

return A
