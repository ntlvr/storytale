-- E4 · Линтер прозы: прогоняет файл книг (knigi-proza.md, формат tools/e4/muse.lua) через
-- sim/e4prose.lua M.lint и печатает таблицу по книгам: предложений, тавтологий, повторов слова в
-- соседних предложениях, повторов имени подряд, незнакомых имён. Связки без причины по готовому
-- тексту не проверить (нужны причины событий) — их считает muse.lua при сборке (prose.links).
--
-- Запуск из корня репо:
--   luajit love/StoryTale/tools/e4/lint.lua <knigi-proza.md> [ещё файл …]
-- Несколько файлов — сравнение рядом (например, старый компрессор v1 и новый v2).
-- Имена — все имена пакета Фэнтези (e4fantasy P.roles): линтер ищет их в тексте сам.

local here=arg[0]:match('^(.*)/tools/e4/') or '.'
package.path=here..'/room/?.lua;'..package.path
local Prose=require 'sim.e4prose'
local Pack=require 'sim.e4fantasy'

local names={}
for _,r in pairs(Pack.roles) do for _,n in ipairs(r.names or {}) do names[#names+1]=n[1] end end
table.sort(names)

-- Разбор файла: книга = заголовок «## N.»; синопсис = строки «**Акт k.** …»; карточки = «N. **…** (акт k). …».
local function parse(path)
 local books,cur={},nil
 for line in io.lines(path) do
  local n=line:match('^## (%d+)%.')
  if n then cur={n=tonumber(n),syn={},cards={}} books[#books+1]=cur
  elseif cur then
   local a=line:match('^%*%*Акт %d%.%*%* (.*)$')
   if a then cur.syn[#cur.syn+1]=a end
   local c=line:match('^%d+%. %*%*.-%*%* %(акт %d%)%. (.*)$')
   if c then cur.cards[#cur.cards+1]=c end
  end
 end
 return books
end

local KEYS={'sent','tauto','adjWord','adjName','unknown'}
local KN={sent='предл.',tauto='тавтол.',adjWord='повтор слова',adjName='имя подряд',unknown='незнак. имя'}
local function lintBooks(books)
 local rows,tot={}, {syn={},cards={}}
 for _,b in ipairs(books) do
  local rs=Prose.lint(table.concat(b.syn,' '),{names=names})
  -- карточки читаются подряд: знакомство переносится, повтор — внутри карточки и на стыке
  local rc=Prose.lint(table.concat(b.cards,' '),{names=names})
  rows[#rows+1]={n=b.n,syn=rs,cards=rc}
  for _,k in ipairs(KEYS) do tot.syn[k]=(tot.syn[k] or 0)+rs[k] tot.cards[k]=(tot.cards[k] or 0)+rc[k] end
 end
 return rows,tot
end

for i=1,#arg do
 local path=arg[i]
 local rows,tot=lintBooks(parse(path))
 print('== '..path)
 local h={} for _,k in ipairs(KEYS) do h[#h+1]=KN[k] end
 print(string.format('%-6s %-9s %s','книга','текст',table.concat(h,' | ')))
 for _,r in ipairs(rows) do
  for _,part in ipairs({'syn','cards'}) do
   local v={} for _,k in ipairs(KEYS) do v[#v+1]=string.format('%'..#KN[k]..'d',r[part][k]) end
   print(string.format('%-6d %-9s %s',r.n,part=='syn' and 'синопсис' or 'карточки',table.concat(v,' | ')))
  end
 end
 for _,part in ipairs({'syn','cards'}) do
  local v={} for _,k in ipairs(KEYS) do v[#v+1]=string.format('%'..#KN[k]..'d',tot[part][k]) end
  print(string.format('%-6s %-9s %s','ВСЕГО',part=='syn' and 'синопсис' or 'карточки',table.concat(v,' | ')))
 end
 -- Блок 4: одна фраза в разных книгах (PV: «Но тихой жизнь оставалась недолго» стояла в каждой).
 -- Фраза = 5 слов подряд в синопсисе; считаем, в скольких книгах она есть. Фразы с именем
 -- собственным (слово с заглавной не в начале предложения: Свиток Пепла, имена) не считаем — их
 -- повтор задан замыслом, а не слогом. Печатаем число фраз в 3+ книгах и до 6 самых частых.
 do
  local books=parse(path) local inBooks={}
  local LOW={} -- нижний регистр кириллицы по 2 байтам: А..Я → а..я, Ё → ё
  local function low(w) return (w:gsub('\xD0([\x90-\xAF])',function(c) local b=c:byte() if b<0xA0 then return '\xD0'..string.char(b+0x20) end return '\xD1'..string.char(b-0x20) end):gsub('\xD0\x81','\xD1\x91')) end
  for _,bk in ipairs(books) do
   local seen={}
   for sent in table.concat(bk.syn,' '):gmatch('[^%.!?]+') do
    local ws={} local k=0
    for w in sent:gmatch('[\xD0\xD1A-Za-z][\xD0\xD1\x80-\xBFA-Za-z%-]*') do
     k=k+1
     local proper=k>1 and low(w)~=w
     ws[#ws+1]={w=low(w),p=proper}
    end
    for i=1,#ws-4 do
     local ok=true local t={}
     for j=i,i+4 do if ws[j].p then ok=false end t[#t+1]=ws[j].w end
     if ok then local f=table.concat(t,' ') if not seen[f] then seen[f]=true inBooks[f]=(inBooks[f] or 0)+1 end end
    end
   end
  end
  local top={} for f,c in pairs(inBooks) do if c>=3 then top[#top+1]={f,c} end end
  table.sort(top,function(x,y) if x[2]~=y[2] then return x[2]>y[2] end return x[1]<y[1] end)
  print(string.format('одна фраза в разных книгах (5 слов, синопсис, 3+ книг из %d): %d',#books,#top))
  for i=1,math.min(6,#top) do print(string.format('  %d кн.: «%s»',top[i][2],top[i][1])) end
 end
 -- примеры (первые 12) — что именно ловит линтер
 if os.getenv('LINT_EX') then
  for _,b in ipairs(parse(path)) do local r=Prose.lint(table.concat(b.syn,' '),{names=names})
   for j=1,math.min(4,#r.ex) do print('  №'..b.n..' '..r.ex[j]) end end
 end
end
