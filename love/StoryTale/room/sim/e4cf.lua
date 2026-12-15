-- E4.8 · КОНТРФАКТЫ: «что было бы, если бы герой этого не сделал?»
--
-- Зачем (ревью Codex): причинная связь в журнале ещё не значит, что поступок что-то решил.
-- Симуляция детерминирована (мир + зерно + вмешательства), поэтому можно взять тот же мир и тот же
-- прогон, запретить герою один поступок с того такта, когда он его совершил, и сравнить исход.
-- Если исход другой — поступок сюжетно значим (настоящее влияние героя, а не совпадение).
--
-- Дорого (каждый контрфакт = целый прогон), поэтому только для нескольких поступков финалиста Музы.
-- Сравнение честное: те же мир, зерно и кубики (U.roll привязан к такту и лицам), меняется одно решение.
-- Ограничение: запрет «не делать act против who до конца» грубее, чем «в тот момент передумал».
--
-- Связи: sim/e4.lua (мир/прогон), e4sim M.intervene (вид вмешательства 'forbid'), e4muse M.fate.
-- Вызывают: tools/e4/muse.lua. Вход/выход — у M.test.

local E4=require 'sim.e4'
local Muse=require 'sim.e4muse'
local M={}

-- Поступки героя, которые стоит проверить: его не-рутинные действия против кого-то (есть whom),
-- от которых в книге выросло больше всего карточек. Вход: мир, книга, k. Выход: список событий.
local SKIP={contra=true,goal=true,clock=true,arrive=true,depart=true,plan=true,learn=true}
local function keyDeeds(W,book,k)
 local H=W.byRole.hero
 local inBook={} for _,c in ipairs(book.cards) do for _,id in ipairs(c.eventIds) do inBook[id]=c.n end end
 -- потомки: событие → сколько карточек книги имеют его среди предков
 local desc={}
 for _,c in ipairs(book.cards) do
  local seen,st={}, {}
  for _,id in ipairs(c.eventIds) do st[#st+1]=id end
  while #st>0 do local x=table.remove(st) if not seen[x] then seen[x]=true for _,y in ipairs(W.events[x].cause or {}) do st[#st+1]=y end end end
  for x in pairs(seen) do desc[x]=(desc[x] or 0)+1 end
 end
 local list={}
 for _,e in ipairs(W.events) do
  if e.who==H.id and not e.routine and not SKIP[e.kind] and e.whom and inBook[e.id] then list[#list+1]=e end
 end
 table.sort(list,function(a,b) local da,db=desc[a.id] or 0,desc[b.id] or 0 if da~=db then return da>db end return a.id<b.id end)
 local out={} for i=1,math.min(k,#list) do out[i]=list[i] end
 return out
end

-- Исход мира одной строкой: судьбы героя, злодея и правителя, ритуал.
local function outcome(W)
 local H,V,R=W.byRole.hero,W.byRole.villain,W.byRole.ruler
 local s='герой '..Muse.fate(H)..', злодей '..Muse.fate(V)
 if R then s=s..', '..(not R.alive and 'правитель погиб' or (W.rulerId~=R.id and 'на троне другой' or 'правитель на троне')) end
 if W.doom then s=s..', мёртвые подняты' end
 return s
end
M.outcome=outcome

-- Проверка. Вход: условия замысла C, кандидат Музы {W, book, seed}, опции {k=3, creativity, characters, ticks}.
-- Выход: {base=исход, tests={{t, text, after, changed}}, decisive=число поступков, изменивших исход}.
function M.test(C,cand,o)
 o=o or {}
 local W0=cand.W
 local base=outcome(W0)
 local res={base=base,tests={},decisive=0}
 for _,e in ipairs(keyDeeds(W0,cand.book,o.k or 3)) do
  local W=E4.world(cand.seed,nil,{premise=C,creativity=o.creativity,characters=o.characters})
  E4.simulate(W,cand.seed,{{t=e.t,kind='forbid',agent=e.who,act=e.kind,who=e.whom}},o.ticks or 100)
  local after=outcome(W)
  local ch=after~=base
  if ch then res.decisive=res.decisive+1 end
  res.tests[#res.tests+1]={t=e.t,text=e.text,after=after,changed=ch}
 end
 return res
end

return M
