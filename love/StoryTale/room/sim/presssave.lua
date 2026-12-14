-- Only bounded numeric records. Missing fields are written as a dash.
local M={}
local market='fans pending spent last'
local book='paid royalties total house adv roy ad release second start dec price wk earned bump fanK reviewDue last floor sold income done big cost'
local request='due adv roy ad tries change reason'
local review='score card paper'
function M.encode(c)
 local m=c.market
 local rows={}
 local function row(tag,i,j,t,keys)
  local list={tag,i,j}
  for k in keys:gmatch('%S+') do list[#list+1]=t[k] and string.format('%.17g',t[k]) or '-' end
  rows[#rows+1]=table.concat(list,' ')
 end
 row('M',0,0,m,market)
 for i=1,2 do row('S',i,0,{x=m.sat[i]},'x') end
 for i=1,8 do if m.rel[i] then row('L',i,0,{x=m.rel[i]},'x') end end
 for i,b in ipairs(c.shelf) do
  local p=b.pub
  if p then
   row('B',i,0,p,book)
   for j=1,8 do if p.requests[j] then row('O',i,j,p.requests[j],request) end end
   for j,v in ipairs(p.reviews) do row('R',i,j,v,review) end
  end
 end
 return table.concat(rows,'\n')
end
function M.restore(c,data)
 for line in data:gmatch('[^\n]+') do
  local t,a,b,body=line:match('^(%u) (%d+) (%d+) (.+)$')
  local i,j=tonumber(a),tonumber(b)
  local function read(keys)
   local get=body:gmatch('%S+')
   local out={}
   for key in keys:gmatch('%S+') do
    local v=get()
    if v~='-' then out[key]=assert(tonumber(v)) assert(math.abs(out[key])<1e12) end
   end
   assert(not get())
   return out
  end
  if t=='M' then
   c.market=read(market) c.market.sat={} c.market.rel={}
  elseif t=='S' then c.market.sat[i]=read('x').x
  elseif t=='L' then c.market.rel[i]=read('x').x
  elseif t=='B' then
   local p=read(book)
   assert(not p.house or p.house>=0 and p.house<=8 and p.house%1==0 and p.release and p.adv)
   c.shelf[i].pub=p p.requests={} p.reviews={}
  elseif t=='O' then
   assert(j>=1 and j<=8)
   c.shelf[i].pub.requests[j]=read(request)
  elseif t=='R' then
   local v=read(review)
   assert(c.shelf[i].cards[v.card] and v.paper>=1 and v.paper<=6 and v.score)
   c.shelf[i].pub.reviews[j]=v
  else error('Unknown press record') end
 end
 assert(c.market.sat[1] and c.market.sat[2] and M.encode(c)==data)
end
return M
