-- E4 · ЗАМЫСЕЛ (Premise v0). Игрок до генерации мира отвечает на несколько вопросов; ответы
-- впечатываются в мир как ОБЯЗАТЕЛЬНЫЕ условия (HARD), остальное (география, прочие лица, связи)
-- мир достраивает сам (FREE). Игрок задаёт причины, но не последствия: ни событий, ни финала ответ не несёт.
--
-- Связи: вопросы и ответы — данные жанра (sim/e4fantasy.lua P.premise); условия применяет
-- sim/e4world.lua M.build (opts.premise = M.compile(st)); M.check проверяет мир до первого такта.
-- Цикл: M.new(pack) → M.next(st) (вопрос + доступные ответы) → M.answer(st,id) → … → M.compile(st).
-- UI конструктора — зона Codex (LÖVE); здесь только логика и контракт.

local M={}
local U=require 'sim.e4util'
local Links=require 'sim.e4links'

-- Новый конструктор. Вход: пакет жанра. Выход: состояние {pack, answers={[вопрос]=ответ}, c={условия}}.
function M.new(pack) return {pack=pack,answers={},order={},c={roles={},ties={}}} end

-- Доступен ли ответ при уже набранных условиях c: все requires совпадают (villain='usurp' и т.п.).
local function allowed(c,o)
 for k,v in pairs(o.requires or {}) do if c[k]~=v then return false end end
 return true
end

-- Следующий вопрос. Выход: {id, ask, options={ {id,text}... }} или nil, если вопросы кончились.
-- Порядок — как в пакете; вопрос без доступных ответов пропускается.
function M.next(st)
 for _,q in ipairs(st.pack.premise) do
  if not st.answers[q.id] then
   local opts={}
   for _,o in ipairs(q.options) do if allowed(st.c,o) then opts[#opts+1]={id=o.id,text=o.text} end end
   if #opts>0 then return {id=q.id,ask=q.ask,options=opts} end
  end
 end
end

-- Применить эффекты ответа к условиям c (накопление; порядок ответов важен для requires).
local function apply(c,fx)
 for _,f in ipairs(fx) do
  if f.op=='villain' then c.villain=f.v
  elseif f.op=='hero' then c.hero=f.v
  elseif f.op=='role' then c.roles[#c.roles+1]=f.v
  elseif f.op=='link' then c.link=f.v
  elseif f.op=='confidant' then c.confidant=true
  elseif f.op=='creditor' then c.creditor='villain'
  elseif f.op=='tie' then c.ties[#c.ties+1]={f.a,f.b,f.v} end
 end
end

-- Ответить на текущий вопрос. Вход: состояние, id ответа. Выход: true или nil, ошибка.
function M.answer(st,oid)
 local q=M.next(st)
 if not q then return nil,'вопросов больше нет' end
 for _,qq in ipairs(st.pack.premise) do if qq.id==q.id then
  for _,o in ipairs(qq.options) do if o.id==oid and allowed(st.c,o) then
   st.answers[q.id]=oid st.order[#st.order+1]=q.id..'='..oid apply(st.c,o.fx) return true end end
 end end
 return nil,'ответ «'..tostring(oid)..'» сейчас недоступен'
end

-- Итог: условия для e4world M.build (opts.premise). Копия, чтобы мир не менял состояние конструктора.
function M.compile(st)
 local c=st.c
 local o={villain=c.villain,hero=c.hero,link=c.link,confidant=c.confidant,creditor=c.creditor,roles={},ties={},answers=table.concat(st.order,', ')}
 for i,r in ipairs(c.roles) do o.roles[i]=r end
 for i,t in ipairs(c.ties) do o.ties[i]={t[1],t[2],t[3]} end
 return o
end

-- Проверка до первого такта: все обязательные условия выполнены в построенном мире.
-- Вход: мир W, условия C. Выход: список нарушений (пустой — всё честно).
function M.check(W,C)
 local bad={}
 local V,H=W.byRole.villain,W.byRole.hero
 local function main(a) for _,g in ipairs(a.goals) do if g.main then return g end end end
 if C.villain and U.main(V).kind~=C.villain then bad[#bad+1]='цель злодея не '..C.villain end
 if C.hero then
  local want=({expose='expose',cure='place',stop='remove',revenge='remove',slay='slay'})[C.hero]
  local g=main(H)
  if not g or g.kind~=want then bad[#bad+1]='цель героя не '..C.hero end
 end
 -- E4.4: связь судеб из замысла — объективно есть в мире до 1-го такта (анализ sim/e4links.lua).
 -- Гарантирована только в НАЧАЛЕ: дальше герой может найти обход, и это честно.
 local need=({rival='конкуренция',trade='сделка',path='зависимость',witness='препятствие'})[C.link or '']
 if need and not Links.has(Links.analyze(W),need) then bad[#bad+1]='нет связи «'..need..'»' end
 for _,r in ipairs(C.roles or {}) do if not W.byRole[r] then bad[#bad+1]='нет роли '..r end end
 if C.confidant then local ok=false for _,a in ipairs(W.agents) do if a.accomplice==V.id then ok=true end end if not ok then bad[#bad+1]='у злодея нет наперсника' end end
 if C.creditor then local k=W.byRole.keeper
  local ok=false if k then for _,x in ipairs(k.goals) do if x.kind=='debt' and x.to==V.id then ok=true end end end
  if not ok then bad[#bad+1]='казначей не должен злодею' end end
 for _,t in ipairs(C.ties or {}) do
  local a,b=W.byRole[t[1]],W.byRole[t[2]]
  local r=a and b and (a.rel[b.id] or 0)
  -- вражда: отношение не теплее заданного; дружба: не холоднее
  local ok=r and ((t[3]<0 and r<=t[3]+1e-9) or (t[3]>=0 and r>=t[3]-1e-9))
  if not ok then bad[#bad+1]='нет отношения '..t[1]..'–'..t[2] end
 end
 return bad
end

-- Все сочетания ответов (для теста): список списков id ответов, проходящих requires.
function M.all(pack)
 local out={}
 local function rec(st,path)
  local q=M.next(st)
  if not q then out[#out+1]=path return end
  for _,o in ipairs(q.options) do
   local s2={pack=pack,answers={},order={},c={roles={},ties={}}}
   for _,p in ipairs(path) do M.answer(s2,p) end
   M.answer(s2,o.id)
   local np={} for i,p in ipairs(path) do np[i]=p end np[#np+1]=o.id
   rec(s2,np)
  end
 end
 rec(M.new(pack),{})
 return out
end

return M
