-- Проверка именно тех действий, которые доступны на полке. Места на
-- поселениях учитываются отдельно от пятен для самостоятельной фигурки.
local Slots=require 'landscape.slots'
local Placement=require 'placement'
local p=require 'fantasy.prose'
return function(b)
 local s={board=b,p=p,home=b.home.id,boss=b.lair.id,flags={},places={},visited={},
  spent=0,limit=2,state='build',input={skills={creative=50}}}
 local free,along,extra,site=0,0,0,0
 local remote
 for _,n in ipairs(b.slots) do
  assert(Placement.change(s,{op='put',kind='raid',node=n.id},true))
  assert(n.buildable and not n.flow and not n.ocean and n.depth<=4,b.seed)
  assert(n~=b.lair and n~=b.home and not n.bridge)
  if n.site then site=site+1
  else
   free=free+1
   if n.road then along=along+1
   else
    extra=extra+1 remote=n
    local c=n
    while c.depth>0 do assert(c.parent.depth==c.depth-1) c=c.parent end
    assert(c.road)
   end
  end
 end
 assert(free>=14,b.seed)
 assert(remote and along>0 and site>0,b.seed)
 assert(Placement.change(s,{op='put',kind='ally',node=remote.id}))
 assert(#s.spurs==remote.depth)
 assert(Slots.path(s.graph,s.home,remote.id,s.boss))
 assert(Placement.change(s,{op='remove',node=remote.id}))
 assert(#s.spurs==0 and not s.graph[remote.id])
 return free,along,extra,site
end
