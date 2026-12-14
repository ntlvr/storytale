local sim=require 'sim.career'
return function()
 local c=sim.new()
 assert(sim.decode('invalid')==nil)
 local b=sim.budget(c)
 assert(math.abs(b.cost-14*1.02^(1/52))<1e-9)
 sim.advance(c,6.5)
 assert(c.day==6 and c.money==120 and #c.ledger==0)
 sim.advance(c,.5)
 assert(c.day==7 and math.abs(c.money-120+b.cost)<1e-9)
 sim.advance(c,357.25)
 assert(sim.week(c)==52 and c.day==364)
 local snap=sim.encode(c)
 assert(not sim.decode(snap..'1'))
 local d=assert(sim.decode(snap))
 assert(sim.encode(d)==snap)
 sim.advance(c,777)
 for i=1,777 do sim.advance(d,1) end
 assert(sim.encode(c)==sim.encode(d))
 local start=love.timer.getTime()
 for i=1,100 do
  local a=sim.new(1979+i)
  a.job=i%3+1 a.food=math.floor(i/3)%3+1
  sim.advance(a,sim.limit+28)
  assert(a.day==sim.limit and sim.week(a)==3120 and #a.ledger==8)
  assert(math.abs(a.money-120-a.earned+a.spent)<1e-6)
 end
 print(('Headless: 100 careers, 312000 weeks in %.3f s. Round-trip, ledger, limits and seed OK.'):format(love.timer.getTime()-start))
end
