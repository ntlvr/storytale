return function()
 local I=require 'sim.ideas'
 local C=require 'sim.career'
 local probe=C.new()
 probe.skills={10,10,10,10,10} probe.insp=60
 local v=I.new(probe,2,973)
 for _,k in ipairs({1,2,1}) do v=I.choose(v,k) end
 local h=0
 for j=1,#v.raw do h=(h*31+v.raw:byte(j))%2147483647 end
 print('E3 parity='..h)
 local types={}
 local score=require('sim.e3result').score
 assert(score(500,10,3).penalty==0 and score(500,10,4).penalty>0)
 assert(score(900,18,7).total<score(600,12,0).total and score(1000,20,0).scale==.05)
 local waterSeen,coinSeen,gunSeen=false,false,false
 for g=1,2 do
  for seed=1,32 do
   local c=C.new()
   local skill=seed%2==1 and 10 or 100
   for j=1,5 do c.skills[j]=skill end
   local v=I.new(c,g,seed*973)
   assert(v.e3 and v.raw==I.new(c,g,seed*973).raw)
   for act=1,3 do
    local k=1+seed%#v.options
    local prev=v
    v=I.choose(prev,k)
    assert(v.raw==I.choose(I.restore(prev.raw)[1],k).raw)
    assert(v.path[act].event==prev.options[k].event)
    -- Мир и граф без лимита; рукопись — до 20 лучших карточек (e3result.pick, PV 14.12.2026).
    assert(#v.lived>=#prev.lived+2 and #v.cards<=20)
    -- Прежние карточки не меняются; выпасть могут, только когда сцен больше 20.
    local now={}
    for _,c in ipairs(v.cards) do now[c.event]=c end
    for _,n in ipairs(prev.cards) do
     local c=now[n.event]
     assert(c and c.txt==n.txt or not c and #v.lived>20)
    end
   end
   assert(#v.syn==3 and #v.cards==math.min(20,#v.lived))
   -- E3.1: длину задаёт история, а не навык (было: навык 10 → ≤10 карточек, 100 → ≥15).
   -- Проверяем пол 2 на акт (выше), потолок 20 и класс финала постфактум (sim/e3core.finale).
   assert(v.engine=='e3.1' and v.outcome and v.outcome.class==v.ending and v.cards[#v.cards].event==v.final)
   assert(#v.timeline==#v.lived+1)
   for _,frame in ipairs(v.timeline) do
    for _,idx in ipairs(frame.edges) do
     local e=v.edges[idx]
     assert(v.nodes[e.from].appears<=frame.tick and v.nodes[e.to].appears<=frame.tick)
    end
   end
   local water=0
   local marked={[v.final]=true}
   for k=1,#v.nodes do
    for _,e in ipairs(v.edges) do
     types[e.kind]=true
     if e.active and marked[e.to] then marked[e.from]=true end
    end
   end
   for j,n in ipairs(v.nodes) do
    assert((n.route or false)==(marked[j] or false))
    if n.status=='alternative' then assert(not n.route and not n.card) end
    if n.turn or n.choice or j==v.final then assert(n.sentence) end
   end
   for i,card in ipairs(v.cards) do
    assert(card.water==not marked[card.event])
    if card.water then water=water+1 waterSeen=true end
    if card.coin then coinSeen=true end
    if v.nodes[card.event].kind=='payoff' then gunSeen=true end
   end
   assert(water==v.score.water and v.score.scale<=.05)
   assert((water/#v.cards>.3)==(v.score.penalty>0))
   assert(v.score.total>=0 and v.score.total<=100)
   for _,l in ipairs(v.links) do assert(l.from<l.to) end
   c.ideas={v}
   assert(C.decode(C.encode(c)).ideas[1].raw==v.raw)
  end
 end
 assert(waterSeen and coinSeen and gunSeen)
 assert(types.need and types.give and types.block and types.bypass and types.trace)
end
