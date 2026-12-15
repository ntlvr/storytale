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

-- Значимое событие: не переход и не рутина (пустой обыск, «не знает», отказ и т.п. — флаг
-- e.routine ставит e4act/e4sim). Доля значимых — главная метрика сжатого журнала.
local function sig(e) return e.kind~='arrive' and e.kind~='depart' and not e.routine end

-- Итог главной цели по статусу (e4mind goalStep / e4sim M.stats): успех только achieved.
local STATUS={achieved='достигнута',failed='провалена',obsolete='потеряла смысл',abandoned='брошена',active='нет',none='нет'}

-- Журнал мира для чтения человеком.
local function text(W)
 local L={}
 local function p(s) L[#L+1]=s end
 local function nm(a) return a.name..' ('..a.title..')' end
 p('МИР '..W.seed..' · '..W.pack.title..' · карта '..W.N..'×'..W.N..', '..#W.locs..' локаций, '..#W.agents..' персонажей · Креативность '..W.creativity..', Персонажи '..W.characters)
 p('')
 p('ЛОКАЦИИ')
 for _,l in ipairs(W.locs) do local c,r=U.cr(l.cell,W.N) p(string.format('  %-30s %-10s клетка %d,%d',l.nom,l.label,c+1,r+1)) end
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
 -- Сжатый журнал: рутина (переходы, пустые обыски, «не знает», отказы) не печатается строкой,
 -- а копится и выводится одной строкой «… N шагов рутины» перед следующим значимым событием.
 local rout=0
 for _,e in ipairs(W.events) do
  if e.kind~='arrive' and not sig(e) then rout=rout+1
  elseif e.kind~='arrive' then
   if rout>0 then p(string.format('       … %d %s рутины (переходы, пустые обыски, отказы)',rout,rout%10==1 and rout%100~=11 and 'шаг' or ((rout%10>=2 and rout%10<=4 and (rout%100<10 or rout%100>=20)) and 'шага' or 'шагов'))) rout=0 end
   local tg={} for _,t in ipairs(e.tags) do if t~='путь' then tg[#tg+1]=t end end
   p(string.format('т.%03d  %s%s%s',e.t,e.text,e.note and (' ['..e.note..']') or '',#tg>0 and ('  #'..table.concat(tg,' #')) or ''))
  end
 end
 p('')
 p('ИТОГ')
 for _,a in ipairs(W.agents) do
  local g=W.stats.goals[a.id]
  p('  '..nm(a)..': '..(a.alive and (a.jailed and 'в темнице' or (a.wanted and 'в розыске' or 'жив'..U.g(a,'','а'))) or 'мёртв'..U.g(a,'','а'))..', монет '..a.gold..'; цель «'..g.text..'» — '..(STATUS[g.status] or 'нет'))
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
 local d={seed=W.seed,N=W.N,creativity=W.creativity,characters=W.characters,metrics=W.metrics,title=W.pack.title,cells={},locs={},agents={},items={},events={},frames={},contra=W.contra,tags=W.stats.tags}
 for id,c in ipairs(W.map.cells) do d.cells[id]={c.terrain,c.road and 1 or 0,c.loc or 0} end
 for _,l in ipairs(W.locs) do d.locs[l.id]={nom=l.nom,type=l.type,label=l.label,cell=l.cell} end
 for _,a in ipairs(W.agents) do d.agents[a.id]={name=a.name,title=a.title,role=a.role,sex=a.sex,goal=a.goals0,home=a.home,t=a.t,goals={}}
  for _,g in ipairs(a.goals) do table.insert(d.agents[a.id].goals,{text=g.text or g.kind,done=g.status=='achieved',status=g.status or 'active',at=g.doneAt or 0}) end end
 for _,it in ipairs(W.items) do d.items[it.id]={nom=it.nom,kind=it.kind,story=it.story,authentic=it.authentic} end
 for _,e in ipairs(W.events) do d.events[e.id]={e.t,e.kind,e.text,e.note or '',e.tags,e.who or 0,e.whom or 0,e.cause or {},sig(e) and 1 or 0,(function() local t={} for _,c in ipairs(e.cause or {}) do t[#t+1]=e.ctype and e.ctype[c] or 'given' end return t end)()} end
 for i,f in ipairs(W.frames) do
  local fa={} for id,x in ipairs(f.a) do fa[id]=x end
  local fi={} for id,x in ipairs(f.i) do fi[id]=x end
  local fb={} for id,x in ipairs(f.b) do fb[id]=table.concat(x,',') end
  d.frames[i]={fa,fi,fb,f.ev,f.ruler}
 end
 return d
end

-- Навыки автора по миру (итерация 2): чтобы в 20 мирах были все размеры. Креативность (размер
-- карты/локаций) и Персонажи (число и глубина лиц) идут разными циклами, пары не повторяются.
-- opts=nil (режим --check) → оба навыка по 50.
local CRE={10,30,50,70,90} local CHR={50,90,10,70,30}
local function skills(seed) local k=(seed-1)%5+1 local m=math.floor((seed-1)/5)%5
 return {creativity=CRE[k],characters=CHR[(k+m-1)%5+1]} end


-- Метрики мира: доля значимых строк (от всех, кроме прибытий), предательства, плотность значимых
-- по четвертям тактов. Вход: W после симуляции. Выход: {share, betray, q={…4}, sig, all}.
local function metrics(W,ticks)
 -- move — сколько строк журнала занимают уходы в дорогу (depart): их показываем и вторую долю «без переходов».
 local m={sig=0,all=0,move=0,betray=W.stats.tags['предательство'] or 0,q={0,0,0,0}}
 local qn=math.max(1,math.ceil((ticks or 100)/4))
 for _,e in ipairs(W.events) do if e.kind~='arrive' then
  m.all=m.all+1
  if e.kind=='depart' then m.move=m.move+1 end
  if sig(e) then m.sig=m.sig+1 local q=math.min(4,math.floor(math.max(0,e.t-1)/qn)+1) m.q[q]=m.q[q]+1 end
 end end
 m.share=m.all>0 and m.sig/m.all or 0
 return m
end

local function run1(seed,ticks,opts)
 local W=E4.world(seed,nil,opts)
 for _,a in ipairs(W.agents) do a.goals0=a.goals[1] and a.goals[1].text or '' a.gold0=a.gold end
 E4.simulate(W,seed,nil,ticks)
 return W
end

-- Отпечаток одного мира (для проверки детерминизма между процессами, см. --check).
if arg[1]=='--fp' then print(E4.fingerprint(run1(tonumber(arg[2]),100,skills(tonumber(arg[2]))))) os.exit(0) end

if arg[1]=='--check' then
 -- 1) тот же вход → тот же журнал; 2) вмешательство меняет журнал только с такта вмешательства.
 local ok=true
 for seed=1,5 do
  local a,b=E4.fingerprint(run1(seed)),E4.fingerprint(run1(seed))
  if a~=b then ok=false print('НЕ детерминирован: мир '..seed) end
 end
 -- 1б) Между процессами: LuaJIT 2.1 солит хэш строк случайно, и обход pairs() по строковым ключам
 -- в разных запусках идёт в разном порядке. Два отдельных процесса должны дать тот же отпечаток.
 local function fp(seed) local h=io.popen('"'..arg[-1]..'" "'..arg[0]..'" --fp '..seed) local s=h:read('*a') h:close() return s end
 for _,seed in ipairs({2,7,12}) do
  local a,b=fp(seed),fp(seed)
  if a~=b or a=='' then ok=false print('НЕ детерминирован между процессами: мир '..seed) end
 end
 local W1=run1(3)
 local W2=E4.world(3) for _,a in ipairs(W2.agents) do a.goals0='' a.gold0=0 end
 E4.simulate(W2,3,{{t=20,kind='reveal',agent=1,key='goal:2',v=W2.agents[2].goals[1].kind}})
 local same=0
 for i,e in ipairs(W1.events) do local f=W2.events[i] if f and f.text==e.text and e.t<20 then same=same+1 elseif e.t<20 then ok=false print('вмешательство на т.20 изменило прошлое: событие '..i) break end end
 -- 2) E4.2: геометрия не течёт между мирами. Мир 6×6 и мир 9×9, прогнанные «вперемешку» (сначала
 -- построены оба, потом симулируются), дают те же отпечатки, что и поодиночке.
 local A1=E4.world(1,nil,{creativity=10}) local B1=E4.world(5,nil,{creativity=90})
 E4.simulate(A1,1,nil,100) E4.simulate(B1,5,nil,100)
 local A0=E4.world(1,nil,{creativity=10}) E4.simulate(A0,1,nil,100)
 local B0=E4.world(5,nil,{creativity=90}) E4.simulate(B0,5,nil,100)
 if A1.N==B1.N or E4.fingerprint(A1)~=E4.fingerprint(A0) or E4.fingerprint(B1)~=E4.fingerprint(B0) then ok=false print('миры разных размеров влияют друг на друга') end
 -- 3) E4.2: уничтоженный Свиток не засчитывает магу «заполучить Свиток» (ревью Codex 3.1),
 -- уничтоженную Корону нельзя взять (3.2). Вмешательства автора: destroy и приказ order.
 local Wd=E4.world(1) E4.simulate(Wd,1,{{t=1,kind='destroy',item=Wd.byKey.scroll.id}},5)
 local mage=Wd.byRole.mage
 local mg for _,g in ipairs(mage and mage.goals or {}) do if g.main then mg=g end end
 if not mage or not mg or mg.status~='failed' then ok=false print('уничтоженный Свиток: цель мага не провалена (статус '..tostring(mg and mg.status)..')') end
 local Wc=E4.world(1) local who=Wc.byRole.keeper or Wc.agents[5]
 E4.simulate(Wc,1,{{t=1,kind='destroy',item=Wc.byKey.crown.id},{t=1,kind='order',agent=who.id,step={act='take',item=Wc.byKey.crown.id}}},2)
 if Wc.byKey.crown.holder or Wc.byKey.crown.loc then ok=false print('уничтоженную Корону удалось взять') end
 -- 4) Инварианты предметов и целей на 20 мирах (e4sim M.invariants).
 local nv=0 for seed=1,20 do local W=run1(seed,100,skills(seed)) nv=nv+#W.violations if #W.violations>0 and nv==#W.violations then print('нарушение: мир '..seed..': '..W.violations[1]) end end
 if nv>0 then ok=false print('нарушений инвариантов: '..nv) end
 -- 5) E4.3: причинность. Доля значимых событий с причиной и доля кульминаций (цель, ритуал,
 -- коронация, смерть, предательство, отравление, арест), чья цепочка причин доходит до завязки.
 local K={goal=1,rite=1,crown=1,death=1,sellout=1,poison=1,arrest=1}
 local tot,has,cn,croot=0,0,0,0
 for seed=1,20 do local W=run1(seed,100,skills(seed))
  for _,e in ipairs(W.events) do if sig(e) and e.kind~='contra' and e.kind~='start' then
   tot=tot+1 if e.cause then has=has+1 end
   if K[e.kind] then cn=cn+1
    local seen,st,r={}, {e.id},false
    while #st>0 do local x=table.remove(st) if not seen[x] then seen[x]=true if W.events[x].kind=='contra' then r=true end for _,c in ipairs(W.events[x].cause or {}) do st[#st+1]=c end end end
    if r then croot=croot+1 end end end end end
 print(string.format('причины: у %d%% значимых событий; кульминаций до завязки %d%% (%d из %d)',math.floor(has/tot*100+.5),math.floor(croot/cn*100+.5),croot,cn))
 if has/tot<.75 or croot/cn<.8 then ok=false print('причинность ниже порога (75%% событий / 80%% кульминаций)') end
 -- 6) Замысел v0: каждое сочетание ответов × 10 зёрен — обязательные условия выполнены до 1-го такта,
 -- и мир доживает 100 тактов без ошибок и нарушений инвариантов.
 local Pm=require 'sim.e4premise' local Pk=require 'sim.e4fantasy'
 local combos=Pm.all(Pk) local pbad=0
 for _,path in ipairs(combos) do
  local st=Pm.new(Pk) for _,a in ipairs(path) do assert(Pm.answer(st,a)) end
  local C=Pm.compile(st)
  for seed=1,10 do
   local W=E4.world(seed,nil,{premise=C,creativity=CRE[(seed-1)%5+1],characters=CHR[(seed-1)%5+1]})
   local bad=Pm.check(W,C)
   if #bad>0 then pbad=pbad+1 if pbad<=3 then print('замысел '..C.answers..', мир '..seed..': '..bad[1]) end end
   E4.simulate(W,seed,nil,100) if #W.violations>0 then pbad=pbad+1 end
  end
 end
 print('замысел: сочетаний ответов '..#combos..', миров '..(#combos*10)..', нарушений '..pbad)
 if pbad>0 then ok=false end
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
local M4={q={0,0,0,0},sig=0,all=0,move=0,betray=0,bw=0}
for seed=1,n do
 local W=run1(seed,ticks,skills(seed))
 local m=metrics(W,ticks) W.metrics=m
 for k=1,4 do M4.q[k]=M4.q[k]+m.q[k] end M4.sig=M4.sig+m.sig M4.all=M4.all+m.all M4.betray=M4.betray+m.betray M4.move=M4.move+m.move
 if m.betray>0 then M4.bw=M4.bw+1 end
 local f=io.open(string.format('%s/world-%02d.txt',out,seed),'w') f:write(text(W)) f:close()
 all[#all+1]=data(W)
 local row={} for _,t in ipairs(TAGS) do row[#row+1]=string.format('%3d',W.stats.tags[t] or 0) total[t]=(total[t] or 0)+(W.stats.tags[t] or 0) end
 local h=W.agents[1] local v=W.agents[2]
 sum[#sum+1]=string.format('мир %02d кр%2d пс%2d %dx%d %2dл %da | %s | знач %3d%% | четв %s | герой: %s; злодей: %s',seed,W.creativity,W.characters,W.N,W.N,#W.locs,#W.agents,table.concat(row,' '),math.floor(m.share*100+.5),table.concat(m.q,'/'),
  W.stats.goals[1].done and 'цель✓' or (h.alive and (h.jailed and 'темница' or '—') or 'погиб'),
  W.stats.goals[2].done and 'цель✓' or (v.alive and (v.jailed and 'темница' or '—') or 'погиб'))
end
local f=io.open(out..'/worlds.json','w') f:write(J(all)) f:close()
local hdr='        '..table.concat((function() local o={} for _,t in ipairs(TAGS) do o[#o+1]=t:sub(1,6) end return o end)(),' ')
local tot={} for _,t in ipairs(TAGS) do tot[#tot+1]=t..' '..total[t] end
local s=hdr..'\n'..table.concat(sum,'\n')..'\nВСЕГО: '..table.concat(tot,', ')..
 string.format('\nМЕТРИКИ: значимых строк %d%% (%d из %d), без учёта переходов %d%%; предательств %.1f на мир, миров с предательством %d из %d; значимых по четвертям тактов %s',
  math.floor(M4.sig/math.max(1,M4.all)*100+.5),M4.sig,M4.all,math.floor(M4.sig/math.max(1,M4.all-M4.move)*100+.5),M4.betray/n,M4.bw,n,table.concat(M4.q,' / '))
f=io.open(out..'/summary.txt','w') f:write(s) f:close()
print(s)
