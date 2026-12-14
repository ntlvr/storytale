-- Canonical, data-only snapshots. No evaluation of save text or simulation on load.
local M={}
local function pack(x,out)
 local t=type(x)
 if t=='table' then
  local keys={}
  for k in pairs(x) do keys[#keys+1]=k end
  table.sort(keys,function(a,b)
   if type(a)==type(b) then return a<b end
   return type(a)=='number'
  end)
  out[#out+1]='{'
  for _,k in ipairs(keys) do pack(k,out) pack(x[k],out) end
  out[#out+1]='}'
 elseif t=='string' then out[#out+1]=#x..':'..x
 elseif t=='boolean' then out[#out+1]=x and 'T' or 'F'
 else assert(t=='number') out[#out+1]=string.format('=%.17g;',x) end
end
function M.encode(v)
 local out={'E3|1|'}
 pack(v,out)
 local raw=table.concat(out)
 assert(not raw:find('[%z\1-\31]') and #raw<2000000)
 return raw
end
function M.read(raw)
 assert(raw:sub(1,5)=='E3|1|' and #raw<2000000)
 local i=6
 local function get(depth)
  assert(depth<20 and i<=#raw)
  local t=raw:sub(i,i)
  i=i+1
  if t=='{' then
   local a={}
   while raw:sub(i,i)~='}' do
    local k=get(depth+1)
    assert((type(k)=='number' or type(k)=='string') and a[k]==nil)
    a[k]=get(depth+1)
   end
   i=i+1
   return a
  elseif t=='T' or t=='F' then return t=='T'
  elseif t=='=' then
   local j=assert(raw:find(';',i,true))
   local n=tonumber(raw:sub(i,j-1))
   assert(n and math.abs(n)<math.huge)
   i=j+1
   return n
  end
  local j=assert(raw:find(':',i,true))
  local len=tonumber(raw:sub(i-1,j-1))
  assert(len and len>=0 and len%1==0 and j+len<=#raw)
  i=j+len+1
  return raw:sub(j+1,i-1)
 end
 local v=get(1)
 assert(i==#raw+1 and #v.path<=3 and #v.cards<=20)
 for j,n in ipairs(v.nodes) do assert(n.id==j) end
 for _,e in ipairs(v.edges) do assert(v.nodes[e.from] and v.nodes[e.to]) end
 for j,c in ipairs(v.cards) do assert(v.nodes[c.event].card==j and c.act>=1 and c.act<=3) end
 return v
end
return M
