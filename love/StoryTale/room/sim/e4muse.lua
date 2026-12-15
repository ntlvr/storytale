-- E4.6 · МУЗА: из нескольких прогонов одного замысла выбрать самое выразительное развитие.
--
-- Зачем (ревью Codex, «го» PV 2026-12-15): замысел (HARD) задаёт конфликт, но как он развернётся,
-- зависит от мелочей мира (SOFT/FREE: география, побочные лица, их тайны и связи). Муза строит
-- несколько миров с ОДНИМ замыслом и разными мелочами, прогоняет, собирает книги (e4compose) и
-- выбирает. Она не чинит отсутствие истории — только выбирает лучшую реализацию уже заданного конфликта.
--
-- Правила отбора (против «закона Гудхарта» — одна формула быстро начинает выбирать одно и то же):
--   1) ОТСЕВ: книга без причинных дыр (каждая карточка, кроме первой, из чего-то выросла) и с весом
--      замысла ≥ MIN_REL (книга действительно о выбранном игроком конфликте, а не о казначее).
--   2) ОЦЕНКА без исхода (победа героя ≠ хорошая книга): влияние героя, сквозная причинность,
--      окупаемость завязки, сжатость (e4compose M.metrics). Веса — ниже, у SCORE.
--   3) РАЗНООБРАЗИЕ: кроме лучшей, Муза отдаёт ещё до двух сильных книг с ДРУГИМ профилем
--      (исход героя × исход злодея × встретились ли они), а не три вариации одного.
--   Если отсев не прошёл никто — честно отдаём лучшую по оценке с пометкой reason, причинность не подделываем.
--
-- Связи: sim/e4.lua (мир и прогон), sim/e4compose.lua (книга и метрики). Вызывают: tools/e4/muse.lua,
-- позже — экран «Муза перебирает судьбы» в LÖVE (зона Codex): для него отдаются attempted, accepted,
-- best, alts, reason — настоящие числа, не декоративные.

local E4=require 'sim.e4'
local Cmp=require 'sim.e4compose'
local M={}

M.MIN_REL=.4 -- вес замысла: ≥ 40% карточек о герое, предмете его цели или связи судеб
-- Веса оценки: влияние героя важнее всего (главная слабость E4.5), затем сквозная причинность.
local SCORE={agency=.35,spine=.25,payoff=.2,compression=.2}

-- Исход персонажа для профиля: победил / проиграл / погиб / в темнице / открыто.
local function fate(a)
 if not a.alive then return 'погиб' end
 if a.jailed then return 'в темнице' end
 local g for _,x in ipairs(a.goals) do if x.main then g=x end end
 if g and g.status=='achieved' then return 'добился' end
 if g and g.status then return 'проиграл' end
 return 'открыто'
end
M.fate=fate

-- Оценка книги (0..1). Вход: metrics из e4compose. Выход: число.
function M.score(m)
 local s=0 for k,w in pairs(SCORE) do s=s+w*(m[k] or 0) end return s
end

-- Поиск. Вход: условия замысла C (e4premise M.compile), o={seed, n=8, creativity, characters, ticks=100}.
-- Выход: {attempted, accepted, best={W,book,score,profile,seed}, alts={...}, reason}.
-- Каждый кандидат — свой мир (зерно seed*100+j) и свой прогон: общих изменяемых таблиц нет,
-- результат не зависит от порядка (кандидаты сортируются по оценке, при равенстве — по зерну).
function M.search(C,o)
 o=o or {}
 local n=o.n or 8
 local cands={}
 for j=1,n do
  local ws=(o.seed or 1)*100+j
  local W=E4.world(ws,nil,{premise=C,creativity=o.creativity,characters=o.characters})
  E4.simulate(W,ws,nil,o.ticks or 100)
  local b=Cmp.compose(W)
  local m=b.metrics
  local H,V=W.byRole.hero,W.byRole.villain
  local met=false
  for _,e in ipairs(W.events) do if e.kind~='contra' and ((e.who==H.id and e.whom==V.id) or (e.who==V.id and e.whom==H.id)) then met=true break end end
  cands[#cands+1]={W=W,book=b,seed=ws,score=M.score(m),ok=(m.causal>=.999 and m.relevance>=M.MIN_REL),
   profile=fate(H)..' / '..fate(V)..(met and ' / встреча' or '')}
 end
 table.sort(cands,function(a,b) if a.score~=b.score then return a.score>b.score end return a.seed<b.seed end)
 local acc={} for _,c in ipairs(cands) do if c.ok then acc[#acc+1]=c end end
 local res={attempted=n,accepted=#acc,all=cands}
 local pool=#acc>0 and acc or cands
 if #acc==0 then res.reason='ни один прогон не прошёл отсев (вес замысла ≥ '..M.MIN_REL..' и без причинных дыр): отдана лучшая по оценке' end
 res.best=pool[1]
 res.alts={}
 local seen={[pool[1].profile]=true}
 for i=2,#pool do if #res.alts<2 and not seen[pool[i].profile] then seen[pool[i].profile]=true res.alts[#res.alts+1]=pool[i] end end
 return res
end

return M
