local M={skills={cre='Креативность',plot='Сюжет',char='Персонажи',dia='Диалоги',sty='Стиль'}}
local utf8=require 'utf8'
local function split(line)
 local row={}
 for v in (line..'\t'):gmatch('([^\t]*)\t') do row[#row+1]=v end
 return row
end
local function parse(raw)
 if raw:sub(1,3)=='E3|' then return require('sim.e3').restore(raw) end
 assert(utf8.len(raw) and #raw<2000000)
 local item={raw=raw,options={},path={},syn={},cards={},picks={}}
 for line in raw:gmatch('[^\n]+') do
  local a=split(line)
  if a[1]=='I' then
   item.args={}
   for i=2,7 do item.args[i-1]=assert(tonumber(a[i])) end
   assert((a[2]=='1' or a[2]=='2') and (#a==11))
   item.genre=tonumber(a[2])
   item.hero,item.intro,item.ending=a[9],a[10],a[11]
   if a[8]~='-' then
    assert(a[8]:match('^[012]+$') and #a[8]<=3)
    for x in a[8]:gmatch('.') do table.insert(item.args,tonumber(x)) end
   end
  elseif a[1]=='B' then
   assert(#a==7 and a[2]=='99')
   item.modern=true
   for i=2,7 do table.insert(item.args,6+i-1,(assert(tonumber(a[i])))) end
  elseif a[1]=='J' then
   local c=assert(item.cards[tonumber(a[2])])
   c.action=a[3]
   c.offerSlot=tonumber(a[4])
  elseif a[1]=='A' then
   local c=assert(item.cards[tonumber(a[2])])
   assert(c.action and c.action~=a[3] and #a==6)
   c.alts=c.alts or {}
   for _,o in ipairs(c.alts) do assert(o.action~=a[3]) end
   table.insert(c.alts,{action=a[3],skill=a[4]~='-' and a[4] or nil,tier=tonumber(a[5]),label=a[6]})
  elseif a[1]=='V' then item.linear=true
  -- Y (14.12.2026): предложение синопсиса для основной карточки № a[2] (tools/e2adapter.js). У старых записей нет —
  --   тогда story_stage.lua показывает текст события c.txt.
  elseif a[1]=='Y' then
   assert(#a==3 and tonumber(a[2]))
   local c=item.cards[tonumber(a[2])]
   if c then c.syn=a[3] end   -- без карточки (урезанная старая запись) строку просто пропускаем
  -- W (14.12.2026): как появилась основная карточка № a[2] — tools/e2adapter.js, блок «W/R».
  --   takt — такт E2 (0..14), who — кто сделал её событие ('герой','злодей','автор','мир','бой'; nil у связки),
  --   ok — удалось ли, coin — «по счастливой случайности», chain — на причинной цепи к финалу (только у готовой идеи).
  --   Рисует story_stage.lua: порядок появления (по такту) и подпись «как появилась».
  elseif a[1]=='W' then
   assert(#a==7 and tonumber(a[2]) and tonumber(a[3]))
   local c=item.cards[tonumber(a[2])]
   if c then
    c.takt=tonumber(a[3]) c.who=a[4]~='-' and a[4] or nil
    c.ok=a[5]=='1' c.coin=a[6]=='1' c.chain=a[7]=='1'
   end
  -- R (14.12.2026): причинная нитка «карточка a[3] → карточка a[2]», a[4] — переданные факты ('-' — без названия).
  --   Источник — src событий E2 (см. tools/e2adapter.js «W/R»). Список v.links рисует story_stage.lua.
  elseif a[1]=='R' then
   assert(#a==4 and tonumber(a[2]) and tonumber(a[3]))
   item.links=item.links or {}
   table.insert(item.links,{to=tonumber(a[2]),from=tonumber(a[3]),facts=a[4]~='-' and a[4] or nil})
  elseif a[1]=='D' then
   assert(#a==4 and M.skills[a[3]] and a[4]:match('^[0-8]$'))
   table.insert(item.picks,{name=a[2],skill=a[3],tier=tonumber(a[4])})
  elseif a[1]=='F' then
   item.title,item.rar,item.rarity=a[2],tonumber(a[3]),a[4]
  elseif a[1]=='N' or a[1]=='G' then
   local key=a[1]=='N' and 'nodes' or 'past'
   item[key]=item[key] or {}
   local nodes=item[key]
   local n={id=tonumber(a[2])+1,parents={},kids={},route=a[4]=='1',kind=a[5],card=tonumber(a[6]),title=a[7],body=a[8]}
   assert(n.id==#nodes+1 and #a==8)
   for x in a[3]:gmatch('%d+') do
    local parent=assert(nodes[tonumber(x)+1])
    table.insert(n.parents,parent.id)
    table.insert(parent.kids,n.id)
   end
   nodes[n.id]=n
  elseif a[1]=='T' then
   item.fragments=item.fragments or {}
   table.insert(item.fragments,{act=tonumber(a[2])+1,id=tonumber(a[3])+1,body=a[4]})
  elseif a[1]=='K' then
   local tier=tonumber(a[4])
   assert(#a==9 and M.skills[a[3]] and tier>=0 and tier<=8)
   table.insert(item.cards,{name=a[2],skill=a[3],tier=tier,tier0=tier,src=a[5],act=tonumber(a[6]),choice=tonumber(a[7]),event=tonumber(a[8]),txt=a[9],
    prog=0,pts={cre=0,plot=0,char=0,dia=0,sty=0},done=false})
  elseif a[1]=='O' then
   assert(a[2]:match('^[012]$') and ((not item.modern and #a==6) or (item.modern and #a==8 and M.skills[a[7]] and a[8]:match('^[0-8]$'))))
   table.insert(item.options,{index=tonumber(a[2]),id=a[3],name=item.modern and a[4] or "Сцена",label=a[5],action=a[6],skill=a[7],tier=tonumber(a[8])})
  elseif a[1]=='P' then
   assert(#a==7)
   table.insert(item.path,{action=a[3],event=a[4],ok=a[5]=='1',label=a[6],text=a[7]})
  elseif a[1]=='S' then assert(#a==3) table.insert(item.syn,a[3])
  elseif a[1]=='C' then assert(#a==4) table.insert(item.picks,{legacy=a[3],name='Сцена'})
  elseif a[1]=='L' then item.log=assert(a[2])
  else error('E2 record') end
 end
 assert(item.log and  #item.args==(item.modern and 12 or 6)+#item.path and #item.picks==#item.path)
 assert((#item.path==3 and #item.syn==3 and #item.options==0) or (#item.path<3 and #item.options>=2 and #item.options<=3))
 if item.linear then
  local acts=#item.path
  assert(#item.cards>=acts*5 and #item.cards<=(acts==3 and 20 or acts*5))
  for j=1,acts*5 do
   local c=item.cards[j]
   assert(c.act==math.ceil(j/5) and c.choice==(j%5==1 and c.act or 0))
  end
 end
 if item.modern and #item.path==3 then
  assert(item.title and item.rar and #item.cards>=14 and #item.cards<=20)
  local seen={}
  for _,c in ipairs(item.cards) do
   if c.choice>0 then
    local p=item.picks[c.choice]
    assert(not seen[c.choice] and p.skill==c.skill and p.tier==c.tier and c.event==tonumber(item.path[c.choice].event))
    seen[c.choice]=true
   end
  end
  if item.nodes then
   assert(item.fragments and #item.fragments>0)
   for _,n in ipairs(item.nodes) do assert(n.card==0 or item.cards[n.card]) end
   for _,f in ipairs(item.fragments) do assert(f.id==0 or item.nodes[f.id]) end
  end
  assert(seen[1] and seen[2] and seen[3])
 end
 return item
end
function M.new(c,g,seed)
 assert(g==1 or g==2)
 local s=c.skills
 return require('sim.e3').new({g,seed or love.math.random(1,2000000000),s[1],s[2],s[3],c.insp,99,s[4],s[5],(c.gxp or {})[require('sim.career').genres[g]] or 0,c.note or 0,c.job=='arch' and 1 or 0})
end
function M.legacy(c,g,seed)
 assert(g==1 or g==2,'Missing E2 pack')
 local engine=require 'sim.chakra'
 return parse(engine({g,seed or love.math.random(1,2000000000),c.skills[1],c.skills[2],c.skills[3],c.insp,99,c.skills[4],c.skills[5],(c.gxp or {})[require('sim.career').genres[g]] or 0,c.note or 0,c.job=='arch' and 1 or 0}))
end
function M.choose(item,k)
 if item.e3 then return require('sim.e3').choose(item,k) end
 local o=assert(item.options[k])
 local args={unpack(item.args)}
 table.insert(args,o.index)
 local raw=require('sim.chakra')(args)
 local nextItem=parse(raw)
 if item.linear then
  for i,prev in ipairs(item.cards) do
   local c=nextItem.cards[i]
   assert(prev.skill==c.skill and prev.tier==c.tier and prev.txt==c.txt and prev.event==c.event,'Changed earlier card')
  end
 end
 local chosen=nextItem.picks[#nextItem.picks]
 if o.skill then assert(o.skill==chosen.skill and o.tier==chosen.tier) end
 assert(nextItem.hero==item.hero and nextItem.intro==item.intro,'E2 start changed')
 for i,v in ipairs(item.path) do
  local w=nextItem.path[i]
  assert(w.action==v.action and w.event==v.event and w.ok==v.ok and w.text==v.text,'E2 history changed')
 end
 assert(nextItem.path[#nextItem.path].action==o.action,'E2 option changed')
 return nextItem
end
function M.restore(data)
 local list={}
 for raw in (data..'\30'):gmatch('([^\30]+)\30') do list[#list+1]=parse(raw) end
 assert(#list>0)
 return list
end
return M
