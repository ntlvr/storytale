-- Запуск без окна из Campbell: luajit tests/check.lua либо python tools/jit.py.
-- Зёрна 1–300 идут подряд. Бот получает собственный поток случайных чисел.
-- Повтор обходится совсем без бота: только паспорт и записанные команды.
local M=require 'core'
local R=require 'rng'
local P=require 'fantasy.prose'
local Book=require 'book'
local Slots=require 'landscape.slots'

local function input(seed,plot)
 return {genre=P.id,seed=seed,heroes={'knight'},skills={creative=50,cast=55,style=50,talk=50,plot=plot}}
end
local function cmd(s,op,n,k,preview)
 return M.apply(s,{op=op,node=n,kind=k},preview)
end
local function same(a,b)
 if type(a)~=type(b) then return false end
 if type(a)~='table' then return a==b end
 for k,v in pairs(a) do if not same(v,b[k]) then return false end end
 for k in pairs(b) do if a[k]==nil then return false end end
 return true
end

-- Путь к следующему флажку может повторно пройти по знакомой дороге.
-- Отдельно проверяем приход, публикацию события и порядок снятия меток.
local actions={call=true,join=true,deal=true,enter=true,heal=true,rest=true}
local function check(s,flags)
 local result=assert(s.result)
 assert(s.state=='done' and not M.step(s))
 assert(result.score>0 and result.score<=100 and result.score==result.breakdown.total)
 assert(#result.chapters>=2 and same(result.chapters,Book.chapters(P,result.input,result.log)))
 local replay=M.replay(s.input,P,M.copy(s.actions))
 assert(same(result.log,replay.log),'Повтор изменил журнал')
 assert(same(result,replay),'Повтор изменил результат')
 local met,dead,deal,called,victory,loss
 local events,arrivals,towns={},{[s.home]=true},{}
 local marks=0
 for i,e in ipairs(result.log) do
  local a,n=e.action,e.node
  assert(e.id==i and (i==1 or e.cause<i and result.log[e.cause]))
  if a=='arrive' then
   assert(e.first==(not arrivals[n]))
   arrivals[n]=true
  elseif a=='walk' then
   arrivals[n]=true
  elseif a=='town' then
   assert(arrivals[n] and not towns[n] and e.location==s.names[n] and e.location)
   assert(s.board.cells[n].site.kind==e.site and result.log[i-1].hp==e.hp)
   towns[n]=true
  elseif a=='mark' then
   marks=marks+1
   assert(called and e.number==marks and n==flags[marks])
  end
  if actions[a] then
   assert(arrivals[n] and not events[n] and s.consumed[n])
   events[n]=i
  end
  if a=='call' then assert(not called and n==s.call) called=i end
  if a=='join' then assert(not met) met=i end
  if a=='death' then assert(met and not dead) dead=i end
  if a=='cover' then assert(met and not dead) end
  if a=='deal' then deal=i end
  if a=='paid' then assert(deal and e.cause==deal) end
  if a=='heal' and e.heal>0 then assert(e.price and e.heal<=26 and e.hp<=78) end
  if a=='strike' then assert(e.after>=0 and e.damage>=0) end
  if a=='endFight' then
   assert((e.result=='dead')==(e.hp==0))
   if e.boss then assert(called and marks==#flags and n==s.boss) end
   if e.hp==0 then loss=i elseif e.boss then victory=i end
  end
 end
 for n in pairs(s.consumed) do assert(events[n]) end
 for n in pairs(arrivals) do if s.names[n] and n~=s.home then assert(towns[n]) end end
 assert(marks==s.spent and marks+#s.flags==#flags and #flags<=s.limit)
 local prior=0
 for _,c in ipairs(result.chapters) do
  assert(c.refs[1]>prior and #c.text>0 and #c.title>0)
  prior=c.refs[1]
  local last=prior
  for _,id in ipairs(c.refs) do assert(result.log[id]) last=math.max(last,id) end
  if c.text:find('Вера') or c.text:find('Веры') or c.text:find('Вере') or c.text:find('Веру') then assert(met and met<=last) end
  if c.text:find('памятник Вере') then assert(dead and dead<=last) end
  if c.text:find('князь пал') then assert(victory and victory<=last) end
  if c.text:find('без щита') then assert(deal and deal<=last) end
 end
 local finish=result.log[#result.log]
 assert(finish.action=='finish' and prior==finish.id and finish.won==(victory~=nil))
 if victory then
  assert(s.hp>0 and s.at==s.home and result.hero.fate=='home' and not loss)
  assert(same(s.back,Slots.path(s.graph,s.boss,s.home,s.boss)))
 else
  assert(loss and s.hp==0 and result.hero.fate=='dead' and finish.ending=='fallen')
 end
end

-- Двойной заход в тупик. По дороге к зову Эдвин уже видит второй
-- флажок. Он должен сначала побывать в другом месте, вернуться в тупик
-- за меткой, один раз отдохнуть и всё-таки добраться до князя.
local function detour()
 local s=M.new(input(1,90),P)
 local call,inn
 for _,n in ipairs(s.board.slots) do
  if n.depth>=3 and n.parent.buildable then call=n end
  if n.site and n.site.kind=='inn' then inn=n.id end
 end
 local rest=assert(call).parent.id
 assert(cmd(s,'put',call.id,'rescue') and cmd(s,'put',rest,'inn'))
 assert(cmd(s,'flag',assert(inn)) and cmd(s,'flag',rest))
 assert(#s.graph[call.id]==1 and cmd(s,'start'))
 local seen,neutral=0,false
 while s.state~='done' do
  local state=s.state
  assert(s.turn<1800 and M.step(s))
  if state=='walk' then
   if s.at==rest then
    seen=seen+1
    assert((s.consumed[rest] or false)==(s.spent==2))
    assert(not cmd(s,'remove',rest))
   elseif s.at==inn then
    assert(not s.consumed[inn] and not s.places[inn] and s.hp==P.max)
    neutral=true
   end
  end
 end
 assert(seen>=3 and neutral and s.spent==2 and s.consumed[rest])
 check(s,{inn,rest})
end

local kinds={'raid','fire','medic','inn','crypt','ally'}
local function randomPlace(s,id,roll)
 local k=kinds[roll(#kinds)]
 if k=='ally' and not cmd(s,'put',id,k,true) then k=kinds[roll(5)] end
 return k
end

-- Пока герой шагает, часть правок ставим прямо перед ним. Остальные
-- касаются произвольных незаписанных мест. Места под флагами можно
-- менять, но заказ меток сохраняем для независимой сверки по журналу.
local function edit(s,roll)
 local list=s.board.slots
 local start=roll(#list)
 for i=0,#list do
  local n=i==0 and roll(2)==1 and s.board.cells[s.to] or list[(start+i-1)%#list+1]
  local id=n.id
  if n.buildable and not s.visited[id] and id~=s.call then
   local old=s.places[id]
   local op,k='put',randomPlace(s,id,roll)
   if old and roll(3)==1 then
    local marked=false
    for _,v in ipairs(s.flags) do if v==id then marked=true end end
    if not marked then op,k='remove',nil end
   end
   if old~=k then
    local count,rows,target=#s.actions,#s.log,s.to
    local valid=cmd(s,op,id,k,true)
    assert(s.places[id]==old and #s.actions==count and #s.log==rows)
    if valid then
     assert(cmd(s,op,id,k) and s.places[id]==k and s.to==target)
     assert(s.log[#s.log].action=='edit' and #s.actions==count+1)
     return true
    end
   end
  end
 end
 return false
end

local function run(seed)
 -- Все значения Сюжета от 1 до 100 встречаются по три раза.
 local plot=(seed-1)%100+1
 local s=M.new(input(seed,plot),P)
 local roll=R.random(seed,79)
 assert(s.home==s.board.home.id and s.boss==s.board.lair.id)
 assert(not cmd(s,'remove',s.home) and not cmd(s,'remove',s.boss))
 assert(not cmd(s,'start') and not M.ready(s))
 local slots={}
 for i,n in ipairs(s.board.slots) do
  local j=roll(i)
  slots[i]=slots[j] slots[j]=n.id
 end
 assert(cmd(s,'put',slots[1],roll(2)==1 and 'rescue' or 'revenge'))
 for i=2,4+roll(4) do assert(cmd(s,'put',slots[i],randomPlace(s,slots[i],roll))) end
 local flags={}
 local limit=0
 for _,threshold in ipairs{10,30,50,70,90} do if plot>=threshold then limit=limit+1 end end
 assert(s.limit==limit)
 for i=1,limit do
  flags[i]=slots[1+i]
  assert(cmd(s,'flag',flags[i]))
 end
 assert(not cmd(s,'flag',slots[limit+2]) and same(flags,s.flags))
 assert(cmd(s,'start'))
 local changed,edits=false,0
 local attempts=1+roll(4)
 while s.state~='done' do
  -- 1800 шагов с большим запасом покрывают шесть обходов сети,
  -- до девяти дополнительных сцен, бои и обратный путь.
  assert(s.turn<1800,'Путь не завершился')
  assert(s.used<=P.budget and s.spent+#s.flags==limit)
  if s.state=='walk' then
   if edits<attempts and (edits==0 or roll(5)==1) and edit(s,roll) then edits=edits+1 end
   local reached=false
   for _,v in ipairs(s.graph[s.at]) do if v==s.to then reached=true end end
   assert(reached,'Переход без дороги')
   local before=s.trail[math.max(1,#s.trail-1)]
   local count,rows=#s.actions,#s.log
   assert(not cmd(s,'put',s.at,'inn') and not cmd(s,'put',before,'raid'))
   assert(not cmd(s,'remove',before) and not cmd(s,'flag',before))
   assert(#s.actions==count and #s.log==rows)
  elseif s.state=='return' and not changed then
   assert(cmd(s,'ending',nil,P.endings[roll(#P.endings)]))
   changed=true
  end
  assert(M.step(s))
 end
 assert(edits>0 and changed==(s.victory~=nil))
 check(s,flags)
 return s,edits
end

detour()
local won,early,edits,longest=0,0,0,0
for seed=1,300 do
 local ok,s,count=pcall(run,seed)
 if not ok then error('Зерно '..seed..': '..s) end
 if s.victory then won=won+1 elseif s.at~=s.boss then early=early+1 end
 edits=edits+count longest=math.max(longest,s.turn)
end
assert(won>0 and won<300)
print('300 books + 300 replays', 'home',won,'dead before boss',early,'dead at boss',300-won-early,
 'edits on the move',edits,'max steps',longest)
print(jit.version,'OK')
