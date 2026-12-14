-- Base writing rules from economy3. No equipment, talent tree or staff yet.
local data=require 'sim.authorcards'
local M={by={},keys={'cre','plot','char','dia','sty'}}
local ix={}
for i,k in ipairs(M.keys) do ix[k]=i end
for _,a in ipairs(data.cards) do M.by[a.id]=a end
local function contains(t,v)
 for _,x in ipairs(t) do if x==v then return true end end
end
function M.available(c,a)
 local s=a.src
 return s.start or (s.skill and c.skills[ix[s.skill]]>=10*s.lv) or (c.acards and c.acards[a.id])
end
function M.act(b,i) if (b.e3 or b.linear) and b.cards[i] then return b.cards[i].act end return math.min(3,1+math.floor((i-1)*3/#b.cards)) end
function M.locked(b,j)
 for i,k in ipairs(b.cards) do if k.done and M.act(b,i)==j then return true end end
 return false
end
function M.choices(c,j)
 local t={}
 for _,a in ipairs(data.cards) do
  local used=false
  for i=1,3 do if i~=j and c.work.ac[i]==a.id then used=true end end
  if not used and M.available(c,a) then t[#t+1]=a end
 end
 return t
end
function M.put(c,j,id)
 local b=c.work
 if not b or not j or j<1 or j>3 or j%1~=0 or M.locked(b,j) then return false end
 if id and not contains(M.choices(c,j),M.by[id]) then return false end
 b.ac[j]=id
 return true
end
local function genre(b) return b.genre==1 and 'Фэнтези' or 'Детектив' end
function M.fit(b,j,a)
 return (a.act==0 and 1 or a.act==j and 1.3 or .6)*( (#a.genres==0 or contains(a.genres,genre(b))) and 1 or .5)
end
function M.effects(b)
 local tags,out={}, {lit=0,read=0,combos={}}
 local function add(e,m)
  for _,k in ipairs({'lit','read'}) do out[k]=out[k]+m*(e[k] or 0) end
 end
 for j=1,3 do
  local a=M.by[b.ac[j]]
  if a then
   add(a.e,M.fit(b,j,a))
   for _,t in ipairs(a.tags) do tags[t]=true end
  end
 end
 for i,v in ipairs(data.combos) do
  local ok=not v.g or v.g==genre(b)
  for _,t in ipairs(v.tags) do if not tags[t] then ok=false end end
  if ok then out.combos[#out.combos+1]={v=v,i=i} end
 end
 table.sort(out.combos,function(x,y)
  local a,d=x.v,y.v
  if #a.tags~=#d.tags then return #a.tags>#d.tags end
  if (not a.g)~=(not d.g) then return not not a.g end
  return x.i<y.i
 end)
 local t={}
 for i=1,math.min(2,#out.combos) do t[i]=out.combos[i].v add(t[i].e,1) end
 out.combos=t
 return out
end
function M.take(c,index)
 local b=(c.ideas or {})[index]
 if c.work or not b or #b.cards==0 or #b.path~=3 then return false end
 c.work=table.remove(c.ideas,index)
 b.ac={} b.hours=10 b.dil=50 b.started=c.day b.ink=0 b.xp={0,0,0,0,0}
 b.rq={} b.rqh=0
 b.phase='work' b.paused=false b.lastGenre=c.lastGenre or (index==1 and b or c.ideas[1]).genre
 return true
end
function M.current(b)
 for i,k in ipairs(b.cards) do if not k.done then return i,k end end
 return #b.cards+1
end
function M.hours(c)
 local b=c.work
 if not b or b.paused or (b.phase~='work' and #b.rq==0) or c.money<=0 then return 0 end
 return math.min(b.hours,77-({0,30,55})[c.job])
end
function M.sum(k)
 local s=0
 for _,key in ipairs(M.keys) do s=s+k.pts[key] end
 return s
end
local function fill(c,k,frac,e,m)
 local d=c.work.dil
 local w,total={},0
 for i,key in ipairs(M.keys) do
  local bonus=(e.pts and e.pts[key] or 0)*m
  w[key]=c.skills[i]/10*(key==k.skill and 6 or 1)*(1+bonus/100)
  total=total+w[key]
 end
 local pb=(e.pts and e.pts[k.skill] or 0)*m
 local room=(12+11*k.tier)*(.7+.0065*d)*(1+pb/200)-M.sum(k)
 if room<=0 then return end
 local add=math.min(room,total*frac*(.8+.3*math.sqrt(c.insp/100))*(.5+d/100))
 for _,key in ipairs(M.keys) do k.pts[key]=k.pts[key]+add*w[key]/total end
end
function M.odds(c,k)
 local s=math.floor(c.skills[ix[k.skill]]/10)
 return ({15,10,5})[s] or 0,math.min(30,math.max(0,s-6)*5)
end
function M.queue(b,i)
 local k=b.cards[i]
 if b.phase~='rewrite' or not k or k.rw or contains(b.rq,i) then return false end
 table.insert(b.rq,i)
 return true
end
function M.lower(k,n)
 k.tier=math.max(0,k.tier-n)
 local scale=math.min(1,(12+11*k.tier)/math.max(1,M.sum(k)))
 for _,name in ipairs(M.keys) do k.pts[name]=k.pts[name]*scale end
end
local function revise(c,left,random)
 local b=c.work
 while left>.001 and #b.rq>0 do
  local i=b.rq[1]
  local k=b.cards[i]
  local use=math.min(left,10-b.rqh)
  local key=ix[k.skill]
  b.xp[key]=b.xp[key]+use*1.5*.35*(c.crown and (c.crown==key and 1.6 or .8) or 1)
  b.rqh=b.rqh+use left=left-use
  if b.rqh>=9.999 then
   table.remove(b.rq,1) b.rqh=0
   local down,up=M.odds(c,k)
   local x=random(c)*100
   k.rw='same'
   if x<down and k.tier>0 then M.lower(k,1) k.rw='down'
   elseif x>=down and x<down+up and k.tier<8 then
    local j=M.act(b,i)
    local a=M.by[b.ac[j]]
    k.tier=k.tier+1 k.rw='up'
    fill(c,k,1,a and a.e or {},a and M.fit(b,j,a) or 1)
   end
  end
 end
 return left
end
function M.day(c,random)
 local b=c.work
 local hours=M.hours(c)/7
 if hours<=0 then return 0,0 end
 local speed=.25+1.05*math.sqrt(c.insp/100)
 local left=hours*speed
 if b.phase=='rewrite' then left=revise(c,left,random) end
 while left>.001 and b.phase=='work' do
  local i,k=M.current(b)
  if not k then break end
  local j=M.act(b,i)
  local a=M.by[b.ac[j]]
  local e,m=a and a.e or {},a and M.fit(b,j,a) or 1
  local d=b.dil
  local t=d<=50 and .3+.7*(d/50)^1.3 or 1+3*((d-50)/50)^2
  local key=ix[k.skill]
  local s=c.skills[key]/10
  local need=30*(s<=5 and 2-(s-1)*.25 or 1-(s-5)*.1)*t/math.max(.3,1+(e.spd or 0)*m/100)
  local use=math.min(left,(1-k.prog)*need)
  local frac=use/need
  k.prog=k.prog+frac
  fill(c,k,frac,e,m)
  b.xp[key]=b.xp[key]+use*.35*(c.crown and (c.crown==key and 1.6 or .8) or 1)
  left=left-use
  if k.prog>=.9999 then
   k.prog=1 k.done=true k.dil=d
   if d<35 and k.tier>0 and random(c)*100<(35-d)*.75 then
    M.lower(k,1)
   end
   local chance=math.max(0,s-6)*5+math.max(0,(c.insp-100)/10)+math.max(0,(d-50)*.4)+(e.tier or 0)*m
   if chance>0 and random(c)*100<chance and k.tier<8 then k.tier=k.tier+1 end
   if i==#b.cards then b.phase='rewrite' break end
  end
 end
 local actual=hours-left/speed
 local ink=actual*.3*1.02^(math.floor(c.day/7)/52)
 b.ink=b.ink+ink
 return actual,ink
end
-- The frozen idea stays byte-identical. Only mutable manuscript state is stored separately.
function M.encode(b)
 local t={b.started,b.hours,b.dil,b.paused and 1 or 0,b.ink,b.lastGenre}
 for j=1,3 do t[#t+1]=b.ac[j] or '-' end
 for _,x in ipairs(b.xp) do t[#t+1]=x end
 for _,k in ipairs(b.cards) do
  t[#t+1]=k.prog t[#t+1]=k.tier t[#t+1]=k.dil or -1
  for _,name in ipairs(M.keys) do t[#t+1]=k.pts[name] end
 end
 if b.phase=='rewrite' then
  t[#t+1]='R' t[#t+1]=b.rqh
  for _,k in ipairs(b.cards) do t[#t+1]=k.rw or '-' end
  for _,id in ipairs(b.rq) do t[#t+1]=id end
 end
 for i,x in ipairs(t) do if type(x)=='number' then t[i]=string.format('%.17g',x) end end
 return table.concat(t,' ')..'\n'..b.raw
end
function M.restore(c,s)
 local meta,raw=s:match('^([^\n]+)\n(.+)$')
 local b=require('sim.ideas').restore(raw)[1]
 assert(#b.cards>0 and b.raw==raw)
 local nextToken=meta:gmatch('%S+')
 local function num(max,min)
  local x=tonumber(nextToken())
  assert(x>=(min or 0) and x<=max)
  return x
 end
 c.work=b b.ac={} b.xp={}
 b.started=num(c.day) b.hours=num(77,1) b.dil=num(100) b.paused=num(1)==1 b.ink=num(1e6) b.lastGenre=num(2,1)
 for j=1,3 do local id=nextToken() if id~='-' then assert(id and M.put(c,j,id)) end end
 for i=1,5 do b.xp[i]=num(1e8) end
 for _,k in ipairs(b.cards) do
  k.prog=num(1) k.tier=num(8) k.done=k.prog==1
  local d=num(100,-1)
  if k.done then assert(d>=0) k.dil=d else assert(d==-1) end
  for _,key in ipairs(M.keys) do k.pts[key]=num(1e6) end
 end
 b.phase=b.cards[#b.cards].done and 'rewrite' or 'work'
 b.rq={} b.rqh=0
 local marker=nextToken()
 if marker then
  assert(marker=='R' and b.phase=='rewrite')
  b.rqh=num(10)
  for _,k in ipairs(b.cards) do
   local rw=nextToken()
   if rw~='-' then assert(rw=='up' or rw=='same' or rw=='down') k.rw=rw end
  end
  for token in nextToken do assert(M.queue(b,tonumber(token))) end
  assert(b.rqh==0 or #b.rq>0)
 end
end
return M
