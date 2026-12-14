local W=require 'sim.writing'
local Q=require 'sim.quality'
local F={}
local weights={{.3,.2,.2,.1,.2},{.15,.35,.15,.25,.1}}
F.weights=weights
local names={'Мусорная','Банальная','Обычная','Необычная','Редкая','Эпическая','Легендарная','Уникальная','Шедевральная'}
local genres={'fantasy','detective'}
local beats={
 {'Тихая деревня','Зов в дорогу','Старый наставник','Переправа через реку','Засада в лесу','Трактир на перепутье','Предательство спутника','Руины храма','Карта с пометкой','Разговор у костра','Логово чудовища','Потерянный меч','Клятва на крови','Падение крепости','Тайна колдуньи','Дуэль на мосту','Разбитое знамя','Цена победы'},
 {'Тело в порту','Звонок в полночь','Улика в пепельнице','Допрос свидетеля','Погоня под дождём','Ложное алиби','Крот в участке','Подкуп','Шантаж','Записка в шляпе','Ночной клуб','Сгоревший архив','Второе убийство','Выстрел в переулке','Пустой сейф','Встреча на пирсе','Фальшивый паспорт','Признание'}
}
function F.rank(l,r)
 local avg=(l+r)/2
 if l>=95 and r>=90 then return 8 end
 if avg>=86 and math.min(l,r)>=82 then return 7 end
 local rank=0
 for i,v in ipairs({33,45,56,65,73,80}) do if avg>=v then rank=i end end
 return rank
end
function F.preview(c)
 local b=c.work
 local seed=c.seed
 local function rand()
  seed=seed*48271%2147483647
  return seed/2147483647
 end
 local cards={}
 local unfinished=0
 for i,k in ipairs(b.cards) do
  local x={pts={},tier=k.tier,dil=k.dil}
  for _,name in ipairs(W.keys) do x.pts[name]=k.pts[name] end
  if not k.done then unfinished=unfinished+1 W.lower(x,2) end
  for j,name in ipairs(W.keys) do x.pts[j]=x.pts[name] end
  cards[i]=x
 end
 local fx=W.effects(b)
 fx.mul=1 fx.roll1=rand()*6-3 fx.roll2=rand()*6-3
 local q=Q.evaluate(cards,weights[b.genre],fx)
 if b.score then
  q.story=b.score.total
  q.lit=math.floor(q.lit*(1-b.score.penalty)+.5)
 end
 q.rank=F.rank(q.lit,q.read)
 q.rarity=names[q.rank+1] q.unfinished=unfinished
 local adj=q.rarity:gsub('ая$',b.genre==1 and 'ое' or 'ый'):gsub('кый$','кий')
 local hero=b.hero:match('^[^,]+')
 local beat=beats[b.genre][1+math.floor(rand()*#beats[b.genre])]
 if c.skills[5]>=50 then beat=beat..' — '..(b.syn[2]:match('^%S+ %S+ %S+') or hero)..'…' end
 local villains={wizard='Морвен',darkknight='Чёрный Ульрих',orc='Гроннак',widow='вдова Эленор Блэк',banker='банкир Хольт',professor='профессор Кесслер'}
 local villain=b.enemy or villains[b.log:match('"villain":"([%w_]+)"')] or 'тайный противник'
 local utf8=require 'utf8'
 local initial=utf8.codepoint(hero)
 if initial>=1072 and initial<=1103 then hero=utf8.char(initial-32)..hero:sub(3) end
 q.titles={adj..(b.genre==1 and ' приключение' or ' детектив')..': '..hero,beat,hero..' и '..villain}
 q.seed=seed
 return q
end
local function archive(c,b,q)
 c.shelf=c.shelf or {}
 c.gxp=c.gxp or {}
 local g=genres[b.genre]
 c.gxp[g]=(c.gxp[g] or 0)+1
 b.result=q b.title=q.title
 table.insert(c.shelf,b)
end
function F.ship(c,j)
 if not c.work or not j or j<1 or j>3 then return false end
 local b=c.work
 local q=F.preview(c)
 q.title=q.titles[j] q.day=c.day
 c.seed=q.seed
 if q.unfinished>0 then
  for _,k in ipairs(b.cards) do if not k.done then W.lower(k,2) end end
 end
 c.pendingInk=(c.pendingInk or 0)+b.ink b.ink=0
 b.rq={} b.rqh=0
 c.lastGenre=b.lastGenre
 archive(c,b,q)
 c.work=nil
 return true
end
function F.encode(c)
 local out={string.format('%d %.17g',c.lastGenre,c.pendingInk or 0)}
 for _,b in ipairs(c.shelf) do
  local q=b.result
  out[#out+1]=table.concat({q.day,q.lit,q.read,q.match,q.seam,q.unfinished,q.title},'\t')..'\n'..W.encode(b)
 end
 return table.concat(out,'\28')
end
function F.restore(c,s)
 local g,ink,rest=s:match('^([12]) ([^\28]+)\28(.+)$')
 c.lastGenre=assert(tonumber(g)) c.pendingInk=assert(tonumber(ink))
 assert(c.pendingInk>=0 and c.pendingInk<1e6)
 local work=c.work
 for data in rest:gmatch('[^\28]+') do
  local day,l,r,m,seam,u,title,raw=data:match('^(%d+)\t(%d+)\t(%d+)\t(%d+)\t(%d+)\t(%d+)\t([^\n]+)\n(.+)$')
  W.restore(c,raw)
  local q={day=tonumber(day),lit=tonumber(l),read=tonumber(r),match=tonumber(m),seam=tonumber(seam),unfinished=tonumber(u),title=title}
  q.story=c.work.score and c.work.score.total
  assert(q.day<=c.day and q.unfinished<=#c.work.cards)
  q.rank=F.rank(q.lit,q.read) q.rarity=names[q.rank+1]
  archive(c,c.work,q)
 end
 c.work=work
 assert(c.shelf)
end
return F
