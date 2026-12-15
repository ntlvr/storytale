-- E4 · Стенд Composer v0: N книг (замысел → мир → симуляция → карточки → синопсис).
--
-- Запуск из корня репо:
--   luajit love/StoryTale/tools/e4/compose.lua [N=20] [папка=dist/e4books]
-- Выход: <папка>/book-NN.txt (замысел, карточки с причинами, синопсис), books.json (всё для
-- сравнения и будущего экрана), metrics.txt (8 свойств PV по книгам и средние).
-- Замысел: сочетания ответов перебираются по кругу (sim/e4premise.lua M.all), навыки — как в run.lua.
-- Связи: room/sim/e4compose.lua (сборка книги), e4premise.lua, e4.lua; сравнение с E3 — compare.py.

local here=arg[0]:match('^(.*)/tools/e4/') or '.'
package.path=here..'/room/?.lua;'..package.path
local E4=require 'sim.e4'
local Pm=require 'sim.e4premise'
local Pack=require 'sim.e4fantasy'
local Cmp=require 'sim.e4compose'
local U=require 'sim.e4util'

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

local CRE={10,30,50,70,90} local CHR={50,90,10,70,30}
local n=tonumber(arg[1]) or 20
local out=arg[2] or 'dist/e4books'
os.execute('mkdir -p "'..out..'"')
local combos=Pm.all(Pack)
local books={}
local KEYS={'causal','progress','surprise','coherence','escalation','economy','closure','hero','agency','relevance','spine'}
local NAMES={causal='причинность',progress='прогрессия',surprise='неожиданность',coherence='связность',
 escalation='эскалация',economy='экономность',closure='завершённость',
 hero='участие героя',agency='влияние героя',relevance='вес замысла',spine='сквозная причинность'}
local sum={} for _,k in ipairs(KEYS) do sum[k]=0 end
local rows={}

-- Книга одним текстом для чтения PV.
local function text(W,b)
 local L={}
 local function p(s) L[#L+1]=s end
 p(string.format('КНИГА %02d · мир %d · Креативность %d, Персонажи %d',b.idx,W.seed,W.creativity,W.characters))
 p('Замысел: '..(b.premiseText or '—'))
 p('Герой: '..b.hero..'. Злодей: '..b.villain..'. Событий в истории: '..b.storyEvents..' из '..#W.events..', карточек: '..#b.cards)
 p('')
 p('СИНОПСИС')
 for a=1,3 do p('Акт '..a..'. '..b.synopsis[a]) p('') end
 p('КАРТОЧКИ')
 for _,c in ipairs(b.cards) do
  p(string.format('%02d · акт %d · т.%d · %s · «%s»%s',c.n,c.act,c.t,c.type,c.title,#c.causeCards>0 and ('  ← №'..table.concat(c.causeCards,', №')) or ''))
  p('    '..c.text)
  p('    события: '..table.concat(c.eventIds,', '))
 end
 p('')
 local m=b.metrics local s={} for _,k in ipairs(KEYS) do s[#s+1]=NAMES[k]..' '..string.format('%.2f',m[k]) end
 p('МЕТРИКИ: '..table.concat(s,', '))
 return table.concat(L,'\n')
end

for i=1,n do
 local path=combos[(i-1)%#combos+1]
 local st=Pm.new(Pack) for _,a in ipairs(path) do assert(Pm.answer(st,a)) end
 -- текст замысла: «вопрос — ответ» по порядку
 local ptext={}
 do local s2=Pm.new(Pack)
  for _,a in ipairs(path) do local q=Pm.next(s2) for _,o in ipairs(q.options) do if o.id==a then ptext[#ptext+1]=q.ask:gsub('…$','')..' '..o.text end end Pm.answer(s2,a) end end
 local C=Pm.compile(st)
 local k=(i-1)%5+1 local m=math.floor((i-1)/5)%5
 local W=E4.world(i,nil,{premise=C,creativity=CRE[k],characters=CHR[(k+m-1)%5+1]})
 E4.simulate(W,i,nil,100)
 local b=Cmp.compose(W)
 b.idx=i b.premiseText=table.concat(ptext,'; ')..'.'
 b.signature=Cmp.signature(b)
 local f=io.open(string.format('%s/book-%02d.txt',out,i),'w') f:write(text(W,b)) f:close()
 books[#books+1]=b
 for _,kk in ipairs(KEYS) do sum[kk]=sum[kk]+b.metrics[kk] end
 local s={} for _,kk in ipairs(KEYS) do s[#s+1]=string.format('%.2f',b.metrics[kk]) end
 rows[#rows+1]=string.format('книга %02d  карточек %2d  %s',i,#b.cards,table.concat(s,'  '))
end
local f=io.open(out..'/books.json','w') f:write(J(books)) f:close()
local hdr={} for _,k in ipairs(KEYS) do hdr[#hdr+1]=NAMES[k]:sub(1,10) end
local avg={} for _,k in ipairs(KEYS) do avg[#avg+1]=NAMES[k]..' '..string.format('%.2f',sum[k]/n) end
local s='                    '..table.concat(hdr,' ')..'\n'..table.concat(rows,'\n')..'\nСРЕДНЕЕ: '..table.concat(avg,', ')
f=io.open(out..'/metrics.txt','w') f:write(s) f:close()
print(s)
