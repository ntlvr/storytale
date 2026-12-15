-- E4.6–E4.8 · Стенд Музы: 10 замыслов → Муза (n прогонов каждого) → лучшая книга + контрфакты.
--
-- Запуск из корня репо:
--   luajit love/StoryTale/tools/e4/muse.lua [прогонов=8] [папка=dist/e4muse]
-- Выход: <папка>/knigi.md (10 книг: замысел, синопсис, профиль, «что было бы без поступка героя»),
-- summary.txt (средние метрики: один случайный прогон / лучший по Музе; Composer v0 / v1 на тех же мирах).
-- Связи: room/sim/e4muse.lua, e4cf.lua, e4compose.lua (v0 — o.v0), e4premise.lua.

local here=arg[0]:match('^(.*)/tools/e4/') or '.'
package.path=here..'/room/?.lua;'..package.path
local Pm=require 'sim.e4premise'
local Pack=require 'sim.e4fantasy'
local Cmp=require 'sim.e4compose'
local Muse=require 'sim.e4muse'
local CF=require 'sim.e4cf'
local Prose=require 'sim.e4prose'

local n=tonumber(arg[1]) or 8
local out=arg[2] or 'dist/e4muse'
os.execute('mkdir -p "'..out..'"')

-- 10 замыслов: 8 «спасти сестру» со связью судеб (4 связи × 2 злодея) и 2 прямых противостояния.
local PREM={
 {'crown','cure','rival','feud'},{'crown','cure','trade','confidant'},{'crown','cure','path','debt'},{'crown','cure','witness','exile'},
 {'dead','cure','rival','confidant'},{'dead','cure','trade','feud'},{'dead','cure','path','exile'},{'dead','cure','witness','feud'},
 {'crown','expose','debt'},{'dead','stop','exile'},
}
-- Блок 5 (PV: «80% книг про эликсир и больную сестру»): по умолчанию — разнообразные замыслы,
-- сестра только в 3 из 10; новые цели героя: месть за отца (revenge), защита дома от чудовища (slay).
-- Третий аргумент old — прежние 10 замыслов (контрольная выборка v2/v3).
if arg[3]~='old' then PREM={
 {'crown','cure','witness','exile'},{'dead','cure','trade','feud'},{'crown','expose','debt'},{'dead','stop','exile'},
 {'crown','revenge','confidant'},{'dead','revenge','exile'},{'crown','slay','woke','debt'},{'dead','slay','sword','confidant'},
 {'crown','cure','rival','feud'},{'dead','stop','confidant'},
} end
local CRE={30,50,70,90,50} local CHR={50,70,90,30,70}
local KEYS={'hero','agency','relevance','spine','payoff','compression','economy','closure'}
local KN={hero='участие героя',agency='влияние героя',relevance='вес замысла',spine='сквозная причинность',payoff='окупаемость завязки',compression='сжатость',economy='экономность',closure='завершённость'}
local acc={single={},best={},v0={},v1={}}
local function add(t,m) for _,k in ipairs(KEYS) do t[k]=(t[k] or 0)+(m[k] or 0) end t.n=(t.n or 0)+1 end

local md={'# E4.6–E4.8: 10 книг Музы','',
 'Каждый замысел Муза прогнала '..n..' раз с разными мелочами мира (география, побочные лица, их тайны и связи) и выбрала лучшую книгу по влиянию героя, сквозной причинности, окупаемости завязки и сжатости, без учёта того, победил ли герой. Под каждой книгой — проверка «что было бы, если бы герой этого не сделал»: тот же мир и те же кубики, запрещён один поступок героя.',''}
local decisive,tested=0,0
-- те же книги литературным слоем (компрессор sim/e4prose.lua) — для сравнения рядом со «сухими»
local pr={'# 10 книг Музы — литературный слой (компрессор)','','Те же 10 книг, что в knigi.md, текст собран компрессором v2 (sim/e4prose.lua): экспозиция из замысла, знакомство с лицами при первом упоминании, связки только по настоящим причинам, эпилог. Линтер: tools/e4/lint.lua.',''}
for i,path in ipairs(PREM) do
 local st=Pm.new(Pack) local ptext={}
 for _,a in ipairs(path) do local q=Pm.next(st) for _,o in ipairs(q.options) do if o.id==a then ptext[#ptext+1]=q.ask:gsub('…$','')..' '..o.text end end assert(Pm.answer(st,a)) end
 local C=Pm.compile(st)
 local k=(i-1)%5+1
 local o={seed=i,n=n,creativity=CRE[k],characters=CHR[k]}
 local r=Muse.search(C,o)
 -- «один случайный прогон» = первый кандидат по зерну (так работала игра без Музы)
 local first for _,c in ipairs(r.all) do if not first or c.seed<first.seed then first=c end end
 add(acc.single,first.book.metrics) add(acc.best,r.best.book.metrics)
 for _,c in ipairs(r.all) do add(acc.v1,c.book.metrics) add(acc.v0,Cmp.compose(c.W,{v0=true}).metrics) end
 local cf=CF.test(C,r.best,{k=3,creativity=CRE[k],characters=CHR[k]})
 decisive=decisive+cf.decisive tested=tested+#cf.tests
 local b=r.best.book local m=b.metrics
 md[#md+1]=string.format('## %d. %s',i,table.concat(ptext,'; ')..'.')
 md[#md+1]=''
 md[#md+1]=string.format('Герой: %s. Злодей: %s. Карточек: %d. Муза: принято %d из %d прогонов%s. Исход: %s.',b.hero,b.villain,#b.cards,r.accepted,r.attempted,r.reason and (' ('..r.reason..')') or '',r.best.profile)
 md[#md+1]=string.format('Влияние героя %.2f, вес замысла %.2f, сквозная причинность %.2f, окупаемость завязки %.2f.',m.agency,m.relevance,m.spine,m.payoff)
 if #r.alts>0 then local t={} for _,a in ipairs(r.alts) do t[#t+1]=a.profile end md[#md+1]='Другие сильные версии того же замысла: '..table.concat(t,'; ')..'.' end
 md[#md+1]=''
 for a=1,3 do md[#md+1]='**Акт '..a..'.** '..b.synopsis[a] md[#md+1]='' end
 md[#md+1]='**Что было бы без поступка героя** (в книге: '..cf.base..'):'
 if #cf.tests==0 then md[#md+1]='- у героя нет поступков против кого-то, проверять нечего.' end
 for _,t in ipairs(cf.tests) do md[#md+1]=string.format('- т.%d «%s» → %s', t.t, t.text, t.changed and ('**исход другой:** '..t.after) or 'исход тот же') end
 md[#md+1]=''
  -- контроль P0: тот же мир, отбор синопсиса v3 (лучшие карточки) — метрики рядом с хребтом
  local PL=Prose.render(r.best.W,b,{legacy=true})
  local P=Prose.render(r.best.W,b)
  if os.getenv('E4_DEBUG') then for _,x in ipairs(P.metrics.synopsis.itemEx or {}) do print('ВЕЩЬ №'..i..': '..x)
   local eid=tonumber(x:match('^(%d+)')) local it=r.best.W.events[eid].item
   for _,e in ipairs(r.best.W.events) do if e.item==it and e.id<=eid then print('   ',e.id,e.kind,e.routine and 'R' or '',e.text) end end end end
  PM=PM or {old={},new={}}
  for _,pair in ipairs({{PM.old,PL},{PM.new,P}}) do local t,m=pair[1],pair[2].metrics.synopsis
   for k,v in pairs(m) do if type(v)=='number' then t[k]=(t[k] or 0)+v end end t.n=(t.n or 0)+1
   local sn=0 for _,x in ipairs(pair[2].synopsis) do for _ in x:gmatch('[%.!?] ') do sn=sn+1 end sn=sn+1 end t.sent=(t.sent or 0)+sn end
 -- линтер на ходу: причинные связки сверяются с причинами событий (prose.links)
 do local nm={} for _,a in ipairs(r.best.W.agents) do nm[#nm+1]=a.name end
  local cl={} for _,c in ipairs(P.cards) do cl[#cl+1]=c.linked end
  local l1=Prose.lint(table.concat(cl,' '),{names=nm,links=P.links.cards})
  local l2=Prose.lint(table.concat(P.synopsis,' '),{names=nm,links=P.links.synopsis})
  connAll=(connAll or 0)+l1.connChecked+l2.connChecked connBad=(connBad or 0)+l1.connNoCause+l2.connNoCause end
 pr[#pr+1]=string.format('## %d. %s',i,table.concat(ptext,'; ')..'.') pr[#pr+1]=''
 pr[#pr+1]='### Синопсис' pr[#pr+1]=''
 for a=1,3 do pr[#pr+1]='**Акт '..a..'.** '..P.synopsis[a] pr[#pr+1]='' end
 pr[#pr+1]='### Карточки' pr[#pr+1]=''
 for _,c in ipairs(P.cards) do pr[#pr+1]=string.format('%d. **%s** (акт %d). %s',c.n,c.title,c.act,c.linked) end
 pr[#pr+1]=''
 io.write(string.format('%2d  принято %d/%d  влияние %.2f  вес %.2f  решающих %d/%d  %s\n',i,r.accepted,r.attempted,m.agency,m.relevance,cf.decisive,#cf.tests,r.best.profile))
end
local L={string.format('%-28s','')..' '..table.concat((function() local t={} for _,k in ipairs(KEYS) do t[#t+1]=KN[k] end return t end)(),' | ')}
local function row(name,t) local s={} for _,k in ipairs(KEYS) do s[#s+1]=string.format('%.2f',t[k]/t.n) end L[#L+1]=string.format('%-28s',name)..' '..table.concat(s,' | ') end
row('один прогон (Composer v1)',acc.single) row('лучший по Музе',acc.best)
row('все прогоны, Composer v0',acc.v0) row('все прогоны, Composer v1',acc.v1)
L[#L+1]=string.format('проза: причинных связок %d, без причины в событиях %d',connAll or 0,connBad or 0)
L[#L+1]=string.format('контрфакты: поступок героя изменил исход в %d из %d проверок',decisive,tested)
-- метрики синопсиса: отбор v3 (лучшие карточки) против хребта P0 на тех же мирах
if PM then
 local MK={'continuity','itemGaps','closure','motivation','causalCoverage','premisePayoff','redundancy','sent'}
 L[#L+1]='синопсис, отбор v3 → хребет P0 (среднее на книгу):'
 for _,k in ipairs(MK) do L[#L+1]=string.format('  %-15s %.2f → %.2f',k,(PM.old[k] or 0)/PM.old.n,(PM.new[k] or 0)/PM.new.n) end
end
local txt=table.concat(L,'\n') print(txt)
local f=io.open(out..'/summary.txt','w') f:write(txt..'\n') f:close()
md[#md+1]='## Сводка' md[#md+1]='' md[#md+1]='```' md[#md+1]=txt md[#md+1]='```'
local f2=io.open(out..'/knigi-proza.md','w') f2:write(table.concat(pr,'\n')..'\n') f2:close()
f=io.open(out..'/knigi.md','w') f:write(table.concat(md,'\n')..'\n') f:close()
