-- E4.5 · Стенд «связь судеб»: те же замыслы с героем «спасти сестру» без связи (как в Composer v0)
-- и с каждой из 4 связей (sim/e4fantasy.lua P.premise, вопрос link). Миры, зёрна и навыки одинаковые,
-- отличается только ответ на вопрос о связи — так разница в метриках приписывается именно ему.
--
-- Запуск из корня репо:
--   luajit love/StoryTale/tools/e4/links.lua [зёрен=6] [папка=dist/e4links]
-- Выход: <папка>/summary.txt (средние метрики по видам связи), books.json (все книги со связью,
-- для отбора), book-<связь>-<замысел>-<зерно>.txt. Связи: e4premise.lua, e4compose.lua M.metrics,
-- e4links.lua (что анализатор нашёл в начальном мире).

local here=arg[0]:match('^(.*)/tools/e4/') or '.'
package.path=here..'/room/?.lua;'..package.path
local E4=require 'sim.e4'
local Pm=require 'sim.e4premise'
local Pack=require 'sim.e4fantasy'
local Cmp=require 'sim.e4compose'
local U=require 'sim.e4util'

local seeds=tonumber(arg[1]) or 6
local out=arg[2] or 'dist/e4links'
os.execute('mkdir -p "'..out..'"')

-- Тот же сериализатор, что в compose.lua (ключи по порядку — детерминированный вывод).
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

-- Замыслы с героем cure: все сочетания, затем группируем по «основе» (всё, кроме ответа link).
local bases,seen={}, {}
for _,path in ipairs(Pm.all(Pack)) do
 local hasCure=false for _,a in ipairs(path) do if a=='cure' then hasCure=true end end
 if hasCure then
  local base={} for _,a in ipairs(path) do if a~='rival' and a~='trade' and a~='path' and a~='witness' then base[#base+1]=a end end
  local k=table.concat(base,'+')
  if not seen[k] then seen[k]=true bases[#bases+1]=path end
 end
end

local LINKS={'none','rival','trade','path','witness'}
local NAMES={none='без связи',rival='конкуренция (Эликсир нужен обоим)',trade='сделка (Эликсир у злодея)',path='путь через ресурс злодея',witness='сестра — свидетель'}
local KEYS={'hero','agency','relevance','spine','economy','closure','surprise'}
local KN={hero='участие героя',agency='влияние героя',relevance='вес замысла',spine='сквозная причинность',economy='экономность',closure='завершённость',surprise='неожиданность'}
local CRE={10,30,50,70,90} local CHR={50,90,10,70,30}
local sum,cnt,heroWin,meet={}, {},{},{}
local books={}

-- Встретились ли герой и злодей лично (одно событие с обоими) — грубый признак столкновения линий.
local function met(W)
 local H,V=W.byRole.hero.id,W.byRole.villain.id
 for _,e in ipairs(W.events) do if e.kind~='contra' and ((e.who==H and e.whom==V) or (e.who==V and e.whom==H)) then return true end end
 return false
end

for bi,path in ipairs(bases) do
 for _,lk in ipairs(LINKS) do
  -- ответы основы + (кроме none) ответ link; requires в данных сам выберет текст под злодея
  local st=Pm.new(Pack)
  for _,a in ipairs(path) do
   local isLink=(a=='rival' or a=='trade' or a=='path' or a=='witness')
   if isLink then if lk~='none' then assert(Pm.answer(st,lk)) end
   else
    -- если сейчас спрашивают link, а связь не нужна — подставляем ответ напрямую в условия ниже
    local q=Pm.next(st)
    if q and q.id=='link' then st.answers.link='none' end
    assert(Pm.answer(st,a))
   end
  end
  local C=Pm.compile(st)
  for s=1,seeds do
   local seed=bi*100+s
   local k=(s-1)%5+1
   local W=E4.world(seed,nil,{premise=C,creativity=CRE[k],characters=CHR[(k+bi-1)%5+1]})
   local links={} for _,l in ipairs(W.links or {}) do links[#links+1]=l.kind end
   E4.simulate(W,seed,nil,100)
   local b=Cmp.compose(W)
   sum[lk]=sum[lk] or {} cnt[lk]=(cnt[lk] or 0)+1
   for _,kk in ipairs(KEYS) do sum[lk][kk]=(sum[lk][kk] or 0)+(b.metrics[kk] or 0) end
   local hg for _,g in ipairs(W.byRole.hero.goals) do if g.main then hg=g end end
   if hg and hg.status=='achieved' then heroWin[lk]=(heroWin[lk] or 0)+1 end
   if met(W) then meet[lk]=(meet[lk] or 0)+1 end
   if lk~='none' then
    b.idx=#books+1 b.link=lk b.links=links b.premise=C.answers b.seed=seed
    b.signature=Cmp.signature(b)
    books[#books+1]=b
    local f=io.open(string.format('%s/book-%s-%d-%d.txt',out,lk,bi,s),'w')
    f:write('Замысел: '..C.answers..'\nСвязи в начальном мире: '..table.concat(links,', ')..'\nГерой: '..b.hero..'. Злодей: '..b.villain..'. Карточек: '..#b.cards..'\n\n')
    for a=1,3 do f:write('Акт '..a..'. '..b.synopsis[a]..'\n\n') end
    for _,c in ipairs(b.cards) do f:write(string.format('%02d · акт %d · т.%d · «%s»%s\n    %s\n',c.n,c.act,c.t,c.title,#c.causeCards>0 and ('  ← №'..table.concat(c.causeCards,', №')) or '',c.text)) end
    f:close()
   end
  end
 end
end

local L={}
L[#L+1]=string.format('%-36s','связь')..' n '..table.concat((function() local t={} for _,k in ipairs(KEYS) do t[#t+1]=string.format('%9s',KN[k]:sub(1,16)) end return t end)(),'')..'  победа  встреча'
for _,lk in ipairs(LINKS) do
 local n=cnt[lk] or 0
 local row=string.format('%-36s %d',NAMES[lk],n)
 for _,kk in ipairs(KEYS) do row=row..string.format('%9.2f',n>0 and sum[lk][kk]/n or 0) end
 row=row..string.format('%8.2f%8.2f',(heroWin[lk] or 0)/math.max(1,n),(meet[lk] or 0)/math.max(1,n))
 L[#L+1]=row
end
local txt=table.concat(L,'\n')
print(txt)
local f=io.open(out..'/summary.txt','w') f:write('Колонки: '..table.concat((function() local t={} for _,k in ipairs(KEYS) do t[#t+1]=KN[k] end return t end)(),', ')..', победа героя, личная встреча героя и злодея\n'..txt..'\n') f:close()
f=io.open(out..'/books.json','w') f:write(J(books)) f:close()
