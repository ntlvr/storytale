-- Второе устье и озёрные котловины. Все русла в одной системе
-- координат. В графе и на картинке ветка начинается в том же гексе.
local W={}
local abs,min,max,floor=math.abs,math.min,math.max,math.floor
local function distance(a,b)
 return max(abs(a.q-b.q),abs(a.r-b.r),abs(a.q+a.r-b.q-b.r))
end
local function edge(n,v)
 for d=1,6 do
  if n.adj[d]==v then
   n.river[d]=true v.river[(d+2)%6+1]=true
   return
  end
 end
 error('Разрыв русла')
end

-- Ищем второй выход на побережье от нижней трети реки. Запрещаем
-- возврат к главному руслу. Устья должны быть разнесены хотя бы
-- на шесть клеток, иначе с высоты развилку не прочесть.
function W.fork(b,roll)
 local start=b.path[floor(#b.path*(.52+roll(14)*.01))]
 local q,previous,steps={start},{},{[start]=0}
 local i,best,score=1,nil,-math.huge
 while q[i] do
  local n=q[i]
  if n.inland==1 then
   local gap=distance(n,b.mouth)
   local rate=n.noise*2-abs(gap-10)-abs(steps[n]-10)*.55
   if gap>=6 and steps[n]>=6 and rate>score then best,score=n,rate end
  elseif steps[n]<15 then
   for _,v in ipairs(n.adj) do
    if not steps[v] and not v.flow and v.rock<.36 and not v.cape then
     local free=true
     if steps[n]>1 then
      for _,u in ipairs(v.adj) do if u.flow then free=false break end end
     end
     if free then
      previous[v]=n steps[v]=steps[n]+1 q[#q+1]=v
     end
    end
   end
  end
  i=i+1
 end
 if not best then return false end
 local branch={}
 b.discharge=best.adj[best.outlet]
 edge(best,b.discharge)
 while best do
  table.insert(branch,1,best)
  local prev=previous[best]
  if prev then
   best.flow=start.flow+steps[best] best.branch=true
   edge(prev,best)
  end
  best=prev
 end
 b.branch=branch b.fork=start
 return true
end

-- На озёрной карте ищем 2–3 независимых впадины у русла. У поймы
-- без озера остаётся болотистая низина. Расстояние до воды управляет
-- границей зарослей, поэтому болотистая полоса повторяет русло.
function W.pools(b,roll,blob)
 local sites={}
 for j=floor(#b.path*.4),floor(#b.path*.83) do
  local n=b.path[j]
  if n.inland>=4 and n.rock<.43 then sites[#sites+1]=n end
 end
 if #sites==0 then return false end
 local basin=sites[roll(#sites)]
 b.lakes={}
 local pools={}
 local function lake(n,w,h)
  b.lakes[#b.lakes+1]=n
  pools[#pools+1]=blob(n.u,n.v,w,h,roll(315)*.01)
 end
 if b.layout=='lakes' then
  lake(basin,2.6,2.1)
  local wanted=1+roll(2)
  local hollow={}
  for _,n in ipairs(b.cells) do
   if n.inland>=4 and n.rock<.23 and distance(n,basin)<=12 then hollow[#hollow+1]=n end
  end
  while #b.lakes<wanted and #hollow>0 do
   local n=table.remove(hollow,roll(#hollow))
   local clear=true
   for _,lakeSite in ipairs(b.lakes) do if distance(n,lakeSite)<6 then clear=false end end
   if clear then lake(n,1.9+roll(5)*.21,1.5+roll(5)*.18) end
  end
  if #b.lakes~=wanted then return false end
 elseif b.layout~='delta' and roll(4)~=1 then
  lake(basin,2+roll(4)*.38,1.48+roll(3)*.35)
 end
 b.lake=b.lakes[1]
 local swamp=b.fork or basin
 local fen=blob(swamp.u,swamp.v,3.6+.52*roll(5),2.3+.57*roll(4),roll(315)*.01)
 for _,n in ipairs(b.cells) do
  local d=99
  for _,v in ipairs(b.path) do d=min(d,distance(n,v)) end
  if b.branch then for _,v in ipairs(b.branch) do d=min(d,distance(n,v)) end end
  n.distance=d
  n.lake=0
  if n.inland>1 then
   for _,pool in ipairs(pools) do n.lake=max(n.lake,pool(n)*(.88+.24*n.noise)) end
  end
  n.fen=fen(n)*max(.08,1-.12*d)*(.77+.45*n.noise)
  if n.ocean or n.cape then n.fen=0 end
  n.rock=n.rock*(1-.93*max(n.fen,min(1,n.lake*1.45)))
  if n.ocean then n.kind='ocean'
  elseif n.lake>.52 then n.kind='water'
  elseif n.fen>.29 and d<=4 then n.kind='marsh'
  elseif n.rock>.8 then n.kind='snow'
  elseif n.rock>.41 then n.kind='mountain'
  elseif n.rock>.19 or n.plain>.53 then n.kind='hill'
  else n.kind='field' end
 end
 return true
end
return W
