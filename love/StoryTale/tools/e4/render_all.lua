-- E4 · Тест рендера всех кандидатов Музы (ревью Codex 15.12: вылет прозы на 6 из 160 кандидатов).
-- Прогоняет компрессор (sim/e4prose.lua M.render) на КАЖДОМ кандидате — и принятом, и отбракованном —
-- для 20 замыслов (10 прежних + 10 новых, как в muse.lua), n прогонов на замысел. Ловит ошибки Lua
-- (pcall) и пустые абзацы синопсиса. Выход: строка на ошибку и итог «рендер: N из M без ошибок».
-- Код выхода 1, если есть ошибки (для проверки перед PR).
--
-- Запуск из корня репо:  luajit love/StoryTale/tools/e4/render_all.lua [прогонов=8]
-- Связи: room/sim/e4muse.lua (M.search, r.all), e4prose.lua (M.render), e4premise.lua.

local here=arg[0]:match('^(.*)/tools/e4/') or '.'
package.path=here..'/room/?.lua;'..package.path
local Pm=require 'sim.e4premise'
local Pack=require 'sim.e4fantasy'
local Muse=require 'sim.e4muse'
local Prose=require 'sim.e4prose'

local n=tonumber(arg[1]) or 8
-- те же замыслы, что в tools/e4/muse.lua (старые и новые)
local PREM={
 {'crown','cure','rival','feud'},{'crown','cure','trade','confidant'},{'crown','cure','path','debt'},{'crown','cure','witness','exile'},
 {'dead','cure','rival','confidant'},{'dead','cure','trade','feud'},{'dead','cure','path','exile'},{'dead','cure','witness','feud'},
 {'crown','expose','debt'},{'dead','stop','exile'},
 {'crown','cure','witness','exile'},{'dead','cure','trade','feud'},{'crown','expose','debt'},{'dead','stop','exile'},
 {'crown','revenge','confidant'},{'dead','revenge','exile'},{'crown','slay','sword','debt'},{'dead','slay','sword','exile'},
 {'crown','cure','rival','feud'},{'dead','stop','confidant'},
 {'crown','slay','woke','debt'},{'dead','slay','sword','confidant'},{'crown','slay','sword','feud'},
}
local CRE={30,50,70,90,50} local CHR={50,70,90,30,70}
local total,bad=0,0
for i,path in ipairs(PREM) do
 local st=Pm.new(Pack)
 for _,a in ipairs(path) do Pm.next(st) assert(Pm.answer(st,a)) end
 local C=Pm.compile(st)
 local k=(i-1)%5+1
 local r=Muse.search(C,{seed=(i-1)%10+1,n=n,creativity=CRE[k],characters=CHR[k]})
 for _,c in ipairs(r.all) do
  total=total+1
  local ok,P=pcall(Prose.render,c.W,c.book)
  if not ok then bad=bad+1 print(string.format('ОШИБКА замысел %d (%s), зерно %d: %s',i,table.concat(path,','),c.seed,tostring(P)))
  else
   for a=1,3 do if not P.synopsis[a] or P.synopsis[a]:match('^%s*$') then bad=bad+1 print(string.format('ПУСТО замысел %d, зерно %d: акт %d',i,c.seed,a)) end end
  end
 end
end
print(string.format('рендер: %d из %d кандидатов без ошибок',total-bad,total))
os.exit(bad>0 and 1 or 0)
