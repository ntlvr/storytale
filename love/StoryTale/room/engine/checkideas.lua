return function()
 require('engine.checke3')()
 local ideas=require 'sim.ideas'
 local sim=require 'sim.career'
 local old=ideas.restore([=[I	1	16353211	10	20	10	60	-	Томас Грей	Томас Грей служит учеником в кузне у Серой цитадели и дальше соседней ярмарки никогда не бывал. В набеге всадников Ульриха гибнет его отец, старый кузнец. Томас не верит, что отец погиб случайно, и решает доказать всем, кто за этим стоит.	-
O	0	s_plain	Прямой сюжет	расспрашивает людей в трактире у переправы	ask
O	1	s_short	Короткие главы	едет просить помощи у барона	baron
L	{"hero":"shepherd","villain":"darkknight","ha":"innocent","va":"ruler","desire":"expose","goal":"iron","events":[{"t":0,"who":"мир","id":"hook","text":"набег: гибнет старший, слуги злодея рыщут по округе","give":["набег_был","старший_погиб","слуги_рядом"],"need":[],"src":[],"i":0},{"t":0,"who":"мир","id":"comp","text":"к герою прибивается попутчик","give":["есть_попутчик"],"need":[],"src":[],"i":1}],"chain":[],"end":null}]=])[1]
 assert(not old.modern and ideas.choose(old,1).path[1].action=='ask')
 for g=1,2 do
  local c=sim.new(nil,'Автор',2,sim.genres[g])
  local a=ideas.legacy(c,g,973)
  assert(a.raw==ideas.legacy(c,g,973).raw)
  for seed=1,4 do
   local test=ideas.legacy(sim.new(),g,seed*123)
   for act=1,3 do test=ideas.choose(test,act%2+1) end
   assert(#test.syn==3)
   local route=require('sim.storyroute').build(test)
   local seen={[route.root]=true}
   assert(route.length==15)
   for _,node in ipairs(route.nodes) do
    assert(not seen[node] and seen[node.parent] and not node.parent.other)
    assert(node.index==node.parent.index+1 and node.x>node.parent.x)
    if node.other then assert(node.c.action~=route.main[node.index].c.action) end
    seen[node]=true
   end
   assert(test.linear and #test.cards>=15 and #test.cards<=20)
   for act=1,3 do assert(test.cards[(act-1)*5+1].choice==act) end
  end
  for i=1,3 do
   assert(a.options[1].skill and not a.options[1].id:match('^s_'))
   assert(#a.cards==5*(i-1))
   if i==1 then assert(#a.options==3) end
   local b=ideas.choose(a,1)
   for j,old in ipairs(a.cards) do
    local new=b.cards[j]
    assert(old.tier==new.tier and old.skill==new.skill and old.txt==new.txt)
   end
   assert(b.picks[i].tier==a.options[1].tier and b.picks[i].skill==a.options[1].skill)
   local other=ideas.choose(a,2)
   local layout=require 'sim.storyroute'
   local left=layout.build(b)
   local right=layout.build(#a.options==2 and other or ideas.choose(a,3))
   local k=(i-1)*5+1
   for j=1,k-1 do assert(left.main[j].y==right.main[j].y) end
   assert(right.main[k].y-left.main[k].y==640)
   assert(right.main[k+2].y-left.main[k+2].y>800)
   for _,p in ipairs({left,right}) do
    for j,card in ipairs(p.main) do
     local center,z=layout.camera(p,j)
     assert((math.max(center-card.low,card.high-center)+100)*z<=395)
    end
    for _,node in ipairs(p.nodes) do
     assert(math.abs(node.y-p.my)*p.fit+100*p.fit<=353)
     if node.other then assert(math.abs(node.y-p.main[node.index].y)>162) end
    end
   end
   assert(b.path[i].action~=other.path[i].action and b.log~=other.log)
   c.ideas={b}
   local raw=sim.encode(c)
   assert(not sim.decode(raw..'0'))
   a=assert(sim.decode(raw)).ideas[1]
   assert(a.raw==b.raw)
  end
  local rows={}
  for line in a.raw:gmatch('[^\n]+') do
   if line:match('^D\t') then line='C\t0\ts_plain\tПрямой сюжет' end
   if not line:match('^[BFKNTVJAYWR]\t') then table.insert(rows,line) end
  end
  local legacy=table.concat(rows,'\n')
  c.ideas=ideas.restore(legacy)
  local saved=sim.decode(sim.encode(c)).ideas[1]
  assert(saved.raw==legacy and #saved.cards==0 and saved.syn[3]==a.syn[3])
  assert(#a.syn==3 and #a.cards>=14 and #a.cards<=20 and #a.picks==3 and #a.syn[3]>10)
 end
end