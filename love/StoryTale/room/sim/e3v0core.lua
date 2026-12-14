-- ЗАМОРОЖЕНО 14.12.2026: контрольная версия E3.0 (копия e3core.lua до E3.1).
-- Не править. Нужна для продолжения старых снимков quest-2/lab-2 и для сравнительных испытаний E3 vs E3.1.
-- No genre lookup, game clock, rendering, IO or global random state here.
local M={}
local function random(v)
 v.rng=v.rng*48271%2147483647
 return v.rng/2147483647
end
local function node(v,kind,who,title,body)
 local i=#v.nodes+1
 assert(i<=60,'E3 node budget')
 local n={id=i,kind=kind,who=who,title=title,body=body or title,act=#v.path+1,
  tick=#v.lived,appears=#v.lived,reads={},writes={}}
 v.nodes[i]=n
 return n
end
local function edge(v,a,b,kind,label,active)
 assert(a and b and a~=b)
 local e={from=a,to=b,kind=kind,label=label,active=active,tick=#v.lived}
 v.edges[#v.edges+1]=e
 return e
end
-- World indices point into immutable history. Observers keep the old version
-- until an explicit observation, even after the world has changed.
local function put(v,n,key,value,audience)
 local id=#v.history+1
 local f={id=id,key=key,value=value,source=n.id,tick=#v.lived,previous=v.world[key],readers=audience}
 v.history[id]=f
 v.world[key]=id
 n.writes[#n.writes+1]=id
 for _,role in ipairs(audience) do v.knowledge[role][key]=id end
 return f
end
local function knows(v,key,who)
 local map=who and v.knowledge[who] or v.world
 return v.history[map[key]]
end
local function use(v,n,f,kind,why)
 assert(f and f.tick<n.tick,'missing or future cause')
 local e=edge(v,f.source,n.id,kind or 'need',why or v.nodes[f.source].title,true)
 e.fact=f.id
 n.reads[#n.reads+1]=f.id
end
local skills={cre=3,plot=4,char=5,dia=8,sty=9}
local function rarity(v,skill)
 local a=v.args
 local points=a[skills[skill]]*.042+a[9]*.006+a[6]*.006+math.min(1,a[10]*.05)+a[11]*.04+a[12]*.15
 return math.max(0,math.min(8,math.floor(points+random(v)*2.8)))
end
local function live(v,n,id,skill)
 assert(#v.lived<20)
 n.tick=#v.lived+1
 if not n.slot then n.appears=n.tick end
 n.status='lived' n.ok=true n.action=id n.skill=skill
 n.tier=n.tier or rarity(v,skill)
 v.lived[n.tick]=n.id
 return n
end
local function actor(v,p,who)
 local a=node(v,'actor',who,p.name)
 a.archetype=p.type
 local plan={actor=a.id,conditions={}}
 if p.goal then
  local g=node(v,'goal',who,p.goal)
  plan.goal=g.id
  edge(v,a.id,g.id,'need','хочет',true)
 end
 for _,c in ipairs(p.needs or {}) do
  local n=node(v,'condition',who,c[2])
  plan.conditions[c[1]]=n.id
  edge(v,plan.goal,n.id,'need','условие',false)
 end
 return plan
end
local function ready(v,r)
 for _,k in ipairs(r.need or {}) do if not knows(v,k,r.observer) then return false end end
 if r.test then
  local f=knows(v,r.test[1],r.observer)
  if not f or f.value~=r.test[2] then return false end
 end
 return not r.unless or not v.world[r.unless]
end
local function offer(v,p)
 local pool={}
 for i,r in ipairs(p.actions) do
  if not v.world[r.target] and ready(v,r) and (not r.minChar or v.args[5]>=r.minChar) then
   local weight=random(v)+(r.trait==p.lead.trait and v.args[5]/130 or 0)
   if r.unlock then weight=weight+1 end
   if r.skill=='dia' then weight=weight+v.args[8]/400 end
   pool[#pool+1]={r=r,w=weight,i=i}
  end
 end
 table.sort(pool,function(a,b) if a.w==b.w then return a.i<b.i end return a.w>b.w end)
 local width=math.min(#pool,random(v)<.25+v.args[3]/100 and 3 or 2)
 assert(width>=2,'package has no meaningful fork')
 -- Prefer different consequences. Keep spare approaches to the same target.
 local seen,ordered={},{}
 for pass=1,2 do
  for _,x in ipairs(pool) do
   local key=x.r.target..'/'..x.r.channel
   if not x.used and (pass==2 or not seen[key]) then
    ordered[#ordered+1]=x x.used=true seen[key]=true
   end
  end
 end
 v.options={}
 for i=1,width do
  local x=ordered[i]
  local r=x.r
  local n=node(v,'action','герой',r.name,r.text)
  n.slot=i n.skill=r.skill n.action=r.id n.tier=rarity(v,r.skill)
  n.target=v.good.conditions[r.target] n.status='offered' n.profile=r.channel
  edge(v,n.id,n.target,'give',v.nodes[n.target].title,false)
  v.options[i]={index=i-1,rule=x.i,id=r.id,action=r.id,name=r.name,event=n.id,label=r.text,skill=r.skill,tier=n.tier,profile=r.channel}
 end
end
function M.new(p,args)
 local v={exposure=0,conflicts=0,dangers={},args=args,rng=args[2]%2147483646+1,history={},world={},knowledge={lead={},other={}},
  nodes={},edges={},lived={},path={},picks={},choices={},syn={},options={},used={},pending={},
  hero=p.lead.name,enemy=p.other.name,title=p.title,intro=p.intro,ending='-',packVersion=p.version,
  format=p.format,visualSeed=(args[2]*97+41)%2147483647}
 v.good=actor(v,p.lead,'герой')
 v.bad=actor(v,p.other,p.other.role)
 for _,f in ipairs(p.initial or {}) do put(v,v.nodes[v.bad.actor],f[1],f[2],f[3]) end
 offer(v,p)
 return v
end
local function apply(v,n,r)
 for _,k in ipairs(r.need or {}) do use(v,n,knows(v,k,r.observer),r.edge) end
 if r.test then
  local f=knows(v,r.test[1],r.observer)
  use(v,n,f,'need',r.observer and 'думал' or 'на деле')
  local current=knows(v,f.key)
  if current~=f then
   use(v,n,current,'trace','на деле')
   n.body=assert(r.surprise) n.mistaken=true
   v.knowledge[r.observer][f.key]=current.id
  end
 end
 for _,f in ipairs(r.set or {}) do put(v,n,f[1],f[2],f[3]) end
end
local function automatic(v,r,turn)
 local n=live(v,node(v,r.kind or 'action',r.who,r.name,r.text),r.id,r.skill or 'char')
 n.turn=turn or nil
 if r.anchor then edge(v,r.anchor,n.id,'need','план',true) end
 apply(v,n,r)
 if r.target then
  put(v,n,r.target,true,r.readers or {'other'})
  local c=v.bad.conditions[r.target]
  if c then edge(v,n.id,c,'give',v.nodes[c].title,true) v.nodes[c].source=n.id end
 end
 v.used[r.id]=true
 return n
end
local function pressure(v,p,act)
 local candidates={}
 for _,r in ipairs(p.pressure) do
  if not v.used[r.id] and ready(v,r) then candidates[#candidates+1]=r end
 end
 if #candidates==0 then return end
 local r=candidates[1+math.floor(random(v)*#candidates)]
 r.anchor=v.bad.goal or v.bad.actor
 return automatic(v,r,act==2)
end
-- A scene is admitted only when a rule can change something. Optional
-- complications compete for the remaining space; reserve all later forks.
local function expand(v,p,r,act,a)
 local spec=p.details[r.target]
 local talent=(v.args[3]+v.args[4]+v.args[5])/300
 local max=p.format=='short' and 0 or math.min(4,math.floor(4*math.max(0,talent-.1)/.9+random(v)))
 local budget=math.min(max-(a.mistaken and 1 or 0),20-#v.lived-2*(3-act)-(act==3 and 1 or 0))
 local source=knows(v,r.target)
 local effective=source
 local function step(kind,who,pair,skill,edgeType,from)
  local key=kind..'/'..r.target
  local n=live(v,node(v,kind,who,pair[1],pair[2]),key,skill)
  if from then use(v,n,from,edgeType) end
  budget=budget-1
  return n,put(v,n,key,true,{'lead'})
 end
 local trace=knows(v,'trace/'..r.target,'other')
 local way=source
 if trace and budget>=2 then
  local block,barrier=step('block',p.other.role,spec.block,'char','trace',trace)
  edge(v,block.id,a.target,'block','преграда',false)
  local bypass
  bypass,way=step('bypass','герой',spec.bypass,'cre','bypass',barrier)
  bypass.conflict=true effective=way
  v.conflicts=v.conflicts+1
 end
 if act==1 and budget>0 and random(v)<v.args[4]/100 then
  local setup,f=step('setup','герой',p.gun,'plot','trace',source)
  setup.pin=true v.setup=f.id
 end
 if act==3 and v.setup and budget>0 then
  local payoff
  payoff,way=step('payoff','герой',{p.gun[3],p.gun[4]},'plot','need',way)
  use(v,payoff,v.history[v.setup],'need',p.gun[1])
  v.nodes[v.history[v.setup].source].paid=true effective=way
 end
 if budget>0 and random(v)>v.args[5]/100 then
  step('aside','режиссёр',spec.aside,'sty','trace',source)
 end
 if budget>0 then
  local n
  n,way=step('lead','герой',spec.quiet,'char','trace',way)
 end
 if budget>0 then
  local n
  n,way=step('reaction','герой',spec.lead,'plot','need',way)
 end
 if budget>0 and spec.talk and random(v)<v.args[8]/100 then
  local n
  n,way=step('dialogue','герой',spec.talk,'dia','need',way)
  effective=put(v,n,'promise/'..r.target,true,{'lead','other'})
 end
 if budget>0 and spec.decision then
  local n
  n,way=step('decision','герой',spec.decision,'plot','need',way)
 end
 if spec.useful and way~=source and v.nodes[way.source].kind~='lead' then effective=way end
 if effective~=source then v.pending[#v.pending+1]=effective.id end
end
local function finish(v,p)
 local missing={}
 for _,cond in ipairs(p.lead.needs) do
  if not knows(v,cond[1]) then missing[#missing+1]=cond[1] end
 end
 local talent=(v.args[3]+v.args[4]+v.args[5])/300
 local risk=v.exposure-v.conflicts
 local stuck=#missing>0 or (risk>0 and #v.pending==0 and random(v)>.45+talent*.5)
 local rescue
 if stuck and p.rescue and #v.lived<19 then
  local n=live(v,node(v,'coincidence','режиссёр',p.rescue[1],p.rescue[2]),'rescue','cre')
  n.coin=true
  rescue=put(v,n,'rescue',true,{'lead'})
 end
 local roll=random(v)
 local chance=.56+.22*talent+.045*#v.pending-.13*risk+(rescue and .25 or 0)
 local win=#missing==0 and (not stuck or rescue~=nil) and roll<chance
 local outcome=win and p.win or p.loss
 local n=live(v,node(v,'final',win and 'герой' or p.other.role,'Финал',outcome),'final','plot')
 n.roll=roll n.win=win
 if win then
  for _,c in ipairs(p.lead.needs) do use(v,n,knows(v,c[1]),'need',c[2]) end
  v.nodes[v.good.goal].closedBy=n.id
 else
  if v.bad.goal then v.nodes[v.bad.goal].closedBy=n.id end
  use(v,n,knows(v,v.lastTarget),'block','последняя попытка')
 end
 for _,k in ipairs(p.stakes or {}) do
  local f=knows(v,k)
  if f then use(v,n,f,win and 'bypass' or 'need',v.nodes[f.source].title) end
 end
 if win then
  for _,id in ipairs(v.pending) do use(v,n,v.history[id],'need',v.nodes[v.history[id].source].title) end
 end
 for _,id in ipairs(v.dangers) do
  local f=v.history[id]
  if not v.world['bypass/'..f.key:sub(7)] then use(v,n,f,'trace','цена выбора') end
 end
 if rescue and win then use(v,n,rescue,'bypass','случайность') end
 put(v,n,'outcome',win and 'win' or 'loss',{'lead','other'})
 v.final=n.id v.ending=win and 'победа' or 'поражение'
end
function M.choose(v,p,k)
 assert(v.packVersion==p.version,'E3 pack version mismatch')
 local act=#v.path+1
 local o=assert(v.options[k],'invalid E3 choice')
 local r=p.actions[o.rule]
 assert(r.id==o.action and ready(v,r))
 local a=live(v,v.nodes[o.event],r.id,r.skill)
 a.choice=act a.others={}
 for _,alt in ipairs(v.options) do
  if alt~=o then
   v.nodes[alt.event].status='alternative'
   a.others[#a.others+1]=alt.event
  end
 end
 for _,e in ipairs(v.edges) do
  if e.from==a.id then e.resolved=a.tick end
 end
 edge(v,v.good.goal,a.id,'need','намерение',true)
 apply(v,a,r)
 local danger=r.channel==p.other.channel
 local f=put(v,a,'trace/'..r.target,r.id,danger and {'lead','other'} or {'lead'})
 if danger then v.exposure=v.exposure+1 v.dangers[#v.dangers+1]=f.id end
 local resolved=a
 if a.mistaken then
  -- A failed attempt must not itself grant the objective.
  a.ok=false
  local obstacle=put(v,a,'blocked/'..r.target,true,{'lead'})
  local alt=assert(r.recover)
  resolved=live(v,node(v,'bypass','герой',alt[1],alt[2]),'recover/'..r.id,'char')
  use(v,resolved,obstacle,'bypass','смена плана')
  resolved.conflict=true
  edge(v,resolved.id,a.target,'give',v.nodes[a.target].title,true)
 else
  for _,e in ipairs(v.edges) do if e.from==a.id then e.active=true end end
 end
 v.nodes[a.target].source=resolved.id
 put(v,resolved,r.target,true,{'lead'})
 v.lastTarget=r.target
 if act<3 then assert(pressure(v,p,act),'package needs a reachable pressure rule') end
 expand(v,p,r,act,a)
 if act==3 then finish(v,p) end
 v.choices[act]=o.index v.args[12+act]=o.index
 v.picks[act]={name=a.title,skill=a.skill,tier=a.tier}
 v.path[act]={event=a.id,action=a.action,ok=a.ok,label=a.body,text=a.body}
 v.options={}
 if act<3 then offer(v,p) end
 return v
end
return M
