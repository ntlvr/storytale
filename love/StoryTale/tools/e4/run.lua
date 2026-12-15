-- E4 · Стенд: прогнать N миров, записать журналы (TXT) и данные просмотрщика (JSON).
--
-- Запуск из корня репо (нужен LuaJIT или Lua 5.1):
--   luajit love/StoryTale/tools/e4/run.lua [N=20] [папка=dist/e4] [тактов=100]
--   luajit love/StoryTale/tools/e4/run.lua --check     -- детерминизм и вмешательство
-- Выход: <папка>/world-01.txt … (журнал для чтения), <папка>/worlds.json (для viz/index.html),
--        <папка>/summary.txt (сводка меток по мирам).
--
-- Связи: room/sim/e4.lua (API), формат кадров — room/sim/e4sim.lua M.snapshot.

local here=arg[0]:match('^(.*)/tools/e4/') or '.'
package.path=here..'/room/?.lua;'..package.path
local E4=require 'sim.e4'
local U=require 'sim.e4util'

-- Минимальный JSON-кодировщик (строки, числа, булевы, массивы, словари с отсортированными ключами).
local function J(v)
 local t=type(v)
 if t=='number' then if v%1==0 then return string.format('%d',v) end return string.format('%.3f',v) end
 if t=='boolean' then return v and 'true' or 'false' end
 if t=='string' then return '"'..v:gsub('[%c"\\]',function(c)
   if c=='"' then return '\\"' elseif c=='\\' then return '\\\\' elseif c=='\n' then return '\\n' end
   return string.format('\\u%04x',c:byte()) end)..'"' end
 if t=='nil' then return 'null' end
 if #v>0 or next(v)==nil then local o={} for i=1,#v do o[i]=J(v[i]) end return '['..table.concat(o,',')..']' end
 local o={} for _,k in ipairs(U.keys(v)) do o[#o+1]=J(tostring(k))..':'..J(v[k]) end return '{'..table.concat(o,',')..'}'
end

local TAGS={'интрига','обман','предательство','конфликт','расследование','сделка','финал'}

-- Журнал мира для чтения человеком.
local function text(W)
 local L={}
 local function p(s) L[#L+1]=s end
 local function nm(a) return a.name..' ('..a.title..')' end
 p('МИР '..W.seed..' · '..W.pack.title..' · '..#W.locs..' локаций, '..#W.agents..' персонажей')
 p('')
 p('ЛОКАЦИИ')
 for _,l in ipairs(W.locs) do local c,r=U.cr(l.cell) p(string.format('  %-30s %-10s клетка %d,%d',l.nom,l.label,c+1,r+1)) end
 p('')
 p('ПЕРСОНАЖИ')
 for _,a in ipairs(W.agents) do
  local tr={} for _,k in ipairs({'honesty','greed','courage','loyalty','talk'}) do tr[#tr+1]=({honesty='честн',greed='жадн',courage='смел',loyalty='верн',talk='болтл'})[k]..string.format(' %.1f',a.t[k]) end
  p('  '..nm(a)..' — дом: '..W.locs[a.home].nom..'; цель: '..(a.goals0 or '?')..'; '..table.concat(tr,', ')..'; монет '..a.gold0)
 end
 p('')
 p('ПРОТИВОРЕЧИЯ (посеяны до старта)')
 for _,c in ipairs(W.contra) do p('  • '..c) end
 p('')
 p('ЖУРНАЛ (в [скобках] — то, чего персонажи не знают)')
 local last=-1
 for _,e in ipairs(W.events) do
  if e.kind~='arrive' then
   if e.t~=last then last=e.t end
   local tg={} for _,t in ipairs(e.tags) do if t~='путь' then tg[#tg+1]=t end end
   p(string.format('т.%03d  %s%s%s',e.t,e.text,e.note and (' ['..e.note..']') or '',#tg>0 and ('  #'..table.concat(tg,' #')) or ''))
  end
 end
 p('')
 p('ИТОГ')
 for _,a in ipairs(W.agents) do
  local g=W.stats.goals[a.id]
  p('  '..nm(a)..': '..(a.alive and (a.jailed and 'в темнице' or (a.wanted and 'в розыске' or 'жив'..U.g(a,'','а'))) or 'мёртв'..U.g(a,'','а'))..', монет '..a.gold..'; цель «'..g.text..'» — '..(g.done and 'достигнута' or 'нет'))
 end
 p('')
 p('СУДЬБЫ ПРЕДМЕТОВ')
 for _,it in ipairs(W.items) do p('  '..it.nom..': '..table.concat(it.story,' → ')) end
 p('')
 local tg={} for _,t in ipairs(TAGS) do tg[#tg+1]=t..' '..(W.stats.tags[t] or 0) end
 p('МЕТКИ: '..table.concat(tg,', '))
 return table.concat(L,'\n')
end

-- Данные мира для просмотрщика.
local function data(W)
 local d={seed=W.seed,title=W.pack.title,cells={},locs={},agents={},items={},events={},frames={},contra=W.contra,tags=W.stats.tags}
 for id,c in ipairs(W.map.cells) do d.cells[id]={c.terrain,c.road and 1 or 0,c.loc or 0} end
 for _,l in ipairs(W.locs) do d.locs[l.id]={nom=l.nom,type=l.type,label=l.label,cell=l.cell} end
 for _,a in ipairs(W.agents) do d.agents[a.id]={name=a.name,title=a.title,role=a.role,sex=a.sex,goal=a.goals0,home=a.home,t=a.t,goals={}}
  for _,g in ipairs(a.goals) do table.insert(d.agents[a.id].goals,{text=g.text or g.kind,done=g.done and true or false,at=g.doneAt or 0}) end end
 for _,it in ipairs(W.items) do d.items[it.id]={nom=it.nom,kind=it.kind,story=it.story,authentic=it.authentic} end
 for _,e in ipairs(W.events) do d.events[e.id]={e.t,e.kind,e.text,e.note or '',e.tags,e.who or 0,e.whom or 0,e.cause or {}} end
 for i,f in ipairs(W.frames) do
  local fa={} for id,x in ipairs(f.a) do fa[id]=x end
  local fi={} for id,x in ipairs(f.i) do fi[id]=x end
  local fb={} for id,x in ipairs(f.b) do fb[id]=table.concat(x,',') end
  d.frames[i]={fa,fi,fb,f.ev,f.ruler}
 end
 return d
end

local function run1(seed,ticks)
 local W=E4.world(seed)
 for _,a in ipairs(W.agents) do a.goals0=a.goals[1] and a.goals[1].text or '' a.gold0=a.gold end
 E4.simulate(W,seed,nil,ticks)
 return W
end

if arg[1]=='--check' then
 -- 1) тот же вход → тот же журнал; 2) вмешательство меняет журнал только с такта вмешательства.
 local ok=true
 for seed=1,5 do
  local a,b=E4.fingerprint(run1(seed)),E4.fingerprint(run1(seed))
  if a~=b then ok=false print('НЕ детерминирован: мир '..seed) end
 end
 local W1=run1(3)
 local W2=E4.world(3) for _,a in ipairs(W2.agents) do a.goals0='' a.gold0=0 end
 E4.simulate(W2,3,{{t=20,kind='reveal',agent=1,key='goal:2',v=W2.agents[2].goals[1].kind}})
 local same=0
 for i,e in ipairs(W1.events) do local f=W2.events[i] if f and f.text==e.text and e.t<20 then same=same+1 elseif e.t<20 then ok=false print('вмешательство на т.20 изменило прошлое: событие '..i) break end end
 print('совпало событий до т.20: '..same..'; после: '..(E4.fingerprint(W1)==E4.fingerprint(W2) and 'тоже совпало (вмешательство ни на что не повлияло)' or 'расходится'))
 print(ok and 'E4 OK' or 'E4 FAIL')
 os.exit(ok and 0 or 1)
end

local n=tonumber(arg[1]) or 20
local out=arg[2] or 'dist/e4'
local ticks=tonumber(arg[3]) or 100
os.execute('mkdir -p "'..out..'"')
local all={} local sum={}
local total={}
for seed=1,n do
 local W=run1(seed,ticks)
 local f=io.open(string.format('%s/world-%02d.txt',out,seed),'w') f:write(text(W)) f:close()
 all[#all+1]=data(W)
 local row={} for _,t in ipairs(TAGS) do row[#row+1]=string.format('%3d',W.stats.tags[t] or 0) total[t]=(total[t] or 0)+(W.stats.tags[t] or 0) end
 local h=W.agents[1] local v=W.agents[2]
 sum[#sum+1]=string.format('мир %02d  %s  | событий %4d | герой: %s; злодей: %s',seed,table.concat(row,' '),#W.events,
  W.stats.goals[1].done and 'цель✓' or (h.alive and (h.jailed and 'темница' or '—') or 'погиб'),
  W.stats.goals[2].done and 'цель✓' or (v.alive and (v.jailed and 'темница' or '—') or 'погиб'))
end
local f=io.open(out..'/worlds.json','w') f:write(J(all)) f:close()
local hdr='        '..table.concat((function() local o={} for _,t in ipairs(TAGS) do o[#o+1]=t:sub(1,6) end return o end)(),' ')
local tot={} for _,t in ipairs(TAGS) do tot[#tot+1]=t..' '..total[t] end
local s=hdr..'\n'..table.concat(sum,'\n')..'\nВСЕГО: '..table.concat(tot,', ')
f=io.open(out..'/summary.txt','w') f:write(s) f:close()
print(s)
