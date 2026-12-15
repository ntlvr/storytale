-- E4 · Тики симуляции: мир живёт сам, дискретно, такт за тактом.
--
-- Зачем: прогнать мир (sim/e4world.lua) заданное число тактов и записать всё, что случилось:
-- журнал событий W.events и покадровые снимки W.frames (для просмотрщика карты с ползунком).
-- Распорядков дня нет: такт = одна возможность действовать (или шаг пути).
--
-- Такт t по порядку:
--   1. вмешательства автора на этот такт (M.intervene) — задел под будущий слой «автор»;
--   2. агенты в порядке ключевого броска (честная очередь без перекоса к id):
--      восприятие (что видно на клетке, где вещи пропали) → решение sim/e4mind.lua M.decide
--      → исполнение sim/e4act.lua M.run;
--   3. болтовня: кто стоит на одной клетке, делится фактами (слухи бегут по миру, ложь тоже);
--      в местах сведений разговоры подслушивает таверна (пул W.gossip);
--   4. наёмники с добычей прикидывают, не продать ли её дороже другому (предательство);
--   5. стража хватает разыскиваемых на охраняемых локациях; сроки темницы;
--   6. снимок кадра.
--
-- Детерминизм: результат = f(мир от зерна мира, зерно прогона simSeed, список вмешательств).
-- Все броски — U.roll(simSeed, такт, ключ...). Проверка — tools/e4/run.lua --check.
--
-- Связи: sim/e4.lua зовёт M.run; использует e4mind (decide, needs, posOf), e4act (run, learn,
-- ev, factText, addGossip, suspect, pushGoal). Формат кадра — в M.snapshot ниже.

local U=require 'sim.e4util'
local Mind=require 'sim.e4mind'
local Act=require 'sim.e4act'
local M={}
local N=Act.N

M.TICKS=100        -- длительность по умолчанию (MVP «Редколлегии»: 50–100)
local CHAT=.6      -- шанс разговора двоих на клетке = средняя болтливость × 0,6 (≈0,3 у обычных)
local ARREST=.5    -- шанс, что стража на охраняемой локации схватит разыскиваемого за такт
local BRIBE=6      -- столько монет стоит откупиться от стражи
local JAIL=25      -- срок за кражу/разбой; за заговор и убийство — бессрочно

-- Какие знания можно пересказывать в болтовне (долги, «улика у меня» и т.п. — тайна).
local SHARE={it=true,pos=false,goal=true,killer=true,thief=true,assault=true,dead=true,wanted=true,seeks=true,liar=true}

--------------------------------------------------------------------------------
-- Восприятие агента a на его клетке. Вход: мир, агент. Ничего не возвращает,
-- меняет a.bel/a.seen и пишет события «обнаружил пропажу»/«ложный след».
--------------------------------------------------------------------------------
local function perceive(W,a)
 local here=Act.present(W,a.cell,a)
 for _,x in ipairs(here) do
  a.seen[x.id]=W.tick
  if a.loc then a.bel['pos:'..x.id]={v=a.loc,t=W.tick,ev=0} end
 end
 if a.loc then
  -- Кого a ждал тут застать, а его нет: значит, ушёл (ищем дома, а если это и есть дом — след потерян).
  for _,x in ipairs(W.agents) do
   local b=a.bel['pos:'..x.id]
   if x~=a and b and b.v==a.loc and x.cell~=a.cell then
    a.bel['pos:'..x.id]={v=(a.loc~=x.home) and x.home or -1,t=W.tick,ev=0}
   end
  end
  local owner=(a.role=='keeper' or a.id==W.rulerId)
  for _,it in ipairs(W.items) do
   local b=a.bel['it:'..it.id]
   -- Видимые вещи (не спрятаны; сокровищницу видят только казначей и правитель).
   if not it.holder and not it.gone and it.loc==a.loc and not it.hidden and (not it.vault or owner) then
    if not b or b.v~='l'..a.loc then Act.learn(W,a,'it:'..it.id,'l'..a.loc,0,nil) end
   elseif b and b.v=='l'..a.loc and not b.hidden then
    -- a думал, что вещь лежит здесь открыто, а её нет.
    if it.vault==nil and not (it.loc==a.loc and it.hidden) then
     if owner and W.locs[a.loc].vault and b.src==nil then
      -- Хранитель сокровищницы обнаружил пропажу.
      local id=Act.ev(W,'notice',N(a)..' '..U.g(a,'обнаружил','обнаружила')..', что из сокровищницы исчез'..U.gi(it,'','ла','ло')..' '..it.nom..'.',{who=a.id,item=it.id,loc=a.loc,tags={'расследование'},cause=W.vaultTheft and W.vaultTheft[it.id] and {W.vaultTheft[it.id].ev} or nil})
      a.bel['it:'..it.id]=nil
      local s=Act.suspect(W,a,-1,id,'кража '..it.gen,'thief',it.id)
      local real=W.vaultTheft and W.vaultTheft[it.id]
      if s and real and real.by~=s.id then W.events[id].note='на деле взял'..U.g(W.agents[real.by],'','а')..' '..W.agents[real.by].name end
     else
      Act.falseTrail(W,a,it.id,b)
     end
    end
   end
  end
 end
 -- Пропажи из рук: вор срезал/украл — жертва замечает на своём следующем такте.
 if a.lost then
  for it,info in pairs(a.lost) do
   local item=W.items[it]
   if item.holder~=a.id and W.tick>info.t then
    a.lost[it]=nil
    local id=Act.ev(W,'notice',N(a)..' '..U.g(a,'обнаружил','обнаружила')..' пропажу: '..item.nom..'.',{who=a.id,item=it,tags={'расследование'},cause={info.ev}})
    a.bel['it:'..it]=nil
    local s=Act.suspect(W,a,-1,id,'кража '..item.gen,'thief',it)
    if s then
     local thief=W.events[info.ev].who
     if s.id~=thief then W.events[id].note='на деле украл'..U.g(W.agents[thief],'','а')..' '..W.agents[thief].name Act.tag(W,id,'обман') end
     if Mind.needs(W,a,it) or item.value>=10 then
      Act.pushGoal(a,{kind='own',item=it,text='вернуть '..item.acc,react=id},1)
      Act.learn(W,a,'it:'..it,'a'..s.id,id,nil)
     end
    end
   end
  end
 end
 if a.lostGold and W.tick>a.lostGold.t then
  local info=a.lostGold a.lostGold=nil
  local id=Act.ev(W,'notice',N(a)..' '..U.g(a,'обнаружил','обнаружила')..', что кошель срезан.',{who=a.id,tags={'расследование'},cause={info.ev}})
  local s=Act.suspect(W,a,-1,id,'срезанный кошель','thief',0)
  if s then
   local thief=W.events[info.ev].who
   if s.id~=thief then W.events[id].note='на деле — '..W.agents[thief].name Act.tag(W,id,'обман') end
  end
 end
end

--------------------------------------------------------------------------------
-- Болтовня. Кто на одной клетке и не враги (rel ≥ −0,4 с обеих сторон) — с шансом
-- CHAT·(болтливость_1+болтливость_2)/2 делятся по одному самому свежему факту.
-- Свою тайну и нужную себе вещь не выдают; бесчестный о нужной вещи врёт.
--------------------------------------------------------------------------------
local function pickFact(W,s,l)
 local best,bk,bt
 for _,k in ipairs(U.keys(s.bel)) do
  local b=s.bel[k]
  local kind,rest=k:match('^(%a+):(.*)$')
  if SHARE[kind] and not b.lie then
   local id=tonumber(rest:match('^(%d+)'))
   local lb=l.bel[k]
   local fresh=not lb or (lb.v~=b.v and lb.t<b.t)
   local ok=fresh
   if s.said[l.id..'|'..k]==(b.lie and 'lie' or tostring(b.v)) then ok=false end -- уже говорил ему это
   if kind=='goal' or kind=='killer' or kind=='thief' or kind=='assault' or kind=='wanted' then
    if id==s.id or (s.rel[id] or 0)>.5 then ok=false end -- себя и друзей не сдают
    if id==l.id then ok=false end
   end
   if kind=='seeks' and tonumber(rest:match('^(%d+)'))==l.id then ok=false end
   if kind=='it' and Mind.needs(W,s,id) then ok=(s.said[l.id..'|'..k]~='lie') and 'lie' or false end
   if ok and (not bt or b.t>bt) then best,bk,bt=b,k,b.t if ok=='lie' then best={lie=true} end end
  end
 end
 return bk,best
end

local function chat(W,s,l)
 local k,b=pickFact(W,s,l)
 if not k then return end
 local v,lie=b and b.v,false
 if b and b.lie then
  -- Нужная себе вещь: честный промолчит, бесчестный соврёт про место.
  if s.t.honesty>=.4 then return end
  local it=tonumber(k:match('%d+$'))
  local true_=s.bel[k].v
  for _,L in ipairs(W.locs) do if L.hide and 'l'..L.id~=true_ then v='l'..L.id lie=true break end end
  if not lie then return end
 end
 s.said[l.id..'|'..k]=(b and b.lie) and 'lie' or tostring(v)
 local id=Act.ev(W,'chat',N(s)..' '..U.g(s,'рассказал','рассказала')..' '..N(l,'d')..': '..Act.factText(W,k,v)..'.',{who=s.id,whom=l.id,loc=s.loc,tags=lie and {'обман'} or {},cause=(b and b.ev and b.ev>0) and {b.ev} or nil,note=lie and 'ложь: сбивает со следа' or nil})
 Act.learn(W,l,k,v,id,s,{lie=lie,hidden=b and b.hidden})
 -- В месте сведений разговор слышит вся таверна.
 if s.loc and W.gossip[s.loc] then
  Act.addGossip(W,s.loc,{key=k,v=v,ev=id,truth=not lie,by=s.id,text=Act.factText(W,k,v)})
 end
 return true
end

local function social(W)
 local cells={}
 for _,a in ipairs(W.agents) do
  if a.alive and not a.jailed then cells[a.cell]=cells[a.cell] or {} table.insert(cells[a.cell],a) end
 end
 for _,c in ipairs(U.keys(cells)) do
  local g=cells[c]
  for i=1,#g do for j=i+1,#g do
   local a,b=g[i],g[j]
   if (a.rel[b.id] or 0)>=-.4 and (b.rel[a.id] or 0)>=-.4 then
    local p=CHAT*(a.t.talk+b.t.talk)/2
    if U.roll(W.simSeed,W.tick,'chat',a.id,b.id)<p then
     chat(W,a,b) chat(W,b,a)
     -- Общий враг сближает: оба честные и оба знают о замысле одного и того же злодея.
     for _,x in ipairs(W.agents) do
      if x~=a and x~=b and a.bel['goal:'..x.id] and b.bel['goal:'..x.id] and a.t.honesty>.5 and b.t.honesty>.5 then
       a.rel[b.id]=math.min(1,(a.rel[b.id] or 0)+.15) b.rel[a.id]=math.min(1,(b.rel[a.id] or 0)+.15)
      end
     end
    end
   end
  end end
 end
end

--------------------------------------------------------------------------------
-- Наёмник с добычей: есть ли покупатель дороже нанимателя? Если наёмник неверен
-- (верность < 0,5) и знает того, кто ищет эту вещь и богаче оставшейся платы в 1,5 раза, —
-- с шансом 60% перепродаёт. Это предательство вырастает из жадности, а не из сценария.
--------------------------------------------------------------------------------
local function mercenaries(W)
 for _,t in ipairs(W.agents) do
  local j=t.job
  if j and j.kind=='fetch' and t.alive and not t.jailed and W.items[j.item].holder==t.id and not j.switched and t.t.loyalty<.5 then
   for _,b in ipairs(W.agents) do
    if b.id~=j.by and b~=t and b.alive and not b.jailed and t.bel['seeks:'..b.id..':'..j.item] and b.gold>=j.rest*1.5+2 then
     if U.roll(W.simSeed,W.tick,'merc',t.id,b.id)<.6 then
      j.switched=true
      local old=W.agents[j.by]
      j.rest=math.ceil(j.rest*1.5+2)
      for _,g in ipairs(t.goals) do if g.job and not g.done then g.to=b.id g.text='продать '..W.items[j.item].acc..' '..N(b,'d')..' дороже' end end
      Act.ev(W,'switch',N(t)..' '..U.g(t,'решил','решила')..' не отдавать '..W.items[j.item].acc..' '..N(old,'d')..': '..N(b)..' заплатит больше.',{who=t.id,whom=b.id,item=j.item,tags={'предательство','интрига'},cause={j.ev},note='наниматель ещё не знает'})
      break
     end
    end
   end
  end
 end
end

--------------------------------------------------------------------------------
-- Стража. Разыскиваемый на охраняемой локации (власть, рынок) при живом правителе —
-- схвачен с шансом ARREST; бесчестный при деньгах откупается (BRIBE монет).
-- В темнице вещи отбирают в сокровищницу. Срок: кража/разбой — JAIL, прочее — бессрочно.
--------------------------------------------------------------------------------
local function guards(W)
 local R=W.rulerId and W.agents[W.rulerId]
 if not R or not R.alive or R.jailed then return end
 local power=nil for _,l in ipairs(W.locs) do if l.vault then power=l end end
 for _,a in ipairs(W.agents) do
  if a.alive and not a.jailed and a.wanted and a~=R and a.loc and W.locs[a.loc].guards then
   if U.roll(W.simSeed,W.tick,'arrest',a.id)<ARREST then
    if a.gold>=BRIBE and a.t.honesty<.6 then
     a.gold=a.gold-BRIBE
     Act.ev(W,'bribe',N(a)..' '..U.g(a,'сунул','сунула')..' стражникам '..BRIBE..' мон. и '..U.g(a,'ушёл','ушла')..' '..W.locs[a.loc].inn..' безнаказанно.',{who=a.id,loc=a.loc,tags={'интрига'}})
    else
     local minor=a.wanted:match('кража') or a.wanted:match('разбой')
     a.jailed=minor and (W.tick+JAIL) or 9999
     local id=Act.ev(W,'arrest','Стража схватила '..N(a,'a')..' '..W.locs[a.loc].inn..' ('..a.wanted..').',{whom=a.id,loc=a.loc,tags={'конфликт'},cause=a.wantedEv and {a.wantedEv} or nil})
     local guilty=not (W.events[a.wantedEv or 0] and W.events[a.wantedEv].note=='обвинение ложное')
     if a.wanted:match('подложн') or (W.events[a.wantedEv or 0] and (W.events[a.wantedEv].note or ''):match('ложн')) then guilty=false end
     if not guilty then W.events[id].note='невиновен' end
     for _,it in ipairs(W.items) do
      if it.holder==a.id and not it.gone then Act.move(W,it.id,nil,power.id,'отобран'..U.gi(it,'','а','о')..' стражей у '..N(a,'g'),id) it.vault=true end
     end
     a.cell=power.cell a.loc=power.id
     if R.accuse then R.accuse[a.id]=nil end
     for _,y in ipairs(W.agents) do if y.alive and (y.cell==power.cell or y==R) then Act.learn(W,y,'pos:'..a.id,-1,id,nil) end end
     for _,l in ipairs(W.locs) do if l.type=='info' then Act.addGossip(W,l.id,{key='wanted:'..a.id,v=true,ev=id,truth=true,text=N(a,'a')..' бросили в темницу'}) end end
    end
   end
  end
  if a.jailed and W.tick>=a.jailed then
   a.jailed=nil a.wanted=nil
   Act.ev(W,'release',N(a)..' '..U.g(a,'вышел','вышла')..' из темницы.',{who=a.id,loc=a.loc,tags={}})
  end
 end
end

-- Приказ правителя по обвинению (подложное письмо помечаем: схваченный будет невиновен).
-- (Сам приказ — действие decree в e4act; здесь только пометка правды для журнала.)

--------------------------------------------------------------------------------
-- После ритуала Пепла мёртвые бродят по земле: каждый вне стен (не в убежище и не в месте
-- власти) раз в такт с шансом 4% попадает под удар (рана). Это внешнее давление мира.
--------------------------------------------------------------------------------
function M.doom(W)
 if not W.doom then return end
 for _,a in ipairs(W.agents) do
  if a.alive and not a.jailed and a.role~='villain' then
   local L=a.loc and W.locs[a.loc]
   if not (L and (L.type=='refuge' or L.type=='power')) and U.roll(W.simSeed,W.tick,'doom',a.id)<.04 then
    local id=Act.ev(W,'wound','Мертвецы напали на '..N(a,'a')..(L and (' '..L.inn) or ' в дороге')..'.',{whom=a.id,loc=a.loc,tags={'конфликт'}})
    Act.hurt(W,a,id)
   end
  end
 end
end

--------------------------------------------------------------------------------
-- Снимок кадра для просмотрщика. Компактно: позиции, здоровье, монеты, состояние,
-- что делает; у вещей — у кого/где; у каждого агента — во что он верит про каждую вещь
-- (строкой: '' — не знает, 'a3' — у агента 3, 'l5' — в локации 5), чтобы подсвечивать ложь.
--------------------------------------------------------------------------------
function M.snapshot(W)
 local f={t=W.tick,a={},i={},b={},ev=#W.events,ruler=W.rulerId}
 for _,a in ipairs(W.agents) do
  local st=not a.alive and 'dead' or a.jailed and 'jail' or a.wanted and 'wanted' or (a.hp<3 and 'hurt') or ''
  f.a[a.id]={a.cell,a.hp,a.gold,st,a.doing or '',a.trip or 0}
  local bb={}
  for _,it in ipairs(W.items) do local b=a.bel['it:'..it.id] bb[it.id]=b and b.v or '' end
  f.b[a.id]=bb
 end
 for _,it in ipairs(W.items) do
  f.i[it.id]={it.holder or 0,it.loc or 0,(it.hidden and 1 or 0)+(it.vault and 2 or 0)+(it.gone and 4 or 0)}
 end
 return f
end

--------------------------------------------------------------------------------
-- Вмешательства автора (задел: «Редколлегия» — автор управляет не только героем).
-- Формат: {t=такт, kind=..., ...}:
--   order  {agent=id, step={act=..., ...}} — персонаж на этом такте делает указанный шаг;
--   reveal {agent=id, key='goal:2', v='usurp'} — персонаж узнаёт факт (весть, озарение);
--   destroy {item=id, why='пожар'} — вещь гибнет (внешнее событие).
--------------------------------------------------------------------------------
function M.intervene(W,list)
 for _,x in ipairs(list or {}) do
  if x.t==W.tick then
   if x.kind=='order' then W.agents[x.agent].force=x.step
   elseif x.kind=='reveal' then
    local id=Act.ev(W,'author','[автор] '..N(W.agents[x.agent])..' узнаёт: '..Act.factText(W,x.key,x.v)..'.',{who=x.agent,tags={'автор'}})
    Act.learn(W,W.agents[x.agent],x.key,x.v,id,nil)
   elseif x.kind=='destroy' then
    local it=W.items[x.item] it.holder=nil it.gone=true
    Act.ev(W,'author','[автор] '..it.nom..' '..U.gi(it,'погиб','погибла','погибло')..': '..(x.why or 'случай')..'.',{item=x.item,tags={'автор'}})
   end
  end
 end
end

--------------------------------------------------------------------------------
-- Главный цикл. Вход: мир W (из e4world.build), зерно прогона, вмешательства, число тактов.
-- Выход: тот же W, дополненный W.events, W.frames, W.stats.
--------------------------------------------------------------------------------
function M.run(W,simSeed,interventions,ticks)
 ticks=ticks or M.TICKS
 W.simSeed=simSeed or 1
 W.rulerId=W.byRole.ruler.id
 W.frames={}
 for _,a in ipairs(W.agents) do a.heard={} a.searched={} a.told={} a.said={} a.asked=a.asked or {} end
 -- Законный хозяин вещи (для «предательства доверия»): у кого она в начале; регалии и
 -- содержимое сокровищницы — правителя. Ключ казначея тоже правителя (казначей лишь хранит).
 for _,it in ipairs(W.items) do
  it.owner=it.holder
  if it.vault or it.kind=='key' or it.kind=='seal' or it.kind=='regalia' then it.owner=W.rulerId end
 end
 -- опального рыцаря стража хватает при появлении (изгнан под страхом темницы)
 if W.byRole.exile then local x=W.byRole.exile x.wanted='изгнание' x.bel['wanted:'..x.id]={v=true,t=0,ev=0} end
 W.goalDone=function(W,a,g)
  Act.ev(W,'goal',N(a)..': цель достигнута — '..(g.text or g.kind)..'.',{who=a.id,tags=(g==a.goals[#a.goals] or not g.react) and {'финал'} or {}})
 end
 W.tick=0
 Act.ev(W,'start','Мир «'..W.pack.title..'», зерно '..W.seed..'. Начало.',{tags={}})
 W.frames[1]=M.snapshot(W)
 for t=1,ticks do
  W.tick=t
  M.intervene(W,interventions)
  local order={}
  for _,a in ipairs(W.agents) do order[#order+1]=a end
  table.sort(order,function(x,y) return U.roll(W.simSeed,t,'ord',x.id)<U.roll(W.simSeed,t,'ord',y.id) end)
  for _,a in ipairs(order) do
   if a.alive and not a.jailed then
    perceive(W,a)
    local s=a.force or Mind.decide(W,a)
    a.force=nil
    if a.alive and not a.jailed then Act.run(W,a,s) end
   end
  end
  M.doom(W)
  social(W)
  mercenaries(W)
  -- правитель отдаёт приказы сразу, где бы ни был (гонцы)
  guards(W)
  W.frames[#W.frames+1]=M.snapshot(W)
 end
 M.stats(W)
 return W
end

--------------------------------------------------------------------------------
-- Сводка для приёмки PV: сколько событий с каждой меткой и кто чего добился.
--------------------------------------------------------------------------------
function M.stats(W)
 local s={tags={},kinds={},goals={}}
 for _,e in ipairs(W.events) do
  for _,t in ipairs(e.tags) do s.tags[t]=(s.tags[t] or 0)+1 end
  s.kinds[e.kind]=(s.kinds[e.kind] or 0)+1
 end
 for _,a in ipairs(W.agents) do
  local g=a.goals[1]
  for _,x in ipairs(a.goals) do if x.main then g=x break end end
  local done=g and (g.done or (Mind.goalStep(W,a,g)==true)) or false
  if g and g.keep then local it=W.items[g.item] done=(it.loc==g.loc and not it.holder and not it.gone) end
  s.goals[a.id]={done=done,text=g and g.text or '',alive=a.alive,jailed=a.jailed and true or false}
 end
 W.stats=s
 return s
end

-- Отпечаток прогона: хэш журнала (детерминизм: тот же вход → тот же отпечаток).
function M.fingerprint(W)
 local parts={}
 for _,e in ipairs(W.events) do parts[#parts+1]=e.t..':'..e.kind..':'..e.text end
 return U.hash(table.concat(parts,'\n'))
end

return M
