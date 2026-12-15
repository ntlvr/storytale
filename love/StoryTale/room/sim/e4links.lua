-- E4.4 · ГРАФ ЗАВИСИМОСТЕЙ ЦЕЛЕЙ (Goal Dependency Graph, идея Codex, «го» PV 2026-12-15).
--
-- Зачем: раньше замысел задавал две НЕЗАВИСИМЫЕ задачи (злодей — трон, герой — сестра), и
-- симуляция честно вела их параллельно: книга распадалась на две линии. Теперь цель описывается
-- через УСЛОВИЯ (что нужно — requires) и ПОСЛЕДСТВИЯ (что меняет в мире — effects), а этот модуль
-- сравнивает их и находит, чем судьбы героя и злодея связаны объективно: успех одного ломает
-- условие другого, оба тянут один ресурс, одному нужен поступок другого и т.д.
--
-- Связи: читает мир после e4world M.build (цели агентов, предметы, hold/holdFor, сокровищницу).
-- Вызывают: e4world (W.links в конце сборки), e4premise M.check (обязательная связь из замысла
-- есть в мире до 1-го такта), tools/e4 (печать). Ничего в мире не меняет — только описывает.
--
-- Факты — строки:
--   have:I        нужно держать предмет I            gone:I       предмет уничтожен
--   free:A        A на свободе и жив (иначе цель о нём  removed:A    A убран (смерть/темница)
--                 теряет смысл)                         ruler:A      A на троне (стража служит ему)
--   vault         доступ в сокровищницу (её стережёт   knows:A      герой узнаёт тайный замысел A
--                 стража правителя)                     doom         мёртвые подняты
--   deal:A:Y      предмет отдаст только A и только за предмет Y

local M={}

-- Условия и последствия одной цели. Вход: мир, агент a, цель g. Выход: req, eff (наборы fact→true).
local function goalFacts(W,a,g)
 local req,eff={}, {}
 local k=g.kind
 if k=='usurp' then req['have:'..g.item]=true req['removed:'..g.target]=true
  eff['ruler:'..a.id]=true eff['removed:'..g.target]=true
 elseif k=='rite' then for _,i in ipairs(g.items) do req['have:'..i]=true eff['gone:'..i]=W.items[i].kind=='cure' or nil end
  eff.doom=true
 elseif k=='place' then req['have:'..g.item]=true
 elseif k=='own' then req['have:'..g.item]=true if g.burn then eff['gone:'..g.item]=true end
 elseif k=='expose' or k=='remove' then req['free:'..g.target]=true eff['removed:'..g.target]=true
 end
 if g.reveals then eff['knows:'..g.reveals]=true end
 return req,eff
end
M.goalFacts=goalFacts

-- Раскрыть условия на один-два шага по миру: где предмет и что нужно, чтобы его взять.
-- Вход: мир, набор req. Выход: новый набор (исходные + выведенные), выведенные помечены 'via'.
local function expand(W,req)
 local out,via={}, {}
 for f in pairs(req) do out[f]=true end
 for _=1,2 do
  for f in pairs(out) do
   local i=tonumber(f:match('^have:(%d+)$'))
   local it=i and W.items[i]
   if it and not it.gone then
    if it.vault then if not out.vault then out.vault=true via.vault=f end end
    local x=it.holder and W.agents[it.holder]
    if x and x.hold and x.hold[i] then
     local y=x.holdFor and x.holdFor[i]
     local d='deal:'..x.id..':'..(y or 0)
     if not out[d] then out[d]=true via[d]=f end
     if y and not out['have:'..y] then out['have:'..y]=true via['have:'..y]=f end
    end
   end
  end
 end
 return out,via
end

-- Все связи между главной целью героя и целями злодея. Вход: мир. Выход: список
-- {kind, text} (kind: конкуренция | препятствие | зависимость | сделка | противостояние |
-- скрытая | последствие). Порядок стабильный (по виду, затем по тексту).
function M.analyze(W)
 local H,V=W.byRole.hero,W.byRole.villain
 local out,seen={}, {}
 local function add(kind,text) local key=kind..text if not seen[key] then seen[key]=true out[#out+1]={kind=kind,text=text} end end
 local hg for _,g in ipairs(H.goals) do if g.main then hg=g end end
 if not hg then return out end
 local hreq,heff=goalFacts(W,H,hg)
 local HR,hvia=expand(W,hreq)
 local function nm(f) local i=tonumber(f:match(':(%d+)')) return i and W.items[i] and W.items[i].nom or f end
 for _,g in ipairs(V.goals) do if not g.done then
  local vreq,veff=goalFacts(W,V,g)
  local VR=expand(W,vreq)
  for f in pairs(HR) do
   if f:match('^have:') then
    -- Один предмет нужен обоим. Если герою он нужен «через» условие (прямо ему нужен другой), это зависимость.
    if VR[f] then
     if hvia[f] then add('зависимость',nm(f)..': без него герою не получить '..nm(hvia[f])..', а он нужен и злодею')
     else add('конкуренция',nm(f)..' нужен и герою, и злодею') end
    end
    if veff['gone:'..f:sub(6)] then add('препятствие','успех злодея уничтожит '..nm(f)) end
   end
   -- Сокровищницу стережёт стража правителя: злодей на троне закрывает её для героя.
   if f=='vault' and veff['ruler:'..V.id] then add('зависимость','путь героя лежит через сокровищницу, а злодей метит на трон') end
   -- Нужная вещь у злодея и отдаст он её только за то, что нужно ему самому: помочь врагу ради своего.
   local x,y=f:match('^deal:(%d+):(%d+)$')
   if x and tonumber(x)==V.id then
    if VR['have:'..y] then add('сделка','злодей отдаст '..nm(hvia[f] or '')..' только за '..W.items[tonumber(y)].nom..', а это шаг к его замыслу')
    else add('зависимость','нужное герою держит злодей') end
   end
  end
  if veff['removed:'..H.id] then add('препятствие','злодей хочет убрать героя') end
  if heff['removed:'..V.id] and g.main then add('противостояние','цель героя — остановить злодея') end
  if heff['knows:'..V.id] and g.main then add('последствие','успех героя откроет ему тайный замысел злодея') end
 end end
 -- Скрытая связь: связь есть, а герой о замысле злодея не знает.
 if #out>0 and not H.bel['goal:'..V.id] then add('скрытая','герой не знает, что его дело связано с замыслом злодея') end
 table.sort(out,function(a,b) if a.kind~=b.kind then return a.kind<b.kind end return a.text<b.text end)
 return out
end

-- Есть ли среди связей вид kind. Вход: список из M.analyze, вид. Выход: true/false.
function M.has(links,kind) for _,l in ipairs(links) do if l.kind==kind then return true end end return false end

return M
