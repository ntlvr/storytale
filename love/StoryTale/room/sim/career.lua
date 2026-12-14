local press=require 'sim.publishing'
local presssave=require 'sim.presssave'
local finish=require 'sim.finish'
local writing=require 'sim.writing'
-- Pure Lua. Calendar ticks have no dependency on rendering or wall time.
local M={limit=60*364,speeds={3,1.2,.4,.1}}
local jobs={{0,0,0},{8,30,-3},{14,55,-1}}
local food={3,8,12}
M.genres={'fantasy','detective','adventure','romance','horror','drama','scifi','dystopia'}
local valid={}
for _,id in ipairs(M.genres) do valid[id]=true end
function M.startSkill(i,crown) return i==crown and 20 or 10 end
function M.new(seed,name,crown,genre)
 crown=crown or 5
 local skills={}
 for i=1,5 do skills[i]=M.startSkill(i,crown) end
 return {day=0,frac=0,money=120,insp=60,str=80,fame=0,job=1,food=2,seed=seed or 1930,
  speed=1,lang=1,skills=skills,name=name,crown=crown,genre=genre,ledger={},debt=0,earned=0,spent=0}
end
function M.inspirationCap(c) return c.inspCap or 87 end
function M.week(c) return math.floor(c.day/7) end
function M.budget(c,w)
 local k=1.02^((w or M.week(c)+1)/52)
 local pay=jobs[c.job][1]*k
 local ink=not w and writing.hours(c)*.3*1.02^(M.week(c)/52) or 0
 local cost=ink+(6+food[c.food])*k+pay*.15
 return {ink=ink,pay=pay,rent=5*k,food=food[c.food]*k,other=k+pay*.15,cost=cost,net=pay-cost,hours=jobs[c.job][2]}
end
local function rand(c)
 c.seed=c.seed*48271%2147483647
 return c.seed/2147483647
end
function M.tick(c)
 if c.day>=M.limit then return 'end' end
 local m=math.floor((M.week(c)%52)/4.34)
 local job=jobs[c.job]
 local used,ink=writing.day(c,rand)
 c.money=c.money-ink c.spent=c.spent+ink
 local delta=3*.8-1+(c.food-2)*2+job[3]+(77-job[2])*.1
 if m<2 or m==11 then delta=delta-2 end
 c.insp=math.min(M.inspirationCap(c),math.max(0,c.insp+delta/7-used*.5-math.max(0,c.insp-60)*.012))
 c.day=c.day+1
 if c.day%7~=0 then return end
 local w=M.week(c)
 local b=M.budget(c,w)
 local k=1.02^(w/52)
 local income,fees=press.tick(c)
 local gift=0
 if c.money+b.net<40*k and rand(c)<.012 then gift=math.floor((10+math.floor(rand(c)*16))*k+.5) end
 c.money=c.money+b.net+gift
 c.earned=c.earned+b.pay+gift
 c.spent=c.spent+b.cost
 c.debt=c.money<0 and c.debt+1 or 0
 local materials=(c.work and c.work.ink or 0)+(c.pendingInk or 0)
 c.pendingInk=0
 if c.work then c.work.ink=0 end
 table.insert(c.ledger,1,{w,b.pay+income,b.cost+materials+fees,gift,c.money})
 c.ledger[9]=nil
 if c.day==M.limit then return 'end' end
 if c.debt==1 then return 'debt' end
 if gift>0 then return 'gift' end
 if c.money>=0 and c.money+b.net<0 then return 'low' end
 return 'week'
end
function M.advance(c,days,callback)
 if c.day>=M.limit then return end
 c.frac=c.frac+days
 while c.frac>=1 do
  c.frac=c.frac-1
  local event=M.tick(c)
  if event and callback and callback(event) or c.day>=M.limit then c.frac=0 break end
 end
end
-- Numeric simulation records and hex-encoded UTF-8 signatures, with a version and checksum. Never execute save data.
local fields={'day','frac','money','insp','str','fame','job','food','seed','speed','lang','debt','earned','spent'}
local function checksum(s)
 local k=1
 for i=1,#s do k=(k*31+s:byte(i))%2147483647 end
 return k
end
function M.encode(c)
 local t={'ST1'}
 if c.name then
  local hex=c.name:gsub('.',function(ch) return string.format('%02x',ch:byte()) end)
  t={'ST2',hex,c.genre,c.crown}
 end
 local function put(v) t[#t+1]=string.format('%.17g',v) end
 for _,k in ipairs(fields) do put(c[k]) end
 for _,v in ipairs(c.skills) do put(v) end
 for _,line in ipairs(c.ledger) do for _,v in ipairs(line) do put(v) end end
 local data=table.concat(t,' ')
 if c.ideas and #c.ideas>0 then
  local snapshots={}
  for i,v in ipairs(c.ideas) do snapshots[i]=v.raw end
  data='ST3 '..data..'\n'..table.concat(snapshots,'\30')
 end
 if c.work then data='ST4 '..data..'\29'..writing.encode(c.work) end
 if c.shelf then data='ST5 '..data..'\27'..finish.encode(c) end
 if c.market then data='ST6 '..data..'\26'..presssave.encode(c) end
 return data..'|'..checksum(data)
end
function M.decode(s)
 local data,sum=(s or ''):match('^(ST[123456] .+)|(%d+)$')
 if not data or checksum(data)~=tonumber(sum) then return end
 local c=M.new()
 local work,shelf,market
 if data:sub(1,3)=='ST6' then
  data,market=data:match('^ST6 (ST5 [^\26]+)\26(.+)$')
  if not data then return end
 end
 if data:sub(1,3)=='ST5' then
  data,shelf=data:match('^ST5 (ST[1234] [^\27]+)\27(.+)$')
  if not data then return end
 end
 if data:sub(1,3)=='ST4' then
  data,work=data:match('^ST4 (ST[123] [^\29]+)\29(.+)$')
  if not data then return end
 end
 if data:sub(1,3)=='ST3' then
  local base,stories=data:match('^ST3 (ST[12] [^\n]+)\n(.+)$')
  if not base then return end
  local ok,list=pcall(require('sim.ideas').restore,stories)
  if not ok then return end
  c.ideas=list data=base
 end
 local records=data:sub(5)
 if data:sub(1,3)=='ST2' then
  local hex,genre,crown,rest=records:match('^(%x+) (%l+) ([1-5]) (.+)$')
  if not valid[genre] or #hex>320 or #hex%2~=0 then return end
  local name=hex:gsub('..',function(pair) return string.char(tonumber(pair,16)) end)
  local len=require('utf8').len(name)
  if not len or len>40 or name:find('%c') or not name:find('%S') then return end
  c.name,c.genre,c.crown=name,genre,tonumber(crown)
  records=rest
 end
 local t={}
 for n in records:gmatch('%S+') do
  local x=tonumber(n)
  if not x or not (math.abs(x)<1e12) then return end
  t[#t+1]=x
 end
 local i=#fields+5
 if #t<i or #t>i+40 or (#t-i)%5~=0 then return end
 for j,k in ipairs(fields) do c[k]=t[j] end
 if not jobs[c.job] or not food[c.food] or not M.speeds[c.speed] or
 (c.lang~=1 and c.lang~=2) or c.day<0 or c.day>M.limit or c.day%1~=0 or c.frac<0 or c.frac>=1 then return end
 for j=1,5 do c.skills[j]=t[#fields+j] end
 while i<#t do c.ledger[#c.ledger+1]={unpack(t,i+1,i+5)} i=i+5 end
 if work and not pcall(writing.restore,c,work) then return end
 if shelf and not pcall(finish.restore,c,shelf) then return end
 if market and not pcall(presssave.restore,c,market) then return end
 return c
end
return M
