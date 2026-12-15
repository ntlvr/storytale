-- E4 · Действия, ответы и реакции: как поступок одного меняет мир и знания других.
--
-- Зачем: e4mind решает «что сделать», этот файл — «что из этого вышло». Здесь живут:
--   • исполнение шагов (идти, взять, обыскать, спросить, купить, украсть, нанять, отравить…);
--   • ответы второй стороны (продаст ли, соврёт ли, поверит ли правитель) — по её чертам
--     и знаниям, а не по сценарию;
--   • свидетели: всё, что делается на клетке, видят стоящие на ней (знание с источником);
--   • реакции на новое знание (M.learn): узнал о замысле → новая цель; узнал, что тебя
--     ищут → защищаться; обнаружил кражу → подозревать того, кого видел рядом (может ошибиться).
--
-- Журнал. Каждое изменение — событие M.ev: {id, t, kind, text, who, whom, item, loc, tags,
--   cause, note}. text — что видно миру; note — «за кадром» (правда, которой не знают герои:
--   ложь, подлог, настоящий вор). tags — метки для приёмки PV: обман, предательство,
--   конфликт, интрига, расследование, сделка, финал, путь.
-- cause — номера событий-причин (знание, на котором держался шаг; кража → обнаружение…).
--
-- Связи: вызывает sim/e4sim.lua (M.run(step) раз в такт на агента, M.learn в болтовне,
-- M.ev для стражи и финалов); читает планировщик sim/e4mind.lua (цены, needs, power);
-- склонения sim/e4util.lua. Мир — формат sim/e4world.lua.

local U=require 'sim.e4util'
local Mind=require 'sim.e4mind'
local M={}

local MAXHP=3

-- Имя в падеже (кратко).
local function N(a,c) if not c then return a.name end return U.decl(a.name,a.sex,c) end
M.N=N
local function G(a,m,f) return U.g(a,m,f) end

--------------------------------------------------------------------------------
-- Событие журнала. Вход: мир, вид, текст, поля (who/whom/item/loc/tags/cause/note).
-- Выход: номер события. Вызывают все действия ниже и sim/e4sim.lua.
--------------------------------------------------------------------------------
--
-- ПРИЧИННОСТЬ (E4.3, ревью Codex §4). У события e.cause — список номеров событий-причин, e.ctype —
-- вид каждой связи: 'motive' (цель, ради которой действует исполнитель; откуда цель взялась — g.ev),
-- 'item' (как предмет попал туда, где он сейчас: W.itemEv), 'knew' (откуда исполнитель знал то, на что
-- опирался шаг: step.cause), 'given' (связь, проставленная вручную в действии). Ручные связи остаются,
-- автоматические добавляются: у исполнителя текущего шага (W.actor, ставит M.run) — мотив и знание,
-- у события с предметом — происхождение предмета. Так причинный граф строится без ручной разметки
-- каждого действия. Читает его Composer (tools/e4/compose.lua) — идёт назад от кульминации.
function M.ev(W,kind,text,o)
 o=o or {}
 local cause,ctype,seen={}, {}, {}
 local function add(c,ty) if c and c>0 and not seen[c] then seen[c]=true cause[#cause+1]=c ctype[c]=ty end end
 for _,c in ipairs(o.cause or {}) do add(c,'given') end
 -- исполнитель шага — и тот, кто действует, и тот, на кого направлено (поймал вора за руку: причина — замысел вора)
 if W.actor and (o.who==W.actor.id or o.whom==W.actor.id) then
  add(W.motive,'motive')
  for _,c in ipairs(W.stepCause or {}) do add(c,'knew') end
 end
 if o.item and W.itemEv then add(W.itemEv[o.item],'item') end
 for _,c in ipairs(o.also or {}) do add(c,'item') end
 o.cause=#cause>0 and cause or nil
 -- routine — будничное (переходы, пустые обыски, «не знаю»): в сжатом журнале схлопывается.
 local e={id=#W.events+1,t=W.tick,kind=kind,text=text,who=o.who,whom=o.whom,item=o.item,
  loc=o.loc,tags=o.tags or {},cause=o.cause,ctype=ctype,note=o.note,routine=o.routine,
  give=o.give} -- give: что отдал исполнитель в обмене (ACT.swap) — для памяти читателя о вещах (e4prose)
 -- мотив исполнителя (текст цели и её вид) — для литературного слоя sim/e4prose.lua; на ход мира не влияет
 if W.actor and W.goalNow and o.who==W.actor.id then e.goal=W.goalNow.text e.gkind=W.goalNow.kind e.motive=W.goalNow.motive e.gtarget=W.goalNow.target
  e.gmain=(W.goalNow.main or W.goalNow.main2 or W.goalNow==W.linkGoal) and true or nil end
 -- Повтор слово в слово за последние 10 тактов (второй отказ, вторая поимка) — тоже рутина.
 W.seenText=W.seenText or {}
 if W.seenText[text] and W.seenText[text]>W.tick-10 then e.routine=true end
 W.seenText[text]=W.tick
 W.events[e.id]=e
 M.lastEvId=e.id
 if o.who and not e.routine then W.lastBy=W.lastBy or {} W.lastBy[o.who]=e.id end
 return e.id
end
local function tag(W,id,t) local e=W.events[id] for _,x in ipairs(e.tags) do if x==t then return end end e.tags[#e.tags+1]=t end
M.tag=tag

-- Кто стоит на клетке cell (живые, не в темнице), кроме исключённых.
function M.present(W,cell,ex1,ex2)
 local out={}
 for _,x in ipairs(W.agents) do
  if x.alive and not x.jailed and x.cell==cell and x~=ex1 and x~=ex2 then out[#out+1]=x end
 end
 return out
end

-- Предательство: действие против того, кто доверял (rel ≥ 0,3), или нарушение уговора.
local function betray(W,id,actor,victim)
 if victim and (victim.rel[actor.id] or 0)>=.3 then tag(W,id,'предательство') return true end
end

--------------------------------------------------------------------------------
-- Знание. a узнаёт key=v из события ev (src — от кого). Если знание не новее имеющегося
-- и совпадает — ничего. Выход: true, если что-то изменилось. После записи — реакции.
-- Вызывают: действия ниже, болтовня/восприятие в sim/e4sim.lua.
--------------------------------------------------------------------------------
function M.learn(W,a,key,v,ev,src,extra)
 if not a.alive then return false end
 local b=a.bel[key]
 if b and b.v==v then return false end
 a.bel[key]={v=v,t=W.tick,ev=ev or 0,src=src and src.id or nil,lie=extra and extra.lie,hidden=extra and extra.hidden}
 M.react(W,a,key,v,ev,src)
 return true
end

-- Всем на клетке (кроме ex) сообщить факт как увиденный своими глазами.
local function witness(W,cell,key,v,ev,ex1,ex2)
 local seen={}
 for _,x in ipairs(M.present(W,cell,ex1,ex2)) do M.learn(W,x,key,v,ev,nil) seen[#seen+1]=x end
 return seen
end

-- Вставить реактивную цель в начало (если такой ещё нет).
-- Событие, из которого a знает свой рычаг против x (долг, преступление, тайна) — причина давления/шантажа.
-- Знание из предыстории (ev=0) указывает на завязку: первое противоречие о x (W.contraOf, e4sim seedContra).
function M.levEv(W,a,x)
 for _,k in ipairs({'debt:','killer:','assault:','thief:','secret:','goal:'}) do
  local b=a.bel[k..x.id] if b then if b.ev and b.ev>0 then return b.ev end return W.contraOf and (W.contraOf[a.id] or W.contraOf[x.id]) end
 end
end

-- Запомнить, из-за какого события a обвиняет x (донос, улика, слух): причина будущего приказа.
function M.accEv(a,x,ev) a.accuseEv=a.accuseEv or {} if ev and not a.accuseEv[x.id] then a.accuseEv[x.id]=ev end end

local function pushGoal(a,g,pos)
 for _,h in ipairs(a.goals) do
  if not h.done and h.kind==g.kind and h.item==g.item and h.target==g.target then return false end
 end
 -- Откуда взялась цель (для причинности): событие-реакция g.react, иначе последнее событие мира.
 g.ev=g.ev or (type(g.react)=='number' and g.react) or M.lastEvId
 table.insert(a.goals,math.min(pos or 1,#a.goals+1),g)
 return true
end
M.pushGoal=pushGoal

--------------------------------------------------------------------------------
-- Реакции на знание (сердце эмерджентности). Вход: кто узнал, ключ, значение, событие, источник.
-- Правила общие (не под пары персонажей): цель зависит от роли и черт, а не от имени.
--------------------------------------------------------------------------------
function M.react(W,a,key,v,ev,src)
 local kind,rest=key:match('^(%a+):(.*)$')
 local R=W.rulerId and W.agents[W.rulerId]
 if kind=='goal' then
  local x=W.agents[tonumber(rest)]
  if x==a then -- кто-то говорит о моём тайном замысле
   if src and a.t.honesty<.35 then
    a.rel[src.id]=(a.rel[src.id] or 0)-.5
    if pushGoal(a,{kind='remove',motive='silence_witness',target=src.id,text='заставить '..N(src,'a')..' замолчать',react=ev},2) then
     M.ev(W,'plan',N(a)..' '..G(a,'понял','поняла')..', что '..N(src)..' знает '..G(a,'его','её')..' тайну, и решает '..G(src,'его','её')..' убрать.',{who=a.id,whom=src.id,tags={'интрига'},cause={ev}})
    end
   end
   return
  end
  -- Правитель узнал о покушении на трон от того, кому верит больше, чем подозреваемому.
  if a==R and v=='usurp' and src and (a.rel[src.id] or 0)>(a.rel[x.id] or 0)+.2 then
   a.accuse=a.accuse or {} a.accuse[x.id]=a.accuse[x.id] or ('слух о заговоре от '..N(src,'g')) M.accEv(a,x,ev)
  end
  -- Герой (или честный смелый) узнал о замысле злодея → новая цель помешать.
  if a.role=='hero' and x.role=='villain' then
   if v=='usurp' then pushGoal(a,{kind='expose',motive='expose_plot',target=x.id,text='разоблачить '..N(x,'a'),react=ev},2)
   elseif v=='rite' then pushGoal(a,{kind='place',motive='protect',item=W.byKey.relic.id,loc=M.refuge(W),text='уберечь Чашу Рассвета от '..N(x,'g'),react=ev},2) end
  end
  if a.role=='priest' and v=='rite' then
   a.hold=a.hold or {} a.hold[W.byKey.relic.id]=true
  end
 elseif kind=='seeks' then
  -- Кто-то ищет вещь, нужную мне (или улику против меня): защищаться.
  local xid,it=rest:match('^(%d+):(%d+)$') xid,it=tonumber(xid),tonumber(it)
  local x=W.agents[xid] local item=W.items[it]
  if x==a then return end
  if item.kind=='proof' and item.content and item.content.about==a.id and a.t.honesty<.35 then
   -- Ищут письмо против меня: добыть и уничтожить его первым, а искателя — убрать.
   if pushGoal(a,{kind='own',motive='destroy_proof',item=it,burn=true,text='добыть и сжечь '..item.acc,react=ev},1) then
    M.ev(W,'plan',N(a)..' '..G(a,'узнал','узнала')..', что '..N(x)..' ищет '..item.acc..', и сам'..G(a,'','а')..' бросается на поиски улики.',{who=a.id,whom=x.id,item=it,tags={'интрига'},cause={ev}})
   end
   a.rel[x.id]=(a.rel[x.id] or 0)-.4
  elseif Mind.needs(W,a,it) and a.role=='villain' then
   a.rel[x.id]=(a.rel[x.id] or 0)-.3
   if a.rel[x.id]<-.5 and a.t.honesty<.35 then
    if pushGoal(a,{kind='remove',motive='rival',target=x.id,text='убрать соперника '..N(x,'a'),react=ev},2) then
     M.ev(W,'plan',N(a)..' '..G(a,'узнал','узнала')..', что '..N(x)..' ищет '..item.acc..', и решает избавиться от соперника.',{who=a.id,whom=x.id,item=it,tags={'интрига'},cause={ev}})
    end
   end
  end
 elseif kind=='dead' then
  local x=W.agents[tonumber(rest)]
  -- Маг продал яд и слышит о внезапной смерти — складывает два и два.
  if v=='внезапно' and a.bel['sold:poison'] then
   local buyer=W.agents[a.bel['sold:poison'].v]
   if buyer~=x and buyer~=a then
    if M.learn(W,a,'killer:'..buyer.id,x.id,ev,nil) then
     M.ev(W,'deduce',N(a)..' '..G(a,'вспомнил','вспомнила')..', кому '..G(a,'продал','продала')..' сонную траву, и '..G(a,'понял','поняла')..', от чего умер'..G(x,'','ла')..' '..N(x)..'.',{who=a.id,whom=buyer.id,tags={'расследование'},cause={ev}})
    end
   end
  end
  if a==R and v=='внезапно' and not a.probed then
   -- Правитель ищет виновного: кого видел рядом за последние 4 такта (свои записи seen).
   a.probed=true
   local s,sid=M.suspect(W,a,x.id,ev,'смерть '..N(x,'g'),'killer',x.id)
   if s and not M.reallyKilled(W,s.id,x.id) then W.events[sid].note='на деле невиновен' M.tag(W,sid,'обман') end
  end
 elseif kind=='killer' or kind=='thief' or kind=='assault' then
  local x=W.agents[tonumber(rest)]
  if x==a then return end
  if a==R and x then
   a.accuse=a.accuse or {}
   M.accEv(a,x,ev)
   a.accuse[x.id]=a.accuse[x.id] or ((kind=='killer' and 'убийство' or kind=='assault' and 'нападение' or 'кража')..(src and (', '..G(src,'донёс','донесла')..' '..N(src)) or ''))
  elseif R and R~=x and R.alive and a.t.honesty>.4 and (a.rel[x.id] or 0)<.5 then
   -- Честный свидетель идёт к правителю (донос).
   pushGoal(a,{kind='report',motive='justice',target=x.id,crime=kind,text='рассказать правителю про '..N(x,'a'),react=ev},1)
  end
 elseif kind=='wanted' then
  local x=W.agents[tonumber(rest)]
  -- Сам в розыске: искать укрытия (кроме злодея — тот обходит стражу и гнёт своё).
  if x==a and a.role~='villain' then pushGoal(a,{kind='hide',motive='fear',till=W.tick+25,text='укрыться от стражи',react=ev},1) end
  -- Сообщник узнаёт, что его покровителя ищут: неверный сдаёт его, чтобы спасти себя.
  if x~=a and a.accomplice==x.id and a.turned~=x.id and R and R~=x and R.alive and U.roll(W.simSeed,W.tick,'defect',a.id)<(1-a.t.loyalty)+.2 then
   pushGoal(a,{kind='report',motive='save_skin',target=x.id,crime='goal',insider=true,text='сдать '..N(x,'a')..' правителю, пока не поздно',react=ev},1)
   a.bel['goal:'..x.id]=a.bel['goal:'..x.id] or {v=U.main(x) and U.main(x).kind or 'usurp',t=W.tick,ev=ev}
   M.ev(W,'plan',N(a)..', сообщни'..G(a,'к','ца')..' '..N(x,'g')..', решает спасти свою шкуру и сдать '..G(x,'его','её')..'.',{who=a.id,whom=x.id,tags={'предательство','интрига'},cause={ev}})
  end
 end
end

--------------------------------------------------------------------------------
-- Новая цель после успеха или провала главной (итерация 2: мир не замирает, когда цель закрыта).
-- Вход: мир, агент, цель, исход 'done'/'fail'. Вызывают: e4sim (W.goalDone, часы мира).
--------------------------------------------------------------------------------
function M.nextGoal(W,a,g,out)
 local V=W.byRole.villain local I=W.byKey
 if a.role=='villain' and out=='fail' then
  -- Месть тому, кто знает тайну и ближе всех к врагам (меньше всего rel), иначе герою.
  local t,tr
  for _,x in ipairs(W.agents) do
   if x~=a and x.alive and not x.jailed and x.bel['goal:'..a.id] and (not tr or (a.rel[x.id] or 0)<tr) then t,tr=x,(a.rel[x.id] or 0) end
  end
  t=t or (W.byRole.hero.alive and W.byRole.hero)
  if t then
   a.rel[t.id]=-1
   pushGoal(a,{kind='remove',motive='revenge',target=t.id,text='отомстить '..N(t,'d'),main2=true},1)
   M.ev(W,'plan',N(a)..' в бешенстве: замысел сорван. Теперь '..G(a,'он','она')..' хочет отомстить '..N(t,'d')..'.',{who=a.id,whom=t.id,tags={'интрига'},cause=U.list(M.lastEvId)})
  end
 elseif a.role=='hero' and out=='fail' then
  -- Горе: виноват тот, кто держал Эликсир и не отдал.
  local cure=I.cure local h=cure and cure.holder and W.agents[cure.holder]
  local t=(h and h~=a and h.alive) and h or (V.alive and V)
  if t then
   a.rel[t.id]=-.9
   pushGoal(a,{kind='remove',motive='revenge',target=t.id,text='поквитаться с '..N(t,'i'),main2=true},1)
   M.ev(W,'plan',N(a)..' не '..G(a,'простил','простила')..' '..N(t,'d')..((W.clock.sick and W.tick<W.clock.sick) and ' того, что сестра теперь обречена.' or ' смерти сестры.'),{who=a.id,whom=t.id,tags={'конфликт'},cause=U.list(M.lastEvId)})
  end
 elseif a.role=='hero' and out=='done' then
  -- E4.4 witness: выздоровевшая сестра рассказывает, что видела, — герой узнаёт тайный замысел злодея
  -- (последствие успеха: своё дело сделано, и оно же втягивает героя в чужое).
  if g.reveals and V.alive and not a.bel['goal:'..V.id] then
   local id=M.ev(W,'learn','Сестра '..N(a,'g')..' очнулась и рассказала, что видела: '..V.name..' '..(U.main(V).kind=='usurp' and 'метит на трон' or 'затевает ритуал Пепла')..'.',{who=a.id,whom=V.id,tags={'интрига'},cause=U.list(M.lastEvId)})
   M.learn(W,a,'goal:'..V.id,U.main(V).kind,id,nil)
  end
  -- Своё дело сделано — теперь злодей (если герой знает о замысле).
  if V.alive and not V.jailed and a.bel['goal:'..V.id] then
   a.rel[V.id]=math.min(a.rel[V.id] or 0,-.7)
   if a.bel['goal:'..V.id].v=='usurp' and not V.wanted then pushGoal(a,{kind='expose',motive='expose_plot',target=V.id,text='разоблачить '..N(V,'a')},1)
   else pushGoal(a,{kind='remove',motive='stop_rite',target=V.id,text='остановить '..N(V,'a')},1) end
  end
 elseif g.kind=='wealth' and out=='done' then
  table.insert(a.goals,{kind='wealth',n=g.n*2,text='разбогатеть ещё больше ('..(g.n*2)..' мон.)'})
 elseif a.role=='mage' and g.kind=='own' and out=='done' and I.relic and not I.relic.gone and I.relic.holder~=a.id then
  table.insert(a.goals,{kind='own',item=I.relic.id,text='изучить Чашу Рассвета, хоть бы и против воли обители',public=true})
 end
end

-- Убежище мира (для «уберечь Чашу»).
function M.refuge(W) for _,l in ipairs(W.locs) do if l.type=='refuge' then return l.id end end return 1 end

-- Подозрение: кого из виденных рядом с местом происшествия a считает виновным.
-- Берём самого «неприятного» (наименьшее rel) из видевшихся за последние 4 такта.
-- Это может быть невиновный — так рождаются ложные обвинения.
function M.suspect(W,a,victimId,ev,what,crime,val)
 local best,br
 for _,id in ipairs(U.keys(a.seen)) do local t=a.seen[id]
  local x=W.agents[id]
  if id~=victimId and x~=a and x.alive and W.tick-t<=4 then
   local r=a.rel[id] or 0
   if not best or r<br or (r==br and id<best.id) then best,br=x,r end
  end
 end
 if best then
  local id=M.ev(W,'suspect',N(a)..' подозревает '..N(best,'a')..': '..what..'.',{who=a.id,whom=best.id,tags={'расследование'},cause={ev}})
  M.learn(W,a,crime..':'..best.id,val,id,nil)
  return best,id
 end
end

--------------------------------------------------------------------------------
-- Передача предмета. Обновляет держателя, историю вещи и знания участников.
--------------------------------------------------------------------------------
--------------------------------------------------------------------------------
-- ЕДИНЫЕ функции состояния предметов (E4.2, ревью Codex 3.2): менять holder/loc/gone/hidden
-- можно ТОЛЬКО через M.move (передать в руки или положить в локацию), M.place (положить и,
-- может быть, спрятать) и M.destroy (уничтожить). Уничтоженную вещь двигать нельзя: M.move вернёт false.
-- Инвариант (проверяет e4sim M.invariants): у вещи ровно одно из «в руках» / «в локации» / gone.
--------------------------------------------------------------------------------
function M.move(W,it,toAgent,toLoc,how,ev)
 local item=W.items[it]
 if item.gone then return false end
 item.holder=toAgent and toAgent.id or nil
 item.loc=toLoc item.vault=nil item.hidden=nil
 item.story[#item.story+1]='т.'..W.tick..': '..how
 if toAgent then M.learn(W,toAgent,'it:'..it,'a'..toAgent.id,ev,nil) end
 W.itemEv=W.itemEv or {} W.itemEv[it]=ev -- последнее событие, изменившее вещь (для причинности E4.3)
 return true
end
-- Положить вещь в локацию; hidden — спрятать (только в месте с тайниками).
function M.place(W,it,loc,hidden,how,ev)
 if not M.move(W,it,nil,loc,how,ev) then return false end
 W.items[it].hidden=hidden and true or nil
 return true
end
-- Уничтожить вещь (яд вылит, письмо сожжено, вмешательство автора). Вход: мир, id вещи, текст для
-- истории вещи, событие. Снимает владельца, локацию, сокровищницу, тайник.
function M.destroy(W,it,how,ev)
 local item=W.items[it]
 if item.gone then return false end
 item.holder=nil item.loc=nil item.vault=nil item.hidden=nil item.gone=true
 item.story[#item.story+1]='т.'..W.tick..': '..how
 W.itemEv=W.itemEv or {} W.itemEv[it]=ev
 return true
end

-- Драка: шанс победы a = Pa^1,5 / (Pa^1,5 + Px^1,5), где P — сила (e4mind M.power).
-- При силе 3 против 5 у слабого ~32%, при 4 против 3 — ~60%. Проигравший теряет 1 здоровье.
local function duel(W,a,x,key)
 local pa,px=math.max(1,Mind.power(W,a))^1.5,math.max(1,Mind.power(W,x))^1.5
 local win=U.roll(W.simSeed,W.tick,key,a.id,x.id)<pa/(pa+px)
 if win then return a,x end return x,a
end

-- Рана/смерть. Мёртвый роняет всё на месте (вещи видны всем, кто придёт).
function M.hurt(W,x,ev,by)
 x.hp=x.hp-1
 if x.hp<=0 then
  x.alive=false x.hp=0
  for _,it in ipairs(W.items) do if it.holder==x.id then M.move(W,it.id,nil,x.loc or M.nearLoc(W,x),'выпал'..U.gi(it,'','а','о')..' из рук '..N(x,'g')..' после смерти',ev) end end
  local id=M.ev(W,'death',N(x)..' '..G(x,'погиб','погибла')..(by and (' от руки '..N(by,'g')) or '')..'.',{who=x.id,whom=by and by.id,loc=x.loc,tags={'конфликт'},cause={ev}})
  return true,id
 end
end
function M.nearLoc(W,x) -- ближайшая локация к клетке (куда уносят тело/вещи с дороги)
 local b,bd for _,l in ipairs(W.locs) do local d=U.hexdist(l.cell,x.cell,W.N) if not bd or d<bd then b,bd=l.id,d end end return b
end

--------------------------------------------------------------------------------
-- Ответ на вопрос «где вещь?». Вход: кто спрашивает a, кого x, предмет it.
-- Выход: значение ответа (или nil — не знает), признак лжи, цена.
-- x лжёт, если вещь нужна ему самому, или он враждует с a (rel < −0,3), или a угрожает его
-- целям, — и при этом бросок < (1 − честность). Ложь: «в каком-нибудь тайнике» или
-- «у такого-то» (козёл отпущения), чтобы отправить a по ложному следу.
--------------------------------------------------------------------------------
local function answer(W,a,x,it)
 local b=x.bel['it:'..it]
 local motive=Mind.needs(W,x,it) or (x.rel[a.id] or 0)<-.3 or (x.role=='villain' and a.role~='villain')
 local lie=motive and U.roll(W.simSeed,W.tick,'lie',x.id,a.id,it)<(1-x.t.honesty)
 if lie then
  local truth=b and b.v or W.items[it].holder and ('a'..W.items[it].holder) or ('l'..(W.items[it].loc or 0))
  local opts={}
  for _,l in ipairs(W.locs) do if (l.hide or l.type=='trade') and 'l'..l.id~=truth then opts[#opts+1]='l'..l.id end end
  for _,y in ipairs(W.agents) do if y~=a and y~=x and y.alive and 'a'..y.id~=truth and y.role~='ruler' then opts[#opts+1]='a'..y.id end end
  local k=1+math.floor(U.roll(W.simSeed,W.tick,'lieto',x.id,it)*#opts)
  return opts[k],true
 end
 if not b then return nil end
 return b.v,false,b.hidden
end

-- Человекочитаемо: «у Эдвина» / «в Крипте королей».
function M.placeText(W,v)
 if not v then return 'неизвестно где' end
 local h,l=Mind.holderOf(v),Mind.locIn(v)
 if h then return 'у '..N(W.agents[h],'g') end
 if l and W.locs[l] then return W.locs[l].inn end
 return 'неизвестно где'
end

--------------------------------------------------------------------------------
-- Исполнители шагов. Каждый: (W, a, s) → ничего; пишут события и меняют мир.
-- Шаг s сформирован в sim/e4mind.lua. Если условия уже не выполняются (человек ушёл,
-- вещи нет) — действие тихо не удаётся; на следующем такте планировщик пересчитает план.
--------------------------------------------------------------------------------
local ACT={}
M.ACT=ACT

local function here(W,a,id) local x=W.agents[id] return x and x.alive and not x.jailed and x.cell==a.cell and x end

ACT.go=function(W,a,s)
 local L=W.locs[s.loc]
 if a.trip~=s.loc then
  a.trip=s.loc
  M.ev(W,'depart',N(a)..' '..G(a,'отправился','отправилась')..' '..L.to..' — '..(s.why or '')..'.',{routine=true,who=a.id,loc=s.loc,tags={'путь'},cause=s.cause})
 end
 local p=U.path(W.map,a.cell,L.cell)
 if not p or #p==0 then return end
 local nxt=p[1]
 a.prog=(a.prog or 0)+1
 if a.prog>=W.map.cells[nxt].cost then
  a.prog=0 a.cell=nxt a.loc=W.map.cells[nxt].loc
  if a.loc==s.loc then a.trip=nil M.ev(W,'arrive',N(a)..' '..G(a,'прибыл','прибыла')..' '..L.to..'.',{routine=true,who=a.id,loc=a.loc,tags={'путь'}}) end
 end
end

ACT.take=function(W,a,s)
 local it=W.items[s.item]
 if it.gone or it.holder or it.loc~=a.loc then return end
 if it.vault and a.role~='keeper' and a.id~=W.rulerId then
  local key=W.byKey.key
  if not key or key.holder~=a.id then return end
 end
 local wasVault=it.vault
 local id=M.ev(W,'take',N(a)..' '..G(a,'забрал','забрала')..' '..it.acc..(wasVault and ' из сокровищницы' or '')..'.',{who=a.id,item=it.id,loc=a.loc,tags=wasVault and {'конфликт'} or {},cause=s.cause,also=wasVault and W.byKey.key and U.list(W.itemEv and W.itemEv[W.byKey.key.id]) or nil})
 M.move(W,it.id,a,nil,N(a)..' '..G(a,'забрал','забрала')..' '..(wasVault and 'из сокровищницы' or W.locs[a.loc].inn),id)
 local seen=witness(W,a.cell,'it:'..it.id,'a'..a.id,id,a)
 if wasVault then
  W.vaultTheft=W.vaultTheft or {}
  W.vaultTheft[it.id]={by=a.id,t=W.tick,ev=id}
  for _,x in ipairs(seen) do M.learn(W,x,'thief:'..a.id,it.id,id,nil) end
 end
end

ACT.search=function(W,a,s)
 local L=W.locs[a.loc] if not L or a.loc~=s.loc then return end
 -- Хозяева места (живут тут) и сторожа (цель guard) не дают чужаку рыться: замечают с шансом 60%.
 -- Сторож-враг (rel < −0,5) и смелый не выпроваживает, а вступает в бой.
 for _,y in ipairs(M.present(W,a.cell,a)) do
  local guard=false
  for _,g in ipairs(y.goals) do if g.kind=='guard' and not g.done and g.loc==a.loc then guard=true end end
  if guard and (y.rel[a.id] or 0)<-.5 and y.t.courage>.5 and U.roll(W.simSeed,W.tick,'guardsearch',y.id,a.id)<.8 then
   local w,l=duel(W,y,a,'guard')
   local id=M.ev(W,'fight',N(y)..' '..G(y,'застал','застала')..' '..N(a,'a')..' '..L.inn..' и '..G(y,'бросился','бросилась')..' в бой. '..(w==y and (N(a)..' '..G(a,'ранен и отступил','ранена и отступила')) or (N(y)..' '..G(y,'ранен','ранена')..', но '..G(y,'задержал','задержала')..' врага'))..'.',{who=y.id,whom=a.id,loc=a.loc,tags={'конфликт'},cause=s.cause})
   M.hurt(W,l,id,w)
   a.rel[y.id]=-1
   if s.item then M.learn(W,y,'seeks:'..a.id..':'..s.item,true,id,a) end
   return
  end
  if (y.home==a.loc or guard) and (y.rel[a.id] or 0)<.4 and U.roll(W.simSeed,W.tick,'guardsearch',y.id,a.id)<.6 then
   y.rel[a.id]=(y.rel[a.id] or 0)-.3
   -- Выгнанный не лезет сюда снова 10 тактов (e4mind: поиск пропускает L, пока a.shoo свежий);
   -- повторная поимка той же парой за 10 тактов — рутина (сжатый журнал её прячет).
   a.shoo=a.shoo or {}
   local again=a.shoo[L.id] and a.shoo[L.id]>W.tick-10
   a.shoo[L.id]=W.tick
   local id=M.ev(W,'caught',N(y)..' '..G(y,'застал','застала')..' '..N(a,'a')..', когда '..G(a,'тот','та')..' рыл'..G(a,'ся','ась')..' '..L.inn..', и '..G(y,'выпроводил','выпроводила')..' '..G(a,'его','её')..'.',{who=y.id,whom=a.id,loc=a.loc,tags={'конфликт'},cause=s.cause,routine=again})
   if s.item then M.learn(W,y,'seeks:'..a.id..':'..s.item,true,id,a) end
   return
  end
 end
 local map=Mind.hasKind(W,a,'map')
 local found
 for _,it in ipairs(W.items) do
  if it.hidden and it.loc==a.loc and not it.holder then
   -- шанс найти: 45% (+30% с картой подземелий), нужный предмет ищут внимательнее (+15%)
   local p=.45+(map and .3 or 0)+(it.id==s.item and .15 or 0)
   if U.roll(W.simSeed,W.tick,'search',a.id,it.id)<p then found=it break end
  end
 end
 local cause=s.cause
 if found then
  local id=M.ev(W,'find',N(a)..' '..G(a,'нашёл','нашла')..' '..found.acc..' '..L.inn..'.',{who=a.id,item=found.id,loc=a.loc,tags={'расследование'},cause=cause})
  M.move(W,found.id,a,nil,N(a)..' '..G(a,'нашёл','нашла')..' '..L.inn,id)
  witness(W,a.cell,'it:'..found.id,'a'..a.id,id,a)
 else
  a.searched[a.loc..':'..s.item]=true
  local b=a.bel['it:'..s.item]
  if b and b.v=='l'..a.loc then
   a.miss=(a.miss or 0)+1
   if a.miss>=2 then a.miss=0 M.falseTrail(W,a,s.item,b) end
  end
  M.ev(W,'search',N(a)..' '..G(a,'обшарил','обшарила')..' всё '..L.inn..', но ничего не '..G(a,'нашёл','нашла')..'.',{routine=true,who=a.id,loc=a.loc,tags={'расследование'},cause=cause})
 end
 if L.danger and U.roll(W.simSeed,W.tick,'danger',a.id)<.25*(1.2-a.t.courage) then
  local id=M.ev(W,'wound',N(a)..' '..G(a,'ранен','ранена')..' — '..L.nom..' не прощает чужаков.',{who=a.id,loc=a.loc,tags={'конфликт'}})
  M.hurt(W,a,id)
 end
end

-- Ложный след раскрыт: вещи там, куда указали, нет. Если указавший солгал — a может это понять.
function M.falseTrail(W,a,it,b)
 a.bel['it:'..it]=nil
 local src=b.src and b.src~=a.id and W.agents[b.src] -- «сам себе солгал» не бывает: своё старое знание просто устарело
 local item=W.items[it]
 if src then
  if b.lie then
   a.rel[src.id]=(a.rel[src.id] or 0)-.6
   a.bel['liar:'..src.id]={v=true,t=W.tick}
   M.ev(W,'unmask',N(a)..' '..G(a,'понял','поняла')..', что '..N(src)..' '..G(src,'солгал','солгала')..' про '..item.acc..'.',{who=a.id,whom=src.id,item=it,tags={'обман','расследование'},cause={b.ev}})
  else
   a.rel[src.id]=(a.rel[src.id] or 0)-.15
   M.ev(W,'stale',N(a)..' не '..G(a,'нашёл','нашла')..' '..item.acc..' там, где '..G(src,'говорил','говорила')..' '..N(src)..': сведения устарели.',{who=a.id,whom=src.id,item=it,tags={'расследование'},cause={b.ev}})
  end
 end
end

ACT.ask=function(W,a,s)
 local x=here(W,a,s.who) if not x then return end
 local it=W.items[s.item]
 a.asked[x.id..':'..it.id]=true
 -- Жадный и не друг берёт за сведения 2 монеты (трактирщик — всегда).
 local fee=((x.role=='innkeeper') or (x.t.greed>.65 and (x.rel[a.id] or 0)<.3)) and 2 or 0
 if fee>0 and a.gold<fee then fee=0 end
 a.gold=a.gold-fee x.gold=x.gold+fee
 local v,lie,hid=answer(W,a,x,it.id)
 local id
 if not v then
  id=M.ev(W,'ask',N(a)..' '..G(a,'спросил','спросила')..' '..N(x,'a')..' про '..it.acc..'. '..N(x)..' не знает.',{routine=true,who=a.id,whom=x.id,item=it.id,loc=a.loc,tags={'расследование'},cause=s.cause})
 else
  id=M.ev(W,'ask',N(a)..' '..G(a,'спросил','спросила')..' '..N(x,'a')..' про '..it.acc..(fee>0 and (' (за '..fee..' мон.)') or '')..'. Ответ: «'..M.placeText(W,v)..'».',
   {who=a.id,whom=x.id,item=it.id,loc=a.loc,tags=lie and {'обман','расследование'} or {'расследование'},cause=s.cause,
    note=lie and ('ложь: на деле '..M.placeText(W,it.holder and 'a'..it.holder or 'l'..(it.loc or 0))) or nil})
  M.learn(W,a,'it:'..it.id,v,id,x,{lie=lie,hidden=hid or (Mind.locIn(v) and W.locs[Mind.locIn(v)].hide)})
  if lie then betray(W,id,x,a) end
 end
 -- Спрошенный (и все рядом) теперь знают, что a ищет эту вещь.
 M.learn(W,x,'seeks:'..a.id..':'..it.id,true,id,a)
 for _,y in ipairs(M.present(W,a.cell,a,x)) do M.learn(W,y,'seeks:'..a.id..':'..it.id,true,id,nil) end
end

ACT.askpos=function(W,a,s)
 local x=here(W,a,s.who) if not x then return end
 local t=W.agents[s.target]
 a.asked[x.id..':p'..t.id]=true
 local b=x.bel['pos:'..t.id]
 local lie=(x.rel[t.id] or 0)>.5 and (x.rel[a.id] or 0)<0 and U.roll(W.simSeed,W.tick,'liep',x.id)<(1-x.t.honesty)
 local v=b and b.v>0 and b.v or nil
 if lie then v=W.locs[1+math.floor(U.roll(W.simSeed,W.tick,'liepl',x.id)*#W.locs)].id end
 local id=M.ev(W,'ask',N(a)..' '..G(a,'спросил','спросила')..' '..N(x,'a')..', где '..N(t)..'. Ответ: «'..(v and W.locs[v].inn or 'не знаю')..'».',{who=a.id,whom=x.id,loc=a.loc,tags=lie and {'обман','расследование'} or {'расследование'},note=lie and 'ложь: прикрывает друга' or nil})
 if v then M.learn(W,a,'pos:'..t.id,v,id,x,{lie=lie}) end
end

ACT.listen=function(W,a,s)
 if a.loc~=s.loc then return end
 a.heard[a.loc]=W.tick
 local pool=W.gossip[a.loc] or {}
 local inn=W.byRole.innkeeper
 local paid=0
 if inn and inn.alive and inn.loc==a.loc and inn~=a and a.gold>=1 then a.gold=a.gold-1 inn.gold=inn.gold+1 paid=1 end
 -- Сначала слухи о нужной вещи, затем свежие (до 2, а с платой трактирщику — до 3).
 local got={}
 local want='it:'..(s.item or 0)
 for i=#pool,1,-1 do local f=pool[i] if f.key==want then got[#got+1]=f break end end
 for i=#pool,1,-1 do
  if #got>=2+paid then break end
  local f=pool[i] local b=a.bel[f.key]
  if f.key~=want and (not b or b.v~=f.v) and not f.key:match('^goal:'..a.id..'$') then got[#got+1]=f end
 end
 local heard={}
 local id=M.ev(W,'listen',N(a)..' '..G(a,'слушал','слушала')..' разговоры '..W.locs[a.loc].inn..'.',{who=a.id,loc=a.loc,tags={'расследование'},cause=s.cause})
 for _,f in ipairs(got) do
  heard[#heard+1]=f.text
  M.learn(W,a,f.key,f.v,f.ev>0 and f.ev or id,f.by and W.agents[f.by] or nil,{lie=not f.truth,hidden=f.hidden})
 end
 if #heard>0 then W.events[id].text=W.events[id].text..' Слухи: '..table.concat(heard,'; ')..'.' else W.events[id].routine=true end
 if s.item then M.addGossip(W,a.loc,{key='seeks:'..a.id..':'..s.item,v=true,ev=id,truth=true,text=N(a)..' выспрашивает про '..W.items[s.item].acc}) end
 if #got==0 then a.searched['listen'..a.loc..':'..(s.item or 0)]=true end
end

-- Добавить слух в место сведений (без повторов ключа: новый вытесняет старый).
function M.addGossip(W,loc,f)
 local pool=W.gossip[loc] if not pool then return end
 for i=#pool,1,-1 do if pool[i].key==f.key then table.remove(pool,i) end end
 pool[#pool+1]=f
 if #pool>24 then table.remove(pool,1) end
end

-- Вещь доверена a хозяином (ключ казначею, печать — правителю): продать/отдать её чужому —
-- предательство хозяина, если тот доверял a. Хозяин вещи — it.owner (см. e4sim.run).
function M.duty(W,id,a,it)
 local o=it.owner and W.agents[it.owner]
 if o and o~=a and (o.rel[a.id] or 0)>=.3 then tag(W,id,'предательство') W.events[id].note=(W.events[id].note and W.events[id].note..'; ' or '')..'вещь доверил'..G(o,'','а')..' '..N(o) end
end

ACT.buy=function(W,a,s)
 local x=here(W,a,s.who) if not x then return end
 local it=W.items[s.item]
 if it.holder~=x.id then -- вещи у него уже нет: знание устарело
  local b=a.bel['it:'..it.id] if b then M.falseTrail(W,a,it.id,b) end return end
 local p=Mind.price(W,x,it)
 if Mind.needs(W,x,it.id) or a.gold<p or (x.id==W.rulerId and (it.kind=='seal' or it.kind=='regalia')) then
  M.ev(W,'refuse',N(x)..' '..G(x,'отказался','отказалась')..' продать '..N(a,'d')..' '..it.acc..'.',{who=x.id,whom=a.id,item=it.id,loc=a.loc,tags={'сделка'}})
  if x.hold then x.hold[it.id]=true end
  M.learn(W,x,'seeks:'..a.id..':'..it.id,true,nil,a)
  a.bel['it:'..it.id].noSale=true
  return
 end
 a.gold=a.gold-p x.gold=x.gold+p
 local id=M.ev(W,'buy',N(a)..' '..G(a,'купил','купила')..' у '..N(x,'g')..' '..it.acc..' за '..p..' мон.',{who=a.id,whom=x.id,item=it.id,loc=a.loc,tags={'сделка'},cause=s.cause})
 M.duty(W,id,x,it)
 M.move(W,it.id,a,nil,N(a)..' '..G(a,'купил','купила')..' у '..N(x,'g'),id)
 M.learn(W,x,'it:'..it.id,'a'..a.id,id,nil)
 if it.kind=='poison' then x.bel['sold:poison']={v=a.id,t=W.tick,ev=id} end
end

ACT.sell=function(W,a,s)
 local x=here(W,a,s.who) if not x then return end
 local it=W.items[s.item] if it.holder~=a.id then return end
 local p=math.floor(it.value/2)
 if x.gold<p then return end
 a.gold=a.gold+p x.gold=x.gold-p
 local id=M.ev(W,'sell',N(a)..' '..G(a,'продал','продала')..' '..N(x,'d')..' '..it.acc..' за '..p..' мон.',{who=a.id,whom=x.id,item=it.id,loc=a.loc,tags={'сделка'}})
 M.duty(W,id,a,it)
 M.move(W,it.id,x,nil,N(a)..' '..G(a,'продал','продала')..' '..N(x,'d'),id)
 M.learn(W,a,'it:'..it.id,'a'..x.id,id,nil)
 -- Улика попала в руки грамотного купца: он прочтёт и поймёт, что держит.
 if it.kind=='proof' and it.content and x.t.greed>.5 then
  M.learn(W,x,'goal:'..it.content.about,it.content.goal,id,nil)
  M.ev(W,'read',N(x)..' '..G(x,'прочёл','прочла')..' '..it.acc..' и '..G(x,'понял','поняла')..', чья это тайна.',{who=x.id,item=it.id,tags={'интрига'}})
 end
end

ACT.swap=function(W,a,s)
 local x=here(W,a,s.who) if not x then return end
 local it,gv=W.items[s.item],W.items[s.give]
 if it.holder~=x.id or gv.holder~=a.id then return end
 if not Mind.needs(W,x,gv.id) then return end
 local id=M.ev(W,'swap',N(a)..' и '..N(x)..' обменялись: '..gv.nom..' за '..it.acc..'.',{who=a.id,whom=x.id,item=it.id,give=gv.id,loc=a.loc,tags={'сделка'},cause=s.cause})
 M.move(W,it.id,a,nil,'выменян'..U.gi(it,'','а','о')..' '..N(a,'i')..' у '..N(x,'g'),id)
 M.move(W,gv.id,x,nil,'отдан'..U.gi(gv,'','а','о')..' '..N(x,'d')..' в обмен',id)
 a.rel[x.id]=(a.rel[x.id] or 0)+.2 x.rel[a.id]=(x.rel[a.id] or 0)+.2
 if x.hold then x.hold[it.id]=nil end
end

ACT.beg=function(W,a,s)
 local x=here(W,a,s.who) if not x then return end
 local it=W.items[s.item] if it.holder~=x.id then return end
 if (x.rel[a.id] or 0)>=.4 and not Mind.needs(W,x,it.id) then
  local id=M.ev(W,'gift',N(x)..' '..G(x,'отдал','отдала')..' '..N(a,'d')..' '..it.acc..' по дружбе.',{who=x.id,whom=a.id,item=it.id,loc=a.loc,tags={'сделка'}})
  M.move(W,it.id,a,nil,'подарен'..U.gi(it,'','а','о')..' '..N(a,'d'),id)
 else
  a.rel[x.id]=(a.rel[x.id] or 0)-.1
  M.ev(W,'refuse',N(x)..' не '..G(x,'дал','дала')..' '..N(a,'d')..' '..it.acc..'.',{who=x.id,whom=a.id,item=it.id,loc=a.loc,tags={}})
  a.bel['it:'..it.id].noSale=true
 end
end

-- Шантаж (рычаг s.lev: долг, известное преступление, тайна; см. e4mind M.leverage).
-- x уступает с шансом 35% + (1 − верность)·50% − смелость·20% (+ до 30% у должника перед сроком долга).
-- Уступил — становится сообщником (x.accomplice): знает замысел и может потом сдать (e4act react 'wanted').
-- Не уступил — обида, и верный x идёт предупредить правителя.
function M.debtPressure(W,x)
 if not W.clock.debt or x.role~='keeper' then return 0 end
 local paid=false for _,g in ipairs(x.goals) do if g.kind=='debt' and g.paid then paid=true end end
 if paid then return 0 end
 return U.clamp(1-(W.clock.debt-W.tick)/W.clock.debt,0,1)*.3
end
ACT.press=function(W,a,s)
 local x=here(W,a,s.who) if not x then return end
 local it=W.items[s.item] if it.holder~=x.id then return end
 local lev=s.lev or 'долг'
 a.asked['press'..x.id]=W.tick
 local p=.35+(1-x.t.loyalty)*.5-x.t.courage*.2+M.debtPressure(W,x)
 if U.roll(W.simSeed,W.tick,'press',a.id,x.id)<p then
  local id=M.ev(W,'press',N(a)..' '..G(a,'надавил','надавила')..' на '..N(x,'a')..' ('..lev..'), и '..N(x)..' '..G(x,'отдал','отдала')..' '..it.acc..'.',{who=a.id,whom=x.id,item=it.id,loc=a.loc,tags={'интрига'},cause=s.cause})
  M.move(W,it.id,a,nil,N(x)..' '..G(x,'отдал','отдала')..' под давлением '..N(a,'g'),id)
  M.duty(W,id,x,it)
  if lev=='долг' then for _,g in ipairs(x.goals) do if g.kind=='debt' and not g.done then g.paid=true g.done=true g.status='achieved' g.doneAt=W.tick end end a.bel['debt:'..x.id]=nil end
  -- сообщник: знает, зачем это нужно a (если у a тайная цель)
  x.accomplice=a.id
  if U.main(a) and U.main(a).secret then x.bel['goal:'..a.id]={v=U.main(a).kind,t=W.tick,ev=id} end
 else
  x.rel[a.id]=(x.rel[a.id] or 0)-.4
  local id=M.ev(W,'press',N(a)..' '..G(a,'пытался','пыталась')..' давить на '..N(x,'a')..' ('..lev..'), но '..N(x)..' не '..G(x,'уступил','уступила')..'.',{who=a.id,whom=x.id,item=it.id,loc=a.loc,tags={'интрига','конфликт'}})
  M.learn(W,x,'seeks:'..a.id..':'..it.id,true,id,a)
  if x.t.loyalty>.5 and (it.kind=='key' or it.kind=='seal' or it.kind=='regalia') then
   x.bel['goal:'..a.id]={v=U.main(a) and U.main(a).kind or 'usurp',t=W.tick,ev=id}
   pushGoal(x,{kind='report',motive='loyalty',target=a.id,crime='goal',text='предупредить правителя о '..U.decl(a.name,a.sex,'p'),react=id},1)
  end
  if lev=='долг' then a.bel['debt:'..x.id]=nil end -- второй раз не прокатит
 end
end

-- Подкуп хранителя (вещь по долгу службы). Согласие: бросок < жадность − 0,6·верность + 0,3
-- (+ давление срока долга). Согласился — предал хозяина вещи (M.duty) и стал сообщником.
ACT.bribe=function(W,a,s)
 local x=here(W,a,s.who) if not x then return end
 local it=W.items[s.item] if it.holder~=x.id or a.gold<s.price then return end
 local p=x.t.greed-.6*x.t.loyalty+.3+M.debtPressure(W,x)
 if U.roll(W.simSeed,W.tick,'bribe',a.id,x.id)<p then
  a.gold=a.gold-s.price x.gold=x.gold+s.price
  local id=M.ev(W,'bribe',N(a)..' '..G(a,'подкупил','подкупила')..' '..N(x,'a')..': '..s.price..' мон. за '..it.acc..'.',{who=a.id,whom=x.id,item=it.id,loc=a.loc,tags={'интрига'},cause=s.cause,note='тайная сделка'})
  M.move(W,it.id,a,nil,N(x)..' '..G(x,'продал','продала')..' '..N(a,'d')..' за взятку',id)
  M.duty(W,id,x,it)
  x.accomplice=a.id
  if U.main(a) and U.main(a).secret then x.bel['goal:'..a.id]={v=U.main(a).kind,t=W.tick,ev=id} end
 else
  x.rel[a.id]=(x.rel[a.id] or 0)-.3
  local id=M.ev(W,'bribe',N(x)..' '..G(x,'отверг','отвергла')..' взятку '..N(a,'g')..' за '..it.acc..'.',{who=x.id,whom=a.id,item=it.id,loc=a.loc,tags={'интрига'}})
  if x.hold then x.hold[it.id]=true end
  a.asked['bribe'..x.id..':'..it.id]=true
  M.learn(W,x,'seeks:'..a.id..':'..it.id,true,id,a)
 end
end

-- Обещание: x отдаёт вещь сейчас, a обещает заплатить s.price через 15 тактов (e4sim promises).
-- x соглашается с шансом 50% + 40%·жадность, если не враг a.
ACT.promise=function(W,a,s)
 local x=here(W,a,s.who) if not x then return end
 local it=W.items[s.item] if it.holder~=x.id or Mind.needs(W,x,it.id) then return end
 a.promises=a.promises or {}
 if U.roll(W.simSeed,W.tick,'promise',a.id,x.id)<.5+.4*x.t.greed-((x.rel[a.id] or 0)<.2 and .2 or 0) then
  local id=M.ev(W,'promise',N(a)..' '..G(a,'уговорил','уговорила')..' '..N(x,'a')..' отдать '..it.acc..' в долг: обещал'..G(a,'','а')..' '..s.price..' мон. через 15 тактов.',{who=a.id,whom=x.id,item=it.id,loc=a.loc,tags={'сделка'},cause=s.cause})
  M.move(W,it.id,a,nil,N(x)..' '..G(x,'отдал','отдала')..' в долг '..N(a,'d'),id)
  a.promises[x.id]={item=it.id,price=s.price,due=W.tick+15,ev=id}
  x.rel[a.id]=math.max(x.rel[a.id] or 0,.3) -- поверил на слово
 else
  a.promises[x.id]={refused=true}
  M.ev(W,'refuse',N(x)..' не '..G(x,'поверил','поверила')..' '..N(a,'d')..' на слово.',{who=x.id,whom=a.id,item=it.id,loc=a.loc,tags={},routine=true})
 end
end

-- Угроза: x отдаёт вещь с шансом 35% + 12%·перевес силы − 30%·смелость; иначе даёт отпор
-- (смелый — драка) и запоминает угрозу (донесёт).
ACT.threaten=function(W,a,s)
 local x=here(W,a,s.who) if not x then return end
 local it=W.items[s.item] if it.holder~=x.id then return end
 local edge=Mind.power(W,a)-Mind.power(W,x)
 if U.roll(W.simSeed,W.tick,'threat',a.id,x.id)<.35+.12*edge-.3*x.t.courage then
  local id=M.ev(W,'threaten',N(a)..' '..G(a,'запугал','запугала')..' '..N(x,'a')..', и '..N(x)..' '..G(x,'отдал','отдала')..' '..it.acc..'.',{who=a.id,whom=x.id,item=it.id,loc=a.loc,tags={'конфликт','интрига'},cause=s.cause})
  betray(W,id,a,x)
  M.move(W,it.id,a,nil,'отдан'..U.gi(it,'','а','о')..' '..N(a,'d')..' под угрозой',id)
  x.rel[a.id]=-.8
  M.learn(W,x,'assault:'..a.id,x.id,id,nil)
 else
  local id=M.ev(W,'threaten',N(a)..' '..G(a,'угрожал','угрожала')..' '..N(x,'d')..', но '..N(x)..' не '..G(x,'испугался','испугалась')..'.',{who=a.id,whom=x.id,item=it.id,loc=a.loc,tags={'конфликт'},cause=s.cause})
  x.rel[a.id]=-.8
  M.learn(W,x,'assault:'..a.id,x.id,id,nil)
  a.fails=a.fails or {} a.fails[x.id]=(a.fails[x.id] or 0)+1
  if x.t.courage>.6 then local w,l=duel(W,x,a,'thr') M.hurt(W,l,id,w)
   W.events[id].text=W.events[id].text..' Дошло до драки: '..N(l)..' '..G(l,'ранен','ранена')..'.' end
 end
end

-- Вымогательство: «плати 8 монет, или все узнают». x платит с шансом 50% + 30%·(1 − смелость).
-- Бесчестный x, которого шантажируют, решает убрать шантажиста.
ACT.extort=function(W,a,s)
 local x=here(W,a,s.who) if not x or x.gold<8 then return end
 a.asked['ext'..x.id]=W.tick
 local lev=Mind.leverage(W,a,x) or 'знает тайну'
 if U.roll(W.simSeed,W.tick,'extort',a.id,x.id)<.5+.3*(1-x.t.courage) then
  x.gold=x.gold-8 a.gold=a.gold+8
  local id=M.ev(W,'extort',N(a)..' '..G(a,'вытряс','вытрясла')..' из '..N(x,'g')..' 8 мон. за молчание ('..lev..').',{who=a.id,whom=x.id,loc=a.loc,tags={'интрига'},cause=U.list(M.levEv(W,a,x)),note='шантаж'})
  x.rel[a.id]=-.7
  if x.t.honesty<.35 then
   pushGoal(x,{kind='remove',motive='silence_witness',target=a.id,text='избавиться от шантажиста '..N(a,'g'),react=id},2)
   M.ev(W,'plan',N(x)..' решает избавиться от шантажиста '..N(a,'g')..'.',{who=x.id,whom=a.id,tags={'интрига'},cause={id}})
  end
 else
  x.rel[a.id]=-.8
  M.ev(W,'extort',N(x)..' '..G(x,'отказался','отказалась')..' платить '..N(a,'d')..' за молчание.',{who=x.id,whom=a.id,loc=a.loc,tags={'интрига','конфликт'},cause=U.list(M.levEv(W,a,x))})
  -- отказ — шантажист выполняет угрозу: рассказывает правителю (если тот не сам x)
  local R=W.rulerId and W.agents[W.rulerId]
  if R and R~=x and R~=a then pushGoal(a,{kind='report',motive='spite',target=x.id,crime='secret',text='выдать тайну '..N(x,'g')..' правителю',react=true},1) end
 end
end

-- Укрывательство: разыскиваемый просит убежища у хозяина убежища (настоятельница).
-- Хозяин пускает, если не враг (rel ≥ −0,2) и не знает за просителем убийства. Без хозяина — прячется сам.
ACT.shelter=function(W,a,s)
 a.asked['shelter'..a.loc]=true
 local host=s.who and here(W,a,s.who)
 if host and ((host.rel[a.id] or 0)<-.2 or host.bel['killer:'..a.id]) then
  M.ev(W,'refuse',N(host)..' не '..G(host,'пустил','пустила')..' '..N(a,'a')..' под свой кров.',{who=host.id,whom=a.id,loc=a.loc,tags={'конфликт'}})
  return
 end
 a.sheltered=a.loc
 local id=M.ev(W,'shelter',(host and (N(host)..' '..G(host,'укрыл','укрыла')..' '..N(a,'a')) or (N(a)..' '..G(a,'спрятался','спряталась')))..' '..W.locs[a.loc].inn..' от стражи.',{who=host and host.id or a.id,whom=a.id,loc=a.loc,tags={'интрига'}})
 if host then host.rel[a.id]=(host.rel[a.id] or 0)+.2 a.rel[host.id]=(a.rel[host.id] or 0)+.4 end
 for _,l in ipairs(W.locs) do if l.type=='info' then M.addGossip(W,l.id,{key='pos:'..a.id,v=a.loc,ev=id,truth=true,text=N(a)..' прячется '..W.locs[a.loc].inn}) end end
end

-- Кража. Шанс: 50% (+25% вору, +10% если жертва в пути), −20%·смелость жертвы.
-- Каждый посторонний на клетке замечает с шансом 40%. Неудача = поймали за руку.
ACT.steal=function(W,a,s)
 local x=here(W,a,s.who) if not x then return end
 local it=W.items[s.item]
 if it.holder~=x.id then local b=a.bel['it:'..it.id] if b then M.falseTrail(W,a,it.id,b) end return end
 local p=.5+(a.role=='thief' and .25 or 0)+(x.loc and 0 or .1)-x.t.courage*.2
 local ok=U.roll(W.simSeed,W.tick,'steal',a.id,x.id)<p
 if ok then
  local id=M.ev(W,'steal',N(a)..' '..G(a,'украл','украла')..' у '..N(x,'g')..' '..it.acc..'.',{who=a.id,whom=x.id,item=it.id,loc=a.loc,tags={'конфликт'},cause=s.cause,note=N(x)..' пока не '..G(x,'знает','знает')})
  betray(W,id,a,x)
  M.move(W,it.id,a,nil,'украден'..U.gi(it,'','а','о')..' '..N(a,'i')..' у '..N(x,'g'),id)
  x.lost=x.lost or {} x.lost[it.id]={t=W.tick,ev=id}
  for _,y in ipairs(M.present(W,a.cell,a,x)) do
   if U.roll(W.simSeed,W.tick,'notice',y.id,a.id)<.4 then M.learn(W,y,'thief:'..a.id,it.id,id,nil) M.learn(W,y,'it:'..it.id,'a'..a.id,id,nil) end
  end
 else
  local id=M.ev(W,'caught',N(x)..' '..G(x,'поймал','поймала')..' '..N(a,'a')..' за руку при попытке украсть '..it.acc..'.',{who=x.id,whom=a.id,item=it.id,loc=a.loc,tags={'конфликт'},cause=s.cause})
  x.rel[a.id]=(x.rel[a.id] or 0)-.7
  witness(W,a.cell,'thief:'..a.id,it.id,id,a)
  M.learn(W,x,'seeks:'..a.id..':'..it.id,true,id,a)
  if x.hold then x.hold[it.id]=true end
  if a.job then a.job.fails=(a.job.fails or 0)+1 end
  a.fails=a.fails or {} a.fails[x.id]=(a.fails[x.id] or 0)+1
 end
end

-- Карманная кража монет (вор и прочие бесчестные). Берут до 8 монет.
ACT.pick=function(W,a,s)
 local x=here(W,a,s.who) if not x or x.gold<=0 then return end
 a.asked['pick'..x.id]=W.tick
 local p=.55+(a.role=='thief' and .2 or 0)-x.t.courage*.2
 if U.roll(W.simSeed,W.tick,'pick',a.id,x.id)<p then
  local n=math.min(x.gold,8) x.gold=x.gold-n a.gold=a.gold+n
  local id=M.ev(W,'pick',N(a)..' '..G(a,'срезал','срезала')..' кошель у '..N(x,'g')..' ('..n..' мон.).',{who=a.id,whom=x.id,loc=a.loc,tags={'конфликт'},note=N(x)..' заметит пропажу позже'})
  x.lostGold={t=W.tick,ev=id,n=n}
 else
  local id=M.ev(W,'caught',N(x)..' '..G(x,'поймал','поймала')..' '..N(a,'a')..' с рукой в '..G(x,'его','её')..' кошельке.',{who=x.id,whom=a.id,loc=a.loc,tags={'конфликт'}})
  x.rel[a.id]=(x.rel[a.id] or 0)-.6
  witness(W,a.cell,'thief:'..a.id,0,id,a)
 end
end

-- Отнять силой: драка, победитель-нападающий забирает вещь; под стражей — сразу в розыск.
ACT.rob=function(W,a,s)
 local x=here(W,a,s.who) if not x then return end
 local it=W.items[s.item]
 if it.holder~=x.id then local b=a.bel['it:'..it.id] if b then M.falseTrail(W,a,it.id,b) end return end
 local w,l=duel(W,a,x,'rob')
 local id=M.ev(W,'fight','',{who=a.id,whom=x.id,item=it.id,loc=a.loc,tags={'конфликт'},cause=s.cause})
 W.events[id].text=N(a)..' '..G(a,'напал','напала')..' на '..N(x,'a')..' ради '..it.gen..'. '..(w==a and (N(a)..' '..G(a,'одолел','одолела')..' и '..G(a,'забрал','забрала')..' добычу') or (N(x)..' '..G(x,'отбился','отбилась')))..'.'
 betray(W,id,a,x)
 x.rel[a.id]=-1
 M.hurt(W,l,id,w)
 if w==a and it.holder==x.id then M.move(W,it.id,a,nil,'отнят'..U.gi(it,'','а','о')..' силой '..N(a,'i'),id) end
 witness(W,a.cell,'thief:'..a.id,it.id,id,a)
 M.learn(W,x,'thief:'..a.id,it.id,id,nil)
 M.guardsSee(W,a,id,'разбой')
end

-- Нападение насмерть (до двух обменов ударами; при смерти жертва роняет вещи).
ACT.attack=function(W,a,s)
 local x=here(W,a,s.who) if not x then return end
 local id=M.ev(W,'fight',N(a)..' '..G(a,'напал','напала')..' на '..N(x,'a')..'.',{who=a.id,whom=x.id,loc=a.loc,tags={'конфликт'},cause=s.cause})
 betray(W,id,a,x)
 x.rel[a.id]=-1
 local dead
 for k=1,2 do
  if not (a.alive and x.alive) then break end
  local w,l=duel(W,a,x,'atk'..k)
  local died,did=M.hurt(W,l,id,w)
  if died then dead=l
   if l==x then witness(W,a.cell,'killer:'..a.id,x.id,did,a) witness(W,a.cell,'dead:'..x.id,'клинок',did) end
   if l==a then witness(W,a.cell,'dead:'..a.id,'клинок',did) end
   break end
 end
 if not dead then
  W.events[id].text=W.events[id].text..' Оба ранены, '..N(x)..' '..G(x,'вырвался','вырвалась')..'.'
  witness(W,a.cell,'assault:'..a.id,x.id,id,a)
  M.learn(W,x,'assault:'..a.id,x.id,id,nil)
 end
 M.guardsSee(W,a,id,dead==x and 'убийство' or 'нападение')
end

-- Яд. Успех 75%. Смерть «внезапная»: свидетели видят смерть, но не причину.
ACT.poison=function(W,a,s)
 local x=here(W,a,s.who) if not x then return end
 local p=Mind.hasKind(W,a,'poison') if not p then return end
 local pev=W.itemEv and W.itemEv[p.id] -- как яд попал в руки: причина отравления
 M.destroy(W,p.id,'вылит в кубок '..N(x,'g'))
 if U.roll(W.simSeed,W.tick,'poison',a.id,x.id)<.75 then
  local id=M.ev(W,'poison',N(a)..' '..G(a,'подлил','подлила')..' сонную траву в кубок '..N(x,'g')..'.',{who=a.id,whom=x.id,loc=a.loc,tags={'конфликт','интрига'},cause=s.cause,also=U.list(pev),note='никто не видел'})
  betray(W,id,a,x)
  x.hp=1
  local _,did=M.hurt(W,x,id,nil)
  W.events[did].text=N(x)..' внезапно '..G(x,'скончался','скончалась')..' '..(x.loc and W.locs[x.loc].inn or 'в пути')..'.'
  W.events[did].note='яд, '..N(a)
  for _,y in ipairs(W.agents) do if y.alive and y~=a and (y.cell==x.cell or y.id==W.rulerId) then M.learn(W,y,'dead:'..x.id,'внезапно',did,nil) end end
 else
  M.ev(W,'poison',N(a)..' '..G(a,'пытался','пыталась')..' отравить '..N(x,'a')..', но '..N(x)..' не '..G(x,'допил','допила')..' кубок.',{who=a.id,whom=x.id,loc=a.loc,tags={'конфликт','интрига'},also=U.list(pev),note='никто не заметил'})
 end
end

-- Наём вора: кража вещи (fetch) или убийство (kill). Половина платы вперёд.
ACT.hire=function(W,a,s)
 local t=here(W,a,s.who) if not t or t.job then return end
 local victim=W.agents[s.victim]
 local half=math.ceil(s.pay/2)
 if a.gold<half or (t.rel[victim.id] or 0)>=.5 or (s.kind=='kill' and t.t.honesty>.3) then
  M.ev(W,'refuse',N(t)..' '..G(t,'отказался','отказалась')..' от заказа '..N(a,'g')..'.',{who=t.id,whom=a.id,loc=a.loc,tags={'интрига'}})
  a.asked['hire'..t.id]=true
  return
 end
 a.gold=a.gold-half t.gold=t.gold+half
 t.job={kind=s.kind,item=s.item,victim=victim.id,by=a.id,rest=s.pay-half,t=W.tick}
 t.employers=t.employers or {} t.employers[a.id]=s.kind
 local what=s.kind=='kill' and ('убить '..N(victim,'a')) or ('добыть '..W.items[s.item].acc..' у '..N(victim,'g'))
 local id=M.ev(W,'hire',N(a)..' '..G(a,'нанял','наняла')..' '..N(t,'a')..' '..what..' за '..s.pay..' мон. (половина вперёд).',{who=a.id,whom=t.id,item=s.item,loc=a.loc,tags={'интрига'},cause=s.cause,note='сделка тайная'})
 t.job.ev=id
 if s.kind=='kill' then pushGoal(t,{kind='kill',motive='hire',target=victim.id,text=what,job=true},1)
 else
  pushGoal(t,{kind='deliver',motive='hire',item=s.item,to=a.id,text=what..' для '..N(a,'g'),job=true},1)
  local b=a.bel['it:'..s.item] if b then M.learn(W,t,'it:'..s.item,b.v,id,a,{hidden=b.hidden}) end
 end
 M.learn(W,t,'pos:'..victim.id,Mind.posOf(a,victim) or victim.home,id,a)
end

-- Сдать вещь (наёмник → заказчик, или кому угодно). Заказчик доплачивает остаток.
ACT.give=function(W,a,s)
 local x=here(W,a,s.who) if not x then return end
 local it=W.items[s.item] if it.holder~=a.id then return end
 local job=a.job
 if job and job.item==it.id then
  if x.gold<job.rest then
   -- Заказчику нечем платить: наёмник оставляет вещь себе (и обиду).
   a.rel[x.id]=-.6
   M.ev(W,'refuse',N(x)..' не может доплатить '..N(a,'d')..', и '..N(a)..' уносит '..it.acc..' с собой.',{who=a.id,whom=x.id,item=it.id,tags={'конфликт'}})
   a.job=nil for _,g in ipairs(a.goals) do if g.job and not g.done then g.done=true g.status='abandoned' g.doneAt=W.tick end end
   return
  end
  x.gold=x.gold-job.rest a.gold=a.gold+job.rest
 end
 local id=M.ev(W,'give',N(a)..' '..G(a,'передал','передала')..' '..N(x,'d')..' '..it.acc..(job and ' — заказ выполнен' or '')..'.',{who=a.id,whom=x.id,item=it.id,loc=a.loc,tags={'сделка'},cause=job and {job.ev} or nil})
 if job and job.by~=x.id then tag(W,id,'предательство') W.events[id].text=W.events[id].text..' Прежний наниматель, '..N(W.agents[job.by])..', ничего не получит.' end
 M.move(W,it.id,x,nil,N(a)..' '..G(a,'передал','передала')..' '..N(x,'d'),id)
 a.job=nil for _,g in ipairs(a.goals) do if g.job and not g.done then g.done=true g.status='achieved' g.doneAt=W.tick end end
end

-- Показать улику правителю. Подлинное письмо — веский довод (70% даже от недруга, иначе 95%).
-- Подложное письмо с королевской печатью выглядит подлинным (так работает подлог).
ACT.show=function(W,a,s)
 local R=here(W,a,s.who) if not R or R.id~=W.rulerId then return end
 local it=W.items[s.item] if it.holder~=a.id then return end
 local x=W.agents[s.target]
 local p=(R.rel[a.id] or 0)<-.2 and .7 or .95
 if x==R then return end
 local ok=U.roll(W.simSeed,W.tick,'show',a.id,R.id)<p
 local id=M.ev(W,'show',N(a)..' '..G(a,'показал','показала')..' '..N(R,'d')..' '..it.acc..' — улику против '..N(x,'g')..'. '..(ok and (N(R)..' '..G(R,'поверил','поверила')..'.') or (N(R)..' не '..G(R,'поверил','поверила')..' и '..G(R,'прогнал','прогнала')..' '..N(a,'a')..'.')),
  {who=a.id,whom=R.id,item=it.id,loc=a.loc,tags={'интрига'},cause=s.cause,note=(not it.authentic) and 'письмо подложное' or nil})
 if not it.authentic then tag(W,id,'обман') end
 if ok then
  R.accuse=R.accuse or {} R.accuse[x.id]='улика: '..it.nom M.accEv(R,x,id)
  M.learn(W,R,'goal:'..x.id,it.content.goal,id,a)
  R.rel[a.id]=(R.rel[a.id] or 0)+.4
  M.move(W,it.id,R,nil,'передан'..U.gi(it,'','а','о')..' правителю как улика',id)
  R.hold=R.hold or {} R.hold[it.id]=true -- улику правитель не продаёт
 else
  R.rel[a.id]=(R.rel[a.id] or 0)-.2
  a.told[R.id..':'..x.id]=true
 end
end

-- Донос без улики: правитель верит, если доверяет доносчику заметно больше, чем обвиняемому.
ACT.denounce=function(W,a,s)
 local R=here(W,a,s.who) if not R or R.id~=W.rulerId then return end
 local x=W.agents[s.target]
 a.told[R.id..':'..x.id]=true
 local what=a.bel['killer:'..x.id] and 'убийство' or a.bel['assault:'..x.id] and 'нападение' or a.bel['thief:'..x.id] and 'кражу' or (a.bel['goal:'..x.id] and 'заговор') or 'тёмные дела'
 local trust=(R.rel[a.id] or 0)-(R.rel[x.id] or 0)
 -- Сообщник знает подробности: ему верят заметно больше (+0,5).
 local insider=a.accomplice==x.id
 if insider then trust=trust+.5 end
 local ok=trust>.15 or (R.accuse and R.accuse[x.id]) or (trust>-.3 and U.roll(W.simSeed,W.tick,'den',a.id)<.35)
 local id=M.ev(W,'denounce',N(a)..' '..G(a,'донёс','донесла')..' '..N(R,'d')..' на '..N(x,'a')..' за '..what..'. '..(ok and (N(R)..' '..G(R,'поверил','поверила')..'.') or (N(R)..' не '..G(R,'поверил','поверила')..'.')),{who=a.id,whom=R.id,loc=a.loc,tags={'интрига'},cause=U.list(M.levEv(W,a,x))})
 -- Ложный донос: доносчик ошибается (или лжёт) — обвиняемый на деле невиновен.
 local guilty=true
 if what=='убийство' then local b=a.bel['killer:'..x.id] guilty=b and M.reallyKilled(W,x.id,b.v) end
 if what=='заговор' then guilty=x.role=='villain' end
 if not guilty then W.events[id].note='обвинение ложное' tag(W,id,'обман') end
 -- перекупленный (e4sim sellout) уже посчитан как предательство там — второй раз не метим
 if insider and a.turned~=x.id then tag(W,id,'предательство') W.events[id].note=(W.events[id].note and W.events[id].note..'; ' or '')..'сдаёт сообщника' end
 if ok then M.accEv(R,x,id) R.accuse=R.accuse or {} R.accuse[x.id]=what..', '..G(a,'донёс','донесла')..' '..N(a) end
 for _,g in ipairs(a.goals) do if g.kind=='report' and g.target==x.id and not g.done then g.done=true g.status='achieved' g.doneAt=W.tick end end
end
function M.reallyKilled(W,killer,victim)
 for _,e in ipairs(W.events) do if e.kind=='death' and e.whom==killer and e.who==victim then return true end
  if e.kind=='poison' and e.who==killer and e.whom==victim then return true end end
 return false
end

-- Подлог: с королевской печатью написать письмо, будто x замышляет переворот, и показать правителю.
ACT.forge=function(W,a,s)
 local R=here(W,a,s.who) if not R or R.id~=W.rulerId then return end
 local seal=W.byKey.seal if seal.holder~=a.id then return end
 local x=W.agents[s.target]
 a.told[R.id..':'..x.id]=true
 local it={id=#W.items+1,key='forged'..#W.items,kind='proof',g='n',nom='Подложное письмо',acc='Подложное письмо',gen='Подложного письма',
  value=1,authentic=false,maker=N(a),author=a.id,content={about=x.id,goal='usurp'},story={'т.'..W.tick..': '..N(a)..' '..G(a,'написал','написала')..' его и '..G(a,'скрепил','скрепила')..' Королевской печатью'},holder=a.id}
 W.items[it.id]=it
 local id=M.ev(W,'forge',N(a)..' '..G(a,'подделал','подделала')..' письмо: будто '..N(x)..' готовит переворот.',{who=a.id,whom=x.id,item=it.id,loc=a.loc,tags={'обман','интрига'},cause=s.cause,note='подлог'})
 ACT.show(W,a,{who=R.id,item=it.id,target=x.id,cause={id}})
end

-- Приказ правителя схватить x (розыск). Все на клетке слышат приказ.
ACT.decree=function(W,a,s)
 local x=W.agents[s.target]
 if x.wanted or x.jailed or not x.alive then return end
 x.wanted=s.why or 'приказ'
 local id=M.ev(W,'decree',N(a)..' '..G(a,'приказал','приказала')..' схватить '..N(x,'a')..' ('..x.wanted..').',{who=a.id,whom=x.id,loc=a.loc,tags={'конфликт'},cause=a.accuseEv and a.accuseEv[x.id] and {a.accuseEv[x.id]} or nil})
 x.wantedEv=id
 witness(W,a.cell,'wanted:'..x.id,true,id)
 for _,l in ipairs(W.locs) do if l.type=='info' then M.addGossip(W,l.id,{key='wanted:'..x.id,v=true,ev=id,truth=true,text=N(x,'a')..' ищет стража'}) end end
end

ACT.drop=function(W,a,s)
 local it=W.items[s.item] if it.holder~=a.id or a.loc~=s.loc then return end
 local L=W.locs[a.loc]
 local id=M.ev(W,'drop',N(a)..' '..G(a,'оставил','оставила')..' '..it.acc..' '..L.inn..(L.hide and ' и '..G(a,'спрятал','спрятала')..' понадёжнее' or '')..'.',{who=a.id,item=it.id,loc=a.loc,tags={},cause=s.cause})
 M.place(W,it.id,a.loc,L.hide,N(a)..' '..G(a,'оставил','оставила')..' '..L.inn,id)
 for _,y in ipairs(M.present(W,a.cell)) do M.learn(W,y,'it:'..it.id,'l'..a.loc,id,y==a and nil or a,{hidden=it.hidden}) end
end

ACT.work=function(W,a,s)
 local rate=(a.role=='merchant' and 2) or (a.role=='innkeeper' and 1) or .5
 a.gacc=(a.gacc or 0)+rate
 while a.gacc>=1 do a.gold=a.gold+1 a.gacc=a.gacc-1 end
end

ACT.pay=function(W,a,s)
 local x=here(W,a,s.who) if not x or a.gold<s.n then return end
 a.gold=a.gold-s.n x.gold=x.gold+s.n
 M.ev(W,'pay',N(a)..' '..G(a,'вернул','вернула')..' долг '..N(x,'d')..' ('..s.n..' мон.).',{who=a.id,whom=x.id,loc=a.loc,tags={'сделка'}})
 for _,g in ipairs(a.goals) do if g.kind=='debt' then g.paid=true end end
 x.bel['debt:'..a.id]=nil
 x.rel[a.id]=(x.rel[a.id] or 0)+.2
end

-- Финал заговора: правитель устранён, корона в руках, советник в замке.
ACT.crown=function(W,a,s)
 local cr=W.byKey.crown
 if cr.holder~=a.id then return end
 local g0=U.main(a) if g0 and g0.sword and W.items[g0.sword].holder~=a.id then return end -- связь sword: нужен и меч
 local old=W.rulerId and W.agents[W.rulerId]
 if old and old.alive and not old.jailed then return end
 W.rulerId=a.id
 local fall
 if old then for i=#W.events,1,-1 do local e=W.events[i] if (e.kind=='death' and e.who==old.id) or (e.kind=='arrest' and e.whom==old.id) or (e.kind=='poison' and e.whom==old.id) then fall=i break end end end
 local id=M.ev(W,'crown',N(a)..' '..G(a,'возложил','возложила')..' на себя Корону Вальдгарда. Стража теперь служит '..G(a,'ему','ей')..'.',{who=a.id,item=cr.id,loc=a.loc,tags={'финал'},cause=fall and {fall} or nil})
 for _,y in ipairs(W.agents) do if y.alive then M.learn(W,y,'goal:'..a.id,'usurp',id,nil) end end
 -- Новый правитель разыскивает тех, кого считает врагами.
 a.accuse={}
 for _,y in ipairs(W.agents) do if y~=a and y.alive and (a.rel[y.id] or 0)<-.3 then a.accuse[y.id]='враг короны' M.accEv(a,y,id) end end
 table.insert(a.goals,{kind='rule',text='удержать трон'})
end

ACT.rite=function(W,a,s)
 for _,k in ipairs({'scroll','relic'}) do if W.byKey[k].holder~=a.id then return end end
 -- связь sword (e4world): Меч Рассвета в составе цели — без него врата не открыть
 do local g0=U.main(a) local sw=W.byKey.sword
  if g0 and g0.items and sw then for _,x in ipairs(g0.items) do if x==sw.id and sw.holder~=a.id then return end end end end
 -- E4.4 rival: ритуалу нужен и Эликсир (он в составе цели) — без него не начать, а ритуал его выпьет.
 local g=U.main(a) local cure=W.byKey.cure local eats=false
 if g and g.items then for _,x in ipairs(g.items) do if x==cure.id then eats=true end end end
 if eats and cure.holder~=a.id then return end
 W.doom=W.tick
 a.str=a.str+3
 local id=M.ev(W,'rite',N(a)..' '..G(a,'провёл','провела')..' ритуал Пепла '..W.locs[a.loc].inn..'. Над землёй поднимается мёртвый туман.',{who=a.id,loc=a.loc,tags={'финал'},also=U.list(W.itemEv and W.itemEv[W.byKey.scroll.id],W.itemEv and W.itemEv[W.byKey.relic.id])})
 for _,y in ipairs(W.agents) do if y.alive then M.learn(W,y,'goal:'..a.id,'rite',id,nil) end end
 if eats then M.destroy(W,cure.id,'выпит ритуалом',id) end
end

--------------------------------------------------------------------------------
-- Чудовище и магия (блок 5, PV: «фэнтези, а драконов и магии не видно»).
-- ACT.slay: схватка с чудовищем в его логове (W.monster, e4world блок д2). Правило предмета: ранить
-- чудовище можно только Мечом Рассвета — без меча шаг не делается. До 3 обменов ударами: в каждом
-- бросок < 0,45 + 0,25·отвага — рана чудовищу (у него 2 здоровья), иначе рана герою (M.hurt).
-- При отваге 0,5 шанс удара ~0,57: чудовище падает примерно в половине схваток, герой ранен почти всегда.
-- Вызов: e4mind goalStep 'slay'. Выход: событие 'slay' (победа) или 'slayfail' (отступил/погиб).
--------------------------------------------------------------------------------
ACT.slay=function(W,a,s)
 local m=W.monster local sw=W.byKey.sword
 if not m or not m.alive or a.loc~=m.lair or not sw or sw.holder~=a.id then return end
 local L=W.locs[a.loc]
 local id=M.ev(W,'slayfail',N(a)..' '..G(a,'вступил','вступила')..' в схватку '..m.ins..' '..m.name..' '..L.inn..'.',{who=a.id,item=sw.id,loc=a.loc,tags={'конфликт'},cause=s.cause})
 for k=1,3 do
  if not a.alive then break end
  if U.roll(W.simSeed,W.tick,'slay'..k,a.id)<.45+.25*a.t.courage then
   m.hp=m.hp-1
   if m.hp<=0 then
    m.alive=false m.slainBy=a.id
    local e=W.events[id]
    e.kind='slay' e.tags={'финал','конфликт'}
    e.text=N(a)..' '..G(a,'сразил','сразила')..' '..m.gen..' '..m.name..' Мечом Рассвета '..L.inn..'.'
    for _,y in ipairs(W.agents) do if y.alive then M.learn(W,y,'monster:dead',a.id,id,nil) end end
    -- связь woke: чудовища нет — стража возвращается в замок (переворот снова труден)
    if W.guardsAway then local pw=W.locs[W.guardsAway] pw.guards=true W.guardsAway=nil
     M.ev(W,'clock','Чудовища больше нет, и стража вернулась '..pw.to..'.',{cause={id},tags={}}) end
    return
   end
  else
   local died=M.hurt(W,a,id,nil)
   if died then W.events[id].text=W.events[id].text..' '..m.Title..' оказался сильнее.' return end
  end
 end
 W.events[id].text=W.events[id].text..' Оба изранены, '..N(a)..' '..G(a,'отступил','отступила')..'.'
end

-- ACT.scry: гадание мага в зеркале воды — где вещь на самом деле (ложь и слухи тут бессильны).
-- Цена магии: маг теряет 1 здоровья (колдовство отнимает силы; отдых лечит, ACT.rest). Если s.who —
-- маг гадает для a за 3 монеты (e4mind solveHave), иначе маг гадает себе. Вещь уничтожена — «пусто».
ACT.scry=function(W,a,s)
 local mg=s.who and here(W,a,s.who) or a
 if not mg or mg.role~='mage' or mg.hp<=1 then return end
 local it=W.items[s.item]
 a.asked['scry:'..it.id]=true
 if mg~=a then
  if a.gold<3 then return end
  a.gold=a.gold-3 mg.gold=mg.gold+3
 end
 mg.hp=mg.hp-1
 local v=(not it.gone) and (it.holder and ('a'..it.holder) or ('l'..(it.loc or 0))) or nil
 local id=M.ev(W,'scry',N(mg)..' '..G(mg,'заглянул','заглянула')..' в зеркало воды'..(mg~=a and (' для '..N(a,'g')..' (за 3 мон.)') or '')..': '..it.nom..' — '..(v and ('«'..M.placeText(W,v)..'»') or 'нигде, '..U.gi(it,'его','её','его')..' больше нет')..'. Колдовство отняло у '..G(mg,'него','неё')..' силы.',
  {who=mg.id,whom=mg~=a and a.id or nil,item=it.id,loc=a.loc,tags={'магия','расследование'},cause=s.cause})
 if v then M.learn(W,a,'it:'..it.id,v,id,mg,{hidden=Mind.locIn(v) and W.locs[Mind.locIn(v)].hide}) end
 if mg~=a then M.learn(W,mg,'seeks:'..a.id..':'..it.id,true,id,a) end
end

ACT.rest=function(W,a,s)
 a.restc=(a.restc or 0)+1
 if a.restc>=4 and a.hp<MAXHP then a.hp=a.hp+1 a.restc=0
  M.ev(W,'heal',N(a)..' '..G(a,'оправился','оправилась')..' от ран.',{who=a.id,loc=a.loc,tags={}}) end
end
ACT.wait=function() end

-- Расспросы о человеке t: что x знает о нём (замысел, преступления, где улики).
-- Друг t (rel > 0,5) или сам t молчит/отпирается; бесчестный друг может оклеветать другого.
-- Держатель непрочитанного письма с шансом 50% вспоминает «странное письмо с чёрным воском».
ACT.inquire=function(W,a,s)
 local x=here(W,a,s.who) if not x then return end
 local t=W.agents[s.target]
 a.asked[x.id..':x'..t.id]=true
 local told={}
 local id=M.ev(W,'inquire',N(a)..' '..G(a,'расспросил','расспросила')..' '..N(x,'a')..' о '..U.decl(t.name,t.sex,'d')..'.',{who=a.id,whom=x.id,loc=a.loc,tags={'расследование'},cause=s.cause})
 local cover=(x==t) or (x.rel[t.id] or 0)>.5
 if cover then
  told[#told+1]=N(x)..((x==t) and ' отпирается' or ' выгораживает '..N(t,'a'))
 else
  for _,k in ipairs({'goal:','killer:','thief:'}) do
   local b=x.bel[k..t.id]
   if b then M.learn(W,a,k..t.id,b.v,id,x) told[#told+1]=M.factText(W,k..t.id,b.v) end
  end
  for _,it in ipairs(W.items) do
   if it.kind=='proof' and it.content and it.content.about==t.id and not it.gone then
    local b=x.bel['it:'..it.id]
    if b and (x.bel['proof:'..t.id] or it.holder~=x.id) then
     M.learn(W,a,'it:'..it.id,b.v,id,x,{hidden=b.hidden}) told[#told+1]=it.nom..' — '..M.placeText(W,b.v)
    elseif it.holder==x.id and U.roll(W.simSeed,W.tick,'unread',x.id)<.5 then
     M.learn(W,a,'it:'..it.id,'a'..x.id,id,x) told[#told+1]='у '..G(x,'него','неё')..' завалялось какое-то письмо с чёрным воском'
    end
   end
  end
 end
 W.events[id].text=W.events[id].text..' '..(#told>0 and table.concat(told,'; ') or (N(x)..' ничего не знает'))..'.'
 if #told==0 then W.events[id].routine=true end
 -- Расспросы не тайна: x теперь знает, что a копает под t (и может передать дальше).
 for _,it in ipairs(W.items) do
  if it.kind=='proof' and it.content and it.content.about==t.id then M.learn(W,x,'seeks:'..a.id..':'..it.id,true,id,a) end
 end
 if x==t then
  for _,it in ipairs(W.items) do if it.kind=='proof' and it.content and it.content.about==t.id then M.react(W,t,'seeks:'..a.id..':'..it.id,true,id,a) end end
 end
end

-- Сжечь вещь (злодей уничтожает улику против себя).
ACT.burn=function(W,a,s)
 local it=W.items[s.item] if it.holder~=a.id then return end
 M.destroy(W,it.id,'сожжен'..U.gi(it,'','а','о')..' '..N(a,'i'))
 M.ev(W,'burn',N(a)..' '..G(a,'сжёг','сожгла')..' '..it.acc..'.',{who=a.id,item=it.id,loc=a.loc,tags={'интрига'},note='улики больше нет'})
end

-- Описание факта словами (болтовня, расспросы, журнал).
function M.factText(W,key,v)
 local kind,rest=key:match('^(%a+):(.*)$')
 if kind=='it' then return W.items[tonumber(rest)].nom..' — '..M.placeText(W,v) end
 if kind=='goal' then local x=W.agents[tonumber(rest)]
  return x.name..' '..(v=='usurp' and 'метит на трон' or v=='rite' and 'затевает ритуал Пепла' or 'что-то затевает') end
 if kind=='killer' then local x=W.agents[tonumber(rest)] local y=W.agents[v]
  -- замысел «месть» (e4world): факт «злодей убил героя» означает давнюю гибель отца героя
  if y and y.role=='hero' and y.alive and W.heroStake=='father' then return x.name..' '..G(x,'погубил','погубила')..' отца '..N(y,'g') end
  return x.name..' '..G(x,'убил','убила')..' '..(y and N(y,'a') or 'кого-то') end
 if kind=='thief' then local x=W.agents[tonumber(rest)] return x.name..' — вор' end
 if kind=='assault' then local x=W.agents[tonumber(rest)] local y=W.agents[v] return x.name..' '..G(x,'напал','напала')..' на '..(y and N(y,'a') or 'кого-то') end
 if kind=='dead' then local x=W.agents[tonumber(rest)] return x.name..' мёртв'..G(x,'','а') end
 if kind=='wanted' then local x=W.agents[tonumber(rest)] return N(x,'a')..' ищет стража' end
 if kind=='pos' then local x=W.agents[tonumber(rest)] return x.name..' '..(W.locs[v] and W.locs[v].inn or 'неизвестно где') end
 if kind=='seeks' then local xid,it=rest:match('^(%d+):(%d+)$') local x=W.agents[tonumber(xid)] return x.name..' ищет '..W.items[tonumber(it)].acc end
 if kind=='liar' then local x=W.agents[tonumber(rest)] return x.name..' — лжец' end
 if kind=='secret' then local x=W.agents[tonumber(rest)] return x.name..' '..v end
 return key
end

-- Донос как цель: дойти до правителя и рассказать (вызывается шагом denounce).
-- (сам шаг строит e4mind goalStep 'report' → см. там)

--------------------------------------------------------------------------------
-- Стража видит преступление на охраняемой локации → сразу розыск.
--------------------------------------------------------------------------------
function M.guardsSee(W,a,ev,what)
 local L=a.loc and W.locs[a.loc]
 local R=W.rulerId and W.agents[W.rulerId]
 if L and L.guards and R and R.alive and R~=a and not a.wanted then
  a.wanted=what..', стража видела'
  a.wantedEv=ev
  M.learn(W,a,'wanted:'..a.id,true,ev,nil)
  M.ev(W,'decree','Стража '..L.inn..' подняла тревогу: '..N(a,'a')..' ищут за '..what..'.',{whom=a.id,loc=a.loc,tags={'конфликт'},cause={ev}})
 end
end

--------------------------------------------------------------------------------
-- Исполнить шаг. Вход: мир, агент, шаг. Если шаг «go» несёт next и агент уже на месте —
-- исполняем next. Вызывает sim/e4sim.lua.
--------------------------------------------------------------------------------
function M.run(W,a,s)
 local gi=s.goal
 local stepCause=s.cause
 if s.act=='go' and a.loc==s.loc and s.next then s=s.next end
 local f=ACT[s.act]
 -- Исполнитель и его мотив для автоматических причин в M.ev (см. шапку M.ev).
 local g=gi and a.goals[gi]
 W.actor=a W.motive=g and g.ev W.stepCause=s.cause or stepCause
 W.goalNow=g -- цель, ради которой сделан шаг: компрессор (e4prose) пишет из неё мотив «Чтобы …,»
 if type(W.stepCause)~='table' then W.stepCause=nil end
 if f then f(W,a,s) end
 W.actor=nil W.motive=nil W.stepCause=nil W.goalNow=nil
 a.doing=s.why or s.act
 a.lastAct=s.act
end

return M
