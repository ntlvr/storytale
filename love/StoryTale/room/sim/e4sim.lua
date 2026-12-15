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
local PATROL=.12   -- шанс дозора схватить разыскиваемого за такт в поселении без стражи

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
  for _,it in ipairs(U.keys(a.lost)) do local info=a.lost[it]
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
      Act.pushGoal(a,{kind='own',motive='recover',item=it,text='вернуть '..item.acc,react=id},1)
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
-- Важен ли факт k слушателю l: нужна ли ему вещь (it), ищет ли он этого человека (pos — есть цель
-- против него), касается ли его чужой интерес (seeks — ищут то, что у него или что нужно ему).
-- Неважное про людей не пересказывают вовсе (pickFact), неважное про вещи — рутина (chat).
local function matters(W,l,k)
 local kind,rest=k:match('^(%a+):(.*)$')
 local id=tonumber(rest:match('^(%d+)'))
 if kind=='it' then
  -- Наводка: бесчестному (честность < 0,35) важна любая ценная вещь (≥ 10 мон.) — её можно украсть.
  return Mind.goalNeeds(l,id) or (l.t.honesty<.35 and W.items[id].value>=10 and W.items[id].holder~=l.id)
 end
 if kind=='pos' then for _,g in ipairs(l.goals) do if not g.done and g.target==id then return true end end return false end
 if kind=='seeks' then local it=tonumber(rest:match(':(%d+)$')) return it and (W.items[it].holder==l.id or Mind.goalNeeds(l,it)) end
 return true
end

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
   if kind=='goal' or kind=='killer' or kind=='thief' or kind=='assault' or kind=='wanted' or kind=='liar' then
    if id==s.id or (s.rel[id] or 0)>.5 then ok=false end -- себя и друзей не сдают
    if id==l.id then ok=false end
   end
   if kind=='seeks' and tonumber(rest:match('^(%d+)'))==l.id then ok=false end
   if kind=='pos' and not matters(W,l,k) then ok=false end
   -- Неважное про вещи пересказывают изредка (30%): сплетни разносят знание дальше по цепочке,
   -- но не забивают журнал. Бросок по такту и паре — детерминирован.
   if kind=='it' and ok and ok~='lie' and not matters(W,l,k) and U.roll(W.simSeed,W.tick,'idle',s.id,l.id,id)>.3 then ok=false end
   if kind=='it' and Mind.needs(W,s,id) then ok=(s.said[l.id..'|'..k]~='lie') and 'lie' or false end
   if ok and (not bt or b.t>bt) then best,bk,bt=b,k,b.t if ok=='lie' then best={lie=true} end end
  end
 end
 return bk,best
end

-- Причина разговора (E4.6: разговоры были главным источником причинных дыр в книгах).
-- Правда: откуда рассказчик это знает (событие-источник). Ложь: настоящее знание рассказчика и его
-- цель, ради которой он прячет вещь (врёт, потому что она нужна ему самому). Знание с предыстории
-- (ev=0) — из завязки о рассказчике (W.contraOf). Вход: мир, рассказчик, ключ факта, убеждение, ложь?
local function chatCause(W,s,k,b,lie)
 local real=s.bel[k]
 local ev=(b and b.ev and b.ev>0 and b.ev) or (real and real.ev and real.ev>0 and real.ev) or nil
 local need
 if lie then
  local it=tonumber(k:match('(%d+)$'))
  for _,g in ipairs(s.goals) do if not g.done and it and (g.item==it or (g.items and (function() for _,x in ipairs(g.items) do if x==it then return true end end end)())) then need=g.ev end end
 end
 local c=U.list(ev,need)
 if #c==0 and W.contraOf and W.contraOf[s.id] then c={W.contraOf[s.id]} end
 return #c>0 and c or nil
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
 local ck=k:match('^(%a+)')
 local routine=not lie and (ck=='it' or ck=='pos' or ck=='seeks') and not matters(W,l,k)
 local id=Act.ev(W,'chat',N(s)..' '..U.g(s,'рассказал','рассказала')..' '..N(l,'d')..': '..Act.factText(W,k,v)..'.',{who=s.id,whom=l.id,loc=s.loc,tags=lie and {'обман'} or {},cause=chatCause(W,s,k,b,lie),note=lie and 'ложь: сбивает со следа' or nil,routine=routine})
 Act.learn(W,l,k,v,id,s,{lie=lie,hidden=b and b.hidden})
 -- В месте сведений разговор слышит вся таверна.
 if s.loc and W.gossip[s.loc] then
  Act.addGossip(W,s.loc,{key=k,v=v,ev=id,truth=not lie,by=s.id,text=Act.factText(W,k,v)})
 end
 return true
end

--------------------------------------------------------------------------------
-- Продать своего (итерация 2: предательство из верности против выгоды). s знает компромат на Y
-- (замысел, убийство, кражу, нападение, тайну прошлого), но не болтает — Y ему друг (rel ≥ 0,3),
-- наниматель или сообщник. Слушатель l охотится на Y (у l есть цель против Y) и предлагает деньги:
-- 6 + 30% кошелька. s соглашается с шансом жадность + плата/30 − 0,7·верность − 0,3·дружба (+ давление
-- долга казначея, e4act M.debtPressure). Предлагают один раз на пару и Y (l.asked).
-- Вход: мир, s, l. Зовёт social() на встрече. Выход: событие в журнале и знание у l (e4act learn
-- → react: донос, разоблачение, месть — дальше мир решает сам).
--------------------------------------------------------------------------------
local DIRT={goal=true,killer=true,thief=true,assault=true,secret=true}
local function sellout(W,s,l)
 if s.jailed or l.jailed then return end
 for _,k in ipairs(U.keys(s.bel)) do
  local kind,rest=k:match('^(%a+):(%d+)')
  local y=DIRT[kind] and W.agents[tonumber(rest)]
  local b=s.bel[k]
  if y and y~=l and y~=s and y.alive and not b.lie and not l.asked['sell'..s.id..':'..k] then
   -- Два вида сделки: продать факт (l его не знает) или перейти на сторону l и свидетельствовать
   -- (l замысел уже подозревает, но доказательств нет; свидетель-сообщник = донос с доверием +0,5).
   local turn=kind=='goal' and l.bel[k]~=nil and s.accomplice==y.id
   if (not l.bel[k] or turn) and (kind~='goal' or (U.main(y) and U.main(y).secret and U.main(y).kind==b.v)) then
    local bond=(s.rel[y.id] or 0)>=.3 or s.accomplice==y.id or (s.employers and s.employers[y.id])
    local hunt=false
    for _,g in ipairs(l.goals) do if not g.done and g.target==y.id and g.kind~='usurp' then hunt=true end end
    if bond and hunt then
     l.asked['sell'..s.id..':'..k]=true
     -- Плата: 6 монет + 30% кошелька, но не больше, чем есть. Бедный (меньше 4 мон.) обещает
     -- награду правителя — в расчёте согласия она весит как 8 монет, но не платится.
     local offer=math.min(l.gold,6+math.floor(l.gold*.3))
     local promise=offer<4
     local worth=promise and 8 or offer
     local p=s.t.greed+worth/30-.7*s.t.loyalty-.3*math.max(0,s.rel[y.id] or 0)+Act.debtPressure(W,s)
     -- Сообщник в розыске или в страхе (злодей уже под подозрением) сдаёт охотнее.
     if s.wanted or (y.wanted) then p=p+.25 end
     local why=(s.employers and s.employers[y.id]) and 'наниматель' or (s.accomplice==y.id and 'сообщник') or 'друг'
     local price=promise and 'за обещанную награду' or ('за '..offer..' мон.')
     if U.roll(W.simSeed,W.tick,'sellout',s.id,l.id,y.id)<p then
      if not promise then l.gold=l.gold-offer s.gold=s.gold+offer end
      local text
      if turn then
       text=N(s)..' '..U.g(s,'перешёл','перешла')..' на сторону '..U.decl(l.name,l.sex,'g')..' '..price..': '..U.g(s,'готов','готова')..' свидетельствовать против '..U.decl(y.name,y.sex,'g')..'.'
      else
       text=N(s)..' '..U.g(s,'продал','продала')..' '..N(l,'d')..' '..price..' то, что знал'..U.g(s,'','а')..(y.name:match('^[АЕЁИОУЫЭЮЯ]') and ' об ' or ' о ')..U.decl(y.name,y.sex,'p')..': '..Act.factText(W,k,b.v)..'.'
      end
      local hg for _,g in ipairs(l.goals) do if not g.done and g.target==y.id then hg=g end end
      local id=Act.ev(W,'sellout',text,{who=s.id,whom=l.id,loc=s.loc,tags={'предательство','интрига'},cause=U.list((b.ev and b.ev>0) and b.ev or Act.levEv(W,s,y),hg and hg.ev),note=s.name..' — '..(why=='наниматель' and U.g(s,'наёмник','наёмница') or why=='сообщник' and U.g(s,'сообщник','сообщница') or U.g(s,'друг','подруга'))..' '..U.decl(y.name,y.sex,'g')})
      if turn then
       s.rel[y.id]=-.2 s.rel[l.id]=math.max(s.rel[l.id] or 0,.4) s.turned=y.id
       Act.pushGoal(s,{kind='report',motive='bribed',target=y.id,crime='goal',text='свидетельствовать против '..U.decl(y.name,y.sex,'g'),react=true},1)
      else
       Act.learn(W,l,k,b.v,id,s,{hidden=b.hidden})
      end
     else
      s.rel[l.id]=(s.rel[l.id] or 0)-.2
      Act.ev(W,'loyal',N(s)..' '..U.g(s,'отказался','отказалась')..' '..(turn and 'свидетельствовать' or 'выдать')..' против '..U.decl(y.name,y.sex,'g')..', хотя '..N(l)..' '..U.g(l,'предлагал','предлагала')..' '..(promise and 'награду' or (offer..' мон.'))..' ('..why..').',{who=s.id,whom=l.id,loc=s.loc,tags={'интрига'},
       -- причина отказа — то, из-за чего охотник пришёл: его цель против y (как у перекупки)
       cause=U.list((function() for _,g in ipairs(l.goals) do if not g.done and g.target==y.id then return g.ev end end end)())})
     end
     return
    end
   end
  end
 end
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
   -- Охотник расспрашивает каждого встречного о своей жертве — не только в дружеской болтовне.
   sellout(W,a,b) sellout(W,b,a)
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
  if a.sheltered and a.loc~=a.sheltered then a.sheltered=nil end
  -- Дозоры: в поселениях (жильё, таверны) без стражи хватают реже (PATROL), в убежище под защитой
  -- хозяина и в диких опасных местах — нет.
  local L=a.loc and W.locs[a.loc]
  local chance=L and (L.guards and ARREST or ((L.type=='home' or L.type=='info' or (L.type=='refuge' and not a.sheltered)) and PATROL or 0)) or 0
  -- Подкупленный дозор 8 тактов «не видит» того же человека (a.paidOff), иначе взятки шли бы каждый такт.
  if a.paidOff and a.paidOff>W.tick then chance=0 end
  if a.alive and not a.jailed and a.wanted and a~=R and chance>0 then
   if U.roll(W.simSeed,W.tick,'arrest',a.id)<chance then
    if a.gold>=BRIBE and a.t.honesty<.6 then
     a.gold=a.gold-BRIBE
     a.paidOff=W.tick+8
     Act.ev(W,'bribe',N(a)..' '..U.g(a,'сунул','сунула')..' стражникам '..BRIBE..' мон. и '..U.g(a,'ушёл','ушла')..' '..W.locs[a.loc].inn..' безнаказанно.',{who=a.id,loc=a.loc,tags={'интрига'},cause=U.list(a.wantedEv)})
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
     -- Схваченный наёмник выдаёт нанимателей (кроме тех, кому верен: rel > 0,5).
     for _,eid in ipairs(U.keys(a.employers or {})) do
      local e=W.agents[tonumber(eid)]
      if e.alive and not e.jailed and e~=R and (a.rel[e.id] or 0)<=.5 then
       local d=Act.ev(W,'confess','На допросе '..N(a)..' '..U.g(a,'выдал','выдала')..' нанимателя: '..N(e)..'.',{who=a.id,whom=e.id,tags={'предательство','интрига'},cause={id}})
       R.accuse=R.accuse or {} R.accuse[e.id]='наём вора, выдал'..U.g(a,'','а')..' '..N(a)
      end
     end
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
-- Часы мира (итерация 2): сроки из W.clock (e4world, pack.clocks). Срок прошёл — цель
-- проваливается, и у персонажа появляется новая (e4act M.nextGoal).
--------------------------------------------------------------------------------
local function fail(W,a,kind)
 for _,g in ipairs(a.goals) do if g.kind==kind and not g.done then g.done=true g.failed=true g.status=g.status or "failed" g.doneAt=W.tick Act.nextGoal(W,a,g,'fail') return true end end
end
function M.clocks(W)
 local C,t=W.clock,W.tick
 local V,H,R0=W.byRole.villain,W.byRole.hero,W.byRole.ruler
 if C.feast==t then
  if R0.alive and not R0.jailed and W.rulerId==R0.id then
   Act.ev(W,'clock','Праздник Урожая: '..N(R0)..' '..U.g(R0,'назвал','назвала')..' наследника. Путь к трону для заговорщика закрыт.',{cause=U.list(W.clockEv and W.clockEv.feast),who=R0.id,tags={'финал'}})
   if V.alive then fail(W,V,'usurp') end
  else
   Act.ev(W,'clock','Праздник Урожая не состоялся: '..(W.rulerId==R0.id and 'трон пустует' or 'на троне другой')..'.',{cause=U.list(W.clockEv and W.clockEv.feast),tags={}})
  end
 end
 if C.rite then
  if t==C.rite then Act.ev(W,'clock','Наступила Ночь Пепла: '..W.pack.riteWindow..' тактов, когда возможен ритуал.',{cause=U.list(W.clockEv and W.clockEv.rite),tags={}}) end
  if t==C.rite+W.pack.riteWindow+1 and not W.doom then
   Act.ev(W,'clock','Ночь Пепла прошла, ритуал не состоялся.',{cause=U.list(W.clockEv and W.clockEv.rite),tags={'финал'}})
   if V.alive then fail(W,V,'rite') end
  end
 end
 if C.debt==t then
  local k=W.byRole.keeper
  local g if k then for _,x in ipairs(k.goals) do if x.kind=='debt' then g=x end end end
  if k and k.alive and g and not g.paid and g.to then
   local cr=W.agents[g.to] local R=W.rulerId and W.agents[W.rulerId]
   if cr.alive and R and R.alive and R~=k then
    local id=Act.ev(W,'clock','Срок долга вышел: '..(cr==R and (N(cr)..' '..U.g(cr,'объявил','объявила')..' во всеуслышание') or (N(cr)..' '..U.g(cr,'донёс','донесла')..' '..N(R,'d')))..', что '..N(k)..' '..U.g(k,'запустил','запустила')..' руку в казну.',{cause=U.list(W.clockEv and W.clockEv.debt),who=cr.id,whom=k.id,tags={'конфликт','интрига'}})
    R.accuse=R.accuse or {} R.accuse[k.id]='растрата'
    g.done=true g.failed=true g.status="failed" g.doneAt=W.tick
   end
  end
 end
 M.raid(W)
 if C.sick then
  local cure=W.byKey.cure
  local saved=W.sisterSaved or (cure and cure.loc==H.home and not cure.holder)
  if t==C.sick-20 and not saved and H.alive then
   H.t.honesty=math.max(.3,H.t.honesty-.35)
   Act.ev(W,'clock','Сестре '..N(H,'g')..' хуже. В отчаянии '..N(H)..' готов'..U.g(H,'','а')..' на то, о чём раньше не думал'..U.g(H,'','а')..'.',{cause=U.list(W.clockEv and W.clockEv.sick),who=H.id,tags={'конфликт'},note='честность героя падает'})
  end
  if t==C.sick and not saved then
   Act.ev(W,'clock','Сестра '..N(H,'g')..' умерла, не дождавшись Эликсира.',{who=H.id,cause=U.list(W.clockEv and W.clockEv.sick),tags={'финал'}})
   if H.alive then fail(W,H,'place') end
  end
 end
end

--------------------------------------------------------------------------------
-- Набеги чудовища (блок 5). W.monster (e4world блок д2) — не агент, а сила мира. Первый набег —
-- W.monster.next (P.clocks.raid), дальше раз в 10–14 тактов, если герой защищает дом (чудовище —
-- его история), и раз в 16–24 в остальных мирах (чудовище — фон, не должно заслонять сюжет).
-- Цель набега: дом героя с шансом 0,5 (защитник дома) или 0,3, иначе случайное жильё (тип home).
-- Каждого живого там ранит с шансом 0,35 (M.hurt: у людей 3 здоровья). Четвёртый набег на дом
-- героя — деревня сожжена (m.ruined): цель «защитить дом» проваливается; при интервале 10–14 это
-- около 60–90-го такта — у героя есть время добыть меч. Логово опасно и без набегов: кто стоит в
-- логове, с шансом 0,1 за такт получает рану (ищущий меч в логове рискует).
-- Вызов: M.clocks каждый такт. Броски — U.roll по зерну прогона (детерминизм, --check).
--------------------------------------------------------------------------------
function M.raid(W)
 local m=W.monster
 if not m or not m.alive or m.ruined then return end
 local t=W.tick local H=W.byRole.hero
 -- логово
 for _,a in ipairs(W.agents) do
  if a.alive and not a.jailed and a.loc==m.lair and U.roll(W.simSeed,t,'lair',a.id)<.1 then
   local id=Act.ev(W,'raid',m.Title..' '..m.name..' настиг '..N(a,'a')..' у своего логова и ранил.',{whom=a.id,loc=a.loc,tags={'конфликт'}})
   Act.hurt(W,a,id,nil)
  end
 end
 if t~=m.next then return end
 local slay=U.main(H).kind=='slay'
 m.next=t+(slay and 10+math.floor(U.roll(W.simSeed,t,'raidN')*5) or 16+math.floor(U.roll(W.simSeed,t,'raidN')*9))
 local homes={} for _,l in ipairs(W.locs) do if l.type=='home' and l.id~=H.home then homes[#homes+1]=l.id end end
 local L=H.home
 if #homes>0 and U.roll(W.simSeed,t,'raidH')>=(slay and .5 or .3) then L=homes[1+math.floor(U.roll(W.simSeed,t,'raidL')*#homes)] end
 m.raids=m.raids+1
 local atHome=(L==H.home)
 if atHome then m.homeRaids=m.homeRaids+1 end
 local loc=W.locs[L]
 local acc=loc.to:gsub('^%S+ ','') -- «в деревню Ольховка» → «деревню Ольховка» (винительный без предлога)
 local burnt=atHome and m.homeRaids>=4
 local id=Act.ev(W,'raid',m.Title..' '..m.name..' '..(burnt and 'спалил '..acc..' дотла' or 'налетел на '..acc)..'.',{loc=L,tags=atHome and {'конфликт','дом'} or {'конфликт'},cause=U.list(W.lastRaid)})
 W.lastRaid=id
 for _,a in ipairs(W.agents) do
  if a.alive and not a.jailed and a.loc==L and U.roll(W.simSeed,t,'raidW',a.id)<.35 then Act.hurt(W,a,id,nil) end
 end
 -- все, кто живёт в округе, узнают о набеге (для мотивов: «чудовище разоряет дома»)
 for _,a in ipairs(W.agents) do if a.alive then Act.learn(W,a,'raid:'..L,t,id,nil) end end
 if burnt then
  m.ruined=true
  if H.alive then fail(W,H,'slay') end
 end
end

--------------------------------------------------------------------------------
-- Обещания «заплачу потом» (e4act ACT.promise): в срок честный платит, бесчестный — нет.
-- Платит с шансом честность + 0,35, если хватает монет. Обманутый: rel −1, хочет вернуть вещь,
-- и теперь у него есть рычаг (долг) — может давить или вымогать.
--------------------------------------------------------------------------------
function M.promises(W)
 for _,a in ipairs(W.agents) do
  if a.promises then
   for _,xid in ipairs(U.keys(a.promises)) do
    local pr=a.promises[xid] local x=W.agents[tonumber(xid)]
    if not pr.refused and not pr.done and W.tick>=pr.due and a.alive and not a.jailed then
     pr.done=true
     if a.gold>=pr.price and U.roll(W.simSeed,W.tick,'keep',a.id,x.id)<a.t.honesty+.35 then
      a.gold=a.gold-pr.price x.gold=x.gold+pr.price
      Act.ev(W,'pay',N(a)..' '..U.g(a,'расплатился','расплатилась')..' с '..N(x,'i')..', как обещал'..U.g(a,'','а')..'.',{who=a.id,whom=x.id,tags={'сделка'},cause={pr.ev}})
      x.rel[a.id]=(x.rel[a.id] or 0)+.2
     else
      local id=Act.ev(W,'broken',N(a)..' не '..U.g(a,'заплатил','заплатила')..' '..N(x,'d')..', как обещал'..U.g(a,'','а')..'.',{who=a.id,whom=x.id,item=pr.item,tags={'обман','предательство'},cause={pr.ev}})
      x.rel[a.id]=-1
      x.bel['debt:'..a.id]={v=x.id,t=W.tick,ev=id}
      local it=W.items[pr.item]
      if it and not it.gone and it.holder~=x.id then Act.pushGoal(x,{kind='own',motive='recover',item=it.id,text='вернуть '..it.acc..' у обманщика',react=id},1) Act.learn(W,x,'it:'..it.id,it.holder and 'a'..it.holder or 'l'..(it.loc or 0),id,nil) end
     end
    end
   end
  end
 end
end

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
   elseif x.kind=='forbid' then
    -- E4.8 контрфакт: с этого такта агент не совершает поступок act (против who). Планировщик
    -- его по-прежнему выбирает — тогда агент бездействует этот такт (см. главный цикл M.run).
    local a=W.agents[x.agent] a.forbid=a.forbid or {} a.forbid[#a.forbid+1]={act=x.act,who=x.who}
   elseif x.kind=='reveal' then
    local id=Act.ev(W,'author','[автор] '..N(W.agents[x.agent])..' узнаёт: '..Act.factText(W,x.key,x.v)..'.',{who=x.agent,tags={'автор'}})
    Act.learn(W,W.agents[x.agent],x.key,x.v,id,nil)
   elseif x.kind=='destroy' then
    local it=W.items[x.item]
    Act.destroy(W,it.id,'уничтожен'..U.gi(it,'','а','о')..' волей автора')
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
  -- Эликсир донесён домой — сестра сразу его выпивает: спасение окончательно, вещь исчезает из мира
  -- (раньше Эликсир лежал дома, его могли украсть, и «спасённая» сестра умирала в срок — противоречие).
  if a.role=='hero' and g.kind=='place' and W.byKey.cure and g.item==W.byKey.cure.id then
   W.sisterSaved=true
   Act.destroy(W,g.item,'выпит: сестра '..N(a,'g')..' спасена',Act.lastEvId)
  end
  -- Причины достижения: последний значимый поступок самого персонажа (W.lastBy) и то, откуда цель взялась (g.ev).
  Act.ev(W,'goal',N(a)..': цель достигнута — '..(g.text or g.kind)..'.',{who=a.id,tags=(g.main or g.main2) and {'финал'} or {},cause=U.list(W.lastBy and W.lastBy[a.id],g.ev)})
  if g.main or g.main2 then Act.nextGoal(W,a,g,'done') end
 end
 -- Главная цель закрылась без успеха (провалена или потеряла смысл): строка в журнал и новая цель.
 W.goalLost=function(W,a,g)
  Act.ev(W,'goal',N(a)..': '..(g.status=='failed' and 'цель провалена' or 'цель потеряла смысл')..' — '..(g.text or g.kind)..'.',{who=a.id,tags={'финал'},
   -- причина провала: если погиб предмет цели — событие его гибели (W.itemEv), иначе последнее событие мира
   cause=U.list((g.item and W.items[g.item] and W.items[g.item].gone and W.itemEv[g.item]) or Act.lastEvId,g.ev)})
  Act.nextGoal(W,a,g,'fail')
 end
 W.tick=0
 W.violations={}
 M.seedContra(W)
 Act.ev(W,'start','Мир «'..W.pack.title..'», зерно '..W.seed..'. Начало.',{tags={}})
 W.frames[1]=M.snapshot(W)
 for t=1,ticks do
  W.tick=t
  M.intervene(W,interventions)
  M.clocks(W)
  M.promises(W)
  local order={}
  for _,a in ipairs(W.agents) do order[#order+1]=a end
  table.sort(order,function(x,y) return U.roll(W.simSeed,t,'ord',x.id)<U.roll(W.simSeed,t,'ord',y.id) end)
  for _,a in ipairs(order) do
   if a.alive and not a.jailed then
    perceive(W,a)
    local s=a.force or Mind.decide(W,a)
    a.force=nil
    if a.forbid and s then
     -- запрещённый поступок (сам шаг или цель похода «go → next») заменяется ожиданием
     for _,f in ipairs(a.forbid) do
      local q=s.act=='go' and s.next or s
      if q and q.act==f.act and (not f.who or q.who==f.who) then s={act='wait',why='не решается'} break end
     end
    end
    if a.alive and not a.jailed then Act.run(W,a,s) end
   end
  end
  M.doom(W)
  social(W)
  mercenaries(W)
  -- правитель отдаёт приказы сразу, где бы ни был (гонцы)
  guards(W)
  M.invariants(W)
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
  -- Успех — только закрытая со статусом achieved (не пересчитываем планировщиком: персонаж мог
  -- сидеть в темнице и не дожить до проверки — тогда цель честно «не достигнута»). Исключение —
  -- «хранить» (keep): она не закрывается, итог — вещь на месте в конце прогона.
  local done=g and g.status=='achieved' or false
  if g and g.keep then local it=W.items[g.item] done=(it.loc==g.loc and not it.holder and not it.gone) end
  s.goals[a.id]={done=done,status=g and (g.keep and (done and 'achieved' or 'failed') or g.status or 'active') or 'none',text=g and g.text or '',alive=a.alive,jailed=a.jailed and true or false}
 end
 W.stats=s
 return s
end

--------------------------------------------------------------------------------
-- Завязка как события (E4.3): каждое противоречие из W.contra (e4world M.contradictions) становится
-- событием такта 0 вида 'contra' с меткой «завязка». Кого и что оно касается — по именам в тексте.
-- Корни причинного графа: первая главная цель персонажа получает g.ev = первое противоречие о нём,
-- предмет — W.itemEv = первое противоречие о нём. Composer идёт назад по причинам и упирается сюда.
--------------------------------------------------------------------------------
function M.seedContra(W)
 W.itemEv=W.itemEv or {}
 local first={}
 for _,c in ipairs(W.contra) do
  if c:match('^Т%.%d') then
   -- часы мира («Т.55: праздник…»): событие завязки без персонажей; на него ссылаются события часов
   local id=Act.ev(W,'contra',c,{tags={'завязка'}})
   W.clockEv=W.clockEv or {}
   local k=c:find('праздник',1,true) and 'feast' or c:find('Ночь Пепла',1,true) and 'rite' or c:find('долга',1,true) and 'debt' or c:find('сестра',1,true) and 'sick'
   if k then W.clockEv[k]=id end
   for _,a in ipairs(W.agents) do if c:find(a.name,1,true) then first[a.id]=first[a.id] or id end end
  else
   local who={}
   for _,a in ipairs(W.agents) do if c:find(a.name,1,true) then who[#who+1]=a end end
   local id=Act.ev(W,'contra',c,{who=who[1] and who[1].id,whom=who[2] and who[2].id,tags={'завязка'}})
   if c==W.linkText then W.linkEv=id end -- E4.4: подцель злодея из связи судеб растёт из этой строки
   for _,a in ipairs(who) do first[a.id]=first[a.id] or id end
   for _,it in ipairs(W.items) do
    local stem=it.nom:match('^(%S+)')
    -- только строки о владении/хранении («держит письмо», «ключ от сокровищницы», «отдаст Эликсир»),
    -- а не «нужна нескольким»: та строка о желании, а не о том, где вещь
    local own=c:find('держит',1,true) or c:find('ключ от',1,true) or c:find('отдаст',1,true)
    if own and stem and #stem>4 and c:find(stem:sub(1,#stem-2),1,true) then W.itemEv[it.id]=W.itemEv[it.id] or id end
   end
  end
 end
 -- Кого завязка не упомянула — у того корнем служит его собственное желание (роль: купец хочет
 -- разбогатеть, трактирщик — торговать слухами): тоже событие завязки.
 for _,a in ipairs(W.agents) do
  if not first[a.id] and a.goals[1] then
   first[a.id]=Act.ev(W,'contra',a.name..' ('..a.title..') хочет '..(a.goals[1].text or a.goals[1].kind)..'.',{who=a.id,tags={'завязка'}})
  end
 end
 if W.linkGoal and W.linkEv then W.linkGoal.ev=W.linkEv end
 for _,a in ipairs(W.agents) do for _,g in ipairs(a.goals) do g.ev=g.ev or first[a.id] end
  if a.wanted and not a.wantedEv then a.wantedEv=first[a.id] end end -- изгнанник в розыске с завязки
 W.contraOf=first
end

--------------------------------------------------------------------------------
-- Инварианты мира после такта (E4.2). Нарушения копятся в W.violations (строки), стенд
-- tools/e4/run.lua --check требует, чтобы их не было. Проверяем предметы: уничтоженная вещь ни у
-- кого и нигде; целая — ровно в одном месте (в руках живого ИЛИ в локации); и цели: закрытая цель
-- имеет статус, открытая — нет.
--------------------------------------------------------------------------------
function M.invariants(W)
 local v=W.violations
 for _,it in ipairs(W.items) do
  if it.gone then
   if it.holder or it.loc then v[#v+1]='т.'..W.tick..' '..it.nom..': уничтожен, но holder/loc заданы' end
  else
   if (it.holder and it.loc) or (not it.holder and not it.loc) then v[#v+1]='т.'..W.tick..' '..it.nom..': не ровно одно из holder/loc' end
   if it.holder and not W.agents[it.holder].alive then v[#v+1]='т.'..W.tick..' '..it.nom..': в руках мёртвого' end
  end
 end
 for _,a in ipairs(W.agents) do for _,g in ipairs(a.goals) do
  if g.done and not g.status then v[#v+1]='т.'..W.tick..' '..a.name..': закрытая цель без статуса ('..g.kind..')' end
  if not g.done and g.status then v[#v+1]='т.'..W.tick..' '..a.name..': открытая цель со статусом ('..g.kind..')' end
 end end
end

-- Отпечаток прогона: хэш журнала (детерминизм: тот же вход → тот же отпечаток).
function M.fingerprint(W)
 local parts={}
 for _,e in ipairs(W.events) do parts[#parts+1]=e.t..':'..e.kind..':'..e.text end
 return U.hash(table.concat(parts,'\n'))
end

return M
